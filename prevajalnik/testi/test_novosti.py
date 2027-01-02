"""Druge možnosti, zapis, zgodovina, iskanje po prevodih, PDF z obema jezikoma in pregled v Wordu, vse brez okna."""
import copy
import zipfile

import docx
import pymupdf
import pytest
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls, qn

from pomoc import Motor
from prevajalnik.claude import Moznost
from prevajalnik.delo import Delo, Vrstica
from prevajalnik.formati import NapakaDatoteke
from prevajalnik.formati.dvojno import dvojni_pdf
from prevajalnik.iskanje import KRAJSE_BESEDILO, poisci
from prevajalnik.pregled_word import izvozi, uvozi
from prevajalnik.preverjanje import opozorila_o_zapisu
from prevajalnik.prevod import Moznosti, Naloga, druge_moznosti
from prevajalnik.segment import poved_okoli, prenesi_oznake, za_branje, zamenjave
from prevajalnik.shramba import NAJVEC_BESEDIL, Spomin
from test_epub_txt_pdf import pdf

PREVODI = {
    "Resilience was <g1>higher</g1> in the second group (p < .05).": "Odpornost je bila v drugi skupini <g1>višja</g1> (p < ,05).",
    "Anxiety did not change.": "Anksioznost se ni spremenila.",
    "Results": "Rezultati",
}


@pytest.fixture
def delo(tmp_path):
    d = docx.Document()
    p = d.add_paragraph("Resilience was ")
    p.add_run("higher").bold = True
    p.add_run(" in the second group (p < .05).")
    for besedilo in ("Anxiety did not change.", "Results", "Results"):
        d.add_paragraph(besedilo)
    d.save(tmp_path / "a.docx")
    spomin = Spomin()
    r = Naloga(tmp_path / "a.docx", Motor(PREVODI.__getitem__), Moznosti("psihologija"), spomin).zazeni()
    r.delo.shrani(spomin)
    return r.delo, spomin


@pytest.mark.parametrize("staro, novo, pricakovano", [
    ("<g1>odpornost</g1> je", "prožnost je", "<g1>prožnost</g1> je"),
    ("To je <x1/> in <g2>krepko <x3/></g2>.", "To je ◆ ter krepko ◆.", "To je <x1/> ter <g2>krepko <x3/></g2>."),
    ("Nespremenjeno <g1>besedilo</g1>.", "Nespremenjeno besedilo.", "Nespremenjeno <g1>besedilo</g1>."),
    ("", "Novo", "Novo"),
])
def test_prenesi_oznake(staro, novo, pricakovano):
    assert prenesi_oznake(staro, novo) == pricakovano


def test_zamenjave_in_poved():
    staro, novo = "Odpornost je bila visoka, ◆ pa nizka.", "Prožnost je bila visoka, ◆ pa nizka."
    assert zamenjave(staro, novo) == [(0, 9, "Prožnost")] and zamenjave(staro, staro) == []
    assert zamenjave(staro, "Odpornost ◆ je bila visoka, pa nizka.") is None        # slika bi se premaknila
    besedilo = "Prvi stavek (npr. ta). Drugi je M = 2,3. Tretji."
    a, b = poved_okoli(besedilo, besedilo.index("Drugi"), besedilo.index("Drugi") + 5)
    assert besedilo[a:b].strip() == "Drugi je M = 2,3."


@pytest.mark.parametrize("en, sl, del_opozorila", [
    ("The effect was significant (p < .05).", "Učinek je bil pomemben (p > ,05).", "znake za primerjavo"),
    ("The mean was 21.4 years.", "Povprečje je bilo 21.4 leta.", "Decimalna pika"),
    ("This was shown before (Neff, 2003).", "To je že znano.", "navedbo vira"),
    ("The sample was small.", "Vzorec je bil bil majhen.", "Podvojena beseda: bil"),
    ("The sample (students) was small.", "Vzorec (študenti je bil majhen.", "oklepaj"),
])
def test_opozorila_o_zapisu(en, sl, del_opozorila):
    najdena = opozorila_o_zapisu(en, sl)
    assert len(najdena) == 1 and del_opozorila in najdena[0]


