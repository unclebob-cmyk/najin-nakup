import re
import zipfile

import docx
import pymupdf
import pytest

from prevajalnik.formati import NapakaDatoteke, odpri
from pomoc import Motor

VSEBNIK = ('<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles>'
           '<rootfile full-path="OPS/c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
OPF = ('<package xmlns="http://www.idpf.org/2007/opf" version="2.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Heart Failure</dc:title>'
       '<dc:language>en</dc:language></metadata><manifest><item id="a" href="a%20b.xhtml" media-type="application/xhtml+xml"/>'
       '<item id="n" href="toc.ncx" media-type="application/x-dtbncx+xml"/></manifest><spine toc="n"><itemref idref="a"/></spine></package>')
NCX = '<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/"><navMap><navPoint id="p"><navLabel><text>First chapter</text></navLabel><content src="a%20b.xhtml"/></navPoint></navMap></ncx>'
STRAN = '''<?xml version="1.0"?><!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.1//EN" "http://www.w3.org/TR/xhtml11/DTD/xhtml11.dtd">
<html xmlns="http://www.w3.org/1999/xhtml" xml:lang="en"><head><title>x</title></head><body>
<h1>First&nbsp;chapter</h1><p class="k">The <em>acute</em> phase<a href="#n1"><sup>1</sup></a> lasts<br/>two days.</p>
<div>Loose text <img src="s.png" alt=""/> here<p>Inner paragraph</p>after it</div><pre>code stays here</pre>
<ul><li><b>Whole item is bold</b></li></ul></body></html>'''


def epub(pot, **dodatno):
    with zipfile.ZipFile(pot, "w") as z:
        for ime, vsebina in {"mimetype": "application/epub+zip", "META-INF/container.xml": VSEBNIK, "OPS/c.opf": OPF,
                             "OPS/toc.ncx": NCX, "OPS/a b.xhtml": STRAN, **dodatno}.items():
            z.writestr(ime, vsebina)
    return pot


def test_epub(tmp_path, prevedi):
    r, motor = prevedi(epub(tmp_path / "a.epub"), Motor(lambda t: t.upper().replace("<G", "<g").replace("</G", "</g").replace("<X", "<x")))
    poslano = [o["text"] for k in motor.klici for o in k[0]]
    assert "The <g1>acute</g1> phase<g2><g3>1</g3></g2> lasts<x1/>two days." in poslano
    assert "Whole item is bold" in poslano and "code stays here" not in poslano
    z = zipfile.ZipFile(r.delo.datoteke[0])
    assert z.infolist()[0].filename == "mimetype" and z.infolist()[0].compress_type == zipfile.ZIP_STORED
    stran = z.read("OPS/a b.xhtml").decode()
    for del_ in ('<p class="k">THE <em>ACUTE</em> PHASE<a href="#n1"><sup>1</sup></a> LASTS<br/>TWO DAYS.</p>', "FIRST\u00a0CHAPTER",
                 'LOOSE TEXT <img src="s.png" alt=""/> HERE<p>INNER PARAGRAPH</p>AFTER IT', "<li><b>WHOLE ITEM IS BOLD</b></li>", "code stays here", 'xml:lang="sl"'):
        assert del_ in stran, del_
    assert "<text>FIRST CHAPTER</text>" in z.read("OPS/toc.ncx").decode()
    assert re.search(r"HEART FAILURE</dc:title><dc:language>sl<", z.read("OPS/c.opf").decode())


def test_epub_s_povrsnim_zapisom(tmp_path, prevedi):
    """Značke, kot so dovoljene v HTML, ne pa v knjigi: brez narekovajev, brez zaključka, lastnost brez vrednosti."""
    stran = ('<html xmlns="http://www.w3.org/1999/xhtml"><head><meta charset=utf-8><title>x</title></head><body><h1 class=naslov>The study</h1>'
             '<p>See <img src=a/x.png alt="5 > 4" hidden> the figure.<br></br>It was small.</p><hr><p class=k>Last one.</p></body></html>')
    r, motor = prevedi(epub(tmp_path / "a.epub", **{"OPS/a b.xhtml": stran}), Motor(str.upper))
    poslano = [re.sub(r"<[^>]+>", "|", o["text"]) for k in motor.klici for o in k[0]]
    assert {"The study", "See | the figure.|It was small.", "Last one."} <= set(poslano)
    nova = zipfile.ZipFile(r.delo.datoteke[0]).read("OPS/a b.xhtml").decode()
    assert '<h1 class="naslov">THE STUDY</h1>' in nova and '<img src="a/x.png" alt="5 &gt; 4" hidden="hidden"/>' in nova and ".png&gt;" not in nova


def test_epub_z_zascito(tmp_path):
    pot = epub(tmp_path / "a.epub", **{"META-INF/encryption.xml": '<e><CipherReference URI="OPS/a%20b.xhtml"/></e>'})
    with pytest.raises(NapakaDatoteke, match="DRM"):
        odpri(pot)


def test_txt_zdruzi_prelomljene_vrstice(tmp_path, prevedi):
    (tmp_path / "a.txt").write_text("The first paragraph is\nbroken by hand.\n\nThe second one.\n", "utf-8")
    r, motor = prevedi(tmp_path / "a.txt")
    assert [o["text"] for o in motor.klici[0][0]] == ["The first paragraph is broken by hand.", "The second one."]
    assert r.delo.datoteke[0].read_text("utf-8-sig").count("\n\n") == 1


def pdf(pot, strani):
    d = pymupdf.open()
    for vsebina in strani:
        s = d.new_page()
        for okvir, html in vsebina:
            s.insert_htmlbox(okvir, html)
    d.save(pot)
    return pot


STOLPEC = ('<p style="text-align:justify;font-size:11pt">' + "The quick assessment of every patient is essential for a good outcome of the treatment. " * 5 +
           "This one sentence of ours starts here and</p>")


def test_pdf_poved_cez_dva_stolpca(tmp_path, prevedi):
    pot = pdf(tmp_path / "a.pdf", [[((50, 60, 280, 400), STOLPEC), ((310, 60, 540, 400), '<p style="font-size:11pt">ends only in the next column of the page, where the text goes on for a while.</p>')]])
    r, motor = prevedi(pot)
    poslano = [o["text"] for k in motor.klici for o in k[0]]
    assert len(poslano) == 1 and "starts here and <x1/>ends only" in poslano[0]
    with pymupdf.open(r.delo.datoteke[0]) as d:
        assert "patient " not in d[0].get_text()
        assert "endš" in d[0].get_text(clip=(300, 0, 595, 842)) and "endš" not in d[0].get_text(clip=(0, 0, 300, 842))


def test_pdf_ohrani_stevilke_in_enacbe(tmp_path, prevedi):
    pot = pdf(tmp_path / "a.pdf", [[((50, 60, 500, 90), "<p>Measured values of the sample</p>"), ((50, 100, 500, 130), "<p>x = 3.14 + y</p>"), ((50, 140, 500, 170), "<p>42</p>")]])
    r, motor = prevedi(pot)
    assert [o["text"] for o in motor.klici[0][0]] == ["Measured values of the sample"]
    with pymupdf.open(r.delo.datoteke[0]) as d:
        assert "x = 3.14 + y" in d[0].get_text() and "42" in d[0].get_text()


def sken(stran):
    """Stran spremeni v sliko."""
    slika = stran.get_pixmap(dpi=100).tobytes("png")
    d = pymupdf.open()
    d.new_page().insert_image(d[0].rect, stream=slika)
    return d


def test_skeniran_pdf_gre_v_word(tmp_path, prevedi):
    d = pymupdf.open(pdf(tmp_path / "b.pdf", [[((50, 60, 500, 90), "<p>Scanned text</p>")]]))
    sken(d[0]).save(tmp_path / "a.pdf")
    r, motor = prevedi(tmp_path / "a.pdf")
    assert r.delo.datoteke[0].suffix == ".docx" and not r.delo.vrstice
    w = docx.Document(r.delo.datoteke[0])
    assert [p.text for p in w.paragraphs if p.text] == ["Naslov s skena", "Besedilo s skena."]
    assert w.tables[0].cell(1, 0).text == "č"


def test_slikovna_platnica_ne_spremeni_knjige_v_word(tmp_path, prevedi):
    strani = pymupdf.open(pdf(tmp_path / "b.pdf", [[((50, 60, 500, 400), f"<p>This is the text of page number {n}.</p>")] for n in range(5)]))
    knjiga = sken(strani[0])
    knjiga.insert_pdf(strani, from_page=1)
    knjiga.save(tmp_path / "a.pdf")
    r, _ = prevedi(tmp_path / "a.pdf")
    assert r.delo.datoteke[0].suffix == ".pdf" and "Stran 1 je slika" in r.delo.opozorila[0]


def test_zaklenjen_pdf(tmp_path):
    d = pymupdf.open()
    d.new_page()
    d.save(tmp_path / "a.pdf", encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="x", owner_pw="y")
    with pytest.raises(NapakaDatoteke, match="geslom"):
        odpri(tmp_path / "a.pdf")


def test_pdf_koda_v_povedi_ostane_tipkana(tmp_path, prevedi):
    pot = pdf(tmp_path / "a.pdf", [[((50, 60, 500, 120), "<p>The function <span style='font-family:monospace'>parse_input</span> reads the data from the file before the analysis.</p>")]])
    r, motor = prevedi(pot, Motor(lambda t: "Funkcija <g1>parse_input</g1> pred analizo prebere podatke iz datoteke."))
    assert motor.klici[0][0][0]["text"] == "The function <g1>parse_input</g1> reads the data from the file before the analysis."
    with pymupdf.open(r.delo.datoteke[0]) as d:
        pisave = {s["text"].strip(): s["flags"] & 8 for b in d[0].get_text("dict")["blocks"] for v in b["lines"] for s in v["spans"]}
    assert pisave["parse_input"] and not pisave["Funkcija"]


@pytest.mark.parametrize("koncnica", [".pdf", ".epub", ".docx"])
def test_izvirnik_ni_zaklenjen(tmp_path, koncnica):
    pot = tmp_path / f"a{koncnica}"
    if koncnica == ".pdf":
        pdf(pot, [[((50, 60, 500, 90), "<p>Measured values</p>")]])
    elif koncnica == ".epub":
        epub(pot)
    else:
        d = docx.Document()
        d.add_paragraph("Measured values")
        d.save(pot)
    dok = odpri(pot)
    pot.unlink()            # v sistemu Windows to ne uspe, če program datoteko drži odprto
    (tmp_path / "izhod").mkdir()
    assert dok.segmenti and dok.shrani(tmp_path / "izhod", "b")[0].exists()


def test_pdf_uvodna_beseda_je_v_isti_povedi(tmp_path, prevedi):
    pot = pdf(tmp_path / "a.pdf", [[((50, 60, 110, 90), "<p><b>Keywords</b></p>"), ((118, 60, 500, 90), "<p>treatment, early diagnosis, survival</p>"),
                                    ((50, 120, 110, 150), "<p>Low</p>"), ((118, 120, 500, 150), "<p>Discharge with follow-up in two weeks</p>")]])
    _, motor = prevedi(pot, Motor(lambda t: t.replace("Keywords", "Ključne besede")))
    assert [o["text"] for o in motor.klici[0][0]] == ["<g1>Keywords</g1> treatment, early diagnosis, survival", "Low", "Discharge with follow-up in two weeks"]
