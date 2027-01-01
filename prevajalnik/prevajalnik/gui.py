"""Okno programa."""
from __future__ import annotations

import logging
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import QObject, QPoint, Qt, QThread, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton, QScrollArea, QSizePolicy,
    QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from . import IME, RAZLICICA
from .claude import MODELI, ClaudeMotor, NapakaPovezave, Preklicano
from .formati import KONCNICE, NapakaDatoteke, odpri
from .prevod import Moznosti, Naloga, obseg_dokumenta, oceni
from .shramba import Nastavitve, Slovarcek, Spomin, mapa_podatkov, preberi_kljuc, shrani_kljuc

log = logging.getLogger(__name__)
KONZOLA = "https://platform.claude.com/settings/keys"

SLOG = """
* {{ font-size: 14px; }}
QMainWindow, QDialog, QTabWidget::pane, QScrollArea, #platno {{ background: {ozadje}; border: none; }}
QLabel {{ color: {crke}; background: transparent; }}
QCheckBox {{ spacing: 8px; padding: 2px 0; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border: 1px solid {tiho}; border-radius: 4px; background: {polje}; }}
QCheckBox::indicator:focus {{ border: 2px solid {poudarek}; }}
QCheckBox::indicator:checked {{ background: {poudarek}; border-color: {poudarek}; image: url("{kljukica}"); }}
QCheckBox::indicator:checked:disabled {{ background: {tiho}; border-color: {tiho}; }}
#naslov {{ font-size: 21px; font-weight: 600; }}
#tiho {{ color: {tiho}; }}
#napaka {{ color: {napaka}; }}
#odlaganje {{ background: {kartica}; border: 2px dashed {rob}; border-radius: 12px; }}
#odlaganje[nad="true"] {{ border-color: {poudarek}; }}
#kartica {{ background: {kartica}; border: 1px solid {rob}; border-radius: 10px; }}
QPushButton {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; border-radius: 8px; padding: 8px 14px; }}
QPushButton:hover {{ border-color: {poudarek}; }}
QPushButton:focus {{ border: 2px solid {poudarek}; padding: 7px 13px; }}
QPushButton:disabled {{ color: {tiho}; }}
#glavni {{ background: {poudarek}; color: {na_poudarku}; border-color: {poudarek}; font-weight: 600; padding: 10px 22px; }}
#glavni:focus {{ border: 2px solid {crke}; padding: 9px 21px; }}
#glavni:disabled {{ background: {rob}; border-color: {rob}; color: {tiho}; }}
#povezava {{ border: none; background: transparent; color: {poudarek}; padding: 4px 6px; }}
#povezava:focus {{ border: 1px solid {poudarek}; padding: 3px 5px; }}
QLineEdit, QPlainTextEdit, QTableWidget {{ background: {polje}; color: {crke}; border: 1px solid {rob}; border-radius: 8px; padding: 6px 8px; selection-background-color: {poudarek}; selection-color: {na_poudarku}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTableWidget:focus {{ border: 1px solid {poudarek}; }}
QComboBox {{ min-height: 30px; }}
QTableWidget {{ padding: 0; gridline-color: {rob}; }}
QTableWidget QLineEdit {{ border-radius: 0; padding: 0 4px; }}
QHeaderView::section {{ background: {kartica}; color: {tiho}; border: none; border-bottom: 1px solid {rob}; padding: 8px; }}
QTabBar::tab {{ background: transparent; color: {tiho}; padding: 10px 16px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {crke}; border-bottom-color: {poudarek}; }}
QTabBar::tab:focus {{ color: {poudarek}; }}
QProgressBar {{ background: {rob}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }}
QProgressBar::chunk {{ background: {poudarek}; border-radius: 3px; }}
"""
SVETLO = dict(ozadje="#f6f7f8", kartica="#ffffff", polje="#ffffff", crke="#1c2430", tiho="#5b6675", rob="#d5dae1",
              poudarek="#0b6e63", na_poudarku="#ffffff", napaka="#b3261e")
TEMNO = dict(ozadje="#15181c", kartica="#1e2227", polje="#1a1e23", crke="#e8ebef", tiho="#9aa5b3", rob="#363c45",
             poudarek="#4cc2b0", na_poudarku="#08231f", napaka="#ff9d94")


def napis(besedilo="", ime="", prelom=True) -> QLabel:
    n = QLabel(besedilo)
    n.setObjectName(ime)
    n.setWordWrap(prelom)
    return n


def gumb(besedilo, klik, ime="") -> QPushButton:
    g = QPushButton(besedilo)
    g.setObjectName(ime)
    g.clicked.connect(lambda: klik())
    return g


