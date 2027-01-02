"""Videz programa: barve, slog, ikone in slovenska besedila sistemskih gumbov."""
from __future__ import annotations

import sys

from PySide6.QtCore import QByteArray, QPoint, QRectF, Qt, QTranslator
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPalette, QPen, QPixmap
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import QApplication

from . import IME
from .shramba import mapa_podatkov

SLOG = """
* {{ font-size: 14px; }}
QMainWindow, QDialog, QScrollArea, #platno {{ background: {ozadje}; border: none; }}
QLabel {{ color: {crke}; background: transparent; }}
#naslov {{ font-size: 23px; font-weight: 700; }}
#odsek {{ font-size: 16px; font-weight: 600; }}
#krepko {{ font-weight: 600; }}
#tiho {{ color: {tiho}; }}
#drobno {{ color: {tiho}; font-size: 12px; }}
#napaka {{ color: {napaka}; }}
#uspeh {{ color: {poudarek}; font-weight: 600; }}
#opozorilo {{ color: {opozorilo}; font-weight: 600; }}
#nalepka {{ color: {opozorilo}; background: {opozorilo_ozadje}; border-radius: 9px; padding: 2px 10px; font-size: 12px; font-weight: 600; }}
#znacka {{ color: {poudarek}; background: {izbrano}; border-radius: 9px; padding: 2px 10px; font-size: 12px; font-weight: 600; }}
#znacka_tiha {{ color: {tiho}; background: {rob_svetel}; border-radius: 9px; padding: 2px 10px; font-size: 12px; font-weight: 600; }}
#korak {{ color: {poudarek}; background: {kartica}; border-radius: 12px; font-size: 12px; font-weight: 700; }}

#krmilo {{ background: {kartica}; border: none; border-right: 1px solid {rob}; }}
#okvir {{ background: {kartica}; border: 1px solid {rob}; border-radius: 12px; }}
#odlaganje {{ background: {kartica}; border: 2px dashed {drsnik}; border-radius: 14px; }}
#odlaganje[nad="true"] {{ border-color: {poudarek}; background: {izbrano}; }}
#izbira {{ background: {kartica}; border: 1px solid {rob}; border-radius: 12px; }}
#izbira:hover {{ border-color: {poudarek}; }}
#izbira[izbrana="true"] {{ background: {izbrano}; border: 2px solid {poudarek}; }}
#izbira[izbrana="true"] #tiho {{ color: {crke}; }}
#izbira[izbrana="true"] #znacka_tiha {{ background: {kartica}; }}
#izbira[izbrana="true"] #znacka {{ color: {na_poudarku}; background: {poudarek}; }}

QPushButton {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; border-radius: 9px; padding: 8px 14px; }}
QPushButton:hover {{ border-color: {poudarek}; }}
QPushButton:pressed {{ background: {izbrano}; }}
QPushButton:focus {{ border: 2px solid {poudarek}; padding: 7px 13px; }}
QPushButton:disabled {{ color: {tiho}; background: transparent; }}
#glavni {{ background: {poudarek}; color: {na_poudarku}; border-color: {poudarek}; font-weight: 600; padding: 10px 22px; }}
#glavni:hover, #glavni:pressed {{ background: {poudarek_temnejsi}; border-color: {poudarek_temnejsi}; }}
#glavni:focus {{ border: 2px solid {crke}; padding: 9px 21px; }}
#glavni:disabled {{ background: {rob}; border-color: {rob}; color: {tiho}; }}
#drugi {{ color: {poudarek}; border-color: {poudarek}; font-weight: 600; }}
#drugi:disabled {{ color: {tiho}; border-color: {rob}; }}
#povezava {{ border: none; background: transparent; color: {poudarek}; padding: 4px 6px; }}
#povezava:hover {{ background: {izbrano}; }}
#povezava:focus {{ border: 1px solid {poudarek}; padding: 3px 5px; }}
#krmilni {{ background: transparent; border: none; border-radius: 9px; padding: 11px 12px 11px 44px; text-align: left; color: {tiho}; }}
#krmilni:hover {{ background: {rob_svetel}; color: {crke}; }}
#krmilni:focus {{ border: 2px solid {poudarek}; padding: 9px 10px 9px 42px; }}
#krmilni:checked {{ background: {izbrano}; color: {poudarek}; font-weight: 600; }}
#stanje {{ background: {ozadje}; border: 1px solid {rob}; border-radius: 10px; }}
#stanje:hover, #stanje:focus {{ border: 1px solid {poudarek}; }}

QCheckBox {{ spacing: 10px; padding: 3px 0; }}
QCheckBox::indicator {{ width: 36px; height: 20px; image: url("{stikalo_ne}"); }}
QCheckBox::indicator:checked {{ image: url("{stikalo_da}"); }}
QCheckBox::indicator:disabled {{ image: url("{stikalo_ne_tiho}"); }}
QCheckBox::indicator:checked:disabled {{ image: url("{stikalo_da_tiho}"); }}
QCheckBox:focus {{ color: {poudarek}; }}
QCheckBox:disabled {{ color: {tiho}; }}
QRadioButton {{ spacing: 9px; padding: 1px 0; font-weight: 600; background: transparent; color: {crke}; }}
QRadioButton::indicator {{ width: 14px; height: 14px; border: 1px solid {tiho}; border-radius: 8px; background: {polje}; margin: 1px; }}
QRadioButton::indicator:focus {{ border: 2px solid {poudarek}; margin: 0; }}
QRadioButton::indicator:checked {{ width: 6px; height: 6px; border: 5px solid {poudarek}; }}

QLineEdit, QPlainTextEdit, QTextEdit, QTableView {{ background: {polje}; color: {crke}; border: 1px solid {rob}; border-radius: 9px; padding: 7px 9px; selection-background-color: {poudarek}; selection-color: {na_poudarku}; }}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QTableView:focus {{ border: 1px solid {poudarek}; }}
#brez_roba, #brez_roba:focus {{ border: none; background: transparent; padding: 0; }}
QComboBox {{ background: {polje}; color: {crke}; border: 1px solid {rob}; border-radius: 9px; padding: 8px 11px; }}
QComboBox:hover, QComboBox:focus {{ border-color: {poudarek}; }}
QComboBox:disabled {{ color: {tiho}; }}
QComboBox QLineEdit {{ border: none; padding: 0; background: transparent; }}
QComboBox::drop-down {{ border: none; width: 30px; }}
QComboBox::down-arrow {{ image: url("{puscica}"); width: 12px; height: 12px; }}
QComboBox QAbstractItemView {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; selection-background-color: {izbrano}; selection-color: {crke}; outline: none; }}
QComboBox QAbstractItemView::item {{ min-height: 32px; padding: 0 8px; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {drsnik}; border-radius: 4px; min-height: 36px; margin: 2px; }}
QScrollBar::handle:vertical:hover {{ background: {tiho}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; height: 0; }}
QMenu {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; padding: 4px; }}
QMenu::item {{ padding: 8px 24px 8px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: {izbrano}; }}
QMenu::item:disabled {{ color: {tiho}; }}
QPushButton::menu-indicator {{ width: 0; }}
QSplitter::handle {{ background: {ozadje}; }}
QTableView {{ padding: 0; gridline-color: {rob_svetel}; selection-background-color: {izbrano}; selection-color: {crke}; outline: none; }}
QTableView::item {{ padding: 0 10px; }}
QTableView QLineEdit {{ border-radius: 0; padding: 0 4px; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section:first {{ border-top-left-radius: 8px; }}
QHeaderView::section:last {{ border-top-right-radius: 8px; }}
QHeaderView::section {{ background: {kartica}; color: {tiho}; border: none; border-bottom: 1px solid {rob}; padding: 9px 10px; font-weight: 600; }}
QProgressBar {{ background: {rob_svetel}; border: none; border-radius: 4px; max-height: 8px; min-height: 8px; }}
QProgressBar::chunk {{ background: {poudarek}; border-radius: 4px; }}
QToolTip {{ background: {kartica}; color: {crke}; border: 1px solid {rob}; padding: 5px; }}
"""
SVETLO = dict(ozadje="#f5f7f8", kartica="#ffffff", polje="#ffffff", crke="#17212b", tiho="#57636f", rob="#dbe1e6", rob_svetel="#eaeef1",
              poudarek="#0b6e63", poudarek_temnejsi="#095a51", na_poudarku="#ffffff", napaka="#b3261e", opozorilo="#8a5300", opozorilo_ozadje="#fdf0d9",
              izbrano="#e2f1ee", drsnik="#b9c3cc", pdf="#c2362b", word="#2461b8", powerpoint="#c05516", epub="#6a45b0", txt="#57636f")
