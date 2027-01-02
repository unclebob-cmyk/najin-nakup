"""Druge možnosti: izbereš besede v prevodu in zamenjaš jih z drugim ustreznim prevodom."""
from __future__ import annotations

from typing import Callable

from PySide6.QtCore import QObject, QPoint, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication, QKeySequence, QShortcut, QTextCursor
from PySide6.QtWidgets import QFrame, QPushButton, QVBoxLayout

from .delavci import Opravilo
from .gradniki import PoljeBesedila, gumb, iz_qt, nastavi_napis, napis

SIRINA = 340
NAJVEC_ZNAKOV = 80


def _visina(postavitev, sirina: int) -> int:
    return postavitev.heightForWidth(sirina) if postavitev.hasHeightForWidth() else postavitev.sizeHint().height()


class SeznamMoznosti(QFrame):
    """Odpre se ob izbranih besedah, zapre pa s klikom drugam ali s tipko Esc."""
    izbrano = Signal(object)
    zaprto = Signal()

    def __init__(self, stars):
        super().__init__(stars, Qt.Popup)
        self.setObjectName("seznam_moznosti")
        self.setFixedWidth(SIRINA)
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(5, 5, 5, 5)
        self.v.setSpacing(1)
        self.sporocilo = napis("", "tiho")
        self.sporocilo.setContentsMargins(9, 7, 9, 7)
        self.v.addWidget(self.sporocilo)
        self.gumbi: list[QPushButton] = []

    def povej(self, besedilo: str, napaka=False):
        for g in self.gumbi:
            g.deleteLater()
        self.gumbi = []
        nastavi_napis(self.sporocilo, besedilo, "napaka" if napaka else "tiho")
        self.sporocilo.show()
        self._velikost()

    def napolni(self, moznosti):
        self.povej("Za to mesto ni ustrezne drugačne možnosti.")
        self.sporocilo.setVisible(not moznosti)
        for m in moznosti:
            g = QPushButton(objectName="moznost")
            g.setAccessibleName(f"{m.besede}. {m.razlaga}")
            g.setAutoDefault(True)                      # da izbere tudi tipka Enter
            v = QVBoxLayout(g)
            v.setContentsMargins(9, 6, 9, 7)
            v.setSpacing(1)
            v.addWidget(napis(m.besede, "krepko"))
            v.addWidget(napis(m.razlaga, "drobno"))
            g.setFixedHeight(_visina(v, SIRINA - 12))
            g.clicked.connect(lambda _=False, m=m: self._izberi(m))
            self.v.addWidget(g)
            g.show()
            self.gumbi.append(g)
        self._velikost()
        if self.gumbi:
            self.gumbi[0].setFocus()

    def _velikost(self):
        self.v.activate()
        self.setFixedHeight(_visina(self.v, SIRINA))

    def _izberi(self, moznost):
        self.close()
        self.izbrano.emit(moznost)

    def hideEvent(self, e):
        super().hideEvent(e)
        self.zaprto.emit()


