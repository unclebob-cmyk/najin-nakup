"""Preverjanje izrazov v prevodu in drugi pregled pomena."""
import pytest

from okolje import word
from pomoc import Motor
from prevajalnik import stroka
from prevajalnik.claude import NapakaPovezave, Preklicano, Zavrnjeno
from prevajalnik.delo import PREGLED, Delo, Vrstica
from prevajalnik.preverjanje import opozorila_o_izrazih, uporabljen, zdruzi_opombe
from prevajalnik.prevod import Moznosti, Naloga, kljuc_porabe, oceni, prevedi_besedilo, prevedi_znova, preveri_pomen
from prevajalnik.shramba import Spomin
from prevajalnik.stroka import vgrajeni

STROKA = vgrajeni("psihologija")


@pytest.mark.parametrize("izraz, prevod", [
    ("psihološka odpornost", "povezanost s psihološko odpornostjo"), ("motnja hranjenja", "pogostost motenj hranjenja"),
    ("anksiozna motnja", "osebe z anksioznimi motnjami"), ("priložnostni vzorec", "na priložnostnem vzorcu"), ("čustvo", "izražanje čustev"),
    ("učinek tal", "nismo našli učinkov tal"), ("avtomatske misli", "negativnih avtomatskih misli"), ("udeleženec", "od udeležencev in udeleženk"),
    ("vrstnik", "med vrstniki"), ("učna uspešnost", "z učno uspešnostjo"), ("teorija uma", "razvoj teorije uma"), ("sram", "občutki sramu"),
    ("depresija", "stopnja depresivnosti"), ("gnus", "z gnusom"), ("starejši odrasli", "pri starejših odraslih"), ("velikih pet", "model velikih petih faktorjev"),
    ("ne-varna navezanost", "ne-varno navezani otroci so imeli ne-varno navezanost"), ("tesnoba, anksioznost", "anksioznosti"),
    ("z dogodkom povezan potencial", "amplituda z dogodki povezanih potencialov"), ("spoprijemanje (coping)", "strategije spoprijemanja"),
    ("lokus kontrole", "z notranjim lokusom kontrole"), ("predsodek", "zmanjševanje predsodkov"), ("dražljaj", "ob dražljajih"),
    ("latentna spremenljivka", "pet latentnih spremenljivk"), ("faktorska nasičenost", "faktorske nasičenosti so bile visoke"),
])
def test_izraz_v_drugem_sklonu(izraz, prevod):
    assert uporabljen(izraz, prevod)


@pytest.mark.parametrize("izraz, prevod", [
    ("anksioznost", "raven tesnobe"), ("psihološka odpornost", "psihološka prožnost"), ("ne-varna navezanost", "nevarna navezanost"),
    ("zanesljivost", "veljavnost vprašalnika"), ("razpoloženje", "afekt udeležencev"), ("stališče", "odnos do dela"),
])
def test_drug_izraz(izraz, prevod):
    assert not uporabljen(izraz, prevod)


def test_opozorila_o_izrazih():
    preveri = lambda en, sl, moji=(): opozorila_o_izrazih(en, sl, moji, [i for i in STROKA if i[0].lower() not in {m[0] for m in moji}])
    assert preveri("Anxiety disorders were common.", "Anksiozne motnje so bile pogoste.") == []
    assert preveri("<g1>Anxiety</g1> was high.", "<g1>Tesnoba</g1> je bila visoka.") == ["Preveri izraz: za anxiety je v stroki običajno anksioznost."]
    assert preveri("Anxiety was high.", "Anksioznost je bila visoka.", [("anxiety", "tesnoba")]) == ["Izraz s seznama ni uporabljen: anxiety → tesnoba."]
    assert preveri("Social anxiety and anxiety were high.", "Socialna tesnoba in tesnoba sta bili visoki.", [("anxiety", "tesnoba")]) == []
    assert preveri("It was published in a peer-reviewed journal.", "Objavljeno je bilo v recenzirani reviji.") == []
    assert preveri("Peers were asked.", "Vprašali so kolege.") == ["Preveri izraz: za peer je v stroki običajno vrstnik."]