def ikona() -> QIcon:
    slika = QPixmap(256, 256)
    slika.fill(Qt.transparent)
    p = QPainter(slika)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0b6e63"))
    p.drawRoundedRect(8, 8, 240, 240, 52, 52)
    p.setPen(QColor("#ffffff"))
    pisava = QFont()
    pisava.setPixelSize(170)
    pisava.setBold(True)
    p.setFont(pisava)
    p.drawText(slika.rect(), Qt.AlignCenter, "Š")
    p.end()
    return QIcon(slika)


def dolarjev(znesek: float) -> str:
    return f"{znesek:.2f} $".replace(".", ",")


def obseg(od: float, do: float) -> str:
    if do < 0.1:
        return "manj kot 0,10 $"
    return f"približno {od:.2f} do {do:.2f} $".replace(".", ",")


# ---------- delo v ozadju ----------

class Branje(QThread):
    """Datoteko prebere v ozadju, da velika knjiga ne ustavi okna."""
    koncano = Signal(object, str, object)      # podatki o dokumentu ali None, napaka, kartica
    naenkrat_ena = threading.Lock()            # knjižnica za PDF ne dovoli dela v več nitih hkrati

    def __init__(self, kartica, pdf_izhod):
        super().__init__()
        self.kartica, self.pdf_izhod = kartica, pdf_izhod

    def run(self):
        try:
            with self.naenkrat_ena:
                dok = odpri(self.kartica.pot, self.pdf_izhod)
                if not dok.segmenti and not getattr(dok, "skeni", None):
                    raise NapakaDatoteke("V datoteki ni besedila za prevod.")
                # Okno potrebuje samo opis in obseg; cela knjiga bi po nepotrebnem zasedala pomnilnik.
                podatki = SimpleNamespace(opis=dok.opis, opozorila=dok.opozorila, obseg=obseg_dokumenta(dok))
                del dok
            self.koncano.emit(podatki, "", self.kartica)
        except NapakaDatoteke as e:
            self.koncano.emit(None, str(e), self.kartica)
        except Exception:
            log.exception("branje %s", self.kartica.pot)
            self.koncano.emit(None, "Datoteke ni bilo mogoče prebrati.", self.kartica)


class Delavec(QObject):
    """Prevede vse datoteke po vrsti v ločeni niti."""
    napredek = Signal(object, str, float)
    izrazi = Signal(object, str, object)
    uspeh = Signal(object, object, float)
    napaka = Signal(object, str, bool)         # bool: ustavi tudi ostale
    konec = Signal()

    def __init__(self, kartice, kljuc, nastavitve, slovarcek, spomin):
        super().__init__()
        self.kartice, self.kljuc, self.n, self.slovarcek, self.spomin = kartice, kljuc, nastavitve, slovarcek, spomin
        self.preklic = threading.Event()
        self._odgovor, self._odgovorjeno = None, threading.Event()

    def odgovori(self, izrazi):
        self._odgovor = izrazi
        self._odgovorjeno.set()

    def prekini(self):
        self.preklic.set()
        self._odgovor = None
        self._odgovorjeno.set()

    def _vprasaj(self, kartica, podrocje, predlogi):
        self._odgovorjeno.clear()
        self.izrazi.emit(kartica, podrocje, predlogi)
        self._odgovorjeno.wait()
        return self._odgovor

    def zazeni(self):
        for k in self.kartice:
            if self.preklic.is_set():
                break
            try:
                motor = self.motor()
                naloga = Naloga(
                    k.pot, motor,
                    Moznosti(self.n["podrocje"], self.n["navodila"], list(self.slovarcek.izrazi), self.n["pdf_izhod"], self.n["pregled"], self.n["izhodna_mapa"]),
                    self.spomin, lambda faza, delez, k=k: self.napredek.emit(k, faza, delez),
                    (lambda p, i, k=k: self._vprasaj(k, p, i)) if self.n["pokazi_izraze"] else None, self.preklic)
                rezultat = naloga.zazeni()
                self.uspeh.emit(k, rezultat, motor.poraba.cena(motor.model))
            except Preklicano:
                self.napaka.emit(k, "Prekinjeno. Že prevedeni del je shranjen.", True)
                break
            except NapakaPovezave as e:
                self.napaka.emit(k, str(e), True)
                break
            except NapakaDatoteke as e:
                self.napaka.emit(k, str(e), False)
            except PermissionError:
                self.napaka.emit(k, "V mapo ni mogoče pisati. V nastavitvah izberi drugo mapo za prevode.", False)
            except OSError as e:
                log.exception("prevajanje %s", k.pot)
                self.napaka.emit(k, f"Datoteke ni bilo mogoče shraniti: {e.strerror or e}", False)
            except Exception:
                log.exception("prevajanje %s", k.pot)
                self.napaka.emit(k, "Nepričakovana napaka. Podrobnosti so v dnevniku (Nastavitve → Odpri dnevnik).", False)
        self.konec.emit()

    def motor(self):
        return ClaudeMotor(self.kljuc, self.n["model"], self.preklic)


