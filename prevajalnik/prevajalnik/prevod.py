"""Potek prevajanja enega dokumenta."""
from __future__ import annotations

import json
import tempfile
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .claude import MODELI, RAZLICICA_NAVODIL, RAZLICICA_PREGLEDA, Moznost, NapakaPovezave, Preklicano, Zavrnjeno
from .delo import PREGLED, Delo, Vrstica
from .formati import PRIPIS, ZAKLEP, NapakaDatoteke, odpri
from .formati.txt import Txt
from .preverjanje import opozorila_o_izrazih, opozorila_o_zapisu, zdruzi_opombe
from .segment import Segment, brez_oznak, manjkajoce_stevilke, napacen_jezik, napake, nepopoln, popravi, poved_okoli, vsebinske_napake, zamenjave
from .shramba import Spomin, izrazi_v_besedilu
from .stroka import vgrajeni

ZNAKOV_V_SVEZNJU = 6000
ODSEKOV_V_SVEZNJU = 60
ZNAKOV_V_PREGLEDU = 8000
ZNAKOV_ZA_IZRAZE = 200_000
ZNAKOV_NA_SKEN = 2500


@dataclass
class Moznosti:
    podrocje: str = ""
    navodila: str = ""
    izrazi: list[tuple[str, str]] = field(default_factory=list)      # uporabnikov slovarček
    pdf_izhod: str = "pdf"
    izhodna_mapa: str = ""
    pregled: bool = False                                            # po prevodu še drugi pregled pomena


@dataclass
class Rezultat:
    delo: Delo
    znakov: int              # na novo prevedeni znaki (brez spomina)


def obseg_dokumenta(dokument) -> int:
    """Število znakov za prevod; skenirana stran šteje kot povprečna stran."""
    return sum(len(s.besedilo) for s in dokument.segmenti if not s.vir) + ZNAKOV_NA_SKEN * len(getattr(dokument, "skeni", ()))


def kljuc_porabe(model: str, pregled: bool) -> str:
    return f"{model}+pregled" if pregled else model


def oceni(znakov: int, model: str, poraba: dict, pregled: bool = False) -> tuple[float, float]:
    """Okvirna cena v USD (od, do). Ko program pozna dejansko porabo, oceni po njej."""
    m = MODELI[model]
    znano = poraba.get(kljuc_porabe(model, pregled))
    if znano and znano[0] > 20_000:
        cena = znakov * znano[1] / znano[0]
        return cena * 0.8, cena * 1.25
    # Slovenščina porabi približno en žeton na 2,3 znaka; model pred odgovorom še nekaj premisli.
    cena = (znakov * 0.35 * m.vhod + znakov * 0.6 * m.izhod) / 1e6 + znakov / ZNAKOV_V_SVEZNJU * 2000 * m.branje / 1e6
    if pregled:             # prebere izvirnik in prevod, napiše pa le opombe
        cena += (znakov * 0.8 * m.vhod + znakov * 0.12 * m.izhod) / 1e6 + znakov / ZNAKOV_V_PREGLEDU * 2000 * m.branje / 1e6
    return cena * 0.7, cena * 1.5


def _vzorec(segmenti: list[Segment]) -> str:
    """Besedilo za izbor izrazov; pri dolgi knjigi enakomerno razporejeni odlomki."""
    deli = [brez_oznak(s.besedilo) for s in segmenti]
    skupaj = sum(map(len, deli))
    if skupaj <= ZNAKOV_ZA_IZRAZE:
        return "\n".join(deli)
    kosi, kos, dolzina = [], [], 0
    for d in deli:
        kos.append(d)
        dolzina += len(d)
        if dolzina > 4000:
            kosi.append("\n".join(kos))
            kos, dolzina = [], 0
    korak = skupaj / ZNAKOV_ZA_IZRAZE
    return "\n[…]\n".join(kosi[int(i * korak)] for i in range(int(len(kosi) / korak)))