def test_vsak_vgrajeni_izraz_prepozna_samega_sebe():
    for en, sl in STROKA:
        assert opozorila_o_izrazih(f"The {en} was studied.", f"Proučevali so: {sl}.", [], STROKA) == [], en


def test_druga_uveljavljena_oblika_ni_oznacena():
    vgrajeni = [("social support", "socialna opora"), ("statistically significant", "statistično pomemben")]
    en = "Social support was a statistically significant predictor."
    assert opozorila_o_izrazih(en, "Socialna podpora je bila statistično značilen napovednik.", [], vgrajeni) == []
    assert opozorila_o_izrazih(en, "Družbena pomoč je bila statistično pomemben napovednik.", [], vgrajeni) == ["Preveri izraz: za social support je v stroki običajno socialna opora."]
    # Izraz, ki ga določi uporabnik, mora biti uporabljen natanko tak.
    assert len(opozorila_o_izrazih(en, "Socialna podpora je bila statistično značilen napovednik.", [("social support", "socialna opora")], [])) == 1


def test_uveljavljene_oblike_iz_povzetkov_niso_oznacene():
    for en, sl in (("Resilience was high.", "Odpornost je bila visoka."), ("They described coping with stress.", "Opisali so soočanje s stresom."),
                   ("Emotion regulation was measured.", "Merili smo regulacijo čustev."), ("They compared themselves with peers.", "Primerjali so se s sovrstniki."),
                   ("Well-being improved.", "Njihovo počutje se je izboljšalo."), ("It is a personality trait.", "To je osebnostna poteza.")):
        assert opozorila_o_izrazih(en, sl, [], STROKA) == [], en
    assert opozorila_o_izrazih("Self-esteem was low.", "Samopodoba je bila nizka.", [], STROKA)       # drug pojem


def test_ista_opomba_o_izrazu_je_v_dokumentu_enkrat(prevedi, tmp_path):
    prevod = lambda t: "Številka iz skupine je bila izmerjena: tesnoba je bila visoka." if "nxiety" in t else "Vprašali so kolege, kaj menijo."
    pot = word(tmp_path / "a.docx", *[f"Anxiety was high in group {'abcdefghijklmnopqrstuvwxyz'[n]}." for n in range(23)], "Peers were asked what they think.")
    delo = prevedi(pot, Motor(prevod), podrocje="psihologija")[0].delo
    opombe = [v.opozorila for v in delo.vrstice]
    assert opombe[0] == ["Preveri izraz: za anxiety je v stroki običajno anksioznost. Enako še v 22 odstavkih."] and not any(opombe[1:23])
    assert opombe[23] == ["Preveri izraz: za peer je v stroki običajno vrstnik."] and delo.za_preverjanje == 2


def test_zdruzi_opombe():
    V = lambda prevod, *opombe: Vrstica("x", prevod, opozorila=list(opombe))
    anks, odp = "Preveri izraz: za anxiety je v stroki običajno anksioznost.", "Preveri izraz: za resilience je v stroki običajno psihološka odpornost."
    vrstice = [V("Odpornost.", odp), V("Tesnoba.", "Preveri številke: 5.", anks), V("Strah.", anks, odp), V("Preveri."), V("Strah.", anks, PREGLED + "x")]
    assert zdruzi_opombe(vrstice)
    # »Odpornost« je uveljavljena oblika, zato opomba iz starejše različice odpade; druge vrste opomb ostanejo.
    assert [v.opozorila for v in vrstice] == [[], ["Preveri številke: 5.", anks + " Enako še v 2 odstavkih."], [odp], [], [PREGLED + "x"]]
    assert not zdruzi_opombe(vrstice)
    vrstice[3].opozorila = [anks]                       # na novo preveden odstavek
    assert zdruzi_opombe(vrstice) and vrstice[1].opozorila[1].endswith("Enako še v 3 odstavkih.") and not vrstice[3].opozorila
    dve = [V("Strah.", anks), V("Strah.", anks)]
    assert zdruzi_opombe(dve) and dve[0].opozorila == [anks + " Enako še v 1 odstavku."]


