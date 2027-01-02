# Prevajalnik strokovnih besedil

Program za Windows, ki strokovna besedila prevaja iz angleščine v slovenščino. Prevod dobiš v enaki obliki, kot jo ima izvirnik: slike, tabele, opombe, enačbe in slogi ostanejo na svojem mestu.

| Datoteka | Prevod |
|---|---|
| Word (.docx) | Word. Prevedejo se tudi opombe, glave, noge, besedilna polja in napisi na grafikonih. |
| PowerPoint (.pptx) | PowerPoint. Prevedejo se tudi opombe govorca. Če je prevod daljši, se pisava malo zmanjša. |
| PDF | PDF z enako postavitvijo ali Word za urejanje (izbereš v programu). |
| PDF, skeniran | Word. Besedilo se prebere s slike; fotografije in grafi s teh strani se ne prenesejo. |
| Knjiga EPUB | EPUB, skupaj s kazalom. Knjig z zaščito DRM ni mogoče prevesti. |
| TXT | TXT |

Številke v tabelah dobijo slovenski zapis (18.42 → 18,42; 1,204 → 1.204). To naredi program sam, zato ne šteje v porabo. Oštevilčenje (1.1, 1.2), datumi, številke na slikah in ob oseh grafov ostanejo, kakršni so.

Starejše datoteke .doc in .ppt najprej odpri v Wordu ali PowerPointu in jih shrani kot .docx ali .pptx. Knjige .mobi in .azw3 pretvori v EPUB s programom Calibre.

## Namestitev

1. Na GitHubu odpri zavihek **Actions**, izberi **Prevajalnik** in zadnji zeleni zagon. Na dnu strani pod **Artifacts** prenesi `Prevajalnik-Windows`. Za prenos moraš biti prijavljen v GitHub. Paket je na voljo 90 dni; novega narediš z gumbom **Run workflow**.
2. Razširi preneseni zip in zaženi `Prevajalnik.exe`. Ob prvem zagonu Windows opozori, da programa ne pozna, ker ni plačljivo podpisan. Klikni **Več informacij** in **Vseeno zaženi**.
3. Na prvi strani programa izberi, kako ga povežeš s Claudom:

