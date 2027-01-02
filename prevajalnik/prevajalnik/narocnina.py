"""Prevajanje prek Claude Code: poraba gre iz uporabnikove naročnine na Claude, brez doplačila.

Program zažene nespremenjeni Claude Code, v katerega se uporabnik prijavi sam. Gesla in prijave ne vidi in ne hrani."""
from __future__ import annotations

import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from .claude import MODELI, PREGLED, PRIVZETI_MODEL, SISTEM, ClaudeMotor, NapakaPovezave, Poraba, Preklicano, Zavrnjeno
from .shramba import mapa_podatkov

log = logging.getLogger(__name__)

NAJVEC_SEKUND = 1200
BREZ_PRIPISOV = json.dumps({"attribution": {"commit": "", "pr": ""}})        # navodila za programerje pri prevodu samo motijo
# Namestitev in prijava po navodilih na code.claude.com/docs/en/setup; celotna pot deluje tudi v že odprtem oknu.
UKAZ = ('irm https://claude.ai/install.ps1 | iex; & "$env:USERPROFILE\\.local\\bin\\claude.exe" auth login' if sys.platform == "win32" else
        "curl -fsSL https://claude.ai/install.sh | bash && ~/.local/bin/claude auth login")
NI_NAROCNINA = ("Claude Code je prijavljen tako, da se poraba plačuje posebej. V nastavitvah znova kopiraj ukaz in se prijavi z računom, "
                "na katerem imaš naročnino.")
NAPAKE = {
    "authentication_failed": "Prijava v Claude Code je potekla. V nastavitvah znova kopiraj ukaz in se prijavi.",
    "oauth_org_not_allowed": "Ta račun nima dostopa do Claude Code. V nastavitvah se prijavi z računom, na katerem imaš naročnino.",
    "account_on_hold": "Claude je tvoj račun začasno ustavil. Preveri ga na claude.ai.",
    "verification_required": "Claude zahteva potrditev računa. Odpri claude.ai in sledi navodilom.",
    "billing_error": "Naročnina na Claude ni veljavna ali ni plačana. Preveri jo na claude.ai.",
    "model_not_found": "Izbrani model v tvoji naročnini ni na voljo. V nastavitvah izberi drugega.",
    "rate_limit": "Claude trenutno sprejema manj zahtev. Počakaj nekaj minut in znova klikni Prevedi; že prevedeno je shranjeno.",
    "overloaded": "Claude je trenutno preobremenjen. Poskusi znova čez nekaj minut; že prevedeno je shranjeno.",
    "server_error": "Claude se trenutno ne odziva. Poskusi znova čez nekaj minut; že prevedeno je shranjeno.",
}


def najdi() -> str:
    """Pot do programa Claude Code. Program z ikone na Macu ne pozna poti iz Terminala, zato pogledamo na znana mesta."""
    doma, okna = Path.home(), sys.platform == "win32"
    ime = "claude.exe" if okna else "claude"
    mesta = [doma / ".local/bin" / ime]
    mesta += [Path(os.environ.get("LOCALAPPDATA", doma)) / "Microsoft/WinGet/Links" / ime] if okna else [Path("/opt/homebrew/bin/claude"), Path("/usr/local/bin/claude")]
    return next((str(m) for m in mesta if m.is_file()), "") or shutil.which(ime) or ""


