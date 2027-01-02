"""Glavno okno programa."""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QIcon, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLineEdit,
    QMainWindow, QMenu, QMessageBox, QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import IME, RAZLICICA
from .claude import MODELI, ClaudeMotor
from .delavci import Branje, Delavec, Opravilo, nedokoncana
from .delo import Delo
from .formati import KONCNICE, je_izdelek
from .gradniki import (
    Dvojica, Kartica, Namig, Obvestilo, Odlaganje, Odsek, PoljeBesedila, Povezava, Prednosti, Segmenti, Spusti, Stran, Zavihki, gumb, nastavi_napis, napis, kdaj, obseg, odpri_pot,
    strosek, velikost_okna,
)
from .narocnina import NarocninaMotor
from .odlozisce import NA_VOLJO, DvojnoKopiranje, v_ospredje
from .okno_iskanje import IskanjeOkno
from .okno_moznosti import DrugeMoznosti
from .okno_pregled import NovIzraz, PregledOkno
from .preverjanje import zdruzi_opombe
from .prevod import Moznosti, druge_moznosti, kljuc_porabe, oceni, prevedi_besedilo
from .shramba import Nastavitve, Slovarcek, Spomin, izrazi_v_besedilu, mapa_podatkov, preberi_kljuc, shrani_kljuc
from .sistem import EnaKopija, budno
from .stroka import PODROCJA, druge_oblike, je_psihologija, vgrajeni, viri
from .videz import BARVE, ikona, ikona_crta, pripravi_aplikacijo, uporabi_temo

log = logging.getLogger(__name__)
DOKUMENTI, BESEDILO, IZRAZI, NASTAVITVE = range(4)
NAJVEC_SAMODEJNO = 20000        # znakov, ki jih dvojni Ctrl + C prevede brez klika; približno 7 strani
SAMODEJNO = "Področje prepoznaj samodejno"
MOJ = "moj slovarček"


class PoljePodrocja(QComboBox):
    """Področje izbereš s seznama ali vpišeš svoje."""
    spremenjeno = Signal(str)

    def __init__(self, podrocje: str):
        super().__init__()
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.NoInsert)
        for oznaka, vrednost in PODROCJA:
            self.addItem(oznaka, vrednost)
        self.addItem(SAMODEJNO, "")
        self.setAccessibleName("Strokovno področje")
        self.setToolTip("Strokovno področje. Izberi s seznama ali vpiši svoje.")
        self.nastavi(podrocje)
        self.currentTextChanged.connect(lambda _: self.spremenjeno.emit(self.podrocje()))

    def nastavi(self, podrocje: str):
        if podrocje == self.podrocje() and self.currentText():
            return
        self.blockSignals(True)
        i = self.findData(podrocje)
        if i >= 0:
            self.setCurrentIndex(i)
        else:
            self.setEditText(podrocje)
        self.blockSignals(False)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if not self.hasFocus():
            self.lineEdit().setCursorPosition(0)        # v ozkem polju naj bo viden začetek, ne konec

    def podrocje(self) -> str:
        besedilo = self.currentText().strip()
        i = self.findText(besedilo, Qt.MatchFixedString)
        return self.itemData(i) if i >= 0 else besedilo


def oznaci(izrazi) -> list[tuple[str, str, str]]:
    """Vgrajenim izrazom doda oznako, ali je izraz preverjen v slovenskem viru."""
    return [(en, sl, "preverjen" if en in viri() else "vgrajen") for en, sl in izrazi]


class TabelaIzrazov(QTableWidget):
    """Angleški izraz, slovenski izraz in od kod je."""

    def __init__(self, izrazi=(), stolpec="Vir"):
        super().__init__(0, 3)
        self.setHorizontalHeaderLabels(["Angleško", "Slovensko", stolpec])
        glava = self.horizontalHeader()
        glava.setSectionResizeMode(QHeaderView.Stretch)
        glava.setSectionResizeMode(2, QHeaderView.Fixed)
        self.setColumnWidth(2, 130)
        glava.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(40)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setTabKeyNavigation(False)
        self.setShowGrid(False)
        self.prazno = "Tukaj še ni izrazov."
        self.napolni(izrazi)

    def paintEvent(self, e):
        super().paintEvent(e)
        if all(self.isRowHidden(v) for v in range(self.rowCount())):
            p = QPainter(self.viewport())
            p.setPen(self.palette().placeholderText().color())
            p.drawText(self.viewport().rect(), Qt.AlignCenter, self.prazno)

    def napolni(self, izrazi):
        self.blockSignals(True)
        self.kljukica = ikona_crta("kljukica", BARVE["poudarek"], 16)
        self.setRowCount(0)
        self.setRowCount(len(izrazi))
        for v, vrstica in enumerate(izrazi):
            self._vrstica(v, *vrstica)
        self.blockSignals(False)

    def _vrstica(self, v, en, sl, vir):
        self.setItem(v, 0, QTableWidgetItem(en))
        self.setItem(v, 1, QTableWidgetItem(sl))
        celica = QTableWidgetItem(vir)
        namig = [f"Tako ga uporablja: {viri()[en]}"] if vir == "preverjen" else []
        if vir in ("preverjen", "vgrajen") and en in druge_oblike():
            namig.append(f"V rabi je tudi: {', '.join(druge_oblike()[en])}")
        celica.setToolTip("\n".join(namig))
        celica.setFlags(Qt.ItemIsSelectable | Qt.ItemIsEnabled)
        celica.setForeground(self.palette().link() if vir == MOJ else self.palette().placeholderText())
        if vir == "preverjen":
            celica.setIcon(self.kljukica)
        self.setItem(v, 2, celica)

    def dodaj(self):
        self.blockSignals(True)
        self.insertRow(0)
        self._vrstica(0, "", "", MOJ)
        self.blockSignals(False)
        self.scrollToTop()
        self.setCurrentCell(0, 0)
        self.editItem(self.item(0, 0))

    def izbrane(self) -> list[int]:
        return sorted({i.row() for i in self.selectedIndexes()}, reverse=True)

    def izraz(self, v) -> tuple[str, str]:
        return self.item(v, 0).text().strip(), self.item(v, 1).text().strip()

    def izrazi(self):
        return [i for v in range(self.rowCount()) if all(i := self.izraz(v))]


class IzraziPredPrevodom(QDialog):
    """Pred prevodom: strokovni izrazi, ki jih bo prevod uporabljal."""

    def __init__(self, stars, ime, podrocje, predlogi, strokovni):
        super().__init__(stars)
        self.setWindowTitle("Strokovni izrazi")
        velikost_okna(self, 780, 640)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(10)
        v.addWidget(napis("Preveri strokovne izraze", "naslov"))
        v.addWidget(napis(f"Tako bodo prevedeni ključni izrazi v datoteki »{ime}«." + (f" Področje: {podrocje}." if podrocje else "") +
                          " Popravi, kar ni prav (dvoklik na celico), in izbriši, česar ne potrebuješ.", "tiho"))
        self.prej = {en: sl for en, sl in strokovni}
        self.tabela = TabelaIzrazov([(en, sl, "predlog") for en, sl in predlogi] + oznaci(strokovni))
        v.addWidget(self.tabela, 1)
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Dodaj izraz", self.tabela.dodaj))
        vrsta.addWidget(gumb("Izbriši izbrane", lambda: [self.tabela.removeRow(n) for n in self.tabela.izbrane()]))
        vrsta.addStretch()
        v.addLayout(vrsta)
        self.shrani = QCheckBox("Shrani te izraze v moj slovarček za naslednje prevode")
        v.addWidget(self.shrani)
        gumbi = QDialogButtonBox()
        gumbi.addButton("Prevedi s temi izrazi", QDialogButtonBox.AcceptRole).setObjectName("glavni")
        gumbi.addButton("Prekini prevod", QDialogButtonBox.RejectRole)
        gumbi.accepted.connect(self.accept)
        gumbi.rejected.connect(self.reject)
        v.addWidget(gumbi)

    def za_slovarcek(self):
        return [(en, sl) for en, sl in self.tabela.izrazi() if self.prej.get(en) != sl]     # vgrajenih ni treba shranjevati še enkrat


