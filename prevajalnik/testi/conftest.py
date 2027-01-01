import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(autouse=True)
def loceni_podatki(tmp_path, monkeypatch):
    """Preizkusi se ne smejo dotakniti uporabnikovih nastavitev."""
    monkeypatch.setenv("PREVAJALNIK_MAPA", str(tmp_path / "podatki"))


@pytest.fixture
def prevedi(tmp_path):
    from prevajalnik.prevod import Moznosti, Naloga
    from prevajalnik.samotest import NadomestniMotor
    from prevajalnik.shramba import Spomin

    def _prevedi(pot, motor=None, **moznosti):
        motor = motor or NadomestniMotor()
        return Naloga(pot, motor, Moznosti(**moznosti), Spomin()).zazeni(), motor
    return _prevedi
