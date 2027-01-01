"""Videz programa in gradniki, ki jih uporablja več oken."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QPoint, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFont, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QProgressBar, QPushButton, QRadioButton, QSizePolicy,
    QVBoxLayout, QWidget,
)

from . import IME
from .formati import KONCNICE
from .narocnina import UKAZ
from .shramba import mapa_podatkov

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
QRadioButton {{ spacing: 8px; padding: 2px 0; font-weight: 600; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {tiho}; border-radius: 8px; background: {polje}; margin: 1px; }}
QRadioButton::indicator:focus {{ border: 2px solid {poudarek}; margin: 0; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 5px solid {poudarek}; }}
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
#drugi {{ color: {poudarek}; border-color: {poudarek}; font-weight: 600; }}
#drugi:disabled {{ color: {tiho}; border-color: {rob}; }}
#povezava {{ border: none; background: transparent; color: {poudarek}; padding: 4px 6px; }}
#povezava:focus {{ border: 1px solid {poudarek}; padding: 3px 5px; }}
QLineEdit, QPlainTextEdit, QTextEdit, QTableView {{ background: {polje}; color: {crke}; border: 1px solid {rob}; border-radius: 8px; padding: 6px 8px; selection-background-color: {poudarek}; selection-color: {na_poudarku}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QTableView:focus {{ border: 1px solid {poudarek}; }}
QComboBox {{ background: {polje}; color: {crke}; border: 1px solid {rob}; border-radius: 8px; padding: 7px 10px; }}
QComboBox:hover, QComboBox:focus {{ border-color: {poudarek}; }}
QComboBox:disabled {{ color: {tiho}; }}
QComboBox QLineEdit {{ border: none; padding: 0; background: transparent; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url("{puscica}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; selection-background-color: {izbrano}; selection-color: {crke}; outline: none; }}
QComboBox QAbstractItemView::item {{ min-height: 30px; padding: 0 8px; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {drsnik}; border-radius: 4px; min-height: 36px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: {tiho}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; height: 0; }}
#okvir {{ background: {kartica}; border: 1px solid {rob}; border-radius: 10px; }}
#odsek {{ font-size: 16px; font-weight: 600; }}
#opozorilo {{ color: {opozorilo}; font-weight: 600; }}
#nalepka {{ color: {opozorilo}; border: 1px solid {opozorilo}; border-radius: 9px; padding: 1px 8px; font-size: 12px; }}
QMenu {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; padding: 4px; }}
QMenu::item {{ padding: 7px 22px 7px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: {poudarek}; color: {na_poudarku}; }}
QMenu::item:disabled {{ color: {tiho}; }}
QPushButton::menu-indicator {{ width: 0; }}
QSplitter::handle {{ background: {ozadje}; }}
QTableView {{ padding: 0; gridline-color: {rob}; selection-background-color: {izbrano}; selection-color: {crke}; outline: none; }}
QTableView::item {{ padding: 0 8px; }}
QTableView QLineEdit {{ border-radius: 0; padding: 0 4px; }}
QHeaderView::section {{ background: {kartica}; color: {tiho}; border: none; border-bottom: 1px solid {rob}; padding: 8px; }}
QTabBar {{ background: {ozadje}; }}
QTabBar::tab {{ background: transparent; color: {tiho}; padding: 10px 16px; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {crke}; border-bottom-color: {poudarek}; }}
QTabBar::tab:focus {{ color: {poudarek}; }}
QProgressBar {{ background: {rob}; border: none; border-radius: 3px; max-height: 6px; min-height: 6px; }}
QProgressBar::chunk {{ background: {poudarek}; border-radius: 3px; }}
"""
SVETLO = dict(ozadje="#f6f7f8", kartica="#ffffff", polje="#ffffff", crke="#1c2430", tiho="#5b6675", rob="#d5dae1",
              poudarek="#0b6e63", na_poudarku="#ffffff", napaka="#b3261e", opozorilo="#8a5300", izbrano="#d8ebe8", drsnik="#b9c1cb")
TEMNO = dict(ozadje="#15181c", kartica="#1e2227", polje="#1a1e23", crke="#e8ebef", tiho="#9aa5b3", rob="#363c45",
             poudarek="#4cc2b0", na_poudarku="#08231f", napaka="#ff9d94", opozorilo="#f0b95a", izbrano="#22423d", drsnik="#4a525d")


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