# ---------- deli okna ----------

class Odlaganje(QFrame):
    """Polje, kamor povlečeš datoteke."""
    datoteke = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("odlaganje")
        self.setAcceptDrops(True)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 22, 20, 22)
        v.setSpacing(6)
        self.veliki = napis("Sem povleci angleške datoteke")
        self.veliki.setAlignment(Qt.AlignCenter)
        self.veliki.setStyleSheet("font-size: 17px; font-weight: 600;")
        self.mali = napis("Word, PowerPoint, PDF, knjige EPUB in besedilo TXT", "tiho")
        self.mali.setAlignment(Qt.AlignCenter)
        v.addWidget(self.veliki)
        v.addWidget(self.mali)
        self.gumb = gumb("Izberi datoteke", self.izberi)
        v.addWidget(self.gumb, 0, Qt.AlignCenter)

    def strni(self, da):
        """Ko je na seznamu že kaj, polje prepusti prostor datotekam."""
        self.veliki.setVisible(not da)
        self.mali.setVisible(not da)
        self.gumb.setText("Dodaj datoteke ali jih povleci sem" if da else "Izberi datoteke")
        rob = 10 if da else 22
        self.layout().setContentsMargins(20, rob, 20, rob)

    def izberi(self):
        vzorec = " ".join("*" + k for k in KONCNICE)
        poti, _ = QFileDialog.getOpenFileNames(self, "Izberi datoteke za prevod", "", f"Dokumenti ({vzorec});;Vse datoteke (*)")
        if poti:
            self.datoteke.emit([Path(p) for p in poti])

    def _nad(self, da):
        self.setProperty("nad", da)
        self.style().polish(self)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._nad(True)

    def dragLeaveEvent(self, e):
        self._nad(False)

    def dropEvent(self, e):
        self._nad(False)
        self.datoteke.emit([Path(u.toLocalFile()) for u in e.mimeData().urls() if u.isLocalFile()])


class Kartica(QFrame):
    """Ena datoteka na seznamu."""
    odstrani = Signal(object)
    znova = Signal(object)

    def __init__(self, pot: Path):
        super().__init__()
        self.setObjectName("kartica")
        self.pot, self.dokument, self.stanje = pot, None, "berem"
        mreza = QGridLayout(self)
        mreza.setContentsMargins(14, 11, 10, 11)
        mreza.setVerticalSpacing(5)
        ime = napis(pot.name)
        ime.setStyleSheet("font-weight: 600;")
        ime.setToolTip(str(pot))
        ime.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.opis = napis("Berem …", "tiho")
        self.opis.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.opis.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.vrstica = QProgressBar()
        self.vrstica.setTextVisible(False)
        self.vrstica.setRange(0, 1000)
        self.vrstica.hide()
        self.gumbi = QHBoxLayout()
        self.gumbi.setSpacing(6)
        self.brisi = gumb("Odstrani", lambda: self.odstrani.emit(self), "povezava")
        self.brisi.setAccessibleName(f"Odstrani {pot.name}")
        mreza.addWidget(ime, 0, 0)
        mreza.addWidget(self.brisi, 0, 1, Qt.AlignRight | Qt.AlignTop)
        mreza.addWidget(self.opis, 1, 0, 1, 2)
        mreza.addWidget(self.vrstica, 2, 0, 1, 2)
        mreza.addLayout(self.gumbi, 3, 0, 1, 2)
        mreza.setColumnStretch(0, 1)

    def nastavi(self, stanje, besedilo, napaka=False):
        self.stanje = stanje
        self.pobrisi_gumbe()
        self.opis.setText(besedilo)
        self.opis.setObjectName("napaka" if napaka else "tiho")
        self.opis.style().polish(self.opis)
        self.vrstica.setVisible(stanje == "dela")
        self.brisi.setVisible(stanje != "dela")

    def napredek(self, faza, delez):
        if faza == "Prevajam":
            self.vrstica.setRange(0, 1000)
            self.vrstica.setValue(int(delez * 1000))
            self.nastavi("dela", f"Prevajam, {int(delez * 100)} %")
        else:
            self.vrstica.setRange(0, 0 if faza != "Čakam na pregled izrazov" else 1000)
            self.nastavi("dela", f"{faza} …")

    def pokazi_rezultat(self, r, cena):
        deli = ["Prevedeno."]
        if r.za_preverjanje:
            deli.append(f"Odstavkov, ki jih velja preveriti: {r.za_preverjanje}" + (" (označeni so v pregledu)." if r.pregled else "."))
        deli.append(f"Strošek: {dolarjev(cena)}." if cena >= 0.005 else "Strošek: manj kot 0,01 $.")
        deli += r.opozorila
        self.nastavi("koncano", " ".join(deli))
        odpri_pot = lambda p: QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))
        self.gumbi.addWidget(gumb("Odpri prevod", lambda: odpri_pot(r.datoteke[0])))
        if r.pregled:
            self.gumbi.addWidget(gumb("Primerjaj z izvirnikom", lambda: odpri_pot(r.pregled)))
        self.gumbi.addWidget(gumb("Odpri mapo", lambda: odpri_pot(r.datoteke[0].parent)))
        self.gumbi.addWidget(gumb("Prevedi znova", lambda: self.znova.emit(self)))
        self.gumbi.addStretch()

    def pobrisi_gumbe(self):
        while self.gumbi.count():
            if w := self.gumbi.takeAt(0).widget():
                w.hide()
                w.deleteLater()


