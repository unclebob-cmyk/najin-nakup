"""Strokovna področja: vgrajeni izrazi in pravila zapisa, ki veljajo v slovenski stroki."""
from __future__ import annotations

import csv
from functools import lru_cache
from pathlib import Path

PODROCJA = (            # kar vidi uporabnik, kar dobi model
    ("Psihologija (splošno)", "psihologija"),
    ("Klinična psihologija in psihoterapija", "klinična psihologija in psihoterapija"),
    ("Razvojna psihologija", "razvojna psihologija"),
    ("Pedagoška psihologija", "pedagoška psihologija"),
    ("Socialna psihologija", "socialna psihologija"),
    ("Psihologija dela in organizacije", "psihologija dela in organizacije"),
    ("Kognitivna psihologija in nevropsihologija", "kognitivna psihologija in nevropsihologija"),
    ("Psihometrija in metodologija", "psihometrija in metodologija psihološkega raziskovanja"),
)
KORENI = ("psiholo", "psihoter", "psihiat", "psihometr", "nevropsih", "duševn")

# Navodila modelu za psihološka besedila: APA, kot se uporablja v slovenščini.
PSIHOLOGIJA = """\
The document belongs to psychology or a neighbouring field. Write it the way Slovenian psychology journals do, in APA style as it is used in Slovenian:
- Citations in running text: "in" for "&" and "and", "idr." for "et al.", "str." for "p." and "pp.": (Smith & Jones, 2019) → (Smith in Jones, 2019); Smith et al. (2019) → Smith idr. (2019). Names and years stay as they are. Entries in the list of references are returned unchanged.
- Statistics: keep symbols and abbreviations (M, SD, N, n, t, F, r, β, η², χ², d, df, p, CI, ANOVA). Write a decimal comma, and leave out the zero before it where the source leaves it out: p < .05 → p < ,05; M = 3.42 → M = 3,42. Where a comma separates two decimal numbers, use a semicolon instead: 95% CI [0.12, 0.45] → 95 % CI [0,12; 0,45].
- Tests, questionnaires and scales: where the source gives the full name, translate it and add the original in parentheses, together with the abbreviation if there is one: the Beck Depression Inventory (BDI) → Beckov vprašalnik depresivnosti (Beck Depression Inventory, BDI). Where the source uses only the abbreviation, so do you.
- People: use respectful, person-first wording (participants → udeleženci, people with schizophrenia → osebe s shizofrenijo). For disorders use the names from the Slovenian edition of ICD-10 (MKB-10) and the established Slovenian names of DSM-5 diagnoses.
- Keep apart what psychology keeps apart: anxiety (anksioznost), fear (strah) and worry (skrb, zaskrbljenost); depression as a disorder (depresija) and as a continuous trait or score (depresivnost); emotion (čustvo), feeling (občutek), mood (razpoloženje) and affect (afekt). Translate both sex and gender as spol, and as biološki spol and družbeni spol where the source contrasts them."""


def je_psihologija(podrocje: str) -> bool:
    return any(k in podrocje.lower() for k in KORENI)


def pravila(podrocje: str) -> str:
    return PSIHOLOGIJA if je_psihologija(podrocje) else ""


@lru_cache
def _psihologija() -> tuple[tuple[str, str, str, str], ...]:
    with open(Path(__file__).parent / "podatki/psihologija.csv", encoding="utf-8", newline="") as f:
        return tuple((v["en"], v["sl"], v["vir"], v["tudi"]) for v in csv.DictReader(f, delimiter=";"))


def vgrajeni(podrocje: str) -> list[tuple[str, str]]:
    """Izrazi stroke (angleško, slovensko), ki so del programa."""
    return [(en, sl) for en, sl, *_ in _psihologija()] if je_psihologija(podrocje) else []


def viri() -> dict[str, str]:
    """Kje je bil vgrajeni izraz preverjen: angleški izraz in naslov članka, zaključnega dela ali klasifikacije MKB-10-AM."""
    return {en: vir for en, _, vir, _ in _psihologija() if vir}


@lru_cache
def druge_oblike() -> dict[str, tuple[str, ...]]:
    """Kateri slovenski izrazi so poleg vgrajenega še v rabi: social support → socialna podpora."""
    return {en: tuple(tudi.split("/")) for en, _, _, tudi in _psihologija() if tudi}