def gumb_z_menijem(besedilo, moznosti, ime="") -> QPushButton:
    g = QPushButton(f"{besedilo} ▾")
    g.setObjectName(ime)
    g.setAccessibleName(besedilo)
    meni = QMenu(g)
    for oznaka, klik in moznosti:
        meni.addAction(oznaka).triggered.connect(lambda _=False, k=klik: k())
    g.setMenu(meni)
    return g


def nastavi_napis(n: QLabel, besedilo: str, ime: str):
    n.setText(besedilo)
    n.setObjectName(ime)
    n.style().polish(n)


def odpri_pot(pot: Path):
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(pot)))


def dolarjev(znesek: float) -> str:
    return "manj kot 0,01 $" if znesek < 0.005 else f"{znesek:.2f} $".replace(".", ",")


def strosek(znesek: float) -> str:
    return f"Strošek: {dolarjev(znesek)}." if znesek else "Brez doplačila."


def obseg(od: float, do: float) -> str:
    if do < 0.1:
        return "manj kot 0,10 $"
    return f"približno {od:.2f} do {do:.2f} $".replace(".", ",")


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
    slike = {}
    for ime, barva, sirina, tocke in (("kljukica", "na_poudarku", 7, ((10, 25), (20, 35), (38, 14))), ("puscica", "tiho", 6, ((8, 17), (24, 33), (40, 17)))):
        slika = QPixmap(48, 48)
        slika.fill(Qt.transparent)
        p = QPainter(slika)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(b[barva]), sirina, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPoint(*t) for t in tocke])
        p.end()
        pot = mapa_podatkov() / f"{ime}.png"
        slika.save(str(pot))
        slike[ime] = pot.as_posix()
    app.setStyleSheet(SLOG.format(**b, **slike))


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


# ---------- gradniki ----------

class Odlaganje(QFrame):
    """Polje, kamor povlečeš datoteke. Spustiš jih lahko kamor koli v okno."""
    datoteke = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("odlaganje")
        v = QVBoxLayout(self)
        v.setSpacing(6)
        self.veliki = napis("Sem povleci angleške članke ali druge datoteke")
        self.veliki.setAlignment(Qt.AlignCenter)
        self.veliki.setStyleSheet("font-size: 17px; font-weight: 600;")
        self.mali = napis("PDF, Word, PowerPoint, knjige EPUB in besedilo TXT", "tiho")
        self.mali.setAlignment(Qt.AlignCenter)
        v.addWidget(self.veliki)
        v.addWidget(self.mali)
        self.gumb = gumb("Izberi datoteke", self.izberi)
        v.addWidget(self.gumb, 0, Qt.AlignCenter)
        self.strni(False)

    def strni(self, da):
        """Ko je na seznamu že kaj, polje prepusti prostor datotekam."""
        self.veliki.setVisible(not da)
        self.mali.setVisible(not da)
        self.gumb.setText("Dodaj datoteke ali jih povleci sem" if da else "Izberi datoteke")
        rob = 8 if da else 26
        self.layout().setContentsMargins(20, rob, 20, rob)

    def izberi(self):
        vzorec = " ".join("*" + k for k in KONCNICE)
        poti, _ = QFileDialog.getOpenFileNames(self, "Izberi datoteke za prevod", "", f"Dokumenti ({vzorec});;Vse datoteke (*)")
        if poti:
            self.datoteke.emit([Path(p) for p in poti])

    def nad(self, da):
        self.setProperty("nad", da)
        self.style().polish(self)


