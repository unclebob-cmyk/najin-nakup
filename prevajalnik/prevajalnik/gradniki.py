"""Gradniki, ki jih uporablja več oken. Barve, slog in ikone so v videz.py."""
from __future__ import annotations

import os
import re
import shutil
import sys
import time
from datetime import date
from pathlib import Path

from PySide6.QtCore import QEvent, QRectF, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QFontMetrics, QPainter, QTextBlockFormat, QTextCharFormat, QTextCursor, QTextFormat
from PySide6.QtWidgets import (
    QApplication, QBoxLayout, QButtonGroup, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QProgressBar, QPushButton, QRadioButton,
    QScrollArea, QScrollBar, QSizePolicy, QStackedWidget, QTextEdit, QVBoxLayout, QWidget,
)

from .formati import KONCNICE
from .narocnina import UKAZ
from .segment import zamenjave
from .videz import BARVE, narisi, narisi_znak

KONZOLA = "https://platform.claude.com/settings/keys"
DOBROIMETJE = "https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans"
VRSTE = {".pdf": ("PDF", "pdf"), ".docx": ("W", "word"), ".docm": ("W", "word"), ".pptx": ("P", "powerpoint"), ".pptm": ("P", "powerpoint"), ".ppsx": ("P", "powerpoint"),
         ".epub": ("EPUB", "epub")}


def napis(besedilo="", ime="", prelom=True) -> QLabel:
    n = QLabel(besedilo)
    n.setObjectName(ime)
    n.setWordWrap(prelom)
    return n


def gumb(besedilo, klik, ime="", namig="") -> QPushButton:
    g = QPushButton(besedilo)
    g.setObjectName(ime)
    g.setToolTip(namig)
    g.clicked.connect(lambda: klik())
    return g


class IkonskiGumb(QPushButton):
    """Gumb z ikono namesto besedila; kaj naredi, pove namig."""

    def __init__(self, ikona: str, namig: str, klik=None, ime="ikonski"):
        super().__init__()
        self.ikona = ikona
        self.setObjectName(ime)
        self.setFixedSize(34, 34)
        self.setToolTip(namig)
        self.setAccessibleName(namig)
        if klik:
            self.clicked.connect(lambda: klik())

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        narisi(p, self.ikona, QRectF((self.width() - 18) / 2, (self.height() - 18) / 2, 18, 18), BARVE["tiho" if self.isEnabled() else "drsnik"],
               2.6 if self.ikona == "vec" else 1.8)


def oba_pdf(izvirnik: Path, prevedene: list[Path]) -> bool:
    return [p.suffix.lower() for p in (izvirnik, *prevedene)] == [".pdf", ".pdf"]


def dodaj_meni(g: QPushButton, moznosti) -> QPushButton:
    """moznosti: (napis, klik); None je ločilna črta."""
    meni = QMenu(g)
    for moznost in moznosti:
        if moznost:
            meni.addAction(moznost[0]).triggered.connect(lambda _=False, k=moznost[1]: k())
        else:
            meni.addSeparator()
    g.setMenu(meni)
    return g


def nastavi_napis(n: QLabel, besedilo: str, ime: str):
    n.setText(besedilo)
    n.setObjectName(ime)
    n.style().polish(n)


def nastavi_lastnost(w: QWidget, ime: str, vrednost: bool):
    w.setProperty(ime, vrednost)
    for del_ in (w, *w.findChildren(QLabel)):       # slog napisov v okviru je odvisen od lastnosti okvira
        del_.style().unpolish(del_)
        del_.style().polish(del_)


def odpri_pot(pot: Path):
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(pot)))


def velikost_okna(okno: QWidget, sirina: int, visina: int, najmanj=(0, 0)):
    """Okno odpre tako, da tudi na majhnem ali močno povečanem zaslonu ne sega čez rob."""
    prostor = okno.screen().availableGeometry()
    sirina, visina = min(sirina, prostor.width() - 40), min(visina, prostor.height() - 60)
    okno.setMinimumSize(min(najmanj[0], sirina), min(najmanj[1], visina))
    okno.resize(sirina, visina)


def dolarjev(znesek: float) -> str:
    return "manj kot 0,01 $" if znesek < 0.005 else f"{znesek:.2f} $".replace(".", ",")


def strosek(znesek: float) -> str:
    return f"Strošek: {dolarjev(znesek)}" if znesek else "Brez doplačila"


def kdaj(dan: str) -> str:
    """Datum ISO v obliki, kot bi ga povedali: Danes, Včeraj ali 2. 1. 2027."""
    dan, danes = date.fromisoformat(dan), date.today()
    return {0: "Danes", 1: "Včeraj"}.get((danes - dan).days, f"{dan.day}. {dan.month}. {dan.year}")


def se_priblizno(sekund: float) -> str:
    if sekund < 50:
        return "še manj kot minuto"
    ur, minut = divmod(max(1, round(sekund / 60)), 60)
    return f"še približno {ur} h {minut} min" if ur else f"še približno {minut} min"


def obseg(od: float, do: float) -> str:
    if do < 0.1:
        return "manj kot 0,10 $"
    return f"približno {od:.2f} do {do:.2f} $".replace(".", ",")


PRAZNA = QTextFormat.Property.UserProperty + 2  # številka oznake <xN/>, ki jo v urejevalniku predstavlja ◆


def v_qt(besedilo: str, i: int) -> int:
    """Qt šteje redke znake (npr. 𝜂) za dva, Python za enega."""
    return len(besedilo[:i].encode("utf-16-le")) // 2


def iz_qt(besedilo: str, i: int) -> int:
    return len(besedilo.encode("utf-16-le")[:2 * i].decode("utf-16-le", "ignore"))


