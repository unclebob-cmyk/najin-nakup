"""Kar program v prevodu preveri sam, brez klicev Claudu: strokovni izrazi, znaki, decimalne vejice, navedbe virov in podvojene besede."""
from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache

from .segment import brez_oznak
from .shramba import vzorec_izraza
from .stroka import druge_oblike

BESEDA = re.compile(r"[^\W\d_]+")
NEPOLNE = frozenset("pri kot med pred brez pod nad ali ter".split())       # predlogi in vezniki; krajših od treh črk sploh ne gledamo
SAMOGLASNIKI = "aeiou"


@lru_cache(4096)
def osnove(beseda: str) -> tuple[str, ...]:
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
    return not moznosti or any(all(any(b.startswith(osnove(i)) for b in besede) for i in izraz) for izraz in moznosti)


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


OPOMBA_IZRAZ = re.compile(r"Preveri izraz: za (.+?) je v stroki običajno (.+?)\.(?: Enako še v (\d+) odstavk(?:u|ih)\.)?")


def zdruzi_opombe(vrstice) -> bool:
    """Drugačen izraz je ena odločitev za cel dokument, ne nova napaka v vsakem odstavku. Opomba zato ostane samo pri prvem in pove, koliko jih je še.
    Opusti tudi opombe starejših različic za izraze, ki so medtem med uveljavljenimi. Vrne, ali se je kaj spremenilo."""
    mesta: dict[str, list[tuple]] = {}
    prej = [v.opozorila for v in vrstice]
    for v in vrstice:
        opombe = {m[1]: m for o in v.opozorila if (m := OPOMBA_IZRAZ.fullmatch(o))}
        if opombe:
            v.opozorila = [o for o in v.opozorila if not OPOMBA_IZRAZ.fullmatch(o)]
        for en, m in opombe.items():
            if not any(uporabljen(oblika, brez_oznak(v.prevod or "")) for oblika in druge_oblike().get(en, ())):
                mesta.setdefault(en, []).append((v, m))
    for en, najdene in mesta.items():
        v, prva = najdene[0]
        se = len(najdene) - 1 + sum(int(m[3] or 0) for _, m in najdene)
        v.opozorila = v.opozorila + [f"Preveri izraz: za {en} je v stroki običajno {prva[2]}." + (f" Enako še v {se} odstavk{'u' if se % 100 == 1 else 'ih'}." if se else "")]
    return prej != [v.opozorila for v in vrstice]


PRIMERJAVE = re.compile("[<>≤≥]")
# Samo tam, kjer gre gotovo za decimalko: .05, za znakom = ali < in pred enoto. »2.1« je lahko tudi poglavje, 1.204 pa tisočica.
PIKA = re.compile(r"(?<![\w.,/])0?\.\d+(?![\w./])|(?<=[=<>≤≥≈±])\s?[-−–]?\d+\.(?!\d{3}(?!\d))\d+(?![\w./])"
                  r"|(?<![\w.,/])\d+\.(?!\d{3}(?!\d))\d+(?=\s?%|\s(?:let|mesec|ted[ne]n|dni|dnev|ur[aeio]?\b|minut|sekund|točk|odstot))")
# »scores > 10« je lahko tudi »rezultat nad 10«
BESEDE_PRIMERJAV = ((">≥", re.compile(r"\b(?:nad|več|vsaj|najmanj|večj|viš|preseg)", re.I)), ("<≤", re.compile(r"\b(?:pod|manj|največ|manjš|niž)", re.I)))
DVOJNA = re.compile(r"(?<![\w-])([^\W\d_]{2,})\s+\1(?![\w-])", re.I)
# (Beck, 1976), (Hayes & Strosahl, 2004; Linehan, 1993) in Smith et al. – samo priimki, ne imena ustanov iz več besed
PRIIMEK = r"[A-ZÀ-Ž][a-zà-ž'’]+(?:[-‐][A-ZÀ-Ž][a-zà-ž]+)?"
NAVEDBA = re.compile(rf"({PRIIMEK})(?=\s+et\s+al\b)|(?:(?<=\()|(?<=;\s)|(?<=&\s))({PRIIMEK})(?=,\s(?:1[89]|20)\d\d)|(?<=\()({PRIIMEK})(?=\s&\s{PRIIMEK},\s(?:1[89]|20)\d\d)")
MESECI = frozenset("January February March April May June July August September October November December Spring Summer Autumn Fall Winter".split())


def opozorila_o_zapisu(izvirnik: str, prevod: str) -> list[str]:
    """Napake, ki jih je v znanstvenem članku lahko spregledati: obrnjen znak <, pika namesto vejice, izgubljen avtor, podvojena beseda, nezaprt oklepaj."""
    en, sl = brez_oznak(izvirnik), brez_oznak(prevod)
    if en.strip() == sl.strip():
        return []
    opozorila = []
    prej, zdaj = Counter(PRIMERJAVE.findall(en)), Counter(PRIMERJAVE.findall(sl))
    if zdaj - prej or any(len(z_besedo.findall(sl)) < sum((prej - zdaj)[z] for z in znaki) for znaki, z_besedo in BESEDE_PRIMERJAV):
        opozorila.append(f"Preveri znake za primerjavo: v izvirniku {' '.join(prej.elements()) or 'jih ni'}, v prevodu {' '.join(zdaj.elements()) or 'jih ni'}.")
    if pike := list(dict.fromkeys(m.strip() for m in PIKA.findall(sl) if m.strip() in en)):
        opozorila.append(f"Decimalna pika namesto vejice: {', '.join(pike[:3])}.")
    manjka = [p for p in dict.fromkeys(next(filter(None, n)) for n in NAVEDBA.findall(en)) if p not in MESECI and _osnova_imena(p) not in sl.lower()]
    if manjka:
        opozorila.append(f"Preveri navedbo vira: v prevodu ni {', '.join(manjka[:3])}.")
    v_izvirniku = {m[1].lower() for m in DVOJNA.finditer(en)}
    if dvojne := [m[0] for m in DVOJNA.finditer(sl) if m[1].lower() not in v_izvirniku | {"je"}]:        # »ko je je bilo strah« je prav
        opozorila.append(f"Podvojena beseda: {dvojne[0]}.")
    if en.count("(") == en.count(")") and sl.count("(") != sl.count(")"):
        opozorila.append("V prevodu manjka oklepaj ali zaklepaj.")
    return opozorila


def _osnova_imena(priimek: str) -> str:
    """Del priimka, ki se pri sklanjanju ne spremeni: Bandura → bandur(e), Beck → beck(a)."""
    return re.sub("(?<=.{3})[aeo]$", "", re.sub(r"['’]s?$", "", priimek)).lower()
