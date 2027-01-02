"""Pregled prevoda v Wordu: tabela z izvirnikom in prevodom, ki jo popraviš sam ali jo pošlješ lektorju, popravke pa program prebere nazaj."""
from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import docx
from docx.enum.section import WD_ORIENT
from docx.opc.exceptions import PackageNotFoundError
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

from .delo import Delo
from .formati import NapakaDatoteke
from .segment import ZNAK, prenesi_oznake, za_branje
from .shramba import Spomin

OZNAKA = "Oznaka pregleda: "
PRIPOMBA = "Pripomba iz Worda: "
SIRINE = (1.3, 10.1, 10.1, 4.6)         # cm
NAVODILO = (f"Prevod popravljaj v stolpcu »Slovensko«; vključiš lahko tudi sledenje spremembam. Stolpcev »Št.« in »Angleško« ne spreminjaj. Znak {ZNAK} stoji "
            "na mestu slike, opombe ali enačbe, zato naj ostane tam, kjer je. Pripombe dodaj kot Wordove komentarje. Ko končaš, datoteko shrani in jo "
            "v oknu za pregled uvozi z gumbom ···.")
NEDOVOLJENO = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


@dataclass
class Uvoz:
    spremenjene: list[int]          # vrstice, ki imajo nov prevod
    pripombe: list[int]
    preskocene: list[int]           # po izvozu si jih spreminjal tudi v programu, zato ostanejo, kakršne so


def _ravno(besedilo: str) -> str:
    return re.sub(r"[ \t\r\n]+", " ", NEDOVOLJENO.sub("", besedilo)).strip()


def _xml(ime: str, **lastnosti):
    e = OxmlElement(ime)
    for k, v in lastnosti.items():
        e.set(qn(f"w:{k}"), str(v))
    return e


def _celica(sirina: float, besedilo: str, jezik: str, *, barva="", ozadje="", krepko=False, cez=1):
    tc, lastnosti, p = _xml("w:tc"), _xml("w:tcPr"), _xml("w:p")
    lastnosti.append(_xml("w:tcW", w=round(sirina * 567), type="dxa"))
    if cez > 1:
        lastnosti.append(_xml("w:gridSpan", val=cez))
    if ozadje:
        lastnosti.append(_xml("w:shd", val="clear", color="auto", fill=ozadje))
    r, oblika, t = _xml("w:r"), _xml("w:rPr"), _xml("w:t")
    if krepko:
        oblika.append(_xml("w:b"))
    if barva:
        oblika.append(_xml("w:color", val=barva))
    oblika.append(_xml("w:lang", val=jezik))
    t.text = besedilo
    t.set(qn("xml:space"), "preserve")
    r.extend([oblika, t])
    p.append(r)
    tc.extend([lastnosti, p])
    return tc


def _vrstica(*celice, glava=False):
    tr = _xml("w:tr")
    if glava:
        lastnosti = _xml("w:trPr")
        lastnosti.append(_xml("w:tblHeader"))
        tr.append(lastnosti)
    tr.extend(celice)
    return tr


def izvozi(delo: Delo, pot: Path, spomin: Spomin):
    """Odstavke, ki se ponovijo, da v tabelo samo enkrat. Zapomni si, kaj je v njej pisalo, da ob uvozu loči popravke od starega besedila."""
    d = docx.Document()
    s = d.sections[0]
    s.orientation, s.page_width, s.page_height = WD_ORIENT.LANDSCAPE, Cm(29.7), Cm(21)
    s.left_margin = s.right_margin = Cm(1.8)
    s.top_margin = s.bottom_margin = Cm(1.6)
    slog = d.styles["Normal"]
    slog.font.name, slog.font.size = "Calibri", Pt(10.5)
    slog.paragraph_format.space_after = Pt(2)
    naslov = d.add_paragraph().add_run(f"Pregled prevoda: {_ravno(delo.pot.name)}")
    naslov.bold, naslov.font.size = True, Pt(15)
    d.add_paragraph(NAVODILO)
    oznaka = uuid4().hex[:8]
    vrsta = d.add_paragraph().add_run(OZNAKA + oznaka)
    vrsta.font.size, vrsta.font.color.rgb = Pt(8), RGBColor(0x80, 0x80, 0x80)
    tabela = d.add_table(0, 4, style="Table Grid")
    tabela.autofit = False
    tbl = tabela._tbl
    for stolpec, sirina in zip(tbl.tblGrid.findall(qn("w:gridCol")), SIRINE):
        stolpec.set(qn("w:w"), str(round(sirina * 567)))
    tbl.append(_vrstica(*(_celica(w, ime, "sl-SI", krepko=True, ozadje="E3F1EE") for w, ime in zip(SIRINE, ("Št.", "Angleško", "Slovensko", "Opozorila programa"))), glava=True))
    zapisano, mesto, videni = {}, None, set()
    for n, v in enumerate(delo.vrstice):
        if v.vir or v.izvirnik in videni:
            continue
        videni.add(v.izvirnik)
        if v.mesto != mesto and v.mesto:
            tbl.append(_vrstica(_celica(sum(SIRINE), _ravno(v.mesto), "sl-SI", krepko=True, ozadje="F3F6F5", cez=4)))
        mesto = v.mesto
        zapisano[n] = [_ravno(za_branje(v.prevod or ""))]
        tbl.append(_vrstica(_celica(SIRINE[0], str(n + 1), "sl-SI", barva="707070"), _celica(SIRINE[1], _ravno(za_branje(v.izvirnik)), "en-US"),
                            _celica(SIRINE[2], zapisano[n][0], "sl-SI"),
                            _celica(SIRINE[3], _ravno(" ".join(dict.fromkeys(v.opozorila))), "sl-SI", ozadje="FDF4E3" if v.opozorila else "")))
    try:
        d.save(pot)
    except PermissionError as e:
        raise NapakaDatoteke(f"Datoteka {pot.name} je odprta v drugem programu. Zapri jo in poskusi znova.") from e
    delo.izvozi = {**dict(list(delo.izvozi.items())[-4:]), oznaka: zapisano}
    delo.shrani(spomin)


