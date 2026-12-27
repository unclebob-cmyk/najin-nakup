# Najin nakup
Skupni nakupovalni seznam in kartice zvestobe. Spletna aplikacija za namestitev na iPhone in Android.

- `config.js`: podatki projekta Firebase (niso skrivni)
- `firestore.rules`: pravila, ki jih prilepiš v Firestore, zavihek Rules
- `src/ai.js`: vir za `lib/ai.js` (recepti in branje katalogov z umetno inteligenco prek Firebase AI Logic)
- `lib/pdf*.mjs`: pdf.js 4.10.38 (Apache 2.0), nariše strani kataloga; naloži se šele ob dodajanju kataloga
- `recipes.js`: vgrajeni recepti
- `slike.svg`, `slike.js`: sličice izdelkov in besede, po katerih se izberejo. Večina je iz zbirke [Fluent Emoji](https://github.com/microsoft/fluentui-emoji), © Microsoft, licenca MIT.
- `sw.js`: ob vsaki spremembi datotek povečaj številko (tudi v `index.html` pri `ver`) `nakup-21`

Gostuje na poljubnem naslovu HTTPS, na primer GitHub Pages. Kode seznama ne shranjuj v repozitorij.

## Samodejne cene

`.github/workflows/cene.yml` čez dan približno na dve uri zažene `cene/osvezi.mjs`. Ta za stvari z zasebnega seznama poišče redne in akcijske cene v spletni trgovini Spar ter tedenske akcije na spletnih straneh Lidl in Eurospin in jih zapiše nazaj v isti zasebni seznam (`meta/prices-…`). Cene so samo za osebno rabo in se ne objavljajo v tem repozitoriju.

- V Settings → Secrets and variables → Actions mora biti skrivnost `HOME_CODE` s kodo seznama. Kode nikoli ne zapiši v datoteke.
- Neobvezna skrivnost `HOME_CODE_2` vsebuje kode seznamov drugih parov, ločene z vejico (največ 5). Tem se Spar, Lidl in Eurospin osvežujejo samo po urniku, brez ključev in brez Hoferja.
- `cene/pravila.mjs`: kaj pomenijo vsakdanja imena (oddelek, izključene besede). Sem dodaj izjeme, če je izbran napačen izdelek.
- GitHub urnik po 60 dneh brez sprememb v repozitoriju ustavi. Znova ga vklopiš v zavihku Actions → Cene → Enable workflow.
- Gumb »Poišči cene« v aplikaciji zažene isto opravilo prek GitHub API. Ključa (`gh`, `cl`) sta v zasebnem seznamu (`meta/zagon`), nikoli v repozitoriju.
- Hofer samodejno branje zavrača, Nakupko pa ne dovoli klicev iz drugih spletnih aplikacij. Zato opravilo ob kliku sproži opravilo v Claudu, ki prek uradne povezave Nakupko poišče manjkajoče cene in jih s `cene/nabiralnik.mjs` zapiše v ločen nabiralnik. Enako dopolni Lidl in Eurospin, ki na svojih straneh objavljata predvsem akcije. Nakupko cene osveži enkrat na noč, zato je prvi klik po 3. uri UTC novo iskanje, poznejši isti dan pa ne. V nabiralniku so samo imena stvari in cene. Datotek s cenami ne shranjuj v repozitorij.
