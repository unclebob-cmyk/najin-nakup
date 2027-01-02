"""Word in PowerPoint. Besedilo zamenjamo neposredno v XML-ju, zato slike, slogi, tabele, enačbe in animacije ostanejo nedotaknjeni."""
from __future__ import annotations

import copy
import io
import posixpath
import re
import zipfile
import zlib
from pathlib import Path

from lxml import etree

from ..segment import Segment, je_za_prevod, popravi, razcleni
from ..stevilke import v_tabeli
from . import NapakaDatoteke, prosta_pot

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
C = "{http://schemas.openxmlformats.org/drawingml/2006/chart}"
M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"
REL = "{http://schemas.openxmlformats.org/package/2006/relationships}"
PRESLEDEK = "{http://www.w3.org/XML/1998/namespace}space"
BRALNIK = dict(resolve_entities=False, huge_tree=True, no_network=True)


class Polje:
    """Wordovo polje (npr. sklic »Figure 1«), katerega izpis prevajamo, koda polja pa ostane."""

    def __init__(self, zacetek, konec):
        self.zacetek, self.konec = zacetek, konec


class Atom:
    """Najmanjši del odstavka: besedilo ('t'), del polja ('f…') ali karkoli drugega ('o')."""
    __slots__ = ("vrsta", "besedilo", "rpr", "kljuc", "pot", "el", "v_teku")

    def __init__(self, vrsta, pot, besedilo="", rpr=None, kljuc="", el=None, v_teku=False):
        self.vrsta, self.pot, self.besedilo, self.rpr = vrsta, pot, besedilo, rpr
        self.kljuc, self.el, self.v_teku = kljuc, el, v_teku


# ---------- Word ----------

W_NEPOMEMBNO = {W + t for t in ("lang", "noProof", "spacing", "kern", "w", "rPrChange", "ins", "del", "szCs", "bCs", "iCs", "webHidden")}
W_VSEBNIKI = {W + t for t in ("hyperlink", "ins", "moveTo", "smartTag", "bdo", "dir", "customXml")}
W_IZPUSTI = {W + t for t in ("proofErr", "softHyphen", "lastRenderedPageBreak")}
W_POLJA = re.compile(r"^\s*(HYPERLINK|TOC|INDEX|REF|STYLEREF|FORMTEXT|QUOTE)\b", re.I)
W_ZAPRTI_SDT = {"citation", "bibliography", "checkbox", "date", "dropDownList", "comboBox", "picture", "equation"}


def _lokalno(el) -> str:
    return etree.QName(el).localname if isinstance(el.tag, str) else ""


def _w_kljuc(rpr) -> str:
    if rpr is None:
        return ""
    deli = []
    for el in rpr:
        if el.tag in W_NEPOMEMBNO:
            continue
        atributi = sorted((k, v) for k, v in el.attrib.items()
                          if _lokalno_ime(k) not in ("hint", "eastAsia", "cs", "eastAsiaTheme", "cstheme"))
        if el.tag == W + "rFonts" and not atributi:
            continue
        deli.append(f"{el.tag}{atributi}")
    return "|".join(sorted(deli))


def _lokalno_ime(atribut: str) -> str:
    return atribut.rsplit("}", 1)[-1]


