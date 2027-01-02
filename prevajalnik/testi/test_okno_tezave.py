"""Okno v neprijaznih okoliščinah: dolga imena, nedosegljiva mapa, potekla prijava, spuščanje datotek, ozko okno."""
import errno
import tempfile

from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox

from okolje import word
from prevajalnik import gui
from prevajalnik.delavci import napaka_diska
from prevajalnik.formati import PRIPIS, prosta_pot
from prevajalnik.gradniki import Kartica, VnosNarocnine
from prevajalnik.videz import SVETLO, TEMNO, nastavi_barve
from test_epub_txt_pdf import pdf


def prebrano(o):
    return lambda: all(k.stanje != "berem" for k in o.okno.kartice)


def test_dolgo_ime_se_skrajsa_in_ohrani_pripis(o, tmp_path):
    ime = ("The relationship between self-compassion and resilience in students " * 4)[:243 - len(str(tmp_path))].strip()     # tik pod mejo sistema Windows
    izvirnik = word(tmp_path / f"{ime}.docx", "Students report distress.")
    o.prevedi_datoteke(izvirnik)
    k = o.okno.kartice[0]
    assert k.stanje == "koncano" and k.datoteke[0].exists() and k.datoteke[0].stem.endswith("…" + PRIPIS) and len(str(k.datoteke[0])) <= 255
    druga = prosta_pot(tmp_path, izvirnik.stem + PRIPIS, ".docx")
    assert druga != k.datoteke[0] and druga.stem.endswith(PRIPIS + " 2")
    assert prosta_pot(tmp_path, "Kratko" + PRIPIS, ".docx").name == f"Kratko{PRIPIS}.docx"


def test_v_mapo_ni_mogoce_pisati(o, tmp_path, monkeypatch):
    """Napako pove pred prevodom, ne šele po porabljeni naročnini."""
    def zavrni(*_, **__):
        raise PermissionError(errno.EACCES, "Permission denied")
    monkeypatch.setattr("prevajalnik.prevod.tempfile.TemporaryFile", zavrni)
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."), word(tmp_path / "b.docx", "Other text."))
    assert all("V mapo ni mogoče pisati" in k.opis.text() for k in o.okno.kartice) and not any(m.klici for m in o.motorji)
    monkeypatch.setattr("prevajalnik.prevod.tempfile.TemporaryFile", tempfile.TemporaryFile)


def test_izbrane_mape_ni_vec(o, tmp_path):
    o.okno.n["izhodna_mapa"] = str(tmp_path / "ključek USB")
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."))
    k = o.okno.kartice[0]
    assert k.datoteke[0].parent == tmp_path and "ključek USB ni, zato je prevod shranjen ob izvirniku" in k.opis.text()


def test_poln_disk():
    assert "ni dovolj prostora" in napaka_diska(OSError(errno.ENOSPC, "No space left on device"))
    assert "Invalid argument" in napaka_diska(OSError(errno.EINVAL, "Invalid argument"))


def test_popravljen_izvirnik_se_ob_ponovnem_dodajanju_prebere_znova(o, tmp_path):
    pot = tmp_path / "a.docx"
    pot.write_text("ni Word")
    o.okno.dodaj([pot])
    o.pocakaj(prebrano(o))
    assert o.okno.kartice[0].stanje == "napaka" and not o.okno.prevedi.isEnabled()
    word(pot, "Students report distress.")
    o.okno.dodaj([pot])
    o.pocakaj(prebrano(o))
    assert len(o.okno.kartice) == 1 and o.okno.kartice[0].stanje == "pripravljeno"


def test_menjava_oblike_med_branjem(o, tmp_path):
    """Velja zadnja izbira, čeprav prvo branje konča pozneje."""
    pdf(tmp_path / "a.pdf", [[((72, 100, 500, 200), "<p>Students report distress at the university.</p>")]])
    o.okno.dodaj([tmp_path / "a.pdf"])
    o.okno.pdf.setCurrentIndex(1)
    o.pocakaj(lambda: not o.okno.branja and prebrano(o)())      # nit se lahko konča, preden okno dobi njen rezultat
    assert len(o.okno.kartice) == 1 and o.okno.kartice[0].stanje == "pripravljeno"
    o.okno._prevedi()
    o.pocakaj(lambda: not o.okno.nit)
    assert o.okno.kartice[0].datoteke[0].suffix == ".docx"


