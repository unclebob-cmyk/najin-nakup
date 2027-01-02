"""Napake, najdene na zbirki več kot 200 tujih PDF-jev. Vsak dokument sestavi test sam."""

import pymupdf
import pytest

from pomoc import psevdo
from prevajalnik.formati import odpri
from prevajalnik.formati.pdf import KREPKO, LEZECE, SERIFNO, STALNO, _slog

POVEDI = ["Participants completed the questionnaire twice", "within four weeks and reported their current", "symptoms of anxiety and depression on a scale",
          "from zero to three. The clinical interview was", "conducted by trained psychologists who did not", "know the results of the questionnaire at all.",
          "The agreement between both procedures was", "acceptable and did not depend on the age of", "participants or on the treatment that they had"]


def prevedi(pot, prevod=psevdo):
    k = odpri(pot)
    for s in k.segmenti:
        s.prevod = prevod(s.besedilo)
    return k, pymupdf.open(k.shrani(pot.parent, "prevod")[0])


def vrstice(stran):
    return [(pymupdf.Rect(v["bbox"]), "".join(s["text"] for s in v["spans"]).strip(), v["dir"])
            for b in stran.get_text("dict")["blocks"] for v in b.get("lines", ())]


def prekrivanja(stran):
    kosi = [(r + (0, 0.28 * r.height, 0, -0.28 * r.height), t) for r, t, smer in vrstice(stran) if t and smer[0] > 0.9]
    return [(t, u) for i, (a, t) in enumerate(kosi) for b, u in kosi[i + 1:] if (a & b).width > 2 and (a & b).height > 1]


@pytest.mark.parametrize("ukaz", ["(%s) '", '0 0 (%s) "'])
def test_redka_ukaza_za_izpis(tmp_path, ukaz):
    """Nekateri programi v Windowsih besedilo izpišejo z ukazoma ' in " na pomanjšan vgrajen list. Izvirnik se mora pobrisati v celoti."""
    d = pymupdf.open()
    stran = d.new_page(width=595, height=842)
    stran.insert_text((50, 30), " ", fontname="helv")
    pisava = stran.get_fonts()[0][0]
    vrstice_ = "\n".join(f"BT /helv 12 Tf 1 0 0 1 50 {-60 - 15 * n - 380 * (n > 4)} Tm {ukaz % v.replace('twice', chr(92) + '(twice' + chr(92) + ')')} ET"
                         for n, v in enumerate(POVEDI))
    obrazec = d.get_new_xref()
    d.update_object(obrazec, f"<</Type/XObject/Subtype/Form/BBox[0 0 793 1122]/Resources<</Font<</helv {pisava} 0 R>>>>>>")
    d.update_stream(obrazec, f"1 0 0 1 0 1122 cm q 1.333333 0 0 1.333333 0 0 cm 0 g\n{vrstice_}\nQ".encode())
    d.xref_set_key(stran.xref, "Resources", f"<</XObject<</Fm0 {obrazec} 0 R>>>>")
    d.update_stream(stran.get_contents()[0], b"q 1 0 0 1 0 841.9 cm q .75 0 0 .75 0 -841.5 cm /Fm0 Do Q Q")
    d.save(tmp_path / "a.pdf")
    _, p = prevedi(tmp_path / "a.pdf", str.upper)
    besedilo = p[0].get_text()
    assert besedilo == besedilo.upper() and besedilo.count("QUESTIONNAIRE") == 2 and "(TWICE)" in besedilo and not prekrivanja(p[0])


def test_izpolnjena_polja_obrazca_ostanejo(tmp_path):
    d = pymupdf.open()
    stran = d.new_page()
    stran.insert_text((60, 100), "Describe your current symptoms of anxiety:", fontsize=11)
    polje = pymupdf.Widget()
    polje.field_type, polje.field_name, polje.field_value = pymupdf.PDF_WIDGET_TYPE_TEXT, "odgovor", "I often feel nervous before exams"
    polje.rect = pymupdf.Rect(60, 115, 400, 135)
    stran.add_widget(polje)
    d.save(tmp_path / "a.pdf")
    k, p = prevedi(tmp_path / "a.pdf")
    assert [s.besedilo for s in k.segmenti] == ["Describe your current symptoms of anxiety:"]
    assert p[0].first_widget.field_value == "I often feel nervous before exams" and not prekrivanja(p[0])