def test_po_popravku_gre_skupna_opomba_naprej(tmp_path):
    spomin = Spomin(tmp_path / "s.sqlite")
    opomba = "Preveri izraz: za anxiety je v stroki običajno anksioznost."
    def novo():
        vrstice = [Vrstica(f"Anxiety {n}", f"Tesnoba {n}", opozorila=[opomba]) for n in range(5)] + [Vrstica("Peers", "Vrstniki")]
        assert zdruzi_opombe(vrstice)
        return Delo(tmp_path / "a.docx", [], vrstice, strokovni=STROKA)
    opombe = lambda d: {n: v.opozorila for n, v in enumerate(d.vrstice) if v.opozorila}
    d = novo()
    assert opombe(d) == {0: [opomba + " Enako še v 4 odstavkih."]}
    d.popravi(0, "Anksioznost 0", spomin)                                   # želi običajni izraz, zato ga program ponudi še v ostalih
    assert opombe(d) == {1: [opomba + " Enako še v 3 odstavkih."]}
    d.popravi(1, "Tesnoba, 1", spomin)                                      # ta izraz je izbral uporabnik
    assert not opombe(d)
    d = novo()
    d.potrdi([0], spomin)
    assert not opombe(d)
    d = novo()                                                              # nov prevod prvega odstavka opombe za ostale ne izbriše
    prevedi_znova(d, [0], Motor(lambda t: "Anksioznost 0"), spomin, "drugače")
    assert opombe(d) == {1: [opomba + " Enako še v 3 odstavkih."]}
    d = novo()
    prevedi_znova(d, [0], Motor(lambda t: "Strah 0"), spomin, "drugače")
    assert sum(map(len, opombe(d).values())) == 1 and "Enako še v" in str(opombe(d))


def test_druge_oblike_niso_kar_isti_izraz():
    vgrajeni = dict(stroka.vgrajeni("psihologija"))
    for en, oblike in stroka.druge_oblike().items():
        assert all(o and o == o.strip() and o != vgrajeni[en] for o in oblike), en


# ---------- drugi pregled pomena ----------

class Pregledovalec(Motor):
    """Opombo napiše pri odstavkih, v katerih je dano besedilo."""

    def __init__(self, iskano="number 2", napaka=None):
        super().__init__()
        self.iskano, self.napaka = iskano, napaka

    def preglej(self, odseki, prej):
        super().preglej(odseki, prej)
        if self.napaka:
            self.napaka(odseki, len(self.pregledi))
        return [(o["id"], "zanikanje", "Izpuščen je »ne«.", "»ni opisano«") for o in odseki if self.iskano in o["source"]] + [(99, "pomen", "Neobstoječ odstavek.", "")]


