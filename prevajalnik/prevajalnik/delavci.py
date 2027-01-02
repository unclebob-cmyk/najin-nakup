"""Delo v ozadju, da okno med branjem in prevajanjem ostane odzivno."""
from __future__ import annotations

import errno
import logging
import sqlite3
import threading
import time
from types import SimpleNamespace

from PySide6.QtCore import QObject, QThread, Signal

from .claude import NapakaPovezave, Preklicano, Zavrnjeno
from .formati import ZAKLEP, NapakaDatoteke, odpri
from .prevod import Moznosti, Naloga, obseg_dokumenta
from .segment import tuj_izvirnik

log = logging.getLogger(__name__)


def opis_napake(e: Exception) -> str:
    if getattr(e, "errno", None) in (errno.ENOSPC, errno.EDQUOT) or getattr(e, "sqlite_errorcode", None) == sqlite3.SQLITE_FULL:
        return "Na disku ni dovolj prostora za prevod. Sprosti nekaj prostora in klikni Prevedi; že prevedeni del je shranjen."
    if isinstance(e, OSError):
        return f"Datoteke ni bilo mogoče shraniti: {e.strerror or e}"
    return "Nepričakovana napaka. Podrobnosti so v dnevniku (Nastavitve → Odpri dnevnik)."


class Branje(QThread):
    """Datoteko prebere v ozadju, da velika knjiga ne ustavi okna."""
    koncano = Signal(object, str, object)      # podatki o dokumentu ali None, napaka, kartica

    def __init__(self, kartica, pdf_izhod):
        super().__init__()
        self.kartica, self.pdf_izhod = kartica, pdf_izhod

    def run(self):
        try:
            with ZAKLEP:
                dok = odpri(self.kartica.pot, self.pdf_izhod)
                if not dok.segmenti and not getattr(dok, "skeni", None):
                    raise NapakaDatoteke("V datoteki ni besedila za prevod.")
                # Okno potrebuje samo opis in obseg; cela knjiga bi po nepotrebnem zasedala pomnilnik.
                podatki = SimpleNamespace(opis=dok.opis, opozorila=dok.opozorila, obseg=obseg_dokumenta(dok), literatura=dok.literatura,
                                          jezik=tuj_izvirnik(" ".join(s.besedilo for s in dok.segmenti[::max(1, len(dok.segmenti) // 400)] if not s.vir)))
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
    izrazi = Signal(object, str, object, object)
    uspeh = Signal(object, object)
    napaka = Signal(object, str, bool)         # bool: ustavi tudi ostale
    konec = Signal()

    def __init__(self, kartice, motor, nastavitve, slovarcek, spomin):
        super().__init__()
        self.kartice, self.motor, self.n, self.slovarcek, self.spomin = kartice, motor, nastavitve, list(slovarcek), spomin
        self.preklic = threading.Event()
        self._odgovor, self._odgovorjeno = None, threading.Event()

    def odgovori(self, izrazi):
        self._odgovor = izrazi
        self._odgovorjeno.set()

    def prekini(self):
        self.preklic.set()
        self._odgovor = None
        self._odgovorjeno.set()

    def _vprasaj(self, kartica, *podatki):
        self._odgovorjeno.clear()
        if self.preklic.is_set():
            return None
        self.izrazi.emit(kartica, *podatki)
        self._odgovorjeno.wait()
        return self._odgovor

    def zazeni(self):
        for k in self.kartice:
            if self.preklic.is_set():
                break
            try:
                motor = self.motor(self.preklic)
                rezultat = Naloga(
                    k.pot, motor, Moznosti(self.n["stroka"], self.n["navodila"], self.slovarcek, self.n["pdf_izhod"], self.n["izhodna_mapa"],
                                          self.n["drugi_pregled"]),
                    self.spomin, lambda faza, delez, k=k: self.napredek.emit(k, faza, delez),
                    (lambda *p, k=k: self._vprasaj(k, *p)) if self.n["pokazi_izraze"] else None, self.preklic).zazeni()
                rezultat.delo.cena = motor.poraba.cena(motor.model)
                rezultat.delo.shrani(self.spomin)
                self.uspeh.emit(k, rezultat)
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
            except Exception as e:
                log.exception("prevajanje %s", k.pot)
                self.napaka.emit(k, opis_napake(e), False)
        self.konec.emit()


_opuscena: list[Opravilo] = []


def nedokoncana(cakaj_ms: int) -> bool:
    """Ob izhodu iz programa: ali po čakanju še teče katero od opuščenih opravil."""
    konec = time.monotonic() + cakaj_ms / 1000
    return any([not o.wait(max(0, int(1000 * (konec - time.monotonic())))) for o in _opuscena])


class Opravilo(QThread):
    """Ena krajša naloga v ozadju: delo(preklic). Na signala poveži metode okna, ne funkcij lambda, ker bi te tekle v napačni niti."""
    uspeh = Signal(object)
    neuspeh = Signal(str)

    def __init__(self, delo, stars=None):
        super().__init__(stars)
        self.delo, self.preklic = delo, threading.Event()

    def opusti(self):
        """Prekine delo, okno pa nanj ne čaka: če internet zastane, lahko klic traja še minute. Dokler teče, ga ne smemo uničiti."""
        self.preklic.set()
        self.setParent(None)
        _opuscena[:] = [o for o in _opuscena if not o.isFinished()] + [self]

    def run(self):
        try:
            self.uspeh.emit(self.delo(self.preklic))
        except (NapakaPovezave, NapakaDatoteke) as e:
            self.neuspeh.emit(str(e))
        except Preklicano:
            self.neuspeh.emit("Prekinjeno.")
        except Zavrnjeno:
            self.neuspeh.emit("Claude tega besedila ni prevedel. Poskusi s krajšim delom.")
        except Exception as e:
            log.exception("opravilo")
            self.neuspeh.emit(opis_napake(e))