class Kartica(QFrame):
    """Ena datoteka na seznamu: čaka na prevod, se prevaja ali je prevedena."""
    odstrani = Signal(object)
    znova = Signal(object)
    preglej = Signal(object)

    def __init__(self, pot: Path):
        super().__init__()
        self.setObjectName("okvir")
        self.pot, self.dokument, self.stanje = pot, None, "berem"
        self.id_dela, self.datoteke = None, []
        mreza = QGridLayout(self)
        mreza.setContentsMargins(14, 11, 12, 11)
        mreza.setVerticalSpacing(6)
        ime = napis(pot.name)
        ime.setStyleSheet("font-weight: 600;")
        ime.setToolTip(str(pot))
        ime.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.nalepka = napis("", "nalepka", False)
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
        self.brisi = gumb("Odstrani", lambda: self.odstrani.emit(self), "povezava")
        self.brisi.setAccessibleName(f"Odstrani {pot.name}")
        mreza.addWidget(ime, 0, 0)
        mreza.addWidget(self.nalepka, 0, 1, Qt.AlignRight | Qt.AlignVCenter)
        mreza.addWidget(self.brisi, 0, 2, Qt.AlignRight | Qt.AlignTop)
        mreza.addWidget(self.opis, 1, 0, 1, 3)
        mreza.addWidget(self.vrstica, 2, 0, 1, 3)
        mreza.addLayout(self.gumbi, 3, 0, 1, 3)
        mreza.setColumnStretch(0, 1)

    def nastavi(self, stanje, besedilo, napaka=False):
        self.stanje = stanje
        self._pobrisi_gumbe()
        nastavi_napis(self.opis, besedilo, "napaka" if napaka else "tiho")
        self.vrstica.setVisible(stanje == "dela")
        self.brisi.setVisible(stanje not in ("dela", "koncano"))
        self.nalepka.hide()

    def napredek(self, faza, delez):
        if faza in ("Prevajam", "Preverjam pomen"):
            self.vrstica.setRange(0, 1000)
            self.vrstica.setValue(int(delez * 1000))
            self.nastavi("dela", f"{faza}, {int(delez * 100)} %")
        else:
            self.vrstica.setRange(0, 0 if faza != "Čakam na pregled izrazov" else 1000)
            self.nastavi("dela", f"{faza} …")

    def pokazi_delo(self, id_dela: str, p: dict):
        """p je povzetek dela (delo.py)."""
        self.id_dela, self.datoteke = id_dela, [Path(d) for d in p["datoteke"]]
        leto, mesec, dan = p["dan"].split("-")
        deli = [f"Prevedeno {int(dan)}. {int(mesec)}. {leto}. {strosek(p['cena'])}", *p["opozorila"]]
        if p.get("pregledano"):             # prevodi iz starejše različice tega podatka nimajo
            deli.insert(1, "Pomen je pregledan še enkrat.")
        if p["neshranjeno"]:
            deli.insert(1, "Popravki še niso vpisani v dokument.")
        self.nastavi("koncano", " ".join(deli))
        if p["za_preverjanje"]:
            self.nalepka.setText(f"za preverjanje: {p['za_preverjanje']}")
            self.nalepka.show()
        if p["za_pregled"]:
            self.gumbi.addWidget(gumb("Preglej in popravi", lambda: self.preglej.emit(self), "drugi"))
        self.gumbi.addWidget(gumb("Odpri prevod", lambda: odpri_pot(self.datoteke[0])))
        self.gumbi.addWidget(gumb("Odpri mapo", lambda: odpri_pot(self.datoteke[0].parent)))
        self.gumbi.addStretch()
        self.gumbi.addWidget(gumb_z_menijem("Več", [
            ("Prevedi znova", lambda: self.znova.emit(self)), ("Odstrani s seznama", lambda: self.odstrani.emit(self))]))

    def _pobrisi_gumbe(self):
        while self.gumbi.count():
            if w := self.gumbi.takeAt(0).widget():
                w.hide()
                w.deleteLater()


class VnosNarocnine(QWidget):
    """Koraki do povezave z naročnino. Prijava poteka v Claude Code in brskalniku, program je ne vidi."""
    preveri = Signal()

    def __init__(self):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        v.addWidget(napis("1. Kopiraj ukaz. Namesti program Claude Code podjetja Anthropic in odpre prijavo.", "tiho"))
        vrsta = QHBoxLayout()
        self.ukaz = QLineEdit(UKAZ)
        self.ukaz.setReadOnly(True)
        self.ukaz.setCursorPosition(0)
        self.ukaz.setAccessibleName("Ukaz za namestitev in prijavo")
        vrsta.addWidget(self.ukaz, 1)
        self.kopiraj = gumb("Kopiraj ukaz", self._kopiraj)
        vrsta.addWidget(self.kopiraj)
        v.addLayout(vrsta)
        okno = "V meniju Start poišči Windows PowerShell in ga odpri" if sys.platform == "win32" else "Odpri Terminal (pritisni ⌘ in preslednico, nato vpiši Terminal)"
        v.addWidget(napis(f"2. {okno}. Prilepi ukaz in pritisni Enter.<br>3. V brskalniku, ki se odpre, se prijavi z računom, na katerem imaš naročnino.<br>"
                          "4. Vrni se sem in klikni:", "tiho"))
        vrsta = QHBoxLayout()
        self.gumb = gumb("Preveri povezavo", self.preveri.emit)
        vrsta.addWidget(self.gumb)
        self.stanje = napis("", "tiho")
        vrsta.addWidget(self.stanje, 1)
        v.addLayout(vrsta)

    def _kopiraj(self):
        self.ukaz.selectAll()
        QApplication.clipboard().setText(UKAZ)
        self.kopiraj.setText("Kopirano")

    def pokazi(self, besedilo, napaka=False, dela=False):
        nastavi_napis(self.stanje, besedilo, "napaka" if napaka else "tiho")
        self.gumb.setEnabled(not dela)


