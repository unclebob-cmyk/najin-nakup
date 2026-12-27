/* Ob vsaki spremembi datotek povečaj številko, da telefona dobita novo različico. */
const V='nakup-17',F=['./','index.html','style.css','app.js','recipes.js','slike.js','slike.svg','config.js','manifest.webmanifest','icons/192.png','icons/180.png',
'lib/firebase-app-compat.js','lib/firebase-auth-compat.js','lib/firebase-firestore-compat.js','lib/JsBarcode.all.min.js','lib/qrcode.js','lib/bwip-js-min.js','lib/zxing.min.js','lib/ai.js',
'fonts/figtree-latin-400-normal.woff2','fonts/figtree-latin-ext-400-normal.woff2','fonts/figtree-latin-600-normal.woff2','fonts/figtree-latin-ext-600-normal.woff2','fonts/gabarito-latin-700-normal.woff2','fonts/gabarito-latin-ext-700-normal.woff2'];
addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(F.map(f=>new Request(f,{cache:'reload'})))).then(()=>skipWaiting())));
addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('nakup-')&&x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
addEventListener('fetch',e=>{const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  e.respondWith(caches.open(V).then(c=>c.match(e.request.mode==='navigate'?'index.html':e.request,{ignoreSearch:true})).then(r=>r||fetch(e.request)))});
