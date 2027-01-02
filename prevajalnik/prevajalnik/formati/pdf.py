"""PDF. Dva izhoda: PDF z enako postavitvijo ali Word za urejanje. Skenirane strani prebere Claude iz slike in gredo vedno v Word."""
from __future__ import annotations

import html
import io
import re
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf

from ..segment import VNOS_LITERATURE, Segment, brez_oznak, je_za_prevod, popravi, razcleni
from ..stevilke import NIZ, ostevilcenje, slovensko, ze_z_vejico
from . import NapakaDatoteke, prosta_pot

pymupdf.TOOLS.mupdf_display_errors(False)
pymupdf.TOOLS.mupdf_display_warnings(False)
pymupdf.no_recommend_layout()

NADPISANO, LEZECE, SERIFNO, STALNO, KREPKO = 1, 2, 4, 8, 16
PODPISANO = 64
# Zastavice v datotekah PDF pogosto lažejo, zato ima ime pisave prednost.
BREZ_SERIFOV = re.compile(r"(?i)sans|arial|helvet|calibri|carlito|verdana|tahoma|segoe|roboto|lato\b|myriad|frutiger|univers|futura|gill|trebuchet|aptos|"
                          r"corbel|candara|franklin|avenir|avantgarde|akzidenz|eurostile|swiss|interstate|lucidagrande|inter\b|montserrat|poppins|optima|gothic|grotes|cmss|sfs[sxio]\d|nimbussan|dinpro|ubuntu|nunito|raleway")
