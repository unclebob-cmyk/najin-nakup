"""Slovenski zapis številk v tabelah: 18.42 → 18,42 in 1,204 → 1.204.

Celic, v katerih so samo številke, ne pošiljamo v prevod, zato jih preoblikujemo tukaj. Vsak znak ostane na svojem mestu
(zamenja se samo ločilo), zato oblikovanja celice ni treba sestavljati na novo.
"""
from __future__ import annotations

import re

from .segment import SAMO_NASLOV

NIZ = re.compile(r"(?<![^\W_])(?:\d|[.,](?=\d))+")           # Q1.2 in v2.0 sta oznaki, ne številki
DECIMALNO = re.compile(r"\d*\.\d+")
SEZNAM = re.compile(r"\d*\.\d+(?:,\d*\.\d+)+")               # 0.12,0.45
TISOCICE = re.compile(r"[1-9]\d{0,2}(?:,\d{3})+(?:\.\d+)?")
Z_VEJICO = re.compile(r"\d+,(?:\d{1,2}|\d{4,})|0,\d+")       # decimalna vejica že v izvirniku
MED_STEVILKAMA = re.compile(r"\s*(,)\s+[(\[]?[-−–+<>≤≥=~]?\s?")
OZNAKA = re.compile(r"\W?([1-9]\d?)\.([1-9]\d?|0)\W?")
VECDELNO = re.compile(r"\W?\d+(?:\.\d+){2,}\W?")             # 2.1.3 ali datum
MENJAVA = str.maketrans(".,", ",.")


def slovensko(besedilo: str) -> str:
    """Enako dolgo besedilo s slovenskimi ločili v številkah."""
    if SAMO_NASLOV.match(besedilo.strip()):
        return besedilo
    znaki, prej = list(besedilo), None
    for m in NIZ.finditer(besedilo):
        niz, decimalno = m[0], False
        if SEZNAM.fullmatch(niz):
            niz, decimalno = niz.replace(",", ";").replace(".", ","), True
        elif DECIMALNO.fullmatch(niz) or TISOCICE.fullmatch(niz):
            decimalno = "." in niz
            niz = niz.translate(MENJAVA)
        znaki[m.start():m.end()] = niz
        # Med številkama z decimalno vejico je podpičje: [0.12, 0.45] → [0,12; 0,45].
        if prej and (decimalno or prej[1]) and (v := MED_STEVILKAMA.fullmatch(besedilo, prej[0], m.start())):
            znaki[v.start(1)] = ";"
        prej = m.end(), decimalno
    return "".join(znaki)


def ze_z_vejico(celice: list[str]) -> bool:
    """Ali tabela že v izvirniku uporablja decimalno vejico. Takrat 1,204 ni tisoč dvesto štiri."""
    nizi = [n for c in celice for n in NIZ.findall(c)]
    return sum(bool(Z_VEJICO.fullmatch(n)) for n in nizi) > sum(bool(DECIMALNO.fullmatch(n)) for n in nizi)


def ostevilcenje(stolpec: list[str], ob_naslovih: bool = False) -> bool:
    """Ali so v stolpcu zaporedne oznake (1.1, 1.2, 2.1 …) in ne meritve. Ob naslovih zadošča že ena ali dve."""
    stolpec = [s.strip() for s in stolpec if "." in s.strip().rstrip(".")]
    if any(VECDELNO.fullmatch(s) for s in stolpec):
        return True
    oznake = [OZNAKA.fullmatch(s) for s in stolpec]
    if not oznake or not all(oznake):
        return False
    pari = [(int(m[1]), int(m[2])) for m in oznake]
    zaporedne = all(d == (a, b + 1) or d[0] == a + 1 and d[1] < 2 for (a, b), d in zip(pari, pari[1:]))
    return zaporedne and (ob_naslovih or len(pari) > 2 or any(b == 1 for _, b in pari))


def v_tabeli(vrstice: list[list[str]]) -> dict[tuple[int, int], str]:
    """{(vrstica, stolpec): nov zapis} za celice tabele, ki jih je treba spremeniti."""
    if ze_z_vejico([c for v in vrstice for c in v]):
        return {}
    od = 1 if ostevilcenje([v[0] for v in vrstice if v]) else 0
    return {(i, j): novo for i, v in enumerate(vrstice) for j, c in enumerate(v) if j >= od and (novo := slovensko(c)) != c}