def test_siroki_presledki_v_poravnani_vrstici(tmp_path):
    """LaTeX in Word pri obojestranski poravnavi razmakneta besede; odstavek mora ostati en sam."""
    d = pymupdf.open()
    stran = d.new_page()
    stran.insert_text((60, 100), "articles does not allow for the more detailed coding of all moderators", fontsize=11)
    desno = 60 + pymupdf.get_text_length("articles does not allow for the more detailed coding of all moderators", fontsize=11)
    stran.insert_text((60, 113), "in the present first analysis.", fontsize=11)
    drugi = "Therefore, the studies were all put into"
    stran.insert_text((desno - pymupdf.get_text_length(drugi, fontsize=11), 113), drugi, fontsize=11)
    stran.insert_text((60, 126), "groups based on the levels of each moderator.", fontsize=11)
    d.save(tmp_path / "a.pdf")
    k = odpri(tmp_path / "a.pdf")
    assert len(k.segmenti) == 1 and "analysis. Therefore, the studies" in k.segmenti[0].besedilo


def test_stolpca_tabele_ostaneta_locena(tmp_path):
    d = pymupdf.open()
    stran = d.new_page()
    stran.insert_text((60, 100), "Table 1. Items of the scale and the factors with the highest loading", fontsize=11)
    for n, (a, b) in enumerate((("I often feel sad.", "Depression"), ("I worry a lot.", "Anxiety"), ("I sleep well.", "Well-being"))):
        stran.insert_text((60, 114 + 13 * n), a, fontsize=11)
        stran.insert_text((165, 114 + 13 * n), b, fontsize=11)
    d.save(tmp_path / "a.pdf")
    besedila = [s.besedilo for s in odpri(tmp_path / "a.pdf").segmenti]
    assert not any("sad" in b and "Depression" in b for b in besedila)


@pytest.mark.parametrize("ime, slog", [("CMBX12", KREPKO), ("CMTI10", LEZECE), ("CMBXTI10", KREPKO | LEZECE), ("CMSL10", LEZECE), ("CMR10", 0), ("CMTT10", STALNO),
                                       ("SFBX1000", KREPKO), ("SFTI1095", LEZECE), ("SFRM1000", 0), ("SFTT1000", STALNO), ("NimbusRomNo9L-Medi", KREPKO),
                                       ("NimbusRomNo9L-MediItal", KREPKO | LEZECE), ("NimbusRomNo9L-Regu", 0), ("LMRomanSlant10-Regular", LEZECE),
                                       ("HelveticaNeue-Medium", 0), ("CMMI10", 0)])
def test_pisave_latexa(ime, slog):
    assert _slog({"font": ime, "flags": SERIFNO}) & ~SERIFNO == slog


@pytest.mark.parametrize("zasuk, smer", [(90, (0, -1)), (270, (0, 1))])
def test_napis_ob_navpicni_osi(tmp_path, zasuk, smer):
    d = pymupdf.open()
    stran = d.new_page()
    for n, v in enumerate(POVEDI):
        stran.insert_text((60, 420 + 14 * n), v, fontsize=11)
    stran.insert_text((100, 250), "Standard error of the mean", fontsize=9, rotate=zasuk)
    stran.insert_text((20, 700) if zasuk == 90 else (20, 300), "arXiv:1706.03762v5 [q-bio.NC] 6 Dec 2017", fontsize=14, rotate=zasuk)
    d.save(tmp_path / "a.pdf")
    k, p = prevedi(tmp_path / "a.pdf", lambda b: "Standardna napaka sredine" if "Standard" in b else b)
    napisi = {t: (r, s) for r, t, s in vrstice(p[0]) if abs(s[0]) < 0.1}
    r, s = napisi["Standardna napaka sredine"]
    izvirni = next(r for r, t, _ in vrstice(pymupdf.open(tmp_path / "a.pdf")[0]) if t.startswith("Standard error"))
    assert tuple(map(round, s)) == smer and abs(r.x0 - izvirni.x0) < 2 and abs((r.y0 + r.y1) - (izvirni.y0 + izvirni.y1)) < 6
    assert any(t.startswith("arXiv") for t in napisi) and not any("arXiv" in s.besedilo for s in k.segmenti)


def test_dokument_v_pisavi_pisalnega_stroja(tmp_path):
    d = pymupdf.open()
    stran = d.new_page()
    stran.insert_text((60, 72), " " * 20 + "METHOD AND RESULTS", fontsize=10, fontname="cour")
    stran.insert_text((60, 72), "152", fontsize=10, fontname="cour")
    for n, v in enumerate(POVEDI):
        stran.insert_text((60, 100 + 12 * n), v.replace("twice", "(twice)"), fontsize=10, fontname="cour")
    stran.insert_text((60, 300), "MEAN     4685     4828     5745", fontsize=10, fontname="cour")
    d.save(tmp_path / "a.pdf")
    k, p = prevedi(tmp_path / "a.pdf")
    assert any("(twice)" in s.besedilo for s in k.segmenti) and not any("4685" in s.besedilo for s in k.segmenti)
    lege = {t: r for r, t, _ in vrstice(p[0])}
    naslov = next(r for t, r in lege.items() if "METHOD" in t)
    assert "152" in lege and abs(naslov.x0 - 180) < 12


