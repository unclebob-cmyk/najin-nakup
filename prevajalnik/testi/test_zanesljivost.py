"""Kar gre lahko narobe zunaj programa: izpad elektrike, Excel, dva odprta programa, datoteke, ki niso za prevod."""
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest
from PySide6.QtWidgets import QMessageBox

from okolje import word
from prevajalnik import shramba
from prevajalnik.delo import Delo, Vrstica
from prevajalnik.formati import je_izdelek
from prevajalnik.segment import tuj_izvirnik
from prevajalnik.shramba import Slovarcek, Spomin, zapisi_celo

ANGLESKO = "The sample was small and anxiety was high in the group of students who had been followed for one year."
SLOVENSKO = ("Raziskava je pokazala, da je odpornost pri mladostnikih povezana z nižjo anksioznostjo in da je pomembna tudi za počutje v šoli. "
             "Udeleženci so bili dijaki, ki so vprašalnik izpolnili na začetku in na koncu leta, rezultate pa smo primerjali s prejšnjimi.")
HRVASKO = ("Istraživanje je pokazalo da je otpornost kod adolescenata povezana s nižom anksioznošću te da je važna i za osjećaj u školi, što nije "
           "očekivano. Sudionici su bili učenici koji su upitnik ispunili na početku i na kraju godine, a rezultati su uspoređeni s prethodnima.")


# ---------- shramba ----------

def _polna(pot):
    s = Spomin(pot)
    for i in range(40):
        d = Delo(f"clanek {i}.docx", [f"clanek {i} (slovensko).docx"], [Vrstica(f"Text {i} {n}", f"Besedilo {i} {n}") for n in range(60)])
        d.shrani(s)
        s.zapisi_popravek("a.docx", f"Text {i}", f"Popravek {i}")
    s._db.close()


def test_pokvarjena_shramba_ne_ustavi_programa(tmp_path):
    pot = tmp_path / "spomin.db"
    pot.write_bytes(b"\0" * 5000)
    s = Spomin(pot)
    assert s.obnovljen and s.dela() == [] and (tmp_path / "spomin (pokvarjen).db").stat().st_size == 5000
    s.pisi([("a", "b")])
    s._db.close()
    ponovno = Spomin(pot)
    assert not ponovno.obnovljen and ponovno.beri("a") == "b"
    ponovno._db.close()


@pytest.mark.parametrize("tabela", ["dela", "prevodi", "besedila"])
def test_iz_delno_pokvarjene_shrambe_resi_ostalo(tmp_path, tabela):
    pot = tmp_path / "spomin.db"
    _polna(pot)
    podatki = bytearray(pot.read_bytes())
    db = sqlite3.connect(pot)
    koren = db.execute("SELECT rootpage FROM sqlite_master WHERE name = ?", (tabela,)).fetchone()[0]
    stran = db.execute("PRAGMA page_size").fetchone()[0]
    db.close()
    podatki[(koren - 1) * stran:koren * stran] = b"\xff" * stran
    pot.write_bytes(podatki)
    s = Spomin(pot)
    assert s.obnovljen and s.popravek("a.docx", "Text 7") == "Popravek 7"
    s.pocisti()                         # v poškodovani datoteki so ista besedila, zato gre z njimi
    assert not (tmp_path / "spomin (pokvarjen).db").exists()
    s._db.close()


def test_zaklenjena_shramba_ni_pokvarjena(tmp_path, monkeypatch):
    pot = tmp_path / "spomin.db"
    _polna(pot)
    druga = sqlite3.connect(pot)
    druga.execute("BEGIN EXCLUSIVE")
    monkeypatch.setattr(shramba.sqlite3, "connect", lambda *a, pravi=sqlite3.connect, **k: pravi(*a, timeout=0.1, **k))
    with pytest.raises(sqlite3.OperationalError):
        Spomin(pot)
    druga.rollback()
    druga.close()
    assert pot.exists() and not (tmp_path / "spomin (pokvarjen).db").exists()


def test_sporocilo_ob_polnem_disku(tmp_path):
    from prevajalnik.delavci import opis_napake
    s = Spomin(tmp_path / "spomin.db")
    strani = s._db.execute("PRAGMA page_count").fetchone()[0]
    s._db.execute(f"PRAGMA max_page_count = {strani + 1}")
    with pytest.raises(sqlite3.OperationalError) as e:
        s.pisi([(f"Text {i} " * 50, "Besedilo " * 50) for i in range(200)])
    s._db.close()
    assert "ni dovolj prostora" in opis_napake(e.value) and "dnevniku" in opis_napake(ValueError("x"))


def test_prekinjen_zapis_pusti_prejsnjo_datoteko(tmp_path):
    pot = tmp_path / "prevod.docx"
    pot.write_text("cela")

    def pol(p):
        p.write_text("po")
        raise OSError(28, "No space left on device")
    with pytest.raises(OSError):
        zapisi_celo(pot, pol)
    assert pot.read_text() == "cela" and list(tmp_path.iterdir()) == [pot]


