"""Okno za pregled: izvirnik in prevod po odstavkih, popravki, novi izrazi in vpis v dokument."""
from __future__ import annotations

import re
from pathlib import Path

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QShortcut, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QHBoxLayout, QHeaderView, QInputDialog, QLineEdit,
    QMainWindow, QMessageBox, QPlainTextEdit, QSplitter, QTableView, QTextEdit, QVBoxLayout, QWidget,
)

from .delavci import Opravilo
from .delo import Delo
from .formati import prosta_pot
from .gradniki import gumb, gumb_z_menijem, nastavi_napis, napis, odpri_pot
from .prevod import preveri_pomen, prevedi_znova
from .segment import brez_oznak, razcleni
from .shramba import izrazi_v_besedilu

ZNAK = "◆"                                      # na mestu slike, opombe ali enačbe
SKLAD = QTextFormat.Property.UserProperty + 1   # v katerih oznakah <gN> je besedilo, npr. "1,2"
PRAZNA = QTextFormat.Property.UserProperty + 2  # številka oznake <xN/>


class UrejevalnikPrevoda(QTextEdit):
    """Uporabnik vidi navadno besedilo: oblikovani deli so podčrtani, namesto slik in opomb je ◆. Oznake se ohranijo v ozadju."""

    def __init__(self):
        super().__init__()
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.setAccessibleName("Prevod odstavka")

    def nastavi(self, besedilo: str):
        self.clear()
        kazalec = self.textCursor()
        barva = self.palette().link().color()

        def oblika(sklad, prazna=None):
            f = QTextCharFormat()
            if sklad:
                f.setProperty(SKLAD, ",".join(map(str, sklad)))
                f.setUnderlineStyle(QTextCharFormat.UnderlineStyle.DotLine)
                f.setUnderlineColor(barva)
            if prazna is not None:
                f.setProperty(PRAZNA, prazna)
                f.setForeground(barva)
                f.setToolTip("Slika, opomba ali enačba iz dokumenta")
            return f

        def vstavi(vozli, sklad):
            for v in vozli:
                if isinstance(v, str):
                    kazalec.insertText(v.replace("\n", " "), oblika(sklad))
                elif v[0] == "x":
                    kazalec.insertText(ZNAK, oblika(sklad, v[1]))
                else:
                    vstavi(v[2], [*sklad, v[1]])
        try:
            vstavi(razcleni(besedilo), [])
        except ValueError:
            kazalec.insertText(brez_oznak(besedilo))
        self.document().clearUndoRedoStacks()
        self.moveCursor(QTextCursor.MoveOperation.Start)

    def besedilo(self) -> str:
        deli, odprti = [], []

        def preklopi(sklad):
            skupno = 0
            while skupno < min(len(odprti), len(sklad)) and odprti[skupno] == sklad[skupno]:
                skupno += 1
            deli.extend(f"</g{n}>" for n in reversed(odprti[skupno:]))
            deli.extend(f"<g{n}>" for n in sklad[skupno:])
            odprti[:] = sklad
        blok = self.document().begin()
        while blok.isValid():
            if blok != self.document().begin():
                deli.append(" ")
            i = blok.begin()
            while not i.atEnd():
                f = i.fragment()
                oblika = f.charFormat()
                preklopi([n for n in (oblika.property(SKLAD) or "").split(",") if n])
                prazna = oblika.property(PRAZNA)
                for kos in re.split(f"({ZNAK})", f.text()):
                    deli.append(f"<x{prazna}/>" if kos == ZNAK and prazna is not None else kos)
                i += 1
            blok = blok.next()
        preklopi([])
        return "".join(deli).replace("\u2028", " ").strip()

    def insertFromMimeData(self, vir):
        self.textCursor().insertText(" ".join(vir.text().split("\n")))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter) and not e.modifiers() & Qt.ControlModifier:
            return                              # odstavek mora ostati en odstavek
        super().keyPressEvent(e)


