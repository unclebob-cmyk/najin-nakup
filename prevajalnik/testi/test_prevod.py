"""Potek prevajanja: ponovni poskusi, spomin, izrazi, napake in zahteve, ki gredo k Claudu."""
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from prevajalnik.claude import ClaudeMotor, NapakaPovezave, PREGLED, Preklicano, SHEMA_PREGLEDA, SISTEM, Zavrnjeno
from prevajalnik.prevod import Moznosti, Naloga, obseg_dokumenta, oceni
from pomoc import Motor
from prevajalnik.shramba import Nastavitve, Slovarcek, Spomin, izrazi_v_besedilu


def besedilo(pot, odstavkov=40):
    pot.write_text("\n\n".join(f"Paragraph number {n} describes the sample." + " More words follow here." * 20 for n in range(odstavkov)), "utf-8")
    return pot


def test_spomin_po_napaki_nadaljuje(tmp_path):
    pot, spomin = besedilo(tmp_path / "a.txt"), Spomin()

    class Pade(Motor):
        def prevedi(self, *a, **k):
            if len(self.klici) >= 2:
                raise NapakaPovezave("ni povezave")
            return super().prevedi(*a, **k)

    with pytest.raises(NapakaPovezave):
        Naloga(pot, Pade(), Moznosti(), spomin).zazeni()
    assert not list(tmp_path.glob("*slovensko*"))
    shranjeno = spomin.stevilo() - 1                # brez seznama izrazov
    assert shranjeno > 0
    motor = Motor()
    Naloga(pot, motor, Moznosti(), spomin).zazeni()
    assert sum(len(k[0]) for k in motor.klici) == 40 - shranjeno
    tretji = Motor()
    r = Naloga(pot, tretji, Moznosti(), spomin).zazeni()
    assert not tretji.klici and r.znakov == 0 and r.delo.datoteke[0].name == "a (slovensko) 2.txt"


def test_sprememba_izraza_prevede_samo_prizadete(tmp_path):
    (tmp_path / "a.txt").write_text("The sample was taken.\n\nThe patient left.\n", "utf-8")
    spomin = Spomin()
    Naloga(tmp_path / "a.txt", Motor(), Moznosti(), spomin).zazeni()
    motor = Motor()
    Naloga(tmp_path / "a.txt", motor, Moznosti(izrazi=[("sample", "vzorec"), ("liver", "jetra")]), spomin).zazeni()
    assert [o["text"] for k in motor.klici for o in k[0]] == ["The sample was taken."]
    assert motor.sistem[2] == [("sample", "vzorec")]


def test_slab_odgovor_ponovi_in_oznaci(tmp_path):
    (tmp_path / "a.txt").write_text("First part with 15 mg.\n\nSecond part.\n", "utf-8")

    class Pozabljiv(Motor):
        def prevedi(self, odseki, prej, opomba=""):
            super().prevedi(odseki, prej, opomba)
            return {o["id"]: "Prvi del s 51 mg." if "First" in o["text"] else "Drugi del." for o in odseki if opomba or o["id"] != 2}

    motor = Pozabljiv()
    r = Naloga(tmp_path / "a.txt", motor, Moznosti(), Spomin()).zazeni()
    assert len(motor.klici) == 2 and [o["id"] for o in motor.klici[1][0]] == [2]
    assert r.delo.za_preverjanje == 1 and "Preveri številke: 15" in r.delo.primerjava()


ANGLESKO = "The treatment of the patients with the disease was started by the team in the first week of the study.\n"
SLOVENSKO = "Zdravljenje bolnikov s to boleznijo je ekipa začela v prvem tednu raziskave."


@pytest.mark.parametrize("drugi, opozoril", [(SLOVENSKO, 0), (ANGLESKO.strip(), 1)])
def test_neprevedeno_zahteva_znova_in_oznaci(tmp_path, drugi, opozoril):
    (tmp_path / "a.txt").write_text(ANGLESKO, "utf-8")
    spomin, motor = Spomin(), Motor(lambda t: t)

    def prevedi(odseki, prej, opomba="", prvi=motor.prevedi):
        izid = prvi(odseki, prej, opomba)
        return {1: drugi} if opomba else izid
    motor.prevedi = prevedi
    r = Naloga(tmp_path / "a.txt", motor, Moznosti(), spomin).zazeni()
    assert len(motor.klici) == 2 and "not in Slovenian" in motor.klici[1][2]
    assert r.delo.datoteke[0].read_text("utf-8-sig").strip() == drugi and r.delo.za_preverjanje == opozoril
    assert spomin.stevilo() == 1 - opozoril         # česar ne potrdimo, naslednjič poskusimo znova