class WordOdstavek:
    @staticmethod
    def atomi(p) -> list[Atom]:
        vse: list[Atom] = []
        odvec_zaznamki: set[str] = set()

        def tek(r, pot):
            rpr = r.find(W + "rPr")
            kljuc = _w_kljuc(rpr)
            for el in r:
                if el is rpr or not isinstance(el.tag, str) or el.tag in W_IZPUSTI:
                    continue
                if el.tag == W + "t":
                    vse.append(Atom("t", pot, el.text or "", rpr, kljuc, el, True))
                elif el.tag == W + "noBreakHyphen":
                    vse.append(Atom("t", pot, "-", rpr, kljuc, el, True))
                elif el.tag == W + "fldChar":
                    vrsta = {"begin": "fb", "separate": "fs", "end": "fe"}.get(el.get(W + "fldCharType"), "o")
                    vse.append(Atom(vrsta, pot, rpr=rpr, el=el, v_teku=True))
                elif el.tag == W + "instrText":
                    vse.append(Atom("fi", pot, el.text or "", rpr, el=el, v_teku=True))
                else:
                    vse.append(Atom("o", pot, rpr=rpr, el=el, v_teku=True))

        def pojdi(stars, pot):
            for el in stars:
                if not isinstance(el.tag, str) or el.tag == W + "pPr" or el.tag in W_IZPUSTI:
                    continue
                if el.tag == W + "r":
                    tek(el, pot)
                elif el.tag in W_VSEBNIKI:
                    pojdi(el, pot + (el,))
                elif el.tag == W + "fldSimple" and W_POLJA.match(el.get(W + "instr", "")):
                    pojdi(el, pot + (el,))
                elif el.tag == W + "sdt" and el.find(W + "sdtContent") is not None and not (
                        {_lokalno(x) for x in el.iterfind(W + "sdtPr/*")} & W_ZAPRTI_SDT):
                    pojdi(el.find(W + "sdtContent"), pot + (el,))
                elif el.tag == W + "bookmarkStart" and el.get(W + "name") == "_GoBack":
                    odvec_zaznamki.add(el.get(W + "id"))
                elif el.tag == W + "bookmarkEnd" and el.get(W + "id") in odvec_zaznamki:
                    continue
                else:
                    vse.append(Atom("o", pot, el=el))

        pojdi(p, ())
        return WordOdstavek._polja(vse)

    @staticmethod
    def _polja(vse: list[Atom]) -> list[Atom]:
        """Polja, ki so v celoti v odstavku, spremeni v vsebnik (če se njihov izpis prevaja) ali v nespremenljiv del."""
        i = 0
        while i < len(vse):
            if vse[i].vrsta != "fb":
                i += 1
                continue
            globina, konec, loci = 0, None, None
            for j in range(i, len(vse)):
                if vse[j].vrsta == "fb":
                    globina += 1
                elif vse[j].vrsta == "fs" and globina == 1:
                    loci = j
                elif vse[j].vrsta == "fe":
                    globina -= 1
                    if not globina:
                        konec = j
                        break
            if konec is None:
                i += 1
                continue
            ukaz = "".join(a.besedilo for a in vse[i:loci or konec] if a.vrsta == "fi")
            notranji = vse[loci + 1:konec] if loci else []
            if loci and W_POLJA.match(ukaz):
                polje, n = Polje(vse[i:loci + 1], [vse[konec]]), len(vse[i].pot)
                for a in notranji:
                    a.pot = a.pot[:n] + (polje,) + a.pot[n:]
                vse[i:konec + 1] = notranji      # notranja polja se obdelajo v naslednjem krogu
            else:
                for a in vse[i:konec + 1]:
                    a.vrsta = "o"
                    a.besedilo = ""
                i = konec + 1
        for a in vse:
            if a.vrsta[0] == "f":
                a.vrsta = "o"
        return vse

    @staticmethod
    def tek(besedilo, rpr):
        r = etree.Element(W + "r")
        if rpr is not None:
            r.append(_brez_jezika(rpr))
        t = etree.SubElement(r, W + "t")
        t.text = besedilo
        t.set(PRESLEDEK, "preserve")
        return r

    @staticmethod
    def nespremenjeno(a: Atom):
        if not a.v_teku:
            return a.el
        r = etree.Element(W + "r")
        if a.rpr is not None:
            r.append(copy.deepcopy(a.rpr))
        r.append(a.el)
        return r

    @staticmethod
    def pocisti(p):
        for el in list(p):
            if el.tag != W + "pPr":
                p.remove(el)
        return None

    @staticmethod
    def lupina(vsebnik, prvic: bool):
        """Vrne (element za vstavljanje, mesto za vsebino)."""
        zunaj = vsebnik if prvic else copy.deepcopy(vsebnik)
        if vsebnik.tag == W + "sdt":
            if not prvic:
                for el in zunaj.iterfind(W + "sdtPr/" + W + "id"):
                    el.getparent().remove(el)
            noter = zunaj.find(W + "sdtContent")
        else:
            noter = zunaj
        for el in list(noter):
            noter.remove(el)
        return zunaj, noter


