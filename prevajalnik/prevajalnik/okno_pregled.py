"""Okno za pregled: izvirnik in prevod po odstavkih, popravki, novi izrazi in vpis v dokument."""
from __future__ import annotations

import re
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QAbstractListModel, QModelIndex, QRectF, QSize, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QKeySequence, QPainter, QShortcut, QTextCharFormat, QTextCursor, QTextFormat, QTextLayout
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QHBoxLayout, QInputDialog, QLineEdit, QListView,
    QMainWindow, QMessageBox, QSplitter, QStackedWidget, QStyle, QStyledItemDelegate, QVBoxLayout, QWidget,
)

from .delavci import Opravilo
from .delo import PREGLED, Delo
from .formati import OBA_JEZIKA, PREGLED_V_WORDU, PRIMERJAVA, ZAKLEP, NapakaDatoteke, prosta_pot
from .formati.dvojno import dvojni_pdf
from .gradniki import (
    PRAZNA, Dvojica, Ikona, IkonaDatoteke, IkonskiGumb, Namig, Opomba, PoljeBesedila, Segmenti, Skrajsano, crta, dodaj_meni, gumb, nastavi_napis, napis, oba_pdf, odpri_pot, velikost_okna,
)
from .okno_moznosti import DrugeMoznosti
from .pregled_word import izvozi, uvozi
from .prevod import druge_moznosti, preveri_pomen, prevedi_znova
from .segment import ZNAK, brez_oznak, razcleni, za_branje
from .shramba import izrazi_v_besedilu
from .videz import BARVE

SKLAD = QTextFormat.Property.UserProperty + 1   # v katerih oznakah <gN> je besedilo, npr. "1,2"


class UrejevalnikPrevoda(PoljeBesedila):
    """Uporabnik vidi navadno besedilo: oblikovani deli so podčrtani, namesto slik in opomb je ◆. Oznake se ohranijo v ozadju."""

    def __init__(self):
        super().__init__(ime="branje")
        self.setAccessibleName("Prevod odstavka")

    def nastavi(self, besedilo: str):
        self.clear()
        kazalec = self.textCursor()
        barva = self.palette().link().color()

        def oblika(sklad, prazna=None):
            f = QTextCharFormat()
            if sklad:
                f.setProperty(SKLAD, ",".join(map(str, sklad)))
                f.setUnderlineStyle(QTextCharFormat.UnderlineStyle.DotLine)
                f.setUnderlineColor(barva)
            if prazna is not None:
                f.setProperty(PRAZNA, prazna)
                f.setForeground(barva)
                f.setToolTip("Slika, opomba ali enačba iz dokumenta")
            return f

        def vstavi(vozli, sklad):
            for v in vozli:
                if isinstance(v, str):
                    kazalec.insertText(v.replace("\n", " "), oblika(sklad))
                elif v[0] == "x":
                    kazalec.insertText(ZNAK, oblika(sklad, v[1]))
                else:
                    vstavi(v[2], [*sklad, v[1]])
        try:
            vstavi(razcleni(besedilo), [])
        except ValueError:
            kazalec.insertText(brez_oznak(besedilo))
        self.document().clearUndoRedoStacks()
        self.moveCursor(QTextCursor.MoveOperation.Start)

    def besedilo(self) -> str:
        deli, odprti = [], []

        def preklopi(sklad):
            skupno = 0
            while skupno < min(len(odprti), len(sklad)) and odprti[skupno] == sklad[skupno]:
                skupno += 1
            deli.extend(f"</g{n}>" for n in reversed(odprti[skupno:]))
            deli.extend(f"<g{n}>" for n in sklad[skupno:])
            odprti[:] = sklad
        blok = self.document().begin()
        while blok.isValid():
            if blok != self.document().begin():
                deli.append(" ")
            i = blok.begin()
            while not i.atEnd():
                f = i.fragment()
                oblika = f.charFormat()
                preklopi([n for n in (oblika.property(SKLAD) or "").split(",") if n])
                prazna = oblika.property(PRAZNA)
                for kos in re.split(f"({ZNAK})", f.text()):
                    deli.append(f"<x{prazna}/>" if kos == ZNAK and prazna is not None else kos)
                i += 1
            blok = blok.next()
        preklopi([])
        return "".join(deli).replace("\u2028", " ").strip()

    def insertFromMimeData(self, vir):
        self.textCursor().insertText(" ".join(vir.text().split("\n")))

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key_Return, Qt.Key_Enter) and not e.modifiers() & Qt.ControlModifier:
            return                              # odstavek mora ostati en odstavek
        super().keyPressEvent(e)


VRSTE_ODSTAVKOV = {"paragraph": "Odstavek", "heading": "Naslov", "title": "Naslov", "table cell": "Tabela", "label or table cell": "Tabela ali oznaka", "list item": "Seznam",
                   "footnote": "Opomba", "comment": "Komentar", "chart label": "Grafikon", "caption": "Podnapis"}


def kje(v) -> str:
    """Stran, prosojnica ali del dokumenta; za navadno besedilo v Wordu pa, kakšen odstavek je."""
    return v.mesto if v.mesto not in ("", "Besedilo") else VRSTE_ODSTAVKOV.get(v.vrsta, "Odstavek")