class PoljeBesedila(QTextEdit):
    """Navadno besedilo z razmikom med vrsticami, ki je prijazen branju. Datoteke, spuščene na polje, prepusti oknu."""
    def __init__(self, besedilo="", ime=""):
        super().__init__()
        self.setObjectName(ime)
        self.visina_vrstice = 25 if ime == "branje" else 20
        if ime == "branje":
            self.document().setDocumentMargin(0)        # poravnano z naslovom nad poljem
        self.setAcceptRichText(False)
        self.setTabChangesFocus(True)
        self.vzorci = []
        self.setPlainText(besedilo)

    def oblika_odstavka(self) -> QTextBlockFormat:
        f = QTextBlockFormat()
        f.setLineHeight(self.visina_vrstice, QTextBlockFormat.LineHeightTypes.MinimumHeight.value)
        return f

    def setPlainText(self, besedilo):
        prej = self.blockSignals(True)
        super().setPlainText(besedilo)
        kazalec = QTextCursor(self.document())
        kazalec.select(QTextCursor.SelectionType.Document)
        kazalec.mergeBlockFormat(self.oblika_odstavka())
        self.document().clearUndoRedoStacks()
        self.blockSignals(prej)
        self.textChanged.emit()

    def besedilo_polja(self) -> str:
        """Kakor toPlainText, vendar ostanejo nedeljivi presledki (78 %, M = 2,3)."""
        return self.document().toRawText().replace("\u2029", "\n").replace("\u2028", "\n")

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.PaletteChange and getattr(self, "vzorci", None):
            self.oznaci(self.vzorci)                    # v barvah nove teme, sicer oznaka ni berljiva

    def clear(self):
        self.setPlainText("")

    def canInsertFromMimeData(self, vir):
        return not vir.hasUrls() and super().canInsertFromMimeData(vir)

    def zamenjaj(self, od: int, do: int, novo: str):
        """Besedilo med od in do zamenja samo tam, kjer je novo drugačno, da oblikovanje ostalega ostane. Razveljaviš ga s Ctrl + Z."""
        besedilo, kazalec = self.toPlainText(), QTextCursor(self.document())
        kazalec.beginEditBlock()
        for a, b, niz in reversed(zamenjave(besedilo[od:do], novo) or []):
            kazalec.setPosition(v_qt(besedilo, od + a + (b > a)))
            oblika = kazalec.charFormat()
            oblika.clearProperty(PRAZNA)
            kazalec.setPosition(v_qt(besedilo, od + a))
            kazalec.setPosition(v_qt(besedilo, od + b), QTextCursor.MoveMode.KeepAnchor)
            kazalec.insertText(niz, oblika)
        kazalec.endEditBlock()

    def oznaci(self, vzorci: list[str]):
        """Obarva, kar omenja opomba ali kar iščeš (regularni izrazi). Besedila ne spremeni."""
        self.vzorci = vzorci
        izbire, besedilo = [], self.toPlainText()
        f = QTextCharFormat()
        f.setBackground(QColor(BARVE["oznaceno"]))
        for najdeno in re.finditer("|".join(vzorci), besedilo, re.I) if vzorci else ():
            if najdeno[0]:
                izbira = QTextEdit.ExtraSelection()
                izbira.format, izbira.cursor = f, QTextCursor(self.document())
                izbira.cursor.setPosition(v_qt(besedilo, najdeno.start()))
                izbira.cursor.setPosition(v_qt(besedilo, najdeno.end()), QTextCursor.MoveMode.KeepAnchor)
                izbire.append(izbira)
        self.setExtraSelections(izbire)


class Skrajsano(QLabel):
    """Predolg napis v eni vrstici skrajša na sredini, da ostane viden tudi konec imena datoteke."""

    def __init__(self, besedilo, ime=""):
        super().__init__(besedilo)
        self.setObjectName(ime)
        self.setTextFormat(Qt.PlainText)
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setPen(self.palette().windowText().color())
        p.drawText(self.rect(), Qt.AlignLeft | Qt.AlignVCenter, self.fontMetrics().elidedText(self.text(), Qt.ElideMiddle, self.width()))


class Namig(QLabel):
    """Kratek namig ob naslovu. Kjer zanj ni dovolj prostora, ga ni, zato ne razširi stolpca."""

    def __init__(self, besedilo):
        super().__init__(besedilo, objectName="tiho")
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.viden = True

    def pokazi(self, da: bool):
        self.viden = da
        self.update()

    def paintEvent(self, e):
        if self.viden and self.width() >= self.sizeHint().width():
            super().paintEvent(e)


class Ikona(QWidget):
    def __init__(self, ime: str, velikost=22, barva="poudarek"):
        super().__init__()
        self.ime, self.barva = ime, barva
        self.setFixedSize(velikost, velikost)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        narisi(p, self.ime, QRectF(self.rect()), BARVE[self.barva])


class IkonaDatoteke(QWidget):
    """List papirja z oznako vrste datoteke."""

    def __init__(self, pot: Path):
        super().__init__()
        self.oznaka, self.barva = VRSTE.get(pot.suffix.lower(), ("TXT", "txt"))
        self.setFixedSize(38, 44)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        barva = QColor(BARVE[self.barva])
        ozadje = QColor(barva)
        ozadje.setAlpha(34)
        p.setPen(Qt.NoPen)
        p.setBrush(ozadje)
        p.drawRoundedRect(QRectF(self.rect()), 9, 9)
        pisava = p.font()
        pisava.setBold(True)
        pisava.setPixelSize(20 if len(self.oznaka) == 1 else 13 if len(self.oznaka) == 3 else 11)
        p.setFont(pisava)
        p.setPen(barva)
        p.drawText(self.rect(), Qt.AlignCenter, self.oznaka)