class Naloga:
    """Prevede dokument. javi(faza, delež) in potrdi_izraze(področje, predlogi, strokovni) kliče iz delovne niti."""

    def __init__(self, pot: Path, motor, moznosti: Moznosti, spomin: Spomin, javi: Callable[[str, float], None] = lambda *_: None,
                 potrdi_izraze: Callable | None = None, preklic: threading.Event | None = None):
        self.pot, self.motor, self.m, self.spomin = Path(pot), motor, moznosti, spomin
        self.javi, self.potrdi_izraze = javi, potrdi_izraze
        self.preklic = preklic or threading.Event()
        self.opozorila: list[str] = []
        self.povzetek = ""              # o čem je dokument; pomaga, ker se prevaja po delih
        self.znakov = 0
        self._skupaj = self._opravljeno = 0
        self._zaklep = threading.Lock()

    def _preveri_preklic(self):
        if self.preklic.is_set():
            raise Preklicano

    def zazeni(self) -> Rezultat:
        self.javi("Berem datoteko", 0)
        with ZAKLEP:
            dok = odpri(self.pot, self.m.pdf_izhod)
        skeni = list(getattr(dok, "skeni", ()))
        if not dok.segmenti and not skeni:
            raise NapakaDatoteke("V datoteki ni besedila za prevod.")
        mapa = self._mapa()
        self._preveri_preklic()
        self.pripravi(*self._izrazi(dok.segmenti, bool(skeni)))
        self._skupaj = obseg_dokumenta(dok)
        if skeni:
            self._skeni(dok, skeni)
        self._segmenti(dok.segmenti)
        self._preveri_preklic()
        self.javi("Sestavljam dokument", 1)
        with ZAKLEP:
            datoteke = dok.shrani(mapa, self.pot.stem + PRIPIS)
        delo = Delo(self.pot, datoteke, [Vrstica.iz_segmenta(s) for s in dok.segmenti], self.m.pdf_izhod, self.podrocje, self.m.navodila,
                    self.izrazi, self.strokovni, getattr(dok, "sken_bloki", {}), dok.opozorila + self.opozorila, povzetek_dokumenta=self.povzetek)
        zdruzi_opombe(delo.vrstice)
        if self.m.pregled and delo.vrstice:
            self._drugi_pregled(delo)
        return Rezultat(delo, self.znakov)

    def _mapa(self) -> Path:
        """Mapa za prevod. Da vanjo ni mogoče pisati, moramo vedeti pred prevodom, ne po njem."""
        mapa = self.pot.parent
        if self.m.izhodna_mapa:
            if Path(self.m.izhodna_mapa).is_dir():
                mapa = Path(self.m.izhodna_mapa)
            else:
                self.opozorila.append(f"Mape {self.m.izhodna_mapa} ni, zato je prevod shranjen ob izvirniku.")
        with tempfile.TemporaryFile(dir=mapa):
            pass
        return mapa

    def pripravi(self, podrocje: str, izrazi, strokovni):
        """izrazi so obvezni (uporabnikovi in potrjeni), strokovni so običajni v stroki in veljajo, kadar ustrezajo pomenu."""
        self.podrocje, self.izrazi, self.strokovni = podrocje, izrazi, strokovni
        self.motor.pripravi(podrocje, self.m.navodila, izrazi, strokovni, self.povzetek)
        self.odtis = (RAZLICICA_NAVODIL, self.motor.model.oznaka, podrocje, self.m.navodila)

    # ---------- izrazi ----------

    def _izrazi(self, segmenti: list[Segment], skeni: bool = False) -> tuple[str, list[tuple[str, str]], list[tuple[str, str]]]:
        segmenti = [s for s in segmenti if not s.vir]
        besedilo = "\n".join(brez_oznak(s.besedilo) for s in segmenti)
        # Kaj piše na skeniranih straneh, še ne vemo, zato tam veljajo vsi izrazi.
        v_besedilu = list if skeni else lambda izrazi: izrazi_v_besedilu(izrazi, besedilo)
        moji = v_besedilu(self.m.izrazi)
        strokovni = self._strokovni(self.m.podrocje, moji, v_besedilu)
        podrocje, predlogi = self.m.podrocje, []
        if len(besedilo) >= 1500:               # za prosojnico ali dopis se iskanje izrazov ne splača
            najdeno, predlogi = self._predlogi(_vzorec(segmenti), moji, strokovni)
            if not podrocje:
                podrocje = najdeno
                strokovni = self._strokovni(podrocje, moji, v_besedilu)
        znani = {en.lower() for en, _ in moji + strokovni}
        predlogi = [(en, sl) for en, sl in predlogi if en.lower() not in znani]
        if self.potrdi_izraze and (predlogi or strokovni):
            self.javi("Čakam na pregled izrazov", 0)
            odgovor = self.potrdi_izraze(podrocje, predlogi, strokovni)
            if odgovor is None:
                raise Preklicano
            predlogi, strokovni = [tuple(p) for p in odgovor], []
            potrjeni = {en.lower() for en, _ in predlogi}
            moji = [(en, sl) for en, sl in moji if en.lower() not in potrjeni]
        return podrocje, sorted(moji + predlogi), strokovni

    @staticmethod
    def _strokovni(podrocje, moji, v_besedilu):
        """Vgrajeni izrazi stroke, ki so v besedilu in jih uporabnik ni določil drugače."""
        doloceni = {en.lower() for en, _ in moji}
        return [i for i in v_besedilu(vgrajeni(podrocje)) if i[0].lower() not in doloceni]

    def _predlogi(self, vzorec, moji, strokovni) -> tuple[str, list[tuple[str, str]]]:
        """Izraze, ki jih v slovarčkih ni, predlaga Claude."""
        self.javi("Iščem strokovne izraze", 0)
        kljuc = Spomin.kljuc("izrazi", RAZLICICA_NAVODIL, self.motor.model.oznaka, self.m.podrocje, self.m.navodila, vzorec)
        if shranjeno := self.spomin.beri(kljuc):
            najdeno, predlogi, *povzetek = json.loads(shranjeno)       # starejše različice povzetka niso shranile
            self.povzetek = povzetek[0] if povzetek else ""
            return najdeno, [tuple(p) for p in predlogi]
        self.motor.pripravi(self.m.podrocje, self.m.navodila, moji, strokovni)
        try:
            najdeno, predlogi, self.povzetek = self.motor.izrazi(vzorec)
        except Zavrnjeno:
            self.opozorila.append("Seznama strokovnih izrazov ni bilo mogoče pripraviti, zato preveri enotnost izrazov.")
            return "", []
        self.spomin.pisi([(kljuc, json.dumps([najdeno, predlogi, self.povzetek], ensure_ascii=False))])
        return najdeno, predlogi

    # ---------- odseki ----------

    def _kljuc(self, besedilo: str) -> str:
        golo = brez_oznak(besedilo)
        return Spomin.kljuc(*self.odtis, izrazi_v_besedilu(self.izrazi, golo), izrazi_v_besedilu(self.strokovni, golo), besedilo)

    def _napredek(self, znakov: int, faza: str = "Prevajam"):
        with self._zaklep:
            self._opravljeno += znakov
            delez = min(1.0, self._opravljeno / max(1, self._skupaj))
        self.javi(faza, delez)

    def _segmenti(self, segmenti: list[Segment]):
        enaki: dict[str, list[Segment]] = {}
        for s in segmenti:
            if not s.vir:
                enaki.setdefault(s.besedilo, []).append(s)
        svezenj, svezenji, dolzina, prej, zacetek = [], [], 0, "", ""
        for besedilo, skupina in enaki.items():
            popravek = self.spomin.popravek(self.pot.name, besedilo)
            shranjeno = popravek or self.spomin.beri(self._kljuc(besedilo))
            if shranjeno is not None:
                for s in skupina:
                    s.prevod, s.popravljeno = shranjeno, popravek is not None
                    if not s.popravljeno:
                        self._preveri(s)
                self._napredek(len(besedilo) * len(skupina))
                prej = (prej + "\n" + brez_oznak(besedilo))[-1200:]
                continue
            if svezenj and (dolzina + len(besedilo) > ZNAKOV_V_SVEZNJU or len(svezenj) >= ODSEKOV_V_SVEZNJU):
                svezenji.append((svezenj, zacetek))
                svezenj, dolzina = [], 0
            if not svezenj:
                zacetek = prej.strip()
            svezenj.append(skupina)
            dolzina += len(besedilo)
            prej = (prej + "\n" + brez_oznak(besedilo))[-1200:]
        if svezenj:
            svezenji.append((svezenj, zacetek))
        if not svezenji:
            return
        self.javi("Prevajam", self._opravljeno / max(1, self._skupaj))
        # Prvi sveženj gre sam, da so navodila že v predpomnilniku, ko jih potrebujejo ostali.
        self._svezenj(*svezenji[0])
        self._vzporedno([lambda s=s: self._svezenj(*s) for s in svezenji[1:]])

    def _vzporedno(self, dela):
        with ThreadPoolExecutor(self.motor.vzporedno) as bazen:
            cakajo = {bazen.submit(d) for d in dela}
            try:
                while cakajo:
                    koncani, cakajo = wait(cakajo, return_when=FIRST_COMPLETED)
                    for k in koncani:
                        k.result()
            except BaseException:
                for k in cakajo:
                    k.cancel()
                raise

    def _svezenj(self, skupine: list[list[Segment]], prej: str, zelja: str = ""):
        self._preveri_preklic()
        odseki = {i: sk for i, sk in enumerate(skupine, 1)}
        v_json = lambda ids: [{"id": i, "kind": odseki[i][0].vrsta, "text": odseki[i][0].besedilo} for i in ids]
        try:
            prevodi = self.motor.prevedi(v_json(odseki), prej, zelja)
            vse_napake = lambda i, prevod: napake(odseki[i][0].besedilo, prevod) + vsebinske_napake(odseki[i][0].besedilo, prevod)
            slabi = {i: n for i in odseki if (n := vse_napake(i, prevodi.get(i, "")))}
            if slabi:
                self._preveri_preklic()
                opis = "; ".join(f"id {i}: {', '.join(n)}" for i, n in slabi.items())
                try:
                    popravki = self.motor.prevedi(v_json(slabi), prej, f"{zelja}\n\nA previous attempt at these segments had these errors, so take care to avoid them: {opis}".strip())
                except Zavrnjeno:
                    popravki = {}
                for i in slabi:
                    if popravki.get(i) and len(vse_napake(i, popravki[i])) <= len(slabi[i]):
                        prevodi[i] = popravki[i]
        except Zavrnjeno:
            if len(skupine) > 1:
                # Sporen ali predolg je lahko en sam odstavek; razpolovimo in rešimo ostale.
                pol = len(skupine) // 2
                self._svezenj(skupine[:pol], prej, zelja)
                self._svezenj(skupine[pol:], "\n".join(brez_oznak(s[0].besedilo) for s in skupine[:pol])[-1200:], zelja)
                return
            prevodi = {}
        za_spomin, znakov = [], 0
        for i, skupina in odseki.items():
            izvirnik = skupina[0].besedilo
            prevod = prevodi.get(i, "")
            znakov += len(izvirnik)
            if not brez_oznak(prevod).strip():
                for s in skupina:
                    s.opozorila.append("Ni prevedeno, ostalo je v angleščini.")
                self._napredek(len(izvirnik) * len(skupina))
                continue
            popravljeno = bool(napake(izvirnik, prevod))
            prevod = popravi(izvirnik, prevod)
            opozorila = []
            if popravljeno:
                opozorila.append("Preveri oblikovanje (krepko, opombe, povezave).")
            if napacen_jezik(izvirnik, prevod):
                opozorila.append("Ta del morda ni v slovenščini.")
            if nepopoln(izvirnik, prevod):
                opozorila.append("Prevod je precej krajši od izvirnika. Preveri, ali kaj manjka.")
            if not opozorila and not zelja:     # dvomljivih prevodov si ne zapomnimo, da jih naslednjič poskusi znova
                za_spomin.append((self._kljuc(izvirnik), prevod))
            for s in skupina:
                s.prevod = prevod
                s.opozorila += opozorila
                self._preveri(s)
            self._napredek(len(izvirnik) * len(skupina))
        self.spomin.pisi(za_spomin)
        with self._zaklep:
            self.znakov += znakov

    def _preveri(self, s: Segment):
        """Kar program preveri sam, brez Clauda: številke, zapis in strokovne izraze."""
        if manjka := manjkajoce_stevilke(s.besedilo, s.prevod):
            s.opozorila.append("Preveri številke: " + ", ".join(manjka[:5]) + ".")
        s.opozorila += opozorila_o_zapisu(s.besedilo, s.prevod)
        s.opozorila += opozorila_o_izrazih(s.besedilo, s.prevod, self.izrazi, self.strokovni)

    # ---------- drugi pregled pomena ----------

    def _drugi_pregled(self, delo: Delo):
        """Teče, ko je prevod že shranjen; če se ustavi, prevod ostane in pregled lahko ponoviš v oknu za pregled."""
        try:
            self.preglej(delo)
        except (Preklicano, NapakaPovezave):
            delo.opozorila.append("Drugi pregled pomena se je ustavil. Ponoviš ga v oknu za pregled z gumbom ···.")

    def preglej(self, delo: Delo, indeksi: list[int] | None = None) -> list[int]:
        """Claude prevod primerja z izvirnikom in dopiše opombe. Ročno popravljenih odstavkov ne pregleduje. Vrne označene vrstice."""
        kateri = range(len(delo.vrstice)) if indeksi is None else indeksi
        skupine: dict[tuple[str, str], list[int]] = {}
        for i in kateri:
            v = delo.vrstice[i]
            if not v.vir and not v.popravljeno and brez_oznak(v.prevod or "").strip():
                skupine.setdefault((brez_oznak(v.izvirnik), brez_oznak(v.prevod)), []).append(i)
        najdeno: dict[tuple[str, str], list[str]] = {}
        svezenj, svezenji, dolzina, prej, zacetek = [], [], 0, "", ""
        for par in skupine:
            if (shranjeno := self.spomin.beri(self._kljuc_pregleda(par))) is not None:
                najdeno[par] = json.loads(shranjeno)
            else:
                if svezenj and (dolzina + len(par[0]) > ZNAKOV_V_PREGLEDU or len(svezenj) >= ODSEKOV_V_SVEZNJU):
                    svezenji.append((svezenj, zacetek))
                    svezenj, dolzina = [], 0
                if not svezenj:
                    zacetek = prej.strip()
                svezenj.append(par)
                dolzina += len(par[0])
            prej = (prej + "\n" + par[0])[-1200:]
        if svezenj:
            svezenji.append((svezenj, zacetek))
        self._skupaj, self._opravljeno = sum(len(p[0]) for s, _ in svezenji for p in s), 0
        oznacene = []
        try:
            if svezenji:
                self._napredek(0, "Preverjam pomen")
                self._pregled_svezenj(*svezenji[0], najdeno)
                self._vzporedno([lambda s=s: self._pregled_svezenj(*s, najdeno) for s in svezenji[1:]])
            self._preveri_preklic()
        finally:                # tudi ob prekinitvi obdržimo, kar je že najdeno
            for par, opombe in najdeno.items():
                for i in skupine[par]:
                    v = delo.vrstice[i]
                    v.opozorila = [o for o in v.opozorila if not o.startswith(PREGLED)] + opombe
                    if opombe:
                        oznacene.append(i)
        if len(najdeno) < len(skupine):
            delo.opozorila.append("Dela besedila v drugem pregledu pomena ni bilo mogoče preveriti.")
        if indeksi is None:
            delo.pregledano = True
            if delo.skeni:
                delo.opozorila.append("Drugi pregled pomena ne zajema skeniranih strani.")
        return sorted(oznacene)

    def _kljuc_pregleda(self, par: tuple[str, str]) -> str:
        return Spomin.kljuc("pregled", RAZLICICA_PREGLEDA, *self.odtis, izrazi_v_besedilu(self.izrazi, par[0]), izrazi_v_besedilu(self.strokovni, par[0]), *par)

    def _pregled_svezenj(self, pari: list[tuple[str, str]], prej: str, najdeno: dict):
        self._preveri_preklic()
        try:
            ugotovitve = self.motor.preglej([{"id": n, "source": en, "translation": sl} for n, (en, sl) in enumerate(pari, 1)], prej)
        except Zavrnjeno:
            if len(pari) > 1:           # sporen je lahko en sam odstavek; ostale vseeno preverimo
                pol = len(pari) // 2
                self._pregled_svezenj(pari[:pol], prej, najdeno)
                self._pregled_svezenj(pari[pol:], "\n".join(en for en, _ in pari[:pol])[-1200:], najdeno)
                return
        else:
            opombe: dict[int, list[str]] = {n: [] for n in range(1, len(pari) + 1)}
            for n, vrsta, razlaga, predlog in ugotovitve:
                if n in opombe and razlaga:
                    opombe[n].append(f"{PREGLED} ({vrsta}): {razlaga}" + (f" Predlog: »{predlog.strip('»«')}«" if predlog else ""))
            with self._zaklep:
                najdeno.update({par: opombe[n] for n, par in enumerate(pari, 1)})
            self.spomin.pisi([(self._kljuc_pregleda(par), json.dumps(opombe[n], ensure_ascii=False)) for n, par in enumerate(pari, 1)])
        self._napredek(sum(len(p[0]) for p in pari), "Preverjam pomen")

    # ---------- skenirane strani ----------

    def _skeni(self, dok, strani: list[int]):
        """Strani beremo po vrsti, ker stavek lahko teče z ene na drugo."""
        konec = ""
        for n in strani:
            self._preveri_preklic()
            with ZAKLEP:
                slika = dok.slika_strani(n)
            kljuc = Spomin.kljuc("stran", *self.odtis, self.izrazi + self.strokovni, Spomin.kljuc(slika.hex()))
            shranjeno = self.spomin.beri(kljuc)
            if shranjeno is not None:
                bloki = json.loads(shranjeno)
            else:
                try:
                    bloki = self.motor.preberi_stran(slika, konec)
                    ni_slovensko = lambda: napacen_jezik("", " ".join([b["text"] for b in bloki] + [c for b in bloki for v in b["rows"] for c in v]))
                    if ni_slovensko():
                        bloki = self.motor.preberi_stran(slika, konec)
                except Zavrnjeno:
                    bloki = [{"kind": "paragraph", "text": f"[Strani {n + 1} ni bilo mogoče prevesti.]", "rows": []}]
                    self.opozorila.append(f"Strani {n + 1} ni bilo mogoče prevesti.")
                else:
                    if ni_slovensko():
                        self.opozorila.append(f"Stran {n + 1} morda ni v slovenščini.")
                    else:
                        self.spomin.pisi([(kljuc, json.dumps(bloki, ensure_ascii=False))])
                self.znakov += ZNAKOV_NA_SKEN
            dok.sken_bloki[n] = bloki
            konec = " ".join(b["text"] for b in bloki)[-600:]
            self._napredek(ZNAKOV_NA_SKEN)
        self.opozorila.append("Skenirane strani so prebrane iz slike. Fotografije in grafi s teh strani niso v Wordovem dokumentu.")


