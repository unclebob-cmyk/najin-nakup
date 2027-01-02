"""Prevod iz katerega koli programa: besedilo izbereš in dvakrat zapored pritisneš Ctrl + C."""
from __future__ import annotations

import sys
import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QApplication, QWidget

NA_VOLJO = sys.platform == "win32"
VK_CONTROL, VK_C = 0x11, 0x43


def tipki() -> tuple[bool, bool]:
    """Ali sta ta hip pritisnjeni Ctrl in C."""
    from ctypes import windll
    return tuple(bool(windll.user32.GetAsyncKeyState(t) & 0x8000) for t in (VK_CONTROL, VK_C))


class DvojnoKopiranje(QObject):
    """Tipkovnice ne nadzoruje: šele ko kateri program nekaj kopira, slabo sekundo gleda, ali boš ob pritisnjeni tipki Ctrl še enkrat pritisnil C.
    Besedilo iz odložišča prebere samo takrat."""
    besedilo = Signal(str)
    CAS = 0.8

    def __init__(self, stars, tipki=tipki):
        super().__init__(stars)
        self.tipki, self.vklopljeno, self.mirno_do = tipki, False, 0.0
        self.ura = QTimer(self, interval=12, timerType=Qt.PreciseTimer)
        self.ura.timeout.connect(self._poglej)
        QGuiApplication.clipboard().dataChanged.connect(self._kopirano)

    def _kopirano(self):
        if self.vklopljeno and not self.ura.isActive() and time.monotonic() > self.mirno_do and not QApplication.activeWindow():
            self.konec, self.spuscena = time.monotonic() + self.CAS, False
            self.ura.start()

    def _poglej(self):
        ctrl, c = self.tipki()
        if not ctrl or time.monotonic() > self.konec:
            return self.ura.stop()
        if not c:
            self.spuscena = True
        elif self.spuscena:
            self.ura.stop()
            self.mirno_do = time.monotonic() + 1
            QTimer.singleShot(200, self._preberi)       # da program konča kopiranje

    def _preberi(self):
        if besedilo := QGuiApplication.clipboard().text().strip():
            self.besedilo.emit(besedilo)


def v_ospredje(okno: QWidget):
    """Windows programu v ozadju ne dovoli prevzeti tipkovnice, okno pa vseeno lahko postavi pred druga."""
    okno.setWindowState(okno.windowState() & ~Qt.WindowMinimized)
    okno.show()
    if NA_VOLJO and QGuiApplication.platformName() == "windows":
        from ctypes import windll, wintypes
        postavi = windll.user32.SetWindowPos
        postavi.argtypes = [wintypes.HWND, wintypes.HWND, *[wintypes.INT] * 4, wintypes.UINT]
        for vrh in (-1, -2):                            # HWND_TOPMOST in takoj nazaj HWND_NOTOPMOST
            postavi(int(okno.winId()), vrh, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0040)       # SWP_NOSIZE | SWP_NOMOVE | SWP_SHOWWINDOW
    okno.raise_()
    okno.activateWindow()