# ---------- slovarček ----------

@pytest.mark.parametrize("vsebina, izrazi", [
    ("attachment, secure;navezanost, varna\nanxiety;anksioznost\n", [("attachment, secure", "navezanost, varna"), ("anxiety", "anksioznost")]),
    ("English\tSlovene\nanxiety\tanksioznost\n", [("anxiety", "anksioznost")]),
    ('anxiety,anksioznost,"opomba; dolga; z več podpičji"\ncoping,spoprijemanje,\n', [("anxiety", "anksioznost"), ("coping", "spoprijemanje")]),
    ('"locus of\ncontrol";"mesto\nnadzora"\n', [("locus of control", "mesto nadzora")]),
    ("term;prevod\ntrait;poteza;\n", [("trait", "poteza")]),
])
@pytest.mark.parametrize("zapis", ["utf-8", "utf-8-sig", "utf-16", "cp1250"])
def test_uvoz_izrazov(tmp_path, vsebina, izrazi, zapis):
    (tmp_path / "x.csv").write_bytes(vsebina.encode(zapis))
    assert Slovarcek.preberi(tmp_path / "x.csv") == izrazi


def test_isti_izraz_je_v_slovarcku_enkrat(o):
    o.okno.zavihki.setCurrentIndex(2)
    for prevod in ("odpornost", "prožnost"):
        o.okno._dodaj_izraz()
        o.okno.tabela.item(0, 0).setText("Resilience")
        o.okno.tabela.item(0, 1).setText(prevod)
    assert Slovarcek().izrazi == [("Resilience", "prožnost")]
    t = o.okno.tabela
    assert [t.izraz(v)[1] for v in range(t.rowCount()) if t.izraz(v)[0].lower() == "resilience"] == ["prožnost"]


def test_slovarcek_odprt_v_excelu(o, monkeypatch):
    povedano, pravi = [], Path.replace
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: povedano.append(a[2]))

    def zaklenjeno(izvor, cilj):
        if Path(cilj).name == "slovarcek.csv":
            raise PermissionError(13, "Permission denied")
        return pravi(izvor, cilj)
    monkeypatch.setattr(Path, "replace", zaklenjeno)
    o.okno._nov_izraz("coping", "spoprijemanje")
    o.okno._nov_izraz("trait", "poteza")
    o.pocakaj(lambda: povedano)
    o.app.processEvents()
    assert len(povedano) == 1 and "Excel" in povedano[0] and len(o.okno.slovarcek.izrazi) == 2 and Slovarcek().izrazi == []
    monkeypatch.setattr(Path, "replace", pravi)
    o.okno.close()                                          # ob zaprtju poskusi še enkrat
    assert len(Slovarcek().izrazi) == 2


# ---------- datoteke, ki niso za prevod ----------

def test_mapa_brez_ze_narejenih_prevodov(o, tmp_path):
    mapa = tmp_path / "clanki"
    mapa.mkdir()
    for ime in ("a.docx", "a (slovensko).docx", "a (slovensko) 2.docx", "b – pregled.docx", "b – angleško in slovensko 3.docx", "pregled.docx", "Slovensko.docx"):
        word(mapa / ime, ANGLESKO)
    o.okno.dodaj([mapa])
    assert sorted(k.pot.name for k in o.okno.kartice) == ["Slovensko.docx", "a.docx", "pregled.docx"]
    assert je_izdelek(Path("Zelo dolgo ime… (slovensko).pdf")) and not je_izdelek(Path("Pregled raziskav – pregledni članek.pdf"))
    o.pocakaj(lambda: not o.okno.branja)


def test_opozori_da_izvirnik_ni_angleski(o, tmp_path):
    word(tmp_path / "sl.docx", SLOVENSKO)
    word(tmp_path / "en.docx", *[ANGLESKO] * 3)
    o.okno.dodaj([tmp_path / "sl.docx", tmp_path / "en.docx"])
    o.pocakaj(lambda: all(k.stanje != "berem" for k in o.okno.kartice))
    sl, en = o.okno.kartice
    assert "že v slovenščini" in sl.opis.text() and sl.opis.objectName() == "napaka" and sl.stanje == "pripravljeno"
    assert "slovenščini" not in en.opis.text() and en.opis.objectName() == "tiho"


