# Prevajalnik strokovnih besedil

Program za računalnik (Windows in Mac), ki strokovna besedila prevaja iz angleščine v slovenščino. Prevod dobiš v enaki obliki, kot jo ima izvirnik: slike, tabele, opombe, enačbe in slogi ostanejo na svojem mestu.

| Datoteka | Prevod |
|---|---|
| Word (.docx) | Word. Prevedejo se tudi opombe, glave, noge, besedilna polja in napisi na grafikonih. |
| PowerPoint (.pptx) | PowerPoint. Prevedejo se tudi opombe govorca. Če je prevod daljši, se pisava malo zmanjša. |
| PDF | PDF z enako postavitvijo ali Word za urejanje (izbereš v programu). |
| PDF, skeniran | Word. Besedilo se prebere s slike; fotografije in grafi s teh strani se ne prenesejo. |
| Knjiga EPUB | EPUB, skupaj s kazalom. Knjig z zaščito DRM ni mogoče prevesti. |
| TXT | TXT |

Starejše datoteke .doc in .ppt najprej odpri v Wordu ali PowerPointu in jih shrani kot .docx ali .pptx. Knjige .mobi in .azw3 pretvori v EPUB s programom Calibre.

## Namestitev

1. Na GitHubu odpri zavihek **Actions**, izberi **Prevajalnik** in zadnji zeleni zagon. Na dnu strani pod **Artifacts** prenesi `Prevajalnik-Windows` ali `Prevajalnik-Mac` (za računalnike Mac s čipom Apple). Za prenos moraš biti prijavljen v GitHub. Paket je na voljo 90 dni; novega narediš z gumbom **Run workflow**.
2. Razširi preneseni zip in zaženi program.
   - **Windows** ob prvem zagonu opozori, da programa ne pozna, ker ni plačljivo podpisan. Klikni **Več informacij** in **Vseeno zaženi**.
   - **Mac:** program povleci med aplikacije in ga odpri. Ko ga sistem zavrne, pojdi v **Sistemske nastavitve → Zasebnost in varnost** in klikni **Vseeno odpri**.
3. Na prvi strani programa prilepi ključ za Claude API. Ustvariš ga na [platform.claude.com](https://platform.claude.com/settings/keys), kjer naložiš tudi dobroimetje. Naročnina na aplikacijo Claude tega ne vključuje.

## Uporaba

Program ima štiri zavihke.

**Dokumenti**

1. Datoteke povleci v okno, izberi področje in klikni **Prevedi**. Pred tem vidiš oceno stroška.
2. Prevod se shrani ob izvirnik z dodatkom »(slovensko)«. Izvirnik ostane nespremenjen.
3. **Preglej in popravi** odpre okno z izvirnikom in prevodom drug ob drugem. Odstavki, pri katerih se ne ujemajo številke, prevod morda ni v slovenščini ali je precej krajši od izvirnika, so zbrani pod **Za preverjanje**. Besedilo popraviš kar v oknu, odstavek lahko pustiš prevesti drugače (npr. »krajše povedi«) ali zamenjaš izraz v celem dokumentu. Z **Vpiši popravke v dokument** se popravki zapišejo v prevedeno datoteko.

Prevedeni dokumenti ostanejo na seznamu tudi po zaprtju programa. Če pred prevodom želiš potrditi strokovne izraze, obkljukaj **Pred prevodom mi pokaži strokovne izraze**.

**Besedilo:** prevod krajšega besedila, ki ga prilepiš, na primer povzetka ali vprašanja iz vprašalnika.

**Izrazi:** vgrajeni izrazi za psihologijo in tvoj slovarček. Če izraz v tabeli popraviš, se shrani v tvoj slovarček in ima od takrat prednost. Seznam lahko uvoziš iz Excela (shranjen kot CSV).

**Nastavitve:** ključ, model, dodatna navodila za prevod, mapa za prevode.

Če se prevajanje prekine, klikni Prevedi še enkrat. Že prevedeni odstavki so shranjeni in se ne plačajo znova.

## Od kod prevodi in izrazi

Prevaja Claude. Program ne išče po spletu in ne uporablja podatkovnih zbirk prevodov. Da so prevodi primerni za psihologijo, mu z vsakim besedilom pošlje še:

- **tvoj slovarček**, ki ima vedno prednost;
- **vgrajene izraze** ([psihologija.csv](prevajalnik/podatki/psihologija.csv)), ki se pojavijo v besedilu. Pri izrazih s stolpcem `vir` je naveden slovenski članek ali zaključno delo, ki izraz uporablja. Drugi so sestavljeni po splošnem znanju in niso preverjeni v viru;
- **pravila zapisa**: navedbe v slovenski obliki (Smith in Jones, 2019; Smith idr., 2019), decimalna vejica, nespremenjeni statistični simboli, izvirno ime vprašalnika v oklepaju.

Seznam literature ostane v izvirniku. Prevedeno ime ali postavka vprašalnika ni uradna slovenska priredba, zato pred uporabo preveri, ali ta obstaja.

Strojni prevod pred objavo ali strokovno rabo vedno preglej, posebej številke, diagnoze in odmerke.

## Strošek in zasebnost

- Plačaš porabo pri Claudu. Groba ocena za knjigo s 300 stranmi je od 5 do 12 dolarjev z modelom Opus 5.6 in približno pol manj s Sonnet 5.6. Program po prvih prevodih ceno ocenjuje po dejanski porabi.
- Besedilo dokumentov se pošlje podjetju Anthropic. Opus 5.6 zahteva 30-dnevno hrambo zahtev. Iz kliničnih poročil in zapisov pogovorov pred prevodom odstrani podatke, po katerih bi se dalo osebo prepoznati.
- Ključ je v Upravitelju poverilnic (Windows) oziroma Verigi ključev (Mac). Slovarček, popravki in prevedeni odstavki so samo na tvojem računalniku.

## Za razvoj

```bash
cd prevajalnik
pip install -r requirements-razvoj.txt
python zagon.py                 # zagon iz izvorne kode
python -m pytest testi          # preizkusi, brez interneta in stroškov
python zagon.py --samotest      # celoten potek brez interneta, s štirimi kratkimi datotekami in vnaprej pripravljenim prevodom
python sestavi.py               # samostojen program v mapi dist/
```

Brez ključa v nastavitvah program uporabi prijavo iz okolja: `ant auth login` ali `ANTHROPIC_API_KEY` ([navodila za ant](https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)).

- `prevajalnik/segment.py`: odstavek kot besedilo z oznakami `<g1>…</g1>` (oblika) in `<x1/>` (slika, opomba, enačba) ter njihovo preverjanje
- `prevajalnik/formati/`: branje in zapisovanje datotek
- `prevajalnik/prevod.py`: potek prevajanja, svežnji in spomin
- `prevajalnik/delo.py`: shranjen prevod, popravki in vpis v datoteko
- `prevajalnik/stroka.py`, `prevajalnik/podatki/`: področja, pravila in vgrajeni izrazi
- `prevajalnik/claude.py`: navodila za model, klici in napake; tu so tudi cene modelov
- `prevajalnik/gui.py`, `okno_pregled.py`, `gradniki.py`, `delavci.py`: glavno okno, okno za pregled, videz in delo v ozadju

PDF bere in zapisuje [PyMuPDF](https://pymupdf.readthedocs.io) (licenca AGPL 3.0). Če bi program delil naprej, mora biti zraven tudi izvorna koda.
