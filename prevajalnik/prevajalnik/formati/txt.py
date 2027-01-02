"""Navadno besedilo: odstavki so ločeni s prazno vrstico ali pa je vsaka vrstica svoj odstavek."""
from __future__ import annotations

import re
from pathlib import Path

from ..segment import Segment, je_za_prevod
from ..stevilke import v_tabeli
from . import prosta_pot


class Txt:
    opis = "besedilo"

    def __init__(self, pot: Path):
        surovo = pot.read_bytes()
        for kodiranje in ("utf-8-sig", "utf-16" if surovo[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8", "cp1252", "latin-1"):
            try:
                besedilo = surovo.decode(kodiranje)
                break
            except UnicodeDecodeError:
                continue
        self._razdeli(besedilo)

    @classmethod
    def iz_besedila(cls, besedilo: str) -> Txt:
        dok = cls.__new__(cls)
        dok._razdeli(besedilo)
        return dok

    def _razdeli(self, besedilo: str):
        besedilo = besedilo.replace("\r\n", "\n").replace("\r", "\n")
        vrstice = [v for v in besedilo.split("\n") if v.strip()]
        # Besedilo, ročno prelomljeno pri stalni širini, sestavimo v odstavke.
        prelomljeno = "\n\n" in besedilo and vrstice and sorted(map(len, vrstice))[len(vrstice) * 9 // 10] <= 100
        self._deli = re.split(r"(\n\s*\n)" if prelomljeno else r"(\n+)", besedilo)
        self._mesta: dict[int, Segment] = {}
        for i, del_ in enumerate(self._deli):
            if je_za_prevod(del_):
                self._mesta[i] = Segment(re.sub(r"\s*\n\s*", " ", del_.strip()))
        # Zaporedne vrstice s samimi številkami so stolpec ali del tabele. Številka sama zase je lahko številka poglavja.
        skupina: list[int] = []
        for i, del_ in enumerate(self._deli + ["konec"]):
            if i < len(self._deli) and i not in self._mesta:
                skupina += [i] * bool(del_.strip())
                continue
            celice = [re.split(r"(\t| {2,}|\|)", self._deli[n]) for n in skupina]
            if sum(map(len, celice)) > 1:
                for (v, s), novo in v_tabeli(celice).items():
                    celice[v][s] = novo
                for n, c in zip(skupina, celice):
                    self._deli[n] = "".join(c)
            skupina = []
        self.segmenti = list(self._mesta.values())
        self.opozorila: list[str] = []

    def sestavi(self) -> str:
        return "".join(self._mesta[i].prevod or d if i in self._mesta else d for i, d in enumerate(self._deli))

    def shrani(self, mapa: Path, ime: str) -> list[Path]:
        pot = prosta_pot(mapa, ime, ".txt")
        pot.write_text(self.sestavi(), encoding="utf-8-sig", newline="\r\n")
        return [pot]
