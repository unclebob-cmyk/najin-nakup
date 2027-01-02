"""Okno programa z nadomestnim prevajalnikom."""
from pathlib import Path

import docx
import pytest

from okolje import word
from pomoc import Motor
from prevajalnik import gui
from prevajalnik.okno_pregled import UrejevalnikPrevoda
from prevajalnik.shramba import Slovarcek, preberi_kljuc
from test_epub_txt_pdf import pdf


def test_vec_datotek_pdf_hkrati_in_znova(o, tmp_path):
    poti = [pdf(tmp_path / f"{n}.pdf", [[((50, 60, 500, 120), f"<p>Measured values of the sample number {n}.{i}</p>")] for i in range(15)]) for n in range(6)]
    o.okno.dodaj(poti)
    o.pocakaj(lambda: all(k.stanje == "pripravljeno" for k in o.okno.kartice))
    assert "Brez doplačila" in o.okno.ocena.text()
    o.okno.povezave[1].izbire["kljuc"].click()
    assert "Ocena stroška" in o.okno.ocena.text() and o.okno.prevedi.text() == "Prevedi vse (6)" and o.okno.pdf.isVisible()
    o.okno._prevedi()
    o.pocakaj(lambda: not o.okno.nit)
    assert all(k.stanje == "koncano" and k.datoteke[0].exists() for k in o.okno.kartice)
    k = o.okno.kartice[0]
    k.znova.emit(k)
    o.pocakaj(lambda: o.okno.kartice[-1].stanje == "pripravljeno")
    assert len(o.okno.kartice) == 7 and o.okno.prevedi.isEnabled()
    o.okno._prevedi()
    o.pocakaj(lambda: not o.okno.nit)
    assert (tmp_path / "0 (slovensko) 2.pdf").exists() and not (tmp_path / "1 (slovensko) 2.pdf").exists()


def test_po_napaki_lahko_znova_in_kljuc_se_shrani(o, tmp_path):
    (tmp_path / "a.txt").write_text("Measured values of the sample.\n", "utf-8")
    assert o.okno.zacetek.isVisible()
    o.napake = ["Ni povezave s Claudom."]
    o.okno.povezave[0].izbire["kljuc"].click()
    o.okno.povezave[0].kljuc.polje.setText(" sk-ant-prilepljen ")
    o.prevedi_datoteke(tmp_path / "a.txt")
    assert o.okno.kartice[0].opis.text() == "Ni povezave s Claudom." and o.okno.prevedi.isEnabled()
    assert o.okno.kljuc == preberi_kljuc() == o.okno.povezave[1].kljuc.polje.text() == "sk-ant-prilepljen" and not o.okno.zacetek.isVisible()
    o.okno._prevedi()
    o.pocakaj(lambda: not o.okno.nit)
    assert o.okno.kartice[0].stanje == "koncano"


def test_prevod_ostane_na_seznamu_po_ponovnem_zagonu(o, tmp_path):
    o.prevedi_datoteke(word(tmp_path / "a.docx", "The sample."), word(tmp_path / "b.docx", "The sample."))
    drugo = gui.Okno(o.motor)
    assert [k.pot.name for k in drugo.kartice] == ["a.docx", "b.docx"] and all(k.stanje == "koncano" for k in drugo.kartice)
    drugo._odstrani(drugo.kartice[0])
    assert [k.pot.name for k in drugo.kartice] == ["b.docx"] and len(gui.Okno(o.motor).kartice) == 2       # dokler lahko razveljaviš, ostane v spominu
    drugo.obvestilo.gumb.click()
    assert [k.pot.name for k in drugo.kartice] == ["a.docx", "b.docx"]
    drugo._odstrani(drugo.kartice[0])
    drugo.close()
    assert (tmp_path / "a (slovensko).docx").exists() and [k.pot.name for k in gui.Okno(o.motor).kartice] == ["b.docx"]


def test_pregled_popravi_in_vpise(o, tmp_path):
    o.prevedi = lambda t: {"Anxiety was high in 12 cases.": "Tesnoba je bila visoka."}.get(t, "Anksioznost je opisana.")
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Introduction", "Anxiety was high in 12 cases.", "Anxiety is described."))
    k = o.okno.kartice[0]
    assert k.nalepka.text() == "1 za preverjanje"
    k.nalepka.click()
    p = o.okno.pregledi[k.id_dela]
    assert p.katere.currentData() == "oznacene" and p.filter.rowCount() == 1 and "12" in p.opozorilo.text()      # začne pri označenih
    p.prevod.setPlainText("Anksioznost je bila visoka v 12 primerih.")
    p._v_redu()
    assert p.delo.za_preverjanje == 0 and "pregledani" in p.sporocilo.text() and not k.nalepka.isVisible() and "še niso vpisani" in k.opis.text()
    p.katere.setCurrentIndex(0)
    assert p.filter.rowCount() == 3
    p.iskanje.setText("DESCRIBED")
    assert p.filter.rowCount() == 1 and p.izvirnik.toPlainText() == "Anxiety is described."
    p._vpisi()
    o.pocakaj(lambda: not p.opravilo)
    assert docx.Document(k.datoteke[0]).paragraphs[1].text == "Anksioznost je bila visoka v 12 primerih." and not p.vpisi.isEnabled()

    o.prevedi = lambda t: "Opisana je tesnoba."
    assert p.z_izrazom("anxiety") == [2]                    # ročno popravljeni odstavek ostane
    p.dodaj_izraz("anxiety", "tesnoba", True)
    o.pocakaj(lambda: not p.opravilo)
    assert p.delo.vrstice[2].prevod == p.prevod.besedilo() == "Opisana je tesnoba." and Slovarcek().izrazi == [("anxiety", "tesnoba")]
    assert o.motorji[-1].sistem[2] == [("anxiety", "tesnoba")] and ("anxiety", "tesnoba") in o.okno.tabela.izrazi()
    o.napake = ["Ni povezave."]
    p._prevedi([2], "krajše", "")
    o.pocakaj(lambda: not p.opravilo)
    assert p.sporocilo.text() == "Ni povezave." and p.drugace.isEnabled()


