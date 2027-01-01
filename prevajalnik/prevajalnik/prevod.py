"""Potek prevajanja enega dokumenta."""
from __future__ import annotations

import html
import json
import threading
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .claude import MODELI, RAZLICICA_NAVODIL, VZPOREDNO, Preklicano, Zavrnjeno
from .formati import NapakaDatoteke, odpri, prosta_pot
from .segment import Segment, brez_oznak, manjkajoce_stevilke, napacen_jezik, napake, nepopoln, popravi, vsebinske_napake
from .shramba import Spomin, izrazi_v_besedilu

ZNAKOV_V_SVEZNJU = 6000
ODSEKOV_V_SVEZNJU = 60
ZNAKOV_ZA_IZRAZE = 200_000
ZNAKOV_NA_SKEN = 2500


@dataclass
class Moznosti:
    podrocje: str = ""
    navodila: str = ""
    izrazi: list[tuple[str, str]] = field(default_factory=list)      # uporabnikov slovarček
    pdf_izhod: str = "pdf"
    pregled: bool = True
    izhodna_mapa: str = ""


@dataclass
class Rezultat:
    datoteke: list[Path]
    pregled: Path | None
    opozorila: list[str]
    za_preverjanje: int
    znakov: int              # na novo prevedeni znaki (brez spomina)


def obseg_dokumenta(dokument) -> int:
    """Število znakov za prevod; skenirana stran šteje kot povprečna stran."""
    return sum(len(s.besedilo) for s in dokument.segmenti) + ZNAKOV_NA_SKEN * len(getattr(dokument, "skeni", ()))


