"""Druge možnosti, zgodovina, iskanje, dvojni Ctrl + C, Word in PDF z obema jezikoma v oknu."""
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

import docx
import pymupdf
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication, QTextCursor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog

from pomoc import Motor
from prevajalnik.odlozisce import DvojnoKopiranje
from prevajalnik.okno_pregled import NovIzraz
from prevajalnik.videz import BARVE, uporabi_temo
from test_epub_txt_pdf import pdf

PREVODI = {
    "Resilience 𝜂 was <g1>higher</g1> in adults.": "Odpornost 𝜂 je bila pri <g1>odraslih</g1> višja.",
    "Resilience matters.": "Odpornost je pomembna.",
    "Anxiety did not change.": "Anksioznost se ni spremenila.",
}


@pytest.fixture
def okolje(o, tmp_path):
    o.prevedi = PREVODI.__getitem__
    d = docx.Document()
    p = d.add_paragraph("Resilience 𝜂 was ")
    p.add_run("higher").bold = True
    p.add_run(" in adults.")
    d.add_paragraph("Anxiety did not change.")
    d.save(tmp_path / "a.docx")
    return o


def izberi(polje, beseda):
    k = polje.document().find(beseda)
    assert not k.isNull()
    polje.setTextCursor(k)


def prevedi_besedilo(o, besedilo):
    o.okno.zavihki.setCurrentIndex(1)
    o.okno.angleski.setPlainText(besedilo)
    o.okno._prevedi_besedilo()
    o.pocakaj(lambda: not o.okno.besedilno)


def odpri_pregled(o, pot):
    o.prevedi_datoteke(pot)
    k = o.okno.kartice[-1]
    o.okno._preglej(k)
    return o.okno.pregledi[k.id_dela]


def test_druga_moznost_v_besedilu(okolje, monkeypatch):
    o, okno = okolje, okolje.okno
    prevedi_besedilo(o, "Anxiety did not change.\n\nResilience matters.")
    m = okno.moznosti_besedila
    izberi(okno.slovenski, "dpornos")                       # izbor razširi na celo besedo
    o.pocakaj(m.gumb.isVisible)
    m.gumb.click()
    assert m.seznam.isVisible() and m.seznam.height() > 30
    o.pocakaj(lambda: m.seznam.gumbi)
    assert o.motorji[-1].sistem and m.seznam.height() > m.seznam.gumbi[0].height() > 30
    m.seznam.gumbi[0].click()
    assert okno.slovenski.toPlainText() == "Anksioznost se ni spremenila.\n\nprožnost je pomembna." and not m.seznam.isVisible()
    assert okno.spomin.besedila()[0][3] == okno.slovenski.toPlainText()
    monkeypatch.setattr(NovIzraz, "exec", lambda d: QDialog.Accepted)
    assert okno.obvestilo.gumb.text() == "Vedno tako"
    okno.obvestilo.gumb.click()
    assert ("resilience", "prožnost") in okno.slovarcek.izrazi
    okno.slovenski.undo()
    assert "Odpornost je pomembna." in okno.slovenski.toPlainText()


def test_druge_moznosti_napaka_in_neustrezen_izbor(okolje):
    o, m = okolje, okolje.okno.moznosti_besedila
    prevedi_besedilo(o, "Resilience matters.")
    o.okno.slovenski.selectAll()
    k = o.okno.slovenski.textCursor()
    k.setPosition(len("Odpornost je pomembna"))
    k.movePosition(QTextCursor.End, QTextCursor.KeepAnchor)     # samo pika
    o.okno.slovenski.setTextCursor(k)
    m.odpri()
    assert not m.opravilo and not m.seznam.isVisible()
    o.napake = ["Ni povezave s Claudom."]
    izberi(o.okno.slovenski, "Odpornost")
    m.odpri()
    o.pocakaj(lambda: not m.opravilo)
    assert m.seznam.sporocilo.text() == "Ni povezave s Claudom." and not m.seznam.gumbi
    m.seznam.close()
    izberi(o.okno.slovenski, "Odpornost")
    m.odpri()
    m.seznam.close()                                            # zaprt seznam klic prekine, izid pa se ne pokaže
    o.pocakaj(lambda: not m.opravilo)
    assert not m.seznam.isVisible() and o.okno.slovenski.toPlainText() == "Odpornost je pomembna."