@pytest.mark.parametrize("besedilo", [
    "Navadno besedilo.", "Pri <g1>krepko</g1> in <g2>ležeče <g3>oboje</g3></g2> konec<x4/>.", "<x1/>Začetek <g2>z <x3/> sliko</g2>", "<g1>A</g1><g2>B</g2>"])
def test_urejevalnik_ohrani_oznake(o, besedilo):
    u = UrejevalnikPrevoda()
    u.nastavi(besedilo)
    assert u.besedilo() == besedilo and "<" not in u.toPlainText()
    u.moveCursor(u.textCursor().MoveOperation.End)
    u.textCursor().insertText("š")
    assert u.besedilo().replace("š", "") == besedilo        # dodano besedilo ne podvoji slike ali opombe


def test_besedilo(o):
    o.okno.angleski.setPlainText("The patients improved.")
    assert o.okno.prevedi_besedilo.isEnabled() and o.okno.kopiraj.isHidden() and o.okno.besed.text() == "Besed: 3"
    o.okno._prevedi_besedilo()
    o.pocakaj(lambda: not o.okno.besedilno)
    assert "patients" not in o.okno.slovenski.toPlainText() and o.okno.stanje_besedila.text() == "Brez doplačila" and not o.okno.kopiraj.isHidden()
    o.okno.pocisti_besedilo.click()
    assert o.okno.angleski.toPlainText() == o.okno.slovenski.toPlainText() == "" and o.okno.pocisti_besedilo.isHidden()
    o.okno.obvestilo.gumb.click()
    assert o.okno.angleski.toPlainText() == "The patients improved." and o.okno.slovenski.toPlainText()


def test_izrazi_popravek_vgrajenega(o):
    t = o.okno.tabela
    najdi = lambda en: next(v for v in range(t.rowCount()) if t.izraz(v)[0] == en)
    o.okno.iskanje.setText("resilience")
    v = najdi("resilience")
    assert not t.isRowHidden(v) and t.isRowHidden(najdi("anxiety")) and t.item(v, 2).text() == "preverjen"
    t.item(v, 1).setText("prožnost")
    assert Slovarcek().izrazi == [("resilience", "prožnost")] and t.item(v, 2).text() == "moj slovarček"
    t.selectRow(v)
    o.okno._brisi_izraze()
    assert Slovarcek().izrazi == [] and t.item(najdi("resilience"), 2).text() == "preverjen"
    o.okno.obvestilo.gumb.click()
    assert Slovarcek().izrazi == [("resilience", "prožnost")] and "1" in o.okno.kateri.skupina.button(2).text()
    o.okno.iskanje.clear()
    o.okno.kateri.setCurrentIndex(2)
    assert [t.izraz(v)[0] for v in range(t.rowCount()) if not t.isRowHidden(v)] == ["resilience"]
    o.okno.kateri.setCurrentIndex(0)
    t.selectRow(najdi("resilience"))
    o.okno._brisi_izraze()
    stevilo = t.rowCount()
    o.okno.podrocja[0].setEditText("pravo")
    assert t.rowCount() == 0 < stevilo and o.okno.podrocja[1].podrocje() == o.okno.n["stroka"] == "pravo"
    o.okno.podrocja[1].setCurrentIndex(0)
    assert o.okno.n["stroka"] == o.okno.podrocja[0].podrocje() == "psihologija" and t.rowCount() == stevilo


def test_izrazi_pred_prevodom(o, tmp_path, monkeypatch):
    videno = {}

    def exec_(d):
        videno["izrazi"] = d.tabela.izrazi()
        d.tabela.item(0, 1).setText("primerek")
        d.shrani.setChecked(True)
        return d.DialogCode.Accepted
    monkeypatch.setattr(gui.IzraziPredPrevodom, "exec", exec_)
    o.okno.pokazi.setChecked(True)
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Anxiety of the sample. " + "More words follow here. " * 80))
    assert videno["izrazi"] == [("sample", "vzorec"), ("anxiety", "anksioznost")]
    assert o.motorji[-1].sistem[2] == [("anxiety", "anksioznost"), ("sample", "primerek")] and Slovarcek().izrazi == [("sample", "primerek")]
    assert Path(o.okno.kartice[0].datoteke[0]).exists()