def oceni(znakov: int, model: str, poraba: dict) -> tuple[float, float]:
    """Okvirna cena v USD (od, do). Ko program pozna dejansko porabo, oceni po njej."""
    m = MODELI[model]
    znano = poraba.get(model)
    if znano and znano[0] > 20_000:
        cena = znakov * znano[1] / znano[0]
        return cena * 0.8, cena * 1.25
    # Slovenščina porabi približno en žeton na 2,3 znaka; model pred odgovorom še nekaj premisli.
    cena = (znakov * 0.35 * m.vhod + znakov * 0.6 * m.izhod) / 1e6 + znakov / ZNAKOV_V_SVEZNJU * 2000 * m.branje / 1e6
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
    """Prevede dokument. javi(faza, delež) in potrdi_izraze(področje, izrazi) kliče iz delovne niti."""

    def __init__(self, pot: Path, motor, moznosti: Moznosti, spomin: Spomin, javi: Callable[[str, float], None] = lambda *_: None,
                 potrdi_izraze: Callable | None = None, preklic: threading.Event | None = None):
        self.pot, self.motor, self.m, self.spomin = Path(pot), motor, moznosti, spomin
        self.javi, self.potrdi_izraze = javi, potrdi_izraze
        self.preklic = preklic or threading.Event()
        self.opozorila: list[str] = []
        self.znakov = 0
        self._zaklep = threading.Lock()

    def _preveri_preklic(self):
        if self.preklic.is_set():
            raise Preklicano

    def zazeni(self) -> Rezultat:
        self.javi("Berem datoteko", 0)
        dok = odpri(self.pot, self.m.pdf_izhod)
        skeni = list(getattr(dok, "skeni", ()))
        if not dok.segmenti and not skeni:
            raise NapakaDatoteke("V datoteki ni besedila za prevod.")
        self._preveri_preklic()
        podrocje, izrazi = self._izrazi(dok)
        self.motor.pripravi(podrocje, self.m.navodila, izrazi)
        self.odtis = (RAZLICICA_NAVODIL, self.motor.model.oznaka, podrocje, self.m.navodila)
        self.izrazi = izrazi
        self._skupaj = obseg_dokumenta(dok)
        self._opravljeno = 0
        if skeni:
            self._skeni(dok, skeni)
        self._segmenti(dok.segmenti)
        self._preveri_preklic()
        self.javi("Sestavljam dokument", 1)
        mapa = Path(self.m.izhodna_mapa) if self.m.izhodna_mapa and Path(self.m.izhodna_mapa).is_dir() else self.pot.parent
        ime = f"{self.pot.stem} (slovensko)"
        datoteke = dok.shrani(mapa, ime)
        za_preverjanje = [s for s in dok.segmenti if s.opozorila]
        pregled = self._pregled(dok, mapa, ime) if self.m.pregled and dok.segmenti else None
        return Rezultat(datoteke, pregled, dok.opozorila + self.opozorila, len(za_preverjanje), self.znakov)

    # ---------- izrazi ----------

    def _izrazi(self, dok) -> tuple[str, list[tuple[str, str]]]:
        besedilo = "\n".join(brez_oznak(s.besedilo) for s in dok.segmenti)
        moji = izrazi_v_besedilu(self.m.izrazi, besedilo)
        podrocje = self.m.podrocje
        if len(besedilo) < 1500:
            return podrocje, moji               # za prosojnico ali dopis se iskanje izrazov ne splača
        self.javi("Iščem strokovne izraze", 0)
        vzorec = _vzorec(dok.segmenti)
        kljuc = Spomin.kljuc("izrazi", RAZLICICA_NAVODIL, self.motor.model.oznaka, self.m.podrocje, self.m.navodila, vzorec)
        shranjeno = self.spomin.beri(kljuc)
        if shranjeno:
            najdeno, predlogi = json.loads(shranjeno)
        else:
            self.motor.pripravi(podrocje, self.m.navodila, moji)
            try:
                najdeno, predlogi = self.motor.izrazi(vzorec)
            except Zavrnjeno:
                najdeno, predlogi = "", []
                self.opozorila.append("Seznama strokovnih izrazov ni bilo mogoče pripraviti, zato preveri enotnost izrazov.")
            else:
                self.spomin.pisi([(kljuc, json.dumps([najdeno, predlogi], ensure_ascii=False))])
        podrocje = podrocje or najdeno
        znani = {en.lower() for en, _ in moji}
        predlogi = [(en, sl) for en, sl in predlogi if en.lower() not in znani]
        if self.potrdi_izraze:
            self.javi("Čakam na pregled izrazov", 0)
            odgovor = self.potrdi_izraze(podrocje, predlogi)
            if odgovor is None:
                raise Preklicano
            predlogi = odgovor
            potrjeni = {en.lower() for en, _ in predlogi}
            moji = [(en, sl) for en, sl in moji if en.lower() not in potrjeni]
        return podrocje, sorted(moji + [tuple(p) for p in predlogi])

    # ---------- odseki ----------

    def _kljuc(self, besedilo: str) -> str:
        return Spomin.kljuc(*self.odtis, izrazi_v_besedilu(self.izrazi, brez_oznak(besedilo)), besedilo)

    def _napredek(self, znakov: int):
        with self._zaklep:
            self._opravljeno += znakov
            delez = min(1.0, self._opravljeno / max(1, self._skupaj))
        self.javi("Prevajam", delez)

    def _segmenti(self, segmenti: list[Segment]):
        enaki: dict[str, list[Segment]] = {}
        for s in segmenti:
            enaki.setdefault(s.besedilo, []).append(s)
        svezenj, svezenji, dolzina, prej, zacetek = [], [], 0, "", ""
        for besedilo, skupina in enaki.items():
            shranjeno = self.spomin.beri(self._kljuc(besedilo))
            if shranjeno is not None:
                for s in skupina:
                    s.prevod = shranjeno
                    self._preveri_stevilke(s)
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
        with ThreadPoolExecutor(VZPOREDNO) as bazen:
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

    def _svezenj(self, skupine: list[list[Segment]], prej: str):
        self._preveri_preklic()
        odseki = {i: sk for i, sk in enumerate(skupine, 1)}
        v_json = lambda ids: [{"id": i, "kind": odseki[i][0].vrsta, "text": odseki[i][0].besedilo} for i in ids]
        try:
            prevodi = self.motor.prevedi(v_json(odseki), prej)
            vse_napake = lambda i, prevod: napake(odseki[i][0].besedilo, prevod) + vsebinske_napake(odseki[i][0].besedilo, prevod)
            slabi = {i: n for i in odseki if (n := vse_napake(i, prevodi.get(i, "")))}
            if slabi:
                self._preveri_preklic()
                opis = "; ".join(f"id {i}: {', '.join(n)}" for i, n in slabi.items())
                try:
                    popravki = self.motor.prevedi(v_json(slabi), prej, f"A previous attempt at these segments had these errors, so take care to avoid them: {opis}")
                except Zavrnjeno:
                    popravki = {}
                for i in slabi:
                    if popravki.get(i) and len(vse_napake(i, popravki[i])) <= len(slabi[i]):
                        prevodi[i] = popravki[i]
        except Zavrnjeno:
            if len(skupine) > 1:
                # Sporen ali predolg je lahko en sam odstavek; razpolovimo in rešimo ostale.
                pol = len(skupine) // 2
                self._svezenj(skupine[:pol], prej)
                self._svezenj(skupine[pol:], "\n".join(brez_oznak(s[0].besedilo) for s in skupine[:pol])[-1200:])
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
            if not opozorila:           # dvomljivih prevodov si ne zapomnimo, da jih naslednjič poskusi znova
                za_spomin.append((self._kljuc(izvirnik), prevod))
            for s in skupina:
                s.prevod = prevod
                s.opozorila += opozorila
                self._preveri_stevilke(s)
            self._napredek(len(izvirnik) * len(skupina))
        self.spomin.pisi(za_spomin)
        with self._zaklep:
            self.znakov += znakov

    @staticmethod
    def _preveri_stevilke(s: Segment):
        if manjka := manjkajoce_stevilke(s.besedilo, s.prevod):
            s.opozorila.append("Preveri številke: " + ", ".join(manjka[:5]))

    # ---------- skenirane strani ----------

    def _skeni(self, dok, strani: list[int]):
        """Strani beremo po vrsti, ker stavek lahko teče z ene na drugo."""
        konec = ""
        for n in strani:
            self._preveri_preklic()
            slika = dok.slika_strani(n)
            kljuc = Spomin.kljuc("stran", *self.odtis, sorted(self.izrazi), Spomin.kljuc(slika.hex()))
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

    # ---------- dvojezični pregled ----------

    def _pregled(self, dok, mapa: Path, ime: str) -> Path:
        vrstice, zadnje = [], None
        for s in dok.segmenti:
            if s.mesto != zadnje:
                vrstice.append(f'<tr class="m"><th colspan="2">{html.escape(s.mesto or "Besedilo")}</th></tr>')
                zadnje = s.mesto
            opomba = f'<p class="o">{html.escape(" ".join(dict.fromkeys(s.opozorila)))}</p>' if s.opozorila else ""
            vrstice.append(f'<tr{" class=p" if s.opozorila else ""}><td lang="en">{html.escape(brez_oznak(s.besedilo))}</td>'
                           f'<td>{html.escape(brez_oznak(s.prevod or ""))}{opomba}</td></tr>')
        stevilo = sum(bool(s.opozorila) for s in dok.segmenti)
        izrazi = "".join(f"<tr><td lang=en>{html.escape(en)}</td><td>{html.escape(sl)}</td></tr>" for en, sl in self.izrazi)
        pot = prosta_pot(mapa, f"{ime} – pregled", ".html")
        pot.write_text(PREGLED.format(
            naslov=html.escape(self.pot.name), vrstice="\n".join(vrstice), stevilo=stevilo,
            izrazi=f"<details><summary>Uporabljeni strokovni izrazi ({len(self.izrazi)})</summary><table>{izrazi}</table></details>" if izrazi else "",
        ), encoding="utf-8")
        return pot