class Model(QAbstractTableModel):
    STOLPCI = ("Izvirnik", "Prevod")

    def __init__(self, delo: Delo, barva: QColor):
        super().__init__()
        self.delo, self.barva = delo, barva

    def rowCount(self, _=QModelIndex()):
        return len(self.delo.vrstice)

    def columnCount(self, _=QModelIndex()):
        return 2

    def headerData(self, i, smer, vloga=Qt.DisplayRole):
        if vloga == Qt.DisplayRole and smer == Qt.Horizontal:
            return self.STOLPCI[i]

    def data(self, i, vloga=Qt.DisplayRole):
        v = self.delo.vrstice[i.row()]
        if vloga == Qt.DisplayRole:
            return brez_oznak(v.izvirnik if i.column() == 0 else v.prevod or "–").replace("\n", " ")
        if vloga == Qt.ForegroundRole and v.opozorila:
            return self.barva
        if vloga == Qt.ToolTipRole and v.opozorila:
            return " ".join(dict.fromkeys(v.opozorila))
        if vloga == Qt.TextAlignmentRole:
            return Qt.AlignLeft | Qt.AlignVCenter

    def osvezi(self, vrstice):
        for v in vrstice:
            self.dataChanged.emit(self.index(v, 0), self.index(v, 1))


class Filter(QSortFilterProxyModel):
    def __init__(self, model):
        super().__init__()
        self.setSourceModel(model)
        self.setDynamicSortFilter(False)        # pregledan odstavek ostane na seznamu, dokler ne zamenjaš filtra
        self.katere, self.iskano = "vse", ""

    def nastavi(self, katere, iskano):
        self.beginFilterChange()
        self.katere, self.iskano = katere, iskano.lower()
        self.endFilterChange()

    def filterAcceptsRow(self, n, _):
        v = self.sourceModel().delo.vrstice[n]
        if v.vir:
            return False
        if self.katere == "oznacene" and not v.opozorila or self.katere == "popravljene" and not v.popravljeno:
            return False
        return not self.iskano or self.iskano in brez_oznak(v.izvirnik).lower() or self.iskano in brez_oznak(v.prevod or "").lower()


class NovIzraz(QDialog):
    def __init__(self, stars, en, sl, prestej):
        super().__init__(stars)
        self.setWindowTitle("Drugačen izraz")
        self.setMinimumWidth(460)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(10)
        v.addWidget(napis("Izraz se shrani v tvoj slovarček in velja tudi za naslednje prevode.", "tiho"))
        obrazec = QFormLayout()
        obrazec.setHorizontalSpacing(12)
        self.en, self.sl = QLineEdit(en), QLineEdit(sl)
        self.en.setPlaceholderText("v osnovni obliki, npr. coping strategy")
        self.sl.setPlaceholderText("v osnovni obliki, npr. strategija spoprijemanja")
        obrazec.addRow("Angleško", self.en)
        obrazec.addRow("Slovensko", self.sl)
        v.addLayout(obrazec)
        self.popravi = QCheckBox()
        self.popravi.setChecked(True)
        v.addWidget(self.popravi)
        gumbi = QDialogButtonBox()
        self.shrani = gumbi.addButton("Shrani izraz", QDialogButtonBox.AcceptRole)
        self.shrani.setObjectName("glavni")
        gumbi.addButton("Prekliči", QDialogButtonBox.RejectRole)
        gumbi.accepted.connect(self.accept)
        gumbi.rejected.connect(self.reject)
        v.addWidget(gumbi)
        self.prestej = prestej
        self.en.textChanged.connect(self._osvezi)
        self.sl.textChanged.connect(self._osvezi)
        self._osvezi()

    def _osvezi(self, *_):
        en, sl = self.izraz()
        n = len(self.prestej(en)) if en else 0
        self.popravi.setText(f"Popravi ga tudi v tem dokumentu (odstavkov: {n})")
        self.popravi.setEnabled(n > 0)
        self.shrani.setEnabled(bool(en and sl))

    def izraz(self):
        return self.en.text().strip(), self.sl.text().strip()


