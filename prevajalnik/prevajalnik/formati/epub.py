"""Knjige EPUB. Besedilo zamenjamo v straneh XHTML, kazalu in podatkih o knjigi."""
from __future__ import annotations

import io
import posixpath
import re
import zipfile
from html.entities import html5
from pathlib import Path
from urllib.parse import unquote

from lxml import etree

from ..segment import Segment, je_za_prevod, popravi, razcleni
from ..stevilke import v_tabeli
from . import NapakaDatoteke, prosta_pot

XML_LANG = "{http://www.w3.org/XML/1998/namespace}lang"
MEDVRSTICNI = {"a", "abbr", "acronym", "b", "bdi", "bdo", "big", "cite", "del", "dfn", "em", "font", "i", "ins", "label", "mark",
               "q", "s", "small", "span", "strike", "strong", "sub", "sup", "time", "tt", "u"}
NEPREVEDLJIVI = {"pre", "code", "kbd", "samp", "var", "script", "style", "svg", "math", "head", "object", "audio", "video", "iframe"}
PRAZNI = {"br", "img", "hr", "wbr", "input"}
IMENSKI_ZNAK = re.compile(rb"&(?!(?:amp|lt|gt|quot|apos);)([A-Za-z][A-Za-z0-9]*);")


ZNACKA = re.compile(rb"""<([A-Za-z][\w:.-]*)((?:\s+[\w:.-]+(?:\s*=\s*(?:"[^"]*"|'[^']*'|[^\s"'<>=]+))?)*)\s*(/?)>""")
SAMOSTOJNE = PRAZNI | {"meta", "link", "col"}       # značke brez vsebine in zaključka
ZAKLJUCEK = re.compile(rb"</(?:%s)\s*>" % "|".join(SAMOSTOJNE).encode(), re.I)
ATRIBUT = re.compile(rb"""([\w:.-]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'<>=]+))?""")


def _urejena_znacka(m: re.Match) -> bytes:
    """<img src=x.png hidden> → <img src="x.png" hidden="hidden"/>; tako pišejo HTML, v knjigi EPUB pa to ni dovoljeno."""
    ime, atributi, konec = m.groups()
    zapisani = [a + b"=" + (v if v[:1] in (b'"', b"'") else b'"%s"' % (v or a)) for a, v in ATRIBUT.findall(atributi)]
    return b"<" + b" ".join([ime, *zapisani]) + (b"/>" if konec or ime.lower().decode() in SAMOSTOJNE else b">")


def _v_stevilcni(m: re.Match) -> bytes:
    """&nbsp; in podobni znaki so v XHTML določeni v ločeni shemi, ki je ne nalagamo."""
    znaki = html5.get(m[1].decode() + ";")
    return "".join(f"&#{ord(z)};" for z in znaki).encode() if znaki else m[0]


def _ime(el) -> str:
    return etree.QName(el).localname.lower() if isinstance(el.tag, str) else ""


