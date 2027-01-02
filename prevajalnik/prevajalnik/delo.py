"""Opravljen prevod: odstavki za pregled, ročni popravki in ponovni zapis v dokument."""
from __future__ import annotations

import html
import shutil
import tempfile
from dataclasses import asdict, dataclass, field, fields
from datetime import date
from pathlib import Path
from uuid import uuid4

from .formati import PRIPIS, ZAKLEP, NapakaDatoteke, odpri, prosta_pot
from .preverjanje import OPOMBA_IZRAZ, opozorila_o_izrazih, uporabljen, zdruzi_opombe
from .segment import Segment, brez_oznak, popravi
from .shramba import Spomin, zapisi_celo


PREGLED = "Drugi pregled"           # začetek opozoril, ki jih napiše drugi pregled pomena


@dataclass
class Vrstica:
    izvirnik: str
    prevod: str | None = None
    mesto: str = ""
    vrsta: str = "paragraph"
    opozorila: list[str] = field(default_factory=list)
    vir: bool = False
    popravljeno: bool = False

    @classmethod
    def iz_segmenta(cls, s: Segment) -> Vrstica:
        return cls(s.besedilo, s.prevod, s.mesto, s.vrsta, list(s.opozorila), s.vir, s.popravljeno)

    @property
    def opombe(self) -> list[str]:
        """Ugotovitve drugega pregleda brez uvodne oznake."""
        return [o.split(": ", 1)[1] for o in dict.fromkeys(self.opozorila) if o.startswith(PREGLED)]


