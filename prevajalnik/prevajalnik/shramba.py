"""Nastavitve, ključ, slovarček in spomin prevodov na uporabnikovem računalniku."""
from __future__ import annotations

import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import threading
import time
from datetime import date
from functools import lru_cache
from pathlib import Path

STORITEV = "Prevajalnik strokovnih besedil"


def mapa_podatkov() -> Path:
    if nadomestna := os.environ.get("PREVAJALNIK_MAPA"):
        mapa = Path(nadomestna)
    elif sys.platform == "win32":
        mapa = Path(os.environ.get("APPDATA", Path.home())) / "Prevajalnik"
    elif sys.platform == "darwin":
        mapa = Path.home() / "Library/Application Support/Prevajalnik"
    else:
        mapa = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "prevajalnik"
    mapa.mkdir(parents=True, exist_ok=True)
    return mapa


PRIVZETO = {
    "model": "claude-opus-5-6", "stroka": "psihologija", "navodila": "", "pokazi_izraze": False, "drugi_pregled": True,
    "pdf_izhod": "pdf", "izhodna_mapa": "", "poraba": {}, "tema": "", "velikost": 100,
    "nacin": "", "povezano": False, "dvojni_ctrl_c": False,         # narocnina (prek Claude Code) ali kljuc; povezano: naročnina je že preverjena
}


class Nastavitve(dict):
    def __init__(self):
        super().__init__(PRIVZETO, poraba={})
        self.pot = mapa_podatkov() / "nastavitve.json"
        try:
            shranjeno = json.loads(self.pot.read_text("utf-8"))
            self.update({k: v for k, v in shranjeno.items() if k in PRIVZETO and isinstance(v, type(PRIVZETO[k]))})
            if "stroka" not in shranjeno and isinstance(stara := shranjeno.get("podrocje"), str) and stara:
                self["stroka"] = stara          # ime iz različice 1
        except (OSError, ValueError, AttributeError):
            pass

    def shrani(self):
        zacasna = self.pot.with_suffix(".tmp")
        zacasna.write_text(json.dumps(self, ensure_ascii=False, indent=1), "utf-8")
        zacasna.replace(self.pot)


# ---------- ključ ----------

def preberi_kljuc() -> str:
    try:
        import keyring
        if kljuc := keyring.get_password(STORITEV, "claude-api"):
            return kljuc
    except Exception:
        pass
    try:
        return (mapa_podatkov() / "kljuc").read_text("utf-8").strip()
    except OSError:
        return ""


