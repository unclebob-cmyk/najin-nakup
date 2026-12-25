/* Zapiše cene za stvari z zasebnega seznama nazaj v isti zasebni seznam. Dnevnik na GitHubu je javen, zato vanj ne pišemo imen stvari ali kode. */
import fs from 'node:fs';
import {TRGOVINE,query,match} from './trgovine.mjs';
const test=process.argv.includes('--preizkus'),code=(process.env.HOME_CODE||'').split('#').pop().toUpperCase().replace(/[^A-Z0-9]/g,'');
const wait=ms=>new Promise(r=>setTimeout(r,ms));
if(test){let bad=0;for(const [s,f] of Object.entries(TRGOVINE))try{const L=await f('mleko'),m=match('mleko',L);console.log(s,'izdelkov',L.length,'zadetkov',m.h.length);if(!L.length)bad=1}catch(e){console.log(s,'napaka',e.message);bad=1}process.exit(bad)}
if(!/^[A-HJ-NP-Z2-9]{16}$/.test(code)){console.log('::notice::Skrivnost HOME_CODE še ni nastavljena ali ni pravilna, zato cen ne osvežujem.');process.exit(0)}

globalThis.window={};(0,eval)(fs.readFileSync(new URL('../config.js',import.meta.url),'utf8'));
const cfg=window.FIREBASE_CONFIG,E=process.env.EMULATOR,AUTH=(E?'http://localhost:9099/':'https://')+'identitytoolkit.googleapis.com/v1/accounts:',DB=(E?'http://localhost:8080':'https://firestore.googleapis.com')+`/v1/projects/${E||cfg.projectId}/databases/(default)/documents/homes/${code}/`;
const call=async(u,o={})=>{const r=await fetch(u,{...o,headers:{'content-type':'application/json',...o.headers},signal:AbortSignal.timeout(20000)});if(!r.ok&&r.status!==404)throw Error('Firebase HTTP '+r.status);return r.status===404?null:r.json()};
const {idToken}=await call(AUTH+'signUp?key='+cfg.apiKey,{method:'POST',body:'{"returnSecureToken":true}'}),H={authorization:'Bearer '+idToken};
const val=v=>v==null?null:'stringValue'in v?v.stringValue:'integerValue'in v?+v.integerValue:'doubleValue'in v?v.doubleValue:'booleanValue'in v?v.booleanValue:null;
const list=async k=>{const out=[];let t='';do{const r=await call(DB+k+'?pageSize=300'+(t&&'&pageToken='+t),{headers:H});out.push(...(r?.documents||[]).map(d=>Object.fromEntries(Object.entries(d.fields||{}).map(([a,v])=>[a,val(v)]))));t=r?.nextPageToken||''}while(t);return out};
/* Enak ključ kot v app.js. */
const key=n=>String(n).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').trim().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80)||'x';
const HOUR=36e5,now=Date.now(),MAX=60;
let failed=0;
try{
  if(!await call(DB+'meta/info',{headers:H}))throw Error('seznama s to kodo ni');
  const items=(await list('items')).filter(i=>!i.done).sort((a,b)=>(b.at||0)-(a.at||0)),hist=(await list('history')).sort((a,b)=>(b.n||0)-(a.n||0)).slice(0,60),
    BASIC=['Mleko','Kruh','Jajca','Maslo','Banane','Jogurt','Sir','Testenine','Kava','Paradižnik','Toaletni papir'],W=new Map();
  for(const n of [...items.map(i=>i.name),...hist.map(h=>h.name),...BASIC])if(n&&/\p{L}{2}/u.test(n)&&!W.has(key(n)))W.set(key(n),String(n).slice(0,80));
  await Promise.all(Object.entries(TRGOVINE).map(async([s,f])=>{
    const old=await call(DB+'meta/prices-'+s,{headers:H}),Q=JSON.parse(old?.fields?.j?.stringValue||'{}'),cache=new Map();
    /* Shranjene cene veljajo 20 ur; ob vsakem zagonu iščemo samo nove in zastarele. */
    const todo=[...W].filter(([k])=>!(now-Q[k]?.t<20*HOUR)).slice(0,MAX);let n=0,err=0;
    for(const [k,name] of todo){const q=query(name);
      try{if(!cache.has(q)){cache.set(q,await f(q));await wait(1500)}
        const m=match(name,cache.get(q)),slim=o=>{const u=o.u?{u:o.u.u,v:Math.round(o.u.v*1e4)/1e4}:null;return Object.fromEntries(Object.entries({a:o.a,b:o.b,n:o.n.trim().slice(0,90),p:o.p,c:o.c,r:o.r,x:o.x,h:o.h,e:o.e,u,z:o.z}).filter(([,v])=>v))};
        Q[k]={t:now,h:m.h.slice(0,6).map(slim),l:m.l.slice(0,6).map(slim)};n++}
      catch(e){err++;console.log(s,'napaka',e.message);/* Če trgovina dostop zavrne, je ne nadlegujemo. */if([401,403,429].includes(e.status)||err>3)break;await wait(3000)}}
    for(const k in Q)if(!W.has(k)&&now-Q[k].t>3*24*HOUR||now-Q[k].t>7*24*HOUR)delete Q[k];
    if(n)await call(DB+'meta/prices-'+s,{method:'PATCH',headers:H,body:JSON.stringify({fields:{s:{stringValue:s},at:{integerValue:String(now)},j:{stringValue:JSON.stringify(Q)}}})});
    console.log(s,'osveženih',n,'napak',err);if(err&&!n)failed=1}))}
catch(e){console.log('Napaka:',e.message);failed=1}
finally{/* Začasni račun po koncu izbrišemo. */await call(AUTH+'delete?key='+cfg.apiKey,{method:'POST',body:JSON.stringify({idToken})}).catch(()=>{})}
process.exit(failed);