def test_druga_moznost_v_pregledu_ohrani_obliko(okolje, tmp_path):
    p = odpri_pregled(okolje, tmp_path / "a.docx")
    p.pokazi_vrstico(0)
    izberi(p.prevod, "odraslih")                                # za znakom, ki ga Qt šteje za dva
    p.moznosti.odpri()
    okolje.pocakaj(lambda: p.moznosti.seznam.gumbi)
    p.moznosti.seznam.gumbi[0].click()
    assert p.delo.vrstice[0].prevod == "Odpornost 𝜂 je bila pri <g1>prožnost</g1> višja." and p.delo.neshranjeno
    assert p.vedno.isVisible() and p.razveljavi.isVisible()
    p.razveljavi.click()
    assert p.delo.vrstice[0].prevod == PREVODI["Resilience 𝜂 was <g1>higher</g1> in adults."]


def test_zgodovina_besedil(okolje):
    o, okno = okolje, okolje.okno
    prevedi_besedilo(o, "Resilience matters.")
    okno.slovenski.setPlainText("Odpornost šteje.")
    prevedi_besedilo(o, "Anxiety did not change.")
    meni = okno._zgodovina_meni()
    assert [a.text().split("\t")[0] for a in meni.actions()] == ["Anxiety did not change.", "Resilience matters."]
    meni.actions()[1].trigger()
    assert (okno.angleski.toPlainText(), okno.slovenski.toPlainText()) == ("Resilience matters.", "Odpornost šteje.")
    okno._pocisti_besedilo()
    okno.angleski.setPlainText("Not translated yet.")
    meni.actions()[0].trigger()
    okno.obvestilo.gumb.click()                                 # še neprevedeno besedilo lahko dobiš nazaj
    assert okno.angleski.toPlainText() == "Not translated yet."
    assert len(okno.spomin.besedila()) == 2


def test_iskanje_po_prevodih(okolje, tmp_path):
    o, okno = okolje, okolje.okno
    o.prevedi_datoteke(tmp_path / "a.docx")
    prevedi_besedilo(o, "Resilience matters.")
    okno._isci_povsod("anxiety")
    i = okno.iskanje_povsod
    o.pocakaj(lambda: i.zadetki)
    assert "Anksioznost se ni spremenila." in i.izpis.toPlainText() and i.stanje.text() == "Zadetkov: 1"
    i.izpis.anchorClicked.emit("0")
    p = okno.pregledi[okno.kartice[0].id_dela]
    assert p.vrstica == 1
    i.polje.setText("odpornost")
    o.pocakaj(lambda: len(i.zadetki) == 2)
    i.polje.setText("depresija")
    o.pocakaj(lambda: not i.zadetki)
    assert i.stanje.text() == "Ni zadetkov za »depresija«."


def test_word_tja_in_nazaj(okolje, tmp_path, monkeypatch):
    odprto, pot = [], tmp_path / "pregled.docx"
    monkeypatch.setattr("prevajalnik.okno_pregled.odpri_pot", odprto.append)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(pot), ""))
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(pot), ""))
    p = odpri_pregled(okolje, tmp_path / "a.docx")
    p._v_word()
    okolje.pocakaj(lambda: not p.opravilo)
    assert odprto == [pot]
    w = docx.Document(pot)
    w.tables[0].rows[-1].cells[2].text = "Anksioznost je ostala enaka."
    w.add_comment(w.tables[0].rows[-2].cells[2].paragraphs[0].runs, "Preveri vir.")
    w.save(pot)
    p._iz_worda()
    okolje.pocakaj(lambda: not p.opravilo)
    assert p.sporocilo.text() == "Popravljenih odstavkov: 1, s pripombo: 1." and p.delo.vrstice[1].prevod == "Anksioznost je ostala enaka."
    assert p.filter.rowCount() == 1 and p.vrstica == 0          # najprej pokaže pripombe
    p.razveljavi.click()
    assert p.delo.vrstice[1].prevod == "Anksioznost se ni spremenila." and not p.delo.neshranjeno
    assert not any("Pripomba" in x for x in p.delo.vrstice[0].opozorila)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(p.delo.datoteke[0]), ""))
    p._v_word()
    assert not p.opravilo and "Izberi drugo ime" in p.sporocilo.text()


