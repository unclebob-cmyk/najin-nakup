import re
import zipfile

import docx
import pytest
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn
from lxml import etree
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE
from pptx.util import Inches

from prevajalnik.formati import NapakaDatoteke, odpri
from pomoc import Motor

PRIMER = {
    "Patients with <g1>acute</g1> heart failure<x1/> were <g2>excluded</g2>.": "<g2>Izključeni</g2> so bili bolniki z <g1>akutnim</g1> srčnim popuščanjem<x1/>.",
    "See <g1>Figure 1</g1> and <g2>the guideline</g2> for details.": "Za podrobnosti glejte <g2>smernico</g2> in <g1>sliko 1</g1>.",
}


def odstavek(d, xml):
    p = parse_xml(f'<w:p {nsdecls("w", "r", "m")}>{xml}</w:p>')
    d.element.body.insert(0, p)
    return p


def test_word_oblika_polja_povezave(tmp_path, prevedi):
    d = docx.Document()
    odstavek(d, '<w:r><w:t xml:space="preserve">Patients with </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>acu</w:t></w:r>'
                '<w:proofErr w:type="spellStart"/><w:r w:rsidR="00AA"><w:rPr><w:b/><w:lang w:val="en-US"/></w:rPr><w:t>te</w:t></w:r>'
                '<w:r><w:t xml:space="preserve"> heart failure</w:t></w:r><m:oMath><m:r><m:t>x</m:t></m:r></m:oMath>'
                '<w:r><w:t xml:space="preserve"> were </w:t></w:r><w:r><w:rPr><w:i/></w:rPr><w:t>excluded</w:t></w:r><w:r><w:t>.</w:t></w:r>')
    odstavek(d, '<w:r><w:t xml:space="preserve">See </w:t></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r>'
                '<w:r><w:instrText> REF _Ref1 \\h </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>Figure 1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r><w:r><w:t xml:space="preserve"> and </w:t></w:r>'
                '<w:hyperlink r:id="rId99"><w:r><w:t>the guideline</w:t></w:r></w:hyperlink><w:r><w:t xml:space="preserve"> for details.</w:t></w:r>')
    d.save(tmp_path / "a.docx")
    r, motor = prevedi(tmp_path / "a.docx", Motor(lambda t: PRIMER[t]))
    assert not r.delo.za_preverjanje
    odst = docx.Document(r.delo.datoteke[0]).element.body.findall(qn("w:p"))
    besedilo = lambda p: "".join(t.text for t in p.iter(qn("w:t")))
    assert besedilo(odst[0]) == "Za podrobnosti glejte smernico in sliko 1."
    assert besedilo(odst[1]) == "Izključeni so bili bolniki z akutnim srčnim popuščanjem."
    # Polje ostane celo: začetek, ukaz, ločilo, izpis, konec.
    polje = [e.get(qn("w:fldCharType")) or e.text for e in odst[0].iter(qn("w:fldChar"), qn("w:instrText"), qn("w:t"))]
    i = polje.index("begin")
    assert polje[i:i + 5] == ["begin", " REF _Ref1 \\h ", "separate", "sliko 1", "end"]
    povezava = odst[0].find(qn("w:hyperlink"))
    assert besedilo(povezava) == "smernico" and povezava.get(qn("r:id")) == "rId99"
    krepko = [besedilo(x) for x in odst[1].iter(qn("w:r")) if x.find(qn("w:rPr") + "/" + qn("w:b")) is not None]
    assert krepko == ["akutnim"]
    assert len(list(odst[1].iter(qn("m:oMath")))) == 1


def test_word_kazalo_cez_vec_odstavkov_in_stran(tmp_path, prevedi):
    d = docx.Document()
    odstavek(d, '<w:r><w:t>Second chapter</w:t></w:r><w:r><w:tab/></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText>PAGEREF _a</w:instrText></w:r>'
                '<w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>7</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r>')
    odstavek(d, '<w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText> TOC \\o "1-3" </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r>'
                '<w:r><w:t>First chapter</w:t></w:r><w:r><w:tab/></w:r><w:r><w:t>1</w:t></w:r>')
    d.save(tmp_path / "a.docx")
    r, motor = prevedi(tmp_path / "a.docx")
    assert [o["text"] for o in motor.klici[0][0]] == ["First chapter<x1/>1", "Second chapter"]
    xml = zipfile.ZipFile(r.delo.datoteke[0]).read("word/document.xml").decode()
    assert re.findall(r'fldCharType="(\w+)"', xml) == ["begin", "separate", "begin", "separate", "end", "end"]