@dataclass
class Delo:
    pot: Path
    datoteke: list[Path]
    vrstice: list[Vrstica]
    pdf_izhod: str = "pdf"
    podrocje: str = ""
    navodila: str = ""
    izrazi: list[tuple[str, str]] = field(default_factory=list)
    strokovni: list[tuple[str, str]] = field(default_factory=list)
    skeni: dict[int, list] = field(default_factory=dict)
    opozorila: list[str] = field(default_factory=list)
    cena: float = 0.0
    pregledano: bool = False                                    # drugi pregled pomena je opravljen
    dan: str = field(default_factory=lambda: date.today().isoformat())
    neshranjeno: bool = False                                   # popravki, ki še niso v dokumentu
    odtisi: list[list[int]] = field(default_factory=list)       # čas in velikost datotek, kot jih je zapisal program
    povzetek_dokumenta: str = ""                                # za prevajalca, v angleščini
    # Wordove datoteke za pregled po oznaki izvoza: za vsako vrstico besedilo ob izvozu in za njim tisto iz zadnjega uvoza.
    izvozi: dict[str, dict[int, list[str]]] = field(default_factory=dict)
    uvozeno: dict[str, str] = field(default_factory=dict)       # oznaka izvoza in pot datoteke, ki je bila nazadnje uvožena
    id: str = field(default_factory=lambda: uuid4().hex)

    def __post_init__(self):
        self.pot, self.datoteke = Path(self.pot), [Path(d) for d in self.datoteke]
        self.izrazi, self.strokovni = [tuple(i) for i in self.izrazi], [tuple(i) for i in self.strokovni]
        self.odtisi = self.odtisi or [_odtis(d) for d in self.datoteke]

    # ---------- shranjevanje v programu ----------

    def shrani(self, spomin: Spomin):
        podatki = {f.name: getattr(self, f.name) for f in fields(self)}
        podatki.update(pot=str(self.pot), datoteke=[str(d) for d in self.datoteke], vrstice=[asdict(v) for v in self.vrstice])
        spomin.zapisi_delo(self.id, self.povzetek(), podatki)

    def povzetek(self) -> dict:
        """Kar potrebuje kartica na seznamu, da ob zagonu ni treba brati celih prevodov."""
        return {"pot": str(self.pot), "datoteke": [str(d) for d in self.datoteke], "opozorila": self.opozorila, "cena": self.cena, "dan": self.dan,
                "neshranjeno": self.neshranjeno, "pregledano": self.pregledano, "za_preverjanje": self.za_preverjanje, "za_pregled": bool(self.vrstice)}

    @classmethod
    def nalozi(cls, spomin: Spomin, id: str) -> Delo | None:
        if not (podatki := spomin.delo(id)):
            return None
        podatki["vrstice"] = [Vrstica(**v) for v in podatki["vrstice"]]
        podatki["skeni"] = {int(n): b for n, b in podatki["skeni"].items()}
        podatki["izvozi"] = {oznaka: {int(n): [b] if isinstance(b, str) else b for n, b in vse.items()} for oznaka, vse in podatki.get("izvozi", {}).items()}
        return cls(**podatki)

    # ---------- pregled ----------

    @property
    def za_preverjanje(self) -> int:
        return sum(bool(v.opozorila) for v in self.vrstice)

    def enake(self, *indeksi: int) -> list[int]:
        """Odstavki in vse njihove ponovitve (glave strani, celice tabel)."""
        izvirniki = {self.vrstice[i].izvirnik for i in indeksi}
        return [j for j, v in enumerate(self.vrstice) if v.izvirnik in izvirniki]

    def popravi(self, i: int, prevod: str, spomin: Spomin) -> list[int]:
        """Uporabnikov prevod odstavka. Velja za vse enake odstavke in ostane tudi, če dokument prevedeš znova."""
        return self.popravi_vec({i: prevod}, spomin)

    def popravi_vec(self, prevodi: dict[int, str], spomin: Spomin, pripombe: dict[int, list[str]] | None = None) -> list[int]:
        """Več popravkov hkrati in pripombe, ki jih je treba še pregledati. Vrne vrstice z novim prevodom."""
        spremenjene, popravljeni = [], set()
        for i, prevod in prevodi.items():
            izvirnik = self.vrstice[i].izvirnik
            prevod = popravi(izvirnik, prevod)
            popravljeni |= {en for en, sl in self.skupne_opombe([i]).items() if uporabljen(sl, brez_oznak(prevod))}
            for j in self.enake(i):
                v = self.vrstice[j]
                v.prevod, v.popravljeno, v.opozorila = prevod, True, []
                spremenjene.append(j)
            spomin.zapisi_popravek(self.pot.name, izvirnik, prevod)
        self.opomba_naprej(popravljeni)
        for i, opombe in (pripombe or {}).items():
            self.vrstice[i].opozorila = self.vrstice[i].opozorila + opombe
        self.neshranjeno = self.neshranjeno or bool(spremenjene)
        self.shrani(spomin)
        return sorted(spremenjene)

    def skupne_opombe(self, indeksi) -> dict[str, str]:
        """Izrazi iz opomb pri teh odstavkih, ki veljajo tudi za druge odstavke."""
        return {m[1]: m[2] for j in indeksi for o in self.vrstice[j].opozorila if (m := OPOMBA_IZRAZ.fullmatch(o)) and m[3]}

    def opomba_naprej(self, izrazi):
        """Kdor v prvem odstavku izraz popravi na običajnega, ga želi tudi v ostalih, zato gre skupna opomba k naslednjemu. Če odstavek samo potrdi, je ni več."""
        if not izrazi:
            return
        for v in self.vrstice:
            if not v.popravljeno and any(en[:3].lower() in v.izvirnik.lower() for en in izrazi):
                v.opozorila = v.opozorila + [o for o in opozorila_o_izrazih(v.izvirnik, v.prevod or "", self.izrazi, self.strokovni)
                                             if (m := OPOMBA_IZRAZ.fullmatch(o)) and m[1] in izrazi and o not in v.opozorila]
        zdruzi_opombe(self.vrstice)

    def potrdi(self, indeksi: list[int], spomin: Spomin) -> list[int]:
        """Odstavki so pregledani in v redu."""
        enake = self.enake(*indeksi)
        for j in enake:
            self.vrstice[j].opozorila = []
        self.shrani(spomin)
        return enake

    def obnovi(self, prej: dict[int, Vrstica], neshranjeno: bool, spomin: Spomin):
        """Razveljavi zadnjo spremembo: vrne odstavke, kakršni so bili pred njo."""
        for j, v in prej.items():
            zdaj, self.vrstice[j] = self.vrstice[j], v
            if (zdaj.prevod, zdaj.popravljeno) != (v.prevod, v.popravljeno):        # pri sami potrditvi se popravki niso spremenili
                spomin.zapisi_popravek(self.pot.name, v.izvirnik, v.prevod if v.popravljeno else None)
        self.neshranjeno = neshranjeno
        self.shrani(spomin)

    # ---------- dokument ----------

    def zapisi(self, spomin: Spomin) -> bool:
        """Popravke vpiše v prevedeno datoteko. Vrne False, če je nastala nova, ker si prejšnjo medtem spreminjal drugje."""
        with ZAKLEP:
            dok = odpri(self.pot, self.pdf_izhod)
            if [s.besedilo for s in dok.segmenti] != [v.izvirnik for v in self.vrstice]:
                raise NapakaDatoteke("Izvirna datoteka se je po prevodu spremenila ali pa jo je prevedla starejša različica programa, zato "
                                     "popravkov ni mogoče vpisati. Klikni Prevedi znova; že prevedeno besedilo in tvoji popravki se bodo upoštevali.")
            for s, v in zip(dok.segmenti, self.vrstice):
                s.prevod = v.prevod
            if self.skeni:
                dok.sken_bloki.update(self.skeni)
            mapa = self.datoteke[0].parent
            if not mapa.is_dir():
                raise NapakaDatoteke(f"Mape {mapa} ni več. Klikni Prevedi znova; tvoji popravki se bodo upoštevali.")
            nedotaknjene = all(not d.exists() or _odtis(d) == o for d, o in zip(self.datoteke, self.odtisi))
            with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as zacasna:
                nove = dok.shrani(Path(zacasna), "prevod")
                if nedotaknjene:
                    cilji = self.datoteke
                else:               # sprememb, ki si jih naredil v Wordu, ne prepišemo
                    cilji = [prosta_pot(mapa, self.pot.stem + PRIPIS, n.suffix) for n in nove]
                try:
                    for nova, cilj in zip(nove, cilji):
                        zapisi_celo(cilj, lambda p, nova=nova: shutil.copyfile(nova, p))
                except PermissionError as e:
                    raise NapakaDatoteke(f"Datoteka {cilj.name} je odprta v drugem programu. Zapri jo in poskusi znova.") from e
        self.datoteke, self.neshranjeno = list(cilji), False
        self.odtisi = [_odtis(d) for d in self.datoteke]
        self.shrani(spomin)
        return nedotaknjene

    def primerjava(self) -> str:
        """Stran HTML z izvirnikom in prevodom drug ob drugem."""
        e = html.escape
        vrstice, zadnje = [], None
        for v in self.vrstice:
            if v.vir:
                continue
            if v.mesto != zadnje:
                vrstice.append(f'<tr class="m"><th colspan="2">{e(v.mesto or "Besedilo")}</th></tr>')
                zadnje = v.mesto
            opomba = f'<p class="o">{e(" ".join(dict.fromkeys(v.opozorila)))}</p>' if v.opozorila else ""
            vrstice.append(f'<tr{" class=p" if v.opozorila else ""}><td lang="en">{e(brez_oznak(v.izvirnik))}</td>'
                           f'<td>{e(brez_oznak(v.prevod or ""))}{opomba}</td></tr>')
        vsi = sorted(self.izrazi + self.strokovni, key=lambda i: i[0].lower())
        izrazi = "".join(f"<tr><td lang=en>{e(en)}</td><td>{e(sl)}</td></tr>" for en, sl in vsi)
        return PRIMERJAVA.format(
            naslov=e(self.pot.name), vrstice="\n".join(vrstice), stevilo=self.za_preverjanje,
            izrazi=f"<details><summary>Uporabljeni strokovni izrazi ({len(vsi)})</summary><table>{izrazi}</table></details>" if izrazi else "")


def _odtis(pot: Path) -> list[int]:
    try:
        st = pot.stat()
    except OSError:
        return [0, 0]
    return [st.st_mtime_ns, st.st_size]


PRIMERJAVA = """<!DOCTYPE html>
<html lang="sl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Primerjava: {naslov}</title>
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