def _brez_jezika(rpr):
    novo = copy.deepcopy(rpr)
    for el in novo.findall(W + "lang"):
        novo.remove(el)
    return novo


# ---------- DrawingML (PowerPoint, SmartArt, grafikoni) ----------

A_NEPOMEMBNI_ATRIBUTI = {"lang", "altLang", "dirty", "err", "smtClean", "noProof", "kern", "spc", "bmk", "smtId"}


def _a_kljuc(rpr) -> str:
    if rpr is None:
        return ""
    atributi = sorted((k, v) for k, v in rpr.attrib.items() if k not in A_NEPOMEMBNI_ATRIBUTI)
    otroci = [etree.tostring(el, method="c14n").decode() for el in rpr
              if _lokalno(el) not in ("ea", "cs", "sym", "extLst", "rtl")]
    return f"{atributi or ''}{otroci or ''}"


class RisbaOdstavek:
    @staticmethod
    def atomi(p) -> list[Atom]:
        vse = []
        for el in p:
            if not isinstance(el.tag, str) or el.tag in (A + "pPr", A + "endParaRPr"):
                continue
            if el.tag == A + "r":
                rpr, t = el.find(A + "rPr"), el.find(A + "t")
                kljuc = _a_kljuc(rpr)
                for del_ in re.split(r"(\t+)", (t.text or "") if t is not None else ""):
                    if del_.startswith("\t"):
                        vse.append(Atom("o", (), el=RisbaOdstavek.tek(del_, rpr)))
                    elif del_:
                        vse.append(Atom("t", (), del_, rpr, kljuc))
            else:
                vse.append(Atom("o", (), el=el))
        return vse

    @staticmethod
    def tek(besedilo, rpr):
        r = etree.Element(A + "r")
        novo = copy.deepcopy(rpr) if rpr is not None else etree.Element(A + "rPr")
        for atribut in ("dirty", "err", "altLang"):
            novo.attrib.pop(atribut, None)
        novo.set("lang", "sl-SI")
        r.append(novo)
        etree.SubElement(r, A + "t").text = besedilo
        return r

    @staticmethod
    def nespremenjeno(a: Atom):
        return a.el

    @staticmethod
    def pocisti(p):
        """Vrne zaključni element, ki mora ostati zadnji."""
        konec = None
        for el in list(p):
            if el.tag == A + "endParaRPr":
                konec = el
            if el.tag != A + "pPr":
                p.remove(el)
        return konec

    @staticmethod
    def lupina(vsebnik, prvic):
        raise AssertionError("DrawingML nima vsebnikov")


# ---------- skupno ----------

