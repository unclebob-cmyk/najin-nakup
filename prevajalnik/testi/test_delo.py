"""Pregled opravljenega prevoda: popravki, ponovni zapis v dokument in ponovno prevajanje."""
import os

import docx
import pytest

from pomoc import Motor
from prevajalnik.delo import Delo
from prevajalnik.formati import NapakaDatoteke
from prevajalnik.prevod import Moznosti, Naloga, prevedi_besedilo, prevedi_znova
from prevajalnik.shramba import Spomin


@pytest.fixture
def delo(tmp_path):
    d = docx.Document()
    for n in range(3):
        p = d.add_paragraph("The sample shows ")
        p.add_run("anxiety").bold = True
        p.add_run(f" in group {n}.")
    d.add_paragraph("Results")
    d.add_paragraph("Results")
    d.save(tmp_path / "a.docx")
    spomin = Spomin()
    r = Naloga(tmp_path / "a.docx", Motor(), Moznosti("psihologija"), spomin).zazeni()
    r.delo.shrani(spomin)
    return r.delo, spomin


def odstavki(pot):
    return [p.text for p in docx.Document(pot).paragraphs]


def test_popravek_gre_v_isto_datoteko_in_ostane(delo):
    d, spomin = delo
    assert d.vrstice[1].izvirnik == "The sample shows <g1>anxiety</g1> in group 1."
    d.popravi(1, "Vzorec kaže <g1>tesnobo</g1> v skupini 1.", spomin)
    assert d.popravi(3, "Izsledki", spomin) == [3, 4]                     # enak odstavek se popravi povsod
    nalozeno = Delo.nalozi(spomin, d.id)
    assert nalozeno == d and nalozeno.neshranjeno and spomin.dela()[0][1]["neshranjeno"]
    assert nalozeno.zapisi(spomin) and not Delo.nalozi(spomin, d.id).neshranjeno
    w = docx.Document(d.datoteke[0])
    assert w.paragraphs[1].text == "Vzorec kaže tesnobo v skupini 1." and [r.text for r in w.paragraphs[1].runs if r.bold] == ["tesnobo"]
    assert odstavki(d.datoteke[0])[3:] == ["Izsledki", "Izsledki"] and len(list(d.pot.parent.glob("*slovensko*"))) == 1
    motor = Motor()
    r = Naloga(d.pot, motor, Moznosti("psihologija", "Tikaj bralca."), spomin).zazeni()       # druga navodila, zato ostalo prevede znova
    assert r.delo.vrstice[1].prevod == "Vzorec kaže <g1>tesnobo</g1> v skupini 1." and r.delo.vrstice[1].popravljeno
    assert len(motor.klici[0][0]) == 2


def test_ne_prepise_tujih_sprememb(delo):
    d, spomin = delo
    d.popravi(3, "Izsledki", spomin)
    w = docx.Document(d.datoteke[0])
    w.add_paragraph("Dodano v Wordu.")
    w.save(d.datoteke[0])
    prej = d.datoteke[0]
    assert d.zapisi(spomin) is False and d.datoteke[0] != prej
    assert "Dodano v Wordu." in odstavki(prej) and "Izsledki" in odstavki(d.datoteke[0])


def test_spremenjen_ali_izgubljen_izvirnik(delo):
    d, spomin = delo
    w = docx.Document(d.pot)
    w.add_paragraph("New text")
    w.save(d.pot)
    with pytest.raises(NapakaDatoteke, match="spremenila"):
        d.zapisi(spomin)
    os.remove(d.pot)
    with pytest.raises(NapakaDatoteke):
        d.zapisi(spomin)


def test_nov_izraz_in_zelja(delo):
    d, spomin = delo
    d.izrazi = [("anxiety", "tesnoba")]
    motor = Motor(lambda t: t.replace("The sample shows", "Vzorec kaže").replace("anxiety", "tesnoba").replace("in group", "v skupini"))
    assert prevedi_znova(d, [0, 2], motor, spomin) == [0, 2]
    assert motor.sistem[2] == [("anxiety", "tesnoba")] and d.vrstice[2].prevod == "Vzorec kaže <g1>tesnoba</g1> v skupini 2." and not d.vrstice[2].popravljeno
    assert prevedi_znova(d, [3], Motor(lambda t: "Izidi"), spomin, "krajše") == [3, 4]
    assert d.vrstice[4].prevod == "Izidi" and d.vrstice[4].popravljeno and spomin.popravek("a.docx", "Results") == "Izidi"
    motor = Motor(lambda t: "x")
    prevedi_znova(d, [1], motor, spomin, "drugače")
    _, prej, opomba = motor.klici[0]
    assert "in group 0" in prej and "Their request: drugače" in opomba


def test_potrjen_odstavek_ni_vec_oznacen(delo):
    d, spomin = delo
    d.vrstice[0].opozorila = ["Preveri številke: 0"]
    assert d.za_preverjanje == 1
    d.potrdi([0], spomin)
    assert d.za_preverjanje == 0 and not d.neshranjeno


def test_prilepljeno_besedilo():
    motor = Motor()
    prevod, opozorila = prevedi_besedilo("The patients showed\nimprovement.\n\nResults", motor, Moznosti("psihologija"), Spomin())
    assert prevod.count("\n\n") == 1 and not opozorila and len(motor.klici) == 1
