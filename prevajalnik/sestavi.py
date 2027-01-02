"""Sestavi samostojen program za sistem, na katerem teče (Windows: dist/Prevajalnik.exe, Mac: dist/Prevajalnik.app)."""
import os
import sys
from pathlib import Path

import PyInstaller.__main__

from prevajalnik.gui import ikona, pripravi_aplikacijo

os.chdir(Path(__file__).parent)
app = pripravi_aplikacijo()
Path("build").mkdir(exist_ok=True)
ikona().pixmap(256, 256).save("build/ikona.png")

PyInstaller.__main__.run([
    "zagon.py", "--name", "Prevajalnik", "--noconfirm", "--clean", "--windowed",
    "--onedir" if sys.platform == "darwin" else "--onefile",
    "--icon", str(Path("build/ikona.png").resolve()),
    "--specpath", "build",
    "--collect-data", "docx", "--add-data", f"{Path('prevajalnik/podatki').resolve()}{os.pathsep}prevajalnik/podatki",
    "--exclude-module", "tkinter", "--exclude-module", "PIL", "--exclude-module", "numpy",
])