# ---------- prevajanje mimo dokumenta ----------

def _naloga(delo: Delo, motor, spomin: Spomin, preklic) -> Naloga:
    """Enake okoliščine, kot jih je imel prvi prevod."""
    naloga = Naloga(delo.pot, motor, Moznosti(delo.podrocje, delo.navodila), spomin, preklic=preklic)
    naloga.povzetek = delo.povzetek_dokumenta
    naloga.pripravi(delo.podrocje, delo.izrazi, delo.strokovni)
    return naloga


def prevedi_znova(delo: Delo, indeksi: list[int], motor, spomin: Spomin, zelja: str = "", preklic: threading.Event | None = None) -> list[int]:
    """Nov prevod izbranih odstavkov: po novih izrazih v delo.izrazi ali po uporabnikovi želji. Vrne spremenjene vrstice."""
    naloga = _naloga(delo, motor, spomin, preklic)
    skupne = delo.skupne_opombe(delo.enake(*indeksi))
    segmenti = {i: Segment(delo.vrstice[i].izvirnik, delo.vrstice[i].vrsta) for i in indeksi}
    if zelja:
        for i, s in segmenti.items():
            prej = "\n".join(brez_oznak(v.izvirnik) for v in delo.vrstice[max(0, i - 5):i])[-1200:]
            naloga._svezenj([[s]], prej, "The person who ordered the translation was not satisfied with this translation of the segment:\n"
                            f"{brez_oznak(delo.vrstice[i].prevod or '')}\nTranslate it again. Their request: {zelja}")
    else:
        naloga._segmenti(list(segmenti.values()))
    spremenjene = []
    for i, s in segmenti.items():
        if s.prevod is None:
            continue
        for j in delo.enake(i):
            v = delo.vrstice[j]
            v.prevod, v.opozorila, v.popravljeno = s.prevod, list(s.opozorila), bool(zelja)
            spremenjene.append(j)
        if zelja:
            spomin.zapisi_popravek(delo.pot.name, s.besedilo, s.prevod)
    if spremenjene and delo.pregledano and not zelja:
        naloga.preglej(delo, spremenjene)
    if spremenjene:
        zdruzi_opombe(delo.vrstice)
        delo.opomba_naprej([en for en in skupne if en not in delo.skupne_opombe(range(len(delo.vrstice)))])
        delo.neshranjeno = True
        delo.shrani(spomin)
    return sorted(set(spremenjene))