class TabelaIzrazov(QTableWidget):
    def __init__(self, izrazi=()):
        super().__init__(0, 2)
        self.setHorizontalHeaderLabels(["Angleško", "Slovensko"])
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.horizontalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        self.verticalHeader().hide()
        self.verticalHeader().setDefaultSectionSize(34)
        self.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.setTabKeyNavigation(False)
        self.napolni(izrazi)

    def napolni(self, izrazi):
        self.blockSignals(True)
        self.setRowCount(0)
        for en, sl in izrazi:
            self.dodaj(en, sl)
        self.blockSignals(False)

    def dodaj(self, en="", sl="", uredi=False):
        v = self.rowCount()
        self.insertRow(v)
        self.setItem(v, 0, QTableWidgetItem(en))
        self.setItem(v, 1, QTableWidgetItem(sl))
        if uredi:
            self.setCurrentCell(v, 0)
            self.editItem(self.item(v, 0))

    def brisi_izbrane(self):
        for v in sorted({i.row() for i in self.selectedIndexes()}, reverse=True):
            self.removeRow(v)

    def izrazi(self):
        celica = lambda v, s: (self.item(v, s).text().strip() if self.item(v, s) else "")
        return [(celica(v, 0), celica(v, 1)) for v in range(self.rowCount()) if celica(v, 0) and celica(v, 1)]


class PregledIzrazov(QDialog):
    """Pred prevodom: strokovni izrazi, ki jih bo prevod uporabljal."""

    def __init__(self, stars, ime, podrocje, predlogi):
        super().__init__(stars)
        self.setWindowTitle("Strokovni izrazi")
        self.resize(720, 620)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(10)
        v.addWidget(napis("Preveri strokovne izraze", "naslov"))
        v.addWidget(napis(f"Tako bodo prevedeni ključni izrazi v datoteki »{ime}«." + (f" Prepoznano področje: {podrocje}." if podrocje else "") +
                          " Popravi, kar ni prav (dvoklik na celico), in izbriši, česar ne potrebuješ.", "tiho"))
        self.tabela = TabelaIzrazov(predlogi)
        v.addWidget(self.tabela, 1)
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Dodaj izraz", lambda: self.tabela.dodaj(uredi=True)))
        vrsta.addWidget(gumb("Izbriši izbrane", self.tabela.brisi_izbrane))
        vrsta.addStretch()
        v.addLayout(vrsta)
        self.shrani = QCheckBox("Shrani te izraze v moj slovarček za naslednje prevode")
        v.addWidget(self.shrani)
        gumbi = QDialogButtonBox()
        naprej = gumbi.addButton("Prevedi s temi izrazi", QDialogButtonBox.AcceptRole)
        naprej.setObjectName("glavni")
        gumbi.addButton("Prekini", QDialogButtonBox.RejectRole)
        gumbi.accepted.connect(self.accept)
        gumbi.rejected.connect(self.reject)
        v.addWidget(gumbi)


