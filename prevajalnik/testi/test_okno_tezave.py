"""Okno v neprijaznih okoliščinah: dolga imena, nedosegljiva mapa, potekla prijava, spuščanje datotek, ozko okno."""
import errno
import re
import tempfile
from types import SimpleNamespace

import docx
from PySide6.QtCore import QEvent, QMimeData, QPoint, QPointF, Qt, QUrl
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QFont, QFontMetrics
from PySide6.QtWidgets import QApplication, QLineEdit, QMessageBox, QPushButton

from okolje import word
from pomoc import Motor
from prevajalnik import gui
from prevajalnik.delavci import opis_napake
from prevajalnik.delo import Delo, Vrstica
from prevajalnik.formati import PRIPIS, prosta_pot
from prevajalnik.gradniki import Kartica, VnosNarocnine, se_priblizno
from prevajalnik.okno_pregled import omenjeno
from prevajalnik.shramba import Nastavitve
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
    assert "ni dovolj prostora" in opis_napake(OSError(errno.ENOSPC, "No space left on device"))
    assert "Invalid argument" in opis_napake(OSError(errno.EINVAL, "Invalid argument"))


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
    assert not o.okno.kartice and "ni datotek za prevod" in povedano[0]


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


def test_ukaz_se_kopira_in_powershell_se_odpre(monkeypatch):
    gui.pripravi_aplikacijo()
    v, odprto = VnosNarocnine(), []
    monkeypatch.setattr("prevajalnik.gradniki.os.startfile", odprto.append, raising=False)
    v._kopiraj()
    assert "claude" in QApplication.clipboard().text() and "powershell" in odprto[0].lower() and "Ctrl + V" in v.stanje.text() and v.caka
    monkeypatch.delattr("prevajalnik.gradniki.os.startfile")
    v._kopiraj()                                # okna ni mogoče odpreti: ukaz je vseeno kopiran
    assert len(odprto) == 1 and "Ukaz je kopiran" in v.stanje.text()


def vrnitev(okno):
    QApplication.sendEvent(okno, QEvent(QEvent.WindowActivate))


def test_povezavo_po_vrnitvi_preveri_sam(o, monkeypatch):
    prijava, prasanj = [False], []
    monkeypatch.setattr(Motor, "prijavljen", lambda m: (prasanj.append(1), prijava[0] or _ni_prijave())[1], raising=False)
    monkeypatch.setattr(Motor, "preveri_kljuc", lambda m: None, raising=False)
    okno = o.okno
    okno.n["povezano"] = False
    vrnitev(okno)
    assert not prasanj                          # ukaza še ni kopiral, zato ga ne moti
    okno.povezave[0].narocnina.caka = True
    vrnitev(okno)
    o.pocakaj(lambda: not okno.preverjanje.isRunning())
    assert prasanj and not okno.n["povezano"] and "deluje" not in okno.povezave[0].narocnina.stanje.text()
    prijava[0] = True
    vrnitev(okno)
    o.pocakaj(lambda: okno.n["povezano"])
    assert not okno.povezave[0].narocnina.caka and okno.zacetek.isHidden()


def _ni_prijave():
    raise RuntimeError("Ni prijave.")


def test_ocena_preostalega_casa():
    gui.pripravi_aplikacijo()
    assert [se_priblizno(s) for s in (20, 100, 600, 4000)] == ["še manj kot minuto", "še približno 2 min", "še približno 10 min", "še približno 1 h 7 min"]


def test_konec_prevoda_pove_in_ponudi_dokument(o, tmp_path, monkeypatch):
    odprto = []
    monkeypatch.setattr("prevajalnik.gradniki.odpri_pot", odprto.append)
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."))
    assert o.okno.obvestilo.isVisible() and o.okno.obvestilo.napis.text() == "Prevod je končan." and "%" not in o.okno.windowTitle()
    o.okno.obvestilo.gumb.click()
    assert odprto == [tmp_path / "a (slovensko).docx"] and o.okno.obvestilo.isHidden()