def test_zavrnjen_odstavek_ne_ustavi_ostalih(tmp_path):
    pot = besedilo(tmp_path / "a.txt", 7)

    class Obcutljiv(Motor):
        def prevedi(self, odseki, *a, **k):
            if any("number 3" in o["text"] for o in odseki):
                raise Zavrnjeno("refusal")
            return super().prevedi(odseki, *a, **k)

    r = Naloga(pot, Obcutljiv(), Moznosti(), Spomin()).zazeni()
    izhod = r.delo.datoteke[0].read_text("utf-8-sig")
    assert r.delo.za_preverjanje == 1 and "Paragraph number 3 describes" in izhod and izhod.count("deščribeša") == 6


def test_uporabnik_popravi_ali_prekine_izraze(tmp_path):
    pot = besedilo(tmp_path / "a.txt")
    motor = Motor()
    Naloga(pot, motor, Moznosti(izrazi=[("Paragraph", "odstavek")]), Spomin(), potrdi_izraze=lambda p, i, s: [("sample", "primerek")]).zazeni()
    assert motor.sistem[0] == "preizkus" and motor.sistem[2] == [("Paragraph", "odstavek"), ("sample", "primerek")]
    with pytest.raises(Preklicano):
        Naloga(pot, motor, Moznosti(), Spomin(), potrdi_izraze=lambda *_: None).zazeni()


def test_slovarcek_in_nastavitve(tmp_path):
    (tmp_path / "x.csv").write_bytes("Angleško;Slovensko\nstudy;študija\n;prazno\n".encode("cp1250"))
    assert Slovarcek.preberi(tmp_path / "x.csv") == [("study", "študija")]
    s = Slovarcek()
    s.dodaj([("Study", "raziskava"), ("study", "študija")])
    assert Slovarcek().izrazi == [("study", "študija")]
    assert izrazi_v_besedilu([("study", "a"), ("arm", "b")], "Two studies of armour") == [("study", "a")]
    n = Nastavitve()
    n["stroka"] = "pravo"
    n.shrani()
    (n.pot).write_text(n.pot.read_text("utf-8").replace('"pokazi_izraze": false', '"pokazi_izraze": "da"'), "utf-8")
    assert Nastavitve()["stroka"] == "pravo" and Nastavitve()["pokazi_izraze"] is False


# ---------- pravi klici knjižnice anthropic na lokalni strežnik ----------

