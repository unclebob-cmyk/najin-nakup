/* Nabiralnik za Hoferjeve cene. V njem so samo imena stvari in cene, brez kode seznama in kartic.
   HOFER_CODE=… node cene/nabiralnik.mjs            izpiše imena
   HOFER_CODE=… node cene/nabiralnik.mjs cene.json  zapiše {"Mleko":[{n,p,c,r,x,h,a,b,e}]}; datoteke ne shranjuj v repozitorij */
import fs from 'node:fs';
import {signIn,clean,key,slim} from './firebase.mjs';
import {unitOf,order} from './trgovine.mjs';
const box=clean(process.env.HOFER_CODE),file=process.argv[2];if(!box){console.log('HOFER_CODE manjka ali ni pravilna.');process.exit(1)}
const fb=await signIn(),B=fb.home(box),now=Date.now();
try{if(!file){const L=await B.get('meta/list');console.log(L?new Date(L.at).toISOString()+' '+L.j:'Imen še ni.')}
  else{const Q=JSON.parse((await B.get('meta/prices-hofer'))?.j||'{}'),N=JSON.parse(fs.readFileSync(file,'utf8'));
    for(const [n,L] of Object.entries(N))Q[key(n)]={t:now,h:order(L.map(o=>({...o,u:unitOf(o.p||'',o.c)}))).slice(0,6).map(slim),l:[]};
    for(const k in Q)if(now-Q[k].t>7*864e5)delete Q[k];
    await B.set('meta/prices-hofer',{s:'hofer',at:now,j:JSON.stringify(Q)});console.log('zapisanih',Object.keys(N).length)}}
finally{await fb.end()}