def test_pdf_z_obema_jezikoma(o, tmp_path, monkeypatch):
    odprto, pot = [], tmp_path / "oba.pdf"
    monkeypatch.setattr("prevajalnik.okno_pregled.odpri_pot", odprto.append)
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(pot), ""))
    o.prevedi_datoteke(pdf(tmp_path / "a.pdf", [[((50, 60, 500, 120), "<p>Measured values of the patients</p>")]]))
    k = o.okno.kartice[0]
    k.oba_jezika.emit(k)
    p = o.okno.pregledi[k.id_dela]
    o.pocakaj(lambda: not p.opravilo)
    assert odprto == [pot]
    with pymupdf.open(pot) as d:
        assert "Measured values" in d[0].get_text() and d[0].rect.width > 1100


def test_dvojni_ctrl_c(monkeypatch):
    app = QApplication.instance() or QApplication([])
    monkeypatch.setattr(QApplication, "activeWindow", lambda: None)
    pritisnjeno, prejeto = [True, True], []
    d = DvojnoKopiranje(app, lambda: tuple(pritisnjeno))
    d.besedilo.connect(prejeto.append)
    odlozisce = QGuiApplication.clipboard()

    def kopiraj(besedilo, *koraki):
        pritisnjeno[:] = True, True
        odlozisce.setText(besedilo)
        for korak in koraki:
            QTest.qWait(40)
            pritisnjeno[:] = korak
        QTest.qWait(300)
        d.mirno_do = 0
    kopiraj("izklopljeno", (True, False), (True, True))
    d.vklopljeno = True
    kopiraj("samo enkrat", (True, False), (False, False))
    kopiraj("drži C", (True, True), (True, True))
    kopiraj("kopiraj in prilepi", (True, False), (False, False), (True, True))
    assert not prejeto
    kopiraj("  Resilience matters. ", (True, False), (True, True))
    assert prejeto == ["Resilience matters."]
    d.deleteLater()


def test_besedilo_iz_drugega_programa(okolje):
    okno = okolje.okno
    okno.angleski.setPlainText("Not translated yet.")
    okno.kopiranje.besedilo.emit("Resilience matters.")
    okolje.pocakaj(lambda: not okno.besedilno)
    assert okno.zavihki.currentIndex() == 1 and okno.slovenski.toPlainText() == "Odpornost je pomembna."
    okno.obvestilo.gumb.click()
    assert okno.angleski.toPlainText() == "Not translated yet."


def test_novo_besedilo_se_ob_zgodovini_ne_izgubi(okolje):
    okno = okolje.okno
    prevedi_besedilo(okolje, "Resilience matters.")
    okno.angleski.setPlainText("New text, not translated yet.")     # čez že prevedeno besedilo
    okno._zgodovina_meni().actions()[0].trigger()
    assert okno.angleski.toPlainText() == "Resilience matters."
    okno.obvestilo.gumb.click()
    assert okno.angleski.toPlainText() == "New text, not translated yet."
    assert okno.spomin.besedila()[0][2:] == ("Resilience matters.", "Odpornost je pomembna.")


def test_zelo_dolgo_besedilo_se_ne_prevede_samo(okolje):
    okolje.okno.kopiranje.besedilo.emit("word " * 10000)
    assert not okolje.okno.besedilno and "Klikni Prevedi" in okolje.okno.stanje_besedila.text()


