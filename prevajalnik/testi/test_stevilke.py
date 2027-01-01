"""Številke v tabelah: decimalna vejica, oštevilčenje in datumi pa ostanejo, kakršni so."""
import zipfile

import docx
import pymupdf
import pytest
from docx.shared import Pt
from pomoc import psevdo
from pptx import Presentation
from pptx.util import Inches

from prevajalnik.formati import odpri
from prevajalnik.formati.txt import Txt
from prevajalnik.stevilke import slovensko, v_tabeli

TABELA = [["Variable", "M", "SD", "95% CI"], ["Perceived stress", "18.42", "6.05", "[17.60, 19.24]"],
          ["Attachment anxiety", "-.42**", "(0.09)", "[-0.60, -0.24]"], ["Income", "1,204", "12,345.67", "2019"]]
PREVEDENA = [["18,42", "6,05", "[17,60; 19,24]"], ["-,42**", "(0,09)", "[-0,60; -0,24]"], ["1.204", "12.345,67", "2019"]]


def prevedi(pot, izhod="pdf"):
    dok = odpri(pot, izhod)
    for s in dok.segmenti:
        s.prevod = psevdo(s.besedilo)
    return dok.shrani(pot.parent, "prevod")[0]


@pytest.mark.parametrize("prej, potem", [
    ("18.42", "18,42"), ("−.42**", "−,42**"), ("<.001", "<,001"), ("3.1 ± 0.2", "3,1 ± 0,2"), ("[0.12, 0.45]", "[0,12; 0,45]"), ("(0.12,0.45)", "(0,12;0,45)"),
    ("F(2, 214) = 4.52, p < .001", "F(2, 214) = 4,52, p < ,001"), ("1,204", "1.204"), ("12,345.67", "12.345,67"), ("45.2%", "45,2%")])
def test_slovenski_zapis(prej, potem):
    assert slovensko(prej) == potem and len(prej) == len(potem)


@pytest.mark.parametrize("besedilo", ["12.5.2019", "2.1.3", "Q1.2", "v2.0", "10.1037/0003-066X", "1, 2, 3", "1,2", "2019", "—", ""])
def test_kar_ni_decimalna_stevilka_ostane(besedilo):
    assert slovensko(besedilo) == besedilo


def test_ostevilcenje_in_ze_slovenske_tabele():
    assert v_tabeli([["1.1", "3.42"], ["1.2", "3.50"], ["2.1", "4.01"]]) == {(0, 1): "3,42", (1, 1): "3,50", (2, 1): "4,01"}
    assert len(v_tabeli([["18.42", "3.42"], ["6.05", "3.50"]])) == 4
    assert v_tabeli([["0,45", "1,204"], ["12,3", "1.204"]]) == {}


def test_word(tmp_path):
    d = docx.Document()
    d.add_paragraph("2.1")
    t = d.add_table(len(TABELA), 4)
    for i, v in enumerate(TABELA):
        for j, c in enumerate(v):
            t.cell(i, j).text = c
    p = t.cell(1, 1).paragraphs[0]                 # Word številko pogosto razdeli na več delov
    p.clear()
    for del_ in ("18", ".4", "2"):
        p.add_run(del_).font.size = Pt(9)
    p.runs[1].bold = True
    d.save(tmp_path / "a.docx")
    n = docx.Document(prevedi(tmp_path / "a.docx"))
    assert [[c.text for c in v.cells][1:] for v in n.tables[0].rows][1:] == PREVEDENA and n.paragraphs[0].text == "2.1"
    teki = n.tables[0].cell(1, 1).paragraphs[0].runs
    assert [(r.text, r.bold, r.font.size) for r in teki] == [("18", None, Pt(9)), (",4", True, Pt(9)), ("2", None, Pt(9))]


def test_powerpoint(tmp_path):
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[6])
    t = s.shapes.add_table(len(TABELA), 4, 0, 0, Inches(8), Inches(3)).table
    for i, v in enumerate(TABELA):
        for j, c in enumerate(v):
            t.cell(i, j).text = c
    p.save(tmp_path / "a.pptx")
    n = Presentation(prevedi(tmp_path / "a.pptx")).slides[0].shapes[0].table
    assert [[c.text for c in v.cells][1:] for v in n.rows][1:] == PREVEDENA


