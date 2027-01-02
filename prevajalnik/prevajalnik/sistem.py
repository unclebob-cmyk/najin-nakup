"""Kar program uredi z operacijskim sistemom: odprt je samo enkrat in med prevajanjem računalnik ne zaspi."""
from __future__ import annotations

import hashlib
import json
import logging
import sys
import tempfile
import time
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from .shramba import mapa_podatkov

log = logging.getLogger(__name__)


class EnaKopija(QObject):
    """Dva odprta programa bi drug drugemu prepisovala slovarček in nastavitve. Drugi zato datoteke preda prvemu in se konča."""
    prejeto = Signal(object)            # seznam poti
    CAS = 10.0

    def __init__(self, stars=None):
        super().__init__(stars)
        self.ime = "prevajalnik-" + hashlib.sha256(str(mapa_podatkov().resolve()).encode()).hexdigest()[:16]
        self.zaklep = QLockFile(str(Path(tempfile.gettempdir()) / f"{self.ime}.lock"))
        self.zaklep.setStaleLockTime(0)         # po sesutju ga sprosti že to, da procesa ni več
        self.streznik = QLocalServer(self)
        self.streznik.setSocketOptions(QLocalServer.UserAccessOption)
        self.streznik.newConnection.connect(self._povezava)

    def prva(self, poti: list[Path]) -> bool:
        """False, če je odprti program prevzel datoteke. Če se ne odzove, se raje odpremo, kot da se ne zgodi nič."""
        konec = time.monotonic() + self.CAS
        while not self.zaklep.tryLock(0):
            if self.zaklep.error() != QLockFile.LockFailedError:        # v začasno mapo ni mogoče pisati
                break
            if self._predaj(poti):
                return False
            if time.monotonic() > konec:
                log.warning("odprti program se ne odziva")
                return True
            time.sleep(0.1)
        QLocalServer.removeServer(self.ime)
        if not self.streznik.listen(self.ime):
            log.warning("ena kopija: %s", self.streznik.errorString())
        return True

    def sprosti(self):
        """Ob zapiranju okna, da program lahko takoj spet odpreš."""
        self.streznik.close()
        self.zaklep.unlock()

    def _predaj(self, poti) -> bool:
        v = QLocalSocket()
        v.connectToServer(self.ime)
        if not v.waitForConnected(500):
            return False
        if sys.platform == "win32":             # okno v ospredje lahko postavi samo program, ki ga je uporabnik pravkar odprl; pravico preda prvemu
            from ctypes import windll
            windll.user32.AllowSetForegroundWindow(-1)
        v.write(json.dumps([str(Path(p).absolute()) for p in poti]).encode() + b"\n")
        v.flush()
        return v.waitForReadyRead(3000)

    def _povezava(self):
        while v := self.streznik.nextPendingConnection():
            v.disconnected.connect(v.deleteLater)
            v.readyRead.connect(lambda v=v: self._preberi(v))
            self._preberi(v)

    def _preberi(self, v):
        if not v.canReadLine():
            return
        try:
            poti = [Path(p) for p in json.loads(bytes(v.readLine().data()))]
        except (ValueError, TypeError):
            return
        v.write(b"ok\n")
        v.flush()
        self.prejeto.emit(poti)


def budno(da: bool):
    """Dolga knjiga se prevaja tudi uro ali dve; računalnik medtem ne sme zaspati, zaslon pa se lahko ugasne."""
    if sys.platform == "win32":
        from ctypes import windll
        windll.kernel32.SetThreadExecutionState(0x80000000 | (1 if da else 0))      # ES_CONTINUOUS, ES_SYSTEM_REQUIRED