def test_word_glave_opombe_polja_besedila(tmp_path, prevedi):
    d = docx.Document()
    d.sections[0].header.paragraphs[0].text = "Running header text"
    t = d.add_table(1, 1)
    t.cell(0, 0).text = "Cell content"
    odstavek(d, '<w:r><w:pict><v:shape xmlns:v="urn:schemas-microsoft-com:vml"><v:textbox><w:txbxContent><w:p><w:r><w:t>Inside the box</w:t></w:r></w:p>'
                '</w:txbxContent></v:textbox></v:shape></w:pict></w:r><w:r><w:t>Around the box</w:t></w:r>')
    d.save(tmp_path / "a.docx")
    r, _ = prevedi(tmp_path / "a.docx", Motor(lambda s: "Š " + s))
    z = zipfile.ZipFile(r.delo.datoteke[0])
    vse = "".join(z.read(i).decode() for i in z.namelist() if re.match(r"word/(document|header\d)\.xml", i))
    for s in ("Running header text", "Cell content", "Inside the box", "Around the box"):
        assert vse.count("Š " + s) == 1
    assert 'w:val="sl-SI"' in z.read("word/styles.xml").decode()


def test_powerpoint(tmp_path, prevedi):
    p = Presentation()
    s = p.slides.add_slide(p.slide_layouts[1])
    s.shapes.title.text = "Treatment options"
    s.placeholders[1].text = "A fairly long bullet point that describes the first treatment option in some detail"
    s.notes_slide.notes_text_frame.text = "Remember to mention the side effects"
    podatki = CategoryChartData()
    podatki.categories = ["Control group", "Treatment group"]
    podatki.add_series("Mortality rate", (1, 2))
    s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(1), Inches(4), Inches(4), Inches(2), podatki)
    p.save(tmp_path / "a.pptx")
    r, motor = prevedi(tmp_path / "a.pptx", Motor(lambda t: "Šš " + t + " čez rob" * 3))
    n = Presentation(r.delo.datoteke[0]).slides[0]
    assert n.shapes.title.text.startswith("Šš Treatment options")
    assert n.notes_slide.notes_text_frame.text.startswith("Šš Remember")
    graf = next(x.chart for x in n.shapes if x.has_chart)
    assert list(graf.plots[0].categories)[0].startswith("Šš Control group")
    assert 'fontScale="' in etree.tostring(n.placeholders[1]._element).decode()
    assert {o["kind"] for o in motor.klici[0][0]} == {"slide title", "slide text", "speaker notes", "chart label"}


def test_poskodovana_in_stara_datoteka(tmp_path):
    (tmp_path / "a.docx").write_bytes(b"ni zip")
    (tmp_path / "a.doc").write_bytes(b"staro")
    (tmp_path / "geslo.docx").write_bytes(b"\xd0\xcf\x11\xe0" + "EncryptedPackage".encode("utf-16-le"))
    (tmp_path / "staro.pptx").write_bytes(b"\xd0\xcf\x11\xe0 PowerPoint 97")
    for ime, sporocilo in (("a.docx", "poškodovana. Odpri jo v Wordu"), ("geslo.docx", "zaščitena z geslom"), ("staro.pptx", "stari obliki. .*kot .pptx")):
        with pytest.raises(NapakaDatoteke, match=sporocilo):
            odpri(tmp_path / ime)
    with pytest.raises(NapakaDatoteke, match="shrani kot .docx"):
        odpri(tmp_path / "a.doc")


def test_poskodovan_del_se_pokaze_pred_prevodom(tmp_path):
    """Napaka v katerem koli delu datoteke se mora pokazati takoj, ne šele ob shranjevanju že narejenega (in plačanega) prevoda."""
    pot = tmp_path / "a.docx"
    d = docx.Document()
    d.add_paragraph("Anxiety and depression often occur together.")
    d.save(pot)
    with zipfile.ZipFile(pot) as z:
        mesto = z.getinfo("word/theme/theme1.xml").header_offset + 30 + len("word/theme/theme1.xml") + 40
    podatki = bytearray(pot.read_bytes())
    podatki[mesto] ^= 0xFF
    pot.write_bytes(podatki)
    with pytest.raises(NapakaDatoteke, match="poškodovana"):
        odpri(pot)