def okolje() -> dict[str, str]:
    """Brez ključev in drugih ponudnikov, ki bi imeli prednost pred naročnino in bi se plačevali posebej."""
    return {k: v for k, v in os.environ.items() if not k.upper().startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_"))}


def _ura(cas: float) -> str:
    t, danes = time.localtime(cas), time.localtime()
    dan = "" if (t.tm_year, t.tm_yday) == (danes.tm_year, danes.tm_yday) else f"{t.tm_mday}. {t.tm_mon}. ob "
    return f"{dan}{t.tm_hour}.{t.tm_min:02}"


class NarocninaMotor(ClaudeMotor):
    vzporedno = 2               # vsak klic je svoj proces; več hkrati bi upočasnilo šibkejši računalnik
    doplacilo_do = 0.0          # do takrat bi se klici plačevali posebej, zato jih ne pošiljamo

    def __init__(self, model: str = PRIVZETI_MODEL, preklic: threading.Event | None = None, ukaz: list[str] | None = None):
        self.model, self.preklic, self.poraba = MODELI[model], preklic or threading.Event(), Poraba()
        self.sistem, self.sistem_pregleda = SISTEM, PREGLED
        self.ukaz = ukaz or [p for p in [najdi()] if p]
        self._prijavljen, self._zaklep = False, threading.Lock()

    def preveri_kljuc(self):
        """Prijava in en kratek prevod, da je potrjena celotna pot."""
        self.prevedi([{"id": 1, "kind": "paragraph", "text": "The sample was small."}], "")

    def prijavljen(self) -> bool:
        """Samo stanje prijave, brez prevoda in porabe."""
        self._preveri_prijavo()
        return True

    def _preveri_prijavo(self):
        if not self.ukaz:
            raise NapakaPovezave("Claude Code na tem računalniku še ni nameščen. Sledi korakom v nastavitvah.")
        try:
            p = subprocess.run([*self.ukaz, "auth", "status"], stdin=subprocess.DEVNULL, capture_output=True, timeout=60, env=okolje(),
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            stanje = json.loads(p.stdout)
        except (OSError, subprocess.SubprocessError, ValueError) as e:
            log.warning("claude auth status: %r", e)
            raise NapakaPovezave("Claude Code se ne odziva. V nastavitvah znova kopiraj ukaz, ki ga namesti in posodobi.") from e
        if not stanje.get("loggedIn"):
            raise NapakaPovezave("Claude Code je nameščen, prijava pa še manjka. V nastavitvah kopiraj ukaz in se prijavi.")
        if stanje.get("authMethod") not in ("claude.ai", "oauth_token") or stanje.get("apiProvider", "firstParty") != "firstParty" or not stanje.get("subscriptionType", "?"):
            raise NapakaPovezave(NI_NAROCNINA)

    def _klic(self, vsebina, shema, sistem: str = "") -> dict:
        with self._zaklep:
            if not self._prijavljen:
                self._preveri_prijavo()
                self._prijavljen = True
        # Če varnostni filter po pomoti ustavi npr. klinično besedilo, poskusi še drug model.
        for model in [self.model.oznaka, *(m for m in MODELI if m != self.model.oznaka)]:
            if (odgovor := self._izid(self._zazeni(vsebina, shema, sistem or self.sistem, model))) is not None:
                return odgovor
        raise Zavrnjeno("refusal")

    def _zazeni(self, vsebina, shema, sistem, model) -> list[dict]:
        if self.preklic.is_set():
            raise Preklicano
        if time.time() < NarocninaMotor.doplacilo_do:
            raise NapakaPovezave("Količina, vključena v naročnino, je porabljena, in Claude bi nadaljnje prevajanje zaračunal posebej, zato se je program ustavil. "
                                 f"Znova klikni Prevedi po {_ura(NarocninaMotor.doplacilo_do)}; že prevedeno je shranjeno.")
        prazna = mapa_podatkov() / "claude"         # vedno ista prazna mapa, da si Claude Code ne zapisuje vsakega klica kot nov projekt
        prazna.mkdir(exist_ok=True)
        sporocilo = {"type": "user", "message": {"role": "user", "content": vsebina if isinstance(vsebina, list) else [{"type": "text", "text": vsebina}]}}
        with tempfile.TemporaryDirectory(prefix="prevajalnik-", ignore_cleanup_errors=True) as zacasna:
            navodila, vhod, izhod, napake = (Path(zacasna) / ime for ime in ("navodila.txt", "vhod.jsonl", "izhod.jsonl", "napake.txt"))
            navodila.write_text(sistem, "utf-8")    # v datoteki, ker je ukazna vrstica v sistemu Windows za dolga navodila prekratka
            vhod.write_text(json.dumps(sporocilo) + "\n", "utf-8")
            with open(vhod, "rb") as v, open(izhod, "wb") as i, open(napake, "wb") as n:
                try:
                    proces = subprocess.Popen(
                        [*self.ukaz, "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose", "--model", model, "--effort", "medium",
                         "--tools", "", "--setting-sources", "", "--settings", BREZ_PRIPISOV, "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence",
                         "--system-prompt-file", str(navodila), "--json-schema", json.dumps(shema)],
                        stdin=v, stdout=i, stderr=n, cwd=prazna, env=okolje(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                except OSError as e:
                    raise NapakaPovezave("Claude Code se ne zažene. V nastavitvah znova kopiraj ukaz, ki ga namesti in posodobi.") from e
                try:
                    self._cakaj(proces, izhod)
                finally:
                    if proces.poll() is None:
                        proces.kill()
                        proces.wait()
            dogodki = _dogodki(izhod)
            if not any(d.get("type") == "result" for d in dogodki):
                log.warning("claude -p se je končal z %s: %s", proces.returncode, napake.read_text("utf-8", "replace")[-2000:])
        return dogodki

    def _cakaj(self, proces, izhod: Path):
        konec, preverjeno = time.monotonic() + NAJVEC_SEKUND, False
        while proces.poll() is None:
            if self.preklic.wait(0.1):
                raise Preklicano
            if time.monotonic() > konec:
                raise NapakaPovezave("Claude se ne odziva. Preveri internet in znova klikni Prevedi; že prevedeno je shranjeno.")
            if not preverjeno:          # prva vrstica pove, s čim se klic plača; če ne z naročnino, ga takoj ustavimo
                preverjeno = any(_placilo_v_redu(d) for d in _dogodki(izhod))

    def _izid(self, dogodki: list[dict]) -> dict | None:
        """Odgovor modela ali None, če ga je zavrnil. Težave, pri katerih je treba počakati ali kaj urediti, so NapakaPovezave."""
        rezultat, napaka, omejitev = {}, "", {}
        for d in dogodki:
            _placilo_v_redu(d)
            if d.get("type") == "rate_limit_event":
                omejitev = d.get("rate_limit_info") or {}
            elif d.get("type") == "assistant":
                napaka = d.get("error") or ""
            elif d.get("type") == "result":
                rezultat = d
        do = omejitev.get("resetsAt") or 0
        if omejitev.get("isUsingOverage"):          # ta klic je že opravljen in ga uporabimo, naslednjega ne pošljemo
            NarocninaMotor.doplacilo_do = do or time.time() + 3600
        if not rezultat:
            raise NapakaPovezave("Claude Code se je ustavil. V nastavitvah znova kopiraj ukaz, ki ga namesti in posodobi, nato klikni Prevedi.")
        if isinstance(odgovor := rezultat.get("structured_output"), dict):
            return odgovor
        if rezultat.get("stop_reason") == "refusal":
            return None
        if napaka == "rate_limit" and omejitev.get("status") == "rejected":
            raise NapakaPovezave("Količina, vključena v naročnino, je za zdaj porabljena. " + (f"Znova klikni Prevedi po {_ura(do)}" if do else "Poskusi znova čez nekaj ur")
                                 + "; nadaljevalo se bo tam, kjer se je ustavilo.")
        if napaka in NAPAKE:
            raise NapakaPovezave(NAPAKE[napaka])
        if napaka == "max_output_tokens" or not rezultat.get("is_error") or rezultat.get("subtype") == "error_max_structured_output_retries":
            raise Zavrnjeno(napaka or "brez odgovora")
        opis = str(rezultat.get("result") or "; ".join(rezultat.get("errors") or ()))
        log.warning("claude -p: %s", opis)
        raise NapakaPovezave(f"Claude Code javlja napako: {opis[:300]}")


def _dogodki(izhod: Path) -> list[dict]:
    """Vrstice, ki so že v celoti zapisane."""
    dogodki = []
    for vrstica in izhod.read_bytes().split(b"\n"):
        try:
            d = json.loads(vrstica)
        except ValueError:
            continue
        if isinstance(d, dict):
            dogodki.append(d)
    return dogodki


def _placilo_v_redu(d: dict) -> bool:
    if d.get("type") != "system" or d.get("subtype") != "init":
        return False
    if d.get("apiKeySource", "none") not in ("none", "oauth"):
        raise NapakaPovezave(NI_NAROCNINA)
    return True