class Segment(QPushButton):
    def sizeHint(self):
        """Izbrani je zapisan krepko, Qt pa prostor odmeri po navadni pisavi in zato odreže zadnjo črko ali številko."""
        krepko = QFont(self.font())
        krepko.setWeight(QFont.DemiBold)
        velikost = super().sizeHint()
        velikost.setWidth(max(velikost.width(), QFontMetrics(krepko).horizontalAdvance(self.text()) + 2 * (11 + 1) + 2))       # odmik in rob kot v videz.py
        return velikost


class Segmenti(QFrame):
    """Izbira med nekaj možnostmi, ki so vidne vse hkrati."""
    currentIndexChanged = Signal(int)

    def __init__(self, *moznosti):
        super().__init__()
        self.setObjectName("segmenti")
        self.vrednosti, self.skupina = [], QButtonGroup(self)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        h = QHBoxLayout(self)
        h.setContentsMargins(3, 3, 3, 3)
        h.setSpacing(2)
        for n, (oznaka, vrednost) in enumerate(moznosti):
            g = Segment(oznaka)
            g.setObjectName("segment")
            g.setCheckable(True)
            g.setChecked(n == 0)
            self.skupina.addButton(g, n)
            self.vrednosti.append(vrednost)
            h.addWidget(g)
        self.skupina.idToggled.connect(lambda n, da: da and self.currentIndexChanged.emit(n))

    def currentIndex(self) -> int:
        return self.skupina.checkedId()

    def currentData(self):
        return self.vrednosti[self.currentIndex()]

    def setCurrentIndex(self, n: int):
        self.skupina.button(n).setChecked(True)

    def izberi(self, vrednost):
        self.setCurrentIndex(self.vrednosti.index(vrednost) if vrednost in self.vrednosti else 0)

    def setItemText(self, n: int, besedilo: str):
        self.skupina.button(n).setText(besedilo)


class Dvojica(QFrame):
    """Izvirnik in prevod v skupnem okviru: drug ob drugem, v ozkem oknu pa drug pod drugim, če je dovolj višine."""

    def __init__(self, levo, desno, meja=560):
        super().__init__()
        self.setObjectName("okvir")
        self.meja, self.crta = meja, QFrame(objectName="crta")
        self.v = QBoxLayout(QBoxLayout.LeftToRight, self)
        self.v.setContentsMargins(0, 0, 0, 0)
        self.v.setSpacing(0)
        for del_ in (levo, self.crta, desno):
            if del_ is self.crta:
                self.v.addWidget(del_)
                continue
            del_.setContentsMargins(20, 10, 12, 14)
            del_.setSpacing(8)
            self.v.addLayout(del_, 1)
        self._usmeri()

    def _usmeri(self):
        ozko = self.width() < self.meja and self.height() >= 340
        self.v.setDirection(QBoxLayout.TopToBottom if ozko else QBoxLayout.LeftToRight)
        self.crta.setMinimumSize(0 if ozko else 1, 1 if ozko else 0)
        self.crta.setMaximumSize(16777215 if ozko else 1, 1 if ozko else 16777215)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._usmeri()


