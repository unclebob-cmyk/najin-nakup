"""Gradniki, ki jih uporablja več oken. Barve, slog in ikone so v videz.py."""
from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtCore import QRectF, Qt, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QPainter
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QMenu, QPlainTextEdit, QProgressBar, QPushButton,
    QRadioButton, QSizePolicy, QStackedWidget, QVBoxLayout, QWidget,
)

from .formati import KONCNICE
from .narocnina import UKAZ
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


def nastavi_lastnost(w: QWidget, ime: str, vrednost: bool):
    w.setProperty(ime, vrednost)
    for del_ in (w, *w.findChildren(QLabel)):       # slog napisov v okviru je odvisen od lastnosti okvira
        del_.style().unpolish(del_)
        del_.style().polish(del_)


def odpri_pot(pot: Path):
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(pot)))


def velikost_okna(okno: QWidget, sirina: int, visina: int):
    """Okno odpre tako, da na prenosniku ne sega čez rob zaslona."""
    prostor = okno.screen().availableGeometry()
    okno.resize(min(sirina, prostor.width() - 40), min(visina, prostor.height() - 60))


def dolarjev(znesek: float) -> str:
    return "manj kot 0,01 $" if znesek < 0.005 else f"{znesek:.2f} $".replace(".", ",")


def strosek(znesek: float) -> str:
    return f"Strošek: {dolarjev(znesek)}." if znesek else "Brez doplačila."


def obseg(od: float, do: float) -> str:
    if do < 0.1:
        return "manj kot 0,10 $"
    return f"približno {od:.2f} do {do:.2f} $".replace(".", ",")


class PoljeBesedila(QPlainTextEdit):
    """Datoteke, spuščene na polje, prepusti oknu, namesto da bi vanj vpisalo njihovo pot."""

    def __init__(self, besedilo="", ime=""):
        super().__init__(besedilo)
        self.setObjectName(ime)
        self.setTabChangesFocus(True)

    def canInsertFromMimeData(self, vir):
        return not vir.hasUrls() and super().canInsertFromMimeData(vir)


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
        narisi(p, self.ikona, QRectF(13, (self.height() - 20) / 2, 20, 20), BARVE["poudarek" if self.isChecked() else "tiho"])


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
    SIROKO, OZKO, MEJA = 214, 66, 860

    def __init__(self):
        super().__init__()
        self.krmilo, self.strani = QFrame(objectName="krmilo"), QStackedWidget()
        self.skupina, self.gumbi = QButtonGroup(self), []
        v = QVBoxLayout(self.krmilo)
        v.setContentsMargins(10, 16, 10, 12)
        v.setSpacing(4)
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
        self.seznam.setSpacing(4)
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

    def setTabEnabled(self, i, da):
        self.gumbi[i].setEnabled(da)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        ozko = self.width() < self.MEJA
        self.krmilo.setFixedWidth(self.OZKO if ozko else self.SIROKO)
        self.ime.setVisible(not ozko)
        for g in (*self.gumbi, self.stanje):
            g.strni(ozko)


# ---------- dokumenti ----------

