"""Branje in zapisovanje datotek. Vsak razred ima .segmenti (za prevod) in .shrani(mapa, ime)."""
from __future__ import annotations

import re
import threading
from pathlib import Path

ZAKLEP = threading.RLock()      # knjižnica za PDF ne dovoli dela v več nitih hkrati; drži ga, kdor bere ali zapisuje dokument


PRIPIS = " (slovensko)"         # dodatek k imenu prevedene datoteke
OBA_JEZIKA, PREGLED_V_WORDU, PRIMERJAVA = "angleško in slovensko", "pregled", "primerjava"     # kar lahko shraniš v oknu za pregled
IZDELEK = re.compile(rf"(?:{re.escape(PRIPIS)}| – (?:{OBA_JEZIKA}|{PREGLED_V_WORDU}|{PRIMERJAVA}))(?: \d+)?$")


class NapakaDatoteke(Exception):
    """Sporočilo je napisano za uporabnika."""


KONCNICE = {
    ".docx": "word", ".docm": "word",
    ".pptx": "powerpoint", ".pptm": "powerpoint", ".ppsx": "powerpoint",
    ".pdf": "pdf",
    ".epub": "epub",
    ".txt": "txt",
}
STARE = {
    ".doc": "Datoteko odpri v Wordu in jo shrani kot .docx.",
    ".rtf": "Datoteko odpri v Wordu in jo shrani kot .docx.",
    ".odt": "Datoteko odpri v Wordu in jo shrani kot .docx.",
    ".ppt": "Datoteko odpri v PowerPointu in jo shrani kot .pptx.",
    ".odp": "Datoteko odpri v PowerPointu in jo shrani kot .pptx.",
    ".mobi": "Knjigo s programom Calibre pretvori v EPUB.",
    ".azw": "Knjigo s programom Calibre pretvori v EPUB.",
    ".azw3": "Knjigo s programom Calibre pretvori v EPUB.",
}


def je_izdelek(pot: Path) -> bool:
    """Datoteka, ki jo je naredil ta program; ob dodajanju cele mape je ne ponudi v prevod."""
    return bool(IZDELEK.search(pot.stem))


def odpri(pot: str | Path, pdf_izhod: str = "pdf"):
    from ..segment import oznaci_literaturo
    dok = _odpri(Path(pot), pdf_izhod)
    dok.literatura = oznaci_literaturo(dok.segmenti)
    return dok


def _odpri(pot: Path, pdf_izhod: str):
    koncnica = pot.suffix.lower()
    if koncnica in STARE:
        raise NapakaDatoteke(f"Oblika {koncnica} ni podprta. {STARE[koncnica]}")
    vrsta = KONCNICE.get(koncnica)
    if not vrsta:
        raise NapakaDatoteke(f"Oblika {koncnica or 'brez končnice'} ni podprta. "
                             "Podprte so Word (.docx), PowerPoint (.pptx), PDF, EPUB in TXT.")
    if not pot.is_file():
        raise NapakaDatoteke("Datoteke ni več na tem mestu.")
    try:
        with open(pot, "rb"):
            pass
    except PermissionError as e:
        raise NapakaDatoteke("Datoteke ni mogoče odpreti. Če je odprta v drugem programu, jo tam zapri in poskusi znova.") from e
    if vrsta in ("word", "powerpoint"):
        from .office import Office
        return Office(pot, vrsta)
    if vrsta == "epub":
        from .epub import Epub
        return Epub(pot)
    if vrsta == "pdf":
        from .pdf import Pdf
        return Pdf(pot, pdf_izhod)
    from .txt import Txt
    return Txt(pot)


def prosta_pot(mapa: Path, ime: str, koncnica: str) -> Path:
    """Ime, ki ne prepiše nobene obstoječe datoteke. Predolgo skrajša, ker Windows poti nad 260 znakov ne sprejme."""
    najvec = max(24, min(180, 245 - len(str(mapa)) - len(koncnica)))
    if len(ime) > najvec:
        konec = PRIPIS if ime.endswith(PRIPIS) else ""
        ime = ime[:najvec - len(konec) - 1].rstrip(" .,-") + "…" + konec
    pot = mapa / f"{ime}{koncnica}"
    n = 2
    while pot.exists():
        pot = mapa / f"{ime} {n}{koncnica}"
        n += 1
    return pot
