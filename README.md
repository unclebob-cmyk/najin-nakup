# Najin nakup
Skupni nakupovalni seznam in kartice zvestobe. Spletna aplikacija za namestitev na iPhone in Android.

- `config.js`: podatki projekta Firebase (niso skrivni)
- `firestore.rules`: pravila, ki jih prilepiš v Firestore, zavihek Rules
- `src/ai.js`: vir za `lib/ai.js` (recepti in branje katalogov z umetno inteligenco prek Firebase AI Logic)
- `lib/pdf*.mjs`: pdf.js 4.10.38 (Apache 2.0), nariše strani kataloga; naloži se šele ob dodajanju kataloga
- `recipes.js`: vgrajeni recepti
- `sw.js`: ob vsaki spremembi datotek povečaj številko (tudi v `index.html` pri `ver`) `nakup-10`

Gostuje na poljubnem naslovu HTTPS, na primer GitHub Pages. Kode seznama ne shranjuj v repozitorij.
