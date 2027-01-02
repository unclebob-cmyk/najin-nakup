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
from difflib import SequenceMatcher

OZNAKA = re.compile(r"<g(\d+)>|</g(\d+)>|<x(\d+)/>")
ZNAK = "◆"                 # na mestu slike, opombe ali enačbe, kadar besedilo vidi človek
CRKA = re.compile(r"[^\W\d_]{2}", re.U)
SAMO_NASLOV = re.compile(r"^(?:https?://|www\.|doi:|10\.\d{4,}/)\S+$|^\S+@\S+\.\w+$", re.I)


@dataclass
class Segment:
    besedilo: str
    vrsta: str = "paragraph"   # namig modelu: heading, paragraph, table cell, footnote …
    mesto: str = ""            # kje v dokumentu je, za dvojezični pregled
    prevod: str | None = None
    opozorila: list[str] = field(default_factory=list)
    vir: bool = False          # vnos v seznamu literature; ostane v izvirniku
    popravljeno: bool = False  # prevod je popravil uporabnik


def je_za_prevod(besedilo: str) -> bool:
    golo = brez_oznak(besedilo).strip()
    return bool(CRKA.search(golo)) and not SAMO_NASLOV.match(golo)


def brez_oznak(besedilo: str) -> str:
    return OZNAKA.sub("", besedilo)


NASLOV_LITERATURE = re.compile(r"(?i)\W*(?:\d+\.?\s*)?(?:references|reference list|bibliography|literature cited|works cited)\W*")
# Smith, J. A., & Jones … (2019) ali 12. Smith JA, Jones B. … 2019
VNOS_LITERATURE = re.compile(r"\W*(?:\d{1,3}[\].)]*\s+)?(?:(?:van|von|de|der|den|di|da|la|le|el)\s+){0,3}[^\W\d_][\w'’‐-]+(?:\s[A-ZÀ-Ž][\w'’‐-]+)*"
                             r"(?:,\s*(?:[A-ZÀ-Ž]\.[\s‐-]*)+[,(&]|\s[A-ZÀ-Ž]{1,3},|\s[A-ZÀ-Ž]{2,3}\.)"
                             r"|[A-ZÀ-Ž][^(]{3,200}\. \((?:19|20)\d\d[a-z]?(?:, [\w –-]+)?\)\.")       # American Psychiatric Association. (2013).
OSTANEK_VNOSA = re.compile(r"https?://|\bdoi\b|\d+\s*\(\d+\)|\b\d+\s?[‐–-]\s?\d+\.\s*$")      # konec vnosa na vrhu naslednjega stolpca ali strani
LETNICA = re.compile(r"\b(?:1[89]|20)\d\d[a-z]?\b|\bin press\b|\bn\.\s?d\.")


def oznaci_literaturo(segmenti: list[Segment]) -> int:
    """Vnosi v seznamu literature ostanejo, kakršni so: bralec jih mora najti pod izvirnim naslovom. Zato jih niti ne pošiljamo v prevod."""
    v_seznamu, stevilo, prejsnji = False, 0, None
    for s in segmenti:
        golo = brez_oznak(s.besedilo).strip()
        if len(golo) < 40 and NASLOV_LITERATURE.fullmatch(golo):
            v_seznamu = True
        elif v_seznamu and VNOS_LITERATURE.match(golo) and LETNICA.search(golo):
            s.vir, s.prevod = True, s.besedilo
            stevilo += 1
        elif prejsnji and prejsnji.vir and s.vrsta == "paragraph" and len(golo) < 400 and OSTANEK_VNOSA.search(golo):
            s.vir, s.prevod = True, s.besedilo
        prejsnji = s
    return stevilo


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


BESEDE_IN_LOCILA = re.compile(rf"{ZNAK}|\w+|[^\w]")


def za_branje(besedilo: str) -> str:
    """Brez oznak za oblikovanje; kjer je slika, opomba ali enačba, je ◆."""
    return OZNAKA.sub(lambda m: ZNAK if m[3] else "", besedilo)