class Odstavek:
    """Odstavek, razstavljen na predpono, besedilo z oznakami in pripono."""

    def __init__(self, p, vmesnik, vrsta, mesto):
        self.p, self.v = p, vmesnik
        self.segment = None
        zetoni = self._zdruzi(vmesnik.atomi(p))
        zacetek, konec = 0, len(zetoni)
        while zacetek < konec and not (zetoni[zacetek][0] == "t" and zetoni[zacetek][1].strip()):
            zacetek += 1
        while konec > zacetek and not (zetoni[konec - 1][0] == "t" and zetoni[konec - 1][1].strip()):
            konec -= 1
        if zacetek == konec:
            return
        self.predpona, self.pripona = zetoni[:zacetek], zetoni[konec:]
        jedro = zetoni[zacetek:konec]
        prvi, zadnji = list(jedro[0]), None
        cisto = prvi[1].lstrip()
        if len(cisto) < len(prvi[1]):
            self.predpona.append(("t", prvi[1][:len(prvi[1]) - len(cisto)], *prvi[2:]))
        prvi[1] = cisto
        jedro[0] = tuple(prvi)
        zadnji = list(jedro[-1])
        cisto = zadnji[1].rstrip()
        if len(cisto) < len(zadnji[1]):
            self.pripona.insert(0, ("t", zadnji[1][len(cisto):], *zadnji[2:]))
        zadnji[1] = cisto
        jedro[-1] = tuple(zadnji)

        teza: dict = {}
        for z in jedro:
            if z[0] == "t":
                k = (z[2], tuple(map(id, z[3])))
                teza.setdefault(k, [0, z])[0] += len(z[1]) + (10**6 if not z[3] else 0)
        self.osnova = max(teza.values(), key=lambda t: t[0])[1]
        osnovni = (self.osnova[2], tuple(map(id, self.osnova[3])))
        self.g, self.x, besedilo = {}, {}, []
        for z in jedro:
            if z[0] == "o":
                n = len(self.x) + 1
                self.x[n] = z
                besedilo.append(f"<x{n}/>")
            elif (z[2], tuple(map(id, z[3]))) == osnovni:
                besedilo.append(z[1])
            else:
                n = len(self.g) + 1
                self.g[n] = z
                besedilo.append(f"<g{n}>{z[1]}</g{n}>")
        besedilo = "".join(besedilo)
        if je_za_prevod(besedilo):
            self.segment = Segment(besedilo, vrsta, mesto)

    @staticmethod
    def _zdruzi(atomi):
        """('t', besedilo, ključ, pot, rPr) ali ('o', [atomi], None, pot, None); sosednji enaki deli se združijo."""
        zetoni = []
        for a in atomi:
            if a.vrsta == "t":
                if not a.besedilo:
                    continue
                zadnji = zetoni[-1] if zetoni else None
                if zadnji and zadnji[0] == "t" and zadnji[3] == a.pot and (zadnji[2] == a.kljuc or not a.besedilo.strip()):
                    zetoni[-1] = ("t", zadnji[1] + a.besedilo, *zadnji[2:])
                else:
                    zetoni.append(("t", a.besedilo, a.kljuc, a.pot, a.rpr))
            elif zetoni and zetoni[-1][0] == "o" and zetoni[-1][3] == a.pot:
                zetoni[-1][1].append(a)
            else:
                zetoni.append(("o", [a], None, a.pot, None))
        return zetoni

    def zapisi(self):
        prevod = popravi(self.segment.besedilo, self.segment.prevod)
        nov = []

        def pojdi(otroci, oblika):
            for o in otroci:
                if isinstance(o, str):
                    nov.append(("t", re.sub(r"[\t\r\n]+", " ", o), *oblika[2:]))
                elif o[0] == "x":
                    nov.append(self.x[o[1]])
                else:
                    pojdi(o[2], self.g[o[1]])

        pojdi(razcleni(prevod), self.osnova)
        zakljucek = self.v.pocisti(self.p)
        odprti: list[tuple] = []           # (vsebnik, mesto za vsebino)
        uporabljeni: set[int] = set()

        def noter():
            return odprti[-1][1] if odprti else self.p

        def zapri():
            vsebnik, _, prvic = odprti.pop()
            if isinstance(vsebnik, Polje) and prvic:
                for a in vsebnik.konec:
                    noter().append(self.v.nespremenjeno(a))

        for z in self.predpona + nov + self.pripona:
            pot = z[3]
            skupno = 0
            while skupno < min(len(pot), len(odprti)) and odprti[skupno][0] is pot[skupno]:
                skupno += 1
            while len(odprti) > skupno:
                zapri()
            for vsebnik in pot[skupno:]:
                prvic = id(vsebnik) not in uporabljeni
                uporabljeni.add(id(vsebnik))
                if isinstance(vsebnik, Polje):
                    if prvic:
                        for a in vsebnik.zacetek:
                            noter().append(self.v.nespremenjeno(a))
                    odprti.append((vsebnik, noter(), prvic))
                else:
                    zunaj, mesto = self.v.lupina(vsebnik, prvic)
                    noter().append(zunaj)
                    odprti.append((vsebnik, mesto, prvic))
            if z[0] == "o":
                for a in z[1]:
                    noter().append(self.v.nespremenjeno(a))
            elif z[1]:
                noter().append(self.v.tek(z[1], z[4]))
        while odprti:
            zapri()
        if zakljucek is not None:
            self.p.append(zakljucek)


