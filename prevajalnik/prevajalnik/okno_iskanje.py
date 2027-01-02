"""Iskanje po vseh prevodih: kako je bil izraz že preveden."""
from __future__ import annotations

import html
import re

from PySide6.QtCore import QEvent, QTimer, Signal
from PySide6.QtWidgets import QDialog, QLineEdit, QTextBrowser, QVBoxLayout

from .delavci import Opravilo
from .gradniki import kdaj, napis, velikost_okna
from .iskanje import NAJVEC, Zadetek, poisci, vzorca
from .videz import BARVE

NAJDALJE = 420          # znakov; iz precej daljšega odstavka pokaže samo okolico najdene besede


def izsek(besedilo: str, vzorec: str, delez: float = 0.0) -> str:
    """HTML z obarvanimi zadetki. Kjer zadetka ni, pokaže enako oddaljen del odstavka kot na drugi strani."""
    najdeno = re.search(vzorec, besedilo, re.I)
    sredina = najdeno.start() if najdeno else int(delez * len(besedilo))
    cel = len(besedilo) <= 1.4 * NAJDALJE
    a = 0 if cel else max(0, min(sredina - NAJDALJE // 2, len(besedilo) - NAJDALJE))
    if a:
        a = besedilo.find(" ", a) + 1 or a
    b = len(besedilo) if cel else max(a + 1, besedilo.rfind(" ", a, a + NAJDALJE))
    deli, konec = ["… " if a else ""], a
    for m in re.finditer(vzorec, besedilo, re.I):
        if m.end() > m.start() >= a and m.end() <= b:
            deli += [html.escape(besedilo[konec:m.start()]), f'<span style="background:{BARVE["oznaceno"]}">{html.escape(m[0])}</span>']
            konec = m.end()
    return "".join([*deli, html.escape(besedilo[konec:b]), " …" if b < len(besedilo) else ""])


class IskanjeOkno(QDialog):
    odpri = Signal(str, int)            # delo in vrstica

    def __init__(self, stars, spomin):
        super().__init__(stars)
        self.setWindowTitle("Išči v prevodih")
        self.spomin, self.opravilo, self.zadetki, self.izraz, self._caka = spomin, None, [], "", None
        velikost_okna(self, 860, 640, najmanj=(520, 360))
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 20)
        v.setSpacing(10)
        v.addWidget(napis("Kako je bilo že prevedeno", "naslov"))
        v.addWidget(napis("Vpiši angleški ali slovenski izraz. Slovenskega najde v vseh sklonih.", "tiho"))
        self.polje = QLineEdit()
        self.polje.setPlaceholderText("Na primer: coping strategy ali odpornost")
        self.polje.setClearButtonEnabled(True)
        self.polje.setAccessibleName("Iskani izraz")
        v.addWidget(self.polje)
        self.stanje = napis("", "tiho")
        v.addWidget(self.stanje)
        self.izpis = QTextBrowser()
        self.izpis.setOpenLinks(False)
        self.izpis.setAccessibleName("Zadetki")
        self.izpis.anchorClicked.connect(self._klik)
        v.addWidget(self.izpis, 1)
        self.ura = QTimer(self, singleShot=True, interval=250)
        self.ura.timeout.connect(self._isci)
        self.polje.textChanged.connect(lambda _: self.ura.start())
        self._pokazi("")

    def changeEvent(self, e):
        super().changeEvent(e)
        if e.type() == QEvent.PaletteChange and getattr(self, "zadetki", None):       # barve so zapisane v izpisu
            kje = self.izpis.verticalScrollBar().value()
            self._pokazi(self.izraz)
            self.izpis.verticalScrollBar().setValue(kje)

    def isci(self, izraz: str):
        self.show()
        self.raise_()
        self.activateWindow()
        self.polje.setFocus()
        if izraz:
            self.polje.setText(izraz)
        self.polje.selectAll()

    def _isci(self):
        izraz = self.polje.text().strip()
        if self.opravilo:                   # prejšnje iskanje prekine in začne novo, ko se konča
            self._caka = izraz
            return self.opravilo.preklic.set()
        self.opravilo = Opravilo(lambda preklic: (izraz, poisci(self.spomin, izraz, preklic)), self)
        self.opravilo.uspeh.connect(self._najdeno)
        self.opravilo.neuspeh.connect(self._ni_uspelo)
        self.opravilo.start()

    def _ni_uspelo(self, napaka):
        self._najdeno(("", []), napaka)

    def _najdeno(self, izid, napaka=""):
        self.opravilo.wait()
        self.opravilo.deleteLater()
        self.opravilo = None
        if self._caka is not None:
            self._caka = None
            return self._isci()
        self.izraz, self.zadetki = izid
        self._pokazi(self.izraz, napaka)

    def _pokazi(self, izraz: str, napaka=""):
        if napaka or not izraz:
            self.stanje.setText(napaka)
            return self.izpis.clear()
        n = len(self.zadetki)
        self.stanje.setText(f"Ni zadetkov za »{izraz}«." if not n else f"Prikazanih je zadnjih {NAJVEC} zadetkov." if n >= NAJVEC else f"Zadetkov: {n}")
        v_en, v_sl = vzorca(izraz)
        self.izpis.setHtml("".join(self._vrstica(i, z, v_en, v_sl) for i, z in enumerate(self.zadetki)))

    @staticmethod
    def _vrstica(i: int, z: Zadetek, v_en: str, v_sl: str) -> str:
        m = re.search(v_en, z.en, re.I)
        delez_en = m.start() / len(z.en) if m else 0
        m = re.search(v_sl, z.sl, re.I)
        delez_sl = m.start() / len(z.sl) if m else delez_en
        kje = html.escape(z.ime)
        if z.id_dela:
            kje = f'<a href="{i}" style="color:{BARVE["poudarek"]}; text-decoration:none">{kje}</a>'
        return (f'<p style="margin:10px 0 3px 0; color:{BARVE["tiho"]}; font-size:12px">{kje} · {kdaj(z.dan)}</p>'
                f'<table width="100%" cellspacing="0" cellpadding="0"><tr><td width="50%" style="padding-right:14px">{izsek(z.en, v_en, delez_sl)}</td>'
                f'<td width="50%" style="padding-left:4px">{izsek(z.sl, v_sl, delez_en)}</td></tr></table><hr style="background-color:{BARVE["rob"]}">')

    def _klik(self, naslov):
        z = self.zadetki[int(naslov.toString())]
        self.odpri.emit(z.id_dela, z.vrstica)

    def zapri(self):
        self.ura.stop()
        if self.opravilo:
            self.opravilo.preklic.set()
            self.opravilo.wait(15000)
        self.close()