@pytest.mark.parametrize("en, sl", [
    ("The effect was significant (p < .05).", "Učinek je bil pomemben (p < ,05)."),
    ("Smith and Jones (2019) reported 1,204 cases.", "Smith in Jones (2019) poročata o 1.204 primerih."),
    ("See Section 2.1 (World Health Organization [WHO], 2020).", "Glej poglavje 2.1 (Svetovna zdravstvena organizacija [WHO], 2020)."),
    ("Data were collected twice (May, 2019).", "Podatki so bili zbrani dvakrat (maj 2019)."),
    ("Table 2.1 shows that 21.4% agreed.", "V tabeli 2.1 vidimo, da se je strinjalo 21,4 % udeležencev."),
    ("Scores > 10 indicate risk.", "Rezultat nad 10 pomeni tveganje."),
    ("When she was afraid, he left.", "Ko je je bilo strah, je odšel."),
    ("Options: a) yes, b) no.", "Možnosti: a) da, b) ne."),
])
def test_zapis_brez_laznih_opozoril(en, sl):
    assert opozorila_o_zapisu(en, sl) == []


def test_druge_moznosti_izloci_neuporabne():
    prevod = "Prva poved. Odpornost ◆ je bila visoka. Zadnja."

    class M(Motor):
        def moznosti(self, izvirnik, prevod, poved):
            self.vprasano = izvirnik, prevod, poved
            return [Moznost(b, p, "", "resilience", b.lower()) for b, p in (
                ("Prožnost", "Prožnost ◆ je bila visoka."), ("Prožnost", "Prožnost ◆ je bila visoka."), ("Odpornost", "Odpornost ◆ je bila visoka."),
                ("Trdnost", "Trdnost je bila visoka."), ("Rezilientnost", "⟦Rezilientnost⟧ ◆ je bila visoka."))]
    motor = M()
    (a, b), moznosti = druge_moznosti("Resilience ◆ was high.", prevod, 12, 21, motor, "psihologija", "", [("resilience", "odpornost")], [], "A study.")
    assert prevod[a:b].strip() == "Odpornost ◆ je bila visoka." and "⟦Odpornost⟧ ◆ je" in motor.vprasano[2]
    assert [m.besede for m in moznosti] == ["Prožnost"] and motor.sistem[-1] == "A study."


def test_povzetek_dokumenta_gre_k_vsakemu_kosu(tmp_path):
    (tmp_path / "a.txt").write_text("\n\n".join(f"The resilience of group {n} was measured with a short questionnaire." for n in range(40)), "utf-8")
    spomin = Spomin()
    for _ in range(2):                          # drugič povzetek pride iz spomina
        motor = Motor()
        r = Naloga(tmp_path / "a.txt", motor, Moznosti(), spomin).zazeni()
        assert motor.sistem[-1] == r.delo.povzetek_dokumenta == "A study of patients."
    r.delo.shrani(spomin)
    assert Delo.nalozi(spomin, r.delo.id).povzetek_dokumenta == "A study of patients."


def test_zgodovina_krajsih_besedil():
    spomin = Spomin()
    st = spomin.zapisi_besedilo("First text.", "Prvo besedilo.")
    spomin.zapisi_besedilo("Second text.", "Drugo besedilo.")
    spomin.popravi_besedilo(st, "Popravljeno besedilo.")
    assert [(en, sl) for _, _, en, sl in spomin.besedila()] == [("Second text.", "Drugo besedilo."), ("First text.", "Popravljeno besedilo.")]
    for n in range(NAJVEC_BESEDIL + 5):
        spomin.zapisi_besedilo(f"Text {n}", "Besedilo")
    assert len(spomin.besedila()) == NAJVEC_BESEDIL
    spomin.pocisti()
    assert not spomin.besedila()


def test_iskanje_po_prevodih(delo):
    d, spomin = delo
    spomin.zapisi_besedilo("Resilience matters.\nAnother line.", "Odpornost je pomembna.\nDruga vrstica.")
    zadetki = poisci(spomin, "resilience")
    assert [(z.ime, z.vrstica) for z in zadetki] == [("a.docx", 0), (KRAJSE_BESEDILO, 0)]
    assert zadetki[0].sl == "Odpornost je bila v drugi skupini višja (p < ,05)." and zadetki[1].sl == "Odpornost je pomembna."
    assert len(poisci(spomin, "odpornosti")) == 2                                   # v drugem sklonu
    assert len(poisci(spomin, "Results")) == 1                                      # enak odstavek samo enkrat
    assert not poisci(spomin, "depresija") and not poisci(spomin, " ") and not poisci(spomin, "(")


