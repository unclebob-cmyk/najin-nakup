"""Psihologija: vgrajeni izrazi, pravila zapisa in seznam literature."""
import csv
import re
from pathlib import Path

import pytest

from pomoc import Motor
from prevajalnik import stroka
from prevajalnik.claude import ClaudeMotor
from prevajalnik.prevod import Moznosti, Naloga, obseg_dokumenta
from prevajalnik.formati import odpri
from prevajalnik.segment import Segment, oznaci_literaturo
from prevajalnik.shramba import Nastavitve, Spomin, izrazi_v_besedilu


def test_vgrajeni_izrazi_so_urejeni():
    with open(Path(stroka.__file__).parent / "podatki/psihologija.csv", encoding="utf-8", newline="") as f:
        vrstice = list(csv.reader(f, delimiter=";"))
    assert vrstice[0] == ["en", "sl", "vir", "tudi"] and all(len(v) == 4 and v[0] and v[1] and v[0] == v[0].strip() and v[1] == v[1].strip() for v in vrstice)
    angleski = [v[0].lower() for v in vrstice]
    assert len(angleski) == len(set(angleski)) > 300
    assert not [v for v in vrstice if set("ćđ") & set(v[1].lower())]


@pytest.mark.parametrize("podrocje, je", [("psihologija", True), ("Klinična psihologija in psihoterapija", True), ("nevropsihologija", True),
                                          ("kardiologija", False), ("", False)])
def test_podrocje(podrocje, je):
    assert bool(stroka.vgrajeni(podrocje)) == bool(stroka.pravila(podrocje)) == je


@pytest.mark.parametrize("besedilo, izraz", [
    ("Cognitive-behavioural therapy was offered.", "cognitive behavioral therapy"), ("Wellbeing improved.", "well-being"),
    ("Two meta-analyses exist.", "meta-analysis"), ("posttraumatic stress disorder", "post-traumatic stress disorder"),
    ("Structural equation modelling", "structural equation modeling"), ("a randomised controlled trial", "randomized controlled trial"),
    ("coping strategies", "coping strategy")])
def test_razlicni_zapisi_istega_izraza(besedilo, izraz):
    assert izraz in [en for en, _ in izrazi_v_besedilu(stroka.vgrajeni("psihologija"), besedilo)]


def test_izrazi_in_pravila_pridejo_v_navodila(tmp_path):
    (tmp_path / "a.txt").write_text("Anxiety and attachment were measured.\n\nResilience was not.\n", "utf-8")
    motor = Motor()
    r = Naloga(tmp_path / "a.txt", motor, Moznosti("psihologija", izrazi=[("resilience", "prožnost")]), Spomin()).zazeni()
    assert motor.sistem[2] == [("resilience", "prožnost")]                          # uporabnikov izraz ima prednost
    assert set(motor.sistem[3]) == {("anxiety", "anksioznost"), ("attachment", "navezanost")}
    assert ("anxiety", "anksioznost") in r.delo.strokovni and "anksioznost" in r.delo.primerjava()
    m = ClaudeMotor("x")
    m.pripravi(*motor.sistem)
    assert "anxiety → anksioznost" in m.sistem and "Smith idr. (2019)" in m.sistem and "resilience → prožnost" in m.sistem
    m.pripravi("kardiologija", "", [])
    assert "idr." not in m.sistem


def test_literatura_ostane_v_izvirniku(tmp_path):
    vnos = "Beck, A. T., Ward, C. H., & Mendelson, M. (1961). An inventory for measuring depression. Archives of General Psychiatry, 4, 561–571."
    (tmp_path / "a.txt").write_text(f"Smith, J. (2019) said that.\n\nReferences\n\n{vnos}\n\nAuthor note follows here.\n", "utf-8")
    motor = Motor()
    r = Naloga(tmp_path / "a.txt", motor, Moznosti(), Spomin()).zazeni()
    assert vnos in r.delo.datoteke[0].read_text("utf-8-sig")
    assert [o["text"] for k in motor.klici for o in k[0]] == ["Smith, J. (2019) said that.", "References", "Author note follows here."]
    assert obseg_dokumenta(odpri(tmp_path / "a.txt")) == sum(len(o["text"]) for o in motor.klici[0][0])
    assert vnos not in r.delo.primerjava()


def test_prepoznani_vnosi_literature():
    vnosi = ["References", "van der Kolk, B. A. (2014). The body keeps the score.", "12. Smith JA, Jones B. Title. J Psychol. 2019;3:1.",
             "American Psychiatric Association. (2013). Diagnostic and statistical manual (5th ed.).", "Öhman, A., & Mineka, S. (2001). Fears."]
    drugo = ["Correspondence concerning this article should be addressed to J. Smith, 2019.", "John A. Smith received his degree in 2019.",
             "In 2019, the sample was extended."]
    s = [Segment(b) for b in vnosi + drugo]
    assert oznaci_literaturo(s) == 4 and [x.vir for x in s] == [False] + [True] * 4 + [False] * 3


def test_stare_nastavitve(tmp_path):
    n = Nastavitve()
    assert n["stroka"] == "psihologija"
    n.pot.write_text('{"podrocje": "pravo", "model": "claude-sonnet-5-6"}', "utf-8")
    assert Nastavitve()["stroka"] == "pravo" and Nastavitve()["model"] == "claude-sonnet-5-6"


def test_literatura_v_pdf_z_visecim_zamikom(tmp_path):
    from test_epub_txt_pdf import pdf
    vnosi = ["Neff, K. D. (2003). Self-compassion: An alternative conceptualization of a healthy attitude toward oneself. <i>Self and Identity, 2</i>(2), 85–101.",
             "Spitzer, R. L., Kroenke, K., Williams, J. B. W., &amp; Löwe, B. (2006). A brief measure for assessing generalized anxiety disorder: The GAD-7. "
             "<i>Archives of Internal Medicine, 166</i>(10), 1092–1097.",
             "American Psychiatric Association. (2013). <i>Diagnostic manual</i>.",
             "Connor, K. M., &amp; Davidson, J. R. T. (2003). Development of a new resilience scale: The Connor-Davidson Resilience Scale (CD-RISC). "
             "<i>Depression and Anxiety, 18</i>(2), 76–82."]
    telo = ("<h2>References</h2>" + "".join(f"<p style='margin:0 0 0 18px;text-indent:-18px;font-size:10px'>{v}</p>" for v in vnosi) +
            "<h2>Appendix</h2><p style='font-size:10px'>The items of the scale are available from the first author.</p>")
    dok = odpri(pdf(tmp_path / "a.pdf", [[((60, 60, 300, 700), telo)]]))
    assert dok.literatura == 4 and [s.vir for s in dok.segmenti] == [False] + [True] * 4 + [False] * 2
    assert [s.besedilo[:8] for s in dok.segmenti[1:5]] == ["Neff, K.", "Spitzer,", "American", "Connor, "]


def test_preverjeni_izrazi_imajo_naslov_vira():
    viri = stroka.viri()
    assert len(viri) > 250 and all(re.match(r"(MKB-10-AM \(F\d\d(\.\d)?\), )?https?://\S+$", v) for v in viri.values())
    assert set(viri) <= {en for en, _ in stroka.vgrajeni("psihologija")}