def omenjeno(opozorila: list[str]) -> tuple[list[str], list[str]]:
    """Kaj v izvirniku in kaj v prevodu omenjajo opombe, da se v besedilu lahko obarva. Vrne regularne izraze."""
    en, sl = [], []
    for o in opozorila:
        if o.startswith(PREGLED):
            o = o.split(" Predlog: ")[0]
            en += re.findall(r'"([^"]+)"', o)
            sl += re.findall("»([^«]+)«", o)
        elif m := re.match(r"Preveri številke: (.+)\.$", o):
            en += m[1].split(", ")
        elif m := re.match(r"(?:Podvojena beseda|Decimalna pika namesto vejice): (.+)\.$", o):
            sl += m[1].split(", ")
        elif m := re.match(r"Preveri navedbo vira: v prevodu ni (.+)\.$", o):
            en += m[1].split(", ")
        elif m := re.match(r"(?:Preveri izraz: za|Izraz s seznama ni uporabljen:) (.+?) (?:je v stroki|→)", o):
            en.append(m[1])
    return tuple([_vzorec(n.strip(" .,;")) for n in nizi if n.strip(" .,;")] for nizi in (en, sl))


def _vzorec(niz: str) -> str:
    """Navedene besede v istem vrstnem redu, tudi če so med njimi v povedi še do tri druge (»so se razlikovali«: so se med seboj razlikovali)."""
    besede = r"[^\w.!?]+(?:\w+[^\w.!?]+){0,3}?".join(map(re.escape, niz.split()))
    return rf"(?<!\w){besede}" + (r"(?!\w|[.,]\d)" if niz[-1].isdigit() else "")


class Model(QAbstractListModel):
    def __init__(self, delo: Delo):
        super().__init__()
        self.delo = delo

    def rowCount(self, _=QModelIndex()):
        return len(self.delo.vrstice)

    def data(self, i, vloga=Qt.DisplayRole):
        v = self.delo.vrstice[i.row()]
        if vloga in (Qt.DisplayRole, Qt.AccessibleTextRole):
            return brez_oznak(v.prevod or "–").replace("\n", " ")
        if vloga == Qt.UserRole:
            return v
        if vloga == Qt.ToolTipRole and v.opozorila:
            return "\n".join(dict.fromkeys(v.opozorila))

    def osvezi(self, vrstice):
        for v in vrstice:
            self.dataChanged.emit(self.index(v), self.index(v))


class Predogled(QStyledItemDelegate):
    """Odstavek na seznamu: kje je, ali ga je treba preveriti, in začetek prevoda v dveh vrsticah."""
    VISINA = 82

    def sizeHint(self, *_):
        return QSize(100, self.VISINA)

    def paint(self, p, izgled, i):
        v, r = i.data(Qt.UserRole), QRectF(izgled.rect)
        p.save()
        p.setRenderHint(QPainter.Antialiasing)
        if izgled.state & QStyle.State_Selected:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(BARVE["krmilo_izbrano"]))
            p.drawRoundedRect(r.adjusted(8, 1, -8, -1), 9, 9)
        else:
            p.setPen(QColor(BARVE["rob_svetel"]))
            p.drawLine(r.left() + 18, r.bottom(), r.right() - 18, r.bottom())
        r = r.adjusted(18, 9, -18, -8)
        pisava = QFont(izgled.font)
        pisava.setPixelSize(12)
        oznaka, barva = ("za preverjanje", "opozorilo") if v.opozorila else ("popravljeno", "poudarek") if v.popravljeno else ("", "tiho")
        vrstica = QRectF(r.left(), r.top(), r.width(), 17)
        p.setFont(pisava)
        p.setPen(QColor(BARVE["tiho"]))
        p.drawText(vrstica, Qt.AlignLeft | Qt.AlignVCenter, kje(v))
        pisava.setBold(True)
        p.setFont(pisava)
        p.setPen(QColor(BARVE[barva]))
        p.drawText(vrstica, Qt.AlignRight | Qt.AlignVCenter, oznaka)
        pisava.setPixelSize(14)
        pisava.setBold(v.vrsta in ("heading", "title"))
        p.setFont(pisava)
        p.setPen(QColor(BARVE["crke"]))
        besedilo, mere = i.data()[:300], QFontMetricsF(pisava)
        prelom = QTextLayout(besedilo, pisava)
        prelom.beginLayout()
        prva = prelom.createLine()
        prva.setLineWidth(r.width())
        prelom.endLayout()
        for n, del_ in enumerate((besedilo[:prva.textLength()], mere.elidedText(besedilo[prva.textLength():].strip(), Qt.ElideRight, r.width()))):
            p.drawText(QRectF(r.left(), r.top() + 20 + n * 20, r.width(), 20), Qt.AlignLeft | Qt.AlignVCenter, del_)
        p.restore()


class Filter(QSortFilterProxyModel):
    def __init__(self, model):
        super().__init__()
        self.setSourceModel(model)
        self.setDynamicSortFilter(False)        # pregledan odstavek ostane na seznamu, dokler ne zamenjaš filtra
        self.katere, self.iskano = "vse", ""

    def nastavi(self, katere, iskano):
        self.beginFilterChange()
        self.katere, self.iskano = katere, iskano.lower()
        self.endFilterChange()

    def filterAcceptsRow(self, n, _):
        v = self.sourceModel().delo.vrstice[n]
        if v.vir:
            return False
        if self.katere == "oznacene" and not v.opozorila or self.katere == "popravljene" and not v.popravljeno:
            return False
        return not self.iskano or self.iskano in brez_oznak(v.izvirnik).lower() or self.iskano in brez_oznak(v.prevod or "").lower()


