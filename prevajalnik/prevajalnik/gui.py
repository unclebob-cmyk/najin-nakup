"""Glavno okno programa."""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence, QPainter, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QHBoxLayout, QHeaderView, QLineEdit,
    QMainWindow, QMessageBox, QScrollArea, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from . import IME, RAZLICICA
from .claude import MODELI, ClaudeMotor
from .delavci import Branje, Delavec, Opravilo
from .delo import Delo
from .formati import KONCNICE
from .gradniki import (
    Kartica, Odlaganje, Odsek, PoljeBesedila, Povezava, Spusti, Zavihki, gumb, nastavi_napis, napis, obseg, odpri_pot, strosek, velikost_okna,
)
from .narocnina import NarocninaMotor
from .okno_pregled import PregledOkno
from .prevod import Moznosti, kljuc_porabe, oceni, prevedi_besedilo
from .shramba import Nastavitve, Slovarcek, Spomin, mapa_podatkov, preberi_kljuc, shrani_kljuc
from .stroka import PODROCJA, druge_oblike, je_psihologija, vgrajeni, viri
from .videz import ikona, pripravi_aplikacijo

log = logging.getLogger(__name__)
DOKUMENTI, BESEDILO, IZRAZI, NASTAVITVE = range(4)
SAMODEJNO = "Prepoznaj samodejno"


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
        self.setToolTip("Izberi s seznama ali vpiši svoje področje")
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
        self.setAlternatingRowColors(True)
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
        celica.setForeground(self.palette().placeholderText())
        self.setItem(v, 2, celica)

    def dodaj(self):
        self.blockSignals(True)
        self.insertRow(0)
        self._vrstica(0, "", "", "moj slovarček")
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
        gumbi.addButton("Prekini", QDialogButtonBox.RejectRole)
        gumbi.accepted.connect(self.accept)
        gumbi.rejected.connect(self.reject)
        v.addWidget(gumbi)

    def za_slovarcek(self):
        return [(en, sl) for en, sl in self.tabela.izrazi() if self.prej.get(en) != sl]     # vgrajenih ni treba shranjevati še enkrat


def stran(naslov="", razmik=12) -> tuple[QWidget, QVBoxLayout]:
    w = QWidget(objectName="platno")
    v = QVBoxLayout(w)
    v.setContentsMargins(26, 20, 26, 20)
    v.setSpacing(razmik)
    if naslov:
        v.addWidget(napis(naslov, "naslov"))
    return w, v


def polje_z_oznako(oznaka: str, polje: QWidget) -> QWidget:
    """Oznaka nad poljem; skrijeta se skupaj."""
    w = QWidget()
    v = QVBoxLayout(w)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(5)
    n = napis(oznaka, "drobno", False)
    n.setBuddy(polje)
    v.addWidget(n)
    v.addWidget(polje)
    return w


def drsnik(vsebina) -> QScrollArea:
    d = QScrollArea()
    d.setWidgetResizable(True)
    d.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    d.setWidget(vsebina)
    return d