class Office:
    def __init__(self, pot: Path, vrsta: str):
        self.pot, self.vrsta = pot, vrsta
        self.opozorila: list[str] = []
        vsebina, program = pot.read_bytes(), "Wordu" if vrsta == "word" else "PowerPointu"     # izvirnika ne držimo odprtega, sicer ga Windows zaklene
        if vsebina[:4] == b"\xd0\xcf\x11\xe0":
            if "EncryptedPackage".encode("utf-16-le") in vsebina:
                raise NapakaDatoteke(f"Datoteka je zaščitena z geslom. Odpri jo v {program}, odstrani geslo, jo shrani in dodaj znova.")
            raise NapakaDatoteke(f"Datoteka je v stari obliki. Odpri jo v {program} in jo shrani kot {'.docx' if vrsta == 'word' else '.pptx'}.")
        try:
            self.zip = zipfile.ZipFile(io.BytesIO(vsebina))
            if self.zip.testzip():          # poškodovan del bi se pokazal šele ob shranjevanju, ko je prevod že narejen
                raise zipfile.BadZipFile
            self.imena = self.zip.namelist()
            glavni = "word/document.xml" if vrsta == "word" else "ppt/presentation.xml"
            if b"purl.oclc.org/ooxml" in self.zip.read(glavni):
                raise NapakaDatoteke("Datoteka je shranjena v obliki »Strict Open XML«. Odpri jo in jo shrani kot običajen "
                                     + ("Wordov dokument (.docx)." if vrsta == "word" else "PowerPoint (.pptx)."))
        except (zipfile.BadZipFile, KeyError, zlib.error, EOFError, NotImplementedError, RuntimeError) as e:
            raise NapakaDatoteke(f"Datoteka je poškodovana. Odpri jo v {program}, jo shrani pod novim imenom in dodaj to kopijo.") from e
        self.drevesa: dict[str, etree._ElementTree] = {}
        self.odstavki: list[Odstavek] = []
        self.oznake: list[tuple[etree._Element, Segment]] = []
        self.stevilke: list[tuple[etree._Element, str]] = []
        for ime, mesto in (self._deli_word() if vrsta == "word" else self._deli_ppt()):
            self._preberi(ime, mesto)
        self.segmenti = [o.segment for o in self.odstavki] + [s for _, s in self.oznake]

    def _xml(self, ime):
        return etree.fromstring(self.zip.read(ime), etree.XMLParser(**BRALNIK))

    def _deli_word(self):
        vrstni_red = [(r"word/document\.xml", "Besedilo"), (r"word/footnotes\.xml", "Opombe"),
                      (r"word/endnotes\.xml", "Končne opombe"), (r"word/header\d*\.xml", "Glava"),
                      (r"word/footer\d*\.xml", "Noga"), (r"word/comments\.xml", "Komentarji"),
                      (r"word/charts/chart\w*\.xml", "Grafikon"), (r"word/diagrams/(?:data|drawing)\d*\.xml", "Diagram")]
        self.opis = "Wordov dokument"
        return [(ime, mesto) for vzorec, mesto in vrstni_red for ime in sorted(self.imena) if re.fullmatch(vzorec, ime)]

    def _povezave(self, ime):
        """Povezani deli: vrsta povezave in pot v datoteki."""
        mapa, osnova = posixpath.split(ime)
        rels = f"{mapa}/_rels/{osnova}.rels"
        if rels not in self.imena:
            return {}
        return {r.get("Id"): (r.get("Type", "").rsplit("/", 1)[-1], posixpath.normpath(
                    posixpath.join(mapa, r.get("Target", ""))) if not r.get("Target", "").startswith("/") else r.get("Target")[1:])
                for r in self._xml(rels) if r.get("TargetMode") != "External"}

    def _deli_ppt(self):
        pov = self._povezave("ppt/presentation.xml")
        rid = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id"
        prosojnice = [pov[s.get(rid)][1] for s in self._xml("ppt/presentation.xml").iter(P + "sldId") if s.get(rid) in pov]
        self.opis = f"{len(prosojnice)} prosojnic" if len(prosojnice) % 100 not in (1, 2, 3, 4) else \
            f"{len(prosojnice)} " + {1: "prosojnica", 2: "prosojnici"}.get(len(prosojnice) % 100, "prosojnice")
        deli, predloge = [], []
        for n, ime in enumerate(prosojnice, 1):
            deli.append((ime, f"Prosojnica {n}"))
            for vrsta, cilj in self._povezave(ime).values():
                if vrsta in ("chart", "diagramData", "diagramDrawing", "chartEx"):
                    deli.append((cilj, f"Prosojnica {n}"))
                elif vrsta == "notesSlide":
                    deli.append((cilj, f"Opombe k prosojnici {n}"))
                elif vrsta == "slideLayout":
                    predloge.append(cilj)
                    predloge += [c for v, c in self._povezave(cilj).values() if v == "slideMaster"]
        deli += [(ime, "Predloga") for ime in dict.fromkeys(predloge)]
        return [(ime, mesto) for ime, mesto in dict(deli).items() if ime in self.imena]

    def _preberi(self, ime, mesto):
        try:
            koren = self._xml(ime)
        except etree.XMLSyntaxError:
            self.opozorila.append(f"Dela »{mesto}« ni bilo mogoče prebrati, zato je ostal v angleščini.")
            return
        self.drevesa[ime] = koren
        za_prevod = set()
        for p in koren.iter(W + "p", A + "p"):
            je_w = p.tag == W + "p"
            if not je_w and mesto == "Predloga" and self._ograda(p) is not None:
                continue        # »Kliknite za urejanje naslova« se v predstavitvi ne vidi
            if not je_w and self._ograda(p) in ("sldNum", "dt"):
                continue
            slog = p.find(f"{W}pPr/{W}pStyle") if je_w else None
            if slog is not None and re.search(r"(?i)source ?code|^code|htmlpreformatted|listing", slog.get(W + "val", "")):
                continue        # programska koda
            o = Odstavek(p, WordOdstavek if je_w else RisbaOdstavek, self._vrsta(p, mesto), mesto)
            if o.segment:
                self.odstavki.append(o)
                za_prevod.add(p)
        for tabela in koren.iter(W + "tbl", A + "tbl"):
            self._stevilke(tabela, za_prevod)
        for v in koren.iterfind(f".//{C}strCache/{C}pt/{C}v"):
            if v.text and je_za_prevod(v.text):
                self.oznake.append((v, Segment(v.text.strip(), "chart label", mesto)))

    def _stevilke(self, tabela, za_prevod):
        """Celice, v katerih so samo številke: zapomnimo si, kateri deli besedila dobijo slovenska ločila."""
        ns = W if tabela.tag == W + "tbl" else A
        vrstice, mesta = [], {}
        for v in tabela.iter(ns + "tr"):
            if next(v.iterancestors(ns + "tbl")) is not tabela:
                continue                # vgnezdena tabela pride na vrsto posebej
            odstavki = [[p for p in c.iter(ns + "p") if next(p.iterancestors(ns + "tc")) is c]
                        for c in v.iter(ns + "tc") if next(c.iterancestors(ns + "tr")) is v]
            for n in range(max(map(len, odstavki), default=0)):
                vrstica = []
                for celica in odstavki:
                    deli = self._besedilo(celica[n]) if n < len(celica) and celica[n] not in za_prevod else []
                    mesta[len(vrstice), len(vrstica)] = deli
                    vrstica.append("".join(d for _, d in deli))
                vrstice.append(vrstica)
        for mesto, novo in v_tabeli(vrstice).items():
            for el, staro in mesta[mesto]:
                if el is not None and novo[:len(staro)] != staro:
                    self.stevilke.append((el, novo[:len(staro)]))
                novo = novo[len(staro):]

    @staticmethod
    def _besedilo(p) -> list[tuple]:
        """(element, besedilo); slike, tabulatorji in prelomi so presledek brez elementa."""
        if p.tag == W + "p":
            return [(a.el if a.el.tag == W + "t" else None, a.besedilo) if a.vrsta == "t" else (None, " ") for a in WordOdstavek.atomi(p)]
        return [(el.find(A + "t"), el.findtext(A + "t") or "") if el.tag == A + "r" else (None, " ") for el in p]

    @staticmethod
    def _ograda(p):
        """Vrsta ograde (placeholder), v kateri je besedilo, ali None."""
        for sp in p.iterancestors(P + "sp"):
            ph = sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph")
            return None if ph is None else ph.get("type", "body")
        return None

    def _vrsta(self, p, mesto):
        if next(p.iterancestors(W + "tc", A + "tc"), None) is not None:
            return "table cell"
        if p.tag == A + "p":
            if "Opombe" in mesto:
                return "speaker notes"
            if next(p.iterancestors(C + "chartSpace"), None) is not None:
                return "chart label"
            return "slide title" if self._ograda(p) in ("title", "ctrTitle") else "slide text"
        slog = p.find(f"{W}pPr/{W}pStyle")
        slog = slog.get(W + "val", "") if slog is not None else ""
        if re.match(r"(?i)heading|title|naslov", slog) or p.find(f"{W}pPr/{W}outlineLvl") is not None:
            return "heading"
        if re.match(r"(?i)caption|napis", slog):
            return "caption"
        return {"Opombe": "footnote", "Končne opombe": "footnote", "Komentarji": "comment"}.get(mesto, "paragraph")

    def shrani(self, mapa: Path, ime: str) -> list[Path]:
        dolzine: dict = {}
        for o in self.odstavki:
            if o.segment.prevod is None:
                continue
            telo = next(o.p.iterancestors(P + "txBody"), None)
            if telo is not None:
                d = dolzine.setdefault(telo, [0, 0])
                d[0] += len(o.segment.besedilo)
                d[1] += len(o.segment.prevod)
            o.zapisi()
        for el, novo in self.stevilke:
            el.text = novo
        for v, s in self.oznake:
            if s.prevod is not None:
                v.text = s.prevod
        for telo, (prej, potem) in dolzine.items():
            self._prilagodi_pisavo(telo, prej, potem)

        pot = prosta_pot(mapa, ime, self.pot.suffix.lower())
        with zipfile.ZipFile(pot, "w", zipfile.ZIP_DEFLATED) as izhod:
            for info in self.zip.infolist():
                podatki = self.zip.read(info)
                if info.filename in self.drevesa:
                    podatki = self._v_bajte(self.drevesa[info.filename])
                elif info.filename == "word/styles.xml":
                    koren = self._xml(info.filename)
                    self._jezik_slogov(koren)
                    podatki = self._v_bajte(koren)
                izhod.writestr(info.filename, podatki)
        return [pot]

    @staticmethod
    def _jezik_slogov(koren):
        """Word naj črkovanje in deljenje besed preverja v slovenščini."""
        for el in koren.iter(W + "lang"):
            if el.get(W + "val"):
                el.set(W + "val", "sl-SI")
        mesto = koren
        for ime in ("docDefaults", "rPrDefault", "rPr", "lang"):
            nov = mesto.find(W + ime)
            if nov is None:
                nov = etree.Element(W + ime)
                mesto.append(nov) if ime == "lang" else mesto.insert(0, nov)
            mesto = nov
        mesto.set(W + "val", "sl-SI")

    @staticmethod
    def _v_bajte(koren):
        return etree.tostring(koren, xml_declaration=True, encoding="UTF-8", standalone=True)

    @staticmethod
    def _prilagodi_pisavo(telo, prej, potem):
        """Slovensko besedilo je daljše; pisavo malenkost pomanjšamo, da ostane v okvirju."""
        lastnosti = telo.find(A + "bodyPr")
        if lastnosti is None or potem < 60 or potem <= prej * 1.08 or lastnosti.find(A + "spAutoFit") is not None:
            return
        faktor = max(0.8, (prej / potem) ** 0.5)
        prilagodi = lastnosti.find(A + "normAutofit")
        if prilagodi is None:
            ostalo = lastnosti.find(A + "noAutofit")
            prilagodi = etree.Element(A + "normAutofit")
            if ostalo is not None:
                lastnosti.replace(ostalo, prilagodi)
            else:       # vrstni red po shemi: prstTxWarp, prilagoditev, scene3d …
                mesto = 1 if lastnosti.find(A + "prstTxWarp") is not None else 0
                lastnosti.insert(mesto, prilagodi)
        zdaj = prilagodi.get("fontScale", "100000")
        zdaj = float(zdaj[:-1]) * 1000 if zdaj.endswith("%") else float(zdaj)
        prilagodi.set("fontScale", str(int(max(25000, zdaj * faktor) // 500 * 500)))
