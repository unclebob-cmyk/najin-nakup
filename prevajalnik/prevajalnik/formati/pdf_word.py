"""Wordov dokument iz PDF-ja: tekoče besedilo, naslovi, slike in tabele za nadaljnje urejanje."""
from __future__ import annotations

import io
import re
from pathlib import Path

import docx
import pymupdf
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt

from ..segment import brez_oznak, popravi, razcleni

LEZECE, KREPKO, NADPISANO, PODPISANO, STALNO = 2, 16, 1, 64, 8
NADZORNI = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def v_word(pdf, pot: Path) -> Path:
    d = docx.Document()
    d.styles["Normal"].font.name = "Calibri"
    d.styles["Normal"].font.size = Pt(11)
    for el in d.styles.element.iter(qn("w:lang")):
        el.set(qn("w:val"), "sl-SI")
    sirina = d.sections[0].page_width - d.sections[0].left_margin - d.sections[0].right_margin
    vsi = [o for stran in pdf.odstavki for o in stran]
    velikosti = sorted({round(o.velikost) for o in vsi if o.velikost > 1.12 * pdf.telo and not o.noga}, reverse=True)

    def naslov(o):
        r = round(o.velikost)
        return min(velikosti.index(r) + 1, 4) if r in velikosti and len(o.besedilo) < 250 else 0

    zadnji: list = [None, None]         # (odstavek v PDF-ju, odstavek v Wordu)

    def dodaj_odstavek(o, kam=None):
        if o.del_:
            return              # že vključeno v prvi del odstavka
        stopnja = naslov(o) if kam is None else 0
        prej, p_prej = zadnji
        if kam is not None:
            p = kam
        elif prej and prej.stran == o.stran and abs(prej.vrstice[-1].osnovnica - o.vrstice[0].osnovnica) < 2 and o.bbox.x0 >= prej.bbox.x1 - 1:
            p = p_prej          # ista vrstica, npr. številka in naslov ali tabela brez črt
            p.add_run("\t")
        elif stopnja:
            p = d.add_heading(level=stopnja)
        else:
            bulet = o.alineja and not re.search(r"\w", o.alineja)
            p = d.add_paragraph(style="List Bullet" if bulet else None)
        if kam is None:
            zadnji[:] = o, p
        if o.alineja and re.search(r"\w", o.alineja):
            p.add_run(o.alineja + " ")
        if not o.segment or o.segment.prevod is None:
            p.add_run(NADZORNI.sub("", o.besedilo))
            return

        def teki(vozli, slog):
            for z in vozli:
                if isinstance(z, str):
                    r = p.add_run(NADZORNI.sub("", z))
                    if slog & KREPKO and not stopnja:
                        r.bold = True
                    if slog & LEZECE:
                        r.italic = True
                    if slog & STALNO:
                        r.font.name = "Consolas"
                    r.font.superscript = True if slog & NADPISANO else None
                    r.font.subscript = True if slog & PODPISANO else None
                elif z[0] == "g":
                    teki(z[2], o.slogi.get(z[1], 0))
                elif p.runs and not p.runs[-1].text.endswith(" "):
                    p.add_run(" ")      # mesto, kjer se je odstavek prelomil na novo stran
        teki(razcleni(popravi(o.segment.besedilo, o.segment.prevod)), o.osnova)

    def dodaj_sliko(podatki, tocke):
        try:
            d.add_picture(io.BytesIO(podatki), width=min(Pt(tocke), sirina))
            d.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        except Exception:
            pdf.opozorila.append("Ene od slik ni bilo mogoče prenesti v Word.")

    def dodaj_tabelo(tabela, odst):
        vrstice = [v.cells for v in tabela.rows]
        t = d.add_table(rows=len(vrstice), cols=max(map(len, vrstice)), style="Table Grid")
        for i, vrstica in enumerate(vrstice):
            celice = t.rows[i].cells
            for j, bbox in enumerate(vrstica):
                if bbox is None:
                    continue
                v_celici = [o for o in odst if _v(o.bbox, pymupdf.Rect(bbox))]
                for n, o in enumerate(v_celici):
                    dodaj_odstavek(o, celice[j].paragraphs[0] if not n else celice[j].add_paragraph())
        d.add_paragraph()

    def dodaj_sken(bloki):
        for b in bloki:
            vrsta, besedilo = b["kind"], NADZORNI.sub("", b["text"]).strip()
            if vrsta == "table" and b["rows"]:
                t = d.add_table(rows=len(b["rows"]), cols=max(1, max(map(len, b["rows"]))), style="Table Grid")
                for i, vrstica in enumerate(b["rows"]):
                    celice = t.rows[i].cells
                    for j, c in enumerate(vrstica):
                        celice[j].text = NADZORNI.sub("", c)
                d.add_paragraph()
            elif not besedilo:
                continue
            elif vrsta in ("title", "heading"):
                d.add_heading(besedilo, level=1 if vrsta == "title" else 2)
            else:
                p = d.add_paragraph(style="List Bullet" if vrsta == "list_item" else None)
                r = p.add_run(besedilo)
                if vrsta in ("caption", "footnote"):
                    r.italic = vrsta == "caption"
                    r.font.size = Pt(9)

    for stran, odst in zip(pdf.doc, pdf.odstavki):
        if stran.number in pdf.sken_bloki:
            dodaj_sken(pdf.sken_bloki[stran.number])
            continue
        odst = [o for o in odst if not o.noga]
        pokoncna = pdf.pokoncna(stran)
        predmeti = _tabele(pokoncna) + _slike(pokoncna)
        zasedeno = [r for r, _, _ in predmeti]
        prosti = [o for o in odst if not any(_v(o.bbox, r) for r in zasedeno)]
        mesta: dict[int, list] = {}
        for r, vrsta, vsebina in predmeti:
            k = next((i for i, o in enumerate(prosti) if o.bbox.y0 >= r.y1 - 5 and o.bbox.x0 < r.x1 and o.bbox.x1 > r.x0), len(prosti))
            mesta.setdefault(k, []).append((r, vrsta, vsebina))
        for k in range(len(prosti) + 1):
            for r, vrsta, vsebina in sorted(mesta.get(k, []), key=lambda m: m[0].y0):
                if vrsta == "tabela":
                    dodaj_tabelo(vsebina, odst)
                else:
                    dodaj_sliko(vsebina, r.width)
            if k < len(prosti):
                dodaj_odstavek(prosti[k])
    d.core_properties.title = brez_oznak(pdf.pot.stem)
    d.core_properties.language = "sl-SI"
    d.save(pot)
    return pot