def test_izpis_statisticnega_programa_ostane(tmp_path):
    d = pymupdf.open()
    stran = d.new_page()
    for n, v in enumerate(POVEDI):
        stran.insert_text((60, 100 + 14 * n), v, fontsize=11)
    stran.insert_text((60, 300), "slope se t Prob import 0.1961 0.0671 2.92 0.0041", fontsize=9, fontname="cour")
    d.save(tmp_path / "a.pdf")
    assert len(odpri(tmp_path / "a.pdf").segmenti) == 1


@pytest.mark.parametrize("vrstic", [2, 3])
def test_viseci_zamik_v_literaturi(tmp_path, vrstic):
    """Prva vrstica vnosa je bolj levo od drugih; priimek ne sme biti odrezan."""
    d = pymupdf.open()
    stran = d.new_page()
    vnos = ["Duval, S. J. (2005). The trim and fill method. In H. R. Rothstein, A. J. Sutton, and", "M. Borenstein (Eds.), Publication bias in meta-analysis: Prevention and adjustment",
            "of results. Chichester, England: John Wiley and Sons."][:vrstic]
    for n, v in enumerate(vnos):
        stran.insert_text((82 if n else 70, 100 + 13 * n), v, fontsize=10)
    d.save(tmp_path / "a.pdf")
    _, p = prevedi(tmp_path / "a.pdf")
    nove = [(r, t) for r, t, _ in vrstice(p[0]) if t]
    assert nove[0][1].startswith("Duval") and abs(nove[0][0].x0 - 70) < 2 and all(abs(r.x0 - 82) < 2 for r, _ in nove[1:])


def test_besedilo_ob_okvirju(tmp_path):
    """Odstavek se ovija okoli okvirja z besedilom: ozek del, nato širok. Prevod ne sme čez okvir."""
    d = pymupdf.open()
    stran = d.new_page()
    for n, v in enumerate(POVEDI[:7]):
        stran.insert_text((60, 100 + 13 * n), v, fontsize=10)
    for n, v in enumerate(("acceptable and did not depend on the age of participants or on the treatment that they had", "received before the study, which speaks for the use of the questionnaire in practice.")):
        stran.insert_text((60, 191 + 13 * n), v, fontsize=10)
    for n, v in enumerate(("Key findings", "The questionnaire is short", "It detects severe symptoms", "It needs no special training")):
        stran.insert_text((330, 100 + 20 * n), v, fontsize=10)
    d.save(tmp_path / "a.pdf")
    k, p = prevedi(tmp_path / "a.pdf")
    dolg = next(s for s in k.segmenti if s.besedilo.startswith("Participants"))
    assert dolg.besedilo.count("<x") == 1 and "received before" in dolg.besedilo and not prekrivanja(p[0])
    assert all(r.x1 < 332 for r, t, _ in vrstice(p[0]) if r.x0 < 100 and r.y1 < 175)


def test_oznaka_v_prvi_vrstici(tmp_path):
    """»(35)   Besedilo« z nadaljevanjem pod oznako: prva vrstica prevoda ostane desno od oznake."""
    d = pymupdf.open()
    stran = d.new_page()
    stran.insert_text((60, 100), "(35)", fontsize=10)
    stran.insert_text((110, 100), "Generalized anxiety disorder", fontsize=10)
    desno = 110 + pymupdf.get_text_length("Generalized anxiety disorder", fontsize=10)
    stran.insert_text((desno - pymupdf.get_text_length("with severe panic attacks late at night", fontsize=10), 112), "with severe panic attacks late at night", fontsize=10)
    d.save(tmp_path / "a.pdf")
    _, p = prevedi(tmp_path / "a.pdf")
    assert not prekrivanja(p[0]) and all(r.x0 > 59 for r, _, _ in vrstice(p[0]))


def test_grske_crke_v_pisavi_symbol():
    from prevajalnik.formati.pdf import Pdf
    span = lambda t, pisava, x: dict(text=t, font=pisava, size=10, bbox=(x, 90, x + 40, 102), origin=(x, 100), flags=0, color=0)
    v = Pdf._vrstica([span("Cronbach's ", "Times", 50), span("\uf061", "SymbolMT", 100), span(" = .87", "Times", 110)], 0)
    assert v.besedilo == "Cronbach's α = .87"


def test_velik_pdf_ostane_majhen(tmp_path):
    """Pisave se shranijo enkrat za cel dokument, ne za vsak odstavek posebej."""
    d = pymupdf.open()
    for _ in range(12):
        stran = d.new_page()
        for n, v in enumerate(POVEDI):
            stran.insert_text((60, 80 + 60 * n), v, fontsize=11)
    d.save(tmp_path / "a.pdf")
    k = odpri(tmp_path / "a.pdf")
    for s in k.segmenti:
        s.prevod = psevdo(s.besedilo)
    assert k.shrani(tmp_path, "prevod")[0].stat().st_size < 120_000