def shrani_kljuc(kljuc: str):
    """V Upravitelj poverilnic (Windows) ali Verigo ključev (Mac); datoteka z omejenim dostopom je samo rezerva."""
    datoteka = mapa_podatkov() / "kljuc"
    datoteka.unlink(missing_ok=True)
    try:
        import keyring
        if kljuc:
            keyring.set_password(STORITEV, "claude-api", kljuc)
        elif keyring.get_password(STORITEV, "claude-api"):
            keyring.delete_password(STORITEV, "claude-api")
        return
    except Exception:
        if not kljuc:
            return
    opis = os.open(datoteka, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(opis, "w", encoding="utf-8") as f:
        f.write(kljuc)


# ---------- slovarček ----------

class Slovarcek:
    """Uporabnikovi strokovni izrazi (angleško → slovensko). Datoteka CSV se odpre tudi v Excelu."""

    def __init__(self, pot: Path | None = None):
        self.pot = pot or mapa_podatkov() / "slovarcek.csv"
        self.izrazi: list[tuple[str, str]] = self.preberi(self.pot) if self.pot.exists() else []

    @staticmethod
    def preberi(pot: Path) -> list[tuple[str, str]]:
        surovo = Path(pot).read_bytes()
        try:
            besedilo = surovo.decode("utf-8-sig")
        except UnicodeDecodeError:
            besedilo = surovo.decode("cp1250", "replace")      # Excel v slovenskih Oknih
        prva = besedilo.split("\n", 1)[0]
        locilo = max(";\t,", key=prva.count)
        vrstice = [(v[0].strip(), v[1].strip()) for v in csv.reader(besedilo.splitlines(), delimiter=locilo) if len(v) >= 2]
        return [v for v in vrstice if all(v) and [x.lower() for x in v] != ["angleško", "slovensko"]]

    @staticmethod
    def zapisi(pot: Path, izrazi):
        with open(pot, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["Angleško", "Slovensko"])
            w.writerows(izrazi)

    def shrani(self):
        self.zapisi(self.pot, self.izrazi)

    def dodaj(self, novi):
        """Nov prevod istega izraza zamenja starega."""
        vse = {en.lower(): (en, sl) for en, sl in self.izrazi}
        vse.update({en.lower(): (en, sl) for en, sl in novi})
        self.izrazi = sorted(vse.values(), key=lambda v: v[0].lower())
        self.shrani()


@lru_cache(4096)
def vzorec_izraza(en: str) -> re.Pattern:
    """Izraz v besedilu, tudi v množini (study → studies), z vezajem ali brez (wellbeing) in v britanskem zapisu (behaviour)."""
    osnova = en.lower()
    if re.search(r"[^aeiou]y$", osnova):
        osnova, konec = osnova[:-1], "(?:y|ies)"
    elif osnova.endswith("sis"):
        osnova, konec = osnova[:-2], "[ie]s"
    else:
        konec = "(?:s|es)?"
    osnova = re.escape(osnova)
    vezaj = r"[-\u2010\u2011\s]"
    osnova = re.sub(r"\\-|[\u2010\u2011]", lambda _: vezaj + "?", osnova)
    osnova = re.sub(r"(?:\\?\s)+", lambda _: vezaj + "+", osnova)
    osnova = re.sub(r"(behavi|lab)ou?r", r"\1ou?r", osnova)
    osnova = re.sub(r"(model|counsel)l?ing", r"\1l?ing", osnova)
    osnova = re.sub(r"(?<=[a-z]{3})i[sz](?=(?:e|ed|ing|ation)(?![a-z]))", "i[sz]", osnova)
    return re.compile(rf"(?<!\w){osnova}{konec}(?!\w)")


def izrazi_v_besedilu(izrazi, besedilo: str):
    malo = besedilo.lower()
    return [(en, sl) for en, sl in izrazi if en[:3].lower() in malo and vzorec_izraza(en).search(malo)]


# ---------- spomin prevodov ----------

NAJVEC_BESEDIL = 100


class Spomin:
    """Že prevedeni odstavki. Po prekinitvi ali napaki se zato nič ne prevede (in plača) dvakrat."""

    def __init__(self, pot: Path | None = None):
        self.pot = pot or mapa_podatkov() / "spomin.db"
        self._kljuc = threading.Lock()
        self._db = sqlite3.connect(self.pot, check_same_thread=False)
        self._db.execute("CREATE TABLE IF NOT EXISTS prevodi (kljuc TEXT PRIMARY KEY, prevod TEXT NOT NULL)")
        self._db.execute("CREATE TABLE IF NOT EXISTS popravki (kljuc TEXT PRIMARY KEY, prevod TEXT NOT NULL)")
        self._db.execute("CREATE TABLE IF NOT EXISTS dela (id TEXT PRIMARY KEY, cas REAL NOT NULL, povzetek TEXT NOT NULL, podatki TEXT NOT NULL)")
        self._db.execute("CREATE TABLE IF NOT EXISTS besedila (id INTEGER PRIMARY KEY, dan TEXT NOT NULL, en TEXT NOT NULL, sl TEXT NOT NULL)")
        self._db.commit()

    @staticmethod
    def kljuc(*deli) -> str:
        return hashlib.sha256(json.dumps(deli, ensure_ascii=False).encode()).hexdigest()

    def beri(self, kljuc: str) -> str | None:
        with self._kljuc:
            v = self._db.execute("SELECT prevod FROM prevodi WHERE kljuc = ?", (kljuc,)).fetchone()
        return v[0] if v else None

    def pisi(self, pari):
        with self._kljuc, self._db:
            self._db.executemany("INSERT OR REPLACE INTO prevodi VALUES (?, ?)", list(pari))

    def stevilo(self) -> int:
        with self._kljuc:
            return self._db.execute("SELECT COUNT(*) FROM prevodi").fetchone()[0]

    # Ročni popravki veljajo za isto datoteko tudi, ko jo prevedeš znova.
    def popravek(self, datoteka: str, izvirnik: str) -> str | None:
        with self._kljuc:
            v = self._db.execute("SELECT prevod FROM popravki WHERE kljuc = ?", (self.kljuc(datoteka, izvirnik),)).fetchone()
        return v[0] if v else None

    def zapisi_popravek(self, datoteka: str, izvirnik: str, prevod: str | None):
        with self._kljuc, self._db:
            if prevod is None:
                self._db.execute("DELETE FROM popravki WHERE kljuc = ?", (self.kljuc(datoteka, izvirnik),))
            else:
                self._db.execute("INSERT OR REPLACE INTO popravki VALUES (?, ?)", (self.kljuc(datoteka, izvirnik), prevod))

    # Opravljeni prevodi, da jih lahko pregleduješ tudi po ponovnem zagonu programa.
    def zapisi_delo(self, id: str, povzetek: dict, podatki: dict):
        v_json = lambda x: json.dumps(x, ensure_ascii=False)
        with self._kljuc, self._db:
            self._db.execute("INSERT INTO dela VALUES (?, ?, ?, ?) ON CONFLICT(id) DO UPDATE SET povzetek = excluded.povzetek, podatki = excluded.podatki",
                             (id, time.time(), v_json(povzetek), v_json(podatki)))

    def dela(self, najvec: int = 300) -> list[tuple[str, dict]]:
        with self._kljuc:
            vrstice = self._db.execute("SELECT id, povzetek FROM dela ORDER BY cas DESC LIMIT ?", (najvec,)).fetchall()
        return [(i, json.loads(p)) for i, p in vrstice]

    def delo(self, id: str) -> dict | None:
        with self._kljuc:
            v = self._db.execute("SELECT podatki FROM dela WHERE id = ?", (id,)).fetchone()
        return json.loads(v[0]) if v else None

    def brisi_delo(self, id: str):
        with self._kljuc, self._db:
            self._db.execute("DELETE FROM dela WHERE id = ?", (id,))

    # Zgodovina krajših besedil.
    def zapisi_besedilo(self, en: str, sl: str) -> int:
        """Isto besedilo je v zgodovini samo enkrat, z zadnjim prevodom. Vrne številko vnosa."""
        with self._kljuc, self._db:
            self._db.execute("DELETE FROM besedila WHERE en = ?", (en,))
            st = self._db.execute("INSERT INTO besedila (dan, en, sl) VALUES (?, ?, ?)", (date.today().isoformat(), en, sl)).lastrowid
            self._db.execute("DELETE FROM besedila WHERE id NOT IN (SELECT id FROM besedila ORDER BY id DESC LIMIT ?)", (NAJVEC_BESEDIL,))
        return st

    def popravi_besedilo(self, st: int, sl: str):
        with self._kljuc, self._db:
            self._db.execute("UPDATE besedila SET sl = ? WHERE id = ?", (sl, st))

    def besedila(self) -> list[tuple[int, str, str, str]]:
        """Številka, dan, izvirnik in prevod; najnovejša najprej."""
        with self._kljuc:
            return self._db.execute("SELECT id, dan, en, sl FROM besedila ORDER BY id DESC").fetchall()

    def pocisti(self):
        with self._kljuc:
            for tabela in ("prevodi", "popravki", "dela", "besedila"):
                self._db.execute(f"DELETE FROM {tabela}")
            self._db.commit()
            self._db.execute("VACUUM")