def _v(notri: pymupdf.Rect, zunaj: pymupdf.Rect) -> bool:
    sredina = pymupdf.Point((notri.x0 + notri.x1) / 2, (notri.y0 + notri.y1) / 2)
    return sredina in zunaj


def _tabele(stran) -> list[tuple]:
    if not 4 <= len(stran.get_drawings()) <= 3000:
        return []
    try:
        return [(pymupdf.Rect(t.bbox), "tabela", t) for t in stran.find_tables(strategy="lines_strict").tables
                if t.row_count > 1 and t.col_count > 1]
    except Exception:
        return []


def _slike(stran) -> list[tuple]:
    """Slike in vektorske risbe; risbo (npr. graf) prenesemo kot sliko, kakršna je na strani."""
    tabele = [r for r, _, _ in _tabele(stran)]
    obmocja = [pymupdf.Rect(i["bbox"]) & stran.rect for i in stran.get_image_info()]
    if len(stran.get_drawings()) <= 20000:
        obmocja += [r & stran.rect for r in stran.cluster_drawings() if r.width > 60 and r.height > 60]
    obmocja = [r for r in obmocja if r.width > 30 and r.height > 30 and abs(r) < 0.85 * abs(stran.rect)
               and not any(_v(r, t) or _v(t, r) for t in tabele)]
    obmocja.sort(key=abs, reverse=True)
    izbrana: list[pymupdf.Rect] = []
    for r in obmocja:
        if not any(abs(r & z) > 0.5 * abs(r) for z in izbrana):
            izbrana.append(r)
    return [(r, "slika", stran.get_pixmap(clip=r, dpi=200).tobytes("png")) for r in izbrana]