def preveri_pomen(delo: Delo, motor, spomin: Spomin, preklic: threading.Event | None = None) -> list[int]:
    """Drugi pregled že opravljenega prevoda. Vrne označene vrstice."""
    naloga = _naloga(delo, motor, spomin, preklic)
    prej = len(delo.opozorila)
    oznacene = naloga.preglej(delo)
    delo.opozorila = [o for o in delo.opozorila[:prej] if "rugi pregled" not in o and "rugem pregledu" not in o] + delo.opozorila[prej:]
    delo.shrani(spomin)
    return oznacene


def prevedi_besedilo(besedilo: str, motor, moznosti: Moznosti, spomin: Spomin, preklic: threading.Event | None = None) -> tuple[str, list[str]]:
    """Prilepljeno besedilo. Vrne prevod in opozorila."""
    dok = Txt.iz_besedila(besedilo)
    naloga = Naloga(Path("besedilo"), motor, moznosti, spomin, preklic=preklic)
    naloga.pripravi(*naloga._izrazi(dok.segmenti))
    naloga._skupaj = obseg_dokumenta(dok)
    naloga._segmenti(dok.segmenti)
    naloga._preveri_preklic()
    delo = Delo("besedilo", [], [Vrstica.iz_segmenta(s) for s in dok.segmenti], opozorila=naloga.opozorila)
    zdruzi_opombe(delo.vrstice)
    if moznosti.pregled:
        naloga.preglej(delo)
    return dok.sestavi(), list(dict.fromkeys(delo.opozorila + [o for v in delo.vrstice for o in v.opozorila]))


def druge_moznosti(izvirnik: str, prevod: str, od: int, do: int, motor, podrocje="", navodila="", izrazi=(), strokovni=(), povzetek="") -> tuple[tuple[int, int], list[Moznost]]:
    """Kako bi se izbrane besede v prevodu (od, do) še dalo prevesti. Vrne mesto povedi v prevodu in možnosti, ki jih je vanj mogoče vstaviti."""
    motor.pripravi(podrocje, navodila, list(izrazi), list(strokovni), povzetek)
    a, b = poved_okoli(prevod, od, do)
    poved, izbrano = prevod[a:b], prevod[od:do]
    dobre, videne = [], {poved, izbrano.lower()}
    for m in motor.moznosti(izvirnik, prevod, f"{prevod[a:od]}⟦{izbrano}⟧{prevod[do:b]}"):
        if m.besede and m.poved not in videne and m.besede.lower() not in videne and zamenjave(poved, m.poved) and not set("⟦⟧") & set(m.poved):
            videne |= {m.poved, m.besede.lower()}
            dobre.append(m)
    return (a, b), dobre