def besedilo(pot, koliko=5, dolzina=400):
    pot.write_text("\n\n".join(f"Paragraph number {n} describes the sample. " + "The result was stable over time. " * (dolzina // 32) for n in range(koliko)), "utf-8")
    return pot


OPOMBA = "Drugi pregled (zanikanje): Izpuščen je »ne«. Predlog: »ni opisano«"


def test_drugi_pregled_oznaci_in_se_ne_placa_dvakrat(tmp_path):
    spomin, motor = Spomin(), Pregledovalec()
    pot = besedilo(tmp_path / "a.txt")
    d = Naloga(pot, motor, Moznosti(pregled=True), spomin).zazeni().delo
    assert d.pregledano and not d.opozorila and [v.opozorila for v in d.vrstice] == [[], [], [OPOMBA], [], []]
    assert d.vrstice[2].opombe == ["Izpuščen je »ne«. Predlog: »ni opisano«"] and d.za_preverjanje == 1
    assert motor.pregledi[0][0][0].keys() == {"id", "source", "translation"}
    d.shrani(spomin)
    assert Delo.nalozi(spomin, d.id).pregledano and spomin.dela()[0][1]["pregledano"]
    znova = Pregledovalec()
    d = Naloga(pot, znova, Moznosti(pregled=True), spomin).zazeni().delo
    assert d.vrstice[2].opozorila == [OPOMBA] and not znova.klici and not znova.pregledi
    brez = Pregledovalec()
    assert not Naloga(pot, brez, Moznosti(), spomin).zazeni().delo.pregledano and not brez.pregledi


def test_prevod_ostane_ce_se_pregled_ustavi(tmp_path):
    def prekini(napaka):
        def sprozi(odseki, klic):
            if klic > 1:
                raise napaka
        return sprozi
    for n, napaka in enumerate((NapakaPovezave("Ni povezave."), Preklicano())):
        spomin = Spomin(tmp_path / f"{n}.db")
        d = Naloga(besedilo(tmp_path / f"{n}.txt", 30, 900), Pregledovalec(napaka=prekini(napaka)), Moznosti(pregled=True), spomin).zazeni().delo
        assert d.datoteke[0].exists() and not d.pregledano and "se je ustavil" in d.opozorila[0]
        assert d.vrstice[2].opozorila == [OPOMBA] and all(v.prevod for v in d.vrstice)
        motor = Pregledovalec()
        assert 2 in preveri_pomen(d, motor, spomin) and d.pregledano and not d.opozorila
        assert sum(len(o) for o, _ in motor.pregledi) < 30                      # že pregledani odstavki se ne pošljejo še enkrat


def test_sporen_odstavek_ne_ustavi_pregleda(tmp_path):
    def zavrni(odseki, _):
        if any("number 3" in o["source"] for o in odseki):
            raise Zavrnjeno("refusal")
    d = Naloga(besedilo(tmp_path / "a.txt"), Pregledovalec(napaka=zavrni), Moznosti(pregled=True), Spomin()).zazeni().delo
    assert d.pregledano and d.vrstice[2].opozorila == [OPOMBA] and "ni bilo mogoče preveriti" in d.opozorila[0]


def test_rocnih_popravkov_ne_pregleduje_novi_prevod_pa(tmp_path):
    spomin = Spomin()
    d = Naloga(besedilo(tmp_path / "a.txt"), Motor(), Moznosti(), spomin).zazeni().delo
    d.popravi(2, "Moj prevod.", spomin)
    motor = Pregledovalec("number")
    assert preveri_pomen(d, motor, spomin) == [0, 1, 3, 4] and d.vrstice[2].opozorila == []
    d.potrdi([0], spomin)
    d.izrazi = [("result", "izid")]
    prevedi_znova(d, [0], motor, spomin)
    assert d.vrstice[0].opozorila == ["Izraz s seznama ni uporabljen: result → izid.", OPOMBA]


def test_pregled_prilepljenega_besedila():
    prevod, opozorila = prevedi_besedilo("Paragraph number 2 is short.", Pregledovalec(), Moznosti(pregled=True), Spomin())
    assert prevod and opozorila == [OPOMBA]


def test_ocena_s_pregledom():
    brez, s = oceni(50_000, "claude-opus-5-6", {}), oceni(50_000, "claude-opus-5-6", {}, True)
    assert 1.3 < s[0] / brez[0] < 1.5 and 0.6 < s[0] < 0.75 and 1.35 < s[1] < 1.5          # »od 0,7 do 1,5 dolarja« na prvi strani
    assert oceni(1000, "claude-opus-5-6", {kljuc_porabe("claude-opus-5-6", True): (100_000, 10)}, True)[0] == pytest.approx(0.08)