TEMNO = dict(ozadje="#14181b", kartica="#1d2226", polje="#171b1f", crke="#e8ecef", tiho="#a1adb8", rob="#343c43", rob_svetel="#2a3137",
             poudarek="#4cc2b0", poudarek_temnejsi="#6ad1c1", na_poudarku="#08231f", napaka="#ff9d94", opozorilo="#f0b95a", opozorilo_ozadje="#3a2f1b",
             izbrano="#1d3a36", drsnik="#4a545d", pdf="#f2877e", word="#82b1f5", powerpoint="#f2a06b", epub="#b99cf0", txt="#a1adb8")
BARVE = dict(SVETLO)                # barve, ki veljajo zdaj; gradniki, ki rišejo sami, jih berejo ob vsakem izrisu

# Ikone 24 × 24, narisane s črtami v barvi besedila.
IKONE = {
    "dokumenti": '<path d="M6 3h8l4 4v14H6z"/><path d="M14 3v4h4M9 12h6M9 16h6"/>',
    "besedilo": '<path d="M4 5h16M4 10h16M4 15h10M4 20h7"/>',
    "izrazi": '<path d="M5 4.5A1.5 1.5 0 0 1 6.5 3H19v15H6.5A1.5 1.5 0 0 0 5 19.5z"/><path d="M5 19.5A1.5 1.5 0 0 0 6.5 21H19v-3M9 7.5h6M9 11h4"/>',
    "nastavitve": '<path d="M4 7h9M17 7h3M4 17h3M11 17h9"/><circle cx="15" cy="7" r="2"/><circle cx="9" cy="17" r="2"/>',
    "odlozi": '<path d="M12 15V4M8 8l4-4 4 4"/><path d="M4 14v5a1.5 1.5 0 0 0 1.5 1.5h13A1.5 1.5 0 0 0 20 19v-5"/>',
    "povezava": '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
    "kljuc": '<circle cx="8" cy="15" r="4"/><path d="M11 12l8-8M16 7l3 3"/>',
    "darilo": '<path d="M4 9h16v4H4zM6 13v7h12v-7M12 9v11"/><path d="M12 9c-4 0-5-2-4.5-3.5S11 4.5 12 9c1-4.5 4-5 4.5-3.5S16 9 12 9z"/>',
    "kakovost": '<path d="M12 3l2.6 5.6 6 .7-4.4 4.2 1.1 6L12 16.6 6.7 19.5l1.1-6L3.4 9.3l6-.7z"/>',
    "mapa": '<path d="M3 6.5A1.5 1.5 0 0 1 4.5 5H9l2 2.5h8.5A1.5 1.5 0 0 1 21 9v9a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18z"/>',
    "zasebnost": '<path d="M12 3l7 3v5c0 5-3 8-7 10-4-2-7-5-7-10V6z"/><path d="M9 12l2 2 4-4"/>',
    "navodila": '<path d="M4 20l1-4L16 5l3 3L8 19z"/><path d="M14 7l3 3"/>',
    "iskanje": '<circle cx="11" cy="11" r="6"/><path d="M15.5 15.5L20 20"/>',
    "zapri": '<path d="M7 7l10 10M17 7L7 17"/>',
}