def test_epub(tmp_path):
    celica = {"18.42": "<td><p><b>18</b>.42<sup>a</sup></p></td>", "6.05": "<td>6.05<br/>0.50</td>"}
    vrstice = "".join("<tr>" + "".join(celica.get(c, f"<td>{c}</td>") for c in v) + "</tr>" for v in TABELA)
    with zipfile.ZipFile(tmp_path / "a.epub", "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="o.opf"/></rootfiles></container>')
        z.writestr("o.opf", '<package xmlns="http://www.idpf.org/2007/opf"><manifest><item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest>'
                            '<spine><itemref idref="a"/></spine></package>')
        z.writestr("a.xhtml", f'<html xmlns="http://www.w3.org/1999/xhtml"><body><p>2.1</p><table><tbody>{vrstice}</tbody></table></body></html>')
    with zipfile.ZipFile(prevedi(tmp_path / "a.epub")) as z:
        stran = z.read("a.xhtml").decode()
    assert "<td><p><b>18</b>,42<sup>a</sup></p></td><td>6,05<br/>0,50</td><td>[17,60; 19,24]</td>" in stran
    assert "<td>1.204</td><td>12.345,67</td><td>2019</td>" in stran and "<p>2.1</p>" in stran


def test_besedilo():
    sestavi = lambda b: Txt.iz_besedila(b).sestavi()
    assert sestavi("Perceived stress\n18.42\n6.05\nResilience\n3.4\t1,204\n") == "Perceived stress\n18,42\n6,05\nResilience\n3,4\t1.204\n"
    assert sestavi("2.1\nMethod\n") == "2.1\nMethod\n"


@pytest.mark.parametrize("prikaz, smer, obreza", [(0, 0, False), (90, 90, True), (270, 270, False), (0, 90, True), (0, 270, False), (180, 180, True), (90, 0, False)])
def test_pdf(tmp_path, prikaz, smer, obreza):
    """Tudi široke tabele na ležečih straneh: besedilo je na strani zasukano, stran pa pogosto še enkrat v prikazu."""
    d = pymupdf.open()
    p = d.new_page(width=595, height=842)
    lega = {0: pymupdf.Matrix(1, 1), 90: pymupdf.Matrix(0, -1, 1, 0, 0, 842), 180: pymupdf.Matrix(-1, 0, 0, -1, 595, 842), 270: pymupdf.Matrix(0, 1, -1, 0, 595, 0)}[smer]

    def pisi(x, y, besedilo):
        p.insert_text(pymupdf.Point(x, y) * lega, besedilo, fontsize=10, fontname="helv", rotate=smer)
    for i, v in enumerate(TABELA):                                        # tabela brez črt
        for x, c in zip((72, 230, 300, 380), v):
            pisi(x, 100 + 15 * i, c)
    for y, n, naslov in ((60, "2.3", "Descriptive statistics"), (75, "2.4", "Another section title")):
        pisi(72, y, n)
        pisi(110, y, naslov)
    pisi(72, 200, "The mean of perceived stress was high in this sample.")
    for i in range(4):
        pisi(90, 300 + 25 * i, f"{1 - i / 5:.1f}")                       # osi grafa
        pisi(120 + 60 * i, 400, f"{i / 5:.1f}")
    if obreza:
        p.set_cropbox(pymupdf.Rect(20, 30, 585, 830))
    p.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(100, 500, 200, 520), "uri": "https://example.org"})
    p.set_rotation(prikaz)
    d.save(tmp_path / "a.pdf")

    def stran(pot):
        s = pymupdf.open(pot)[0]
        return s, {w[4]: pymupdf.Rect(w[:4]).tl for w in s.get_text("words")}
    (prej, staro), (potem, novo) = stran(tmp_path / "a.pdf"), stran(prevedi(tmp_path / "a.pdf"))
    for c in ("18,42", "6,05", "[17,60;", "19,24]", "-,42**", "(0,09)", "1.204", "12.345,67", "2019", "2.3", "2.4", "0.8", "0.2", "Perčeived"):
        assert c in novo, (c, novo)
    assert all(abs(novo[b] - staro[a]) < 4 for a, b in (("18.42", "18,42"), ("12,345.67", "12.345,67"), ("-.42**", "-,42**"), ("Perceived", "Perčeived")))
    assert not {"18.42", "6.05", "0,8", "0,2", "2,3", "Perceived"} & set(novo)
    assert (potem.rect, potem.rotation, potem.cropbox, potem.get_links()[0]["from"]) == (prej.rect, prej.rotation, prej.cropbox, prej.get_links()[0]["from"])
    word = docx.Document(prevedi(tmp_path / "a.pdf", "word"))
    assert "18,42\t6,05\t[17,60; 19,24]" in "\n".join(o.text for o in word.paragraphs)


@pytest.mark.parametrize("smer", [0, 90, 270])
def test_pdf_s_crtami_v_word(tmp_path, smer):
    d = pymupdf.open()
    p = d.new_page(width=842, height=595)
    for i, v in enumerate(TABELA):
        for j, c in enumerate(v):
            p.draw_rect((72 + 150 * j, 100 + 25 * i, 222 + 150 * j, 125 + 25 * i))
            p.insert_text((80 + 150 * j, 117 + 25 * i), c, fontsize=10)
    if smer:
        e = pymupdf.open()
        e.new_page(width=595, height=842).show_pdf_page(pymupdf.Rect(0, 0, 595, 842), d, 0, rotate=smer)
        d = e
    d.save(tmp_path / "a.pdf")
    t = docx.Document(prevedi(tmp_path / "a.pdf", "word")).tables[0]
    assert [[c.text for c in v.cells][1:] for v in t.rows][1:] == PREVEDENA