def test_pdf_z_obema_jezikoma(tmp_path):
    izvirnik = pdf(tmp_path / "a.pdf", [[((50, 60, 500, 120), "<p>First page</p>")], [((50, 60, 500, 120), "<p>Second page</p>")]])
    prevod = pdf(tmp_path / "b.pdf", [[((50, 60, 500, 120), "<p>Prva stran</p>")], [((50, 60, 500, 120), "<p>Druga stran</p>")]])
    with pymupdf.open(izvirnik) as d:
        d[1].set_rotation(90)
        d.saveIncr()
    dvojni_pdf(izvirnik, prevod, tmp_path / "oba.pdf")
    with pymupdf.open(tmp_path / "oba.pdf") as d:
        assert len(d) == 2
        levo, desno = (d[0].search_for(b)[0] for b in ("First page", "Prva stran"))
        assert levo.x1 < d[0].rect.width / 2 < desno.x0 and abs(levo.y0 - desno.y0) < 2
        assert d[1].rect.width > d[0].rect.width and "Second" in d[1].get_text() and "Druga" in d[1].get_text()
    with pytest.raises(NapakaDatoteke):
        dvojni_pdf(izvirnik, prevod, tmp_path)


def _sledi(celica, izbrisi, vstavi):
    """Kakor da bi v Wordu s sledenjem spremembam zamenjal eno besedo."""
    r = next(r for r in celica._tc.iter(qn("w:r")) if izbrisi in r.findtext(qn("w:t")))
    pred, za = r.findtext(qn("w:t")).split(izbrisi)
    lastnosti = 'w:id="9" w:author="L" w:date="2027-01-02T10:00:00Z"'
    deli = [copy.deepcopy(r), parse_xml(f'<w:del {nsdecls("w")} {lastnosti}><w:r><w:delText>{izbrisi}</w:delText></w:r></w:del>'),
            parse_xml(f'<w:ins {nsdecls("w")} {lastnosti}><w:r><w:t>{vstavi}</w:t></w:r></w:ins>'), copy.deepcopy(r)]
    for del_, besedilo in ((deli[0], pred), (deli[3], za)):
        del_.find(qn("w:t")).text = besedilo
        del_.find(qn("w:t")).set(qn("xml:space"), "preserve")
    for del_ in deli:
        r.addprevious(del_)
    r.getparent().remove(r)


def test_pregled_v_wordu(delo, tmp_path):
    d, spomin = delo
    pot = tmp_path / "pregled.docx"
    izvozi(d, pot, spomin)
    with zipfile.ZipFile(pot) as z:
        assert 'w:val="sl-SI"' in z.read("word/document.xml").decode()
    w = docx.Document(pot)
    vrstice = {v.cells[1].text: v for v in w.tables[0].rows}
    assert len([v for v in w.tables[0].rows if v.cells[1].text == "Results"]) == 1     # ponovljen odstavek samo enkrat
    _sledi(vrstice["Resilience was higher in the second group (p < .05)."].cells[2], "višja", "večja")
    vrstice["Results"].cells[2].text = "Izsledki"
    odstavek = vrstice["Anxiety did not change."].cells[2].paragraphs[0]
    w.add_comment(odstavek.runs, "Ali je to res?", author="Lektor")
    w.save(pot)

    d = Delo.nalozi(spomin, d.id)                                                   # tudi po ponovnem zagonu programa
    uvoz = uvozi(d, pot, spomin)
    assert (uvoz.spremenjene, uvoz.pripombe, uvoz.preskocene) == ([0, 2, 3], [1], [])
    assert d.vrstice[0].prevod == "Odpornost je bila v drugi skupini <g1>večja</g1> (p < ,05)." and d.vrstice[0].popravljeno
    assert [v.prevod for v in d.vrstice[2:]] == ["Izsledki", "Izsledki"] and d.vrstice[1].prevod == "Anksioznost se ni spremenila."
    assert d.vrstice[1].opozorila == ["Pripomba iz Worda: Ali je to res?"] and d.neshranjeno
    ponovno = uvozi(d, pot, spomin)
    assert not ponovno.spremenjene and not ponovno.pripombe
    d.zapisi(spomin)
    assert [p.text for p in docx.Document(d.datoteke[0]).paragraphs][2:] == ["Izsledki", "Izsledki"]


def test_uvoz_ne_prepise_novejsega_popravka(delo, tmp_path):
    d, spomin = delo
    izvozi(d, tmp_path / "pregled.docx", spomin)
    w = docx.Document(tmp_path / "pregled.docx")
    next(v for v in w.tables[0].rows if v.cells[1].text == "Results").cells[2].text = "Izsledki"
    w.save(tmp_path / "pregled.docx")
    d.popravi(2, "Ugotovitve", spomin)
    uvoz = uvozi(d, tmp_path / "pregled.docx", spomin)
    assert uvoz.preskocene == [2] and not uvoz.spremenjene and za_branje(d.vrstice[2].prevod) == "Ugotovitve"