class Okno(QMainWindow):
    zapiram = Signal()              # okno se zapira; kar v ozadju še teče, se konča samo
    nepricakovano = Signal()        # napaka, ki je program ni predvidel

    def __init__(self, motor=None):
        """motor(preklic) naredi povezavo s prevajalnikom; preizkusi podajo nadomestnega."""
        super().__init__()
        self.setWindowTitle(IME)
        self.setWindowIcon(ikona())
        velikost_okna(self, 1080, 800, najmanj=(700, 440))
        self.setAcceptDrops(True)
        self.n, self.slovarcek, self.spomin = Nastavitve(), Slovarcek(), Spomin()
        self.kljuc = preberi_kljuc()
        self.n["nacin"] = self.n["nacin"] or ("kljuc" if self.kljuc else "narocnina")
        self.motor = motor or (lambda preklic: NarocninaMotor(self.n["model"], preklic) if self._z_narocnino() else
                               ClaudeMotor(self.kljuc, self.n["model"], preklic))
        self.kartice: list[Kartica] = []
        self.branja: list[Branje] = []
        self.pregledi: dict[str, PregledOkno] = {}
        self.delavec = self.nit = self.preverjanje = self.besedilno = self.trenutna = self.pladenj = None
        self.uspele: list[Kartica] = []         # v tem prevajanju
        self.iskanje_povsod = None              # okno za iskanje po prevodih
        self.opozorjeno = False                 # da slovarčka ni mogoče shraniti
        self.obstalo = False                    # ob izhodu še teče klic, ki se ne odzove
        # Prikazano krajše besedilo v zgodovini in njegov izvirnik, izvirnik, ki se ravno prevaja, ter dosedanji strošek.
        self.st_besedila, self.en_besedila, self.v_prevodu, self.cena_besedila = 0, "", "", 0.0
        self.med_prevajanjem: list[QWidget] = []        # nastavitve, ki med prevajanjem počivajo
        self.povezave: list[Povezava] = []
        self.podrocja: list[PoljePodrocja] = []
        self.stikala_pregleda: list[QCheckBox] = []
        self.zavihki = Zavihki()
        for vsebina, ikona_, ime in ((self._dokumenti(), "dokumenti", "Dokumenti"), (self._besedilo(), "besedilo", "Krajše besedilo"),
                                     (self._izrazi(), "izrazi", "Strokovni izrazi"), (self._nastavitve(), "nastavitve", "Nastavitve")):
            self.zavihki.addTab(vsebina, ikona_, ime)
            QShortcut(QKeySequence(f"Ctrl+{self.zavihki.count()}"), self).activated.connect(lambda i=self.zavihki.count() - 1: self.zavihki.setCurrentIndex(i))
        self.zavihki.stanje.clicked.connect(lambda: self.zavihki.setCurrentIndex(NASTAVITVE))
        self.setCentralWidget(self.zavihki)
        for polje in self.findChildren(QLineEdit):
            polje.setAcceptDrops(False)         # spuščeno datoteko naj dobi okno
        self.obvestilo = Obvestilo(self.zavihki.strani)
        self.obvestilo.odmik = lambda: self.zavihki.strani.currentWidget().visina_podnozja()
        self.nepricakovano.connect(self._nepricakovano)
        self.spusti = Spusti(self.zavihki)
        QShortcut(QKeySequence.Open, self).activated.connect(lambda: self.nit or self._izberi_datoteke())
        QShortcut(QKeySequence.Find, self).activated.connect(self._isci)
        QShortcut(QKeySequence("Ctrl+Shift+F"), self).activated.connect(self._isci_povsod)
        self.kopiranje = DvojnoKopiranje(self)
        self.kopiranje.vklopljeno = NA_VOLJO and self.n["dvojni_ctrl_c"]
        self.kopiranje.besedilo.connect(self._iz_odlozisca)
        for id_dela, povzetek in reversed(self.spomin.dela()):
            k = self._kartica(Path(povzetek["pot"]))
            k.pokazi_delo(id_dela, povzetek)
            self.koncane.insertWidget(0, k)
        self._osvezi()
        self.setFocus()                         # brez obrobe na prvem gumbu, dokler ne začneš uporabljati tipkovnice

    def _polje_podrocja(self) -> PoljePodrocja:
        p = PoljePodrocja(self.n["stroka"])
        p.spremenjeno.connect(self._podrocje)
        self.podrocja.append(p)
        return p

    def _podrocje(self, podrocje):
        self.n["stroka"] = podrocje
        self.n.shrani()
        for p in self.podrocja:
            p.nastavi(podrocje)
        self._napolni_izraze()

    def _stikalo_pregleda(self) -> QCheckBox:
        s = QCheckBox("Po prevodu preveri pomen")
        s.setToolTip("Claude prevod še enkrat primerja z izvirnikom ter označi izpuščena zanikanja, zamenjan pomen in dvomljive izraze. Poraba je zato večja.")
        s.setChecked(self.n["drugi_pregled"])
        s.toggled.connect(self._drugi_pregled)
        self.stikala_pregleda.append(s)
        return s

    def _drugi_pregled(self, da):
        self.n["drugi_pregled"] = da
        self.n.shrani()
        for s in self.stikala_pregleda:
            s.setChecked(da)
        self._osvezi()

    # ---------- zavihek Dokumenti ----------

    def _dokumenti(self):
        stran = Stran("Prevod dokumentov")
        self.odlaganje = Odlaganje()
        self.odlaganje.datoteke.connect(self.dodaj)
        self.dodaj_datoteke = gumb("Dodaj datoteke", self._izberi_datoteke, "drugi", "Ctrl + O. Datoteke lahko tudi povlečeš kamor koli v okno.")
        stran.glava.addWidget(self.dodaj_datoteke)
        seznam = stran.v
        seznam.setSpacing(10)
        self.povezi = QFrame(objectName="opomba")
        vrsta = QHBoxLayout(self.povezi)
        vrsta.setContentsMargins(16, 10, 12, 10)
        vrsta.addWidget(napis("Program še ni povezan s Claudom.", "opozorilo"), 1)
        vrsta.addWidget(gumb("Poveži", lambda: self.zavihki.setCurrentIndex(NASTAVITVE)))
        seznam.addWidget(self.povezi)
        self.zacetek = QWidget()
        z = QVBoxLayout(self.zacetek)
        z.setContentsMargins(0, 0, 0, 12)
        z.setSpacing(4)
        z.addWidget(napis("Najprej poveži program s Claudom", "odsek"))
        z.addWidget(napis("To narediš samo enkrat.", "tiho"))
        z.addSpacing(8)
        z.addWidget(self._povezava())
        seznam.addWidget(self.zacetek)
        seznam.addWidget(self.odlaganje)
        self.prazno = Prednosti()
        self.nove, self.koncane = QVBoxLayout(), QVBoxLayout()
        self.nove.setSpacing(8)
        self.koncane.setSpacing(8)
        self.naslov_koncanih = QWidget()
        vrsta = QHBoxLayout(self.naslov_koncanih)
        vrsta.setContentsMargins(2, 8, 0, 0)
        vrsta.addWidget(napis("Prevedeno", "odsek", False))
        vrsta.addStretch()
        self.isci = QLineEdit()
        self.isci.setPlaceholderText("Išči po imenu")
        self.isci.setClearButtonEnabled(True)
        self.isci.setFixedWidth(230)
        self.isci.textChanged.connect(self._filtriraj_prevedene)
        vrsta.addWidget(self.isci)
        seznam.addWidget(self.prazno)
        seznam.addLayout(self.nove)
        seznam.addWidget(self.naslov_koncanih)
        seznam.addLayout(self.koncane)
        self.ni_zadetkov = napis("", "tiho")
        seznam.addWidget(self.ni_zadetkov)
        seznam.addStretch()

        self.moznosti = stran.podnozje()
        m = self.moznosti.layout()
        m.setSpacing(0)
        self.izbire, self.tek = QWidget(), QWidget()
        m.addWidget(self.izbire)
        m.addWidget(self.tek)
        m = QVBoxLayout(self.izbire)
        m.setContentsMargins(0, 0, 0, 0)
        m.setSpacing(8)
        self.pdf = QComboBox()
        self.pdf.addItem("PDF shrani kot PDF", "pdf")
        self.pdf.addItem("PDF shrani kot Word", "word")
        self.pdf.setCurrentIndex(max(0, self.pdf.findData(self.n["pdf_izhod"])))
        self.pdf.currentIndexChanged.connect(self._pdf_spremenjen)
        self.pdf.setAccessibleName("PDF shrani kot")
        self.pdf.setToolTip("PDF ohrani postavitev strani, Word je primernejši za urejanje.")
        self.podrocje = self._polje_podrocja()
        self.prevedi = gumb("Prevedi", self._prevedi, "glavni")
        vrsta = QHBoxLayout()
        vrsta.setSpacing(10)
        for izbira in (self.podrocje, self.pdf):
            izbira.setMaximumWidth(290)
            izbira.setMinimumWidth(170)
            vrsta.addWidget(izbira, 30)
        vrsta.addStretch(1)
        vrsta.addWidget(self.prevedi)
        m.addLayout(vrsta)
        self.pokazi = QCheckBox("Prej mi pokaži izraze")
        self.pokazi.setToolTip("Pred prevodom vidiš, kako bodo prevedeni strokovni izrazi iz dokumenta, in jih lahko popraviš.")
        self.pokazi.setChecked(self.n["pokazi_izraze"])
        self.pokazi.toggled.connect(lambda da: (self.n.update(pokazi_izraze=da), self.n.shrani()))
        self.pregled = self._stikalo_pregleda()
        self.ocena = napis("", "tiho")
        self.ocena.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(14)
        vrsta.addWidget(self.pokazi)
        vrsta.addWidget(self.pregled)
        vrsta.addWidget(self.ocena, 1)
        m.addLayout(vrsta)
        vrsta = QHBoxLayout(self.tek)
        vrsta.setContentsMargins(0, 2, 0, 2)
        v = QVBoxLayout()
        v.setSpacing(2)
        self.potek = napis("", "krepko", False)
        v.addWidget(self.potek)
        v.addWidget(napis("Okno lahko medtem pomanjšaš. Ko bo prevod končan, te program obvesti.", "tiho"))
        vrsta.addLayout(v, 1)
        self.prekini = gumb("Prekini", self._prekini)
        vrsta.addWidget(self.prekini)
        return stran

    def _isci(self):
        """Ctrl + F odpre iskanje na strani, ki ga ima."""
        polje = {DOKUMENTI: self.isci, IZRAZI: self.iskanje}.get(self.zavihki.currentIndex())
        if polje and polje.isVisible():
            polje.setFocus()
            polje.selectAll()

    def _filtriraj_prevedene(self, *_):
        iskano, vidnih = self.isci.text().strip().lower(), 0
        for k in self.kartice:
            if k.stanje == "koncano":
                k.setVisible(iskano in k.pot.name.lower())
                vidnih += iskano in k.pot.name.lower()
        nastavi_napis(self.ni_zadetkov, f"Ni prevoda, ki bi imel v imenu »{self.isci.text().strip()}«.", "tiho")
        self.ni_zadetkov.setVisible(bool(iskano) and not vidnih)

    def _izberi_datoteke(self):
        self.zavihki.setCurrentIndex(DOKUMENTI)
        self.odlaganje.izberi()

    def dragEnterEvent(self, e):
        if any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()
            self.spusti.pokazi()

    def dragLeaveEvent(self, e):
        self.spusti.hide()

    def dropEvent(self, e):
        self.spusti.hide()
        self.zavihki.setCurrentIndex(DOKUMENTI)
        poti = [Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()]
        QTimer.singleShot(0, lambda: self.dodaj(poti))

    def _kartica(self, pot) -> Kartica:
        k = Kartica(pot)
        k.odstrani.connect(self._odstrani)
        k.znova.connect(self._znova)
        k.preglej.connect(self._preglej)
        k.oba_jezika.connect(self._oba_jezika)
        self.kartice.append(k)
        return k

    def dodaj(self, poti):
        if self.nit:
            return QMessageBox.information(self, IME, "Nove datoteke lahko dodaš, ko se trenutno prevajanje konča.")
        for pot in poti:
            if pot.is_dir():
                try:
                    vsebina = sorted(p for p in pot.iterdir() if p.suffix.lower() in KONCNICE and not p.name.startswith("~$") and not je_izdelek(p))
                except OSError:
                    vsebina = []
                if vsebina:
                    self.dodaj(vsebina)
                else:
                    QMessageBox.information(self, IME, f"V mapi »{pot.name}« ni datotek za prevod (PDF, Word, PowerPoint, EPUB ali TXT).")
                continue
            k = next((k for k in self.kartice if k.pot == pot and k.stanje != "koncano"), None)
            if not k:
                k = self._kartica(pot)
                self.nove.addWidget(k)
            self._preberi(k)            # že dodano preberemo znova, ker je lahko vmes popravljena
        self._osvezi()

    def _preberi(self, k):
        k.nastavi("berem", "Berem …")
        b = k.branje = Branje(k, self.pdf.currentData())
        self.branja.append(b)
        b.koncano.connect(self._prebrano)
        b.finished.connect(self._branje_koncano)
        b.start()

    def _branje_koncano(self):
        self.branja = [b for b in self.branja if not b.isFinished()]

    def _prebrano(self, dok, napaka, k):
        if k not in self.kartice or self.sender() is not k.branje:
            return                      # kartice ni več ali pa jo že bere novejše branje
        k.dokument = dok
        if dok is None:
            k.nastavi("napaka", napaka, True)
        else:
            literatura = [f"Seznam literature (vnosov: {dok.literatura}) ostane v izvirniku."] if dok.literatura else []
            opis = " ".join([dok.opis[0].upper() + dok.opis[1:] + ".", *literatura, *dok.opozorila])
            k.nastavi("pripravljeno", f"{dok.jezik} {opis}".strip(), bool(dok.jezik))
        self._osvezi()

    def _pdf_spremenjen(self):
        self.n["pdf_izhod"] = self.pdf.currentData()
        self.n.shrani()
        for k in self.kartice:
            if k.pot.suffix.lower() == ".pdf" and k.stanje in ("berem", "pripravljeno", "prekinjeno"):
                self._preberi(k)
        self._osvezi()

    def _znova(self, k):
        """Po spremembi slovarčka ali navodil: nespremenjeni odstavki pridejo iz spomina in se ne plačajo znova."""
        if self.nit:
            return QMessageBox.information(self, IME, "Počakaj, da se trenutno prevajanje konča.")
        if any(d.pot == k.pot and d.stanje != "koncano" for d in self.kartice):
            return
        nova = self._kartica(k.pot)
        self.nove.addWidget(nova)
        self._preberi(nova)
        self._osvezi()

    def _odstrani(self, k):
        if not k.id_dela:
            return self._zavrzi(k)
        if k.id_dela in self.pregledi:
            return self.pregledi[k.id_dela].raise_()
        mesto = self.kartice.index(k)
        self.kartice.remove(k)
        k.hide()

        def vrni():
            self.kartice.insert(mesto, k)
            self._osvezi()
        self._osvezi()
        self.obvestilo.pokazi("Odstranjeno s seznama. Prevedena datoteka ostane.", "Razveljavi", vrni, lambda: self._zavrzi(k))

    def _zavrzi(self, k):
        """Dokončno: skupaj s prevodom izginejo tudi popravki, ki še niso vpisani v dokument."""
        if k.id_dela:
            self.spomin.brisi_delo(k.id_dela)
        if k in self.kartice:
            self.kartice.remove(k)
        k.hide()
        k.setParent(None)
        k.deleteLater()
        self._osvezi()

    def _cakajo(self):
        return [k for k in self.kartice if k.stanje in ("pripravljeno", "prekinjeno")]

    def _osvezi(self):
        dela, cakajo = self.nit is not None, self._cakajo()
        nove = [k for k in self.kartice if k.stanje != "koncano"]
        povezano = bool(self.n["povezano"] if self._z_narocnino() else self.kljuc)
        self.zacetek.setVisible(not povezano and not self.kartice)
        self.povezi.setVisible(not povezano and bool(self.kartice) and not dela)
        self.prazno.setVisible(povezano and not self.kartice)
        self.naslov_koncanih.setVisible(len(nove) < len(self.kartice))
        self.isci.setVisible(len(self.kartice) - len(nove) > 7 or bool(self.isci.text()))
        self._filtriraj_prevedene()
        self.odlaganje.setVisible(not self.kartice)
        self.dodaj_datoteke.setVisible(bool(self.kartice) and not dela)
        self.moznosti.setVisible(bool(nove))
        self.izbire.setVisible(not dela)
        self.tek.setVisible(dela)
        self.pdf.setVisible(any(k.pot.suffix.lower() == ".pdf" for k in nove))
        self.prevedi.setText("Prevedi" if len(cakajo) < 2 else f"Prevedi vse ({len(cakajo)})")
        self.prevedi.setEnabled(bool(cakajo) and not any(k.stanje == "berem" for k in self.kartice))
        for w in self.med_prevajanjem:
            w.setEnabled(not dela)
        self.zaklenjeno.setVisible(dela)
        self.zavihki.stanje.pokazi(povezano, ("Povezano" if self._z_narocnino() else "Ključ je shranjen") if povezano else "Ni povezano",
                                   ("Brez doplačila" if self._z_narocnino() else "Plačilo po porabi") if povezano else "Klikni za navodila")
        if dela:
            vsi = self.delavec.kartice
            self.potek.setText(f"Prevajam datoteko {vsi.index(self.trenutna) + 1} od {len(vsi)}" if len(vsi) > 1 and self.trenutna in vsi else "Prevajam")
        elif cakajo and self._z_narocnino():
            self.ocena.setText("Brez doplačila")
            self.ocena.setToolTip("Šteje se v tvojo naročnino na Claude.")
        elif cakajo:
            cene = [oceni(k.dokument.obseg, self.n["model"], self.n["poraba"], self.n["drugi_pregled"]) for k in cakajo]
            self.ocena.setText(f"Ocena stroška: {obseg(sum(c[0] for c in cene), sum(c[1] for c in cene))}")
            self.ocena.setToolTip("")
        else:
            self.ocena.setText("")
        QTimer.singleShot(0, self.obvestilo.postavi)        # vrstica na dnu strani se je lahko pokazala ali skrila

    def _prevzemi_kljuc(self):
        """Prilepljen, a še ne shranjen ključ shrani kar sam."""
        for p in [] if self._z_narocnino() else self.povezave:
            if (vpisan := p.kljuc.polje.text().strip()) and vpisan != self.kljuc:
                return self._nov_kljuc(vpisan)

    def _prevedi(self):
        self._prevzemi_kljuc()
        kartice, self.uspele = self._cakajo(), []
        self.delavec = Delavec(kartice, self.motor, dict(self.n), self.slovarcek.izrazi, self.spomin)
        self.nit = QThread(self)
        self.delavec.moveToThread(self.nit)
        self.nit.started.connect(self.delavec.zazeni)
        # Signali iz druge niti morajo voditi na metode okna; funkcija lambda bi risala iz napačne niti.
        self.delavec.napredek.connect(self._napredek)
        self.delavec.izrazi.connect(self._pokazi_izraze)
        self.delavec.uspeh.connect(self._uspeh)
        self.delavec.napaka.connect(self._napaka)
        self.delavec.konec.connect(self.nit.quit)
        self.nit.finished.connect(self._konec)
        for k in kartice:
            k.nastavi("dela", "Čaka na vrsto …")
            k.vrstica.hide()
        self.nit.start()
        budno(True)
        self._osvezi()

    def _napredek(self, k, faza, delez):
        k.napredek(faza, delez)
        self.setWindowTitle(f"{int(delez * 100)} % · {IME}" if faza == "Prevajam" else IME)        # vidno tudi, ko je okno pomanjšano
        if k is not self.trenutna:
            self.trenutna = k
            self._osvezi()

    def _prekini(self):
        self.prekini.setEnabled(False)
        self.delavec.prekini()

    def _pokazi_izraze(self, k, podrocje, predlogi, strokovni):
        if self.delavec.preklic.is_set():
            return
        d = IzraziPredPrevodom(self, k.pot.name, podrocje, predlogi, strokovni)
        QApplication.alert(self)
        if d.exec() == QDialog.Accepted:
            if d.shrani.isChecked():
                self._dodaj_v_slovarcek(d.za_slovarcek())
            self.delavec.odgovori(d.tabela.izrazi())
        else:
            self.delavec.prekini()

    def _uspeh(self, k, rezultat):
        delo = rezultat.delo
        k.pokazi_delo(delo.id, delo.povzetek())
        self.uspele.append(k)
        self.nove.removeWidget(k)
        self.koncane.insertWidget(0, k)
        if rezultat.znakov and self._z_narocnino():
            self._zapisi_povezano(True)
        if rezultat.znakov > 2000 and delo.cena > 0:
            kljuc = kljuc_porabe(self.n["model"], delo.pregledano)
            znakov, usd = self.n["poraba"].get(kljuc, (0, 0))
            # Starejše porabe počasi pozabljamo, da se ocena prilagodi tvojim dokumentom.
            self.n["poraba"][kljuc] = (znakov * 0.8 + rezultat.znakov, usd * 0.8 + delo.cena)
            self.n.shrani()

    def _napaka(self, k, besedilo, ustavi):
        # Ostane na seznamu, da lahko klikneš Prevedi še enkrat. Če je prekinitev tvoja, ni napaka.
        k.nastavi("prekinjeno", besedilo, not (self.delavec and self.delavec.preklic.is_set()))
        if ustavi and "nastavitvah" in besedilo:
            self._ni_povezano(besedilo)
            QTimer.singleShot(0, lambda: self.zavihki.setCurrentIndex(NASTAVITVE))

    def _konec(self):
        budno(False)
        self.nit.deleteLater()
        self.nit = self.delavec = self.trenutna = None
        self.prekini.setEnabled(True)
        for k in self.kartice:
            if k.stanje == "dela":
                k.nastavi("prekinjeno", "Še ni prevedeno.")
        self.setWindowTitle(IME)
        self._osvezi()
        QApplication.alert(self)
        if self.uspele:
            self._sporoci_konec(self.uspele[-1], len(self.uspele))

    def _sporoci_konec(self, k, stevilo):
        besedilo = f"Prevod je končan: {k.pot.name}" if stevilo == 1 else f"Prevodi so končani. Datotek: {stevilo}"
        if self.isActiveWindow() or not QSystemTrayIcon.isSystemTrayAvailable():
            return self.obvestilo.pokazi("Prevod je končan." if stevilo == 1 else besedilo + ".", "Odpri" if stevilo == 1 else "", k._odpri)
        self.pladenj = self.pladenj or QSystemTrayIcon(ikona(), self)
        self.pladenj.messageClicked.connect(self._v_ospredje, Qt.UniqueConnection)
        self.pladenj.show()
        self.pladenj.showMessage(IME, besedilo, ikona(), 10000)
        QTimer.singleShot(15000, self.pladenj.hide)

    def _v_ospredje(self):
        v_ospredje(self)

    def iz_druge_kopije(self, poti):
        """Program je bil odprt še enkrat ali pa je bila datoteka spuščena na njegovo ikono."""
        self._v_ospredje()
        if poti and not QApplication.activeModalWidget():
            self.zavihki.setCurrentIndex(DOKUMENTI)
            self.dodaj(poti)

    def _nepricakovano(self):
        if not self.obvestilo.isVisible():
            self.obvestilo.pokazi("Nekaj ni uspelo. Podrobnosti so v dnevniku (Nastavitve → Odpri dnevnik).")

    # ---------- pregled ----------

    def _preglej(self, k):
        if okno := self.pregledi.get(k.id_dela):
            okno.raise_()
            return okno.activateWindow()
        if not (delo := Delo.nalozi(self.spomin, k.id_dela)):
            return QMessageBox.warning(self, IME, "Podatkov za pregled ni več. Odpri prevedeno datoteko ali jo prevedi znova.")
        if zdruzi_opombe(delo.vrstice):         # prevod iz starejše različice
            delo.shrani(self.spomin)
            self._delo_spremenjeno(delo)
        okno = PregledOkno(delo, self.motor, self.spomin)
        okno.setWindowIcon(self.windowIcon())
        okno.spremenjeno.connect(self._delo_spremenjeno)
        okno.nov_izraz.connect(self._nov_izraz)
        okno.isci.connect(self._isci_povsod)
        okno.zaprto.connect(self._pregled_zaprt)
        self.pregledi[delo.id] = okno
        okno.show()

    def _oba_jezika(self, k):
        self._preglej(k)
        if okno := self.pregledi.get(k.id_dela):
            okno.shrani_dvojni_pdf()

    def _isci_povsod(self, izraz=""):
        if not self.iskanje_povsod:
            self.iskanje_povsod = IskanjeOkno(self, self.spomin)
            self.iskanje_povsod.odpri.connect(self._odpri_zadetek)
        self.iskanje_povsod.isci(izraz)

    def _odpri_zadetek(self, id_dela, vrstica):
        if k := next((k for k in self.kartice if k.id_dela == id_dela), None):
            self._preglej(k)
            if okno := self.pregledi.get(id_dela):
                okno.pokazi_vrstico(vrstica)

    def _delo_spremenjeno(self, delo):
        for k in self.kartice:
            if k.id_dela == delo.id:
                k.pokazi_delo(delo.id, delo.povzetek())

    def _nov_izraz(self, en, sl):
        self._dodaj_v_slovarcek([(en, sl)])

    def _pregled_zaprt(self, delo):
        self.pregledi.pop(delo.id).deleteLater()

    # ---------- zavihek Besedilo ----------

    def _besedilo(self):
        stran = Stran("Prevod krajšega besedila", 1240, drsi=False)
        self.zgodovina = gumb("Zgodovina", self._odpri_zgodovino, "drugi", "Zadnja prevedena besedila")
        stran.glava.addWidget(self.zgodovina)
        self.angleski, self.slovenski = PoljeBesedila(ime="branje"), PoljeBesedila(ime="branje")
        self.moznosti_besedila = DrugeMoznosti(self.slovenski, self._poisci_moznosti)
        self.moznosti_besedila.zamenjano.connect(self._zamenjano)
        self.moznosti_besedila.cena.connect(self._cena_moznosti)
        self.pocisti_besedilo = gumb("Počisti", self._pocisti_besedilo, "povezava")
        self.kopiraj = gumb("Kopiraj", self._kopiraj, "povezava", "Kopiraj prevod")
        self.besed, self.stanje_besedila = napis("", "drobno"), napis("", "tiho")
        self.opozorila_besedila = QFrame(objectName="opomba")
        v = QVBoxLayout(self.opozorila_besedila)
        v.setContentsMargins(12, 9, 12, 9)
        self.opozorilo_besedila = napis("", "opozorilo")
        v.addWidget(self.opozorilo_besedila)
        self.opozorila_besedila.hide()
        stolpca = []
        for oznaka, polje, namig, gumb_, spodaj in (
                ("Angleško", self.angleski, "Sem prilepi povzetek, odstavek ali sporočilo", self.pocisti_besedilo, [self.besed]),
                ("Slovensko", self.slovenski, "Tukaj se pokaže prevod", self.kopiraj, [self.opozorila_besedila, self.stanje_besedila])):
            stolpec = QVBoxLayout()
            stolpca.append(stolpec)
            glava = QHBoxLayout()
            glava.addWidget(napis(oznaka, "krepko", False))
            if polje is self.slovenski:
                self.namig_moznosti = Namig("izberi besedo za druge možnosti")
                glava.addWidget(self.namig_moznosti, 1)
            else:
                glava.addStretch()
            glava.addWidget(gumb_)
            stolpec.addLayout(glava)
            polje.setPlaceholderText(namig)
            polje.setAccessibleName(oznaka)
            stolpec.addWidget(polje, 1)
            for w in spodaj:
                stolpec.addWidget(w)
        visina = self.kopiraj.sizeHint().height()           # vrstica z naslovom ostane enako visoka, tudi ko je gumb skrit
        for g in (self.pocisti_besedilo, self.kopiraj):
            obdrzi = g.sizePolicy()
            obdrzi.setRetainSizeWhenHidden(True)
            g.setSizePolicy(obdrzi)
            g.setFixedHeight(visina)
        stran.v.addWidget(Dvojica(*stolpca), 1)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(14)
        stran.podnozje().layout().addLayout(vrsta)
        podrocje = self._polje_podrocja()
        podrocje.setMaximumWidth(290)
        podrocje.setMinimumWidth(170)
        self.prekini_besedilo = gumb("Prekini", lambda: self.besedilno and self.besedilno.preklic.set())
        self.prevedi_besedilo = gumb("Prevedi", self._prevedi_besedilo, "glavni", "Ctrl + Enter")
        self.prevedi_besedilo.setShortcut("Ctrl+Return")
        vrsta.addWidget(podrocje, 3)
        vrsta.addWidget(self._stikalo_pregleda())
        vrsta.addStretch(1)
        vrsta.addWidget(self.prekini_besedilo)
        vrsta.addWidget(self.prevedi_besedilo)
        self.dvojni_c = QCheckBox("Prevedi tudi z dvojnim Ctrl + C v drugih programih")
        self.dvojni_c.setToolTip("Besedilo kjer koli izbereš in dvakrat zapored pritisneš C, ko držiš Ctrl. Prevajalnik mora biti odprt, lahko je pomanjšan.")
        self.dvojni_c.setChecked(self.n["dvojni_ctrl_c"])
        self.dvojni_c.toggled.connect(self._dvojni_c)
        self.dvojni_c.setVisible(NA_VOLJO)
        stran.dno.layout().addWidget(self.dvojni_c)
        self.angleski.textChanged.connect(self._osvezi_besedilo)
        self.slovenski.textChanged.connect(self._osvezi_besedilo)
        self._osvezi_besedilo()
        return stran

    def _osvezi_besedilo(self):
        izvirnik, prevod = self.angleski.toPlainText().strip(), self.slovenski.toPlainText().strip()
        self.prevedi_besedilo.setEnabled(bool(izvirnik))
        self.prevedi_besedilo.setVisible(not self.besedilno)
        self.prekini_besedilo.setVisible(bool(self.besedilno))
        self.kopiraj.setVisible(bool(prevod))
        self.namig_moznosti.pokazi(bool(prevod))
        self.pocisti_besedilo.setVisible(bool(izvirnik or prevod) and not self.besedilno)
        self.besed.setText(f"Besed: {len(izvirnik.split())}" if izvirnik else "")

    def _stanje_besedila(self, besedilo, ime="tiho", opozorila=()):
        nastavi_napis(self.stanje_besedila, besedilo, ime)
        self.opozorilo_besedila.setText("\n".join(opozorila))
        self.opozorila_besedila.setVisible(bool(opozorila))

    def _postavi_besedilo(self, angleski, slovenski, st=0):
        self._shrani_besedilo()
        self.angleski.setPlainText(angleski)
        self.slovenski.setPlainText(slovenski)
        self.st_besedila, self.en_besedila, self.cena_besedila = st, angleski, 0.0
        self._stanje_besedila("")

    def _pocisti_besedilo(self):
        prej = self._besedili()
        self._postavi_besedilo("", "")
        self.angleski.setFocus()
        self.obvestilo.pokazi("Besedilo je počiščeno.", "Razveljavi", lambda: self._postavi_besedilo(*prej))

    def _besedili(self) -> tuple[str, str, int]:
        """Izvirnik, prevod in številka v zgodovini; 0, če takega izvirnika v njej ni."""
        en = self.angleski.besedilo_polja()
        return en, self.slovenski.besedilo_polja(), self.st_besedila if en == self.en_besedila else 0

    def _shrani_besedilo(self):
        """Tvoji popravki prevoda ostanejo tudi v zgodovini."""
        if self.st_besedila and (prevod := self.slovenski.besedilo_polja()).strip():
            self.spomin.popravi_besedilo(self.st_besedila, prevod)

    def _zgodovina_meni(self) -> QMenu:
        meni = QMenu(self)
        meni.setAttribute(Qt.WA_DeleteOnClose)
        for st, dan, en, sl in self.spomin.besedila()[:15]:
            zacetek = " ".join(en.split())
            zacetek = (zacetek[:56].rstrip() + " …" if len(zacetek) > 58 else zacetek).replace("&", "&&")
            meni.addAction(f"{zacetek}\t{kdaj(dan)}").triggered.connect(lambda _=False, v=(en, sl, st): self._iz_zgodovine(*v))
        if not meni.actions():
            meni.addAction("Tukaj bodo zadnja besedila, ki jih prevedeš.").setEnabled(False)
        return meni

    def _odpri_zgodovino(self):
        self._shrani_besedilo()
        meni = self._zgodovina_meni()
        kje = self.zgodovina.mapToGlobal(self.zgodovina.rect().bottomRight())
        kje.setX(kje.x() - meni.sizeHint().width())
        meni.popup(kje)

    def _iz_zgodovine(self, en, sl, st):
        if self.besedilno:
            return self.obvestilo.pokazi("Počakaj, da se prevod konča.")
        prej = self._besedili()
        self._postavi_besedilo(en, sl, st)
        if prej[0].strip() and not prej[2]:             # še ni prevedeno, zato ga v zgodovini ni
            self.obvestilo.pokazi("Prejšnje besedilo je zamenjano.", "Razveljavi", lambda: self._postavi_besedilo(*prej))

    def _dvojni_c(self, da):
        self.kopiranje.vklopljeno = NA_VOLJO and da
        self.n["dvojni_ctrl_c"] = da
        self.n.shrani()

    def _iz_odlozisca(self, besedilo):
        """Dvojni Ctrl + C v drugem programu: pokaže okno in besedilo takoj prevede."""
        if QApplication.activeModalWidget():
            return
        self.zavihki.setCurrentIndex(BESEDILO)
        self._v_ospredje()
        if self.besedilno:
            return self.obvestilo.pokazi("Počakaj, da se prejšnji prevod konča, in poskusi znova.")
        self._iz_zgodovine(besedilo, "", 0)
        if len(besedilo) > NAJVEC_SAMODEJNO:            # po pomoti kopirana cela knjiga naj ne porabi naročnine
            return self._stanje_besedila("Besedilo je dolgo, zato se ne prevede samo. Klikni Prevedi ali raje dodaj datoteko na strani Dokumenti.")
        self._prevedi_besedilo()

    def _poisci_moznosti(self, od, do):
        """Besedilo odstavka, v katerem je izbor; če odstavka v izvirniku ni mogoče zanesljivo najti, velja celo besedilo."""
        if self.besedilno:
            return None
        en, sl = self.angleski.toPlainText(), self.slovenski.toPlainText()
        a, b = sl.rfind("\n", 0, od) + 1, sl.find("\n", do)
        b = len(sl) if b < 0 else b
        vrstice, prevedene = ([v for v in t.split("\n") if v.strip()] for t in (en, sl))
        if len(vrstice) == len(prevedene):
            en = vrstice[sum(bool(v.strip()) for v in sl[:a].split("\n"))]
        else:
            a, b = 0, len(sl)
        if len(en) > 12000:
            self.obvestilo.pokazi("Besedilo je za to predolgo. Prevedi ga kot dokument, tam lahko druge možnosti poiščeš pri vsakem odstavku.")
            return None
        izrazi = izrazi_v_besedilu(self.slovarcek.izrazi, en), izrazi_v_besedilu(vgrajeni(self.n["stroka"]), en)
        stroka, navodila = self.n["stroka"], self.n["navodila"]

        def delo(preklic):
            motor = self.motor(preklic)
            (c, d), moznosti = druge_moznosti(en, sl[a:b], od - a, do - a, motor, stroka, navodila, *izrazi)
            return (a + c, a + d), moznosti, motor.poraba.cena(motor.model)
        return delo

    def _cena_moznosti(self, cena):
        self.cena_besedila += cena
        nastavi_napis(self.stanje_besedila, strosek(self.cena_besedila), "tiho")

    def _zamenjano(self, prej, moznost):
        self._shrani_besedilo()
        self.obvestilo.pokazi(f"»{prej}« je zamenjano z »{moznost.besede}«.", "Vedno tako" if moznost.en and moznost.sl else "", lambda: self._vedno_tako(moznost))

    def _vedno_tako(self, moznost):
        d = NovIzraz(self, moznost.en, moznost.sl)
        if d.exec() == QDialog.Accepted:
            self._nov_izraz(*d.izraz())
            self.obvestilo.pokazi("Izraz je shranjen v tvojem slovarčku.")

    def _kopiraj(self):
        self._shrani_besedilo()
        QGuiApplication.clipboard().setText(self.slovenski.besedilo_polja())
        self.obvestilo.pokazi("Prevod je kopiran.")

    def _prevedi_besedilo(self):
        self._prevzemi_kljuc()
        self._shrani_besedilo()
        self.v_prevodu = self.angleski.besedilo_polja()
        besedilo, m = self.angleski.toPlainText(), Moznosti(self.n["stroka"], self.n["navodila"], list(self.slovarcek.izrazi), pregled=self.n["drugi_pregled"])

        def delo(preklic):
            motor = self.motor(preklic)
            return *prevedi_besedilo(besedilo, motor, m, self.spomin, preklic), motor.poraba.cena(motor.model)
        self.besedilno = Opravilo(delo, self)
        self.besedilno.uspeh.connect(self._besedilo_prevedeno)
        self.besedilno.neuspeh.connect(self._besedilo_napaka)
        self.besedilno.start()
        self._stanje_besedila("Prevajam …")
        self._osvezi_besedilo()

    def _besedilo_koncano(self):
        self.besedilno.wait()
        self.besedilno.deleteLater()
        self.besedilno = None

    def _besedilo_prevedeno(self, izid):
        self._besedilo_koncano()
        prevod, opozorila, cena = izid
        self.slovenski.setPlainText(prevod)
        self.st_besedila, self.en_besedila, self.cena_besedila = self.spomin.zapisi_besedilo(self.v_prevodu, prevod), self.v_prevodu, cena
        self._stanje_besedila(strosek(cena), opozorila=opozorila)
        self._osvezi_besedilo()

    def _besedilo_napaka(self, napaka):
        self._besedilo_koncano()
        self._stanje_besedila(napaka, "tiho" if napaka == "Prekinjeno." else "napaka")
        if "nastavitvah" in napaka:
            self._ni_povezano(napaka)
        self._osvezi_besedilo()

    # ---------- zavihek Izrazi ----------

    def _izrazi(self):
        stran = Stran("Strokovni izrazi", 1060, drsi=False)
        stran.glava.addWidget(gumb("Išči v prevodih", lambda: self._isci_povsod(self.iskanje.text().strip()), "", "Kako je bil izraz že preveden (Ctrl + Shift + F)"))
        stran.glava.addWidget(gumb("Dodaj izraz", self._dodaj_izraz, "drugi"))
        v = stran.v
        v.setSpacing(12)
        self.opis_izrazov = napis("", "tiho")
        v.addWidget(self.opis_izrazov)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(12)
        self.iskanje = QLineEdit()
        self.iskanje.setPlaceholderText("Išči angleški ali slovenski izraz")
        self.iskanje.setClearButtonEnabled(True)
        self.iskanje.textChanged.connect(lambda _: self._filtriraj_izraze())
        self.kateri = Segmenti(("Vsi", "vsi"), ("Preverjeni", "preverjen"), ("Moj slovarček", MOJ))
        self.kateri.setAccessibleName("Kateri izrazi")
        self.kateri.currentIndexChanged.connect(lambda _: self._filtriraj_izraze())
        vrsta.addWidget(self.iskanje, 1)
        vrsta.addWidget(self.kateri)
        v.addLayout(vrsta)
        self.tabela = TabelaIzrazov()
        self.tabela.itemChanged.connect(self._izraz_urejen)
        v.addWidget(self.tabela, 1)
        self.vir_izraza = napis("", "tiho")
        self.vir_izraza.setMinimumHeight(38)
        self.vir_izraza.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        v.addWidget(self.vir_izraza)
        vrsta = QHBoxLayout()
        self.izbrisi = gumb("Izbriši izbrane", self._brisi_izraze, namig="Izbrišeš lahko izraze iz svojega slovarčka (tipka Delete).")
        QShortcut(QKeySequence.Delete, self.tabela, context=Qt.WidgetShortcut).activated.connect(self._brisi_izraze)
        self.tabela.itemSelectionChanged.connect(self._osvezi_izbris)
        vrsta.addWidget(self.izbrisi)
        vrsta.addStretch()
        vrsta.addWidget(gumb("Uvozi iz Excela (CSV)", self._uvozi))
        vrsta.addWidget(gumb("Izvozi moj slovarček", self._izvozi))
        v.addLayout(vrsta)
        self._napolni_izraze()
        return stran

    def _napolni_izraze(self):
        if not hasattr(self, "izbrisi"):
            return
        moji = {en.lower() for en, _ in self.slovarcek.izrazi}
        vgrajenih = vgrajeni(self.n["stroka"])
        vsi = [(en, sl, MOJ) for en, sl in self.slovarcek.izrazi] + oznaci(i for i in vgrajenih if i[0].lower() not in moji)
        self.tabela.napolni(sorted(vsi, key=lambda i: i[0].lower()))
        self.opis_izrazov.setText(
            f"Za psihologijo je vgrajenih {len(vgrajenih)} izrazov. Preverjeni so potrjeni v slovenskem članku ali zaključnem delu."
            if je_psihologija(self.n["stroka"]) else "Izrazi, ki jih želiš vedno prevajati enako. Upoštevajo se pri vsakem dokumentu, v katerem se pojavijo.")
        for n, vir in enumerate(("", "preverjen", MOJ)):
            self.kateri.setItemText(n, f"{('Vsi', 'Preverjeni', 'Moj slovarček')[n]} {sum(not vir or i[2] == vir for i in vsi)}")
        self._filtriraj_izraze()
        self._osvezi_izbris()

    def _filtriraj_izraze(self):
        iskano, katere = self.iskanje.text().strip().lower(), self.kateri.currentData()
        self.tabela.prazno = (f"Ni izraza, ki bi vseboval »{iskano}«." if iskano else "Tvoj slovarček je še prazen. Dodaj izraz ali popravi katerega od vgrajenih."
                              if katere == MOJ else "Tukaj še ni izrazov.")
        for v in range(self.tabela.rowCount()):
            en, sl = self.tabela.izraz(v)
            self.tabela.setRowHidden(v, bool(en) and (katere not in ("vsi", self.tabela.item(v, 2).text()) or iskano not in en.lower() and iskano not in sl.lower()))

    def _osvezi_izbris(self):
        izbrane = self.tabela.izbrane()
        self.izbrisi.setEnabled(any(self.tabela.item(v, 2).text() == MOJ for v in izbrane))
        vir = self.tabela.item(izbrane[0], 2).toolTip() if len(izbrane) == 1 else ""
        self.vir_izraza.setText(f"{self.tabela.izraz(izbrane[0])[0]}: {vir[0].lower()}{vir[1:]}" if vir else "Izraz popraviš z dvoklikom. Popravek se shrani v tvoj slovarček, ki ima vedno prednost.")

    def _dodaj_izraz(self):
        self.iskanje.clear()
        if self.kateri.currentData() == "preverjen":
            self.kateri.setCurrentIndex(0)
        self.tabela.dodaj()

    def _izraz_urejen(self, celica):
        """Popravek vgrajenega izraza postane izraz v uporabnikovem slovarčku."""
        en, sl = self.tabela.izraz(celica.row())
        vir = self.tabela.item(celica.row(), 2)
        if vir.text() != MOJ and en and sl:
            self.tabela.blockSignals(True)
            vir.setText(MOJ)
            vir.setIcon(QIcon())
            vir.setForeground(self.tabela.palette().link())
            self.tabela.blockSignals(False)
        if en and sl:                           # velja zadnji vpisani prevod, zato istega izraza ni v dveh vrsticah
            self.tabela.blockSignals(True)
            for v in reversed(range(self.tabela.rowCount())):
                if v != celica.row() and self.tabela.izraz(v)[0].lower() == en.lower():
                    self.tabela.removeRow(v)
            self.tabela.blockSignals(False)
        self._shrani_slovarcek()

    def _dodaj_v_slovarcek(self, izrazi):
        self.slovarcek.dodaj(izrazi)
        self._slovarcek_shranjen()
        self._napolni_izraze()

    def _slovarcek_shranjen(self):
        if self.slovarcek.neshranjen and not self.opozorjeno:
            QTimer.singleShot(0, lambda: QMessageBox.warning(self, IME, "Slovarčka ni bilo mogoče shraniti, ker je datoteka slovarcek.csv verjetno odprta v Excelu. "
                                                             "Zapri jo; izrazi veljajo že zdaj, shranijo pa se ob naslednji spremembi ali ko zapreš program."))
        self.opozorjeno = self.slovarcek.neshranjen

    def _shrani_slovarcek(self):
        izrazi = [self.tabela.izraz(v) for v in range(self.tabela.rowCount()) if self.tabela.item(v, 2).text() == MOJ]
        self.slovarcek.izrazi = sorted((i for i in izrazi if all(i)), key=lambda i: i[0].lower())
        self.slovarcek.shrani()
        self._slovarcek_shranjen()
        self._osvezi_izbris()

    def _brisi_izraze(self):
        prej, izbrane = list(self.slovarcek.izrazi), self.tabela.izbrane()
        self.tabela.blockSignals(True)
        for v in izbrane:
            if self.tabela.item(v, 2).text() == MOJ:
                self.tabela.removeRow(v)
        self.tabela.blockSignals(False)
        self._shrani_slovarcek()
        self._napolni_izraze()          # izbrisani popravek vrne vgrajeni izraz
        if stevilo := len(prej) - len(self.slovarcek.izrazi):
            self.obvestilo.pokazi(f"Izbrisano iz tvojega slovarčka. Izrazov: {stevilo}.", "Razveljavi", lambda: self._vrni_slovarcek(prej))

    def _vrni_slovarcek(self, izrazi):
        self._dodaj_v_slovarcek(izrazi)

    def _uvozi(self):
        pot, _ = QFileDialog.getOpenFileName(self, "Uvozi izraze", "", "Tabela CSV (*.csv *.txt *.tsv)")
        if not pot:
            return
        try:
            izrazi = Slovarcek.preberi(Path(pot))
        except OSError:
            izrazi = []
        if not izrazi:
            return QMessageBox.warning(self, IME, "V datoteki ni izrazov. V prvem stolpcu naj bo angleški izraz, v drugem slovenski. "
                                       "V Excelu tabelo shrani kot CSV.")
        self._dodaj_v_slovarcek(izrazi)
        self.obvestilo.pokazi(f"Uvoženih izrazov: {len(izrazi)}.")

    def _izvozi(self):
        pot, _ = QFileDialog.getSaveFileName(self, "Izvozi moj slovarček", "slovarcek.csv", "Tabela CSV (*.csv)")
        if pot:
            try:
                Slovarcek.zapisi(Path(pot), self.slovarcek.izrazi)
            except OSError as e:
                QMessageBox.warning(self, IME, f"Datoteke ni bilo mogoče shraniti: {e.strerror}")

    # ---------- zavihek Nastavitve ----------

    def _z_narocnino(self) -> bool:
        return self.n["nacin"] == "narocnina"

    def _povezava(self) -> Povezava:
        p = Povezava(self.kljuc, self.n["nacin"])
        p.nacin.connect(self._nacin)
        p.kljuc.shrani.connect(self._preveri_kljuc)
        p.narocnina.preveri.connect(self._preveri_povezavo)
        p.narocnina.strni(self.n["povezano"])
        self.povezave.append(p)
        return p

    def _nacin(self, nacin):
        self.n["nacin"] = nacin
        self.n.shrani()
        for p in self.povezave:
            p.izberi(nacin)
            p.pokazi("")
        self._osvezi()

    def _zapisi_povezano(self, da):
        if da != self.n["povezano"]:
            self.n["povezano"] = da
            self.n.shrani()
            for p in self.povezave:
                p.narocnina.strni(da)

    def _ni_povezano(self, napaka):
        """Prijava z naročnino je potekla ali pa je Claude Code odstranjen; okno naj spet pokaže navodila."""
        if self._z_narocnino() and "model" not in napaka:
            self._zapisi_povezano(False)
            self._osvezi()

    def _nastavitve(self):
        stran = Stran("Nastavitve", 780)
        self.zaklenjeno = napis("Med prevajanjem povezave in modela ni mogoče menjati.", "opozorilo")
        stran.v.setSpacing(14)
        stran.v.addWidget(self.zaklenjeno)

        def odsek(ikona_, naslov):
            o = Odsek(ikona_, naslov)
            stran.v.addWidget(o)
            return o
        povezava = self._povezava()
        stran.v.addLayout(Odsek.glava("povezava", "Povezava s Claudom"))
        stran.v.addWidget(povezava)
        stran.v.addSpacing(10)

        o = odsek("nastavitve", "Prevajanje")
        self.model = QComboBox()
        for m in MODELI.values():
            self.model.addItem(f"{m.ime} ({m.opis})", m.oznaka)
        self.model.setCurrentIndex(max(0, self.model.findData(self.n["model"])))
        self.model.setAccessibleName("Model")
        self.model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.model.setMinimumWidth(300)
        self.model.currentIndexChanged.connect(self._model)
        o.vrstica("Model", "Boljši model porabi več.", self.model)
        self.ista_mapa = gumb("Ob izvirniku", lambda: self._nastavi_mapo(""))
        self.mapa = o.vrstica("Mapa za prevode", " ", self.ista_mapa, gumb("Izberi mapo", self._izberi_mapo))
        self._nastavi_mapo(self.n["izhodna_mapa"])
        self.navodila = PoljeBesedila(self.n["navodila"])
        self.navodila.setFixedHeight(92)
        self.navodila.setAccessibleName("Dodatna navodila za prevod")
        self.navodila.textChanged.connect(lambda: (self.n.update(navodila=self.navodila.toPlainText().strip()), self.n.shrani()))
        o.vrstica("Dodatna navodila", "Veljajo za vse prevode. Na primer: »Table« prevajaj kot »Preglednica«; participant naj bo udeleženec oziroma udeleženka; "
                  "bralca tikaj.", pod=self.navodila)

        o = odsek("videz", "Videz")
        self.tema = Segmenti(("Kot v sistemu", ""), ("Svetel", "svetla"), ("Temen", "temna"))
        self.tema.izberi(self.n["tema"])
        self.tema.setAccessibleName("Videz")
        self.tema.currentIndexChanged.connect(lambda _: self._tema(self.tema.currentData()))
        o.vrstica("Barve", "", self.tema)
        self.velikost = Segmenti(("Običajna", 100), ("Večja", 115), ("Velika", 130))
        self.velikost.izberi(self.n["velikost"])
        self.velikost.setAccessibleName("Velikost besedila in gumbov")
        self.velikost.currentIndexChanged.connect(lambda _: (self.n.update(velikost=self.velikost.currentData()), self.n.shrani()))
        o.vrstica("Velikost besedila in gumbov", "Velja, ko program znova odpreš.", self.velikost)

        o = odsek("zasebnost", "Zasebnost")
        o.vrstica("Kaj se pošlje", "Besedilo se za prevod pošlje podjetju Anthropic (Claude). Zahteve modelu Opus 5.6 tam hranijo do 30 dni. "
                  "Iz kliničnih poročil in zapisov pogovorov pred prevodom odstrani imena in druge podatke, po katerih bi se dalo osebo prepoznati.")
        o.vrstica("Osebna naročnina", 'Če prevajaš z naročnino Pro, Max ali Ultra, v <a href="https://claude.ai/settings/data-privacy-controls">nastavitvah zasebnosti '
                  "na claude.ai</a> preveri, da je uporaba tvojih podatkov za izboljševanje modelov izklopljena.").setOpenExternalLinks(True)
        pocisti = gumb("Izbriši prevode", self._pocisti, namig="Izbriše seznam prevodov, zgodovino, popravke in shranjene odstavke, prevedene datoteke pa ostanejo.")
        o.vrstica("Kaj ostane pri tebi", "Ključ, slovarček, popravki in prevedeni odstavki so samo na tem računalniku.", pocisti)
        vrsta = QHBoxLayout()
        vrsta.addWidget(napis(f"{IME}, različica {RAZLICICA}", "drobno", False))
        vrsta.addStretch()
        vrsta.addWidget(gumb("Odpri dnevnik", lambda: odpri_pot(mapa_podatkov()), "povezava", "Podatki o napakah, če bi kaj nehalo delovati"))
        stran.v.addLayout(vrsta)
        stran.v.addStretch()
        self.med_prevajanjem += [povezava, self.model, pocisti]
        return stran

    def _tema(self, tema):
        self.n["tema"] = tema
        self.n.shrani()
        uporabi_temo(QApplication.instance(), tema)
        self._napolni_izraze()

    def _nov_kljuc(self, kljuc):
        self.kljuc = kljuc
        shrani_kljuc(kljuc)
        for p in self.povezave:
            p.kljuc.polje.setText(kljuc)

    def _preveri_kljuc(self, kljuc):
        self._nov_kljuc(kljuc)
        if not kljuc:
            self._pokazi_povezavo("Ključ je izbrisan.")
            return self._osvezi()
        self._preveri_povezavo()

    def event(self, e):
        if e.type() == QEvent.WindowActivate:
            self._po_vrnitvi()
        return super().event(e)

    def _po_vrnitvi(self):
        """Ko se po prijavi v brskalniku vrneš v okno, povezavo preveri sam. Dokler prijave ni, ne reče nič."""
        cakajo = any(p.narocnina.caka for p in getattr(self, "povezave", ()))
        if cakajo and self._z_narocnino() and not self.n["povezano"] and not (self.preverjanje and self.preverjanje.isRunning()):
            self.preverjanje = Opravilo(lambda preklic: self.motor(preklic).prijavljen(), self)
            self.preverjanje.uspeh.connect(self._prijavljeno)
            self.preverjanje.start()

    def _prijavljeno(self, _):
        for p in self.povezave:
            p.narocnina.caka = False
        self._preveri_povezavo()

    def _preveri_povezavo(self):
        self._pokazi_povezavo("Preverjam …", dela=True)
        self.preverjanje = Opravilo(lambda preklic: self.motor(preklic).preveri_kljuc(), self)
        self.preverjanje.uspeh.connect(self._povezava_deluje)
        self.preverjanje.neuspeh.connect(self._povezava_ne_deluje)
        self.preverjanje.start()

    def _pokazi_povezavo(self, besedilo, **kako):
        for p in self.povezave:
            p.pokazi(besedilo, **kako)

    def _povezava_deluje(self, _):
        if self._z_narocnino():
            self._zapisi_povezano(True)
        self._pokazi_povezavo("Povezava z naročnino deluje." if self._z_narocnino() else "Ključ deluje in je shranjen.")
        self._osvezi()

    def _povezava_ne_deluje(self, napaka):
        if "nastavitvah" in napaka:
            self._ni_povezano(napaka)
        self._pokazi_povezavo(napaka, napaka=True)

    def _model(self):
        self.n["model"] = self.model.currentData()
        self.n.shrani()
        self._osvezi()

    def _izberi_mapo(self):
        if mapa := QFileDialog.getExistingDirectory(self, "Kam shranim prevode", self.n["izhodna_mapa"]):
            self._nastavi_mapo(mapa)

    def _nastavi_mapo(self, mapa):
        self.n["izhodna_mapa"] = mapa
        self.n.shrani()
        self.mapa.setText(mapa or "Prevod se shrani v isto mapo, kjer je izvirnik.")
        self.ista_mapa.setVisible(bool(mapa))

    def _pocisti(self):
        if self.pregledi:
            return QMessageBox.information(self, IME, "Najprej zapri okna za pregled.")
        if self.iskanje_povsod:
            self.iskanje_povsod.zapri()
        odgovor = QMessageBox.question(self, IME, "Izbrišem seznam prevodov, zgodovino krajših besedil, ročne popravke in shranjene odstavke? Prevedene datoteke ostanejo. "
                                       "Ob ponovnem prevajanju istega dokumenta bo treba vse prevesti znova.")
        if odgovor == QMessageBox.Yes:
            self.obvestilo.zapri()
            self.spomin.pocisti()
            self.st_besedila = 0
            for k in [k for k in self.kartice if k.stanje == "koncano"]:
                self._zavrzi(k)

    def closeEvent(self, e):
        for okno in list(self.pregledi.values()):
            if not okno.close():
                v_ospredje(okno)                # v njem piše, na kaj čaka
                return e.ignore()
        self.obvestilo.zapri()
        self._shrani_besedilo()
        self.moznosti_besedila.zapri()
        if self.iskanje_povsod:
            self.iskanje_povsod.zapri()
        if self.nit:
            if QMessageBox.question(self, IME, "Prevajanje še teče. Ga prekinem in zaprem program? Že prevedeni del je shranjen.") != QMessageBox.Yes:
                return e.ignore()
            self.delavec.prekini()
            self.nit.quit()
        if self.slovarcek.neshranjen:
            self.slovarcek.shrani()
        budno(False)
        self.hide()                             # kar še teče, se konča v ozadju
        self.zapiram.emit()
        for o in filter(None, [self.preverjanje, self.besedilno]):
            o.preklic.set()
        niti = [n for n in (self.nit, self.preverjanje, self.besedilno, *self.branja) if n]
        self.obstalo = any([not n.wait(15000) for n in niti]) or nedokoncana(3000)
        e.accept()