class NovIzraz(QDialog):
    def __init__(self, stars, en, sl, prestej=None):
        """prestej(en) vrne odstavke v dokumentu, v katerih je izraz; brez dokumenta se izraz samo shrani."""
        super().__init__(stars)
        self.setWindowTitle("Drugačen izraz")
        self.setMinimumWidth(460)
        v = QVBoxLayout(self)
        v.setContentsMargins(20, 18, 20, 18)
        v.setSpacing(10)
        v.addWidget(napis("Izraz se shrani v tvoj slovarček in velja tudi za naslednje prevode.", "tiho"))
        obrazec = QFormLayout()
        obrazec.setHorizontalSpacing(12)
        self.en, self.sl = QLineEdit(en), QLineEdit(sl)
        self.en.setPlaceholderText("v osnovni obliki, npr. coping strategy")
        self.sl.setPlaceholderText("v osnovni obliki, npr. strategija spoprijemanja")
        obrazec.addRow("Angleško", self.en)
        obrazec.addRow("Slovensko", self.sl)
        v.addLayout(obrazec)
        self.popravi = QCheckBox()
        self.popravi.setChecked(True)
        self.popravi.setVisible(bool(prestej))
        v.addWidget(self.popravi)
        gumbi = QDialogButtonBox()
        self.shrani = gumbi.addButton("Shrani izraz", QDialogButtonBox.AcceptRole)
        self.shrani.setObjectName("glavni")
        gumbi.addButton("Prekliči", QDialogButtonBox.RejectRole)
        gumbi.accepted.connect(self.accept)
        gumbi.rejected.connect(self.reject)
        v.addWidget(gumbi)
        self.prestej = prestej
        self.en.textChanged.connect(self._osvezi)
        self.sl.textChanged.connect(self._osvezi)
        self._osvezi()

    def _osvezi(self, *_):
        en, sl = self.izraz()
        n = len(self.prestej(en)) if en and self.prestej else 0
        self.popravi.setText(f"Popravi ga tudi v tem dokumentu (odstavkov: {n})")
        self.popravi.setEnabled(n > 0)
        self.shrani.setEnabled(bool(en and sl))

    def izraz(self):
        return self.en.text().strip(), self.sl.text().strip()