def test_nedeljivi_presledki_ostanejo(okolje):
    PREVODI["It was 78%."] = "Bilo je 78\u00a0%."
    prevedi_besedilo(okolje, "It was 78%.")
    okolje.okno._kopiraj()
    assert QGuiApplication.clipboard().text() == okolje.okno.spomin.besedila()[0][3] == PREVODI.pop("It was 78%.")


def test_enter_izbere_moznost(okolje):
    o, m = okolje, okolje.okno.moznosti_besedila
    prevedi_besedilo(o, "Resilience matters.")
    izberi(o.okno.slovenski, "Odpornost")
    m.odpri()
    o.pocakaj(lambda: m.seznam.gumbi)
    QTest.keyClick(m.seznam.gumbi[0], Qt.Key_Return)
    assert o.okno.slovenski.toPlainText() == "prožnost je pomembna."


def test_ob_menjavi_teme_ostanejo_oznake_berljive(okolje, tmp_path):
    p = odpri_pregled(okolje, tmp_path / "a.docx")
    p.delo.vrstice[0].opozorila = ["Preveri izraz: za resilience je v stroki običajno psihološka odpornost."]
    p.pokazi_vrstico(0)
    p._oznaci()
    okolje.okno._isci_povsod("resilience")
    i = okolje.okno.iskanje_povsod
    okolje.pocakaj(lambda: i.zadetki)
    try:
        for tema in ("temna", "svetla"):
            uporabi_temo(okolje.app, tema)
            okolje.app.processEvents()
            assert BARVE["oznaceno"] in i.izpis.toHtml()
            assert [s.format.background().color().name() for s in p.izvirnik.extraSelections()] == [BARVE["oznaceno"]]
    finally:
        uporabi_temo(okolje.app, "")


def test_namig_ne_razsiri_stolpca(okolje):
    okno = okolje.okno
    okno.resize(1300, 800)
    prevedi_besedilo(okolje, "Resilience matters.")
    for sirina in (1300, 700):
        okno.resize(sirina, 440)
        okolje.app.processEvents()
        assert abs(okno.angleski.width() - okno.slovenski.width()) < 4


def test_zaprt_seznam_ne_caka_na_klic(okolje, monkeypatch):
    """Klic, ki se ne odzove, ne sme ustaviti okna, njegov pozni odgovor pa ne sme spremeniti novega seznama."""
    okno, m, sprosti = okolje.okno, okolje.okno.moznosti_besedila, threading.Event()
    prevedi_besedilo(okolje, "Resilience matters.")
    izberi(okno.slovenski, "Odpornost")
    pravo = Motor.moznosti
    monkeypatch.setattr(Motor, "moznosti", lambda *a: (sprosti.wait(20), pravo(*a))[1])
    zacetek = time.monotonic()
    m.odpri()
    staro = m.opravilo
    m.seznam.close()
    assert m.opravilo is None and time.monotonic() - zacetek < 2
    m.odpri()                                   # takoj spet mogoče
    assert m.opravilo and m.seznam.isVisible()
    sprosti.set()
    okolje.pocakaj(lambda: m.seznam.gumbi)
    assert staro.wait(5000) and okno.slovenski.toPlainText() == "Odpornost je pomembna."


def test_izbira_ne_zamenja_drugega_odstavka(okolje, tmp_path):
    p = odpri_pregled(okolje, tmp_path / "a.docx")
    p.pokazi_vrstico(0)
    izberi(p.prevod, "Odpornost")
    p.moznosti.odpri()
    okolje.pocakaj(lambda: p.moznosti.seznam.gumbi)
    p.pokazi_vrstico(1)
    prej = [v.prevod for v in p.delo.vrstice]
    p.moznosti.seznam.gumbi[0].click()
    assert [v.prevod for v in p.delo.vrstice] == prej and p.prevod.besedilo() == prej[1]