def preizkusi_okno():
    """Za samotest: vsi zavihki se morajo odpreti in narisati."""
    app = pripravi_aplikacijo()
    okno = Okno()
    okno.show()
    for i in range(okno.zavihki.count()):
        okno.zavihki.setCurrentIndex(i)
        app.processEvents()
        assert not okno.grab().isNull()
    okno.close()


def zazeni(poti: list[Path]) -> int:
    logging.basicConfig(filename=mapa_podatkov() / "dnevnik.txt", level=logging.WARNING, encoding="utf-8",
                        format="%(asctime)s %(name)s %(message)s")
    app = pripravi_aplikacijo()
    kopija = EnaKopija()
    if not kopija.prva(poti):
        return 0
    try:
        okno = Okno()
    except Exception as e:
        log.exception("zagon")
        QMessageBox.critical(None, IME, f"Programa ni mogoče odpreti.\n\n{e}\n\nPodrobnosti so v datoteki {mapa_podatkov() / 'dnevnik.txt'}.")
        return 1

    def nepricakovano(vrsta, napaka, sled):
        log.error("nepričakovana napaka", exc_info=(vrsta, napaka, sled))
        okno.nepricakovano.emit()
    sys.excepthook = nepricakovano              # program nima izpisa, zato bi se napaka sicer izgubila
    kopija.prejeto.connect(okno.iz_druge_kopije)
    okno.zapiram.connect(kopija.sprosti)
    okno.show()
    if okno.spomin.obnovljen:
        QMessageBox.information(okno, IME, "Shramba prevodov je bila poškodovana, na primer zaradi izpada elektrike. Program je iz nje rešil, kar se je dalo. "
                                "Prevedene datoteke so nedotaknjene, na seznamu pa lahko kaj manjka.")
    if poti:
        okno.dodaj(poti)
    izid = app.exec()
    if okno.obstalo:                            # klic, ki se ne odzove, bi običajen izhod iz programa sesul
        logging.shutdown()
        os._exit(izid)
    return izid
