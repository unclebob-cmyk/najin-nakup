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
3. V programu odpri **Nastavitve** in prilepi ključ za Claude API. Ustvariš ga na [platform.claude.com](https://platform.claude.com/settings/keys), kjer naložiš tudi dobroimetje. Naročnina na aplikacijo Claude tega ne vključuje.

## Uporaba

1. Datoteke povleci v okno. Pokaže se ocena stroška.
2. Klikni **Prevedi**. Program najprej poišče strokovne izraze in predlaga slovenske ustreznice. Popravi jih, ker se bodo tako uporabljali v celem dokumentu. Izraze, ki jih želiš vedno prevajati enako, shrani v **Slovarček**.
3. Prevod se shrani ob izvirnik z dodatkom »(slovensko)«. Izvirnik ostane nespremenjen.
4. **Primerjaj z izvirnikom** odpre stran z angleškim in slovenskim besedilom drug ob drugem. Označeni so odstavki, ki jih je treba preveriti: kjer se ne ujemajo številke, kjer prevod morda ni v slovenščini ali je precej krajši od izvirnika. Tak odstavek program najprej sam prevede še enkrat.
5. Če pozneje popraviš slovarček ali navodila, klikni **Prevedi znova**. Plačaš samo odstavke, ki jih sprememba zadeva.

Strojni prevod pred objavo ali strokovno rabo vedno preglej, posebej odmerke, številke in pravne izraze.

Če se prevajanje prekine, klikni Prevedi še enkrat. Že prevedeni odstavki so shranjeni in se ne plačajo znova.

## Strošek in zasebnost

- Plačaš porabo pri Claudu. Groba ocena za knjigo s 300 stranmi je od 5 do 12 dolarjev z modelom Opus 5.6 in približno pol manj s Sonnet 5.6. Program po prvih prevodih ceno ocenjuje po dejanski porabi.
- Besedilo dokumentov se pošlje podjetju Anthropic. Opus 5.6 zahteva 30-dnevno hrambo zahtev. Pri zaupnih dokumentih preveri, ali jih smeš poslati.
- Ključ je v Upravitelju poverilnic (Windows) oziroma Verigi ključev (Mac). Slovarček in spomin prevodov sta samo na tvojem računalniku.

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
- `prevajalnik/prevod.py`: potek prevajanja, svežnji, spomin, primerjava z izvirnikom
- `prevajalnik/claude.py`: navodila za model, klici in napake; tu so tudi cene modelov
- `prevajalnik/gui.py`: okno programa

PDF bere in zapisuje [PyMuPDF](https://pymupdf.readthedocs.io) (licenca AGPL 3.0). Če bi program delil naprej, mora biti zraven tudi izvorna koda.
