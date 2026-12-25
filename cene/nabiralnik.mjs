/* Nabiralnik za Hoferjeve in Lidlove cene. V njem so samo imena stvari in cene, brez kode seznama in kartic.
   HOFER_CODE=… node cene/nabiralnik.mjs            izpiše imena, za katera cene manjkajo
   HOFER_CODE=… node cene/nabiralnik.mjs cene.json  zapiše {"Mleko":{"hofer":[{n,p,c,r,x,h,a,b,e}],"lidl":[]}}; datoteke ne shranjuj v repozitorij */
import fs from 'node:fs';
import {signIn,clean,key,slim,missing} from './firebase.mjs';
import {unitOf,order} from './trgovine.mjs';
const box=clean(process.env.HOFER_CODE),file=process.argv[2];if(!box){console.log('HOFER_CODE manjka ali ni pravilna.');process.exit(1)}
const fb=await signIn(),B=fb.home(box),now=Date.now();
try{if(!file){console.log(JSON.stringify(await missing(B)))}
  else{const N=JSON.parse(fs.readFileSync(file,'utf8'));
    /* Hofer je zadnji, ker aplikacija po njem ve, da je iskanje končano. */
    for(const s of ['lidl','hofer']){const E=Object.entries(N).map(([n,v])=>[n,Array.isArray(v)?s==='hofer'&&v:v?.[s]]).filter(([,L])=>Array.isArray(L));if(!E.length)continue;
      const Q=JSON.parse((await B.get('meta/prices-'+s))?.j||'{}');
      for(const [n,L] of E)Q[key(n)]={t:now,h:order(L.map(o=>({...o,u:unitOf(o.p||'',o.c)}))).slice(0,6).map(slim),l:[]};
      for(const k in Q)if(now-Q[k].t>7*864e5)delete Q[k];
      await B.set('meta/prices-'+s,{s,at:Date.now(),j:JSON.stringify(Q)});console.log(s,'zapisanih',E.length)}}}
finally{await fb.end()}