def test_potekla_prijava_vrne_korake(o, tmp_path):
    okno, prva = o.okno, o.okno.povezave[1].narocnina
    okno._povezava_deluje(None)
    assert okno.n["povezano"] and okno.zavihki.stanje.povezano and prva.koraki.isHidden() and not prva.navodila.isHidden()
    prva.navodila.click()
    assert not prva.koraki.isHidden()
    o.napake = ["Izbrani model v tvoji naročnini ni na voljo. V nastavitvah izberi drugega."]
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."))
    assert okno.n["povezano"]                       # model ni na voljo, prijava pa velja
    o.napake = ["Prijava v Claude Code je potekla. V nastavitvah znova kopiraj ukaz in se prijavi."]
    okno._prevedi()
    o.pocakaj(lambda: not okno.nit and okno.zavihki.currentIndex() == gui.NASTAVITVE)
    assert not okno.n["povezano"] and not okno.zavihki.stanje.povezano and prva.koraki.isVisible()


def test_datoteka_spuscena_na_polje_za_besedilo(o, tmp_path):
    okno = o.okno
    okno.zavihki.setCurrentIndex(gui.BESEDILO)
    vir = QMimeData()
    vir.setUrls([QUrl.fromLocalFile(str(word(tmp_path / "a.docx", "Students report distress.")))])
    polje = okno.angleski.viewport()
    vstop = QDragEnterEvent(QPointF(5, 5), Qt.CopyAction, vir, Qt.LeftButton, Qt.NoModifier)
    QApplication.sendEvent(polje, vstop)
    assert vstop.isAccepted() and okno.spusti.isVisible()
    QApplication.sendEvent(okno, QDropEvent(QPointF(5, 5), Qt.CopyAction, vir, Qt.LeftButton, Qt.NoModifier))
    o.pocakaj(lambda: okno.kartice and okno.kartice[0].stanje == "pripravljeno")
    assert okno.angleski.toPlainText() == "" and okno.spusti.isHidden() and okno.zavihki.currentIndex() == gui.DOKUMENTI
    assert not any(p.acceptDrops() for p in okno.findChildren(QLineEdit))


def test_mapa_brez_primernih_datotek(o, tmp_path, monkeypatch):
    povedano = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: povedano.append(a[-1]))
    (tmp_path / "slika.png").write_bytes(b"")
    o.okno.dodaj([tmp_path])
    assert not o.okno.kartice and "ni datotek PDF" in povedano[0]


def test_izbrisan_prevod(tmp_path):
    gui.pripravi_aplikacijo()
    k = Kartica(tmp_path / "a.docx")
    k.pokazi_delo("1", dict(datoteke=[str(tmp_path / "a (slovensko).docx")], dan="2027-01-02", cena=0, opozorila=[], neshranjeno=False, za_preverjanje=0, za_pregled=True))
    k._odpri()
    assert "ni več v mapi" in k.opis.text() and k.opis.objectName() == "napaka"


def test_ozko_okno_in_temna_tema(o, tmp_path):
    okno = o.okno
    okno.resize(1060, 800)
    o.app.processEvents()
    siroko = okno.zavihki.krmilo.width()
    assert okno.zavihki.gumbi[0].text() == "Dokumenti"
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."))
    okno._preglej(okno.kartice[0])
    try:
        nastavi_barve(o.app, TEMNO)
        okno.resize(okno.minimumSize())
        for i in range(okno.zavihki.count()):
            okno.zavihki.setCurrentIndex(i)
            o.app.processEvents()
            assert okno.width() == okno.minimumWidth() and not okno.grab().isNull()
        assert okno.zavihki.krmilo.width() < siroko and okno.zavihki.gumbi[0].text() == "" and okno.zavihki.gumbi[0].toolTip() == "Dokumenti"
    finally:
        nastavi_barve(o.app, SVETLO)


def test_gumbi_in_meniji_so_slovenski(o):
    m = QMessageBox(QMessageBox.Question, "", "", QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel | QMessageBox.Ok)
    assert {b.text().replace("&", "") for b in m.buttons()} == {"Da", "Ne", "Prekliči", "V redu"}
    meni = " ".join(a.text().replace("&", "") for a in o.okno.angleski.createStandardContextMenu().actions())
    assert all(b in meni for b in ("Kopiraj", "Prilepi", "Izreži", "Izberi vse")) and "Paste" not in meni


def test_kopiranje_ukaza():
    gui.pripravi_aplikacijo()
    v = VnosNarocnine()
    v._kopiraj()
    assert "claude" in QApplication.clipboard().text() and v.kopiraj.text() == "Kopirano"


def test_po_ponovnem_zagonu_so_na_seznamu_vsi_prevodi(o, tmp_path):
    o.prevedi_datoteke(*[word(tmp_path / f"{n}.docx", "Students report distress.") for n in range(24)])
    assert len(gui.Okno(o.motor).kartice) == 24