PREGLED = """<!DOCTYPE html>
<html lang="sl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Pregled prevoda: {naslov}</title>
<style>
:root{{color-scheme:light dark;--c:#1f2933;--b:#fff;--r:#d9dee4;--m:#f2f4f7;--p:#fff4d6}}
@media(prefers-color-scheme:dark){{:root{{--c:#e6e9ed;--b:#16191d;--r:#343a42;--m:#22272e;--p:#3d3317}}}}
body{{font:16px/1.5 system-ui,sans-serif;color:var(--c);background:var(--b);max-width:1100px;margin:0 auto;padding:24px 16px}}
h1{{font-size:22px}} table{{border-collapse:collapse;width:100%;table-layout:fixed;margin:12px 0}}
td,th{{border:1px solid var(--r);padding:8px 10px;text-align:left;vertical-align:top;overflow-wrap:anywhere}}
.m th{{background:var(--m)}} .p td{{background:var(--p)}} .o{{margin:6px 0 0;font-weight:600;font-size:14px}}
.samo tr:not(.p){{display:none}} summary{{cursor:pointer}}
</style></head><body>
<h1>{naslov}: izvirnik in prevod</h1>
<p>Vrstic za preverjanje: {stevilo}. <label><input type="checkbox" onchange="document.getElementById('t').classList.toggle('samo',this.checked)"> Pokaži samo te</label></p>
{izrazi}
<table id="t">{vrstice}</table>
</body></html>"""