class Opomba(QFrame):
    """Opozorilo ob odstavku, po želji z gumbom: v širokem oknu ob besedilu, v ozkem pod njim."""

    def __init__(self, gumb_: QPushButton):
        super().__init__()
        self.setObjectName("opomba")
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 11, 12, 11)
        h.setSpacing(11)
        h.addWidget(Ikona("opozorilo", 20, "opozorilo"), 0, Qt.AlignTop)
        self.napis = napis("")
        self.napis.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.v = QBoxLayout(QBoxLayout.LeftToRight)
        self.v.setSpacing(10)
        self.v.addWidget(self.napis, 1)
        self.v.addWidget(gumb_, 0, Qt.AlignTop | Qt.AlignLeft)
        h.addLayout(self.v, 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.v.setDirection(QBoxLayout.TopToBottom if self.width() < 620 else QBoxLayout.LeftToRight)


class Obvestilo(QFrame):
    """Kratko sporočilo na dnu okna, po potrebi z gumbom Razveljavi. Čez nekaj sekund izgine samo."""
    SEKUND = 9

    def __init__(self, stars: QWidget):
        super().__init__(stars)
        self.setObjectName("obvestilo")
        h = QHBoxLayout(self)
        h.setContentsMargins(16, 6, 8, 6)
        h.setSpacing(8)
        self.napis = napis("", "", False)
        self.gumb = gumb("", self._klik)
        self.klik = self.po_izteku = None
        self.odmik = lambda: 0                  # višina vrstice na dnu strani, ki je sporočilo ne sme prekriti
        h.addWidget(self.napis)
        h.addWidget(self.gumb)
        self.ura = QTimer(self, singleShot=True)
        self.ura.timeout.connect(self.zapri)
        stars.installEventFilter(self)
        self.hide()

    def pokazi(self, besedilo: str, dejanje="", klik=None, po_izteku=None):
        """po_izteku se izvede, ko razveljavitev ni več mogoča."""
        self.zapri()
        self.klik, self.po_izteku = klik, po_izteku
        self.napis.setText(besedilo)
        self.gumb.setText(dejanje)
        self.gumb.setVisible(bool(dejanje))
        self.setMinimumHeight(44)
        self.postavi()
        self.raise_()
        self.show()
        self.ura.start(self.SEKUND * 1000)

    def zapri(self):
        self.ura.stop()
        self.hide()
        po_izteku, self.klik, self.po_izteku = self.po_izteku, None, None
        if po_izteku:
            po_izteku()

    def _klik(self):
        klik, self.po_izteku = self.klik, None
        self.zapri()
        if klik:
            klik()

    def postavi(self):
        self.adjustSize()
        s = self.parentWidget()
        self.move(max(8, (s.width() - self.width()) // 2), s.height() - self.height() - 18 - self.odmik())

    def eventFilter(self, predmet, dogodek):
        if dogodek.type() == QEvent.Resize and self.isVisible():
            self.postavi()
        return False


class Drsnik(QScrollArea):
    """Navpično drsenje. Drsnik leži nad praznim robom strani, zato vsebini ne jemlje širine in ostane poravnana z naslovom."""

    def __init__(self, vsebina: QWidget):
        super().__init__()
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.NoFocus)
        self.setWidget(vsebina)
        pravi, self.vrstica = self.verticalScrollBar(), QScrollBar(Qt.Vertical, self)
        pravi.rangeChanged.connect(self._obseg)
        pravi.valueChanged.connect(self.vrstica.setValue)
        self.vrstica.valueChanged.connect(pravi.setValue)
        self._obseg()

    def _obseg(self, *_):
        pravi, sirina = self.verticalScrollBar(), self.vrstica.sizeHint().width()
        self.vrstica.setRange(0, pravi.maximum())
        self.vrstica.setPageStep(pravi.pageStep())
        self.vrstica.setSingleStep(pravi.singleStep())
        self.vrstica.setGeometry(self.width() - sirina, 0, sirina, self.height())
        self.vrstica.setVisible(pravi.maximum() > 0)
        self.vrstica.raise_()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._obseg()


class Stran(QWidget):
    """Naslov, vsebina in po želji vrstica z dejanji na dnu. Na širokem zaslonu se vsebina ne raztegne, ampak ostane v berljivem stolpcu."""

    def __init__(self, naslov: str, najvec=900, drsi=True):
        super().__init__()
        self.setObjectName("platno")
        self.najvec, self.deli, self.dno = najvec, [], None
        self.zunaj = QVBoxLayout(self)
        self.zunaj.setContentsMargins(0, 0, 0, 0)
        self.zunaj.setSpacing(0)
        glava = self._del(QHBoxLayout, 24, 14)
        self.glava = glava.layout()
        self.glava.setSpacing(8)
        self.glava.addWidget(napis(naslov, "naslov", False))
        self.glava.addStretch()
        glava.setMinimumHeight(76)
        vsebina = self._del(QVBoxLayout, 2, 24)
        self.v = vsebina.layout()
        self.drsnik = Drsnik(vsebina) if drsi else None
        self.zunaj.addWidget(glava)
        self.zunaj.addWidget(self.drsnik or vsebina, 1)

    def _del(self, postavitev, zgoraj, spodaj, ime="platno") -> QFrame:
        w = QFrame(objectName=ime)
        postavitev(w)
        self.deli.append((w, zgoraj, spodaj))
        return w

    def podnozje(self) -> QFrame:
        self.dno = self._del(QVBoxLayout, 14, 14, "podnozje")
        self.zunaj.addWidget(self.dno)
        return self.dno

    def visina_podnozja(self) -> int:
        return self.dno.height() if self.dno and self.dno.isVisible() else 0

    def _poravnaj(self):
        rob = max(32 if self.width() > 720 else 20, (self.width() - self.najvec) // 2)
        for w, zgoraj, spodaj in self.deli:
            w.layout().setContentsMargins(rob, zgoraj, rob, spodaj)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._poravnaj()


# ---------- krmilo ob levem robu ----------

class KrmilniGumb(QPushButton):
    def __init__(self, ikona: str, besedilo: str):
        super().__init__(besedilo)
        self.ikona, self.besedilo = ikona, besedilo
        self.setObjectName("krmilni")
        self.setCheckable(True)
        self.setAccessibleName(besedilo)

    def strni(self, da):
        self.setText("" if da else self.besedilo)
        self.setToolTip(self.besedilo if da else "")

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(1 if self.isEnabled() else 0.45)
        narisi(p, self.ikona, QRectF(13 if self.text() else (self.width() - 20) / 2, (self.height() - 20) / 2, 20, 20), BARVE["poudarek" if self.isChecked() else "tiho"])


class StanjePovezave(QPushButton):
    """Ali je program povezan in kako se plačuje; klik odpre nastavitve."""

    def __init__(self):
        super().__init__()
        self.setObjectName("stanje")
        self.povezano, self.vrstici, self.strnjeno = False, ("", ""), False
        self.setFixedHeight(54)

    def pokazi(self, povezano, prva, druga):
        self.povezano, self.vrstici = povezano, (prva, druga)
        self.setAccessibleName(f"{prva}. {druga}")
        self.setToolTip(f"{prva}. {druga}")
        self.update()

    def strni(self, da):
        self.strnjeno = da
        self.update()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(BARVE["poudarek" if self.povezano else "opozorilo"]))
        if self.strnjeno:
            sredina = QRectF(self.rect()).center()
            p.drawEllipse(QRectF(sredina.x() + 6, sredina.y() - 15, 9, 9))
            return narisi(p, "povezava", QRectF(sredina.x() - 11, sredina.y() - 9, 20, 20), BARVE["tiho"])
        p.drawEllipse(QRectF(13, 14, 9, 9))
        pisava = p.font()
        for besedilo, y, piksli, krepko, barva in ((self.vrstici[0], 8, 13, True, "crke"), (self.vrstici[1], 27, 12, False, "tiho")):
            pisava.setPixelSize(piksli)
            pisava.setBold(krepko)
            p.setFont(pisava)
            p.setPen(QColor(BARVE[barva]))
            p.drawText(QRectF(30, y, self.width() - 36, 20), Qt.AlignLeft | Qt.AlignVCenter, besedilo)


class Znak(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(34, 34)

    def paintEvent(self, _):
        narisi_znak(QPainter(self), QRectF(self.rect()))


class Zavihki(QWidget):
    """Strani programa z izbiro ob levem robu. V ozkem oknu ostanejo samo ikone."""
    SIROKO, OZKO, MEJA = 218, 62, 860

    def __init__(self):
        super().__init__()
        self.krmilo, self.strani = QFrame(objectName="krmilo"), QStackedWidget()
        self.skupina, self.gumbi = QButtonGroup(self), []
        v = QVBoxLayout(self.krmilo)
        v.setContentsMargins(10, 18, 10, 12)
        v.setSpacing(2)
        glava = QHBoxLayout()
        glava.setContentsMargins(6, 0, 0, 0)
        glava.setSpacing(10)
        glava.addWidget(Znak())
        self.ime = napis("Prevajalnik", "odsek", False)
        glava.addWidget(self.ime)
        glava.addStretch()
        v.addLayout(glava)
        v.addSpacing(16)
        self.seznam = QVBoxLayout()
        self.seznam.setSpacing(2)
        v.addLayout(self.seznam)
        v.addStretch()
        self.stanje = StanjePovezave()
        v.addWidget(self.stanje)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        h.addWidget(self.krmilo)
        h.addWidget(self.strani, 1)
        self.skupina.idClicked.connect(self.setCurrentIndex)

    def addTab(self, vsebina, ikona, ime):
        g = KrmilniGumb(ikona, ime)
        self.skupina.addButton(g, len(self.gumbi))
        self.gumbi.append(g)
        self.seznam.addWidget(g)
        self.strani.addWidget(vsebina)
        QWidget.setTabOrder(self.gumbi[-2] if len(self.gumbi) > 1 else self.krmilo, g)
        QWidget.setTabOrder(g, self.stanje)
        g.setChecked(len(self.gumbi) == 1)

    def count(self):
        return self.strani.count()

    def currentIndex(self):
        return self.strani.currentIndex()

    def setCurrentIndex(self, i):
        self.gumbi[i].setChecked(True)
        self.strani.setCurrentIndex(i)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        ozko = self.width() < self.MEJA
        self.krmilo.setFixedWidth(self.OZKO if ozko else self.SIROKO)
        self.ime.setVisible(not ozko)
        for g in (*self.gumbi, self.stanje):
            g.strni(ozko)


# ---------- dokumenti ----------

class Odlaganje(QFrame):
    """Polje, kamor povlečeš datoteke ali nanj klikneš. Spustiš jih lahko kamor koli v okno."""
    datoteke = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("odlaganje")
        self.setCursor(Qt.PointingHandCursor)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 30, 20, 30)
        v.setSpacing(6)
        v.addWidget(Ikona("odlozi", 44), 0, Qt.AlignCenter)
        v.addSpacing(6)
        for besedilo, ime in (("Sem povleci angleške članke ali druge datoteke", "odsek"), ("PDF, Word, PowerPoint, knjige EPUB in besedilo TXT", "tiho")):
            n = napis(besedilo, ime)
            n.setAlignment(Qt.AlignCenter)
            v.addWidget(n)
        v.addSpacing(10)
        self.gumb = gumb("Izberi datoteke", self.izberi, "drugi", "Ctrl + O")
        v.addWidget(self.gumb, 0, Qt.AlignCenter)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.izberi()

    def izberi(self):
        vzorec = " ".join("*" + k for k in KONCNICE)
        poti, _ = QFileDialog.getOpenFileNames(self.window(), "Izberi datoteke za prevod", "", f"Dokumenti ({vzorec});;Vse datoteke (*)")
        if poti:
            self.datoteke.emit([Path(p) for p in poti])


class Prednosti(QWidget):
    """Kaj lahko pričakuješ od prevoda; vidno, dokler je seznam prazen."""

    def __init__(self):
        super().__init__()
        h = QHBoxLayout(self)
        h.setContentsMargins(4, 14, 4, 0)
        h.setSpacing(26)
        for ikona, naslov, opis in (("enako", "Enaka oblika", "Slike, tabele in opombe ostanejo na svojem mestu."),
                                    ("mapa", "Izvirnik ostane", "Prevod se shrani v isto mapo kot nova datoteka."),
                                    ("kakovost", "Pregled prevoda", "Dvomljiva mesta so označena, popraviš jih kar tukaj.")):
            v = QVBoxLayout()
            v.setSpacing(4)
            v.addWidget(Ikona(ikona))
            v.addSpacing(2)
            v.addWidget(napis(naslov, "krepko"))
            v.addWidget(napis(opis, "tiho"))
            v.addStretch()
            h.addLayout(v, 1)


class Spusti(QWidget):
    """Med vlečenjem datotek prekrije okno in pokaže, da jih lahko spustiš kamor koli."""

    def __init__(self, stars):
        super().__init__(stars)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def pokazi(self):
        self.setGeometry(self.parentWidget().rect())
        self.raise_()
        self.show()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        ozadje = QColor(BARVE["izbrano"])
        ozadje.setAlpha(250)
        p.fillRect(self.rect(), ozadje)
        p.setPen(QColor(BARVE["poudarek"]))
        okvir = QRectF(self.rect()).adjusted(16, 16, -16, -16)
        p.drawRoundedRect(okvir, 16, 16)
        sredina = okvir.center()
        narisi(p, "odlozi", QRectF(sredina.x() - 32, sredina.y() - 62, 64, 64), BARVE["poudarek"])
        pisava = p.font()
        pisava.setPixelSize(20)
        pisava.setBold(True)
        p.setFont(pisava)
        p.drawText(okvir.adjusted(0, 60, 0, 0), Qt.AlignCenter, "Spusti datoteke za prevod")


class Kartica(QFrame):
    """Ena datoteka na seznamu: čaka na prevod, se prevaja ali je prevedena."""
    odstrani = Signal(object)
    znova = Signal(object)
    preglej = Signal(object)
    oba_jezika = Signal(object)

    def __init__(self, pot: Path):
        super().__init__()
        self.setObjectName("okvir")
        self.pot, self.dokument, self.stanje = pot, None, "berem"
        self.id_dela, self.datoteke, self.branje = None, [], None
        self._zacetek = ("", 0.0, 0.0)          # faza, čas in delež ob njenem začetku, za oceno preostalega časa
        mreza = QGridLayout(self)
        mreza.setContentsMargins(14, 12, 12, 12)
        mreza.setHorizontalSpacing(13)
        mreza.setVerticalSpacing(4)
        ime = Skrajsano(pot.name, "krepko")
        ime.setToolTip(str(pot))
        self.nalepka = gumb("", lambda: self.preglej.emit(self), "nalepka", "Odpri označene odstavke")
        self.nalepka.hide()
        self.opis = napis("Berem …", "tiho")
        self.opis.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.opis.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.vrstica = QProgressBar()
        self.vrstica.setTextVisible(False)
        self.vrstica.setRange(0, 1000)
        self.vrstica.hide()
        self.gumbi = QHBoxLayout()
        self.gumbi.setSpacing(6)
        self.brisi = IkonskiGumb("zapri", "Odstrani s seznama", lambda: self.odstrani.emit(self))
        self.brisi.setAccessibleName(f"Odstrani {pot.name}")
        opis = QHBoxLayout()
        opis.setSpacing(8)
        opis.addWidget(self.nalepka, 0, Qt.AlignTop)
        opis.addWidget(self.opis, 1)
        mreza.addWidget(IkonaDatoteke(pot), 0, 0, 3, 1, Qt.AlignTop)
        mreza.addWidget(ime, 0, 1)
        mreza.addLayout(opis, 1, 1)
        mreza.addWidget(self.vrstica, 2, 1)
        mreza.addLayout(self.gumbi, 0, 2, 3, 1, Qt.AlignVCenter)
        mreza.addWidget(self.brisi, 0, 3, 3, 1, Qt.AlignVCenter)
        mreza.setColumnStretch(1, 1)

    def nastavi(self, stanje, besedilo, napaka=False):
        self.stanje = stanje
        self._pobrisi_gumbe()
        nastavi_napis(self.opis, besedilo, "napaka" if napaka else "tiho")
        self.vrstica.setVisible(stanje == "dela")
        self.brisi.setVisible(stanje not in ("dela", "koncano"))
        self.nalepka.hide()

    def napredek(self, faza, delez):
        zdaj = time.monotonic()
        if faza != self._zacetek[0]:
            self._zacetek = (faza, zdaj, delez)
        if faza in ("Prevajam", "Preverjam pomen"):
            trajanje, opravljeno = zdaj - self._zacetek[1], delez - self._zacetek[2]
            ostane = f" · {se_priblizno(trajanje * (1 - delez) / opravljeno)}" if trajanje > 15 and opravljeno > 0.04 and delez < 1 else ""
            self.vrstica.setRange(0, 1000)
            self.vrstica.setValue(int(delez * 1000))
            self.nastavi("dela", f"{faza} · {int(delez * 100)} %{ostane}")
        else:
            self.vrstica.setRange(0, 0 if faza != "Čakam na pregled izrazov" else 1000)
            self.nastavi("dela", f"{faza} …")

    def pokazi_delo(self, id_dela: str, p: dict):
        """p je povzetek dela (delo.py)."""
        self.id_dela, self.datoteke = id_dela, [Path(d) for d in p["datoteke"]]
        placilo = strosek(p["cena"])
        deli = [kdaj(p["dan"]), placilo[0].lower() + placilo[1:]]
        if p.get("pregledano"):             # prevodi iz starejše različice tega podatka nimajo
            deli.append("pomen pregledan")
        if p["neshranjeno"]:
            deli.append("popravki še niso vpisani v dokument")
        self.nastavi("koncano", "\n".join([" · ".join(deli), *p["opozorila"]]))
        if n := p["za_preverjanje"]:
            self.nalepka.setText(f"{n} za preverjanje")
            self.nalepka.show()
        # Poudarjeno je, kar je smiselno narediti naslednje.
        self.gumbi.addWidget(gumb("Odpri", self._odpri, "" if n else "drugi", "Odpri prevod"))
        if p["za_pregled"]:
            self.gumbi.addWidget(gumb("Preglej", lambda: self.preglej.emit(self), "drugi" if n else "", "Primerjaj z izvirnikom in popravi"))
        self.gumbi.addWidget(dodaj_meni(IkonskiGumb("vec", f"Več možnosti za {self.pot.name}"), [
            ("Odpri mapo", lambda: odpri_pot(self.datoteke[0].parent)), ("Odpri izvirnik", lambda: odpri_pot(self.pot)),
            *([("Shrani PDF z obema jezikoma", lambda: self.oba_jezika.emit(self))] if p["za_pregled"] and oba_pdf(self.pot, self.datoteke) else []),
            ("Prevedi znova", lambda: self.znova.emit(self)),
            None, ("Odstrani s seznama", lambda: self.odstrani.emit(self))]))

    def mouseDoubleClickEvent(self, e):
        if self.stanje == "koncano":
            self._odpri()

    def _odpri(self):
        if self.datoteke[0].exists():
            return odpri_pot(self.datoteke[0])
        nastavi_napis(self.opis, f"Datoteke »{self.datoteke[0].name}« ni več v mapi {self.datoteke[0].parent}. Če jo želiš nazaj, odpri meni s tremi pikami in izberi "
                                 "Prevedi znova; že prevedeno besedilo je shranjeno.", "napaka")

    def _pobrisi_gumbe(self):
        while self.gumbi.count():
            if w := self.gumbi.takeAt(0).widget():
                w.hide()
                w.deleteLater()


# ---------- povezava s Claudom ----------

def korak(stevilka: int, besedilo: str) -> tuple[QHBoxLayout, QLabel]:
    h = QHBoxLayout()
    h.setSpacing(10)
    krog = napis(str(stevilka), "korak", False)
    krog.setFixedSize(24, 24)
    krog.setAlignment(Qt.AlignCenter)
    opis = napis(besedilo)
    opis.setMinimumHeight(24)
    opis.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    h.addWidget(krog, 0, Qt.AlignTop)
    h.addWidget(opis, 1)
    return h, opis


class Vnos(QWidget):
    """Koraki do povezave. Vsebina vrstice je poravnana z besedilom koraka."""

    def __init__(self):
        super().__init__()
        zunanji = QVBoxLayout(self)
        zunanji.setContentsMargins(0, 6, 0, 2)
        zunanji.setSpacing(9)
        self.koraki = QWidget()
        self.v = QVBoxLayout(self.koraki)
        self.v.setContentsMargins(0, 0, 0, 0)
        self.v.setSpacing(9)
        zunanji.addWidget(self.koraki)

    def korak(self, stevilka, besedilo) -> QLabel:
        vrsta, opis = korak(stevilka, besedilo)
        self.v.addLayout(vrsta)
        return opis

    def vrsta(self, *gradniki, pod_koraki=False):
        """Polje ali napis zavzame vso širino, gumbi pa samo svojo."""
        h = QHBoxLayout()
        h.setContentsMargins(34, 0, 0, 0)
        for g in gradniki:
            h.addWidget(g, int(not isinstance(g, QPushButton)))
        if all(isinstance(g, QPushButton) for g in gradniki):
            h.addStretch()
        (self.layout() if pod_koraki else self.v).addLayout(h)

    def pokazi(self, besedilo, napaka=False, dela=False):
        nastavi_napis(self.stanje, besedilo, "napaka" if napaka else "tiho" if dela else "uspeh")
        self.stanje.setVisible(bool(besedilo))
        self.gumb.setEnabled(not dela)


def odpri_powershell() -> bool:
    """Odpre prazno okno, da ga ni treba iskati v meniju Start. Ukaz vanj prilepi uporabnik sam."""
    try:
        os.startfile(shutil.which("powershell") or "powershell.exe")
        return True
    except (AttributeError, OSError):           # funkcijo startfile ima samo Windows
        return False


class VnosNarocnine(Vnos):
    """Prijava poteka v Claude Code in brskalniku, program je ne vidi."""
    preveri = Signal()

    def __init__(self):
        super().__init__()
        okna = sys.platform == "win32"
        self.caka = False                       # ukaz je kopiran; ko se vrneš v program, povezavo preveri sam
        self.korak(1, "Klikni gumb. Kopira ukaz in odpre okno Windows PowerShell." if okna else "Kopiraj ukaz in odpri Terminal.")
        self.ukaz = QLineEdit(UKAZ)
        self.ukaz.setReadOnly(True)
        self.ukaz.setCursorPosition(0)
        self.ukaz.setAccessibleName("Ukaz za namestitev in prijavo")
        self.kopiraj = gumb("Kopiraj in odpri" if okna else "Kopiraj ukaz", self._kopiraj, "drugi")
        self.vrsta(self.ukaz, self.kopiraj)
        self.korak(2, f"V tem oknu pritisni {'Ctrl + V' if okna else '⌘ + V'} in nato Enter. Ukaz namesti program Claude Code podjetja Anthropic.")
        self.korak(3, "V brskalniku, ki se odpre, se prijavi z računom, na katerem imaš naročnino.")
        self.korak(4, "Vrni se sem. Program povezavo preveri sam; če je ne, klikni gumb.")
        self.gumb = gumb("Preveri povezavo", self.preveri.emit)
        self.stanje = napis("", "tiho")
        self.stanje.hide()
        self.navodila = gumb("Pokaži korake za povezavo", lambda: self.strni(False), "povezava")
        self.vrsta(self.gumb, self.navodila, pod_koraki=True)
        self.vrsta(self.stanje, pod_koraki=True)
        self.strni(False)

    def strni(self, povezano):
        """Ko povezava deluje, korakov ni treba več gledati."""
        self.koraki.setVisible(not povezano)
        self.navodila.setVisible(povezano)

    def _kopiraj(self):
        self.ukaz.selectAll()
        QApplication.clipboard().setText(UKAZ)
        self.caka = True
        odprto = odpri_powershell()
        self.pokazi("Ukaz je kopiran. V oknu PowerShell pritisni Ctrl + V in Enter." if odprto else "Ukaz je kopiran." if sys.platform != "win32" else
                    "Ukaz je kopiran. V meniju Start poišči Windows PowerShell, ga odpri in prilepi ukaz.")


class VnosKljuca(Vnos):
    """Trije koraki do ključa za Claude."""
    shrani = Signal(str)

    def __init__(self, kljuc: str):
        super().__init__()
        self.korak(1, f'Odpri <a href="{KONZOLA}">platform.claude.com</a>, ustvari račun in naloži dobroimetje (za začetek zadošča 5 $). Naročniki Max, Ultra '
                      f'in Team lahko vsak mesec prevzamejo <a href="{DOBROIMETJE}">brezplačno dobroimetje</a>.').setOpenExternalLinks(True)
        self.korak(2, "Klikni Create key in kopiraj ključ.")
        self.korak(3, "Prilepi ga sem:")
        self.polje = QLineEdit(kljuc)
        self.polje.setEchoMode(QLineEdit.Password)
        self.polje.setPlaceholderText("sk-ant-…")
        self.polje.setAccessibleName("Ključ za Claude")
        self.polje.returnPressed.connect(self._shrani)
        self.gumb = gumb("Shrani in preveri", self._shrani, "drugi")
        self.vrsta(self.polje, self.gumb)
        self.stanje = napis("", "tiho")
        self.stanje.hide()
        self.vrsta(self.stanje)

    def _shrani(self):
        self.shrani.emit(self.polje.text().strip())


class Izbira(QFrame):
    """Kartica z izbirnim gumbom; izbereš jo s klikom kamor koli nanjo."""

    def __init__(self, gumb_: QRadioButton, znacka: str, ime_znacke: str, opis: str, vnos: QWidget):
        super().__init__()
        self.setObjectName("izbira")
        self.gumb, self.vnos = gumb_, vnos
        v = QVBoxLayout(self)
        v.setContentsMargins(16, 13, 16, 13)
        v.setSpacing(7)
        glava = QHBoxLayout()
        glava.addWidget(gumb_)
        glava.addSpacing(4)
        glava.addWidget(napis(znacka, ime_znacke, False))
        glava.addStretch()
        v.addLayout(glava)
        opis_ = napis(opis, "tiho")
        opis_.setContentsMargins(26, 0, 0, 0)
        v.addWidget(opis_)
        v.addWidget(vnos)

    def izberi(self, da):
        self.vnos.setVisible(da)
        self.setCursor(Qt.ArrowCursor if da else Qt.PointingHandCursor)
        nastavi_lastnost(self, "izbrana", da)

    def mouseReleaseEvent(self, e):
        if not self.gumb.isChecked() and self.rect().contains(e.position().toPoint()):
            self.gumb.click()


class Povezava(QWidget):
    """Izbira, kako se plača Claude: z naročnino ali s ključem. Enaka je na prvi strani (dokler povezave ni) in v nastavitvah."""
    nacin = Signal(str)

    def __init__(self, kljuc: str, izbran: str):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(10)
        self.narocnina, self.kljuc = VnosNarocnine(), VnosKljuca(kljuc)
        skupina, self.izbire, self.okviri = QButtonGroup(self), {}, {}
        for ime, naslov, znacka, ime_znacke, opis, vnos in (
                ("narocnina", "Z naročnino na Claude", "brez doplačila", "znacka", "Za naročnike Pro, Max, Ultra in Team. Šteje se v isto omejitev kot tvoji "
                 "pogovori s Claudom. Ko jo dosežeš, se program ustavi in pove, kdaj lahko nadaljuješ.", self.narocnina),
                ("kljuc", "S ključem", "plačilo po porabi", "znacka_tiha", "Za en članek približno od 0,7 do 1,5 dolarja. Točnejšo oceno vidiš pred vsakim prevodom.",
                 self.kljuc)):
            izbira = self.izbire[ime] = QRadioButton(naslov)
            izbira.setAccessibleName(f"{naslov}, {znacka}")
            skupina.addButton(izbira)
            izbira.toggled.connect(lambda da, i=ime: da and self.nacin.emit(i))
            self.okviri[ime] = Izbira(izbira, znacka, ime_znacke, opis, vnos)
            v.addWidget(self.okviri[ime])
        self.izberi(izbran)

    def izberi(self, ime: str):
        for i, okvir in self.okviri.items():
            self.izbire[i].blockSignals(True)
            self.izbire[i].setChecked(i == ime)
            self.izbire[i].blockSignals(False)
            okvir.izberi(i == ime)

    def pokazi(self, besedilo, **kako):
        for vnos in (self.narocnina, self.kljuc):
            vnos.pokazi(besedilo, **kako)


class Odsek(QWidget):
    """Skupina nastavitev: naslov z ikono in pod njim okvir z vrsticami, ločenimi s črto."""

    def __init__(self, ikona: str, naslov: str):
        super().__init__()
        zunaj = QVBoxLayout(self)
        zunaj.setContentsMargins(0, 0, 0, 10)
        zunaj.setSpacing(9)
        zunaj.addLayout(self.glava(ikona, naslov))
        okvir = QFrame(objectName="okvir")
        self.v = QVBoxLayout(okvir)
        self.v.setContentsMargins(18, 14, 18, 14)
        self.v.setSpacing(12)
        zunaj.addWidget(okvir)

    @staticmethod
    def glava(ikona: str, naslov: str) -> QHBoxLayout:
        h = QHBoxLayout()
        h.setContentsMargins(2, 0, 0, 0)
        h.setSpacing(9)
        h.addWidget(Ikona(ikona, 20))
        h.addWidget(napis(naslov, "odsek", False))
        h.addStretch()
        return h

    def vrstica(self, naslov: str, opis: str, *gradniki, pod=None) -> QLabel:
        """Ime in razlaga levo, izbira desno. Vrne napis z razlago."""
        if self.v.count():
            self.v.addWidget(crta())
        h = QHBoxLayout()
        h.setSpacing(18)
        levo = QVBoxLayout()
        levo.setSpacing(2)
        levo.addWidget(napis(naslov, "krepko"))
        razlaga = napis(opis, "tiho")
        razlaga.setVisible(bool(opis))
        levo.addWidget(razlaga)
        h.addLayout(levo, 1)
        for g in gradniki:
            h.addWidget(g, 0, Qt.AlignVCenter)
        self.v.addLayout(h)
        if pod:
            self.v.addWidget(pod)
        return razlaga


def crta() -> QFrame:
    c = QFrame(objectName="crta")
    c.setFixedHeight(1)
    return c