@pytest.mark.parametrize("besedilo, pove", [
    (SLOVENSKO, "že v slovenščini"), (HRVASKO, "drugem jeziku"),
    ("Die Studie zeigt, dass Resilienz bei Jugendlichen mit geringerer Angst verbunden ist und dass sie für das Wohlbefinden in der Schule wichtig ist. "
     "Die Teilnehmer haben den Fragebogen am Anfang und am Ende des Jahres ausgefüllt und die Ergebnisse wurden verglichen.", "drugem jeziku"),
    (ANGLESKO * 3, ""), ("Anxiety 12.5 Depression 3.4 Stress 2.1 " * 10, ""), (SLOVENSKO[:60], ""), (SLOVENSKO + ANGLESKO * 3, ""),
])
def test_jezik_izvirnika(besedilo, pove):
    najdeno = tuj_izvirnik(besedilo)
    assert pove in najdeno and bool(pove) == bool(najdeno)


# ---------- dva odprta programa ----------

PROGRAM = """
import sys
sys.path[:0] = sys.argv[1:3]
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox
from pathlib import Path
from pomoc import Motor
from prevajalnik import gui
pravo = gui.Okno
class Okno(pravo):
    def __init__(self):
        super().__init__(lambda preklic: Motor())
        print("odprto", flush=True)
    def dodaj(self, poti):
        super().dodaj(poti)
        print("dodano", *[p.name for p in poti], flush=True)
        QTimer.singleShot(300, self.close)
gui.Okno = Okno
if sys.argv[3] == "zacni":
    QTimer.singleShot(25000, lambda: gui.QApplication.instance().exit(3))
print("izid", gui.zazeni([Path(p) for p in sys.argv[4:]]), flush=True)
"""


def test_drugi_program_preda_datoteke_prvemu(tmp_path):
    koren = Path(__file__).parent
    (tmp_path / "program.py").write_text(PROGRAM, encoding="utf-8")
    datoteka = word(tmp_path / "članek 1.docx", ANGLESKO)
    okolje = {**os.environ, "PREVAJALNIK_MAPA": str(tmp_path / "podatki"), "PYTHONIOENCODING": "utf-8"}
    ukaz = [sys.executable, "-X", "faulthandler", str(tmp_path / "program.py"), str(koren.parent), str(koren)]
    with open(tmp_path / "prvi.txt", "w", encoding="utf-8") as izpis:
        prvi = subprocess.Popen([*ukaz, "zacni"], stdout=izpis, stderr=subprocess.STDOUT, env=okolje)
        try:
            konec = time.monotonic() + 30
            while "odprto" not in (tmp_path / "prvi.txt").read_text("utf-8", "replace"):
                assert time.monotonic() < konec and prvi.poll() is None
                time.sleep(0.05)
            drugi = subprocess.run([*ukaz, "predaj", datoteka.name], capture_output=True, text=True, encoding="utf-8", env=okolje, cwd=tmp_path, timeout=30)
            assert drugi.stdout.split("\n")[0] == "izid 0", drugi.stdout + drugi.stderr       # svojega okna ni odprl
            assert prvi.wait(30) == 0
        finally:
            if prvi.poll() is None:
                prvi.kill()
    assert "dodano članek 1.docx" in (tmp_path / "prvi.txt").read_text("utf-8")


def test_po_sesutju_se_program_spet_odpre(tmp_path):
    koren = Path(__file__).parent
    (tmp_path / "program.py").write_text(PROGRAM, encoding="utf-8")
    okolje = {**os.environ, "PREVAJALNIK_MAPA": str(tmp_path / "podatki"), "PYTHONIOENCODING": "utf-8"}
    for n in range(2):
        izpis = tmp_path / f"{n}.txt"
        with open(izpis, "w", encoding="utf-8") as d:
            p = subprocess.Popen([sys.executable, str(tmp_path / "program.py"), str(koren.parent), str(koren), "zacni"], stdout=d, stderr=subprocess.STDOUT, env=okolje)
        try:
            konec = time.monotonic() + 30
            while "odprto" not in izpis.read_text("utf-8", "replace"):
                assert time.monotonic() < konec and p.poll() is None, izpis.read_text("utf-8", "replace")
                time.sleep(0.05)
        finally:
            p.kill()                # kot ob sesutju: zaklep in povezava ostaneta za njim
            p.wait()


def test_neodziven_program_ne_prepreci_odpiranja(o, monkeypatch):
    from prevajalnik.sistem import EnaKopija
    monkeypatch.setattr(EnaKopija, "CAS", 0.5)
    prva, druga = EnaKopija(), EnaKopija()
    assert prva.prva([])
    prva.streznik.close()
    zacetek = time.monotonic()
    assert druga.prva([]) and time.monotonic() - zacetek < 5
    prva.sprosti()
    tretja = EnaKopija()
    assert tretja.prva([]) and tretja.streznik.isListening()
    tretja.sprosti()
    druga.sprosti()


def test_nepricakovana_napaka_se_pokaze(o):
    o.okno.nepricakovano.emit()
    o.app.processEvents()
    assert o.okno.obvestilo.isVisible() and "dnevniku" in o.okno.obvestilo.napis.text()