def test_uvoz_druge_datoteke(delo, tmp_path):
    d, spomin = delo
    (tmp_path / "ni.docx").write_text("ni word")
    for pot, del_napake in ((tmp_path / "a.docx", "ni datoteka za pregled"), (tmp_path / "ni.docx", "ni mogoče prebrati")):
        with pytest.raises(NapakaDatoteke, match=del_napake):
            uvozi(d, pot, spomin)


def test_isto_datoteko_lahko_uvozis_veckrat(delo, tmp_path):
    d, spomin = delo
    pot = tmp_path / "pregled.docx"
    izvozi(d, pot, spomin)

    def popravi_v_wordu(besedilo):
        w = docx.Document(pot)
        next(v for v in w.tables[0].rows if v.cells[1].text == "Results").cells[2].text = besedilo
        w.save(pot)
        return uvozi(Delo.nalozi(spomin, d.id), pot, spomin)
    for besedilo in ("Izsledki", "Izsledki raziskave"):
        uvoz = popravi_v_wordu(besedilo)
        assert uvoz.spremenjene == [2, 3] and not uvoz.preskocene
        assert Delo.nalozi(spomin, d.id).vrstice[2].prevod == besedilo
    assert popravi_v_wordu("Rezultati").preskocene == [2]                   # nazaj na besedilo ob izvozu: pove, a ne prepiše
    Delo.nalozi(spomin, d.id).popravi(2, "Ugotovitve", spomin)
    assert not popravi_v_wordu("Izsledki raziskave").preskocene             # spremenjeno samo v programu
    assert popravi_v_wordu("Novo").preskocene == [2]                        # spremenjeno v obeh


def test_kopiji_dveh_pregledovalcev_se_ne_povozita(tmp_path):
    spomin = Spomin(tmp_path / "spomin.db")
    d = Delo(tmp_path / "a.docx", [tmp_path / "b.docx"], [Vrstica(f"Text {i}", f"Besedilo {i}") for i in range(5)])
    d.shrani(spomin)
    izvozi(d, tmp_path / "pregled.docx", spomin)

    def kopija(ime, popravki, iz="pregled.docx"):
        w = docx.Document(tmp_path / iz)
        for v in w.tables[0].rows[1:]:
            v.cells[2].text = popravki.get(v.cells[0].text, v.cells[2].text)
        w.save(tmp_path / ime)
        return uvozi(d, tmp_path / ime, spomin)
    assert kopija("ana.docx", {"1": "Ana 1", "2": "Ana 2", "3": "Ana 3"}).spremenjene == [0, 1, 2]
    druga = kopija("bor.docx", {"3": "Bor 3", "4": "Bor 4"})
    assert druga.spremenjene == [3] and druga.preskocene == [2]             # odstavek 3 sta popravila oba
    assert [v.prevod for v in d.vrstice] == ["Ana 1", "Ana 2", "Ana 3", "Bor 4", "Besedilo 4"]
    nova = kopija("ana, drugi krog.docx", {"2": "Ana 2b"}, "ana.docx")      # ista datoteka pod drugim imenom
    assert nova.spremenjene == [1] and not nova.preskocene
    assert [v.prevod for v in d.vrstice] == ["Ana 1", "Ana 2b", "Ana 3", "Bor 4", "Besedilo 4"]


def test_pdf_z_obema_jezikoma_ohrani_opombe_in_obrazec(tmp_path):
    izvirnik = pdf(tmp_path / "a.pdf", [[((50, 60, 500, 120), "<p>First page</p>")]])
    with pymupdf.open(izvirnik) as d:
        d[0].add_freetext_annot((50, 200, 300, 230), "Typed note")
        polje = pymupdf.Widget()
        polje.field_name, polje.field_type, polje.rect, polje.field_value = "x", pymupdf.PDF_WIDGET_TYPE_TEXT, pymupdf.Rect(50, 300, 300, 320), "Filled answer"
        d[0].add_widget(polje)
        d.saveIncr()
    dvojni_pdf(izvirnik, izvirnik, tmp_path / "oba.pdf")
    with pymupdf.open(tmp_path / "oba.pdf") as d:
        assert d[0].get_text().count("Typed note") == d[0].get_text().count("Filled answer") == 2
    with pymupdf.open(izvirnik) as d:
        assert len(list(d[0].widgets())) == 1                               # izvirnik ostane, kakršen je