class Streznik(BaseHTTPRequestHandler):
    zahteve: list = []
    odgovori: list = []

    def do_POST(self):
        telo = json.loads(self.rfile.read(int(self.headers["content-length"])))
        type(self).zahteve.append((self.path, dict(self.headers), telo))
        odgovor = type(self).odgovori.pop(0)
        if isinstance(odgovor, tuple):
            koda, vrsta, sporocilo = odgovor
            self._poslji(koda, "application/json", json.dumps({"type": "error", "error": {"type": vrsta, "message": sporocilo}}))
            return
        ustavitev = odgovor.get("s", "end_turn")
        deli = odgovor["t"] if isinstance(odgovor["t"], list) else [odgovor["t"]]
        bloki = []
        for i, besedilo in enumerate(deli, 1):
            bloki += [{"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}},
                      {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": besedilo}},
                      {"type": "content_block_stop", "index": i}]
        dogodki = [
            {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": telo["model"], "content": [], "stop_reason": None,
                                                  "stop_sequence": None, "usage": {"input_tokens": 100, "output_tokens": 1, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 0}}},
            {"type": "content_block_start", "index": 0, "content_block": {"type": "thinking", "thinking": "", "signature": ""}},
            {"type": "content_block_stop", "index": 0},
            *bloki,
            {"type": "message_delta", "delta": {"stop_reason": ustavitev, "stop_sequence": None}, "usage": {"output_tokens": 50}},
            {"type": "message_stop"}]
        if odgovor.get("prekini"):
            dogodki = dogodki[:5] + [{"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}]
        self._poslji(200, "text/event-stream", "".join(f"event: {d['type']}\ndata: {json.dumps(d)}\n\n" for d in dogodki))

    def _poslji(self, koda, vrsta, telo):
        self.send_response(koda)
        self.send_header("content-type", vrsta)
        self.send_header("content-length", str(len(telo.encode())))
        self.send_header("x-should-retry", "false")
        self.end_headers()
        self.wfile.write(telo.encode())

    def log_message(self, *_):
        pass


@pytest.fixture
def motor(monkeypatch):
    s = ThreadingHTTPServer(("127.0.0.1", 0), Streznik)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("ANTHROPIC_BASE_URL", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    for ime in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN"):
        monkeypatch.delenv(ime, raising=False)
    monkeypatch.setattr(threading.Event, "wait", lambda self, t=None, _w=threading.Event.wait: _w(self, None if t is None else min(t, 0.01)))
    Streznik.zahteve, Streznik.odgovori = [], []
    yield ClaudeMotor("sk-ant-preizkus")
    s.shutdown()
    s.server_close()


PREVOD = {"t": json.dumps({"translations": [{"id": 1, "text": "Živjo"}]})}


def test_zahteva(motor):
    motor.pripravi("kardiologija", "Bralca tikaj.", [("heart", "srce")])
    Streznik.odgovori = [PREVOD]
    assert motor.prevedi([{"id": 1, "kind": "paragraph", "text": "Hello"}], "Before") == {1: "Živjo"}
    pot, glave, telo = Streznik.zahteve[0]
    assert pot.startswith("/v1/messages") and "server-side-fallback" in {k.lower(): v for k, v in glave.items()}["anthropic-beta"]
    assert telo["model"] == "claude-opus-5-6" and telo["stream"] and telo["fallbacks"] == "default"
    assert telo["output_config"]["effort"] == "medium" and telo["output_config"]["format"]["type"] == "json_schema"
    assert not {"temperature", "top_p", "top_k", "tool_choice", "thinking"} & set(telo)
    sistem = telo["system"][0]
    assert sistem["cache_control"] == {"type": "ephemeral"} and sistem["text"].startswith(SISTEM)
    assert all(d in sistem["text"] for d in ("kardiologija", "heart → srce", "Bralca tikaj."))
    vsebina = json.loads(telo["messages"][0]["content"])
    assert vsebina["context_before"] == "Before" and "Slovenian" in vsebina["translate_into"]
    assert "sl-SI" in sistem["text"] and "Croatian" in sistem["text"]
    assert motor.poraba.cena(motor.model) == pytest.approx((100 * 4 + 50 * 20 + 1000 * 0.2) / 1e6)


def test_zahteva_za_drugi_pregled(motor):
    motor.pripravi("psihologija", "", [("anxiety", "tesnoba")])
    ugotovitve = [{"id": 1, "type": "negation", "explanation": "Izpuščen je »ne«. ", "suggestion": ""}]
    Streznik.odgovori = [{"t": json.dumps({"findings": ugotovitve})}]
    assert motor.preglej([{"id": 1, "source": "It is not.", "translation": "Je."}], "Before") == [(1, "zanikanje", "Izpuščen je »ne«.", "")]
    telo = Streznik.zahteve[0][2]
    sistem = telo["system"][0]["text"]
    assert sistem.startswith(PREGLED) and SISTEM not in sistem and all(d in sistem for d in ("anxiety → tesnoba", "idr."))
    assert telo["output_config"]["format"]["schema"] == SHEMA_PREGLEDA
    assert json.loads(telo["messages"][0]["content"])["segments"][0]["translation"] == "Je."


def test_ponovitve_in_zavrnitev(motor):
    odsek = [{"id": 1, "kind": "paragraph", "text": "Hello"}]
    Streznik.odgovori = [{"t": "{", "prekini": True}, {"t": '{"tra', "s": "schema_enforcement_failed"}, PREVOD]
    assert motor.prevedi(odsek, "") == {1: "Živjo"}
    Streznik.odgovori = [{"t": [PREVOD["t"][:20], PREVOD["t"][20:]]}]        # odgovor je sredi besedila prevzel drug model
    assert motor.prevedi(odsek, "") == {1: "Živjo"}
    Streznik.odgovori = [{"t": "", "s": "refusal"}]
    with pytest.raises(Zavrnjeno):
        motor.prevedi(odsek, "")


@pytest.mark.parametrize("odgovor, sporocilo", [
    ((401, "authentication_error", "invalid x-api-key"), "Ključ za Claude API ni pravilen"),
    ((400, "invalid_request_error", "Your credit balance is too low"), "ni dovolj dobroimetja"),
    ((402, "billing_error", "x"), "ni dovolj dobroimetja"),
    ((429, "rate_limit_error", "x"), "omejitev porabe"),
    ((404, "not_found_error", "x"), "Izbrani model"),
    ((529, "overloaded_error", "x"), "preobremenjen"),
])
def test_napake_povezave(motor, odgovor, sporocilo):
    Streznik.odgovori = [odgovor]
    with pytest.raises(NapakaPovezave, match=sporocilo):
        motor.prevedi([], "")


def test_preklic_med_odgovorom(motor):
    Streznik.odgovori = [PREVOD]
    motor.preklic.set()
    with pytest.raises(Preklicano):
        motor.prevedi([], "")


def test_ocena_se_prilagodi_porabi(tmp_path):
    from prevajalnik.formati import odpri
    dok = odpri(besedilo(tmp_path / "a.txt"))
    znakov = obseg_dokumenta(dok)
    od, do = oceni(znakov, "claude-opus-5-6", {})
    assert 0.05 < od < do < 1
    od, do = oceni(znakov, "claude-opus-5-6", {"claude-opus-5-6": (100_000, 1.0)})
    assert od < znakov / 100_000 < do