def _besedilo(celica) -> str:
    """Besedilo, kakršno je, ko sprejmeš vse spremembe: vstavljeno velja, izbrisano in premaknjeno drugam ne."""
    odstavki = []
    for p in celica.iter(qn("w:p")):
        deli = []
        for e in p.iter(qn("w:t"), qn("w:tab"), qn("w:br"), qn("w:cr"), qn("w:noBreakHyphen")):
            if any(True for _ in e.iterancestors(qn("w:moveFrom"), qn("w:del"))):
                continue
            deli.append(e.text or "" if e.tag == qn("w:t") else "\u2011" if e.tag == qn("w:noBreakHyphen") else " " if e.getparent().tag == qn("w:r") else "")
        odstavki.append("".join(deli))
    return _ravno(" ".join(odstavki))


def _komentarji(dok) -> dict[str, str]:
    for del_ in dok.part.package.iter_parts():
        if str(del_.partname) == "/word/comments.xml":
            return {k.get(qn("w:id")): _besedilo(k) for k in parse_xml(del_.blob).iter(qn("w:comment"))}
    return {}


def uvozi(delo: Delo, pot: Path, spomin: Spomin) -> Uvoz:
    try:
        dok = docx.Document(str(pot))
    except PermissionError as e:
        raise NapakaDatoteke(f"Datoteka {pot.name} je odprta v drugem programu. Zapri jo in poskusi znova.") from e
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError, ValueError) as e:
        raise NapakaDatoteke("Te datoteke ni mogoče prebrati. V Wordu jo shrani kot .docx.") from e
    oznaka = re.search(OZNAKA.strip() + r"\s*([0-9a-f]{8})", " ".join(p.text for p in dok.paragraphs))
    if not oznaka or not (zapisano := delo.izvozi.get(oznaka[1])):
        raise NapakaDatoteke("To ni datoteka za pregled tega prevoda. Izberi tisto, ki jo je program shranil z ukazom »Shrani za pregled v Wordu«.")
    komentarji, novi, besedila, pripombe, preskocene, vrste = _komentarji(dok), {}, {}, {}, [], {}
    for tr in dok.element.body.iter(qn("w:tr")):
        celice = tr.findall(qn("w:tc"))
        st = _besedilo(celice[0]) if len(celice) >= 3 else ""
        if not st.isdecimal() or (n := int(st) - 1) not in zapisano or tr.find(f"{qn('w:trPr')}/{qn('w:del')}") is not None:
            continue
        vrste[n] = tr, _besedilo(celice[2])
    # Ista datoteka, popravljena naprej, že vsebuje prejšnje popravke. Kopija, ki jo je pregledal nekdo drug, jih nima in jih ne sme povoziti.
    uvozene = [(novo, zapisano[n]) for n, (_, novo) in vrste.items() if len(zapisano[n]) > 1]
    isto_ime = delo.uvozeno.get(oznaka[1]) == str(pot)
    ista = isto_ime or sum(novo in z[1:] for novo, z in uvozene) > sum(novo == z[0] for novo, z in uvozene)
    for n, (tr, novo) in vrste.items():
        v = delo.vrstice[n]
        zdaj = _ravno(za_branje(v.prevod or ""))
        iz_uvoza = zdaj in zapisano[n][1:]
        if novo and novo != zdaj:
            if novo != zapisano[n][0] and (zdaj == zapisano[n][0] or ista and iz_uvoza):
                novi[n], besedila[n] = prenesi_oznake(v.prevod or "", novo), novo
            elif novo not in zapisano[n] or isto_ime and iz_uvoza:       # sprememba v obeh; če se je odstavek spremenil samo v programu, ni kaj uvoziti
                preskocene.append(n)
        opombe = [PRIPOMBA + k for r in tr.iter(qn("w:commentReference")) if (k := komentarji.get(r.get(qn("w:id"))))]
        if opombe := [o for o in opombe if o not in v.opozorila]:
            pripombe[n] = opombe
    spremenjene = delo.popravi_vec(novi, spomin, pripombe)
    for n in novi:                              # da lahko isto datoteko popravljaš naprej in jo uvoziš še enkrat
        zapisano[n][1:] = [_ravno(za_branje(delo.vrstice[n].prevod)), besedila[n]]
    delo.uvozeno[oznaka[1]] = str(pot)
    delo.shrani(spomin)
    return Uvoz(spremenjene, sorted(pripombe), preskocene)
