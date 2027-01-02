"""Kako je bil izraz že preveden: iskanje po vseh shranjenih prevodih."""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass

from .preverjanje import osnove
from .segment import za_branje
from .shramba import Spomin, vzorec_izraza

NAJVEC = 200
KRAJSE_BESEDILO = "Krajše besedilo"


@dataclass(frozen=True)
class Zadetek:
    en: str
    sl: str
    ime: str            # datoteka ali »Krajše besedilo«
    dan: str
    id_dela: str        # prazno za krajše besedilo
    vrstica: int


def vzorca(iskano: str) -> tuple[str, str]:
    """Regularna izraza za izvirnik in prevod. Slovenske besede najde v vseh sklonih, angleške tudi v množini."""
    besede = re.findall(r"\w+", iskano.lower())
    sl = r"\W+".join(f"(?:{'|'.join(map(re.escape, osnove(b)))})" + (r"\w*" if len(b) > 2 else r"(?!\w)") for b in besede)
    return f"{vzorec_izraza(' '.join(iskano.split())).pattern}|(?<!\\w){re.escape(' '.join(iskano.split()).lower())}", rf"(?<!\w){sl}"


def poisci(spomin: Spomin, iskano: str, preklic: threading.Event | None = None) -> list[Zadetek]:
    """Najnovejši prevodi najprej; enak odstavek je na seznamu samo enkrat."""
    if not re.search(r"\w{2}", iskano):
        return []
    v_en, v_sl = (re.compile(v, re.I) for v in vzorca(iskano))
    zadetki, videni = [], set()

    def preveri(en, sl, *kje):
        if (v_en.search(en) or v_sl.search(sl)) and (en, sl) not in videni:
            videni.add((en, sl))
            zadetki.append(Zadetek(en, sl, *kje))
    for id_dela, povzetek in spomin.dela():
        if preklic and preklic.is_set() or len(zadetki) >= NAJVEC:
            break
        for n, v in enumerate((spomin.delo(id_dela) or {}).get("vrstice", ())):
            if v["prevod"] and not v["vir"]:
                preveri(za_branje(v["izvirnik"]), za_branje(v["prevod"]), re.split(r"[\\/]", povzetek["pot"])[-1], povzetek["dan"], id_dela, n)
    for _, dan, en, sl in spomin.besedila():
        vrstice = [[v for v in b.split("\n") if v.strip()] for b in (en, sl)]
        for par in zip(*vrstice) if len(vrstice[0]) == len(vrstice[1]) else [(en, sl)]:
            preveri(*par, KRAJSE_BESEDILO, dan, "", 0)
    return zadetki[:NAJVEC]