| | Z naročnino, brez doplačila | S ključem, plačilo po porabi |
|---|---|---|
| Kaj potrebuješ | naročnino Pro, Max, Ultra ali Team | račun na [platform.claude.com](https://platform.claude.com/settings/keys) z dobroimetjem |
| Kako povežeš | Klikni **Kopiraj in odpri**, v oknu PowerShell pritisni Ctrl + V in Enter. Ukaz namesti Claude Code in odpre prijavo v brskalniku. Ko se vrneš v program, povezavo preveri sam. | V program prilepi ključ. |
| Omejitev | Šteje se v isto omejitev kot pogovori s Claudom. Ko jo dosežeš, program pove, kdaj lahko nadaljuješ. | Kolikor je dobroimetja. |

Brezplačni račun Claude ne zadošča. Naročniki Max, Ultra in Team lahko vsak mesec prevzamejo tudi [brezplačno dobroimetje za ključ](https://support.claude.com/en/articles/17154008-monthly-api-credits-for-max-ultra-and-team-plans).

## Uporaba

Ob levem robu izbiraš med štirimi stranmi, pod njimi pa vidiš, ali je program povezan s Claudom.

**Dokumenti**

1. Datoteke ali celo mapo povleci kamor koli v okno, izberi področje in klikni **Prevedi**. Če plačuješ po porabi, pred tem vidiš oceno stroška. Okno lahko med prevajanjem pomanjšaš; ko je prevod končan, te Windows obvesti. Računalnik med prevajanjem ne zaspi sam, pokrova prenosnika pa ne zapiraj. Pri celi mapi program preskoči prevode, ki jih je sam naredil. Če besedilo ni angleško, te na to opozori, preden porabi naročnino.
2. Prevod se shrani ob izvirnik z dodatkom »(slovensko)«. Izvirnik ostane nespremenjen. Zelo dolgo ime datoteke se skrajša, ker ga Windows sicer ne bi sprejel.
3. **Odpri** odpre prevedeno datoteko, **Preglej** pa okno s seznamom odstavkov ter izvirnikom in prevodom drug ob drugem. Odstavki, ki jih je program označil (glej [Kako program preverja prevod](#kako-program-preverja-prevod)), so zbrani pod **Za preverjanje**. Opomba je nad besedilom, mesta, ki jih omenja, so obarvana. Z **V redu, naslednji** potrdiš odstavek, s **Potrdi vse** pod seznamom pa vse označene hkrati; če prej nekaj poiščeš, potrdi samo najdene. Prevod popraviš kar v oknu, odstavek lahko pustiš prevesti drugače (npr. »krajše povedi«) ali zamenjaš izraz v celem dokumentu.
4. Če ti beseda ali besedna zveza v prevodu ni všeč, jo izberi in klikni **Druge možnosti** (ali pritisni Ctrl + D). Claude predlaga nekaj drugih prevodov s kratko razlago. Ko enega izbereš, se prilagodi cela poved, druge povedi pa ostanejo, kakršne so. Z **Vedno tako** izbiro shraniš v slovarček.
5. Z **Vpiši popravke v dokument** se popravki zapišejo v prevedeno datoteko.

V oknu za pregled so pod gumbom s tremi pikami še:

- **Shrani za pregled v Wordu** in **Uvozi popravke iz Worda**: dobiš Wordovo tabelo z izvirnikom in prevodom, ki jo popraviš ali pošlješ v lekturo. Popravki se vrnejo v program, tudi če so narejeni s sledenjem spremembam, Wordovi komentarji pa postanejo opombe pod **Za preverjanje**. Isto datoteko lahko popravljaš naprej in jo uvoziš še enkrat. Če jo pregleda več ljudi, uvozi vsako kopijo posebej: popravki iz prve ostanejo, program pa pove, koliko odstavkov je spremenjenih v obeh. Odstavkov, ki so bili medtem spremenjeni v programu, uvoz ne prepiše.
- **Shrani PDF z obema jezikoma** (pri PDF): izvirna in prevedena stran sta druga ob drugi.
- **Išči v vseh prevodih**: kako je bil izraz preveden v drugih dokumentih.

Zadnji popravek, potrditev ali nov prevod odstavka v oknu za pregled lahko razveljaviš, prav tako odstranitev dokumenta s seznama in izbris izraza.

Prevedeni dokumenti ostanejo na seznamu tudi po zaprtju programa; ko jih je več, lahko iščeš po imenu. Če pred prevodom želiš potrditi strokovne izraze, vklopi **Prej mi pokaži izraze**.

Bližnjice: Ctrl + 1 do 4 menja strani, Ctrl + F išče, Ctrl + Shift + F išče po vseh prevodih, Ctrl + D pokaže druge možnosti, Ctrl + Enter prevede krajše besedilo ali potrdi odstavek, Alt + ↑ in ↓ menja odstavke.

**Krajše besedilo:** prevod krajšega besedila, ki ga prilepiš, na primer povzetka ali vprašanja iz vprašalnika. Tudi tu lahko izbereš besedo in pogledaš druge možnosti. Zadnjih 100 besedil je shranjenih, zadnjih 15 pa je pod gumbom **Zgodovina**. Če vklopiš **Prevedi tudi z dvojnim Ctrl + C v drugih programih**, v brskalniku, Wordu ali pregledovalniku PDF izbereš besedilo in dvakrat zapored pritisneš C, ko držiš Ctrl; program se pokaže in besedilo prevede. Biti mora odprt, lahko je pomanjšan. Besedilo, daljše od približno 7 strani, samo prilepi, da po pomoti ne porabi naročnine; za prevod klikni **Prevedi**.

**Strokovni izrazi:** vgrajeni izrazi za psihologijo in tvoj slovarček. Če izraz v tabeli popraviš, se shrani v tvoj slovarček in ima od takrat prednost. Seznam lahko uvoziš iz Excela (shranjen kot CSV ali Besedilo Unicode). **Išči v prevodih** pokaže, kako je bil izraz preveden v vseh dosedanjih dokumentih in krajših besedilih; slovensko besedo najde v vseh sklonih. Klik na ime dokumenta odpre odstavek v oknu za pregled.

**Nastavitve:** povezava s Claudom, model, dodatna navodila za prevod, mapa za prevode, svetel ali temen videz ter velikost besedila in gumbov.

Če se prevajanje prekine, klikni **Prevedi** še enkrat. Že prevedeni odstavki so shranjeni in se ne prevajajo znova.

Program je odprt samo enkrat: če ga zaženeš še enkrat, se pokaže okno, ki je že odprto. Če se shramba prevodov poškoduje, na primer ob izpadu elektrike, program iz nje reši, kar se da, in te o tem obvesti.

## Od kod prevodi in izrazi

Prevaja Claude. Program ne išče po spletu in ne uporablja podatkovnih zbirk prevodov. Da so prevodi primerni za psihologijo, mu z vsakim besedilom pošlje še:

- **tvoj slovarček**, ki ima vedno prednost;
- **vgrajene izraze** ([psihologija.csv](prevajalnik/podatki/psihologija.csv)), ki se pojavijo v besedilu. Pri 287 od 326 izrazov je v stolpcu `vir` navedeno zaključno delo iz repozitorija Univerze v Mariboru ali Ljubljani oziroma klasifikacija MKB-10-AM, ki izraz uporablja. Preverjeno je po naslovih, ključnih besedah in povzetkih. Preostalih 39 je sestavljenih po splošnem znanju in niso preverjeni v viru. V stolpcu `tudi` so druge oblike, ki so v rabi; program jih ne označi kot napako;
- **kratek povzetek celega dokumenta**, ki ga Claude naredi pred prevodom daljšega besedila. Ker se dokument prevaja po delih, tako tudi v osmem poglavju ve, o čem je govorilo prvo;
- **pravila zapisa**: navedbe v slovenski obliki (Smith in Jones, 2019; Smith idr., 2019), decimalna vejica, nespremenjeni statistični simboli, izvirno ime vprašalnika v oklepaju.

Seznam literature ostane v izvirniku. Prevedeno ime ali postavka vprašalnika ni uradna slovenska priredba, zato pred uporabo preveri, ali ta obstaja.

## Kako program preverja prevod

**Sam, brez dodatnih stroškov:** ali so v prevodu vse številke, ali je besedilo v slovenščini in ni sumljivo kratko, ali so ostale slike in opombe ter ali so uporabljeni izrazi iz slovarčka in z vgrajenega seznama (v katerem koli sklonu). Označi tudi obrnjen znak < ali >, decimalno piko namesto vejice, avtorja, ki je izpadel iz navedbe vira, podvojeno besedo in nezaprt oklepaj. Če je vgrajen izraz preveden drugače, je opomba samo pri prvem takem odstavku in pove, v koliko odstavkih je še; klik na **Drugačen izraz** ga zamenja v celem dokumentu. Izraz iz tvojega slovarčka program preveri v vsakem odstavku.

**Drugi pregled pomena:** Claude v ločenem klicu prevod primerja z izvirnikom in označi spremenjen pomen, izpuščeno zanikanje, obrnjeno smer povezave, izpuščen ali dodan podatek, preveč gotovo trditev in dvomljiv izraz. K opombi napiše razlago in predlog; z **Popravi po opombi** odstavek prevede znova. Besedila ne spreminja sam. Pregled izklopiš pred prevodom (**Po prevodu preveri pomen**), za starejši prevod pa ga zaženeš v oknu za pregled: klikni gumb s tremi pikami in **Preveri pomen celega prevoda**.

Odstavek brez oznake ni nujno pravilen: tudi drugi pregled dela isti model in lahko kaj spregleda. Skeniranih strani in ročno popravljenih odstavkov ne zajema.

Strojni prevod pred objavo ali strokovno rabo vedno preglej, posebej številke, diagnoze in odmerke.

## Strošek in zasebnost

- **Z naročnino** ni doplačila. Program zažene Claude Code s tvojo prijavo, ki je sam ne vidi, in ne uporabi nobenega ključa. Če imaš pri Claudu vklopljeno plačljivo dodatno porabo (Settings → Usage → Usage credits) in bi začel zaračunavati, se program ustavi, zaračuna pa se lahko kos besedila, ki se takrat že prevaja. Da se to ne more zgoditi, jo izklopi. Ta način je namenjen osebni rabi, zato naj se vsak prijavi s svojim računom.
- **S ključem** plačaš porabo. Groba ocena za knjigo s 300 stranmi je z drugim pregledom od 7 do 16 dolarjev, brez njega pa od 5 do 11 dolarjev z modelom Opus 5.6 in približno pol manj s Sonnet 5.6. Program po prvih prevodih ceno ocenjuje po dejanski porabi.
- Besedilo dokumentov se pošlje podjetju Anthropic. Opus 5.6 zahteva 30-dnevno hrambo zahtev. Iz kliničnih poročil in zapisov pogovorov pred prevodom odstrani podatke, po katerih bi se dalo osebo prepoznati. Pri osebni naročnini (Pro, Max, Ultra) v [nastavitvah zasebnosti](https://claude.ai/settings/data-privacy-controls) preveri, da je uporaba podatkov za izboljševanje modelov izklopljena.
- Ključ je v Upravitelju poverilnic sistema Windows. Slovarček, popravki, zgodovina krajših besedil in prevedeni odstavki so samo na tvojem računalniku. Zgodovino izbrišeš v nastavitvah.
- Dvojni Ctrl + C je na začetku izklopljen. Ko ga vklopiš, program ne spremlja tipkanja: šele ko kateri program nekaj kopira, slabo sekundo pogleda, ali je C pritisnjen še enkrat. Besedilo prebere in pošlje v prevod samo takrat.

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
- `prevajalnik/preverjanje.py`: ali so v prevodu uporabljeni dogovorjeni izrazi in ali je zapis številk, znakov in virov pravilen
- `prevajalnik/sistem.py`: samo en odprt program, med prevajanjem brez spanja računalnika
- `prevajalnik/iskanje.py`: iskanje po vseh prevodih
- `prevajalnik/pregled_word.py`: tabela za pregled v Wordu in uvoz popravkov
- `prevajalnik/odlozisce.py`: dvojni Ctrl + C
- `prevajalnik/delo.py`: shranjen prevod, popravki in vpis v datoteko
- `prevajalnik/stroka.py`, `prevajalnik/podatki/`: področja, pravila in vgrajeni izrazi
- `prevajalnik/claude.py`: navodila za model, klici in napake; tu so tudi cene modelov
- `prevajalnik/gui.py`, `okno_pregled.py`, `okno_moznosti.py`, `okno_iskanje.py`, `gradniki.py`, `delavci.py`: glavno okno, okno za pregled, druge možnosti, iskanje, videz in delo v ozadju

PDF bere in zapisuje [PyMuPDF](https://pymupdf.readthedocs.io) (licenca AGPL 3.0). Če bi program delil naprej, mora biti zraven tudi izvorna koda.
