"""Ali prevod uporablja dogovorjene strokovne izraze. Deluje na računalniku, brez klicev Claudu."""
from __future__ import annotations

import re
from functools import lru_cache

from .segment import brez_oznak
from .shramba import vzorec_izraza
from .stroka import druge_oblike

BESEDA = re.compile(r"[^\W\d_]+")
NEPOLNE = frozenset("pri kot med pred brez pod nad ali ter".split())       # predlogi in vezniki; krajših od treh črk sploh ne gledamo
SAMOGLASNIKI = "aeiou"


@lru_cache(4096)
def _osnove(beseda: str) -> tuple[str, ...]:
    """Začetki, ki jih imajo vse oblike besede: odpornost → odporn(ostjo), motnja → motn(je), moten(j), vzorec → vzor(ca)."""
    n = len(beseda)
    if n <= 4:
        return (beseda[:-1] if n > 2 and beseda[-1] in SAMOGLASNIKI else beseda,)
    osnove = [beseda[:4 if n <= 6 else round(n * 0.67)]]
    if m := re.fullmatch(r"(.+?[^aeiou])([^aeiouj]j?|j)[aeo]", beseda):      # motnja → motenj, pismo → pisem
        osnove.append(f"{m[1]}e{m[2]}")
    if m := re.fullmatch(r"(.+[^aeiou])e([^aeiou])", beseda):               # misel → misli, odrasel → odrasli
        osnove.append(m[1] + m[2])
    return tuple(osnove)


@lru_cache(4096)
def _moznosti(sl: str) -> tuple[tuple[str, ...], ...]:
    """Besede izraza; kadar jih je navedenih več (»tesnoba, anksioznost« ali »udeleženec/udeleženka«), zadošča ena možnost."""
    izhod = []
    for del_izraza in re.split(r"[/,;]|\s+ali\s+", re.sub(r"\([^)]*\)", " ", sl.lower())):
        vse = BESEDA.findall(del_izraza)
        polne = tuple(b for b in vse if len(b) > 2 and b not in NEPOLNE) or tuple(vse)
        if polne:
            izhod.append(polne)
    return tuple(izhod)


def uporabljen(sl: str, prevod: str) -> bool:
    """Ali je slovenski izraz v prevodu, v katerem koli sklonu in vrstnem redu besed."""
    besede = set(BESEDA.findall(prevod.lower()))
    moznosti = _moznosti(sl)
    return not moznosti or any(all(any(b.startswith(_osnove(i)) for b in besede) for i in izraz) for izraz in moznosti)


def _mesta(en: str, besedilo: str) -> list[tuple[int, int]]:
    """Kje je izraz; zloženk, v katerih pomeni kaj drugega (peer v peer-reviewed), ne štejemo."""
    return [m.span() for m in vzorec_izraza(en).finditer(besedilo)
            if not re.match(r"[-\u2010\u2011]\w", besedilo[m.end():]) and not re.search(r"\w[-\u2010\u2011]$", besedilo[:m.start()])]


def opozorila_o_izrazih(izvirnik: str, prevod: str, izrazi, strokovni) -> list[str]:
    """izrazi so s seznama za ta dokument ali iz slovarčka, strokovni so vgrajeni in veljajo, kadar ustrezajo pomenu."""
    besedilo, prevod = brez_oznak(izvirnik).lower(), brez_oznak(prevod)
    zasedeno: list[tuple[int, int]] = []
    najdeni = []
    # Daljši izraz ima prednost: v »anxiety disorder« ne iščemo še posebej prevoda za »anxiety«.
    for en, sl, obvezen in sorted([(*i, True) for i in izrazi] + [(*i, False) for i in strokovni], key=lambda i: -len(i[0])):
        if en[:3].lower() not in besedilo:
            continue
        prosta = [(a, b) for a, b in _mesta(en, besedilo) if not any(a < d and c < b for c, d in zasedeno)]
        if prosta:
            zasedeno += prosta
            najdeni.append((en, sl, obvezen))
    moji = [(en, sl) for en, sl in izrazi if uporabljen(sl, prevod)]
    opozorila = []
    for en, sl, obvezen in najdeni:
        if uporabljen(sl, prevod):
            continue
        if obvezen:
            opozorila.append(f"Izraz s seznama ni uporabljen: {en} → {sl}.")
        elif any(uporabljen(oblika, prevod) for oblika in druge_oblike().get(en, ())):
            continue
        elif not any(vzorec_izraza(moj).search(en.lower()) for moj, _ in moji):     # »socialna tesnoba«, če je v slovarčku anxiety → tesnoba
            opozorila.append(f"Preveri izraz: za {en} je v stroki običajno {sl}.")
    return opozorila
