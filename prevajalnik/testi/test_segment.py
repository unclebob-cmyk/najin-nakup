import pytest

from prevajalnik.segment import je_za_prevod, manjkajoce_stevilke, napacen_jezik, napake, nepopoln, popravi, razcleni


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


EN = "Patients with acute chest pain should be assessed within ten minutes of arrival, and the results of the first test are available to the team."
VIR = "Smith J, Brown A, et al. The effect of early treatment on the survival of patients with sepsis. Lancet 2019;393:1021-9."


@pytest.mark.parametrize("izvirnik, prevod, narobe", [
    (EN, "Bolnike z akutno bolečino v prsnem košu je treba pregledati v desetih minutah po prihodu, izvidi prvega testa pa so na voljo ekipi.", False),
    (EN, EN, True),
    (EN, "Pacijente koji imaju akutnu bol u prsnom košu treba pregledati u roku od deset minuta, a rezultati prvog testa su također dostupni timu.", True),
    (EN, "Pacientov s akútnou bolesťou na hrudníku je potrebné vyšetriť do desiatich minút a výsledky prvého testu sú k dispozícii.", True),
    (EN, "Пацијенте са акутним болом у грудима треба прегледати у року од десет минута.", True),
    (VIR, VIR, False),                                                                          # seznam literature ostane v izvirniku
    ("Results of the first test", "Results of the first test", False),                           # prekratko za zanesljivo presojo
    ("The Milanović method was described by Đorđević and Petrović in the same year.", "Metodo Milanović so v istem letu opisali Đorđević in Petrović s sodelavci.", False),
    ("The von Willebrand factor is a protein of the blood.", "Von Willebrandov faktor je beljakovina v krvi, ki sodeluje pri strjevanju.", False),
])
def test_prevod_mora_biti_v_slovenscini(izvirnik, prevod, narobe):
    assert napacen_jezik(izvirnik, prevod) is narobe


def test_povzetek_ni_prevod():
    dolgo = EN + " " + EN
    assert nepopoln(dolgo, "Bolnike je treba hitro pregledati.")
    assert not nepopoln(dolgo, "x" * (len(dolgo) * 8 // 10)) and not nepopoln("Short text", "K.")