class Okno(QMainWindow):
    def __init__(self, razred_delavca=Delavec):
        super().__init__()
        self.setWindowTitle(IME)
        self.setWindowIcon(ikona())
        self.resize(860, 800)
        self.setMinimumSize(680, 520)
        self.n, self.slovarcek, self.spomin = Nastavitve(), Slovarcek(), Spomin()
        self.kljuc = preberi_kljuc()
        self.razred_delavca = razred_delavca
        self.kartice: list[Kartica] = []
        self.branja: list[Branje] = []
        self.delavec = self.nit = self._preverjanje = None
        self.zavihki = QTabWidget()
        self.zavihki.setDocumentMode(True)
        self.zavihki.addTab(self._prevajanje(), "Prevajanje")
        self.zavihki.addTab(self._slovarcek(), "Slovarček")
        self.zavihki.addTab(self._nastavitve(), "Nastavitve")
        self.setCentralWidget(self.zavihki)
        self._osvezi()

    # ---------- zavihek Prevajanje ----------

    def _prevajanje(self):
        stran = QWidget(objectName="platno")
        v = QVBoxLayout(stran)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(12)
        v.addWidget(napis("Prevod iz angleščine v slovenščino", "naslov"))
        self.odlaganje = Odlaganje()
        self.odlaganje.datoteke.connect(self.dodaj)
        v.addWidget(self.odlaganje)

        drsnik = QScrollArea()
        drsnik.setWidgetResizable(True)
        drsnik.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        vsebina = QWidget(objectName="platno")
        self.seznam = QVBoxLayout(vsebina)
        self.seznam.setContentsMargins(0, 0, 0, 0)
        self.seznam.setSpacing(8)
        self.prazno = napis("Prevod dobiš v enaki obliki kot izvirnik. Shrani se v isto mapo, izvirnik pa ostane nespremenjen.", "tiho")
        self.seznam.addWidget(self.prazno)
        self.seznam.addStretch()
        drsnik.setWidget(vsebina)
        v.addWidget(drsnik, 1)

        obrazec = QGridLayout()
        obrazec.setHorizontalSpacing(12)
        obrazec.setVerticalSpacing(10)
        self.podrocje = QLineEdit(self.n["podrocje"])
        self.podrocje.setPlaceholderText("npr. kardiologija (če pustiš prazno, ga program prepozna sam)")
        self.pdf = QComboBox()
        self.pdf.addItem("PDF z enako postavitvijo", "pdf")
        self.pdf.addItem("Word za urejanje", "word")
        self.pdf.setCurrentIndex(max(0, self.pdf.findData(self.n["pdf_izhod"])))
        self.pdf.currentIndexChanged.connect(self._pdf_spremenjen)
        for vrsta, (oznaka, polje) in enumerate((("Strokovno področje", self.podrocje), ("Datoteke PDF shrani kot", self.pdf))):
            n = napis(oznaka, prelom=False)
            n.setBuddy(polje)
            obrazec.addWidget(n, vrsta, 0)
            obrazec.addWidget(polje, vrsta, 1)
        obrazec.setColumnStretch(1, 1)
        v.addLayout(obrazec)
        self.pokazi = QCheckBox("Pred prevodom mi pokaži strokovne izraze, da jih lahko popravim")
        self.pokazi.setChecked(self.n["pokazi_izraze"])
        self.pregled = QCheckBox("Naredi tudi primerjavo izvirnika in prevoda po odstavkih")
        self.pregled.setChecked(self.n["pregled"])
        v.addWidget(self.pokazi)
        v.addWidget(self.pregled)

        spodaj = QHBoxLayout()
        self.ocena = napis("", "tiho")
        spodaj.addWidget(self.ocena, 1)
        self.prekini = gumb("Prekini", self._prekini)
        self.prevedi = gumb("Prevedi", self._prevedi, "glavni")
        spodaj.addWidget(self.prekini)
        spodaj.addWidget(self.prevedi)
        v.addLayout(spodaj)
        return stran

    def dodaj(self, poti):
        if self.nit:
            return QMessageBox.information(self, IME, "Nove datoteke lahko dodaš, ko se trenutno prevajanje konča.")
        obstojece = {k.pot for k in self.kartice}
        for pot in poti:
            if pot in obstojece:
                continue
            if pot.is_dir():
                self.dodaj(sorted(p for p in pot.iterdir() if p.suffix.lower() in KONCNICE and not p.name.startswith("~$")))
                continue
            k = Kartica(pot)
            k.odstrani.connect(self._odstrani)
            k.znova.connect(self._znova)
            self.kartice.append(k)
            self.seznam.insertWidget(self.seznam.count() - 1, k)
            self._preberi(k)
        self._osvezi()

    def _preberi(self, k):
        k.nastavi("berem", "Berem …")
        b = Branje(k, self.pdf.currentData())
        self.branja.append(b)
        b.koncano.connect(self._prebrano)
        b.finished.connect(self._branje_koncano)
        b.start()

    def _branje_koncano(self):
        self.branja = [b for b in self.branja if not b.isFinished()]

    def _prebrano(self, dok, napaka, k):
        if k not in self.kartice:
            return
        k.dokument = dok
        if dok is None:
            k.nastavi("napaka", napaka, True)
        else:
            k.nastavi("pripravljeno", dok.opis[0].upper() + dok.opis[1:] + ". " + " ".join(dok.opozorila))
        self._osvezi()

    def _pdf_spremenjen(self):
        for k in self.kartice:
            if k.pot.suffix.lower() == ".pdf" and k.stanje in ("pripravljeno", "koncano"):
                self._preberi(k)
        self._osvezi()

    def _znova(self, k):
        """Po spremembi slovarčka ali navodil: nespremenjeni odstavki pridejo iz spomina in se ne plačajo znova."""
        if not self.nit:
            self._preberi(k)
            self._osvezi()

    def _odstrani(self, k):
        self.kartice.remove(k)
        self.seznam.removeWidget(k)
        k.deleteLater()
        self._osvezi()

    def _osvezi(self):
        dela = self.nit is not None
        cakajo = [k for k in self.kartice if k.stanje in ("pripravljeno", "prekinjeno")]
        self.prazno.setVisible(not self.kartice)
        self.odlaganje.strni(bool(self.kartice))
        self.odlaganje.setVisible(not dela)
        self.prevedi.setVisible(not dela)
        self.prekini.setVisible(dela)
        self.prevedi.setEnabled(bool(cakajo) and not any(k.stanje == "berem" for k in self.kartice))
        for w in (self.podrocje, self.pdf, self.pokazi, self.pregled):
            w.setEnabled(not dela)
        for i in (1, 2):
            self.zavihki.setTabEnabled(i, not dela)
        if dela or not cakajo:
            self.ocena.setText("")
        else:
            cene = [oceni(k.dokument.obseg, self.n["model"], self.n["poraba"]) for k in cakajo]
            self.ocena.setText(f"Ocena stroška: {obseg(sum(c[0] for c in cene), sum(c[1] for c in cene))} ({MODELI[self.n['model']].ime})")

    def _shrani_moznosti(self):
        self.n.update(podrocje=self.podrocje.text().strip(), pdf_izhod=self.pdf.currentData(),
                      pokazi_izraze=self.pokazi.isChecked(), pregled=self.pregled.isChecked())
        self.n.shrani()

    def _prevedi(self):
        self._shrani_moznosti()
        if (vpisan := self.polje_kljuc.text().strip()) != self.kljuc:
            self.kljuc = vpisan             # prilepljen, a še ne shranjen ključ
            shrani_kljuc(vpisan)
        kartice = [k for k in self.kartice if k.stanje in ("pripravljeno", "prekinjeno")]
        self.delavec = self.razred_delavca(kartice, self.kljuc, dict(self.n), self.slovarcek, self.spomin)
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

    def _prekini(self):
        self.prekini.setEnabled(False)
        self.delavec.prekini()

    def _pokazi_izraze(self, k, podrocje, predlogi):
        if self.delavec.preklic.is_set():
            return
        d = PregledIzrazov(self, k.pot.name, podrocje, predlogi)
        QApplication.alert(self)
        if d.exec() == QDialog.Accepted:
            izrazi = d.tabela.izrazi()
            if d.shrani.isChecked():
                self.slovarcek.dodaj(izrazi)
                self.tabela.napolni(self.slovarcek.izrazi)
            self.delavec.odgovori(izrazi)
        else:
            self.delavec.prekini()

    def _uspeh(self, k, rezultat, cena):
        k.pokazi_rezultat(rezultat, cena)
        if rezultat.znakov > 2000 and cena > 0:
            znakov, usd = self.n["poraba"].get(self.n["model"], (0, 0))
            # Starejše porabe počasi pozabljamo, da se ocena prilagodi tvojim dokumentom.
            self.n["poraba"][self.n["model"]] = (znakov * 0.8 + rezultat.znakov, usd * 0.8 + cena)
            self.n.shrani()

    def _napaka(self, k, besedilo, ustavi):
        k.nastavi("prekinjeno", besedilo, True)     # ostane na seznamu, da lahko klikneš Prevedi še enkrat
        if ustavi and "nastavitvah" in besedilo:
            QTimer.singleShot(0, lambda: self.zavihki.setCurrentIndex(2))

    def _konec(self):
        self.nit.deleteLater()
        self.nit = self.delavec = None
        self.prekini.setEnabled(True)
        for k in self.kartice:
            if k.stanje == "dela":
                k.nastavi("prekinjeno", "Še ni prevedeno.")
        self._osvezi()
        QApplication.alert(self)

    # ---------- zavihek Slovarček ----------

    def _slovarcek(self):
        stran = QWidget(objectName="platno")
        v = QVBoxLayout(stran)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(10)
        v.addWidget(napis("Moj slovarček", "naslov"))
        v.addWidget(napis("Izrazi, ki jih želiš vedno prevajati enako. Upoštevajo se pri vsakem dokumentu, v katerem se pojavijo.", "tiho"))
        self.tabela = TabelaIzrazov(self.slovarcek.izrazi)
        self.tabela.itemChanged.connect(self._shrani_slovarcek)
        v.addWidget(self.tabela, 1)
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Dodaj izraz", lambda: self.tabela.dodaj(uredi=True)))
        vrsta.addWidget(gumb("Izbriši izbrane", lambda: (self.tabela.brisi_izbrane(), self._shrani_slovarcek())))
        vrsta.addStretch()
        vrsta.addWidget(gumb("Uvozi CSV", self._uvozi))
        vrsta.addWidget(gumb("Izvozi CSV", self._izvozi))
        v.addLayout(vrsta)
        return stran

    def _shrani_slovarcek(self, *_):
        self.slovarcek.izrazi = self.tabela.izrazi()
        self.slovarcek.shrani()

    def _uvozi(self):
        pot, _ = QFileDialog.getOpenFileName(self, "Uvozi slovarček", "", "Tabela CSV (*.csv *.txt *.tsv)")
        if not pot:
            return
        try:
            izrazi = Slovarcek.preberi(Path(pot))
        except OSError:
            izrazi = []
        if not izrazi:
            return QMessageBox.warning(self, IME, "V datoteki ni izrazov. V prvem stolpcu naj bo angleški izraz, v drugem slovenski.")
        self.slovarcek.dodaj(izrazi)
        self.tabela.napolni(self.slovarcek.izrazi)
        QMessageBox.information(self, IME, f"Uvoženih izrazov: {len(izrazi)}.")

    def _izvozi(self):
        pot, _ = QFileDialog.getSaveFileName(self, "Izvozi slovarček", "slovarcek.csv", "Tabela CSV (*.csv)")
        if pot:
            try:
                Slovarcek.zapisi(Path(pot), self.slovarcek.izrazi)
            except OSError as e:
                QMessageBox.warning(self, IME, f"Datoteke ni bilo mogoče shraniti: {e.strerror}")

    # ---------- zavihek Nastavitve ----------

    def _nastavitve(self):
        vsebina = QWidget(objectName="platno")
        v = QVBoxLayout(vsebina)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(8)

        v.addWidget(napis("Ključ za Claude API", "naslov"))
        opis = napis(f'Prevaja Claude, ki se plačuje po porabi. Na <a href="{KONZOLA}">platform.claude.com</a> ustvari račun, naloži dobroimetje, '
                     "ustvari ključ (Create key) in ga prilepi sem. Naročnina na aplikacijo Claude tega ne vključuje.", "tiho")
        opis.setOpenExternalLinks(True)
        v.addWidget(opis)
        vrsta = QHBoxLayout()
        self.polje_kljuc = QLineEdit(self.kljuc)
        self.polje_kljuc.setEchoMode(QLineEdit.Password)
        self.polje_kljuc.setPlaceholderText("sk-ant-…")
        self.polje_kljuc.setAccessibleName("Ključ za Claude API")
        vrsta.addWidget(self.polje_kljuc, 1)
        self.gumb_kljuc = gumb("Shrani in preveri", self._preveri_kljuc)
        vrsta.addWidget(self.gumb_kljuc)
        v.addLayout(vrsta)
        self.stanje_kljuca = napis("Ključ je shranjen." if self.kljuc else "", "tiho")
        self.stanje_kljuca.setVisible(bool(self.kljuc))
        v.addWidget(self.stanje_kljuca)

        v.addSpacing(14)
        v.addWidget(napis("Model", "naslov"))
        self.model = QComboBox()
        for m in MODELI.values():
            self.model.addItem(f"{m.ime} ({m.opis})", m.oznaka)
        self.model.setCurrentIndex(max(0, self.model.findData(self.n["model"])))
        self.model.setAccessibleName("Model")
        self.model.currentIndexChanged.connect(self._model)
        v.addWidget(self.model)

        v.addSpacing(14)
        v.addWidget(napis("Dodatna navodila za prevod", "naslov"))
        v.addWidget(napis("Veljajo za vse prevode, na primer: bralca tikaj; »Table« prevajaj kot »Preglednica«; imena zdravil naj ostanejo v angleščini.", "tiho"))
        self.navodila = QPlainTextEdit(self.n["navodila"])
        self.navodila.setFixedHeight(96)
        self.navodila.setTabChangesFocus(True)
        self.navodila.setAccessibleName("Dodatna navodila za prevod")
        self.navodila.textChanged.connect(lambda: (self.n.update(navodila=self.navodila.toPlainText().strip()), self.n.shrani()))
        v.addWidget(self.navodila)

        v.addSpacing(14)
        v.addWidget(napis("Kam shranim prevode", "naslov"))
        vrsta = QHBoxLayout()
        self.mapa = napis("", "tiho")
        vrsta.addWidget(self.mapa, 1)
        vrsta.addWidget(gumb("Izberi mapo", self._izberi_mapo))
        self.ista_mapa = gumb("Ob izvirniku", lambda: self._nastavi_mapo(""))
        vrsta.addWidget(self.ista_mapa)
        v.addLayout(vrsta)
        self._nastavi_mapo(self.n["izhodna_mapa"])

        v.addSpacing(14)
        v.addWidget(napis("Zasebnost in spomin", "naslov"))
        v.addWidget(napis("Besedilo dokumentov se za prevod pošlje podjetju Anthropic (Claude). Zahteve modelu Opus 5.6 tam hranijo do 30 dni. "
                          "Pri zaupnih dokumentih preveri, ali to smeš. Ključ, slovarček in že prevedeni odstavki so samo na tem računalniku; "
                          "zaradi njih se po prekinitvi nič ne plača dvakrat.", "tiho"))
        vrsta = QHBoxLayout()
        vrsta.addWidget(gumb("Izbriši shranjene prevode", self._pocisti))
        vrsta.addWidget(gumb("Odpri dnevnik", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(mapa_podatkov())))))
        vrsta.addStretch()
        v.addLayout(vrsta)
        v.addSpacing(10)
        v.addWidget(napis(f"Različica {RAZLICICA}", "tiho"))
        v.addStretch()
        drsnik = QScrollArea()
        drsnik.setWidgetResizable(True)
        drsnik.setWidget(vsebina)
        return drsnik

    def _preveri_kljuc(self):
        self.kljuc = self.polje_kljuc.text().strip()
        shrani_kljuc(self.kljuc)
        self.gumb_kljuc.setEnabled(False)
        self._stanje_kljuca("Preverjam …")
        okno = self

        class Preverjanje(QThread):
            izid = Signal(str)

            def run(self):
                try:
                    ClaudeMotor(okno.kljuc, okno.n["model"]).preveri_kljuc()
                    self.izid.emit("")
                except NapakaPovezave as e:
                    self.izid.emit(str(e))
                except Exception:
                    log.exception("preverjanje ključa")
                    self.izid.emit("Preverjanje ni uspelo. Poskusi znova.")

        self._preverjanje = Preverjanje(self)
        self._preverjanje.izid.connect(self._kljuc_preverjen)
        self._preverjanje.start()

    def _kljuc_preverjen(self, napaka):
        self.gumb_kljuc.setEnabled(True)
        self._stanje_kljuca(napaka or "Ključ deluje in je shranjen.", bool(napaka))

    def _stanje_kljuca(self, besedilo, napaka=False):
        self.stanje_kljuca.setText(besedilo)
        self.stanje_kljuca.show()
        self.stanje_kljuca.setObjectName("napaka" if napaka else "tiho")
        self.stanje_kljuca.style().polish(self.stanje_kljuca)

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
        odgovor = QMessageBox.question(self, IME, f"Izbrišem shranjene odstavke ({self.spomin.stevilo()})? Datoteke s prevodi ostanejo. "
                                       "Če boš isti dokument prevajal znova, ga bo treba znova plačati.")
        if odgovor == QMessageBox.Yes:
            self.spomin.pocisti()

    def closeEvent(self, e):
        if self.nit:
            if QMessageBox.question(self, IME, "Prevajanje še teče. Ga prekinem in zaprem program? Že prevedeni del je shranjen.") != QMessageBox.Yes:
                return e.ignore()
            self.delavec.prekini()
            self.nit.quit()
            self.nit.wait(15000)
        for b in [*self.branja, *filter(None, [self._preverjanje])]:
            b.wait(15000)
        self._shrani_moznosti()
        e.accept()