def narisi(p: QPainter, ikona: str, kje: QRectF, barva: str, debelina=1.7):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{barva}" stroke-width="{debelina}" '
           f'stroke-linecap="round" stroke-linejoin="round">{IKONE[ikona]}</svg>')
    QSvgRenderer(QByteArray(svg.encode())).render(p, kje)


def ikona_crta(ime: str, barva: str, velikost=18) -> QIcon:
    slika = QPixmap(velikost * 3, velikost * 3)
    slika.fill(Qt.transparent)
    p = QPainter(slika)
    p.setRenderHint(QPainter.Antialiasing)
    narisi(p, ime, QRectF(slika.rect()), barva)
    p.end()
    return QIcon(slika)


def narisi_znak(p: QPainter, r: QRectF):
    """Znak programa."""
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#0b6e63"))
    p.drawRoundedRect(r, r.width() * 0.22, r.width() * 0.22)
    p.setPen(QColor("#ffffff"))
    pisava = QFont()
    pisava.setPixelSize(round(r.width() * 0.7))
    pisava.setBold(True)
    p.setFont(pisava)
    p.drawText(r, Qt.AlignCenter, "Š")


def ikona() -> QIcon:
    slika = QPixmap(256, 256)
    slika.fill(Qt.transparent)
    p = QPainter(slika)
    narisi_znak(p, QRectF(8, 8, 240, 240))
    p.end()
    return QIcon(slika)