def test_drugi_pregled_v_oknu(o, tmp_path, monkeypatch):
    zelje = []

    def preglej(self, odseki, prej):
        return [(x["id"], "smer", 'Povezava med "anxiety" in "group 1" je obrnjena.', "") for x in odseki if "group 1" in x["source"]]
    monkeypatch.setattr(Motor, "preglej", preglej)
    monkeypatch.setattr("prevajalnik.okno_pregled.QInputDialog.getText", lambda *a: (zelje.append(1), ("krajše", True))[1])
    o.okno.dodaj([word(tmp_path / "a.docx", "The sample shows anxiety in group 1.", "The sample shows anxiety in group 2.")])
    o.pocakaj(lambda: o.okno.kartice[0].stanje == "pripravljeno")
    assert o.okno.pregled.isChecked()
    draga = o.okno.ocena.text()
    o.okno.stikala_pregleda[1].click()                                  # stikalo v zavihku Besedilo velja povsod
    assert not o.okno.pregled.isChecked() and not o.okno.n["drugi_pregled"] and o.okno.ocena.text() != "" and draga != ""
    o.okno._prevedi()
    o.pocakaj(lambda: not o.okno.nit)
    k = o.okno.kartice[0]
    assert k.nalepka.isHidden() and "pregledan" not in k.opis.text()
    k.preglej.emit(k)
    p = o.okno.pregledi[k.id_dela]
    p._preveri_pomen()
    o.pocakaj(lambda: not p.opravilo)
    assert p.katere.currentData() == "oznacene" and p.filter.rowCount() == 1 and p.vrstica == 0
    assert p.opozorilo.text().startswith("Drugi pregled (smer): Povezava") and not p.po_opombi.isHidden()
    assert [s.cursor.selectedText() for s in p.izvirnik.extraSelections()] == ["anxiety", "group 1"]
    assert k.nalepka.text() == "1 za preverjanje" and "pregledan" in k.opis.text()
    prej = p.delo.vrstice[0].prevod
    o.prevedi = lambda t: "V skupini 1 je opisana anksioznost vzorca."
    p.po_opombi.click()
    o.pocakaj(lambda: not p.opravilo)
    assert "je obrnjena" in o.motorji[-1].klici[0][2] and p.delo.vrstice[0].prevod == p.prevod.besedilo() != prej
    assert not p.delo.vrstice[0].opozorila and p.delo.vrstice[0].popravljeno and p.po_opombi.isHidden()
    p.razveljavi.click()
    assert p.delo.vrstice[0].prevod == p.prevod.besedilo() == prej and p.delo.za_preverjanje == 1 and not p.delo.neshranjeno and p.razveljavi.isHidden()
    p._drugace()
    o.pocakaj(lambda: not p.opravilo)
    assert zelje == [1] and "krajše" in o.motorji[-1].klici[0][2] and p.delo.vrstice[0].popravljeno


def test_namig_pove_vir_in_druge_oblike(o):
    t = gui.TabelaIzrazov(gui.oznaci([("social support", "socialna opora"), ("hippocampus", "hipokampus")]))
    assert t.item(0, 2).text() == "preverjen" and "dk.um.si" in t.item(0, 2).toolTip() and "V rabi je tudi: socialna podpora" in t.item(0, 2).toolTip()
    assert t.item(1, 2).text() == "vgrajen" and t.item(1, 2).toolTip() == ""


def test_izbira_placila(o):
    prva, druga = o.okno.povezave
    assert prva.izbire["narocnina"].isChecked() and prva.narocnina.isVisible() and not prva.kljuc.isVisible() and o.okno.zacetek.isVisible()
    o.napake = ["Claude Code na tem računalniku še ni nameščen."]
    prva.narocnina.gumb.click()
    o.pocakaj(lambda: "ni nameščen" in prva.narocnina.stanje.text())
    assert o.okno.zacetek.isVisible() and prva.narocnina.gumb.isEnabled()
    o.okno.motor = lambda preklic: type("M", (), {"preveri_kljuc": lambda self: None})()
    prva.narocnina.gumb.click()
    o.pocakaj(lambda: "deluje" in druga.narocnina.stanje.text())
    assert not o.okno.zacetek.isVisible() and o.okno.n["povezano"]
    druga.izbire["kljuc"].click()
    assert o.okno.zacetek.isVisible() and not o.okno.povezi.isVisible() and prva.izbire["kljuc"].isChecked() and prva.kljuc.isVisible()       # ključa še ni
    novo = gui.Okno()
    assert novo.n["nacin"] == "kljuc" and type(novo.motor(None)).__name__ == "ClaudeMotor"
    novo.povezave[1].izbire["narocnina"].click()
    assert type(novo.motor(None)).__name__ == "NarocninaMotor" and not novo.zacetek.isVisible()
    novo.close()