def prenesi_oznake(staro: str, novo: str) -> str:
    """novo je popravljeno besedilo za branje. Oznake iz starega prevoda ostanejo ob besedah, ob katerih so bile."""
    znaki: list[str] = []                                   # kar bralec vidi; <x1/> je en znak
    g_pred: dict[int, list[str]] = {}                       # oznake <gN> in </gN> pred znakom s to številko
    konec = 0
    for m in OZNAKA.finditer(staro):
        znaki += staro[konec:m.start()]
        konec = m.end()
        if m[3]:
            znaki.append(m[0])
        else:
            g_pred.setdefault(len(znaki), []).append(m[0])
    znaki += staro[konec:]
    vidno = [ZNAK if z.startswith("<x") and len(z) > 1 else z for z in znaki]
    # Primerjamo po besedah, da se zamenjana beseda ne sestavi iz črk stare in nove.
    a, b = [BESEDE_IN_LOCILA.findall(niz) for niz in ("".join(vidno), novo)]
    izhod, mesto = [], 0

    def prepisi(koliko: int, besedilo: str | None):
        """Naslednjih toliko starih znakov prepiše ali pa jih nadomesti z besedilom; oznake ostanejo."""
        nonlocal mesto
        izhod.extend(g_pred.get(mesto, ()) if koliko else ())
        if besedilo is not None:
            izhod.append(besedilo.replace(ZNAK, ""))        # novega ◆ ni s čim povezati
        for n in range(koliko):
            if n:
                izhod.extend(g_pred.get(mesto, ()))
            if besedilo is None or znaki[mesto] != vidno[mesto]:
                izhod.append(znaki[mesto])
            mesto += 1
    for kaj, a1, a2, b1, b2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        prepisi(sum(map(len, a[a1:a2])), None if kaj == "equal" else "".join(b[b1:b2]))
    izhod += g_pred.get(len(znaki), ())
    return "".join(izhod)


def zamenjave(staro: str, novo: str) -> list[tuple[int, int, str]] | None:
    """Kaj v starem besedilu zamenjati, da nastane novo: (od, do, novo). None, če bi se premaknila slika ali opomba."""
    a, b = [BESEDE_IN_LOCILA.findall(niz) for niz in (staro, novo)]
    vse, mesto = [], 0
    for kaj, a1, a2, b1, b2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        dolzina = sum(map(len, a[a1:a2]))
        if kaj != "equal":
            if ZNAK in a[a1:a2] or ZNAK in b[b1:b2]:
                return None
            vse.append((mesto, mesto + dolzina, "".join(b[b1:b2])))
        mesto += dolzina
    return vse


KONEC_POVEDI = re.compile(r"[.!?…][»«”\")\]]*\s+(?=[»„“\"(\[]?[A-ZČŠŽ])")


def poved_okoli(besedilo: str, od: int, do: int) -> tuple[int, int]:
    """Meji povedi, v kateri je izbrano besedilo."""
    meje = [0, *(m.end() for m in KONEC_POVEDI.finditer(besedilo)), len(besedilo)]
    a = max(m for m in meje if m <= od)
    b = min((m for m in meje if m >= do and m > a), default=len(besedilo))
    return a, a + len(besedilo[a:b].rstrip())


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


# ---------- ali je prevod res v slovenščini in ali je cel ----------

# Kratke besede, ki so v vsakem daljšem besedilu. Takih, ki obstajajo v angleščini in slovenščini (in, on, to, a, so, do), ni na seznamih.
ANGLESKE = frozenset("the of and is are was were with for that this these those which by from have has had been not be as it an or can may "
                     "at their its than when between".split())
SLOVENSKE = frozenset("je v na se za ki z s da ali pri po od kot ni bi iz ter o ne pa če tudi lahko med sta bil bila bilo bili k h ob "
                      "ta te tem teh jih jo ga si smo zaradi vendar saj ker brez pred pod nad sicer oziroma".split())