def nastavi_barve(app, b):
    """Nekatere dele riše slog Fusion po paleti, ostalo SLOG, ikone in oznake pa gradniki sami po BARVE."""
    BARVE.update(b)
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

    def shrani(ime, sirina, visina, risi):
        slika = QPixmap(sirina, visina)
        slika.fill(Qt.transparent)
        p = QPainter(slika)
        p.setRenderHint(QPainter.Antialiasing)
        risi(p)
        p.end()
        pot = mapa_podatkov() / f"{ime}.png"
        slika.save(str(pot))
        slike[ime] = pot.as_posix()

    def puscica(p):
        p.setPen(QPen(QColor(b["tiho"]), 6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        p.drawPolyline([QPoint(8, 17), QPoint(24, 33), QPoint(40, 17)])

    def stikalo(vklopljeno, podlaga, krog):
        def risi(p):
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(b[podlaga]))
            p.drawRoundedRect(0, 0, 108, 60, 30, 30)
            p.setBrush(QColor(b[krog]))
            p.drawEllipse(54 if vklopljeno else 7, 7, 46, 46)
        return risi
    shrani("puscica", 48, 48, puscica)
    for ime, *kako in (("stikalo_da", True, "poudarek", "na_poudarku"), ("stikalo_ne", False, "drsnik", "kartica"),
                       ("stikalo_da_tiho", True, "drsnik", "rob_svetel"), ("stikalo_ne_tiho", False, "rob", "rob_svetel")):
        shrani(ime, 108, 60, stikalo(*kako))
    app.setStyleSheet(SLOG.format(**b, **slike))


class Slovenscina(QTranslator):
    """Gumbi pogovornih oken in meni z desnim klikom; knjižnica Qt slovenskega prevoda zanje nima."""
    BESEDE = {"OK": "V redu", "&OK": "V redu", "&Yes": "&Da", "Yes": "Da", "&No": "&Ne", "No": "Ne", "Cancel": "Prekliči", "&Cancel": "&Prekliči", "Close": "Zapri",
              "&Close": "&Zapri", "Save": "Shrani", "&Save": "&Shrani", "Discard": "Zavrzi", "&Undo": "&Razveljavi", "&Redo": "&Uveljavi", "Cu&t": "&Izreži",
              "&Copy": "&Kopiraj", "Copy": "Kopiraj", "&Paste": "&Prilepi", "Delete": "Izbriši", "Select All": "Izberi vse", "Copy &Link Location": "Kopiraj &povezavo"}

    def translate(self, _okolje, besedilo, _razlocitev=None, _n=-1):
        return self.BESEDE.get(besedilo, "")

    def isEmpty(self):
        return False


def pripravi_aplikacijo() -> QApplication:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName(IME)
    app.setStyle("Fusion")
    app.setWindowIcon(ikona())
    if not hasattr(app, "slovenscina"):
        app.slovenscina = Slovenscina(app)
        app.installTranslator(app.slovenscina)

    def obarvaj(*_):
        temno = app.styleHints().colorScheme() == Qt.ColorScheme.Dark
        nastavi_barve(app, TEMNO if temno else SVETLO)
    app.styleHints().colorSchemeChanged.connect(obarvaj)
    obarvaj()
    return app
