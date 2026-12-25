# Najin nakup
Skupni nakupovalni seznam in kartice zvestobe. Spletna aplikacija za namestitev na iPhone in Android.

- `config.js`: podatki projekta Firebase (niso skrivni)
- `firestore.rules`: pravila, ki jih prilepiš v Firestore, zavihek Rules
- `src/ai.js`: vir za `lib/ai.js` (recepti in branje katalogov z umetno inteligenco prek Firebase AI Logic)
- `lib/pdf*.mjs`: pdf.js 4.10.38 (Apache 2.0), nariše strani kataloga; naloži se šele ob dodajanju kataloga
- `recipes.js`: vgrajeni recepti
- `sw.js`: ob vsaki spremembi datotek povečaj številko (tudi v `index.html` pri `ver`) `nakup-13`

Gostuje na poljubnem naslovu HTTPS, na primer GitHub Pages. Kode seznama ne shranjuj v repozitorij.

## Samodejne cene

`.github/workflows/cene.yml` čez dan približno na dve uri zažene `cene/osvezi.mjs`. Ta za stvari z zasebnega seznama poišče redne in akcijske cene v spletni trgovini Spar ter tedenske akcije na spletnih straneh Lidl in Eurospin in jih zapiše nazaj v isti zasebni seznam (`meta/prices-…`). Cene so samo za osebno rabo in se ne objavljajo v tem repozitoriju.

- V Settings → Secrets and variables → Actions mora biti skrivnost `HOME_CODE` s kodo seznama. Kode nikoli ne zapiši v datoteke.
- `cene/pravila.mjs`: kaj pomenijo vsakdanja imena (oddelek, izključene besede). Sem dodaj izjeme, če je izbran napačen izdelek.
- GitHub urnik po 60 dneh brez sprememb v repozitoriju ustavi. Znova ga vklopiš v zavihku Actions → Cene → Enable workflow.
- Hofer samodejno branje zavrača. Zanj sta na voljo dodajanje kataloga v zavihku Trgovine in nabiralnik: `cene/nabiralnik.mjs` na zahtevo zapiše cene v ločen zasebni prostor s kodo v skrivnosti `HOFER_CODE`, naslednji zagon pa jih prenese v seznam. V nabiralniku so samo imena stvari in cene. Datotek s cenami ne shranjuj v repozitorij.