IZHOD = """
import sys, time
sys.path[:0] = sys.argv[1:3]
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox
from pomoc import Motor
from prevajalnik import gui
import threading
obstane = sys.argv[3] == "obstane"
class Pocasen(Motor):
    def prevedi(self, *a, **k):
        time.sleep(60 if obstane else 1)
        return super().prevedi(*a, **k)
pravo = gui.Okno
class Okno(pravo):
    def __init__(self):
        super().__init__(lambda preklic: Pocasen())
        QTimer.singleShot(300, self.zacni)
    def zacni(self):
        self.angleski.setPlainText("Resilience matters.")
        self._prevedi_besedilo()
        if obstane:                 # čakanje na klic, ki se ne odzove, za preizkus skrajša
            self.besedilno.wait = lambda ms, w=self.besedilno.wait: w(min(ms, 500))
        QTimer.singleShot(200, self.close)
gui.Okno = Okno
izid = gui.zazeni([])
print("običajen izhod", izid, flush=True)
"""


@pytest.mark.parametrize("kako", ["obicajno", "obstane"])
def test_program_se_med_prevajanjem_zapre(tmp_path, kako):
    """V svojem procesu, z zanko programa: po zaprtju okna se mora končati, tudi če se klic ne odzove."""
    koren = Path(__file__).parent
    (tmp_path / "izhod.py").write_text(IZHOD, encoding="utf-8")
    p = subprocess.run([sys.executable, "-X", "faulthandler", str(tmp_path / "izhod.py"), str(koren.parent), str(koren), kako], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=45, env={**os.environ, "PREVAJALNIK_MAPA": str(tmp_path / "podatki"), "PYTHONIOENCODING": "utf-8"})
    assert p.returncode == 0, p.stderr
    assert ("običajen izhod 0" in p.stdout) == (kako == "obicajno")


PRAVE_TIPKE = """
import subprocess, sys, time
from ctypes import windll
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QWidget
from prevajalnik.odlozisce import DvojnoKopiranje, VK_C, VK_CONTROL, tipki, v_ospredje
app, prejeto = QApplication([]), []
tipka = lambda koda, dol: windll.user32.keybd_event(koda, 0, 0 if dol else 2, 0)
# Pravi Ctrl + C bi v konzoli prekinil preizkuse, zato ga pritisnemo samo, kadar ga dobi to okno.
okno = QWidget(); v_ospredje(okno); QTest.qWait(200)
tipka(0x12, True); windll.user32.SetForegroundWindow(int(okno.winId())); tipka(0x12, False); QTest.qWait(300)
if windll.user32.GetForegroundWindow() != int(okno.winId()):
    sys.exit(77)
QApplication.activeWindow = lambda: None        # kakor da bi bilo v ospredju okno drugega programa
d = DvojnoKopiranje(app); d.vklopljeno = True; d.besedilo.connect(prejeto.append)
tipka(VK_CONTROL, True); tipka(VK_C, True); QTest.qWait(50)
try:
    if tipki() != (True, True):
        sys.exit(77)                    # okolje brez namizja
    clip = subprocess.Popen("clip", stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    clip.stdin.write(b"Resilience matters."); clip.stdin.close()
    for _ in range(200):                # Qt mora medtem odgovarjati, sicer clip nanj čaka
        QTest.qWait(10)
        if clip.poll() is not None:
            break
    QTest.qWait(50); tipka(VK_C, False); QTest.qWait(80); tipka(VK_C, True); QTest.qWait(80)
finally:
    tipka(VK_C, False); tipka(VK_CONTROL, False)
QTest.qWait(600)
print(prejeto)
sys.exit(prejeto != ["Resilience matters."])
"""


@pytest.mark.skipif(sys.platform != "win32", reason="samo Windows")
def test_dvojni_ctrl_c_s_pravimi_tipkami(tmp_path):
    with (tmp_path / "izpis.txt").open("w") as izpis:
        izid = subprocess.run([sys.executable, "-X", "faulthandler", "-c", PRAVE_TIPKE], cwd=Path(__file__).parent.parent,
                              env={**os.environ, "QT_QPA_PLATFORM": "windows"}, stdin=subprocess.DEVNULL, stdout=izpis, stderr=izpis, timeout=60).returncode
    if izid == 77:
        pytest.skip("tipk ni mogoče pritisniti brez namizja")
    assert izid == 0, (tmp_path / "izpis.txt").read_text()
