"""Okno programa z nadomestnim prevajalnikom."""
import time

import pytest

from pomoc import Motor
from prevajalnik import gui
from prevajalnik.claude import NapakaPovezave
from prevajalnik.shramba import preberi_kljuc
from test_epub_txt_pdf import pdf


@pytest.fixture
def okno(monkeypatch):
    app = gui.pripravi_aplikacijo()

    class Delavec(gui.Delavec):
        napaka_ob = []

        def motor(self):
            if self.napaka_ob:
                raise NapakaPovezave(self.napaka_ob.pop())
            return Motor()
    o = gui.Okno(Delavec)
    o.pokazi.setChecked(False)

    def pocakaj(pogoj):
        konec = time.time() + 30
        while not pogoj():
            assert time.time() < konec, [(k.pot.name, k.stanje, k.opis.text()) for k in o.kartice]
            app.processEvents()
            time.sleep(0.01)
    o.pocakaj, o.Delavec = pocakaj, Delavec
    yield o
    o.close()


def test_vec_datotek_pdf_hkrati_in_znova(okno, tmp_path):
    poti = [pdf(tmp_path / f"{n}.pdf", [[((50, 60, 500, 120), f"<p>Measured values of the sample number {n}.{i}</p>")] for i in range(15)]) for n in range(6)]
    okno.dodaj(poti)
    okno.pocakaj(lambda: all(k.stanje == "pripravljeno" for k in okno.kartice))
    assert "Ocena stroška" in okno.ocena.text()
    okno._prevedi()
    okno.pocakaj(lambda: not okno.nit)
    assert all(k.stanje == "koncano" and k.gumbi.count() for k in okno.kartice)
    k = okno.kartice[0]
    k.znova.emit(k)
    okno.pocakaj(lambda: k.stanje == "pripravljeno")
    assert not k.gumbi.count() and okno.prevedi.isEnabled()
    okno._prevedi()
    okno.pocakaj(lambda: not okno.nit)
    assert (tmp_path / "0 (slovensko) 2.pdf").exists() and not (tmp_path / "1 (slovensko) 2.pdf").exists()


def test_po_napaki_lahko_znova_in_kljuc_se_shrani(okno, tmp_path):
    (tmp_path / "a.txt").write_text("Measured values of the sample.\n", "utf-8")
    okno.dodaj([tmp_path / "a.txt"])
    okno.pocakaj(lambda: okno.kartice[0].stanje == "pripravljeno")
    okno.Delavec.napaka_ob = ["Ni povezave s Claudom."]
    okno.polje_kljuc.setText(" sk-ant-prilepljen ")
    okno._prevedi()
    okno.pocakaj(lambda: not okno.nit)
    assert okno.kartice[0].opis.text() == "Ni povezave s Claudom." and okno.prevedi.isEnabled()
    assert okno.kljuc == preberi_kljuc() == "sk-ant-prilepljen"
    okno._prevedi()
    okno.pocakaj(lambda: not okno.nit)
    assert okno.kartice[0].stanje == "koncano"
