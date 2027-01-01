import pytest

from prevajalnik.segment import je_za_prevod, manjkajoce_stevilke, napake, popravi, razcleni


def test_razcleni_gnezdenje_in_navadni_znaki():
    assert razcleni("p < 0.05 <g1>a<x1/></g1> > b") == ["p < 0.05 ", ("g", 1, ["a", ("x", 1)]), " > b"]
    with pytest.raises(ValueError):
        razcleni("<g1>a<g2>b</g1></g2>")


def test_napake():
    izvirnik = "A <g1>bold</g1> word<x1/>."
    assert napake(izvirnik, "<g1>Krepka</g1> beseda<x1/>.") == []
    assert napake(izvirnik, "Krepka beseda<x1/>.")
    assert napake(izvirnik, "<g1>Krepka</g1> beseda.")
    assert napake(izvirnik, "<g1>Krepka beseda<x1/>.")
    assert napake(izvirnik, " ")


def test_popravi_ne_izgubi_slik_in_opomb():
    izvirnik = "A <g1>bold</g1> word<x1/>."
    assert popravi(izvirnik, "Krepka beseda.") == "Krepka beseda<x1/>."
    assert popravi(izvirnik, "<g1>Krepka beseda<x1/><x1/><x7/>.") == "Krepka beseda<x1/>."
    assert popravi(izvirnik, "<g1>Krepka</g1><g5>!</g5> <x1/>") == "<g1>Krepka</g1>! <x1/>"


def test_stevilke():
    assert manjkajoce_stevilke("12,500 patients, p = 0.05", "12.500 bolnikov, p = 0,05") == []
    assert manjkajoce_stevilke("a dose of 2.5 mg and 20 mg", "odmerek 25 mg in 20 mg") == []     # 2.5 in 25 imata iste številke
    assert manjkajoce_stevilke("a dose of 2.5 mg", "odmerek 3,5 mg") == ["2.5"]


def test_kaj_se_prevaja():
    assert je_za_prevod("Results")
    for ne in ("12.5", "https://example.com/a", "ime@example.com", "<x1/> – 3", "p"):
        assert not je_za_prevod(ne)