def test_iskanje_med_prevodi(o, tmp_path):
    o.prevedi_datoteke(*[word(tmp_path / f"{ime}.docx", "Students report distress.") for ime in ("anxiety", "b", "c", "d", "e", "f", "g")])
    assert o.okno.isci.isHidden()               # kratkega seznama ni treba iskati
    o.prevedi_datoteke(word(tmp_path / "zadnji.docx", "Students report distress."))
    assert not o.okno.isci.isHidden()
    o.okno.isci.setText("ANX")
    assert [k.pot.name for k in o.okno.kartice if not k.isHidden()] == ["anxiety.docx"] and o.okno.ni_zadetkov.isHidden()
    o.okno.isci.setText("ničesar")
    assert not o.okno.ni_zadetkov.isHidden()


def test_tema_in_velikost_se_shranita(o):
    app = QApplication.instance()
    o.okno.zavihki.setCurrentIndex(3)
    o.okno.tema.izberi("temna")
    assert app.palette().window().color().name() == TEMNO["ozadje"] and Nastavitve()["tema"] == "temna"
    o.okno.tema.izberi("svetla")
    assert app.palette().window().color().name() == SVETLO["ozadje"]
    o.okno.velikost.izberi(115)
    assert Nastavitve()["velikost"] == 115


def test_na_velikem_zaslonu_ostane_berljiv_stolpec(o, tmp_path):
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress."))
    o.okno.resize(1920, 1040)
    QApplication.processEvents()
    k = o.okno.kartice[0]
    assert k.width() <= 900 and abs(k.mapTo(o.okno, QPoint(0, 0)).x() - o.okno.zavihki.krmilo.width() - (o.okno.width() - o.okno.zavihki.krmilo.width() - k.width()) // 2) < 12


def test_med_prevodom_so_nastavitve_dostopne(o):
    o.okno.nit, o.okno.delavec = object(), SimpleNamespace(kartice=[])
    o.okno._osvezi()
    dela = o.okno.zavihki.strani.widget(3), o.okno.model.isEnabled(), o.okno.zaklenjeno.isHidden()
    o.okno.nit = None
    o.okno._osvezi()
    assert dela[0].isEnabled() and dela[1:] == (False, False) and o.okno.tema.isEnabled()
    assert o.okno.model.isEnabled() and o.okno.zaklenjeno.isHidden()


def test_v_redu_lahko_razveljavis(o, tmp_path):
    o.prevedi = lambda t: "Trideset udeležencev." if "30" in t else "Študenti so poročali o stiski."
    o.prevedi_datoteke(word(tmp_path / "a.docx", "There were 30 participants.", "Students report distress.", "There were 30 participants."))
    k = o.okno.kartice[0]
    k.nalepka.click()
    p = o.okno.pregledi[k.id_dela]
    assert p.katere.currentData() == "oznacene" and [s.cursor.selectedText() for s in p.izvirnik.extraSelections()] == ["30"]
    p.v_redu.click()                            # potrdi obe enaki mesti
    assert p.delo.za_preverjanje == 0 and p.vsebina.currentIndex() == 1 and "so pregledani" in p.prazno_naslov.text() and k.nalepka.isHidden()
    p.razveljavi.click()
    assert p.delo.za_preverjanje == 2 and p.vsebina.currentIndex() == 0 and p.opozorilo.text() and not k.nalepka.isHidden() and p.razveljavi.isHidden()
    p.katere.setCurrentIndex(0)
    p.iskanje.setText("poročali")
    assert p.filter.rowCount() == 1 and [s.cursor.selectedText() for s in p.prevod.extraSelections()] == ["poročali"]
    p.iskanje.setText("ničesar")
    assert p.vsebina.currentIndex() == 1 and "Ni zadetkov" in p.prazno_naslov.text()


def test_potrdi_vse(o, tmp_path):
    """Ob 280 označenih odstavkih enega po enega ni mogoče klikati."""
    o.prevedi = lambda t: f"Število v skupini {'A' if 'alpha' in t else 'B'} je manjkalo."
    o.prevedi_datoteke(word(tmp_path / "a.docx", *[f"Group {'alpha' if n % 7 == 0 else 'beta'} had {n + 100} participants." for n in range(280)], "Students report distress."))
    k = o.okno.kartice[0]
    k.nalepka.click()
    p = o.okno.pregledi[k.id_dela]
    stevilo, prevodi = p.delo.za_preverjanje, [v.prevod for v in p.delo.vrstice]
    assert stevilo >= 280 and p.potrdi_vse.isVisible() and p.potrdi_vse.text() == f"Potrdi vse ({stevilo})"
    izbran = p.katere.skupina.checkedButton()
    krepko = QFont(izbran.font())
    krepko.setWeight(QFont.DemiBold)
    assert izbran.text() == f"Za preverjanje {stevilo}" and izbran.width() - 24 >= QFontMetrics(krepko).horizontalAdvance(izbran.text())      # število ni odrezano
    p.iskanje.setText("skupini A")
    assert p.potrdi_vse.text() == "Potrdi najdene (40)"
    p.potrdi_vse.click()                        # potrdi samo najdene in pokaže ostale
    assert p.delo.za_preverjanje == stevilo - 40 == p.filter.rowCount() and p.iskanje.text() == "" and p.vsebina.currentIndex() == 0 and p.opozorilo.text()
    p.potrdi_vse.click()
    assert p.delo.za_preverjanje == 0 and p.vsebina.currentIndex() == 1 and "so pregledani" in p.prazno_naslov.text()
    assert p.potrdi_vse.isHidden() and k.nalepka.isHidden() and p.sporocilo.text() == f"Potrjenih odstavkov: {stevilo - 40}."
    assert [v.prevod for v in p.delo.vrstice] == prevodi and not p.delo.neshranjeno
    assert Delo.nalozi(o.okno.spomin, p.delo.id).za_preverjanje == 0
    p.razveljavi.click()
    assert p.delo.za_preverjanje == stevilo - 40 and p.potrdi_vse.isVisible() and p.opozorilo.text() and not k.nalepka.isHidden()
    p.katere.setCurrentIndex(0)
    assert p.potrdi_vse.isHidden()              # samo na seznamu za preverjanje


def test_potrdi_vse_ohrani_pravkar_vpisan_popravek(o, tmp_path):
    o.prevedi = lambda t: "Trideset udeležencev."
    o.prevedi_datoteke(word(tmp_path / "a.docx", "There were 30 participants.", "There were 40 patients."))
    k = o.okno.kartice[0]
    k.nalepka.click()
    p = o.okno.pregledi[k.id_dela]
    p.prevod.setPlainText("Tam je bilo trideset ljudi.")
    p.potrdi_vse.click()
    assert p.delo.za_preverjanje == 0 and p.delo.vrstice[0].prevod == "Tam je bilo trideset ljudi." and p.delo.neshranjeno
    p.razveljavi.click()
    assert p.delo.vrstice[0].prevod == "Tam je bilo trideset ljudi." and p.delo.neshranjeno and p.delo.za_preverjanje == 1


def test_prevod_iz_starejse_razlicice_ima_po_eno_opombo_na_izraz(o, tmp_path, monkeypatch):
    opomba = "Preveri izraz: za anxiety je v stroki običajno anksioznost."
    Delo(tmp_path / "a.docx", [tmp_path / "a (slovensko).docx"], [Vrstica(f"Anxiety {n}", "Tesnoba", opozorila=[opomba]) for n in range(280)],
         strokovni=[("anxiety", "anksioznost")]).shrani(o.okno.spomin)
    okno = gui.Okno(o.motor)
    okno.show()
    k = okno.kartice[0]
    assert "280" in k.nalepka.text()
    okno._preglej(k)
    p = okno.pregledi[k.id_dela]
    assert p.delo.za_preverjanje == 1 and "279 odstavkih" in p.opozorilo.text() and "280" not in k.nalepka.text()
    predlog = []
    monkeypatch.setattr(p, "_nov_izraz", lambda en, sl: predlog.append((en, sl)))
    p.izraz.click()                             # v okno za izraz vpiše kar izraz iz opombe
    p.prevod.setPlainText("Anksioznost")
    p._shrani_odstavek()                        # opomba gre k naslednjemu odstavku, razveljavitev pa jo vrne
    assert not p.delo.vrstice[0].opozorila and "278 odstavkih" in p.delo.vrstice[1].opozorila[0]
    p._v_redu()
    assert p.vrstica == 1 and "278 odstavkih" in p.opozorilo.text()
    p._razveljavi()
    assert p.delo.vrstice[0].prevod == "Tesnoba" and "279 odstavkih" in p.delo.vrstice[0].opozorila[0] and not p.delo.vrstice[1].opozorila
    assert predlog == [("anxiety", "anksioznost")] and [s.cursor.selectedText() for s in p.izvirnik.extraSelections()] == ["Anxiety"]
    okno.close()


def test_nehoten_popravek_lahko_razveljavis(o, tmp_path):
    o.prevedi_datoteke(word(tmp_path / "a.docx", "Students report distress.", "The sample was small."))
    k = o.okno.kartice[0]
    o.okno._preglej(k)
    p = o.okno.pregledi[k.id_dela]
    p._izberi(0)
    prej = p.delo.vrstice[0].prevod
    p.prevod.setPlainText("asdf")
    p._premakni(1)
    assert p.delo.vrstice[0].prevod == "asdf" and "shranjen" in p.sporocilo.text() and p.delo.neshranjeno
    p.razveljavi.click()
    assert p.vrstica == 0 and p.prevod.besedilo() == p.delo.vrstice[0].prevod == prej and not p.delo.neshranjeno and not p.vpisi.isEnabled()
    o.prevedi_datoteke(word(tmp_path / "b.docx", "Students report distress."))
    assert o.okno.spomin and "asdf" not in docx.Document(o.okno.kartice[-1].datoteke[0]).paragraphs[0].text     # popravka ni več niti v spominu


def test_kaj_omenja_opomba():
    en, sl = omenjeno(['Drugi pregled (smer): "anxiety" in »stres« nista isto. Predlog: »tesnoba«', "Preveri številke: 1.08, 30.",
                       "Preveri izraz: za self-compassion je v stroki običajno »sočutje do sebe«."])
    najde = lambda vzorci, t: [m[0] for m in re.finditer("|".join(vzorci), t, re.I)]
    assert najde(en, "Anxiety, 130 and 30.5 or 30 (1.08) self-compassion") == ["Anxiety", "30", "1.08", "self-compassion"]
    assert najde(sl, "stres in tesnoba") == ["stres"]
    _, sl = omenjeno(["Drugi pregled (zanikanje): V prevodu piše »so se razlikovali«."])
    assert najde(sl, "Udeleženci so se od drugih razlikovali. Ti so se. Razlikovali smo jih.") == ["so se od drugih razlikovali"]


def test_obe_okni_gresta_na_majhen_zaslon(o, tmp_path):
    o.prevedi_datoteke(word(tmp_path / "a.docx", "There were 30 participants."))
    o.okno._preglej(o.okno.kartice[0])
    p = o.okno.pregledi[o.okno.kartice[0].id_dela]
    for okno in (o.okno, p):
        assert okno.minimumHeight() == 440 and okno.minimumWidth() <= 840
        okno.resize(700 if okno is o.okno else 840, 440)        # zaslon v preizkusih je ožji
        for stran in range(4 if okno is o.okno else 1):
            o.okno.zavihki.setCurrentIndex(stran)
            QApplication.processEvents()
            for g in okno.findChildren(QPushButton):
                if g.isVisible() and g.text() and g.objectName() != "krmilni":
                    desno = g.mapTo(okno, QPoint(g.width(), 0)).x()
                    assert g.width() >= g.sizeHint().width() and desno <= okno.width(), g.text()          # gumb in napis nista odrezana


def test_po_ponovnem_zagonu_so_na_seznamu_vsi_prevodi(o, tmp_path):
    o.prevedi_datoteke(*[word(tmp_path / f"{n}.docx", "Students report distress.") for n in range(24)])
    assert len(gui.Okno(o.motor).kartice) == 24
