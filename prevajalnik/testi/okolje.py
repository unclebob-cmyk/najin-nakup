"""Okno z nadomestnim prevajalnikom za preizkuse."""
import sys
import time

import docx
from PySide6.QtGui import QFont

from pomoc import Motor
from prevajalnik import gui
from prevajalnik.claude import NapakaPovezave


class Okolje:
    """Motor, ki po želji najprej vrne napako, in čakanje na delo v ozadju."""

    def __init__(self):
        self.app, self.napake, self.motorji, self.prevedi = gui.pripravi_aplikacijo(), [], [], None
        if sys.platform == "win32":
            self.app.setFont(QFont("Segoe UI", 9))
        self.okno = gui.Okno(self.motor)

    def motor(self, preklic):
        if self.napake:
            raise NapakaPovezave(self.napake.pop())
        self.motorji.append(Motor(self.prevedi) if self.prevedi else Motor())
        return self.motorji[-1]

    def pocakaj(self, pogoj):
        konec = time.time() + 30
        while not pogoj():
            assert time.time() < konec, [(k.pot.name, k.stanje, k.opis.text()) for k in self.okno.kartice]
            self.app.processEvents()
            time.sleep(0.005)

    def prevedi_datoteke(self, *poti):
        self.okno.dodaj(list(poti))
        self.pocakaj(lambda: all(k.stanje != "berem" for k in self.okno.kartice))
        self.okno._prevedi()
        self.pocakaj(lambda: not self.okno.nit)


def word(pot, *odstavki):
    d = docx.Document()
    for b in odstavki:
        d.add_paragraph(b)
    d.save(pot)
    return pot
