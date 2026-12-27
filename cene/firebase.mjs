/* Dostop do zasebnega seznama v Firestore prek začasnega računa. */
import fs from 'node:fs';
globalThis.window={};(0,eval)(fs.readFileSync(new URL('../config.js',import.meta.url),'utf8'));
const cfg=window.FIREBASE_CONFIG,E=process.env.EMULATOR,AUTH=(E?'http://localhost:9099/':'https://')+'identitytoolkit.googleapis.com/v1/accounts:',ROOT=(E?'http://localhost:8080':'https://firestore.googleapis.com')+`/v1/projects/${E||cfg.projectId}/databases/(default)/documents/homes/`;
export const clean=c=>{c=String(c||'').split('#').pop().toUpperCase().replace(/[^A-Z0-9]/g,'');return/^[A-HJ-NP-Z2-9]{16}$/.test(c)?c:''};
export const call=async(u,o={})=>{const r=await fetch(u,{...o,headers:{'content-type':'application/json',...o.headers},signal:AbortSignal.timeout(20000)});if(!r.ok&&r.status!==404)throw Error('Firebase HTTP '+r.status);return r.status===404?null:r.json()};
export async function signIn(){const {idToken}=await call(AUTH+'signUp?key='+cfg.apiKey,{method:'POST',body:'{"returnSecureToken":true}'}),H={authorization:'Bearer '+idToken};
  const val=v=>v==null?null:'stringValue'in v?v.stringValue:'integerValue'in v?+v.integerValue:'doubleValue'in v?v.doubleValue:'booleanValue'in v?v.booleanValue:null,plain=d=>Object.fromEntries(Object.entries(d.fields||{}).map(([a,v])=>[a,val(v)]));
  return{
    home:code=>{const DB=ROOT+code+'/';return{
      get:async p=>{const d=await call(DB+p,{headers:H});return d&&plain(d)},
      set:(p,o)=>call(DB+p,{method:'PATCH',headers:H,body:JSON.stringify({fields:Object.fromEntries(Object.entries(o).map(([k,v])=>[k,typeof v==='number'?{integerValue:String(v)}:{stringValue:v}]))})}),
      list:async k=>{const out=[];let t='';do{const r=await call(DB+k+'?pageSize=300'+(t&&'&pageToken='+t),{headers:H});out.push(...(r?.documents||[]).map(plain));t=r?.nextPageToken||''}while(t);return out}}},
    /* Začasni račun po koncu izbrišemo. */
    end:()=>call(AUTH+'delete?key='+cfg.apiKey,{method:'POST',body:JSON.stringify({idToken})}).catch(()=>{})}}
/* Enak ključ kot v app.js. */
export const key=n=>String(n).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').trim().replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80)||'x';
export const slim=o=>{const u=o.u?{u:o.u.u,v:Math.round(o.u.v*1e4)/1e4}:null;return Object.fromEntries(Object.entries({a:o.a,b:o.b,n:o.n.trim().slice(0,90),p:o.p,c:o.c,r:o.r,x:o.x,h:o.h,e:o.e,u,z:o.z}).filter(([,v])=>v))};
/* Nakupko cene osveži enkrat na noč, do 3. ure UTC. Pred tem prebrane cene so stare, poznejše pa bi bile ob novem iskanju enake. */
export const nightly=(now=Date.now())=>Math.floor((now-108e5)/864e5)*864e5+108e5;
/* Trgovine, ki jih iščemo prek Nakupka. Hofer je zadnji, ker aplikacija po njem ve, da je iskanje končano. */
export const NAKUPKO=['lidl','euro','hofer'];
/* Imena iz nabiralnika, za katera cen v teh trgovinah še ni ali so starejše od zadnje nočne osvežitve. */
export async function missing(B){const L=JSON.parse((await B.get('meta/list'))?.j||'[]'),P=await Promise.all(NAKUPKO.map(async s=>JSON.parse((await B.get('meta/prices-'+s))?.j||'{}')));return L.filter(n=>P.some(Q=>!(Q[key(n)]?.t>=nightly()))).slice(0,30)}
