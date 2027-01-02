import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if sys.platform == "win32":                 # Qt brez zaslona sistemskih pisav ne najde sam, širine besedil pa bi bile napačne
    os.environ.setdefault("QT_QPA_FONTDIR", str(Path(os.environ["WINDIR"]) / "Fonts"))


@pytest.fixture(autouse=True)
def loceni_podatki(tmp_path, monkeypatch):
    """Preizkusi se ne smejo dotakniti uporabnikovih nastavitev."""
    monkeypatch.setenv("PREVAJALNIK_MAPA", str(tmp_path / "podatki"))
    import keyring
    from keyring.backends.fail import Keyring
    prej = keyring.get_keyring()
    keyring.set_keyring(Keyring())          # ključ gre v ločeno mapo, ne v shrambo sistema
    yield
    keyring.set_keyring(prej)


@pytest.fixture
def prevedi(tmp_path):
    from prevajalnik.prevod import Moznosti, Naloga
    from pomoc import Motor
    from prevajalnik.shramba import Spomin

    def _prevedi(pot, motor=None, **moznosti):
        motor = motor or Motor()
        return Naloga(pot, motor, Moznosti(**moznosti), Spomin()).zazeni(), motor
    return _prevedi


@pytest.fixture
def o():
    from okolje import Okolje
    okolje = Okolje()
    okolje.okno.show()
    yield okolje
    for p in okolje.okno.pregledi.values():
        p.delo.neshranjeno = False              # brez vprašanja ob zapiranju
    okolje.okno.close()
