"""Nadomestek za Claude Code v preizkusih: odgovarja v enaki obliki kot pravi program (preverjeno z različico 2.1.358)."""
import json
import os
import sys
import time

nacin, a = os.environ.get("LAZNI_CLAUDE", ""), sys.argv[1:]
if a[:2] == ["auth", "status"]:
    print(json.dumps({"": {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty", "subscriptionType": "pro"},
                      "odjavljen": {"loggedIn": False, "authMethod": "none", "apiProvider": "firstParty"},
                      "konzola": {"loggedIn": True, "authMethod": "claude.ai", "apiProvider": "firstParty", "subscriptionType": None},
                      "kljuc": {"loggedIn": True, "authMethod": "api_key", "apiProvider": "firstParty"}}.get(nacin, {"loggedIn": True, "authMethod": "oauth_token"})))
    sys.exit()

moznost = lambda ime: a[a.index(ime) + 1]
vhod = json.loads(sys.stdin.buffer.read())["message"]["content"]
with open(os.environ["LAZNI_DNEVNIK"], "a", encoding="utf-8") as f:
    f.write(json.dumps({"model": moznost("--model"), "sistem": open(moznost("--system-prompt-file"), encoding="utf-8").read(), "vhod": vhod, "orodja": moznost("--tools"),
                        "shema": json.loads(moznost("--json-schema")), "kljuci": [k for k in os.environ if k.startswith("ANTHROPIC_")]}) + "\n")


def poslji(**d):
    print(json.dumps(d), flush=True)


def konec(napaka="", omejitev=None, **rezultat):
    if omejitev:
        poslji(type="rate_limit_event", rate_limit_info=omejitev)
    if napaka:
        poslji(type="assistant", error=napaka, message={"content": []})
    poslji(type="result", subtype="success", is_error=bool(napaka), **rezultat)
    sys.exit(bool(napaka))


if nacin == "star":
    sys.exit("error: unknown option '--system-prompt-file'")
poslji(type="system", subtype="init", apiKeySource="/login managed key" if nacin == "skrit kljuc" else "none")
if nacin in ("skrit kljuc", "visi"):
    time.sleep(60)
do = int(time.time()) + 7200
if nacin == "omejitev":
    konec("rate_limit", {"status": "rejected", "resetsAt": do, "isUsingOverage": False}, result="You've hit your 5-hour limit")
if nacin in ("authentication_failed", "model_not_found", "overloaded", "max_output_tokens"):
    konec(nacin, result="API Error")
if nacin == "zavrnitev" and "opus" in moznost("--model"):
    konec("invalid_request", stop_reason="refusal", result="API Error")
if "blocks" in moznost("--json-schema"):
    odgovor = {"blocks": [{"kind": "paragraph", "text": "Stran »ena«.", "rows": []}]}
elif "alternatives" in moznost("--json-schema"):
    poved = json.loads(vhod[0]["text"].rsplit("\n\n", 1)[1])["sentence"]
    pred, izbrano, za = poved.replace("⟧", "⟦").split("⟦")
    odgovor = {"alternatives": [{"wording": "majčken", "sentence": f"{pred}majčken{za}", "note": "pogovorno", "source_term": "small", "base_form": "majčken"}]}
else:
    odgovor = {"translations": [{"id": o["id"], "text": "Vzorec je bil majhen."} for o in json.loads(vhod[0]["text"])["segments"]]}
konec(omejitev={"status": "rejected", "resetsAt": do, "isUsingOverage": True} if nacin == "doplacilo" else {"status": "allowed", "isUsingOverage": False},
      structured_output=odgovor, stop_reason="tool_use")