class PregledOkno(QMainWindow):
    """Popravki se sproti shranjujejo v programu, v dokument pa gredo z gumbom."""
    spremenjeno = Signal(object)                # Delo
    nov_izraz = Signal(str, str)
    isci = Signal(str)                          # poišči izraz v vseh prevodih
    zaprto = Signal(object)

    def __init__(self, delo: Delo, motor, spomin, stars=None):
        super().__init__(stars, Qt.Window)
        self.delo, self.motor, self.spomin = delo, motor, spomin
        self.opravilo, self.vrstica, self._prej, self._za_slovarcek = None, -1, None, None
        self.setWindowTitle(f"Pregled: {delo.pot.name}")
        platno = QWidget(objectName="platno")
        self.setCentralWidget(platno)
        v = QVBoxLayout(platno)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._glava())
        v.addWidget(crta())
        deljenje = QSplitter(Qt.Horizontal)
        deljenje.setHandleWidth(1)
        deljenje.addWidget(self._seznam())
        self.vsebina = QStackedWidget()
        self.vsebina.addWidget(self._odstavek())
        self.vsebina.addWidget(self._prazno())
        desno = QWidget(objectName="platno")
        d = QVBoxLayout(desno)
        d.setContentsMargins(0, 0, 0, 8)
        d.setSpacing(0)
        d.addWidget(self.vsebina, 1)
        d.addLayout(self._vrstica_stanja())
        deljenje.addWidget(desno)
        deljenje.setChildrenCollapsible(False)
        deljenje.setStretchFactor(1, 1)
        deljenje.setSizes([340, 840])
        v.addWidget(deljenje, 1)
        velikost_okna(self, 1180, 780, najmanj=(840, 440))
        for tipke, kaj in (("Alt+Up", lambda: self._premakni(-1)), ("Alt+Down", lambda: self._premakni(1)), ("Ctrl+Return", self._v_redu), ("Ctrl+F", self.iskanje.setFocus), ("Ctrl+Shift+F", self._isci_povsod)):
            QShortcut(QKeySequence(tipke), self).activated.connect(kaj)

        if delo.za_preverjanje:
            self.katere.setCurrentIndex(1)
        self._izberi_prvo()
        self._osvezi()
        self.prevod.setFocus()

    def _glava(self):
        glava = QFrame(objectName="platno")
        h = QHBoxLayout(glava)
        h.setContentsMargins(20, 12, 20, 12)
        h.setSpacing(12)
        h.addWidget(IkonaDatoteke(self.delo.pot))
        ime = QVBoxLayout()
        ime.setSpacing(1)
        ime.addStretch()
        ime.addWidget(Skrajsano(self.delo.pot.name, "odsek"))
        self.stanje = napis("", "tiho", False)
        ime.addWidget(self.stanje)
        ime.addStretch()
        h.addLayout(ime, 1)
        self.vec = dodaj_meni(IkonskiGumb("vec", "Več možnosti"), [
            ("Preveri pomen celega prevoda", self._preveri_pomen), ("Išči v vseh prevodih", self._isci_povsod), None,
            ("Shrani za pregled v Wordu", self._v_word), ("Uvozi popravke iz Worda", self._iz_worda), None,
            *([("Shrani PDF z obema jezikoma", self.shrani_dvojni_pdf)] if oba_pdf(self.delo.pot, self.delo.datoteke) else []), ("Shrani primerjavo kot spletno stran", self._primerjava), None,
            ("Odpri prevedeno datoteko", lambda: odpri_pot(self.delo.datoteke[0])), ("Odpri izvirnik", lambda: odpri_pot(self.delo.pot))])
        self.vpisi = gumb("Vpiši popravke v dokument", self._vpisi, "drugi")
        h.addWidget(self.vec)
        h.addWidget(self.vpisi)
        return glava

    def _seznam(self):
        stolpec = QFrame(objectName="stolpec")
        v = QVBoxLayout(stolpec)
        v.setContentsMargins(0, 12, 0, 0)
        v.setSpacing(10)
        self.iskanje = QLineEdit()
        self.iskanje.setMinimumWidth(266)       # stolpec je širši, če števila na preklopniku pod iskanjem potrebujejo več prostora
        self.iskanje.setPlaceholderText("Išči v izvirniku in prevodu")
        self.iskanje.setClearButtonEnabled(True)
        self.iskanje.textChanged.connect(self._filtriraj)
        self.katere = Segmenti(("Vsi", "vse"), ("Za preverjanje", "oznacene"), ("Popravljeni", "popravljene"))
        self.katere.setAccessibleName("Kateri odstavki")
        self.katere.currentIndexChanged.connect(self._filtriraj)
        for w in (self.iskanje, self.katere):
            h = QHBoxLayout()
            h.setContentsMargins(12, 0, 12, 0)
            h.addWidget(w)
            v.addLayout(h)
        self.model = Model(self.delo)
        self.filter = Filter(self.model)
        self.seznam = QListView(objectName="seznam")
        self.seznam.setModel(self.filter)
        self.seznam.setItemDelegate(Predogled(self.seznam))
        self.seznam.setUniformItemSizes(True)
        self.seznam.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.seznam.setAccessibleName("Odstavki")
        self.seznam.selectionModel().currentRowChanged.connect(self._izbrana)
        v.addWidget(self.seznam, 1)
        self.potrdi_vse = gumb("", self._potrdi_vse, namig="Vse označene odstavke na seznamu označi kot pregledane. Prevod ostane, kakršen je.")
        h = QHBoxLayout()
        h.setContentsMargins(12, 0, 12, 12)
        h.addWidget(self.potrdi_vse)
        v.addLayout(h)
        return stolpec

    def _odstavek(self):
        w = QWidget(objectName="platno")
        v = QVBoxLayout(w)
        v.setContentsMargins(20, 12, 20, 6)
        v.setSpacing(10)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(2)
        self.kje = napis("", "tiho", False)
        self.prejsnji = IkonskiGumb("gor", "Prejšnji odstavek (Alt + puščica gor)", lambda: self._premakni(-1))
        self.naslednji = IkonskiGumb("dol", "Naslednji odstavek (Alt + puščica dol)", lambda: self._premakni(1))
        vrsta.addWidget(self.kje, 1)
        vrsta.addWidget(self.prejsnji)
        vrsta.addWidget(self.naslednji)
        v.addLayout(vrsta)

        self.po_opombi = gumb("Popravi po opombi", self._po_opombi, namig="Claude odstavek prevede znova in upošteva opombo")
        self.opomba = Opomba(self.po_opombi)
        self.opozorilo = self.opomba.napis
        v.addWidget(self.opomba)

        self.izvirnik = PoljeBesedila(ime="branje")
        self.izvirnik.setReadOnly(True)
        self.izvirnik.setAccessibleName("Izvirnik odstavka")
        self.prevod = UrejevalnikPrevoda()
        self.moznosti = DrugeMoznosti(self.prevod, self._poisci_moznosti)
        self.moznosti.zamenjano.connect(self._zamenjano)
        self.moznosti.cena.connect(self._placano)
        stolpca = []
        for oznaka, namig, polje in (("Angleško", "", self.izvirnik), ("Slovensko", "popravi ali izberi besedo", self.prevod)):
            stolpec = QVBoxLayout()
            glava = QHBoxLayout()
            glava.addWidget(napis(oznaka, "krepko", False))
            glava.addWidget(Namig(namig), 1)
            stolpec.addLayout(glava)
            stolpec.addWidget(polje, 1)
            stolpca.append(stolpec)
        v.addWidget(Dvojica(*stolpca, meja=600), 1)
        self.legenda = napis(f"Podčrtano je v dokumentu oblikovano drugače (npr. ležeče). {ZNAK} je slika, opomba ali enačba.", "drobno")
        v.addWidget(self.legenda)
        vrsta = QHBoxLayout()
        vrsta.setSpacing(4)
        self.drugace = gumb("Prevedi drugače …", self._drugace, "povezava", "Claude odstavek prevede znova po tvoji želji")
        self.izraz = gumb("Drugačen izraz …", self._izraz, "povezava", "Izraz popravi v celem dokumentu in ga shrani v slovarček")
        self.v_redu = gumb("V redu, naslednji", self._v_redu, "glavni", "Ctrl + Enter")
        vrsta.addWidget(self.drugace)
        vrsta.addWidget(self.izraz)
        vrsta.addStretch()
        vrsta.addWidget(self.v_redu)
        v.addLayout(vrsta)
        return w

    def _vrstica_stanja(self):
        vrsta = QHBoxLayout()
        vrsta.setContentsMargins(22, 0, 16, 0)
        self.sporocilo = napis("", "tiho")
        self.sporocilo.setMinimumHeight(30)
        self.razveljavi = gumb("Razveljavi", self._razveljavi, "povezava")
        self.razveljavi.hide()
        self.vedno = gumb("Vedno tako", self._vedno_tako, "povezava", "Shrani izraz v slovarček, da bo vedno preveden tako")
        self.vedno.hide()
        self.prekini = gumb("Prekini", lambda: self.opravilo and self.opravilo.preklic.set(), "povezava")
        self.prekini.hide()
        vrsta.addWidget(self.sporocilo, 1)
        vrsta.addWidget(self.vedno)
        vrsta.addWidget(self.razveljavi)
        vrsta.addWidget(self.prekini)
        return vrsta

    def _prazno(self):
        """Ko na seznamu ni nobenega odstavka: vse je pregledano ali pa iskanje nima zadetkov."""
        w = QWidget(objectName="platno")
        v = QVBoxLayout(w)
        v.setSpacing(8)
        v.addStretch(2)
        v.addWidget(Ikona("kljukica", 44), 0, Qt.AlignCenter)
        self.prazno_naslov, self.prazno_opis = napis("", "odsek"), napis("", "tiho")
        for n in (self.prazno_naslov, self.prazno_opis):
            n.setAlignment(Qt.AlignCenter)
            v.addWidget(n)
        v.addSpacing(8)
        self.prazno_vpisi = gumb("Vpiši popravke v dokument", self._vpisi, "glavni")
        v.addWidget(self.prazno_vpisi, 0, Qt.AlignCenter)
        v.addStretch(3)
        return w

    # ---------- izbira in urejanje ----------

    def _izberi(self, n: int):
        self.seznam.setCurrentIndex(self.filter.index(n, 0))

    def _izberi_prvo(self):
        if self.filter.rowCount():
            self._izberi(0)
        else:
            self._prikazi(-1)

    def _filtriraj(self, *_):
        self._shrani_odstavek()
        self.filter.nastavi(self.katere.currentData(), self.iskanje.text().strip())
        if not self.seznam.currentIndex().isValid() or self.vrstica < 0:
            self._izberi_prvo()
        self._oznaci()
        self._osvezi()

    def _izbrana(self, nova, _=None):
        self._shrani_odstavek()
        self._prikazi(self.filter.mapToSource(nova).row() if nova.isValid() else -1)
        self._osvezi()

    def _prikazi(self, n):
        self.vrstica = n
        v = self.delo.vrstice[n] if n >= 0 else None
        self.izvirnik.setPlainText(brez_oznak(v.izvirnik) if v else "")
        self.prevod.nastavi(v.prevod or "" if v else "")
        self._prikazano = self.prevod.besedilo()
        self.opozorilo.setText("\n".join(dict.fromkeys(v.opozorila)).replace(" Predlog: ", "\nPredlog: ") if v else "")
        self.po_opombi.setVisible(bool(v and v.opombe))
        self.opomba.setVisible(bool(v and v.opozorila))
        self._pokazi_legendo()
        self._oznaci()

    def _pokazi_legendo(self):
        v = self.delo.vrstice[self.vrstica] if self.vrstica >= 0 else None
        self.legenda.setVisible(bool(v and brez_oznak(v.izvirnik) != v.izvirnik) and self.height() >= 560)     # v nizkem oknu ima prednost besedilo

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._pokazi_legendo()

    def _oznaci(self):
        """Obarva, kar omenja opomba, in iskano besedo."""
        if self.vrstica < 0:
            return
        iskano = [re.escape(i)] if (i := self.iskanje.text().strip()) else []
        en, sl = omenjeno(self.delo.vrstice[self.vrstica].opozorila)
        self.izvirnik.oznaci(en + iskano)
        self.prevod.oznaci(sl + iskano)

    def _shrani_odstavek(self):
        """Popravek se shrani, ko zapustiš odstavek."""
        if self.vrstica < 0 or self.opravilo:
            return
        novo = self.prevod.besedilo()
        if novo == self._prikazano or not brez_oznak(novo).strip():
            return
        self._prikazano = novo
        self._zapomni(self.delo.enake(self.vrstica))
        spremenjene = self.delo.popravi(self.vrstica, novo, self.spomin)
        self.model.osvezi(spremenjene)
        self._povej("Popravek je shranjen tudi drugje, kjer je enako besedilo." if len(spremenjene) > 1 else "Popravek je shranjen.")
        self.spremenjeno.emit(self.delo)

    def _premakni(self, za):
        nova = self.seznam.currentIndex().row() + za
        if 0 <= nova < self.filter.rowCount():
            return self._izberi(nova)
        self._shrani_odstavek()
        self._povej("To je prvi odstavek na seznamu." if za < 0 else "To je zadnji odstavek na seznamu.")
        self._osvezi()

    def _v_redu(self):
        if self.vrstica < 0 or self.opravilo:
            return
        self._povej("")
        self._shrani_odstavek()
        if self.delo.vrstice[self.vrstica].opozorila:
            self._zapomni(self.delo.enake(self.vrstica))
            self.model.osvezi(self.delo.potrdi([self.vrstica], self.spomin))
            self._prikazi(self.vrstica)
            self._povej("Označeno kot pregledano.")
            self.spremenjeno.emit(self.delo)
        if self.katere.currentData() != "oznacene":
            return self._premakni(1)
        n, kje = self.filter.rowCount(), self.seznam.currentIndex().row()       # na naslednjega, ki še čaka, tudi če je višje na seznamu
        naprej = next((i % n for i in range(kje + 1, kje + n) if self.filter.index(i % n, 0).data(Qt.UserRole).opozorila), None)
        if naprej is not None:
            return self._izberi(naprej)
        self._filtriraj()                       # seznam je prazen; okno pove, da je pregled končan
        if not self.delo.za_preverjanje:
            self._povej("Vsi označeni odstavki so pregledani.")

    def _nepotrjeni(self) -> list[int]:
        """Označeni odstavki, ki so ta hip na seznamu; med iskanjem samo najdeni."""
        vrstice = (self.filter.mapToSource(self.filter.index(i, 0)).row() for i in range(self.filter.rowCount()))
        return [n for n in vrstice if self.delo.vrstice[n].opozorila]

    def _potrdi_vse(self):
        if self.opravilo:
            return
        self._shrani_odstavek()
        if not (indeksi := self._nepotrjeni()):
            return
        self._zapomni(self.delo.enake(*indeksi))
        potrjeni = self.delo.potrdi(indeksi, self.spomin)
        self.model.osvezi(potrjeni)
        self._povej(f"Potrjenih odstavkov: {len(potrjeni)}.")
        self.iskanje.clear()                    # če so bili potrjeni samo najdeni, pokaže ostale
        self._filtriraj()
        self._prikazi(self.vrstica)
        self.spremenjeno.emit(self.delo)

    def _zapomni(self, indeksi):
        """Stanje odstavkov pred spremembo, da jo lahko razveljaviš. Velja do naslednje spremembe."""
        self._prej = indeksi and ({j: replace(self.delo.vrstice[j]) for j in indeksi}, self.delo.neshranjeno, self.vrstica)

    def _razveljavi(self):
        if not self._prej or self.opravilo:
            return
        vrstice, neshranjeno, kje = self._prej
        self._prej = None
        self.vrstica = -1                       # prikazanega besedila ne shrani kot popravek
        self.delo.obnovi(vrstice, neshranjeno, self.spomin)
        self.model.osvezi(vrstice)
        self.filter.nastavi(self.katere.currentData(), self.iskanje.text().strip())
        if (i := self.filter.mapFromSource(self.model.index(kje))).isValid():
            self.seznam.setCurrentIndex(i)
            self._prikazi(kje)
        else:
            self._izberi_prvo()
        self._povej("Razveljavljeno.")
        self._osvezi()
        self.spremenjeno.emit(self.delo)

    def _povej(self, besedilo, napaka=False):
        self._za_slovarcek = None
        nastavi_napis(self.sporocilo, besedilo, "napaka" if napaka else "tiho")

    def _osvezi(self):
        dela, izbrana, n = self.opravilo is not None, self.vrstica >= 0, self.seznam.currentIndex().row()
        for g in (self.v_redu, self.drugace, self.prevod, self.po_opombi):
            g.setEnabled(izbrana and not dela)
        self.prejsnji.setEnabled(n > 0 and not dela)
        self.naslednji.setEnabled(n < self.filter.rowCount() - 1 and not dela)
        for g in (self.izraz, self.seznam, self.iskanje, self.katere, self.vec):
            g.setEnabled(not dela)
        self.vpisi.setEnabled(self.delo.neshranjeno and not dela)
        self.razveljavi.setVisible(bool(self._prej) and not dela)
        self.vedno.setVisible(bool(self._za_slovarcek) and not dela)
        nepotrjenih = len(self._nepotrjeni()) if self.katere.currentData() == "oznacene" else 0
        self.potrdi_vse.setText(f"Potrdi {'najdene' if self.iskanje.text().strip() else 'vse'} ({nepotrjenih})")
        self.potrdi_vse.setVisible(nepotrjenih > 0)
        self.potrdi_vse.setEnabled(not dela)
        popravljenih = sum(v.popravljeno for v in self.delo.vrstice)
        self.katere.setItemText(1, f"Za preverjanje {self.delo.za_preverjanje or ''}".strip())
        self.katere.setItemText(2, f"Popravljeni {popravljenih or ''}".strip())
        if izbrana:
            self.kje.setText(f"{n + 1} od {self.filter.rowCount()} · {kje(self.delo.vrstice[self.vrstica])}")
        self.stanje.setText("Popravki še niso vpisani v dokument" if self.delo.neshranjeno else "Vsi popravki so v dokumentu" if popravljenih else
                            f"Odstavkov: {sum(not v.vir for v in self.delo.vrstice)}")
        self._osvezi_prazno()
        self.prazno_vpisi.setEnabled(not dela)
        self.vsebina.setCurrentIndex(0 if izbrana else 1)

    def _osvezi_prazno(self):
        iskano, katere = self.iskanje.text().strip(), self.katere.currentData()
        naslov, opis = {
            "oznacene": ("Vsi označeni odstavki so pregledani", "Odstavek brez oznake ni nujno pravilen. Pod »Vsi« lahko prebereš cel prevod."),
            "popravljene": ("Popravljenih odstavkov še ni", "Ko prevod popraviš, ga najdeš tukaj."),
        }.get(katere, ("Ni odstavkov", ""))
        if iskano:
            naslov, opis = f"Ni zadetkov za »{iskano}«", "Iščeš lahko po angleškem in slovenskem besedilu."
        self.prazno_naslov.setText(naslov)
        self.prazno_opis.setText(opis)
        self.prazno_vpisi.setVisible(katere == "oznacene" and not iskano and self.delo.neshranjeno)

    # ---------- opravila v ozadju ----------

    def _zazeni(self, delo, po_uspehu, besedilo):
        if self.opravilo:
            return
        self._povej(besedilo)
        self.opravilo = Opravilo(delo, self)
        self._po_uspehu = po_uspehu
        self.opravilo.uspeh.connect(self._uspeh)
        self.opravilo.neuspeh.connect(self._neuspeh)
        self.opravilo.start()
        self._osvezi()

    def _koncaj(self):
        self.opravilo.wait()
        self.opravilo.deleteLater()
        self.opravilo = None
        self.prekini.hide()

    def _uspeh(self, izid):
        self._koncaj()
        self._po_uspehu(izid)
        self._osvezi()
        self.spremenjeno.emit(self.delo)

    def _neuspeh(self, napaka):
        self._koncaj()
        self._zapri_po_vpisu = False
        self._zapomni(None)
        self._povej(napaka, napaka != "Prekinjeno.")
        self._osvezi()

    def _prevedi(self, indeksi, zelja, besedilo):
        self._zapomni(sorted({j for i in indeksi for j in self.delo.enake(i)}))
        self._s_claudom(lambda motor, preklic: prevedi_znova(self.delo, indeksi, motor, self.spomin, zelja, preklic), self._prevedeno, besedilo)

    def _s_claudom(self, delo, po_uspehu, besedilo):
        def s_stroskom(preklic):
            motor = self.motor(preklic)
            izid = delo(motor, preklic)
            if cena := motor.poraba.cena(motor.model):
                self.delo.cena += cena
                self.delo.shrani(self.spomin)
            return izid
        self._zazeni(s_stroskom, po_uspehu, besedilo)
        self.prekini.show()

    def _preveri_pomen(self):
        self._shrani_odstavek()
        self._zapomni(None)
        self._s_claudom(lambda motor, preklic: preveri_pomen(self.delo, motor, self.spomin, preklic), self._preverjeno,
                        "Claude primerja prevod z izvirnikom …")

    def _preverjeno(self, oznacene):
        self.model.osvezi(range(len(self.delo.vrstice)))
        self.katere.setCurrentIndex(1 if oznacene else self.katere.currentIndex())
        self._filtriraj()
        self._prikazi(self.vrstica)
        self._povej(f"Pregled je končan. Odstavkov z opombo: {len(oznacene)}." if oznacene else
                    "Pregled je končan, pomenskih napak ni našel. Tudi ta pregled lahko kaj spregleda.")

    def _prevedeno(self, spremenjene):
        self.model.osvezi(spremenjene)
        self._prikazi(self.vrstica)
        if not spremenjene:
            self._zapomni(None)
        self._povej("Odstavka ni bilo mogoče prevesti drugače." if not spremenjene else "Odstavek je preveden na novo." if len(spremenjene) == 1 else
                    f"Na novo prevedenih odstavkov: {len(spremenjene)}.", not spremenjene)

    def _drugace(self):
        zelja, da = QInputDialog.getText(self, "Prevedi drugače", "Kaj naj bo drugače? Na primer: krajše, bolj dobesedno, »score« naj bo dosežek.")
        if da and zelja.strip():
            self._shrani_odstavek()
            self._prevedi([self.vrstica], zelja.strip(), "Prevajam odstavek …")

    def _po_opombi(self):
        opombe = " ".join(self.delo.vrstice[self.vrstica].opombe)
        self._shrani_odstavek()
        self._prevedi([self.vrstica], opombe, "Claude popravlja odstavek po opombi …")

    def _poisci_moznosti(self, od, do):
        if self.vrstica < 0 or self.opravilo:
            return None
        d, izvirnik, prevod = self.delo, za_branje(self.delo.vrstice[self.vrstica].izvirnik), self.prevod.toPlainText()

        def delo(preklic):
            motor = self.motor(preklic)
            v_izvirniku = [izrazi_v_besedilu(izrazi, izvirnik) for izrazi in (d.izrazi, d.strokovni)]
            return *druge_moznosti(izvirnik, prevod, od, do, motor, d.podrocje, d.navodila, *v_izvirniku, d.povzetek_dokumenta), motor.poraba.cena(motor.model)
        return delo

    def _zamenjano(self, prej, moznost):
        self._shrani_odstavek()
        self._povej(f"»{prej}« je zamenjano z »{moznost.besede}«.")
        if moznost.en and moznost.sl:
            self._za_slovarcek = moznost.en, moznost.sl
        self._osvezi()

    def _placano(self, cena):
        self.delo.cena += cena
        self.delo.shrani(self.spomin)

    def _vedno_tako(self):
        self._nov_izraz(*self._za_slovarcek)

    def z_izrazom(self, en) -> list[int]:
        """Odstavki, v katerih se pojavi izraz. Ročno popravljenih ne prevajamo znova."""
        return [i for i, v in enumerate(self.delo.vrstice) if not v.vir and not v.popravljeno and izrazi_v_besedilu([(en, "")], brez_oznak(v.izvirnik))]

    def _izraz(self):
        self._shrani_odstavek()
        izbrano = self.izvirnik.textCursor().selectedText().strip()
        self._nov_izraz(izbrano if len(izbrano) < 60 else "", self.prevod.textCursor().selectedText().strip()[:60])

    def _nov_izraz(self, en, sl):
        d = NovIzraz(self, en, sl, self.z_izrazom)
        if d.exec() == QDialog.Accepted:
            self.dodaj_izraz(*d.izraz(), d.popravi.isChecked())

    def dodaj_izraz(self, en, sl, popravi):
        self.nov_izraz.emit(en, sl)
        self.delo.izrazi = sorted([i for i in self.delo.izrazi if i[0].lower() != en.lower()] + [(en, sl)])
        self.delo.strokovni = [i for i in self.delo.strokovni if i[0].lower() != en.lower()]
        self.delo.shrani(self.spomin)
        indeksi = self.z_izrazom(en) if popravi else []
        if indeksi:
            self._prevedi(indeksi, "", f"Prevajam odstavke z izrazom »{en}« ({len(indeksi)}) …")
        else:
            self._povej(f"Izraz »{en}« je shranjen v slovarčku.")
            self._osvezi()

    def _vpisi(self):
        self._shrani_odstavek()
        self._zapomni(None)
        self._zazeni(lambda _: self.delo.zapisi(self.spomin), self._vpisano, "Vpisujem popravke v dokument …")

    _zapri_po_vpisu = False

    def _vpisano(self, v_isto):
        ime = self.delo.datoteke[0].name
        self._povej(f"Popravki so vpisani v »{ime}«." if v_isto else
                    f"Prejšnjo datoteko je medtem spremenil drug program, zato so popravki v novi: »{ime}«.")
        if self._zapri_po_vpisu:
            self.close()

    def _primerjava(self):
        self._shrani_odstavek()
        if pot := self._kam(PRIMERJAVA, ".html", "Spletna stran"):
            try:
                pot.write_text(self.delo.primerjava(), "utf-8")
            except OSError as e:
                return self._povej(f"Primerjave ni bilo mogoče shraniti: {e.strerror}", True)
            odpri_pot(pot)

    def _kam(self, pripis, koncnica, vrsta) -> Path | None:
        predlog = prosta_pot(self.delo.datoteke[0].parent, f"{self.delo.pot.stem} – {pripis}", koncnica)
        pot, _ = QFileDialog.getSaveFileName(self, "Shrani", str(predlog), f"{vrsta} (*{koncnica})")
        if pot and Path(pot) in (self.delo.pot, *self.delo.datoteke):
            return self._povej("S tem imenom bi prepisal izvirnik ali prevod. Izberi drugo ime.", True)
        return Path(pot) if pot else None

    def shrani_dvojni_pdf(self):
        """Izvirna in prevedena stran druga ob drugi; popravki, ki še niso v dokumentu, gredo prej vanj."""
        if self.opravilo:
            return
        self._shrani_odstavek()
        if not (cilj := self._kam(OBA_JEZIKA, ".pdf", "PDF")):
            return

        def delo(_):
            if not self.delo.pot.exists() or not self.delo.datoteke[0].exists():
                raise NapakaDatoteke("Izvirnika ali prevoda ni več na prejšnjem mestu, zato ju ni mogoče združiti.")
            if self.delo.neshranjeno:
                self.delo.zapisi(self.spomin)
            with ZAKLEP:
                dvojni_pdf(self.delo.pot, self.delo.datoteke[0], cilj)
            return cilj
        self._zapomni(None)
        self._zazeni(delo, self._shranjeno, "Sestavljam PDF z obema jezikoma …")

    def _v_word(self):
        self._shrani_odstavek()
        if cilj := self._kam(PREGLED_V_WORDU, ".docx", "Word"):
            self._zazeni(lambda _: izvozi(self.delo, cilj, self.spomin) or cilj, self._shranjeno, "Pripravljam Wordov dokument …")

    def _shranjeno(self, cilj):
        self._povej(f"Shranjeno: »{cilj.name}«.")
        odpri_pot(cilj)

    def _iz_worda(self):
        self._shrani_odstavek()
        pot, _ = QFileDialog.getOpenFileName(self, "Uvozi popravke iz Worda", str(self.delo.datoteke[0].parent), "Word (*.docx)")
        if pot:
            self._prej_vse = {j: replace(v) for j, v in enumerate(self.delo.vrstice)}, self.delo.neshranjeno, self.vrstica
            self._zazeni(lambda _: uvozi(self.delo, Path(pot), self.spomin), self._uvozeno, "Berem popravke iz Worda …")

    def _uvozeno(self, uvoz):
        spremenjene = sorted({*uvoz.spremenjene, *uvoz.pripombe})
        vse, neshranjeno, kje = self._prej_vse
        self._prej = ({j: vse[j] for j in spremenjene}, neshranjeno, kje) if spremenjene else None
        self.model.osvezi(spremenjene)
        self._prikazi(self.vrstica)
        if uvoz.pripombe:
            self.katere.setCurrentIndex(1)
        elif spremenjene:
            self.katere.setCurrentIndex(2)
        self._filtriraj()
        deli = [f"Popravljenih odstavkov: {len(uvoz.spremenjene)}"] if spremenjene else ["V datoteki ni popravkov"]
        if uvoz.pripombe:
            deli.append(f"s pripombo: {len(uvoz.pripombe)}")
        if uvoz.preskocene:
            deli.append(f"preskočenih, ker so bili medtem spremenjeni tudi tukaj: {len(uvoz.preskocene)}")
        self._povej(", ".join(deli) + ".")

    def _isci_povsod(self):
        izbrano = (self.izvirnik.textCursor().selectedText() or self.prevod.textCursor().selectedText()).strip()
        self.isci.emit(izbrano if len(izbrano) < 60 else "")

    def pokazi_vrstico(self, n: int):
        """Odpre odstavek, tudi če je bil pred tem na seznamu samo del dokumenta."""
        if self.opravilo:
            return
        self.iskanje.clear()
        self.katere.setCurrentIndex(0)
        if (i := self.filter.mapFromSource(self.model.index(n))).isValid():
            self.seznam.setCurrentIndex(i)
            self.seznam.scrollTo(i, QAbstractItemView.PositionAtCenter)

    def closeEvent(self, e):
        self.moznosti.zapri()
        if self.opravilo:
            self._povej("Počakaj, da se opravilo konča.", True)
            return e.ignore()
        self._shrani_odstavek()
        if self.delo.neshranjeno and not self._zapri_po_vpisu:
            vprasanje = QMessageBox(QMessageBox.Question, "Pregled", "Popravki še niso v prevedenem dokumentu. Jih vpišem?", parent=self)
            da = vprasanje.addButton("Vpiši in zapri", QMessageBox.AcceptRole)
            vprasanje.addButton("Pozneje", QMessageBox.DestructiveRole)
            nazaj = vprasanje.addButton("Nazaj", QMessageBox.RejectRole)
            vprasanje.exec()
            if vprasanje.clickedButton() is nazaj:
                return e.ignore()
            if vprasanje.clickedButton() is da:
                self._zapri_po_vpisu = True
                self._vpisi()
                return e.ignore()
        e.accept()
        self.zaprto.emit(self.delo)