class Epub:
    def __init__(self, pot: Path):
        self.pot = pot
        self.opozorila: list[str] = []
        self.odseki: list[tuple] = []       # (segment, funkcija za zapis)
        self.celice: dict = {}              # odstavki v celicah tabel, ki ne gredo v prevod: {celica: [[(element, "text" ali "tail"), …], …]}
        self.stevilke: list[tuple] = []     # (element, "text" ali "tail", nov zapis)
        try:
            self.zip = zipfile.ZipFile(io.BytesIO(pot.read_bytes()))      # izvirnika ne držimo odprtega, sicer ga Windows zaklene
            vsebnik = self._xml("META-INF/container.xml")
            self.opf = unquote(next(e.get("full-path") for e in vsebnik.iter() if _ime(e) == "rootfile"))
            paket = self._xml(self.opf)
        except (zipfile.BadZipFile, KeyError, StopIteration, etree.XMLSyntaxError) as e:
            raise NapakaDatoteke("Knjige ni mogoče prebrati. Datoteka EPUB je poškodovana.") from e
        if "META-INF/encryption.xml" in self.zip.namelist():
            sifrirano = [e.get("URI", "") for e in self._xml("META-INF/encryption.xml").iter() if _ime(e) == "cipherreference"]
            if any(re.search(r"\.x?html?$", u, re.I) for u in sifrirano):
                raise NapakaDatoteke("Knjiga je zaščitena (DRM), zato je ni mogoče prevesti.")
        self.drevesa = {self.opf: paket}
        mapa = posixpath.dirname(self.opf)
        postavke = {e.get("id"): e for e in paket.iter() if _ime(e) == "item"}
        pot_do = lambda e: posixpath.normpath(posixpath.join(mapa, unquote(e.get("href", ""))))
        strani = [pot_do(postavke[e.get("idref")]) for e in paket.iter() if _ime(e) == "itemref" and e.get("idref") in postavke]
        ostalo = [pot_do(e) for e in postavke.values() if e.get("media-type") in ("application/xhtml+xml", "application/x-dtbncx+xml")]
        for el in paket.iter():
            if _ime(el) == "title" and el.text and je_za_prevod(el.text):
                self._dodaj_golo(el, "book title", "Naslov knjige")
            elif _ime(el) == "language":
                el.text = "sl"
        poglavje = 0
        for ime in dict.fromkeys(strani + ostalo):
            try:
                koren = self._xml(ime)
            except (KeyError, etree.XMLSyntaxError):
                if ime in self.zip.namelist():
                    self.opozorila.append(f"Strani {posixpath.basename(ime)} ni bilo mogoče prebrati, zato je ostala v angleščini.")
                continue
            self.drevesa[ime] = koren
            if _ime(koren) == "ncx":
                for el in koren.iter():
                    if _ime(el) == "text" and el.text and je_za_prevod(el.text):
                        self._dodaj_golo(el, "table of contents entry", "Kazalo")
                continue
            poglavje += 1
            for el in koren.iter(etree.Element):
                for atribut in ("lang", XML_LANG):      # bralnik po tem izbere glas in deljenje besed
                    if el is koren and el.get(atribut) or el.get(atribut, "").lower().split("-")[0] == "en":
                        el.set(atribut, "sl")
            for el in koren.iter():
                if _ime(el) == "title" and el.text and je_za_prevod(el.text):
                    self._dodaj_golo(el, "page title", f"Del {poglavje}")
                if _ime(el) == "body":
                    self._blok(el, f"Del {poglavje}")
            for el in koren.iter():
                if _ime(el) == "table":
                    self._stevilke(el)
        self.segmenti = [s for s, _ in self.odseki]
        self.opis = f"knjiga, delov: {poglavje}"

    def _xml(self, ime):
        surovo = IMENSKI_ZNAK.sub(_v_stevilcni, self.zip.read(ime))
        try:
            return etree.fromstring(surovo, etree.XMLParser(resolve_entities=False, huge_tree=True, no_network=True))
        except etree.XMLSyntaxError:
            # Nekatere knjige imajo v XHTML neveljavne dele; popravimo jih, kolikor gre.
            surovo = ZAKLJUCEK.sub(b"", ZNACKA.sub(_urejena_znacka, surovo))
            koren = etree.fromstring(surovo, etree.XMLParser(resolve_entities=False, huge_tree=True, no_network=True, recover=True))
            if koren is None:
                raise
            return koren

    def _dodaj_golo(self, el, vrsta, mesto):
        s = Segment(re.sub(r"\s+", " ", el.text).strip(), vrsta, mesto)
        self.odseki.append((s, lambda prevod: setattr(el, "text", prevod)))

    def _medvrsticni(self, el) -> bool:
        ime = _ime(el)
        if ime in PRAZNI or ime in NEPREVEDLJIVI or not ime:
            return ime != "hr" and ime != "pre"
        return ime in MEDVRSTICNI and all(self._medvrsticni(o) for o in el)

    def _blok(self, el, mesto):
        """Sosednje medvrstične dele znotraj bloka obravnava kot en odstavek."""
        if _ime(el) in NEPREVEDLJIVI:
            return
        skupina: list = [el.text] if el.text else []
        prej = None                     # blokovni element, za katerim je skupina
        for otrok in list(el):
            if self._medvrsticni(otrok):
                skupina.append(otrok)
                if otrok.tail:
                    skupina.append(otrok.tail)
            else:
                self._odstavek(el, prej, skupina, mesto)
                self._blok(otrok, mesto)
                prej, skupina = otrok, [otrok.tail] if otrok.tail else []
        self._odstavek(el, prej, skupina, mesto)

    def _odstavek(self, stars, prej, skupina, mesto):
        if not any(isinstance(s, str) and s.strip() or not isinstance(s, str) and _ime(s) in MEDVRSTICNI for s in skupina):
            return
        g, x = {}, {}

        def v_besedilo(del_) -> str:
            if isinstance(del_, str):
                return re.sub(r"[ \t\r\n]+", " ", del_)
            ime = _ime(del_)
            if ime not in MEDVRSTICNI or not "".join(del_.itertext()).strip():
                # Prazni elementi, koda, enačbe, slike in sidra ostanejo, kakršni so.
                n = len(x) + 1
                x[n] = del_
                return f"<x{n}/>"
            vsebina = lambda: v_besedilo(del_.text or "") + "".join(v_besedilo(o) + v_besedilo(o.tail or "") for o in del_)
            if ime == "span" and not del_.attrib:
                return vsebina()
            n = len(g) + 1
            g[n] = del_
            return f"<g{n}>{vsebina()}</g{n}>"

        besedilo = re.sub(r" {2,}", " ", "".join(v_besedilo(s) for s in skupina)).strip()
        # Oznaka okoli celotnega odstavka (npr. <p><b>…</b></p>) modela samo moti.
        ovoj = []
        while (m := re.fullmatch(r"<g(\d+)>(.*)</g\1>", besedilo, re.S)) and f"</g{m[1]}>" not in m[2]:
            ovoj.append(int(m[1]))
            besedilo = m[2].strip()
        if not je_za_prevod(besedilo):
            if (celica := self._prednik(stars, "td", "th")) is not None:
                self.celice.setdefault(celica, []).append(self._mesta(stars, prej, skupina))
            return
        ime = _ime(stars)
        vrsta = "heading" if re.fullmatch(r"h[1-6]", ime) else {"td": "table cell", "th": "table cell", "li": "list item",
                 "figcaption": "caption", "caption": "caption"}.get(ime, "paragraph")
        segment = Segment(besedilo, vrsta, mesto)

        def zapisi(prevod):
            drevo = razcleni(popravi(besedilo, prevod))
            for n in reversed(ovoj):
                drevo = [("g", n, drevo)]
            for d in skupina:
                if not isinstance(d, str):
                    stars.remove(d) if d.getparent() is stars else None
            uporabljeni = set()

            def vstavi(kam, za, otroci):
                """Otroke vstavi v element kam, takoj za element za (ali na začetek)."""
                def dodaj_besedilo(t):
                    if za is None:
                        kam.text = (kam.text or "") + t
                    else:
                        za.tail = (za.tail or "") + t
                mesto_ = 0 if za is None else kam.index(za) + 1
                for o in otroci:
                    if isinstance(o, str):
                        dodaj_besedilo(o)
                        continue
                    if o[0] == "x":
                        nov = x[o[1]]
                        if nov.getparent() is not None:
                            nov.getparent().remove(nov)
                    else:
                        vzorec = g[o[1]]
                        nov = etree.Element(vzorec.tag, attrib=dict(vzorec.attrib), nsmap=vzorec.nsmap)
                        if o[1] in uporabljeni:
                            nov.attrib.pop("id", None)
                        uporabljeni.add(o[1])
                        vstavi(nov, None, o[2])
                    nov.tail = None
                    kam.insert(mesto_, nov)
                    mesto_ += 1
                    za = nov

            if prej is None:
                stars.text = None
            else:
                prej.tail = None
            vstavi(stars, prej, drevo)

        self.odseki.append((segment, zapisi))

    @staticmethod
    def _prednik(el, *imena):
        while el is not None and _ime(el) not in imena:
            el = el.getparent()
        return el

    @staticmethod
    def _mesta(stars, prej, skupina) -> list[tuple]:
        """Kje v drevesu je besedilo skupine: [(element, "text" ali "tail")]; neprevedljivi deli so None."""
        mesta = []

        def pojdi(el):
            if _ime(el) in MEDVRSTICNI:
                mesta.append((el, "text"))
                for o in el:
                    pojdi(o)
                    mesta.append((o, "tail"))
            else:
                mesta.append(None)
        if skupina and isinstance(skupina[0], str):
            mesta.append((stars, "text") if prej is None else (prej, "tail"))
        for d in skupina:
            if not isinstance(d, str):
                pojdi(d)
                mesta.append((d, "tail"))
        return mesta

    def _stevilke(self, tabela):
        """Celice, v katerih so samo številke, dobijo slovenska ločila."""
        vrstice, mesta = [], {}
        besedilo = lambda m: " " if m is None else getattr(*m) or ""
        for v in tabela.iter():
            if _ime(v) != "tr" or self._prednik(v, "table") is not tabela:
                continue
            celice = [self.celice.get(c, []) for c in v if _ime(c) in ("td", "th")]
            for n in range(max(map(len, celice), default=0)):
                for j, c in enumerate(celice):
                    mesta[len(vrstice), j] = c[n] if n < len(c) else []
                vrstice.append(["".join(map(besedilo, mesta[len(vrstice), j])) for j in range(len(celice))])
        for mesto, novo in v_tabeli(vrstice).items():
            for m in mesta[mesto]:
                staro = besedilo(m)
                if m is not None and novo[:len(staro)] != staro:
                    self.stevilke.append((*m, novo[:len(staro)]))
                novo = novo[len(staro):]

    def shrani(self, mapa: Path, ime: str) -> list[Path]:
        for el, kje, novo in self.stevilke:
            setattr(el, kje, novo)
        for segment, zapisi in self.odseki:
            if segment.prevod is not None:
                zapisi(segment.prevod)
        pot = prosta_pot(mapa, ime, ".epub")
        with zipfile.ZipFile(pot, "w", zipfile.ZIP_DEFLATED) as izhod:
            # mimetype mora biti prvi in nestisnjen
            izhod.writestr(zipfile.ZipInfo("mimetype"), "application/epub+zip", zipfile.ZIP_STORED)
            for info in self.zip.infolist():
                if info.filename == "mimetype":
                    continue
                podatki = self.zip.read(info)
                if info.filename in self.drevesa:
                    koren = self.drevesa[info.filename]
                    podatki = etree.tostring(koren.getroottree(), xml_declaration=True, encoding="UTF-8")
                izhod.writestr(info.filename, podatki)
        return [pot]