S_SERIFI = re.compile(r"(?i)times|roman|serif|garamond|georgia|\bcm(?:r|b|ti|sl|cs)|\bsf(?:rm|b[xil]|ti|sl|cc)\d|nimbusrom|minion|palatino|bookman|century|cambria|caladea|baskerville|bodoni|caslon|charter|utopia|stix|sabon")
TIPKANE = re.compile(r"(?i)mono|cour|code|consol|typewriter|cmtt|cmsltt|cmitt|\bsf(?:tt|it|st)\d|menlo|inconsolata|fixed")
KREPKE = re.compile(r"(?i)bold|black|heavy|-bd|demi|-medi(?![a-z])|-mediital|\bcm(?:b|ssbx|ssdc)|\bsf(?:b[xil]|sx|so)\d")      # tudi pisave LaTeXa: CMBX, CMTI …
NAGNJENE = re.compile(r"(?i)ital|obli|slant|-it\b|\bcm(?:ti|sl|bxti|bxsl|ssi|itt)|\bsf(?:ti|sl|b[il]|si|so|it|st)\d")
MAT_PISAVE = re.compile(r"(?i)CMMI|CMSY|CMEX|MSAM|MSBM|Math|Symbol|MTEX|MTMI|MTSY|Euclid|StixSize|EUFM|rsfs|wasy")
ALINEJA = re.compile(r"^\s*(?:[•●○◦▪■□–—‣⁃➢➤✓·\uf0b7\uf0a7\uf0d8]|[-*](?=\s)|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,4})[.)](?=\s))\s*")
SAMO_ZNAK = re.compile(r"^\s*(?:[•●○◦▪■□‣⁃➢➤✓·\uf0b7\uf0a7\uf0d8–—-]|\(?(?:\d{1,3}|[a-zA-Z]|[ivxIVX]{1,4})[.)])\s*$")
BESEDA = re.compile(r"[^\W\d_]{3,}")
# Pisava Symbol: Word grške črke in znake v PDF zapiše na zasebna mesta (U+F061 namesto α).
SIMBOLI = dict(zip([0xF000 + ord(c) for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ+-=<>()[]/,.%0123456789"],
                   "αβχδεφγηιϕκλμνοπθρστυϖωξψζΑΒΧΔΕΦΓΗΙϑΚΛΜΝΟΠΘΡΣΤΥςΩΞΨΖ+−=<>()[]/,.%0123456789"))
SIMBOLI |= {0xF0A3: "≤", 0xF0B3: "≥", 0xF0B1: "±", 0xF0B4: "×", 0xF0B9: "≠", 0xF0BB: "≈", 0xF0D7: "⋅", 0xF0E5: "∑", 0xF0D6: "√", 0xF0A5: "∞", 0xF0AE: "→"}
FUNKCIJE = {"sin", "cos", "tan", "log", "exp", "max", "min", "lim", "arg", "det", "var", "cov", "mod", "sup", "inf", "div", "rot", "grad"}


@dataclass
class Vrstica:
    bbox: pymupdf.Rect
    deli: list            # (besedilo, slog, barva, velikost)
    osnovnica: float
    velikost: float
    blok: int
    pisava: str
    zacetki: list[float]  # levi rob vsakega dela

    @property
    def besedilo(self):
        return "".join(d[0] for d in self.deli)

    def delez(self, zastavica):
        vse = sum(len(d[0].strip()) for d in self.deli) or 1
        return sum(len(d[0].strip()) for d in self.deli if d[1] & zastavica) / vse


@dataclass
class Odstavek:
    stran: int
    vrstice: list[Vrstica]
    segment: Segment | None = None
    del_: int = 0                 # kateri del skupnega segmenta (odstavek čez dva stolpca ali strani)
    slogi: dict = field(default_factory=dict)
    osnova: int = 0
    barva: int = 0
    noga: bool = False            # ponavljajoča se glava ali noga strani
    stevilka: bool = False        # številka v tabeli, ki ji zamenjamo samo ločila
    alineja: str = ""             # »•« ali »1.«, ki v PDF-ju ostane na svojem mestu
    nadaljuje: bool = False       # drugi del odstavka, ki se ovija okoli okvirja ali slike
    lega: tuple | None = None     # napis v drugi smeri kot besedilo strani, npr. ob navpični osi grafa

    def __post_init__(self):
        self.uredi()

    def uredi(self):
        self.bbox = pymupdf.Rect(self.vrstice[0].bbox)
        for v in self.vrstice[1:]:
            self.bbox |= v.bbox
        velikosti = Counter()
        for v in self.vrstice:
            for besedilo, _, _, velikost in v.deli:
                velikosti[round(velikost * 2) / 2] += len(besedilo.strip())
        self.velikost = velikosti.most_common(1)[0][0] or 8

    @property
    def besedilo(self):
        return " ".join(v.besedilo.strip() for v in self.vrstice)


def _slog(span) -> int:
    ime = span["font"]
    slog = span["flags"] & (LEZECE | SERIFNO | STALNO | KREPKO)
    if KREPKE.search(ime):
        slog |= KREPKO
    if NAGNJENE.search(ime):
        slog |= LEZECE
    if TIPKANE.search(ime):
        slog |= STALNO
    elif BREZ_SERIFOV.search(ime) or S_SERIFI.search(ime):
        slog &= ~STALNO
    return slog


# Delci vsebine strani: niz z ukazom ' ali ", drugi nizi, komentarji in slike v vrstici (v njih ne smemo ničesar zamenjati).
_NIZ = rb"\((?:[^()\\]|\\.|\((?:[^()\\]|\\.|\((?:[^()\\]|\\.)*\))*\))*\)|<[0-9A-Fa-f\s]*>"
UKAZI = re.compile(rb"(?s)(?P<slika>\bBI\b.*?\bID\s.*?\sEI\b)|(?P<komentar>%[^\r\n]*)|(?:(?P<tw>[-+.\d]+)\s+(?P<tc>[-+.\d]+)\s*)?(?P<niz>" + _NIZ + rb")(?:\s*(?P<ukaz>['\"]))?")


def _zamenjaj_ukaz(m) -> bytes:
    if m["ukaz"] == b"'" and m["tw"] is None:
        return b" T* " + m["niz"] + b" Tj "
    if m["ukaz"] == b'"' and m["tw"] is not None:
        return m["tw"] + b" Tw " + m["tc"] + b" Tc T* " + m["niz"] + b" Tj "
    return m[0]


def _besedilo_strani(stran, zastavice: int) -> list[dict]:
    """Bloki besedila na strani. Izpolnjena polja obrazcev in opombe bralca niso del dokumenta; če bi jih prevedli, bi prevod ležal čez izvirnik."""
    if stran.first_widget or stran.first_annot:
        return pymupdf.TextPage(stran.get_displaylist(annots=0).get_textpage(zastavice)).extractDICT()["blocks"]
    return stran.get_text("dict", flags=zastavice)["blocks"]


class Pdf:
    def __init__(self, pot: Path, izhod: str = "pdf"):
        self.pot, self.izhod = pot, izhod
        self.opozorila: list[str] = []
        try:
            self.doc = pymupdf.open(stream=pot.read_bytes(), filetype="pdf")      # izvirnika ne držimo odprtega, sicer ga Windows zaklene
        except Exception as e:
            raise NapakaDatoteke("Datoteke PDF ni mogoče prebrati. Verjetno je poškodovana.") from e
        if self.doc.needs_pass:
            raise NapakaDatoteke("PDF je zaklenjen z geslom. Shrani ga brez gesla in poskusi znova.")
        n = len(self.doc)
        self.opis = f"{n} " + ({1: "stran", 2: "strani", 3: "strani", 4: "strani"}.get(n % 100, "strani"))
        self.skeni: list[int] = []
        self.odstavki: list[list[Odstavek]] = []
        self.poenostavljeni: set[int] = set()
        self.tipkan = False
        self.prikaz: dict[int, int] = {}                            # zasuk strani, ki ga ob shranjevanju vrnemo
        self.lezece: dict[int, tuple[pymupdf.Matrix, int]] = {}     # strani z zasukanim besedilom: (pretvorba v vodoravno lego, zasuk)
        self.ob_strani: dict[int, list[Odstavek]] = {}              # navpični napisi na sicer vodoravni strani
        for stran in self.doc:
            if self._je_sken(stran):
                self.skeni.append(stran.number)
                self.odstavki.append([])
            else:
                self._vodoravno(stran)
                self.odstavki.append(self._odstavki(stran))
                if self.izhod == "pdf":
                    self.ob_strani[stran.number] = self._ob_strani(stran)
        if self.skeni and len(self.skeni) < n and self.izhod == "pdf" and len(self.skeni) <= max(2, n // 10):
            # Platnice in posamezne slikovne strani ne smejo spremeniti cele knjige v Word.
            strani = ", ".join(str(s + 1) for s in self.skeni)
            self.opozorila.append((f"Stran {strani} je slika in v PDF-ju ostane v angleščini." if len(self.skeni) == 1 else
                                   f"Strani {strani} so slike in v PDF-ju ostanejo v angleščini.") + " Za prevod teh strani izberi izhod »Word«.")
            self.skeni = []
        elif self.skeni:
            self.izhod = "word"
            self.opis += f", skeniranih {len(self.skeni)}"
        self.sken_bloki: dict[int, list[dict]] = {}
        self._noge()
        self._segmenti()
        self._stevilke()
        self.kazalo = self.doc.get_toc(simple=False) if self.izhod == "pdf" else []
        self.kazalo_segmenti = []
        for vnos in self.kazalo:
            s = Segment(re.sub(r"\s+", " ", vnos[1]).strip(), "table of contents entry", "Kazalo")
            self.kazalo_segmenti.append(s)
            if re.search(r"[^\W\d_]{2}", s.besedilo):
                self.segmenti.append(s)

    # ---------- branje ----------

    @staticmethod
    def _je_sken(stran) -> bool:
        povrsina = abs(stran.rect) or 1
        velika = any(abs(pymupdf.Rect(i["bbox"]) & stran.rect) > 0.6 * povrsina for i in stran.get_image_info())
        if not velika:
            return False
        sledi = [s for s in stran.get_texttrace() if s["chars"]]
        vidno = sum(len(s["chars"]) for s in sledi if s["type"] != 3)
        return vidno < 30

    def _vodoravno(self, stran):
        """Na ležečih straneh (široke tabele) je besedilo zasukano. Strani ne spreminjamo, le računamo, kot da je vodoravno."""
        if stran.rotation:
            self.prikaz[stran.number] = stran.rotation
            stran.set_rotation(0)
        smeri = Counter()
        for blok in _besedilo_strani(stran, pymupdf.TEXT_MEDIABOX_CLIP):
            for v in blok.get("lines", ()):
                smeri[tuple(map(round, v["dir"]))] += sum(len(s["text"].strip()) for s in v["spans"])
        lega = self._lege(stran).get(smeri.most_common(1)[0][0]) if smeri else None
        if lega and lega[1]:
            self.lezece[stran.number] = lega

    @staticmethod
    def _lege(stran) -> dict:
        s, v = stran.rect.width, stran.rect.height
        return {(1, 0): (pymupdf.Matrix(1, 1), 0), (0, -1): (pymupdf.Matrix(0, 1, -1, 0, v, 0), 90),
                (0, 1): (pymupdf.Matrix(0, -1, 1, 0, 0, s), 270), (-1, 0): (pymupdf.Matrix(-1, 0, 0, -1, s, v), 180)}

    def _lega(self, stran) -> tuple[pymupdf.Matrix, int]:
        return self.lezece.get(stran.number, (pymupdf.Matrix(1, 1), 0))

    def _okvir_strani(self, stran) -> pymupdf.Rect:
        return stran.rect * self._lega(stran)[0]

    def pokoncna(self, stran):
        """Stran, na kateri je besedilo vodoravno (za iskanje tabel in slik)."""
        if stran.number not in self.lezece:
            return stran
        nova = pymupdf.open().new_page(width=self._okvir_strani(stran).width, height=self._okvir_strani(stran).height)
        nova.show_pdf_page(nova.rect, self.doc, stran.number, rotate=-self._lega(stran)[1])
        return nova

    def _vrstice(self, stran, lega=None) -> list[Vrstica]:
        zastavice = pymupdf.TEXT_PRESERVE_WHITESPACE | pymupdf.TEXT_CID_FOR_UNKNOWN_UNICODE | pymupdf.TEXT_MEDIABOX_CLIP
        vse, lega = [], (lega or self._lega(stran))[0]
        for nb, blok in enumerate(_besedilo_strani(stran, zastavice)):
            surove = []
            for v in blok.get("lines", ()):
                if abs(v["dir"][0] * lega.a + v["dir"][1] * lega.c - 1) > 0.02:
                    continue            # besedilo v drugi smeri
                deli = [s for s in v["spans"] if s["text"]]
                for s in deli:
                    s["bbox"], s["origin"] = tuple(pymupdf.Rect(s["bbox"]) * lega), tuple(pymupdf.Point(s["origin"]) * lega)
                for a, b in zip(deli, deli[1:]):        # LaTeX znak © sestavi iz črke c in kroga
                    if b["text"][0] in "\u20dd\u25ef" and a["text"].endswith("c"):
                        a["text"], b["text"] = a["text"][:-1] + "©", b["text"][1:]
                deli = [s for s in deli if s["text"]]
                if any(s["text"].strip() for s in deli):
                    surove.append(deli)
            skupaj: list[list] = []
            for deli in surove:          # MuPDF razreže vrstico ob vsakem večjem presledku ali nadpisanem znaku
                if skupaj:
                    a, b = skupaj[-1][-1]["bbox"], deli[0]["bbox"]
                    vel = max(s["size"] for s in skupaj[-1] + deli)
                    prekriv = min(a[3], b[3]) - max(a[1], b[1])
                    if prekriv > 0.4 * min(a[3] - a[1], b[3] - b[1]) and -0.3 * vel < b[0] - a[2] < 0.9 * vel:
                        if b[0] - a[2] > 0.15 * vel and not skupaj[-1][-1]["text"].endswith(" "):
                            deli[0]["text"] = " " + deli[0]["text"]
                        skupaj[-1].extend(deli)
                        continue
                skupaj.append(list(deli))
            for deli in self._razvlecene(skupaj):
                vse.append(self._vrstica(deli, nb))
        return vse

    @staticmethod
    def _razvlecene(kosi: list[list]) -> list[list]:
        """Obojestransko poravnana vrstica ima lahko med besedami zelo široke presledke. Od vrstice tabele jo ločimo po sosednji
        vrstici, ki brez prekinitve sega od roba do roba."""
        levo, desno, osn = (lambda k: k[0]["bbox"][0]), (lambda k: k[-1]["bbox"][2]), (lambda k: k[0]["origin"][1])
        besed = lambda k: len(BESEDA.findall("".join(s["text"] + " " for s in k)))
        izhod: list[list] = []
        i = 0
        while i < len(kosi):
            j, vel = i + 1, max(s["size"] for s in kosi[i])
            while j < len(kosi) and abs(osn(kosi[j]) - osn(kosi[i])) < 0.1 * vel and 0 < levo(kosi[j]) - desno(kosi[j - 1]) < 2.3 * vel:
                j += 1
            # Oznaka na začetku ([15], 3.) ostane posebej, zato poskusimo tudi brez prvega kosa.
            for zac in range(i, min(i + 2, j - 1)):
                niz = kosi[zac:j]
                if besed([s for k in niz for s in k]) >= 3 and sum(besed(k) > 0 for k in niz) > len(niz) / 2 \
                        and not any(_slog(s) & STALNO for k in niz for s in k) \
                        and any(0.6 * vel < abs(osn(x) - osn(niz[0])) < 1.7 * vel and abs(desno(x) - desno(niz[-1])) < 0.6 * vel
                                and abs(levo(niz[0]) - levo(x)) < 3 * vel and besed(x) > 3 for x in kosi):
                    for k in niz[1:]:
                        k[0]["text"] = " " + k[0]["text"].lstrip()
                    izhod += kosi[i:zac] + [[s for k in niz for s in k]]
                    break
            else:
                izhod += kosi[i:j]
            i = j
        return izhod

    @staticmethod
    def _vrstica(spani, nb) -> Vrstica:
        glavni = max(spani, key=lambda s: (len(s["text"].strip()) * s["size"]))
        velikost, osnovnica = glavni["size"], glavni["origin"][1]
        bbox = pymupdf.Rect()
        deli, zadnja = [], None
        for s in spani:
            slog = _slog(s)
            if s["text"].strip():
                # Presledki na robovih (naslov, v tipkanem besedilu na sredino pomaknjen s presledki) ne zasedajo prostora.
                r, znakov = pymupdf.Rect(s["bbox"]), len(s["text"])
                presledek = r.width / znakov if slog & STALNO else min(0.25 * s["size"], r.width / znakov)
                r.x0 += presledek * (znakov - len(s["text"].lstrip()))
                r.x1 -= presledek * (znakov - len(s["text"].rstrip()))
                s["bbox"] = tuple(r)
                bbox = r if bbox.is_empty else bbox | r
            if s["size"] < 0.85 * velikost and s["text"].strip():
                # MuPDF besedilu za indeksom včasih pripiše osnovnico indeksa, zato primerjamo s prejšnjim delom.
                odmik = (osnovnica if zadnja is None else zadnja) - s["origin"][1]
                if odmik > 0.15 * velikost:
                    slog |= NADPISANO
                elif odmik < -0.05 * velikost:
                    slog |= PODPISANO
            elif s["text"].strip():
                zadnja = s["origin"][1]
            if MAT_PISAVE.search(s["font"]):
                slog |= 128
            besedilo = s["text"].translate(SIMBOLI) if "symbol" in s["font"].lower() else s["text"]
            deli.append((besedilo.replace("\u00a0", " ").replace("\t", " "), slog, s["color"], s["size"]))
        return Vrstica(bbox, deli, osnovnica, velikost, nb, glavni["font"], [s["bbox"][0] for s in spani])

    def _ob_strani(self, stran) -> list[Odstavek]:
        """Napisi ob navpičnih oseh grafov in v zasukanih glavah tabel. Pripisi na robu strani (arXiv, založnik) ostanejo, kot so."""
        glavna = self._lega(stran)
        telo = [o.bbox * ~glavna[0] for o in self.odstavki[stran.number]]
        izhod = []
        for lega in self._lege(stran).values():
            if lega[1] in (glavna[1], (glavna[1] + 180) % 360):
                continue
            for v in self._vrstice(stran, lega):
                o = Odstavek(stran.number, [v], lega=lega)
                r = o.bbox * ~lega[0]
                zunaj = telo and (r.x1 < min(t.x0 for t in telo) or r.x0 > max(t.x1 for t in telo)
                                  or r.y1 < min(t.y0 for t in telo) or r.y0 > max(t.y1 for t in telo))
                if self._za_prevod(o) and not (zunaj and len(o.besedilo) > 45) and not o.besedilo.strip().startswith("arXiv:"):
                    izhod.append(o)
        return izhod

    def _odstavki(self, stran) -> list[Odstavek]:
        odstavki: list[list[Vrstica]] = []
        for v in self._vrstice(stran):
            if odstavki and self._se_nadaljuje(odstavki[-1], v):
                odstavki[-1].append(v)
            else:
                odstavki.append([v])
        vsi = []
        for vrstice in self._stekajoci(odstavki):
            # Alineja na začetku (•, 1.) ostane na svojem mestu, prevedemo samo besedilo za njo.
            prva, alineja = vrstice[0], ""
            while len(prva.deli) > 1 and (not prva.deli[0][0].strip() or not alineja and SAMO_ZNAK.match(prva.deli[0][0])):
                alineja = prva.deli.pop(0)[0].strip() or alineja
                prva.zacetki.pop(0)
                prva.bbox.x0 = prva.zacetki[0]
            meja = self._ob_okvirju(vrstice)
            vsi.append(Odstavek(stran.number, vrstice[:meja], alineja=alineja))
            if meja:
                vsi.append(Odstavek(stran.number, vrstice[meja:], nadaljuje=True))
        return vsi

    @staticmethod
    def _ob_okvirju(vrstice: list[Vrstica]) -> int | None:
        """Besedilo, ki se ovija okoli okvirja ali slike, ima ožji in širši del. Vrne mesto preloma, da prevod ne seže čez okvir."""
        desno, vel = [v.bbox.x1 for v in vrstice], vrstice[0].velikost
        for i in range(1, len(vrstice)):
            if i >= 3 and desno[i] > max(desno[:i]) + 5 * vel or len(vrstice) - i >= 4 and min(desno[:i]) > max(desno[i:]) + 5 * vel:
                return i
        return None

    @staticmethod
    def _stekajoci(odstavki: list[list[Vrstica]]) -> list[list[Vrstica]]:
        """Odstavek z uvodno besedo (»Keywords   besedilo«), ki se v drugi vrstici vrne pod njo, je en odstavek."""
        izhod: list[list[Vrstica]] = []
        for vrstice in odstavki:
            uvod = izhod[-1] if izhod else None
            if uvod and len(uvod) == 1 and len(vrstice) > 1:
                a, b = uvod[0], vrstice[0]
                if abs(a.osnovnica - b.osnovnica) < 0.3 * a.velikost and a.bbox.x1 <= b.bbox.x0 + 1 \
                        and vrstice[1].bbox.x0 < a.bbox.x1 - 1 and not SAMO_ZNAK.match(a.besedilo):
                    Pdf._pripni(a, b)
                    izhod[-1] = [a] + vrstice[1:]
                    continue
            if len(izhod) > 1 and len(izhod[-1]) == len(izhod[-2]) == 1:
                # Uvodna beseda in ena vrstica besedila, ki se nadaljuje spodaj. Vrstic tabele ne smemo združiti.
                a, b, c = izhod[-2][0], izhod[-1][0], vrstice[0]
                if abs(a.osnovnica - b.osnovnica) < 0.3 * a.velikost and 0 <= b.bbox.x0 - a.bbox.x1 < 2.5 * a.velikost \
                        and 0.6 * a.velikost < c.osnovnica - b.osnovnica < 1.6 * a.velikost and abs(c.bbox.x0 - a.bbox.x0) < a.velikost \
                        and abs(c.velikost - b.velikost) < 0.6 and (b.besedilo.rstrip().endswith("-") or re.match(r"\s*[a-z]", c.besedilo)) \
                        and not SAMO_ZNAK.match(a.besedilo):
                    Pdf._pripni(a, b)
                    izhod[-2:] = [[a] + vrstice]
                    continue
            izhod.append(vrstice)
        # Krepka uvodna beseda in kratko besedilo za njo, vse v eni vrstici (»Keywords  besedilo«).
        koncno: list[list[Vrstica]] = []
        for vrstice in izhod:
            if koncno and len(koncno[-1]) == len(vrstice) == 1:
                a, b = koncno[-1][0], vrstice[0]
                if abs(a.osnovnica - b.osnovnica) < 0.3 * a.velikost and 0 <= b.bbox.x0 - a.bbox.x1 < 1.3 * a.velikost \
                        and a.delez(KREPKO) > 0.9 and b.delez(KREPKO) < 0.1 and len(b.besedilo.strip()) > 20 and not SAMO_ZNAK.match(a.besedilo):
                    Pdf._pripni(a, b)
                    continue
            koncno.append(vrstice)
        return koncno

    @staticmethod
    def _pripni(a: Vrstica, b: Vrstica):
        a.deli += [(" ", *b.deli[0][1:])] + b.deli
        a.zacetki += [b.bbox.x0] + b.zacetki
        a.bbox |= b.bbox

    @staticmethod
    def _se_nadaljuje(odst: list[Vrstica], v: Vrstica) -> bool:
        z = odst[-1]
        vel = z.velikost
        if abs(v.velikost - vel) > 0.12 * vel:
            return False
        razmik = v.osnovnica - z.osnovnica
        if not 0.6 * vel < razmik < 2.1 * vel:
            return False
        if v.blok != z.blok and razmik > 1.6 * vel:
            return False
        if min(v.bbox.x1, z.bbox.x1) - max(v.bbox.x0, z.bbox.x0) < 0.3 * min(v.bbox.width, z.bbox.width):
            return False
        if len(odst) > 1 and razmik > 1.3 * (z.osnovnica - odst[-2].osnovnica):
            return False
        if ALINEJA.match(v.besedilo) and (v.blok != z.blok or ALINEJA.match(odst[0].besedilo) or re.search(r"[.:;]\s*$", z.besedilo)):
            return False
        if (z.delez(KREPKO) > 0.9) != (v.delez(KREPKO) > 0.9) and (z.delez(KREPKO) < 0.1 or v.delez(KREPKO) < 0.1):
            return False
        if (z.delez(STALNO) > 0.9) != (v.delez(STALNO) > 0.9) and (len(odst) == 1 or z.bbox.width < 0.8 * max(x.bbox.width for x in odst)):
            return False                # naslov ali uvod, ki mu sledi koda; sredi odstavka je tipkana vrstica le del povedi
        vnos = VNOS_LITERATURE.match(odst[0].besedilo)
        if vnos and VNOS_LITERATURE.match(v.besedilo) and re.search(r"(?:[.)\]]|\d|/\S+)\s*$", z.besedilo) and v.bbox.x0 < odst[0].bbox.x0 + 0.3 * vel:
            return False                # naslednji vnos v seznamu literature
        if len(odst) > 1 and abs(v.bbox.x0 - odst[0].bbox.x0) < 0.3 * vel and all(x.bbox.x0 - v.bbox.x0 > 0.7 * vel for x in odst[1:]) \
                and max(x.bbox.x0 for x in odst[1:]) - min(x.bbox.x0 for x in odst[1:]) < 0.3 * vel:
            return False                # viseči zamik: vrstica na levem robu začne nov odstavek
        if abs((v.bbox.x0 + v.bbox.x1) - (z.bbox.x0 + z.bbox.x1)) < 0.5 * vel and abs(v.bbox.x0 - z.bbox.x0) > vel:
            return True                 # sredinsko poravnano
        levo = min(x.bbox.x0 for x in (odst[1:] or odst))
        desno = max(x.bbox.x1 for x in odst)
        konec_povedi = re.search(r"[.!?:;]['\"”’»)\]]*\s*$", z.besedilo)
        zamik = v.bbox.x0 - levo
        if len(odst) > 1 and zamik > 0.7 * vel:
            return False                # zamik prve vrstice novega odstavka
        if len(odst) == 1 and zamik > 0.7 * vel and konec_povedi and not vnos and not ALINEJA.match(z.besedilo):
            return False
        if konec_povedi and max(desno, v.bbox.x1) - z.bbox.x1 > 0.2 * max(desno - levo, v.bbox.width) and len(odst) > 1:
            return False                # zadnja vrstica prejšnjega odstavka je kratka
        return True

    def _noge(self):
        """Glave in noge, ki se ponavljajo na več straneh: pri izhodu v Word jih izpustimo."""
        if len(self.doc) < 4:
            return
        stevec = Counter()
        rob = []
        for stran, odst in zip(self.doc, self.odstavki):
            visina = self._okvir_strani(stran).height
            for o in odst:
                if len(o.vrstice) < 3 and (o.bbox.y1 < 0.1 * visina or o.bbox.y0 > 0.9 * visina):
                    kljuc = re.sub(r"\d+|\b[ivxlc]+\b", "#", o.besedilo).strip()
                    stevec[kljuc] += 1
                    rob.append((o, kljuc))
        for o, kljuc in rob:
            o.noga = stevec[kljuc] >= 3 or kljuc == "#"

    def _segmenti(self):
        vsi = [o for stran in self.odstavki for o in stran]
        self.telo = Counter()
        for o in vsi:
            self.telo[round(o.velikost)] += len(o.besedilo)
        self.telo = self.telo.most_common(1)[0][0] if self.telo else 11
        vrstice = [v for o in vsi for v in o.vrstice]
        self.tipkan = sum(len(v.besedilo) * v.delez(STALNO) for v in vrstice) > 0.85 * sum(len(v.besedilo) for v in vrstice)
        besednjak = Counter(b.lower() for o in vsi for v in o.vrstice for b in re.findall(r"[\w-]+", v.besedilo))
        self.segmenti: list[Segment] = []
        uporabljeni: set[int] = set()
        for i, o in enumerate(vsi):
            if id(o) in uporabljeni or not self._za_prevod(o):
                continue
            skupina = [o]
            while (nasl := self._nadaljevanje(vsi, i, skupina[-1])) and id(nasl) not in uporabljeni:
                skupina.append(nasl)
                uporabljeni.add(id(nasl))
                i = vsi.index(nasl, i)
            segment = Segment(self._oznaci(skupina, besednjak), self._vrsta(o), f"Stran {o.stran + 1}")
            for n, del_ in enumerate(skupina):
                del_.segment, del_.del_ = segment, n
            self.segmenti.append(segment)
        napisi = [o for st in self.ob_strani.values() for o in st]
        for o in napisi:
            o.segment = Segment(self._oznaci([o], besednjak), "label or table cell", f"Stran {o.stran + 1}")
        if napisi:
            self.segmenti = sorted(self.segmenti + [o.segment for o in napisi], key=lambda s: int(s.mesto.split()[1]))

    def _stevilke(self):
        """Številke v tabelah dobijo slovenska ločila. Tabele pogosto nimajo črt, zato jih prepoznamo po poravnavi."""
        for n, odst in enumerate(self.odstavki):
            vse = [v for o in odst for v in o.vrstice]
            stevilke = sorted((v for o in odst if not o.segment and not o.noga for v in o.vrstice
                               if NIZ.search(v.besedilo) and not BESEDA.search(v.besedilo) and v.delez(128) < 0.3 and v.delez(STALNO) < 0.9),
                              key=lambda v: v.osnovnica)
            if ze_z_vejico([v.besedilo for v in stevilke]):
                continue
            stolpci: list[list[Vrstica]] = []
            for v in stevilke:
                for s in stolpci:
                    a, b = s[-1].bbox, v.bbox
                    if 0.6 * v.velikost < v.osnovnica - s[-1].osnovnica < 5 * v.velikost \
                            and min(a.x1, b.x1) - max(a.x0, b.x0) > 0.3 * min(a.width, b.width):
                        s.append(v)
                        break
                else:
                    stolpci.append([v])
            za_zapis = set()
            spremembe = {id(v): novo for v in stevilke if (novo := slovensko(v.besedilo)) != v.besedilo}
            for s in stolpci:
                if self._ob_naslovih(s, vse) and ostevilcenje([v.besedilo for v in s], True):
                    continue            # številke poglavij, postavk ali enačb
                v_stolpcu = sum(id(x) in spremembe for x in s) > 1
                for v in s:
                    vrstica = [x for x in vse if x is not v and abs(x.osnovnica - v.osnovnica) < 0.3 * v.velikost]
                    v_vrstici = any(id(x) in spremembe for x in vrstica)
                    # Ob osi grafa so številke samo v vrstici ali samo v stolpcu in brez napisa.
                    if id(v) in spremembe and (v_stolpcu and v_vrstici or (v_stolpcu or v_vrstici) and any(BESEDA.search(x.besedilo) for x in vrstica)):
                        za_zapis.add(id(v))
            # Številke v stolpcu so lahko prebrane kot en odstavek; vsaka mora ostati na svojem mestu.
            self.odstavki[n] = [d for o in odst for d in (
                [self._stevilka(o, v, spremembe[id(v)]) if id(v) in za_zapis else Odstavek(o.stran, [v]) for v in o.vrstice]
                if any(id(v) in za_zapis for v in o.vrstice) else [o])]

    def _stevilka(self, o: Odstavek, v: Vrstica, novo: str) -> Odstavek:
        """Številka z novim zapisom. Segmenta ni na seznamu za prevod, zato ne gre h Claudu in ne v pregled."""
        for i, (staro, *ostalo) in enumerate(v.deli):
            v.deli[i], novo = (novo[:len(staro)], *ostalo), novo[len(staro):]
        d = Odstavek(o.stran, [v], stevilka=True, alineja=o.alineja if v is o.vrstice[0] else "")
        besedilo = self._oznaci([d], Counter())
        d.segment = Segment(besedilo, prevod=besedilo)
        return d

    @staticmethod
    def _ob_naslovih(stolpec: list[Vrstica], vse: list[Vrstica]) -> bool:
        """Ali desno od številk stoji besedilo (2.1 Metoda) ali pa so vse v oklepaju na robu, kot številke enačb."""
        ob_besedilu = v_oklepaju = 0
        for v in stolpec:
            desno = min((x for x in vse if x.bbox.x0 >= v.bbox.x1 - 1 and abs(x.osnovnica - v.osnovnica) < 0.3 * v.velikost),
                        key=lambda x: x.bbox.x0, default=None)
            ob_besedilu += desno is not None and bool(BESEDA.search(desno.besedilo))
            v_oklepaju += desno is None and bool(re.fullmatch(r"\s*\(.*\)\s*", v.besedilo))
        return ob_besedilu > len(stolpec) / 2 or v_oklepaju == len(stolpec)

    def _za_prevod(self, o: Odstavek) -> bool:
        besedilo = o.besedilo
        besede = [b for b in BESEDA.findall(besedilo) if b.lower() not in FUNKCIJE]
        if not je_za_prevod(besedilo):
            return False
        if not besede and not re.fullmatch(r"\W*[^\W\d_]{2}\W*", besedilo):
            return False
        mat = sum(v.delez(128) * len(v.besedilo) for v in o.vrstice) / max(1, sum(len(v.besedilo) for v in o.vrstice))
        if mat > 0.3 and len(besede) < 4:
            return False                # samostojna enačba
        if all(v.delez(STALNO) > 0.9 for v in o.vrstice):
            if self.tipkan:             # cel dokument v pisavi pisalnega stroja: prevedemo vse razen kode in tabel, poravnanih s presledki
                return not re.search(r"[{}]|<-|==|^\s*[#$>]", besedilo) and not re.search(r"\S {3,}\S.*\S {3,}\S", besedilo)
            if len(besede) < 5 or re.search(r"[{};=<>()\[\]]|^\s*[#$>]|\S {3,}\S", besedilo) or len(re.findall(r"\S*\d\S*", besedilo)) > len(besede) / 3:
                return False            # programska koda ali izpis statističnega programa
        return True

    def _vrsta(self, o: Odstavek) -> str:
        krepko = all(v.delez(KREPKO) > 0.9 for v in o.vrstice)
        if o.velikost > 1.12 * self.telo or krepko and len(o.vrstice) <= 2 and len(o.besedilo) < 150:
            return "heading"
        if re.match(r"(?i)\s*(fig(ure|\.)|table|box|scheme)\s*\d", o.besedilo):
            return "caption"
        return "paragraph" if len(o.besedilo) > 60 else "label or table cell"

    def _nadaljevanje(self, vsi, i, o):
        """Poved, prekinjena na koncu stolpca ali strani, se nadaljuje v enem od naslednjih odstavkov."""
        if i + 1 < len(vsi) and vsi[i + 1].nadaljuje:
            return vsi[i + 1]
        if len(o.vrstice) < 2 or o.vrstice[-1].bbox.width < 0.7 * o.bbox.width:
            return None                 # prekinjen odstavek ima polno zadnjo vrstico; celica tabele je običajno nima
        if re.search(r"[.!?:;]['\"”’»)\]]*[\d,\s]*$", o.besedilo) or o.noga:
            return None
        for kand in vsi[i + 1:i + 16]:
            if kand.stran > o.stran + 1:
                return None
            if kand.noga or abs(kand.velikost - o.velikost) > 0.6 or kand.segment is not None:
                continue
            nov_stolpec = kand.stran > o.stran or kand.bbox.y0 < o.vrstice[-1].bbox.y0 and kand.bbox.x0 > o.bbox.x1 - 5
            if not nov_stolpec or not self._za_prevod(kand) or len(kand.besedilo) < 20:
                continue
            return kand if re.match(r"\s*[a-z(]", kand.besedilo) else None
        return None

    @staticmethod
    def _oznaci(skupina: list[Odstavek], besednjak) -> str:
        """Odstavek spremeni v besedilo z oznakami in združi besede, deljene na koncu vrstice."""
        tezave = Counter()
        barve = Counter()
        for o in skupina:
            for v in o.vrstice:
                for besedilo, slog, barva, _ in v.deli:
                    tezave[slog & (KREPKO | LEZECE | STALNO)] += len(besedilo.strip())
                    barve[barva] += len(besedilo.strip())
        osnova, barva = tezave.most_common(1)[0][0], barve.most_common(1)[0][0]
        prvi = skupina[0]
        deli: list[list] = []            # [besedilo, slog | 'x']

        def dodaj(besedilo, slog):
            if deli and deli[-1][1] != "x" and (deli[-1][1] == slog or not besedilo.strip()):
                deli[-1][0] += besedilo
            elif besedilo:
                deli.append([besedilo, slog])

        for n, o in enumerate(skupina):
            o.osnova, o.barva, o.slogi = osnova, barva, prvi.slogi
            if n:
                deli.append(["", "x"])
            for nv, v in enumerate(o.vrstice):
                if nv or n:
                    k = next((j for j in range(len(deli) - 1, -1, -1) if deli[j][1] != "x"), None)
                    prej = deli[k][0].rstrip() if k is not None else ""
                    nasl = re.match(r"\s*([\w-]*)", v.besedilo)[1]
                    if re.search(r"\w[-\u00ad\u2010]$", prej) and nasl[:1].islower():
                        zadnja = re.search(r"[\w-]*$", prej[:-1])[0]
                        z_vezajem = prej[-1] != "\u00ad" and besednjak[f"{zadnja}-{nasl}".lower()] > besednjak[f"{zadnja}{nasl}".lower()]
                        deli[k][0] = prej if z_vezajem else prej[:-1]
                    elif k is not None and not n:
                        deli[k][0] = deli[k][0].rstrip() + " "
                    elif k is not None:
                        deli[k][0] = deli[k][0].rstrip() + " "
                for besedilo, slog, _, _ in v.deli:
                    dodaj(besedilo, slog & (KREPKO | LEZECE | STALNO | NADPISANO | PODPISANO))
        izhod = []
        for besedilo, slog in deli:
            besedilo = re.sub(r" {2,}", " ", besedilo) if slog != "x" else ""
            if slog == "x":
                izhod.append("<x{}/>".format(sum(1 for z in izhod if z.startswith("<x")) + 1))
            elif slog == osnova or not besedilo.strip():
                izhod.append(besedilo)
            else:
                m = len(prvi.slogi) + 1
                prvi.slogi[m] = slog
                spredaj = besedilo[:len(besedilo) - len(besedilo.lstrip())]
                zadaj = besedilo[len(besedilo.rstrip()):]
                izhod.append(f"{spredaj}<g{m}>{besedilo.strip()}</g{m}>{zadaj}")
        return "".join(izhod).strip()

    def slika_strani(self, n: int) -> bytes:
        stran = self.doc[n]
        povecava = min(1900 / max(stran.rect.width, stran.rect.height), 4)
        return stran.get_pixmap(matrix=pymupdf.Matrix(povecava, povecava), colorspace=pymupdf.csGRAY).tobytes("png")

    # ---------- zapis ----------

    def shrani(self, mapa: Path, ime: str) -> list[Path]:
        if self.izhod == "word":
            from .pdf_word import v_word
            return [v_word(self, prosta_pot(mapa, ime, ".docx"))]
        return [self._shrani_pdf(prosta_pot(mapa, ime, ".pdf"))]

    def _shrani_pdf(self, pot: Path) -> Path:
        izris, listi = io.BytesIO(), []         # vse prevode narišemo v en dokument, da se pisave shranijo samo enkrat
        self.pisar = pymupdf.DocumentWriter(izris)
        for stran, odst in zip(self.doc, self.odstavki):
            skupine = [(self._lega(stran), odst)]
            skupine += [(lega, [o for o in self.ob_strani.get(stran.number, ()) if o.lega is lega]) for lega in
                        {id(o.lega): o.lega for o in self.ob_strani.get(stran.number, ())}.values()]
            skupine = [(lega, vsi, pr) for lega, vsi in skupine if (pr := [o for o in vsi if o.segment and o.segment.prevod is not None])]
            if skupine:
                self._pobrisi(stran, [(lega, pr) for lega, _, pr in skupine])
            for lega, vsi, prevedeni in skupine:
                self._narisi(stran, lega, vsi, prevedeni)
                listi.append((stran.number, lega[1]))
        self.pisar.close()
        if listi:
            prevodi = pymupdf.open("pdf", izris)
            for n, (stran, zasuk) in enumerate(listi):
                self.doc[stran].show_pdf_page(self.doc[stran].rect, prevodi, n, rotate=zasuk)
        for n, zasuk in self.prikaz.items():
            self.doc[n].set_rotation(zasuk)
        if self.kazalo:
            for vnos, s in zip(self.kazalo, self.kazalo_segmenti):
                if s.prevod:
                    vnos[1] = brez_oznak(s.prevod)
            try:
                self.doc.set_toc(self.kazalo)
            except Exception:
                self.opozorila.append("Zaznamkov v PDF-ju ni bilo mogoče prevesti.")
        try:
            self.doc.set_language("sl")
            self.doc.subset_fonts()
        except Exception:
            pass                        # vpliva samo na velikost datoteke
        self.doc.save(pot, garbage=2, deflate=True, use_objstms=1)     # 3 bi iskal še dvojnike, kar v velikih PDF-jih traja več kot pol minute
        return pot

    def _pobrisi(self, stran, skupine):
        """Izvirno besedilo odstrani, slike, črte in povezave ostanejo."""
        self._poenostavi(stran)
        povezave = [p for p in stran.get_links() if p["kind"] in (pymupdf.LINK_URI, pymupdf.LINK_GOTO, pymupdf.LINK_NAMED)]
        for (lega, _), prevedeni in skupine:
            nazaj = ~lega
            for o in prevedeni:
                for v in o.vrstice:
                    r = v.bbox
                    visina = r.height
                    stran.add_redact_annot(pymupdf.Rect(r.x0 + 0.2, r.y0 + 0.3 * visina, r.x1 - 0.2, r.y1 - 0.3 * visina) * nazaj, fill=False, cross_out=False)
        stran.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE, graphics=pymupdf.PDF_REDACT_LINE_ART_NONE)
        ostale = {(p["kind"], tuple(round(x) for x in p["from"])) for p in stran.get_links()}
        for p in povezave:
            if (p["kind"], tuple(round(x) for x in p["from"])) not in ostale:
                try:
                    stran.insert_link({k: w for k, w in p.items() if k not in ("xref", "id")})
                except Exception:
                    pass                # povezava na neobstoječ cilj

    def _poenostavi(self, stran):
        """Ukaza ' in " za izpis besedila zamenja z običajnima T* in Tj, ker knjižnica sicer izvirnika ne pobriše pravilno."""
        for xref in {*stran.get_contents(), *(x[0] for x in stran.get_xobjects())} - self.poenostavljeni:
            self.poenostavljeni.add(xref)
            try:
                vsebina = self.doc.xref_stream(xref) or b""
            except Exception:
                continue
            if b"'" in vsebina or b'"' in vsebina:
                nova = UKAZI.sub(_zamenjaj_ukaz, vsebina)
                if nova != vsebina:
                    self.doc.update_stream(xref, nova)

    def _narisi(self, stran, lega, odst, prevedeni):
        platno = self.pisar.begin_page(stran.rect * lega[0])
        ovire = self._ovire(stran, odst) if prevedeni[0].lega is None else []
        naris = [(o, self._okvir(stran, o, odst, ovire), *self._html(o)) for o in prevedeni]
        # Enako velike odstavke na strani pomanjšamo enako, da besedilo ne skače.
        skale: dict = {}
        for o, okvir, telo, slog in naris:
            if len(o.vrstice) > 2:
                skala = self._skala(telo, slog, okvir)
                k = round(o.velikost)
                skale[k] = min(skale.get(k, 1), max(skala, 0.82))
        for o, okvir, telo, slog in naris:
            s = skale.get(round(o.velikost), 1) if len(o.vrstice) > 2 or not (slog["krepko"] or o.stevilka or o.lega) else 1
            if len(o.vrstice) == 1:
                s = self._v_eno_vrstico(telo, slog, okvir, s)
            dno = okvir.y1
            while True:
                # Prva vrstica prevoda naj sedi na osnovnici prve vrstice izvirnika (0,4 + polovica višine vrstice: pisave MuPDF).
                okvir.y0 = o.vrstice[0].osnovnica - slog["velikost"] * s * (0.4 + 0.5 * self._visina(slog, s))
                okvir.y1 = max(dno, okvir.y0 + 4)
                zgodba = pymupdf.Story(self._sestavi(telo, slog, s), user_css="body{margin:1px}")
                if not zgodba.place(okvir)[0] or s < 0.3:
                    break
                s *= 0.95
            zgodba.draw(platno)
        self.pisar.end_page()

    def _ovire(self, stran, odst):
        """Kar omejuje širjenje okvirjev: črte tabel in slike."""
        ovire = [pymupdf.Rect(i["bbox"]) for i in stran.get_image_info() if abs(pymupdf.Rect(i["bbox"])) < 0.5 * abs(stran.rect)]
        risbe = stran.get_drawings()
        if len(risbe) < 3000:
            for r in risbe:
                for el in r["items"]:
                    if el[0] == "l":
                        ovire.append(pymupdf.Rect(el[1], el[2]).normalize())
                    elif el[0] == "re":
                        q = el[1]
                        if q.width < 3 or q.height < 3:
                            ovire.append(pymupdf.Rect(q))
                        else:           # robovi pravokotnika
                            ovire += [pymupdf.Rect(q.x0, q.y0, q.x0, q.y1), pymupdf.Rect(q.x1, q.y0, q.x1, q.y1),
                                      pymupdf.Rect(q.x0, q.y0, q.x1, q.y0), pymupdf.Rect(q.x0, q.y1, q.x1, q.y1)]
        lega = self._lega(stran)[0]
        return [r * lega for r in ovire]

    def _okvir(self, stran, o, odst, ovire):
        """Okvir odstavka, razširjen v prazen prostor desno in spodaj (slovensko besedilo je daljše)."""
        b, vel, velikost = o.bbox, o.velikost, self._okvir_strani(stran)
        if o.lega:                      # napis ob osi: na sredini istega mesta, prostora ima do sosednjega napisa v isti vrsti
            o.poravnava, o.zamik = "center", 0.0
            rob = min([0.3 * b.width + 2 * vel, b.x0 - 4, (stran.rect * o.lega[0]).x1 - b.x1 - 4]
                      + [max(d.bbox.x0 - b.x1, b.x0 - d.bbox.x1) / 2 for d in odst if d is not o and d.bbox.y0 < b.y1 and d.bbox.y1 > b.y0])
            return pymupdf.Rect(b.x0 - max(rob, 1), b.y0, b.x1 + max(rob, 1), b.y1 + 2 * vel)
        if o.stevilka:                  # sredinsko na istem mestu, da stolpec ostane poravnan, četudi je pisava malo ožja ali širša
            o.poravnava, o.zamik = "center", 0.0
            rob = 0.06 * b.width + 1
            return pymupdf.Rect(b.x0 - rob, b.y0, b.x1 + rob, b.y1 + 2 * vel)
        drugi = [d.bbox for d in odst if d is not o]
        levi_rob = min([d.x0 for d in drugi] + [b.x0])
        self._poravnaj(o, velikost.width / 2, levi_rob)
        prva, spodaj_levo = o.vrstice[0].bbox, min((v.bbox.x0 for v in o.vrstice[1:]), default=b.x1)
        if any(d.x1 <= prva.x0 + 1 and d.x1 > spodaj_levo and d.y0 < prva.y1 - 0.4 * vel and d.y1 > prva.y0 + 0.4 * vel for d in drugi):
            o.poravnava, o.zamik = "left", prva.x0 - spodaj_levo        # (35) Besedilo, ki se v drugi vrstici vrne pod oznako
        besedilni_rob = max([d.x1 for d in drugi if d.x0 <= b.x1] + [b.x1])
        desno, levo = b.x1, b.x0
        if len(o.vrstice) < 3 or o.poravnava == "left":
            if len(o.vrstice) > 1:      # odstavek ne sme čez rob svojega stolpca
                besedilni_rob = max([d.x1 for d in drugi if abs(d.x0 - b.x0) < 2 * vel] + [b.x1])
            else:
                besedilni_rob = max(besedilni_rob, velikost.width - levi_rob)
            meja = min(velikost.width - 15, max(besedilni_rob, b.x1))
            leva_meja = 15
            for d in drugi + ovire:
                if d.y0 < b.y1 - 0.15 * b.height and d.y1 > b.y0 + 0.15 * b.height:
                    if d.x0 >= b.x1 - 1:
                        meja = min(meja, d.x0 - 0.4 * vel)
                    if d.x1 <= b.x0 + 1:
                        leva_meja = max(leva_meja, d.x1 + 0.4 * vel)
            if o.poravnava == "center":
                sirina = min(meja - b.x1, b.x0 - leva_meja)
                if sirina > 0:
                    levo, desno = b.x0 - sirina, b.x1 + sirina
            elif o.poravnava == "right":
                levo = min(b.x0, max(leva_meja, b.x0 - 0.5 * b.width - 30))
            else:
                desno = max(b.x1, meja)
        spodaj = min(velikost.height - 12, b.y1 + (1.2 if len(o.vrstice) > 1 else 2.4) * vel * 1.2)
        for d in drugi + ovire:
            if d.y0 >= b.y1 - 0.35 * vel and d.x0 < desno and d.x1 > levo:
                spodaj = min(spodaj, d.y0 - 0.5)
        return pymupdf.Rect(levo, b.y0, desno + 0.5, max(spodaj, b.y1 + 0.15 * vel))

    @staticmethod
    def _poravnaj(o, sredina, levi_rob):
        v, vel = o.vrstice, o.velikost
        levi, desni = [x.bbox.x0 for x in v], [x.bbox.x1 for x in v]
        razpon = lambda s: max(s) - min(s)
        o.poravnava, o.zamik = "left", 0.0
        if len(v) > 1:
            if razpon(desni[:-1]) < 0.4 * vel and razpon(levi[1:] or levi) < 0.5 * vel and len(v) > 2:
                o.poravnava = "justify"
            elif razpon([a + b for a, b in zip(levi, desni)]) < 0.8 * vel and razpon(levi) > 0.8 * vel:
                o.poravnava = "center"
            elif razpon(desni) < 0.3 * vel and razpon(levi) > vel:
                o.poravnava = "right"
            if o.poravnava in ("left", "justify") and (len(v) > 2 or 0.7 * vel < abs(levi[0] - levi[1]) < 3 * vel):
                o.zamik = levi[0] - min(levi[1:])
            if o.alineja and o.poravnava in ("center", "right"):        # za oznako na levi besedilo ne more biti poravnano drugače
                o.poravnava, o.zamik = "left", max(0.0, levi[0] - min(levi[1:]))
        elif abs((levi[0] + desni[0]) / 2 - sredina) < 3 and levi[0] > levi_rob + vel:
            o.poravnava = "center"

    @staticmethod
    def _druzina(o: Odstavek) -> str:
        """Pisava navadnega (ne tipkanega) besedila v odstavku."""
        vrstica = next((v for v in o.vrstice if v.delez(STALNO) < 0.5), o.vrstice[0])
        if BREZ_SERIFOV.search(vrstica.pisava):
            return "Helvetica"
        if S_SERIFI.search(vrstica.pisava):
            return "Times"
        return "Times" if vrstica.delez(SERIFNO) > 0.5 else "Helvetica"

    def _html(self, o: Odstavek) -> tuple[str, dict]:
        druzina = "monospace" if o.osnova & STALNO else self._druzina(o)
        razmiki = [b.osnovnica - a.osnovnica for a, b in zip(o.vrstice, o.vrstice[1:])]
        visina = min(max(sum(razmiki) / len(razmiki) / o.velikost, 1.0), 1.9) if razmiki else 1.15
        oblika = dict(druzina=druzina, velikost=o.velikost, visina=visina, poravnava=o.poravnava, zamik=o.zamik,
                      barva=f"#{o.barva:06x}", krepko=bool(o.osnova & KREPKO), lezece=bool(o.osnova & LEZECE))
        return self._vsebina(o), oblika

    def _del_prevoda(self, o: Odstavek):
        """Drevo prevoda; pri odstavku čez dva stolpca samo tisti del, ki sodi v ta okvir."""
        drevo = razcleni(popravi(o.segment.besedilo, o.segment.prevod))
        deli = [[]]
        for vozel in drevo:
            if vozel[0] == "x" and not isinstance(vozel, str):
                deli.append([])
            elif not isinstance(vozel, str) and any(not isinstance(k, str) and k[0] == "x" for k in vozel[2]):
                for k in vozel[2]:      # prelom znotraj krepkega ali ležečega dela
                    if not isinstance(k, str) and k[0] == "x":
                        deli.append([])
                    else:
                        deli[-1].append(("g", vozel[1], [k]))
            else:
                deli[-1].append(vozel)
        pricakovano = o.segment.besedilo.count("<x") + 1
        if len(deli) == pricakovano and all(deli):
            return deli[o.del_]
        # Model preloma ni postavil na uporabno mesto: besedilo razdelimo v enakem razmerju kot v izvirniku.
        dolzine = [len(brez_oznak(d)) for d in re.split(r"<x\d+/>", o.segment.besedilo)]
        besede = brez_oznak(o.segment.prevod).split()
        meja = lambda n: round(len(besede) * sum(dolzine[:n]) / (sum(dolzine) or 1))
        return [" ".join(besede[meja(o.del_):meja(o.del_ + 1)])]

    def _vsebina(self, o: Odstavek) -> str:
        def v_html(vozli):
            izhod = []
            for z in vozli:
                if isinstance(z, str):
                    izhod.append(html.escape(z))
                elif z[0] == "g":
                    noter, slog = v_html(z[2]), o.slogi.get(z[1], 0)
                    krepko = "bold" if slog & KREPKO else "normal"
                    lezece = "italic" if slog & LEZECE else "normal"
                    pisava = ""
                    if slog & STALNO and not o.osnova & STALNO:
                        pisava = ";font-family:monospace;font-size:92%"
                    elif o.osnova & STALNO and not slog & STALNO:
                        pisava = f";font-family:{self._druzina(o)}"
                    noter = f'<span style="font-weight:{krepko};font-style:{lezece}{pisava}">{noter}</span>'
                    if slog & NADPISANO:
                        noter = f"<sup>{noter}</sup>"
                    if slog & PODPISANO:
                        noter = f"<sub>{noter}</sub>"
                    izhod.append(noter)
            return "".join(izhod)
        return v_html(self._del_prevoda(o)).strip()

    @staticmethod
    def _visina(f, skala):
        return max(1.0, f["visina"] * (1 - (1 - skala) * 0.6))

    @staticmethod
    def _sestavi(telo, f, skala):
        # Pri visečem zamiku (seznam literature) se odmaknejo vse vrstice razen prve.
        return (f'<div style="margin:0 0 0 {max(0, -f["zamik"]):.1f}pt;padding:0;font-family:{f["druzina"]};font-size:{f["velikost"] * skala:.2f}pt;'
                f'line-height:{Pdf._visina(f, skala):.3f};text-align:{f["poravnava"]};color:{f["barva"]};'
                f'text-indent:{f["zamik"]:.1f}pt;font-weight:{"bold" if f["krepko"] else "normal"};'
                f'font-style:{"italic" if f["lezece"] else "normal"}">{telo}</div>')

    def _v_eno_vrstico(self, telo, slog, okvir, najvec) -> float:
        """Napis, ki je bil v izvirniku v eni vrstici, raje malo pomanjšamo, kot da se prelomi čez sosednje besedilo."""
        for skala in (1, 0.97, 0.94, 0.91, 0.88, 0.85, 0.82, 0.79, 0.76, 0.73, 0.7):
            if skala > najvec:
                continue
            visina = 1.6 * slog["velikost"] * skala * self._visina(slog, skala)
            vec, _ = pymupdf.Story(self._sestavi(telo, slog, skala), user_css="body{margin:0}").place(pymupdf.Rect(0, 0, okvir.width, visina))
            if not vec:
                return skala
        return najvec

    def _skala(self, telo, slog, okvir) -> float:
        """Največja velikost pisave (delež izvirne), pri kateri prevod še sodi v okvir."""
        for skala in (1, 0.97, 0.94, 0.91, 0.88, 0.85):
            zgodba = pymupdf.Story(self._sestavi(telo, slog, skala), user_css="body{margin:0}")
            vec, _ = zgodba.place(pymupdf.Rect(0, 0, okvir.width, okvir.height))
            if not vec:
                return skala
        return 0.82
