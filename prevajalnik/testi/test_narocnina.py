"""Prevajanje z naročnino: kaj gre v Claude Code, kaj pomenijo njegovi odgovori in da nikoli ne nastane strošek."""
import json
import re
import sys
import threading
import time
from pathlib import Path

import pytest

from prevajalnik import narocnina
from prevajalnik.claude import NapakaPovezave, Preklicano, Zavrnjeno
from prevajalnik.narocnina import NarocninaMotor
from prevajalnik.prevod import Moznosti, druge_moznosti, prevedi_besedilo
from prevajalnik.segment import zamenjave
from prevajalnik.shramba import Spomin

ODSEK = [{"id": 1, "kind": "paragraph", "text": "The sample was small."}]


@pytest.fixture
def claude(tmp_path, monkeypatch):
    """claude(način) nastavi, kako odgovarja nadomestni Claude Code; klici() pove, kaj je dobil."""
    monkeypatch.setattr(NarocninaMotor, "doplacilo_do", 0.0)
    monkeypatch.setenv("LAZNI_DNEVNIK", str(tmp_path / "klici.txt"))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-se-ne-sme-uporabiti")

    def naredi(nacin="", model="claude-opus-5-6"):
        monkeypatch.setenv("LAZNI_CLAUDE", nacin)
        return NarocninaMotor(model, threading.Event(), [sys.executable, str(Path(__file__).parent / "lazni_claude.py")])
    naredi.klici = lambda: [json.loads(v) for v in (tmp_path / "klici.txt").read_text("utf-8").splitlines()] if (tmp_path / "klici.txt").exists() else []
    return naredi


def test_prevod_z_narocnino_je_brez_stroska_in_brez_kljuca(claude):
    motor = claude()
    prevod, opozorila = prevedi_besedilo("The sample was small.", motor, Moznosti("psihologija", izrazi=[("sample", "vzorec")]), Spomin())
    assert prevod.strip() == "Vzorec je bil majhen." and not opozorila and motor.poraba.cena(motor.model) == 0
    klic, = claude.klici()
    assert klic["kljuci"] == [] and klic["orodja"] == "" and klic["model"] == "claude-opus-5-6" and "translations" in klic["shema"]["properties"]
    assert "sample → vzorec" in klic["sistem"] and "č, š and ž" in klic["sistem"]


def test_druge_moznosti_z_narocnino(claude):
    prevod = "Prvi stavek. Vzorec je bil majhen. Tretji."
    od = prevod.index("majhen")
    (a, b), (moznost,) = druge_moznosti("First. The sample was small. Third.", prevod, od, od + 6, claude(), "psihologija", "", [("sample", "vzorec")])
    assert (moznost.besede, moznost.razlaga, moznost.en, moznost.sl) == ("majčken", "pogovorno", "small", "majčken")
    assert [prevod[a + x:a + y] for x, y, _ in zamenjave(prevod[a:b], moznost.poved)] == ["majhen"]       # presledki med povedmi ostanejo
    assert "sample → vzorec" in claude.klici()[0]["sistem"]


def test_skenirana_stran_gre_kot_slika(claude):
    assert claude().preberi_stran(b"png", "")[0]["text"] == "Stran »ena«."
    assert [d["type"] for d in claude.klici()[0]["vhod"]] == ["image", "text"]


@pytest.mark.parametrize("nacin, sporocilo", [
    ("odjavljen", "prijava pa še manjka"), ("konzola", "plačuje posebej"), ("kljuc", "plačuje posebej"),
    ("authentication_failed", "potekla"), ("model_not_found", "izberi drugega"), ("overloaded", "preobremenjen"), ("star", "posodobi")])
def test_napake_so_razlozene(claude, nacin, sporocilo):
    with pytest.raises(NapakaPovezave, match=sporocilo):
        claude(nacin).prevedi(ODSEK, "")
    assert len(claude.klici()) == (nacin not in ("odjavljen", "konzola", "kljuc"))         # brez prave prijave se ne pošlje nič


def test_omejitev_pove_kdaj_naprej(claude):
    with pytest.raises(NapakaPovezave, match=r"za zdaj porabljena\. Znova klikni Prevedi po (\d+\. \d+\. ob )?\d+\.\d\d;"):
        claude("omejitev").prevedi(ODSEK, "")


def test_pri_doplacilu_se_ustavi(claude):
    motor = claude("doplacilo")
    assert motor.prevedi(ODSEK, "") == {1: "Vzorec je bil majhen."}         # že opravljenega dela ne zavržemo
    for m in (motor, claude("")):                                           # tudi po ponovnem kliku na Prevedi
        with pytest.raises(NapakaPovezave, match="zaračunal posebej"):
            m.prevedi(ODSEK, "")
    assert len(claude.klici()) == 1


def test_klic_s_kljucem_se_takoj_ustavi(claude):
    zacetek = time.monotonic()
    with pytest.raises(NapakaPovezave, match="plačuje posebej"):
        claude("skrit kljuc").prevedi(ODSEK, "")
    assert time.monotonic() - zacetek < 20


def test_preklic_ustavi_proces(claude):
    motor = claude("visi")
    threading.Timer(1, motor.preklic.set).start()
    with pytest.raises(Preklicano):
        motor.prevedi(ODSEK, "")


def test_zavrnitev_prevzame_drug_model(claude):
    assert claude("zavrnitev").prevedi(ODSEK, "") == {1: "Vzorec je bil majhen."}
    assert [re.search("opus|sonnet", k["model"])[0] for k in claude.klici()] == ["opus", "sonnet"]
    with pytest.raises(Zavrnjeno):
        claude("max_output_tokens").prevedi(ODSEK, "")


def test_brez_programa_pove_kaj_manjka(monkeypatch):
    monkeypatch.setattr(narocnina, "najdi", lambda: "")
    with pytest.raises(NapakaPovezave, match="ni nameščen"):
        NarocninaMotor().preveri_kljuc()
