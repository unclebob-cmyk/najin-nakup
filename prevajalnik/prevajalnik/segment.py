"""Odsek besedila z oznakami za oblikovanje.

Vsak odstavek dokumenta se modelu pošlje kot besedilo, v katerem
  <g1>…</g1>  pomeni drugače oblikovan del (krepko, povezava, nadpisano …),
  <x1/>       pomeni nekaj, kar ni besedilo (sliko, opombo, enačbo, prelom).
Po prevodu se oznake zamenjajo nazaj z izvirnimi elementi dokumenta.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

OZNAKA = re.compile(r"<g(\d+)>|</g(\d+)>|<x(\d+)/>")
CRKA = re.compile(r"[^\W\d_]{2}", re.U)
SAMO_NASLOV = re.compile(r"^(?:https?://|www\.|doi:|10\.\d{4,}/)\S+$|^\S+@\S+\.\w+$", re.I)


@dataclass
class Segment:
    besedilo: str
    vrsta: str = "paragraph"   # namig modelu: heading, paragraph, table cell, footnote …
    mesto: str = ""            # kje v dokumentu je, za dvojezični pregled
    prevod: str | None = None
    opozorila: list[str] = field(default_factory=list)


def je_za_prevod(besedilo: str) -> bool:
    golo = brez_oznak(besedilo).strip()
    return bool(CRKA.search(golo)) and not SAMO_NASLOV.match(golo)


def brez_oznak(besedilo: str) -> str:
    return OZNAKA.sub("", besedilo)


def razcleni(besedilo: str) -> list:
    """Vrne drevo: niz | ('x', n) | ('g', n, [otroci]). Napačno gnezdenje sproži ValueError."""
    koren: list = []
    sklad = [(None, koren)]
    konec = 0
    for m in OZNAKA.finditer(besedilo):
        if m.start() > konec:
            sklad[-1][1].append(besedilo[konec:m.start()])
        konec = m.end()
        odpri, zapri, prazna = m.groups()
        if odpri:
            vozel = ("g", int(odpri), [])
            sklad[-1][1].append(vozel)
            sklad.append((int(odpri), vozel[2]))
        elif zapri:
            if len(sklad) == 1 or sklad[-1][0] != int(zapri):
                raise ValueError("oznake niso pravilno zaprte")
            sklad.pop()
        else:
            sklad[-1][1].append(("x", int(prazna)))
    if len(sklad) > 1:
        raise ValueError("oznake niso pravilno zaprte")
    if konec < len(besedilo):
        koren.append(besedilo[konec:])
    return koren


def _oznake(besedilo: str) -> tuple[Counter, Counter]:
    g, x = Counter(), Counter()
    for odpri, _, prazna in OZNAKA.findall(besedilo):
        if odpri:
            g[odpri] += 1
        elif prazna:
            x[prazna] += 1
    return g, x


def napake(izvirnik: str, prevod: str) -> list[str]:
    """Napake, zaradi katerih prevoda ni mogoče varno vstaviti v dokument (za ponovni poskus)."""
    if not brez_oznak(prevod).strip():
        return ["translation is empty"]
    vse = []
    try:
        razcleni(prevod)
    except ValueError:
        vse.append("<gN> tags are not properly nested or closed")
    g0, x0 = _oznake(izvirnik)
    g1, x1 = _oznake(prevod)
    if x0 != x1:
        vse.append("every <xN/> tag of the source must appear exactly once")
    if set(g0) != set(g1):
        vse.append("every <gN>…</gN> pair of the source must appear in the translation")
    return vse


def popravi(izvirnik: str, prevod: str) -> str:
    """Zadnja rešitev, če model oznak tudi v drugem poskusu ne vrne prav: nobena slika ali opomba se ne izgubi."""
    g0, x0 = _oznake(izvirnik)
    try:
        razcleni(prevod)
        dobri_g = set(g0)
    except ValueError:
        dobri_g = set()
    videni: set[str] = set()

    def obdrzi(m: re.Match) -> str:
        odpri, zapri, prazna = m.groups()
        if prazna:
            if prazna in x0 and prazna not in videni:
                videni.add(prazna)
                return m.group(0)
            return ""
        return m.group(0) if (odpri or zapri) in dobri_g else ""

    novo = OZNAKA.sub(obdrzi, prevod)
    manjkajo = "".join(f"<x{n}/>" for n in x0 if n not in videni)
    if manjkajo:
        rep = re.search(r"[\s.!?:;]*$", novo)
        novo = novo[:rep.start()] + manjkajo + novo[rep.start():]
    return novo


STEVILO = re.compile(r"\d+(?:[.,\u00a0\u202f ]\d{3})*(?:[.,]\d+)?")


def manjkajoce_stevilke(izvirnik: str, prevod: str) -> list[str]:
    """Številke iz izvirnika, ki jih v prevodu ni (decimalna vejica in pika se štejeta za enaki)."""
    golo = lambda s: re.sub(r"\D", "", s)
    v_prevodu = Counter(golo(s) for s in STEVILO.findall(brez_oznak(prevod)))
    vse = re.sub(r"\D", "", brez_oznak(prevod))
    manjka = []
    for s in STEVILO.findall(brez_oznak(izvirnik)):
        if v_prevodu[golo(s)] > 0:
            v_prevodu[golo(s)] -= 1
        elif golo(s) not in vse:
            manjka.append(s.strip())
    return manjka
