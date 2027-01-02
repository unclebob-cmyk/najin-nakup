"""Preizkus celotnega programa brez interneta in brez stroškov. Zažene se tudi v sestavljenem programu: Prevajalnik --samotest"""
from __future__ import annotations

import re
import sys
import tempfile
import zipfile
from pathlib import Path

from .claude import MODELI, PRIVZETI_MODEL, VZPOREDNO, Moznost, Poraba

# Vse, kar je v preizkusnih datotekah, in njihov prevod. Program tega ne uporablja pri prevajanju tvojih dokumentov.
PREVODI = {
    "Clinical results": "Klinični rezultati",
    "Results": "Rezultati",
    "The patients showed <g1>significant</g1> improvement after 12.5 weeks.": "Pri bolnikih je po 12,5 tedna prišlo do <g1>pomembnega</g1> izboljšanja.",
    "The patients showed <g1>significant</g1> improvement after the treatment. These results were consistent across all the centres included in the study.":
        "Pri bolnikih je po zdravljenju prišlo do <g1>pomembnega</g1> izboljšanja. Ti rezultati so bili enaki v vseh centrih, vključenih v raziskavo.",
    "The patients showed <g1>significant</g1> improvement.": "Pri bolnikih je prišlo do <g1>pomembnega</g1> izboljšanja.",
    "The patients showed significant improvement.": "Pri bolnikih je prišlo do pomembnega izboljšanja.",
}


class NadomestniMotor:
    """Enake metode kot ClaudeMotor, a brez interneta: zna samo stavke iz preizkusnih datotek."""
    vzporedno = VZPOREDNO

    def __init__(self, prevedi=PREVODI.__getitem__):
        self.model, self.poraba = MODELI[PRIVZETI_MODEL], Poraba()
        self._prevedi, self.klici, self.pregledi, self.sistem = prevedi, [], [], ()

    def pripravi(self, *deli):
        self.sistem = deli

    def prevedi(self, odseki, prej, opomba=""):
        self.klici.append((odseki, prej, opomba))
        return {o["id"]: self._prevedi(o["text"]) for o in odseki}

    def preglej(self, odseki, prej):
        self.pregledi.append((odseki, prej))
        return []

    def izrazi(self, besedilo):
        return "preizkus", [("sample", "vzorec")], "A study of patients."

    def moznosti(self, izvirnik, prevod, poved):
        pred, izbrano, za = poved.replace("⟧", "⟦").split("⟦")
        return [Moznost(b, pred + b + za, razlaga, "resilience", b) for b, razlaga in (("prožnost", "širši izraz"), ("odpornost", "najpogostejši v stroki")) if b != izbrano]

    def preberi_stran(self, png, prej):
        return [{"kind": "heading", "text": "Naslov s skena", "rows": []}, {"kind": "paragraph", "text": "Besedilo s skena.", "rows": []},
                {"kind": "table", "text": "", "rows": [["a", "b"], ["č", "š"]]}]


def _datoteke(mapa: Path) -> list[Path]:
    import docx
    import pymupdf
    d = docx.Document()
    d.add_heading("Clinical results", 1)
    p = d.add_paragraph("The patients showed ")
    p.add_run("significant").bold = True
    p.add_run(" improvement after 12.5 weeks.")
    d.save(mapa / "word.docx")

    pdf = pymupdf.open()
    stran = pdf.new_page()
    stran.insert_htmlbox((60, 60, 500, 300), "<h2>Clinical results</h2><p>The patients showed <b>significant</b> improvement after the treatment. "
                         "These results were consistent across all the centres included in the study.</p>")
    pdf.save(mapa / "pdf.pdf")

    with zipfile.ZipFile(mapa / "knjiga.epub", "w") as z:
        z.writestr("mimetype", "application/epub+zip")
        z.writestr("META-INF/container.xml", '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container" version="1.0"><rootfiles>'
                   '<rootfile full-path="c.opf" media-type="application/oebps-package+xml"/></rootfiles></container>')
        z.writestr("c.opf", '<package xmlns="http://www.idpf.org/2007/opf" version="3.0"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
                   '<dc:title>Clinical results</dc:title><dc:language>en</dc:language></metadata><manifest>'
                   '<item id="a" href="a.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>')
        z.writestr("a.xhtml", '<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Results</title></head><body>'
                   '<p>The patients showed <b>significant</b> improvement.</p></body></html>')
    (mapa / "besedilo.txt").write_text("Clinical results\n\nThe patients showed significant improvement.\n", "utf-8")
    return [mapa / ime for ime in ("word.docx", "pdf.pdf", "knjiga.epub", "besedilo.txt")]