class Povezava(QWidget):
    """Izbira, kako se plača Claude: z naročnino ali s ključem. Enaka je na prvi strani (dokler povezave ni) in v nastavitvah."""
    nacin = Signal(str)

    def __init__(self, kljuc: str, izbran: str):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(6)
        self.narocnina, self.kljuc = VnosNarocnine(), VnosKljuca(kljuc)
        skupina, self.izbire = QButtonGroup(self), {}
        for ime, naslov, opis, vnos in (
                ("narocnina", "Z naročnino na Claude, brez doplačila", "Za naročnike Pro, Max, Ultra in Team. Šteje se v isto omejitev kot tvoji pogovori s Claudom. "
                 "Ko jo dosežeš, se program ustavi in pove, kdaj lahko nadaljuješ.", self.narocnina),
                ("kljuc", "S ključem, plačilo po porabi", "Za en članek približno od 0,7 do 1,5 dolarja. Točnejšo oceno vidiš pred vsakim prevodom.", self.kljuc)):
            izbira = self.izbire[ime] = QRadioButton(naslov)
            skupina.addButton(izbira)
            izbira.toggled.connect(lambda da, i=ime: da and self.nacin.emit(i))
            v.addWidget(izbira)
            okvir = QWidget()
            o = QVBoxLayout(okvir)
            o.setContentsMargins(26, 0, 0, 8)
            o.setSpacing(8)
            o.addWidget(napis(opis, "tiho"))
            o.addWidget(vnos)
            v.addWidget(okvir)
        self.izberi(izbran)

    def izberi(self, ime: str):
        for i, vnos in (("narocnina", self.narocnina), ("kljuc", self.kljuc)):
            self.izbire[i].blockSignals(True)
            self.izbire[i].setChecked(i == ime)
            self.izbire[i].blockSignals(False)
            vnos.setVisible(i == ime)

    def pokazi(self, besedilo, **kako):
        for vnos in (self.narocnina, self.kljuc):
            vnos.pokazi(besedilo, **kako)


class VnosKljuca(QWidget):
    """Trije koraki do ključa za Claude."""
    shrani = Signal(str)

    def __init__(self, kljuc: str):
        super().__init__()
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(8)
        opis = napis(f'1. Odpri <a href="{KONZOLA}">platform.claude.com</a>, ustvari račun in naloži dobroimetje (za začetek zadošča 5 $).<br>'
                     "2. Klikni Create key in kopiraj ključ.<br>3. Prilepi ga sem:", "tiho")
        opis.setOpenExternalLinks(True)
        v.addWidget(opis)
        vrsta = QHBoxLayout()
        self.polje = QLineEdit(kljuc)
        self.polje.setEchoMode(QLineEdit.Password)
        self.polje.setPlaceholderText("sk-ant-…")
        self.polje.setAccessibleName("Ključ za Claude")
        self.polje.returnPressed.connect(self._shrani)
        vrsta.addWidget(self.polje, 1)
        self.gumb = gumb("Shrani in preveri", self._shrani)
        vrsta.addWidget(self.gumb)
        v.addLayout(vrsta)
        self.stanje = napis("", "tiho")
        self.stanje.hide()
        v.addWidget(self.stanje)

    def _shrani(self):
        self.shrani.emit(self.polje.text().strip())

    def pokazi(self, besedilo, napaka=False, dela=False):
        nastavi_napis(self.stanje, besedilo, "napaka" if napaka else "tiho")
        self.stanje.setVisible(bool(besedilo))
        self.gumb.setEnabled(not dela)