class Okno(QMainWindow):
    def __init__(self, motor=None):
        """motor(preklic) naredi povezavo s prevajalnikom; preizkusi podajo nadomestnega."""
        super().__init__()
        self.setWindowTitle(IME)
        self.setWindowIcon(ikona())
        velikost_okna(self, 1060, 800)
        self.setMinimumSize(700, 520)
        self.setAcceptDrops(True)
        self.n, self.slovarcek, self.spomin = Nastavitve(), Slovarcek(), Spomin()
        self.kljuc = preberi_kljuc()
        self.n["nacin"] = self.n["nacin"] or ("kljuc" if self.kljuc else "narocnina")
        self.motor = motor or (lambda preklic: NarocninaMotor(self.n["model"], preklic) if self._z_narocnino() else
                               ClaudeMotor(self.kljuc, self.n["model"], preklic))
        self.kartice: list[Kartica] = []
        self.branja: list[Branje] = []
        self.pregledi: dict[str, PregledOkno] = {}
        self.delavec = self.nit = self.preverjanje = self.besedilno = self.trenutna = None
        self.povezave: list[Povezava] = []
        self.podrocja: list[PoljePodrocja] = []
        self.stikala_pregleda: list[QCheckBox] = []
        self.zavihki = Zavihki()
        for vsebina, ikona_, ime in ((self._dokumenti(), "dokumenti", "Dokumenti"), (self._besedilo(), "besedilo", "Krajše besedilo"),
                                     (self._izrazi(), "izrazi", "Strokovni izrazi"), (self._nastavitve(), "nastavitve", "Nastavitve")):
            self.zavihki.addTab(vsebina, ikona_, ime)
        self.zavihki.stanje.clicked.connect(lambda: self.nit or self.zavihki.setCurrentIndex(NASTAVITVE))
        self.setCentralWidget(self.zavihki)
        for polje in self.findChildren(QLineEdit):
            polje.setAcceptDrops(False)         # spuščeno datoteko naj dobi okno
        self.spusti = Spusti(self.zavihki)
        QShortcut(QKeySequence.Open, self).activated.connect(lambda: self.nit or self._izberi_datoteke())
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
        s = QCheckBox("Po prevodu naj Claude še enkrat preveri pomen")
        s.setToolTip("Prevod primerja z izvirnikom in označi izpuščena zanikanja, zamenjan pomen in dvomljive izraze. Poraba je zato večja.")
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
        platno, v = stran()
        glava = QHBoxLayout()
        glava.addWidget(napis("Prevod dokumentov", "naslov"), 1)
        self.odlaganje = Odlaganje()
        self.odlaganje.datoteke.connect(self.dodaj)
        self.dodaj_datoteke = gumb("Dodaj datoteke", self._izberi_datoteke, "drugi", "Ctrl + O. Datoteke lahko tudi povlečeš kamor koli v okno.")
        glava.addWidget(self.dodaj_datoteke)
        v.addLayout(glava)
        self.povezi = QFrame(objectName="okvir")
        vrsta = QHBoxLayout(self.povezi)
        vrsta.setContentsMargins(16, 10, 12, 10)
        vrsta.addWidget(napis("Program še ni povezan s Claudom.", "opozorilo"), 1)
        vrsta.addWidget(gumb("Poveži", lambda: self.zavihki.setCurrentIndex(NASTAVITVE)))
        v.addWidget(self.povezi)

        vsebina = QWidget(objectName="platno")
        seznam = QVBoxLayout(vsebina)
        seznam.setContentsMargins(0, 0, 0, 0)
        seznam.setSpacing(10)
        self.zacetek = QWidget()
        z = QVBoxLayout(self.zacetek)
        z.setContentsMargins(0, 0, 0, 8)
        z.setSpacing(10)
        z.addWidget(napis("Najprej poveži program s Claudom", "odsek"))
        z.addWidget(napis("To narediš samo enkrat.", "tiho"))
        z.addWidget(self._povezava())
        seznam.addWidget(self.zacetek)
        seznam.addWidget(self.odlaganje)
        self.prazno = napis("Prevod ima enako obliko kot izvirnik: slike, tabele in opombe ostanejo na svojem mestu. Shrani se v isto mapo, "
                            "izvirnik pa ostane nespremenjen. Ko je končan, ga tukaj pregledaš in popraviš.", "tiho")
        self.nove, self.koncane = QVBoxLayout(), QVBoxLayout()
        self.nove.setSpacing(10)
        self.koncane.setSpacing(10)
        self.naslov_koncanih = napis("Prevedeno", "odsek")
        seznam.addWidget(self.prazno)
        seznam.addLayout(self.nove)
        seznam.addWidget(self.naslov_koncanih)
        seznam.addLayout(self.koncane)
        seznam.addStretch()
        v.addWidget(drsnik(vsebina), 1)

        self.moznosti = QFrame(objectName="okvir")
        m = QVBoxLayout(self.moznosti)
        m.setContentsMargins(18, 14, 18, 14)
        m.setSpacing(8)
        self.pdf = QComboBox()
        self.pdf.addItem("PDF z enako postavitvijo", "pdf")
        self.pdf.addItem("Word za urejanje", "word")
        self.pdf.setCurrentIndex(max(0, self.pdf.findData(self.n["pdf_izhod"])))
        self.pdf.currentIndexChanged.connect(self._pdf_spremenjen)
        self.pdf.setAccessibleName("PDF shrani kot")
        self.podrocje = self._polje_podrocja()
        self.izbira_pdf = polje_z_oznako("PDF shrani kot", self.pdf)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(14)
        vrsta.addWidget(polje_z_oznako("Področje", self.podrocje), 1)
        vrsta.addWidget(self.izbira_pdf, 1)
        m.addLayout(vrsta)
        m.addSpacing(2)
        self.pokazi = QCheckBox("Pred prevodom mi pokaži strokovne izraze")
        self.pokazi.setChecked(self.n["pokazi_izraze"])
        self.pokazi.toggled.connect(lambda da: (self.n.update(pokazi_izraze=da), self.n.shrani()))
        m.addWidget(self.pokazi)
        self.pregled = self._stikalo_pregleda()
        m.addWidget(self.pregled)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(12)
        self.ocena = napis("", "tiho")
        self.prekini = gumb("Prekini", self._prekini)
        self.prevedi = gumb("Prevedi", self._prevedi, "glavni")
        vrsta.addWidget(self.ocena, 1)
        vrsta.addWidget(self.prekini)
        vrsta.addWidget(self.prevedi)
        m.addLayout(vrsta)
        v.addWidget(self.moznosti)
        return platno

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
        self.kartice.append(k)
        return k

    def dodaj(self, poti):
        if self.nit:
            return QMessageBox.information(self, IME, "Nove datoteke lahko dodaš, ko se trenutno prevajanje konča.")
        for pot in poti:
            if pot.is_dir():
                try:
                    vsebina = sorted(p for p in pot.iterdir() if p.suffix.lower() in KONCNICE and not p.name.startswith("~$"))
                except OSError:
                    vsebina = []
                if vsebina:
                    self.dodaj(vsebina)
                else:
                    QMessageBox.information(self, IME, f"V mapi »{pot.name}« ni datotek PDF, Word, PowerPoint, EPUB ali TXT.")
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
            k.nastavi("pripravljeno", " ".join([dok.opis[0].upper() + dok.opis[1:] + ".", *literatura, *dok.opozorila]))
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
        if k.id_dela:
            if k.id_dela in self.pregledi:
                return self.pregledi[k.id_dela].raise_()
            self.spomin.brisi_delo(k.id_dela)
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
        self.prazno.setVisible(not self.kartice)
        self.naslov_koncanih.setVisible(len(nove) < len(self.kartice))
        self.odlaganje.setVisible(not self.kartice)
        self.dodaj_datoteke.setVisible(bool(self.kartice) and not dela)
        self.moznosti.setVisible(bool(nove))
        ima_pdf = any(k.pot.suffix.lower() == ".pdf" for k in nove)
        self.izbira_pdf.setVisible(ima_pdf)
        self.prevedi.setVisible(not dela)
        self.prevedi.setText("Prevedi" if len(cakajo) < 2 else f"Prevedi vse ({len(cakajo)})")
        self.prevedi.setEnabled(bool(cakajo) and not any(k.stanje == "berem" for k in self.kartice))
        self.prekini.setVisible(dela)
        for w in (self.podrocje, self.pdf, self.pokazi, self.pregled):
            w.setEnabled(not dela)
        self.zavihki.setTabEnabled(NASTAVITVE, not dela)
        self.zavihki.stanje.pokazi(povezano, ("Povezano" if self._z_narocnino() else "Ključ je shranjen") if povezano else "Ni povezano",
                                   ("Brez doplačila" if self._z_narocnino() else "Plačilo po porabi") if povezano else "Klikni za navodila")
        if dela:
            vsi = self.delavec.kartice
            vrsta = f"Datoteka {vsi.index(self.trenutna) + 1} od {len(vsi)}. " if len(vsi) > 1 and self.trenutna in vsi else ""
            self.ocena.setText(vrsta + "Program lahko medtem pomanjšaš.")
        elif cakajo and self._z_narocnino():
            self.ocena.setText("Brez doplačila, šteje se v tvojo naročnino.")
        elif cakajo:
            cene = [oceni(k.dokument.obseg, self.n["model"], self.n["poraba"], self.n["drugi_pregled"]) for k in cakajo]
            self.ocena.setText(f"Ocena stroška: {obseg(sum(c[0] for c in cene), sum(c[1] for c in cene))}")
        else:
            self.ocena.setText("")

    def _prevzemi_kljuc(self):
        """Prilepljen, a še ne shranjen ključ shrani kar sam."""
        for p in [] if self._z_narocnino() else self.povezave:
            if (vpisan := p.kljuc.polje.text().strip()) and vpisan != self.kljuc:
                return self._nov_kljuc(vpisan)

    def _prevedi(self):
        self._prevzemi_kljuc()
        kartice = self._cakajo()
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
        self._osvezi()

    def _napredek(self, k, faza, delez):
        k.napredek(faza, delez)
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
                self.slovarcek.dodaj(d.za_slovarcek())
                self._napolni_izraze()
            self.delavec.odgovori(d.tabela.izrazi())
        else:
            self.delavec.prekini()

    def _uspeh(self, k, rezultat):
        delo = rezultat.delo
        k.pokazi_delo(delo.id, delo.povzetek())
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
        k.nastavi("prekinjeno", besedilo, True)     # ostane na seznamu, da lahko klikneš Prevedi še enkrat
        if ustavi and "nastavitvah" in besedilo:
            self._ni_povezano(besedilo)
            QTimer.singleShot(0, lambda: self.zavihki.setCurrentIndex(NASTAVITVE))

    def _konec(self):
        self.nit.deleteLater()
        self.nit = self.delavec = self.trenutna = None
        self.prekini.setEnabled(True)
        for k in self.kartice:
            if k.stanje == "dela":
                k.nastavi("prekinjeno", "Še ni prevedeno.")
        self._osvezi()
        QApplication.alert(self)

    # ---------- pregled ----------

    def _preglej(self, k):
        if okno := self.pregledi.get(k.id_dela):
            okno.raise_()
            return okno.activateWindow()
        if not (delo := Delo.nalozi(self.spomin, k.id_dela)):
            return QMessageBox.warning(self, IME, "Podatkov za pregled ni več. Odpri prevedeno datoteko ali jo prevedi znova.")
        okno = PregledOkno(delo, self.motor, self.spomin)
        okno.setWindowIcon(self.windowIcon())
        okno.spremenjeno.connect(self._delo_spremenjeno)
        okno.nov_izraz.connect(self._nov_izraz)
        okno.zaprto.connect(self._pregled_zaprt)
        self.pregledi[delo.id] = okno
        okno.show()

    def _delo_spremenjeno(self, delo):
        for k in self.kartice:
            if k.id_dela == delo.id:
                k.pokazi_delo(delo.id, delo.povzetek())

    def _nov_izraz(self, en, sl):
        self.slovarcek.dodaj([(en, sl)])
        self._napolni_izraze()

    def _pregled_zaprt(self, delo):
        self.pregledi.pop(delo.id).deleteLater()

    # ---------- zavihek Besedilo ----------

    def _besedilo(self):
        platno, v = stran("Prevod krajšega besedila")
        para = QHBoxLayout()
        para.setSpacing(14)
        self.angleski, self.slovenski = PoljeBesedila(ime="brez_roba"), PoljeBesedila(ime="brez_roba")
        for oznaka, polje, namig in (("Angleško", self.angleski, "Sem prilepi povzetek, odstavek ali sporočilo"), ("Slovensko", self.slovenski, "Tukaj se pokaže prevod")):
            okvir = QFrame(objectName="okvir")
            stolpec = QVBoxLayout(okvir)
            stolpec.setContentsMargins(16, 12, 10, 10)
            stolpec.setSpacing(8)
            stolpec.addWidget(napis(oznaka, "krepko"))
            polje.setPlaceholderText(namig)
            polje.setAccessibleName(oznaka)
            stolpec.addWidget(polje, 1)
            para.addWidget(okvir, 1)
        v.addLayout(para, 1)
        okvir = QFrame(objectName="okvir")
        m = QVBoxLayout(okvir)
        m.setContentsMargins(18, 14, 18, 14)
        m.addWidget(polje_z_oznako("Področje", self._polje_podrocja()))
        m.addWidget(self._stikalo_pregleda())
        vrsta = QHBoxLayout()
        self.stanje_besedila = napis("", "tiho")
        vrsta.addWidget(self.stanje_besedila, 1)
        self.kopiraj = gumb("Kopiraj prevod", self._kopiraj)
        self.pocisti_besedilo = gumb("Počisti", self._pocisti_ali_prekini)
        self.prevedi_besedilo = gumb("Prevedi", self._prevedi_besedilo, "glavni", "Ctrl + Enter")
        self.prevedi_besedilo.setShortcut("Ctrl+Return")
        for g in (self.pocisti_besedilo, self.kopiraj, self.prevedi_besedilo):
            vrsta.addWidget(g)
        m.addLayout(vrsta)
        v.addWidget(okvir)
        self.angleski.textChanged.connect(self._osvezi_besedilo)
        self.slovenski.textChanged.connect(self._osvezi_besedilo)
        self._osvezi_besedilo()
        return platno

    def _osvezi_besedilo(self):
        self.prevedi_besedilo.setEnabled(bool(self.angleski.toPlainText().strip()) and not self.besedilno)
        self.kopiraj.setEnabled(bool(self.slovenski.toPlainText().strip()))
        self.pocisti_besedilo.setText("Prekini" if self.besedilno else "Počisti")

    def _pocisti_ali_prekini(self):
        if self.besedilno:
            return self.besedilno.preklic.set()
        self.angleski.clear()
        self.slovenski.clear()
        nastavi_napis(self.stanje_besedila, "", "tiho")
        self.angleski.setFocus()

    def _kopiraj(self):
        QGuiApplication.clipboard().setText(self.slovenski.toPlainText())
        nastavi_napis(self.stanje_besedila, "Prevod je kopiran.", "tiho")

    def _prevedi_besedilo(self):
        self._prevzemi_kljuc()
        besedilo, m = self.angleski.toPlainText(), Moznosti(self.n["stroka"], self.n["navodila"], list(self.slovarcek.izrazi), pregled=self.n["drugi_pregled"])

        def delo(preklic):
            motor = self.motor(preklic)
            return *prevedi_besedilo(besedilo, motor, m, self.spomin, preklic), motor.poraba.cena(motor.model)
        self.besedilno = Opravilo(delo, self)
        self.besedilno.uspeh.connect(self._besedilo_prevedeno)
        self.besedilno.neuspeh.connect(self._besedilo_napaka)
        self.besedilno.start()
        nastavi_napis(self.stanje_besedila, "Prevajam …", "tiho")
        self._osvezi_besedilo()

    def _besedilo_koncano(self):
        self.besedilno.wait()
        self.besedilno.deleteLater()
        self.besedilno = None

    def _besedilo_prevedeno(self, izid):
        self._besedilo_koncano()
        prevod, opozorila, cena = izid
        self.slovenski.setPlainText(prevod)
        nastavi_napis(self.stanje_besedila, "\n".join([*opozorila, strosek(cena)]), "opozorilo" if opozorila else "tiho")
        self._osvezi_besedilo()

    def _besedilo_napaka(self, napaka):
        self._besedilo_koncano()
        nastavi_napis(self.stanje_besedila, napaka, "napaka")
        if "nastavitvah" in napaka:
            self._ni_povezano(napaka)
        self._osvezi_besedilo()

    # ---------- zavihek Izrazi ----------

    def _izrazi(self):
        platno, v = stran("Strokovni izrazi")
        self.opis_izrazov = napis("", "tiho")
        v.addWidget(self.opis_izrazov)
        vrsta = QHBoxLayout()
        self.iskanje = QLineEdit()
        self.iskanje.setPlaceholderText("Išči angleški ali slovenski izraz")
        self.iskanje.setClearButtonEnabled(True)
        self.iskanje.textChanged.connect(lambda _: self._filtriraj_izraze())
        self.samo_moji = QCheckBox("Samo moj slovarček")
        self.samo_moji.toggled.connect(lambda _: self._filtriraj_izraze())
        vrsta.addWidget(self.iskanje, 1)
        vrsta.addWidget(self.samo_moji)
        v.addLayout(vrsta)
        self.tabela = TabelaIzrazov()
        self.tabela.itemChanged.connect(self._izraz_urejen)
        v.addWidget(self.tabela, 1)
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Dodaj izraz", self._dodaj_izraz))
        self.izbrisi = gumb("Izbriši izbrane", self._brisi_izraze)
        self.tabela.itemSelectionChanged.connect(self._osvezi_izbris)
        vrsta.addWidget(self.izbrisi)
        vrsta.addStretch()
        vrsta.addWidget(gumb("Uvozi iz Excela (CSV)", self._uvozi))
        vrsta.addWidget(gumb("Izvozi", self._izvozi))
        v.addLayout(vrsta)
        self._napolni_izraze()
        return platno

    def _napolni_izraze(self):
        if not hasattr(self, "tabela"):
            return
        moji = {en.lower() for en, _ in self.slovarcek.izrazi}
        vgrajenih = vgrajeni(self.n["stroka"])
        vsi = [(en, sl, "moj slovarček") for en, sl in self.slovarcek.izrazi] + oznaci(i for i in vgrajenih if i[0].lower() not in moji)
        self.tabela.napolni(sorted(vsi, key=lambda i: i[0].lower()))
        self.opis_izrazov.setText(
            f"Za psihologijo je vgrajenih {len(vgrajenih)} izrazov. Pri oznaki »preverjen« je izraz potrjen v slovenskem članku ali zaključnem delu. "
            "Če kakšnega prevajaš drugače, ga popravi kar v tabeli (dvoklik). Tvoji izrazi imajo vedno prednost."
            if je_psihologija(self.n["stroka"]) else "Izrazi, ki jih želiš vedno prevajati enako. Upoštevajo se pri vsakem dokumentu, v katerem se pojavijo.")
        self._filtriraj_izraze()
        self._osvezi_izbris()

    def _filtriraj_izraze(self):
        iskano, samo = self.iskanje.text().strip().lower(), self.samo_moji.isChecked()
        self.tabela.prazno = f"Ni izraza, ki bi vseboval »{iskano}«." if iskano else "Tvoj slovarček je še prazen. Dodaj izraz ali popravi katerega od vgrajenih."
        for v in range(self.tabela.rowCount()):
            en, sl = self.tabela.izraz(v)
            self.tabela.setRowHidden(v, bool(en) and (samo and self.tabela.item(v, 2).text() != "moj slovarček" or iskano not in en.lower() and iskano not in sl.lower()))

    def _osvezi_izbris(self):
        self.izbrisi.setEnabled(any(self.tabela.item(v, 2).text() == "moj slovarček" for v in self.tabela.izbrane()))

    def _dodaj_izraz(self):
        self.iskanje.clear()
        self.tabela.dodaj()

    def _izraz_urejen(self, celica):
        """Popravek vgrajenega izraza postane izraz v uporabnikovem slovarčku."""
        en, sl = self.tabela.izraz(celica.row())
        vir = self.tabela.item(celica.row(), 2)
        if vir.text() != "moj slovarček" and en and sl:
            self.tabela.blockSignals(True)
            vir.setText("moj slovarček")
            self.tabela.blockSignals(False)
        self._shrani_slovarcek()

    def _shrani_slovarcek(self):
        izrazi = [self.tabela.izraz(v) for v in range(self.tabela.rowCount()) if self.tabela.item(v, 2).text() == "moj slovarček"]
        self.slovarcek.izrazi = sorted((i for i in izrazi if all(i)), key=lambda i: i[0].lower())
        self.slovarcek.shrani()
        self._osvezi_izbris()

    def _brisi_izraze(self):
        self.tabela.blockSignals(True)
        for v in self.tabela.izbrane():
            if self.tabela.item(v, 2).text() == "moj slovarček":
                self.tabela.removeRow(v)
        self.tabela.blockSignals(False)
        self._shrani_slovarcek()
        self._napolni_izraze()          # izbrisani popravek vrne vgrajeni izraz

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
        self.slovarcek.dodaj(izrazi)
        self._napolni_izraze()
        QMessageBox.information(self, IME, f"Uvoženih izrazov: {len(izrazi)}.")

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
        vsebina, stran_ = stran("Nastavitve", 14)

        def odsek(ikona_, naslov):
            o = Odsek(ikona_, naslov)
            stran_.addWidget(o)
            return o.v
        v = odsek("povezava", "Povezava s Claudom")
        v.addWidget(self._povezava())

        v = odsek("kakovost", "Kakovost in poraba")
        self.model = QComboBox()
        for m in MODELI.values():
            self.model.addItem(f"{m.ime} ({m.opis})", m.oznaka)
        self.model.setCurrentIndex(max(0, self.model.findData(self.n["model"])))
        self.model.setAccessibleName("Model")
        self.model.currentIndexChanged.connect(self._model)
        v.addWidget(self.model)

        v = odsek("navodila", "Dodatna navodila za prevod")
        v.addWidget(napis("Veljajo za vse prevode. Na primer: »Table« prevajaj kot »Preglednica«; participant naj bo udeleženec oziroma udeleženka; bralca tikaj.", "tiho"))
        self.navodila = PoljeBesedila(self.n["navodila"])
        self.navodila.setFixedHeight(90)
        self.navodila.setAccessibleName("Dodatna navodila za prevod")
        self.navodila.textChanged.connect(lambda: (self.n.update(navodila=self.navodila.toPlainText().strip()), self.n.shrani()))
        v.addWidget(self.navodila)

        v = odsek("mapa", "Kam shranim prevode")
        vrsta = QHBoxLayout()
        self.mapa = napis("", "tiho")
        vrsta.addWidget(self.mapa, 1)
        self.ista_mapa = gumb("Ob izvirniku", lambda: self._nastavi_mapo(""))
        vrsta.addWidget(self.ista_mapa)
        vrsta.addWidget(gumb("Izberi mapo", self._izberi_mapo))
        v.addLayout(vrsta)
        self._nastavi_mapo(self.n["izhodna_mapa"])

        v = odsek("zasebnost", "Zasebnost")
        v.addWidget(napis("Besedilo se za prevod pošlje podjetju Anthropic (Claude). Zahteve modelu Opus 5.6 tam hranijo do 30 dni. "
                          "Iz kliničnih poročil in zapisov pogovorov pred prevodom odstrani imena in druge podatke, po katerih bi se dalo osebo prepoznati.", "tiho"))
        zasebnost = napis('Če prevajaš z osebno naročnino (Pro, Max, Ultra), v <a href="https://claude.ai/settings/data-privacy-controls">nastavitvah zasebnosti '
                          "na claude.ai</a> preveri, da je uporaba tvojih podatkov za izboljševanje modelov izklopljena.", "tiho")
        zasebnost.setOpenExternalLinks(True)
        v.addWidget(zasebnost)
        v.addWidget(napis("Ključ, slovarček, popravki in prevedeni odstavki so samo na tem računalniku.", "tiho"))
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Izbriši shranjene prevode", self._pocisti))
        vrsta.addWidget(gumb("Odpri dnevnik", lambda: odpri_pot(mapa_podatkov())))
        vrsta.addStretch()
        v.addLayout(vrsta)
        stran_.addWidget(napis(f"{IME}, različica {RAZLICICA}", "drobno"))
        stran_.addStretch()
        return drsnik(vsebina)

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
        self.mapa.setText(mapa or "V isto mapo, kjer je izvirnik.")
        self.ista_mapa.setVisible(bool(mapa))

    def _pocisti(self):
        if self.pregledi:
            return QMessageBox.information(self, IME, "Najprej zapri okna za pregled.")
        odgovor = QMessageBox.question(self, IME, "Izbrišem seznam prevodov, ročne popravke in shranjene odstavke? Prevedene datoteke ostanejo. "
                                       "Ob ponovnem prevajanju istega dokumenta bo treba vse prevesti znova.")
        if odgovor == QMessageBox.Yes:
            self.spomin.pocisti()
            for k in [k for k in self.kartice if k.stanje == "koncano"]:
                self._odstrani(k)

    def closeEvent(self, e):
        for okno in list(self.pregledi.values()):
            if not okno.close():
                return e.ignore()
        if self.nit:
            if QMessageBox.question(self, IME, "Prevajanje še teče. Ga prekinem in zaprem program? Že prevedeni del je shranjen.") != QMessageBox.Yes:
                return e.ignore()
            self.delavec.prekini()
            self.nit.quit()
            self.nit.wait(15000)
        for o in filter(None, [self.preverjanje, self.besedilno]):
            o.preklic.set()
            o.wait(15000)
        for b in self.branja:
            b.wait(15000)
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
    okno = Okno()
    okno.show()
    if poti:
        okno.dodaj(poti)
    return app.exec()