def _pregled_v_wordu(delo, pot: Path, spomin):
    """Izvoz v Word, popravek v njem in uvoz nazaj."""
    import docx
    from .pregled_word import izvozi, uvozi
    izvozi(delo, pot, spomin)
    d = docx.Document(str(pot))
    vrstica = next(v for v in d.tables[0].rows if "izboljšanja" in v.cells[2].text)
    beseda = vrstica.cells[2].paragraphs[0].runs[0]
    beseda.text = beseda.text.replace("izboljšanja", "izboljšanja stanja")
    d.save(str(pot))
    assert len(uvozi(delo, pot, spomin).spremenjene) == 1 and any("izboljšanja stanja" in v.prevod for v in delo.vrstice)


def samotest() -> int:
    from .prevod import Moznosti, Naloga
    from .formati.dvojno import dvojni_pdf
    from .iskanje import poisci
    from .shramba import Spomin
    import pymupdf
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as m:
        mapa = Path(m)
        spomin = Spomin(mapa / "spomin.db")
        for pot in _datoteke(mapa):
            r = Naloga(pot, NadomestniMotor(), Moznosti(pregled=True), spomin).zazeni()
            izhod = r.delo.datoteke[0]
            if izhod.suffix == ".pdf":
                with pymupdf.open(izhod) as d:
                    besedilo = d[0].get_text()
            elif izhod.suffix == ".txt":
                besedilo = izhod.read_text("utf-8-sig")
            else:
                with zipfile.ZipFile(izhod) as z:
                    besedilo = "".join(z.read(i).decode("utf-8") for i in z.namelist() if i.endswith(("document.xml", ".xhtml")))
            besedilo = re.sub(r"\s+", " ", besedilo)
            if "Pri bolnikih je" not in besedilo or "izboljšanja" not in besedilo or "patients" in besedilo or r.delo.opozorila or r.delo.za_preverjanje or not r.delo.pregledano:
                print("NAPAKA", pot.name, r.delo.opozorila)
                return 1
            print("v redu", pot.name)
            _pregled_v_wordu(r.delo, mapa / "pregled.docx", spomin)
            if izhod.suffix == ".pdf":
                dvojni_pdf(pot, izhod, mapa / "oba jezika.pdf")
                with pymupdf.open(mapa / "oba jezika.pdf") as d:
                    assert "patients" in d[0].get_text() and "bolnikih" in d[0].get_text()
                print("v redu PDF z obema jezikoma")
        print("v redu pregled v Wordu")
        assert all("izboljšanja" in z.sl for z in poisci(spomin, "improvement")) and poisci(spomin, "izboljšanje")
        print("v redu iskanje po prevodih")
        spomin._db.close()
    from .stroka import vgrajeni
    print("v redu vgrajeni izrazi:", len(vgrajeni("psihologija")))
    import keyring
    shramba = type(keyring.get_keyring())
    if sys.platform in ("win32", "darwin") and "fail" in shramba.__module__:
        print("NAPAKA sistemska shramba za ključ ni na voljo")
        return 1
    print("v redu shramba ključa:", shramba.__module__)
    from .gui import preizkusi_okno, pripravi_aplikacijo
    pripravi_aplikacijo()
    from .sistem import EnaKopija
    kopija = EnaKopija()
    assert kopija.prva([]) and kopija.streznik.isListening()
    kopija.sprosti()
    print("v redu ena kopija programa")
    preizkusi_okno()
    print("v redu okno")
    return 0