class DrugeMoznosti(QObject):
    """Ob izbranih besedah v polju pokaže gumb, ob kliku nanj pa vpraša Clauda za druge možnosti."""
    zamenjano = Signal(str, object)         # prejšnje besede, Moznost
    cena = Signal(float)

    def __init__(self, polje: PoljeBesedila, poisci: Callable[[int, int], Callable]):
        """poisci(od, do) vrne delo za ozadje: delo(preklic) → ((začetek, konec povedi), možnosti, cena)."""
        super().__init__(polje)
        self.polje, self.poisci = polje, poisci
        self.opravilo, self.izbor = None, (0, 0)
        self.gumb = gumb("Druge možnosti", self.odpri, "plavajoci", "Ctrl + D")
        self.gumb.setParent(polje.viewport())
        self.gumb.setFocusPolicy(Qt.NoFocus)
        self.gumb.hide()
        self.seznam = SeznamMoznosti(polje)
        self.seznam.izbrano.connect(self._zamenjaj)
        self.seznam.zaprto.connect(self._prekini)
        self.ura = QTimer(self, singleShot=True, interval=180)
        self.ura.timeout.connect(self._pokazi_gumb)
        polje.selectionChanged.connect(self._izbira)
        polje.verticalScrollBar().valueChanged.connect(self._izbira)
        QShortcut(QKeySequence("Ctrl+D"), polje, context=Qt.WidgetShortcut).activated.connect(self.odpri)

    def _izbira(self, *_):
        self.gumb.hide()
        self.ura.start()

    def _izbrano(self) -> tuple[int, int]:
        """Meji izbora, razširjeni na cele besede."""
        k, besedilo = self.polje.textCursor(), self.polje.toPlainText()
        a, b = iz_qt(besedilo, k.selectionStart()), iz_qt(besedilo, k.selectionEnd())
        a, b = a + len(besedilo[a:b]) - len(besedilo[a:b].lstrip()), a + len(besedilo[a:b].rstrip())
        while 0 < a < len(besedilo) and besedilo[a - 1].isalnum() and besedilo[a].isalnum():
            a -= 1
        while 0 < b < len(besedilo) and besedilo[b - 1].isalnum() and besedilo[b].isalnum():
            b += 1
        return (a, b) if a < b else (a, a)

    def _mogoce(self, a: int, b: int) -> bool:
        izbrano = self.polje.toPlainText()[a:b]
        return self.polje.isEnabled() and not self.opravilo and len(izbrano) <= NAJVEC_ZNAKOV and "\n" not in izbrano and any(z.isalpha() for z in izbrano)

    def _pokazi_gumb(self):
        if QGuiApplication.mouseButtons() != Qt.NoButton:
            return self.ura.start()             # izbiranje z miško še traja
        k = self.polje.textCursor()
        if not k.hasSelection() or not self._mogoce(*self._izbrano()):
            return
        self.gumb.adjustSize()
        (x, vrh, dno), polje, g = self._okvir_izbora(), self.polje.viewport(), self.gumb
        g.move(max(0, min(x, polje.width() - g.width())), dno + 5 if dno + 5 + g.height() <= polje.height() else max(0, vrh - g.height() - 3))
        self.gumb.show()
        self.gumb.raise_()

    def _okvir_izbora(self) -> tuple[int, int, int]:
        """Levi rob, vrh in dno izbranih besed v polju."""
        k = self.polje.textCursor()
        zacetek, konec = QTextCursor(k), QTextCursor(k)
        zacetek.setPosition(k.selectionStart())
        konec.setPosition(k.selectionEnd())
        prva, zadnja = self.polje.cursorRect(zacetek), self.polje.cursorRect(konec)
        return prva.left() if prva.top() == zadnja.top() else 0, prva.top(), zadnja.bottom()

    def odpri(self):
        a, b = self._izbrano()
        if a == b:                              # brez izbora velja beseda ob kazalcu
            k = self.polje.textCursor()
            k.select(QTextCursor.SelectionType.WordUnderCursor)
            self.polje.setTextCursor(k)
            a, b = self._izbrano()
        if a == b or not self._mogoce(a, b) or not (delo := self.poisci(a, b)):
            return
        self.ura.stop()
        self.izbor, self.besedilo = (a, b), self.polje.toPlainText()
        self.opravilo = Opravilo(delo, self)
        self.opravilo.uspeh.connect(self._najdeno)
        self.opravilo.neuspeh.connect(self._napaka)
        self.gumb.hide()
        self.seznam.povej("Iščem druge možnosti …")
        self._postavi()
        self.seznam.show()
        self.opravilo.start()

    def _postavi(self):
        """Pod izbranimi besedami, na dnu zaslona pa nad njimi."""
        (x, vrh, dno), zaslon, visina = self._okvir_izbora(), self.polje.screen().availableGeometry(), self.seznam.height()
        nad, pod = (self.polje.viewport().mapToGlobal(QPoint(x, y)) for y in (vrh - 4 - visina, dno + 5))
        self.seznam.move(max(zaslon.left(), min(pod.x(), zaslon.right() - SIRINA)), pod.y() if pod.y() + visina <= zaslon.bottom() else max(zaslon.top(), nad.y()))

    def _koncaj(self) -> bool:
        """False, če je to odgovor opravila, ki ga je zaprt seznam že prekinil."""
        if not self.opravilo or self.sender() is not self.opravilo:
            return False
        self.opravilo.wait()
        self.opravilo.deleteLater()
        self.opravilo = None
        return True

    def _najdeno(self, izid):
        if self._koncaj():
            self.poved, moznosti, cena = izid
            if cena:
                self.cena.emit(cena)
            self.seznam.napolni(moznosti)
            self._postavi()

    def _napaka(self, besedilo):
        if self._koncaj():
            self.seznam.povej(besedilo, True)
            self._postavi()

    def _prekini(self):
        if self.opravilo:
            self.opravilo.opusti()
            self.opravilo = None

    def _zamenjaj(self, moznost):
        if self.polje.toPlainText() != self.besedilo:       # medtem je v polju že drug odstavek
            return
        prej = self.besedilo[slice(*self.izbor)]
        self.polje.zamenjaj(*self.poved, moznost.poved)
        self.zamenjano.emit(prej, moznost)

    def zapri(self):
        self.ura.stop()
        self.seznam.close()
        self._prekini()