class Odlaganje(QFrame):
    """Polje, kamor povlečeš datoteke. Spustiš jih lahko kamor koli v okno."""
    datoteke = Signal(list)

    def __init__(self):
        super().__init__()
        self.setObjectName("odlaganje")
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 26, 20, 26)
        v.setSpacing(6)
        v.addWidget(Ikona("odlozi", 44), 0, Qt.AlignCenter)
        v.addSpacing(4)
        for besedilo, ime in (("Sem povleci angleške članke ali druge datoteke", "odsek"), ("PDF, Word, PowerPoint, knjige EPUB in besedilo TXT", "tiho")):
            n = napis(besedilo, ime)
            n.setAlignment(Qt.AlignCenter)
            v.addWidget(n)
        v.addSpacing(8)
        self.gumb = gumb("Izberi datoteke", self.izberi, "drugi", "Ctrl + O")
        v.addWidget(self.gumb, 0, Qt.AlignCenter)

    def izberi(self):
        vzorec = " ".join("*" + k for k in KONCNICE)
        poti, _ = QFileDialog.getOpenFileNames(self.window(), "Izberi datoteke za prevod", "", f"Dokumenti ({vzorec});;Vse datoteke (*)")
        if poti:
            self.datoteke.emit([Path(p) for p in poti])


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

    def __init__(self, pot: Path):
        super().__init__()
        self.setObjectName("okvir")
        self.pot, self.dokument, self.stanje = pot, None, "berem"
        self.id_dela, self.datoteke, self.branje = None, [], None
        mreza = QGridLayout(self)
        mreza.setContentsMargins(14, 12, 12, 12)
        mreza.setHorizontalSpacing(13)
        mreza.setVerticalSpacing(5)
        ime = Skrajsano(pot.name, "krepko")
        ime.setToolTip(str(pot))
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
        self.gumbi.setSpacing(8)
        self.gumbi.setContentsMargins(0, 4, 0, 0)
        self.brisi = gumb("Odstrani", lambda: self.odstrani.emit(self), "povezava")
        self.brisi.setAccessibleName(f"Odstrani {pot.name}")
        mreza.addWidget(IkonaDatoteke(pot), 0, 0, 2, 1, Qt.AlignTop)
        mreza.addWidget(ime, 0, 1)
        mreza.addWidget(self.nalepka, 0, 2, Qt.AlignRight | Qt.AlignVCenter)
        mreza.addWidget(self.brisi, 0, 3, Qt.AlignRight | Qt.AlignTop)
        mreza.addWidget(self.opis, 1, 1, 1, 3)
        mreza.addWidget(self.vrstica, 2, 1, 1, 3)
        mreza.addLayout(self.gumbi, 3, 1, 1, 3)
        mreza.setColumnStretch(1, 1)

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
        self.gumbi.addWidget(gumb("Odpri prevod", self._odpri, "drugi"))
        if p["za_pregled"]:
            self.gumbi.addWidget(gumb("Preglej in popravi", lambda: self.preglej.emit(self)))
        self.gumbi.addStretch()
        self.gumbi.addWidget(gumb_z_menijem("Več", [
            ("Odpri mapo", lambda: odpri_pot(self.datoteke[0].parent)), ("Prevedi znova", lambda: self.znova.emit(self)),
            ("Odstrani s seznama", lambda: self.odstrani.emit(self))], "povezava"))

    def _odpri(self):
        if self.datoteke[0].exists():
            return odpri_pot(self.datoteke[0])
        nastavi_napis(self.opis, f"Datoteke »{self.datoteke[0].name}« ni več v mapi {self.datoteke[0].parent}. Če jo želiš nazaj, izberi Več in Prevedi znova; "
                                 "že prevedeno besedilo je shranjeno.", "napaka")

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


class VnosNarocnine(Vnos):
    """Prijava poteka v Claude Code in brskalniku, program je ne vidi."""
    preveri = Signal()

    def __init__(self):
        super().__init__()
        self.korak(1, "Kopiraj ukaz. Namesti program Claude Code podjetja Anthropic in odpre prijavo.")
        self.ukaz = QLineEdit(UKAZ)
        self.ukaz.setReadOnly(True)
        self.ukaz.setCursorPosition(0)
        self.ukaz.setAccessibleName("Ukaz za namestitev in prijavo")
        self.kopiraj = gumb("Kopiraj ukaz", self._kopiraj)
        self.vrsta(self.ukaz, self.kopiraj)
        okno = "V meniju Start poišči Windows PowerShell in ga odpri" if sys.platform == "win32" else "Odpri Terminal (pritisni ⌘ in preslednico, nato vpiši Terminal)"
        self.korak(2, f"{okno}. Prilepi ukaz in pritisni Enter.")
        self.korak(3, "V brskalniku, ki se odpre, se prijavi z računom, na katerem imaš naročnino.")
        self.korak(4, "Vrni se sem in klikni:")
        self.gumb = gumb("Preveri povezavo", self.preveri.emit, "drugi")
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
        self.kopiraj.setText("Kopirano")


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


class Odsek(QFrame):
    """Kartica z ikono in naslovom v nastavitvah."""

    def __init__(self, ikona: str, naslov: str):
        super().__init__()
        self.setObjectName("okvir")
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(18, 15, 18, 16)
        self.v.setSpacing(10)
        glava = QHBoxLayout()
        glava.setSpacing(10)
        glava.addWidget(Ikona(ikona))
        glava.addWidget(napis(naslov, "odsek", False))
        glava.addStretch()
        self.v.addLayout(glava)