TUJE = frozenset("što koji koja koje kojih kojim ili nije nisu kao su će već gdje također takođe ako između zbog prije poslije uz bez ćemo "      # hrvaščina, srbščina
                 "sú alebo ktorý ktorá ktoré ktorých nie sa aj pre jsou nebo který která které při jako není být również oraz się "       # slovaščina, češčina, poljščina
                 "der die das und ist sind nicht von werden wird".split())                                                                      # nemščina
TUJE_CRKE = re.compile(r"[ćđľĺŕťďňôäěřůýąęłńśźżїіј\u0400-\u04ff]", re.I)
BESEDE = re.compile(r"[^\W\d_]+")
VIR = re.compile(r"(?i)\bet al\b|\bdoi\b|https?://|\bISBN\b|\b(?:19|20)\d\d[a-z]?\s*[;:)]|\bvol\.|\bpp\.|\((?:19|20)\d\d[a-z]?\)")


def napacen_jezik(izvirnik: str, prevod: str) -> bool:
    """Ali je daljši prevod ostal v angleščini ali je v drugem jeziku. Pri kratkih napisih tega ni mogoče zanesljivo presoditi."""
    vir, cilj = brez_oznak(izvirnik).lower(), brez_oznak(prevod).lower()
    v_viru, besede = set(BESEDE.findall(vir)), BESEDE.findall(cilj)
    if len(besede) < 6:
        return False
    angleske = sum(b in ANGLESKE for b in besede)
    slovenske = sum(b in SLOVENSKE for b in besede)
    if angleske >= 2 and angleske > slovenske:
        return not (VIR.search(vir) and " ".join(besede) == " ".join(BESEDE.findall(vir)))      # navedba vira sme ostati, kakršna je
    nove = [b for b in besede if b not in v_viru]
    tuje = sum(b in TUJE or bool(TUJE_CRKE.search(b)) for b in nove)
    return tuje >= 2 and tuje > 0.06 * len(besede)


DRUGE = TUJE | frozenset("le la les des et est une dans pour que qui el los las del por con una il di che per è sono dello della zu den dem ein eine mit auf für im i u".split())


def tuj_izvirnik(besedilo: str) -> str:
    """Opozorilo, če besedilo za prevod očitno ni angleško. Pri kratkem ali nejasnem molči."""
    besede = [b for b in BESEDE.findall(brez_oznak(besedilo).lower())]
    if len(besede) < 30:
        return ""
    angleske, slovenske, druge = (sum(b in seznam for b in besede) / len(besede) for seznam in (ANGLESKE, SLOVENSKE, DRUGE))
    if max(slovenske, druge) < 0.1 or max(slovenske, druge) < 2 * angleske:
        return ""
    tuje = sum(b in TUJE for b in besede) / len(besede)
    return "Besedilo je videti že v slovenščini." if slovenske > druge and tuje < 0.02 else "Besedilo je videti v drugem jeziku, program pa prevaja iz angleščine."


def nepopoln(izvirnik: str, prevod: str) -> bool:
    """Slovenski prevod je približno tako dolg kot izvirnik. Precej krajši je verjetno povzetek ali pa se je prekinil."""
    a, b = len(brez_oznak(izvirnik).strip()), len(brez_oznak(prevod).strip())
    return a >= 150 and b < 0.55 * a


def vsebinske_napake(izvirnik: str, prevod: str) -> list[str]:
    """Napake, zaradi katerih prosimo za nov prevod, čeprav bi ga bilo mogoče vstaviti v dokument."""
    vse = []
    if napacen_jezik(izvirnik, prevod):
        vse.append("the translation is not in Slovenian (if the segment is an entry in a list of references, return it unchanged)")
    if nepopoln(izvirnik, prevod):
        vse.append("the translation is much shorter than the source, so something is missing")
    return vse