class PregledOkno(QMainWindow):
    """Popravki se sproti shranjujejo v programu, v dokument pa gredo z gumbom."""
    spremenjeno = Signal(object)                # Delo
    nov_izraz = Signal(str, str)
    zaprto = Signal(object)

    def __init__(self, delo: Delo, motor, spomin, barva_opozorila: str, stars=None):
        super().__init__(stars, Qt.Window)
        self.delo, self.motor, self.spomin = delo, motor, spomin
        self.opravilo, self.vrstica = None, -1
        self.setWindowTitle(f"Pregled: {delo.pot.name}")
        self.resize(1100, 780)
        self.setMinimumSize(720, 520)
        platno = QWidget(objectName="platno")
        self.setCentralWidget(platno)
        v = QVBoxLayout(platno)
        v.setContentsMargins(18, 14, 18, 14)
        v.setSpacing(10)

        zgoraj = QHBoxLayout()
        self.iskanje = QLineEdit()
        self.iskanje.setPlaceholderText("Išči v izvirniku in prevodu")
        self.iskanje.setClearButtonEnabled(True)
        self.iskanje.textChanged.connect(self._filtriraj)
        self.katere = QComboBox()
        for oznaka, vrednost in (("Vsi odstavki", "vse"), ("Za preverjanje", "oznacene"), ("Popravljeni", "popravljene")):
            self.katere.addItem(oznaka, vrednost)
        self.katere.setAccessibleName("Kateri odstavki")
        self.katere.currentIndexChanged.connect(self._filtriraj)
        zgoraj.addWidget(self.iskanje, 1)
        zgoraj.addWidget(self.katere)
        zgoraj.addSpacing(12)
        self.vec = gumb_z_menijem("Več", [("Preveri pomen celega prevoda", self._preveri_pomen), ("Odpri prevedeno datoteko", lambda: odpri_pot(self.delo.datoteke[0])), ("Shrani primerjavo za tisk ali pošiljanje", self._primerjava)])
        self.vpisi = gumb("Vpiši popravke v dokument", self._vpisi, "glavni")
        zgoraj.addWidget(self.vec)
        zgoraj.addWidget(self.vpisi)
        v.addLayout(zgoraj)

        self.model = Model(delo, QColor(barva_opozorila))
        self.filter = Filter(self.model)
        self.tabela = QTableView()
        self.tabela.setModel(self.filter)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.tabela.verticalHeader().hide()
        self.tabela.verticalHeader().setDefaultSectionSize(46)
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.setTabKeyNavigation(False)
        self.tabela.setAccessibleName("Odstavki")
        self.tabela.selectionModel().currentRowChanged.connect(self._izbrana)

        spodaj = QWidget()
        s = QVBoxLayout(spodaj)
        s.setContentsMargins(0, 6, 0, 0)
        s.setSpacing(8)
        para = QHBoxLayout()
        para.setSpacing(10)
        self.izvirnik = QPlainTextEdit()
        self.izvirnik.setReadOnly(True)
        self.izvirnik.setTabChangesFocus(True)
        self.izvirnik.setAccessibleName("Izvirnik odstavka")
        self.prevod = UrejevalnikPrevoda()
        for oznaka, polje in (("Izvirnik", self.izvirnik), ("Prevod (popravi kar tukaj)", self.prevod)):
            stolpec = QVBoxLayout()
            stolpec.addWidget(napis(oznaka, "tiho"))
            stolpec.addWidget(polje, 1)
            para.addLayout(stolpec, 1)
        s.addLayout(para, 1)
        self.opozorilo = napis("", "opozorilo")
        self.legenda = napis(f"Podčrtano je v dokumentu oblikovano drugače (npr. ležeče). {ZNAK} je slika, opomba ali enačba.", "tiho")
        s.addWidget(self.opozorilo)
        s.addWidget(self.legenda)
        vrsta = QHBoxLayout()
        self.prejsnji = gumb("Prejšnji", lambda: self._premakni(-1), namig="Alt + puščica gor")
        self.naslednji = gumb("Naslednji", lambda: self._premakni(1), namig="Alt + puščica dol")
        self.v_redu = gumb("V redu, naslednji", self._v_redu, "drugi", "Ctrl + Enter")
        self.drugace = gumb("Prevedi drugače …", self._drugace, namig="Claude odstavek prevede znova po tvoji želji")
        self.izraz = gumb("Drugačen izraz …", self._izraz, namig="Izraz popravi v celem dokumentu in ga shrani v slovarček")
        for g in (self.prejsnji, self.naslednji, self.v_redu):
            vrsta.addWidget(g)
        vrsta.addStretch()
        vrsta.addWidget(self.drugace)
        vrsta.addWidget(self.izraz)
        s.addLayout(vrsta)
        vrsta = QHBoxLayout()
        self.sporocilo = napis("", "tiho")
        self.prekini = gumb("Prekini", lambda: self.opravilo and self.opravilo.preklic.set())
        self.prekini.hide()
        vrsta.addWidget(self.sporocilo, 1)
        vrsta.addWidget(self.prekini)
        s.addLayout(vrsta)

        deljenje = QSplitter(Qt.Vertical)
        deljenje.addWidget(self.tabela)
        deljenje.addWidget(spodaj)
        deljenje.setChildrenCollapsible(False)
        deljenje.setSizes([380, 340])
        v.addWidget(deljenje, 1)
        for tipke, kaj in (("Alt+Up", lambda: self._premakni(-1)), ("Alt+Down", lambda: self._premakni(1)), ("Ctrl+Return", self._v_redu), ("Ctrl+F", self.iskanje.setFocus)):
            QShortcut(QKeySequence(tipke), self).activated.connect(kaj)

        if delo.za_preverjanje:
            self.katere.setCurrentIndex(1)
        self._izberi_prvo()
        self._osvezi()
        self.prevod.setFocus()

    # ---------- izbira in urejanje ----------

    def _izberi_prvo(self):
        if self.filter.rowCount():
            self.tabela.selectRow(0)
        else:
            self._prikazi(-1)

    def _filtriraj(self, *_):
        self._shrani_odstavek()
        self.filter.nastavi(self.katere.currentData(), self.iskanje.text().strip())
        if not self.tabela.currentIndex().isValid() or self.vrstica < 0:
            self._izberi_prvo()
        self._osvezi()

    def _izbrana(self, nova, _=None):
        self._shrani_odstavek()
        self._prikazi(self.filter.mapToSource(nova).row() if nova.isValid() else -1)
        self._osvezi()

    def _prikazi(self, n):
        self.vrstica = n
        v = self.delo.vrstice[n] if n >= 0 else None
        self.izvirnik.setPlainText(brez_oznak(v.izvirnik) if v else "")
        self.prevod.nastavi(v.prevod or "" if v else "")
        self._prikazano = self.prevod.besedilo()
        nastavi_napis(self.opozorilo, "\n".join(dict.fromkeys(v.opozorila)) if v else "", "opozorilo")
        self.drugace.setText("Popravi po opombi …" if v and v.opombe else "Prevedi drugače …")
        self.opozorilo.setVisible(bool(v and v.opozorila))
        self.legenda.setVisible(bool(v and brez_oznak(v.izvirnik) != v.izvirnik))

    def _shrani_odstavek(self):
        """Popravek se shrani, ko zapustiš odstavek."""
        if self.vrstica < 0 or self.opravilo:
            return
        novo = self.prevod.besedilo()
        if novo == self._prikazano or not brez_oznak(novo).strip():
            return
        self._prikazano = novo
        spremenjene = self.delo.popravi(self.vrstica, novo, self.spomin)
        self.model.osvezi(spremenjene)
        self._povej("Popravljeno tudi drugje, kjer je enako besedilo." if len(spremenjene) > 1 else "")
        self.spremenjeno.emit(self.delo)

    def _premakni(self, za):
        nova = self.tabela.currentIndex().row() + za
        if 0 <= nova < self.filter.rowCount():
            self.tabela.selectRow(nova)
            self.tabela.scrollTo(self.tabela.currentIndex())
        else:
            self._shrani_odstavek()
            self._povej("To je prvi odstavek na seznamu." if za < 0 else "To je zadnji odstavek na seznamu." if self.katere.currentData() != "oznacene"
                        or self.delo.za_preverjanje else "Vsi označeni odstavki so pregledani.")
            self._osvezi()

    def _v_redu(self):
        if self.vrstica < 0 or self.opravilo:
            return
        self._shrani_odstavek()
        if self.delo.vrstice[self.vrstica].opozorila:
            self.model.osvezi(self.delo.potrdi(self.vrstica, self.spomin))
            self.opozorilo.hide()
            self.spremenjeno.emit(self.delo)
        self._premakni(1)

    def _povej(self, besedilo, napaka=False):
        nastavi_napis(self.sporocilo, besedilo, "napaka" if napaka else "tiho")

    def _osvezi(self):
        dela, izbrana = self.opravilo is not None, self.vrstica >= 0
        for g in (self.prejsnji, self.naslednji, self.v_redu, self.drugace, self.prevod):
            g.setEnabled(izbrana and not dela)
        for g in (self.izraz, self.tabela, self.iskanje, self.katere, self.vec):
            g.setEnabled(not dela)
        self.vpisi.setEnabled(self.delo.neshranjeno and not dela)
        self.katere.setItemText(1, f"Za preverjanje ({self.delo.za_preverjanje})")
        self.katere.setItemText(2, f"Popravljeni ({sum(v.popravljeno for v in self.delo.vrstice)})")

    # ---------- opravila v ozadju ----------

    def _zazeni(self, delo, po_uspehu, besedilo):
        self._povej(besedilo)
        self.opravilo = Opravilo(delo, self)
        self._po_uspehu = po_uspehu
        self.opravilo.uspeh.connect(self._uspeh)
        self.opravilo.neuspeh.connect(self._neuspeh)
        self.opravilo.start()
        self._osvezi()

    def _koncaj(self):
        self.opravilo.wait()
        self.opravilo.deleteLater()
        self.opravilo = None
        self.prekini.hide()

    def _uspeh(self, izid):
        self._koncaj()
        self._po_uspehu(izid)
        self._osvezi()
        self.spremenjeno.emit(self.delo)

    def _neuspeh(self, napaka):
        self._koncaj()
        self._zapri_po_vpisu = False
        self._povej(napaka, True)
        self._osvezi()

    def _prevedi(self, indeksi, zelja, besedilo):
        self._s_claudom(lambda motor, preklic: prevedi_znova(self.delo, indeksi, motor, self.spomin, zelja, preklic), self._prevedeno, besedilo)

    def _s_claudom(self, delo, po_uspehu, besedilo):
        def s_stroskom(preklic):
            motor = self.motor(preklic)
            izid = delo(motor, preklic)
            if cena := motor.poraba.cena(motor.model):
                self.delo.cena += cena
                self.delo.shrani(self.spomin)
            return izid
        self._zazeni(s_stroskom, po_uspehu, besedilo)
        self.prekini.show()

    def _preveri_pomen(self):
        self._shrani_odstavek()
        self._s_claudom(lambda motor, preklic: preveri_pomen(self.delo, motor, self.spomin, preklic), self._preverjeno,
                        "Claude primerja prevod z izvirnikom …")

    def _preverjeno(self, oznacene):
        self.model.osvezi(range(len(self.delo.vrstice)))
        self.katere.setCurrentIndex(1 if oznacene else self.katere.currentIndex())
        self._filtriraj()
        self._prikazi(self.vrstica)
        self._povej(f"Pregled je končan. Odstavkov z opombo: {len(oznacene)}." if oznacene else
                    "Pregled je končan, pomenskih napak ni našel. Tudi ta pregled lahko kaj spregleda.")

    def _prevedeno(self, spremenjene):
        self.model.osvezi(spremenjene)
        self._prikazi(self.vrstica)
        self._povej(f"Na novo prevedenih odstavkov: {len(spremenjene)}." if spremenjene else "Odstavka ni bilo mogoče prevesti drugače.", not spremenjene)

    def _drugace(self):
        zelja, da = QInputDialog.getText(self, "Prevedi drugače", "Kaj naj bo drugače? Na primer: krajše, bolj dobesedno, »score« naj bo dosežek.",
                                          text=" ".join(self.delo.vrstice[self.vrstica].opombe))
        if da and zelja.strip():
            self._shrani_odstavek()
            self._prevedi([self.vrstica], zelja.strip(), "Prevajam odstavek …")

    def z_izrazom(self, en) -> list[int]:
        """Odstavki, v katerih se pojavi izraz. Ročno popravljenih ne prevajamo znova."""
        return [i for i, v in enumerate(self.delo.vrstice) if not v.vir and not v.popravljeno and izrazi_v_besedilu([(en, "")], brez_oznak(v.izvirnik))]

    def _izraz(self):
        self._shrani_odstavek()
        izbrano = self.izvirnik.textCursor().selectedText().strip()
        d = NovIzraz(self, izbrano if len(izbrano) < 60 else "", self.prevod.textCursor().selectedText().strip()[:60], self.z_izrazom)
        if d.exec() == QDialog.Accepted:
            self.dodaj_izraz(*d.izraz(), d.popravi.isChecked())

    def dodaj_izraz(self, en, sl, popravi):
        self.nov_izraz.emit(en, sl)
        self.delo.izrazi = sorted([i for i in self.delo.izrazi if i[0].lower() != en.lower()] + [(en, sl)])
        self.delo.strokovni = [i for i in self.delo.strokovni if i[0].lower() != en.lower()]
        self.delo.shrani(self.spomin)
        indeksi = self.z_izrazom(en) if popravi else []
        if indeksi:
            self._prevedi(indeksi, "", f"Prevajam odstavke z izrazom »{en}« ({len(indeksi)}) …")
        else:
            self._povej(f"Izraz »{en}« je shranjen v slovarčku.")

    def _vpisi(self):
        self._shrani_odstavek()
        self._zazeni(lambda _: self.delo.zapisi(self.spomin), self._vpisano, "Vpisujem popravke v dokument …")

    _zapri_po_vpisu = False

    def _vpisano(self, v_isto):
        ime = self.delo.datoteke[0].name
        self._povej(f"Popravki so vpisani v »{ime}«." if v_isto else
                    f"Prejšnjo datoteko je medtem spremenil drug program, zato so popravki v novi: »{ime}«.")
        if self._zapri_po_vpisu:
            self.close()

    def _primerjava(self):
        self._shrani_odstavek()
        predlog = prosta_pot(self.delo.datoteke[0].parent, f"{self.delo.pot.stem} – primerjava", ".html")
        pot, _ = QFileDialog.getSaveFileName(self, "Shrani primerjavo", str(predlog), "Spletna stran (*.html)")
        if pot:
            try:
                Path(pot).write_text(self.delo.primerjava(), "utf-8")
            except OSError as e:
                return self._povej(f"Primerjave ni bilo mogoče shraniti: {e.strerror}", True)
            odpri_pot(Path(pot))

    def closeEvent(self, e):
        if self.opravilo:
            self._povej("Počakaj, da se opravilo konča.", True)
            return e.ignore()
        self._shrani_odstavek()
        if self.delo.neshranjeno and not self._zapri_po_vpisu:
            vprasanje = QMessageBox(QMessageBox.Question, "Pregled", "Popravki še niso v prevedenem dokumentu. Jih vpišem?", parent=self)
            da = vprasanje.addButton("Vpiši in zapri", QMessageBox.AcceptRole)
            vprasanje.addButton("Pozneje", QMessageBox.DestructiveRole)
            nazaj = vprasanje.addButton("Nazaj", QMessageBox.RejectRole)
            vprasanje.exec()
            if vprasanje.clickedButton() is nazaj:
                return e.ignore()
            if vprasanje.clickedButton() is da:
                self._zapri_po_vpisu = True
                self._vpisi()
                return e.ignore()
        e.accept()
        self.zaprto.emit(self.delo)