def nastavi_barve(app, b):
    """Potrditvena polja, sezname in drsnike riše slog Fusion po paleti, ostalo SLOG."""
    paleta = QPalette()
    for vloge, barva in (((QPalette.Window, QPalette.AlternateBase), "ozadje"), ((QPalette.Base,), "polje"), ((QPalette.Button, QPalette.ToolTipBase), "kartica"),
                         ((QPalette.WindowText, QPalette.Text, QPalette.ButtonText, QPalette.ToolTipText), "crke"), ((QPalette.PlaceholderText,), "tiho"),
                         ((QPalette.Highlight, QPalette.Link, QPalette.Accent), "poudarek"), ((QPalette.HighlightedText,), "na_poudarku")):
        for vloga in vloge:
            paleta.setColor(vloga, QColor(b[barva]))
    for vloga in (QPalette.WindowText, QPalette.Text, QPalette.ButtonText):
        paleta.setColor(QPalette.Disabled, vloga, QColor(b["tiho"]))
    app.setPalette(paleta)
    slika = QPixmap(48, 48)
    slika.fill(Qt.transparent)
    p = QPainter(slika)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(b["na_poudarku"]), 7, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPolyline([QPoint(10, 25), QPoint(20, 35), QPoint(38, 14)])
    p.end()
    pot = mapa_podatkov() / "kljukica.png"
    slika.save(str(pot))
    app.setStyleSheet(SLOG.format(**b, kljukica=pot.as_posix()))


def pripravi_aplikacijo() -> QApplication:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName(IME)
    app.setStyle("Fusion")
    app.setWindowIcon(ikona())

    def obarvaj(*_):
        temno = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
        nastavi_barve(app, TEMNO if temno else SVETLO)
    app.styleHints().colorSchemeChanged.connect(obarvaj)
    obarvaj()
    return app


def preizkusi_okno():
    """Za samotest: okno se mora odpreti in narisati."""
    app = pripravi_aplikacijo()
    okno = Okno()
    okno.show()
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
    elif not okno.kljuc:
        okno.zavihki.setCurrentIndex(2)
    return app.exec()
