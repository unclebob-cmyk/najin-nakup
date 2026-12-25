/* Zapiše cene za stvari z zasebnega seznama nazaj v isti zasebni seznam. Dnevnik na GitHubu je javen, zato vanj ne pišemo imen stvari ali kode. */
import {TRGOVINE,query,match} from './trgovine.mjs';
import {signIn,clean,key,slim,missing} from './firebase.mjs';
const test=process.argv.includes('--preizkus'),code=clean(process.env.HOME_CODE);
const wait=ms=>new Promise(r=>setTimeout(r,ms));
if(test){let bad=0;for(const [s,f] of Object.entries(TRGOVINE))try{const L=await f('mleko'),m=match('mleko',L);console.log(s,'izdelkov',L.length,'zadetkov',m.h.length);if(!L.length)bad=1}catch(e){console.log(s,'napaka',e.message);bad=1}process.exit(bad)}
if(!code){console.log('::notice::Skrivnost HOME_CODE še ni nastavljena ali ni pravilna, zato cen ne osvežujem.');process.exit(0)}

const fb=await signIn(),home=fb.home(code);
const HOUR=36e5,now=Date.now(),MAX=60;
let failed=0;
try{
  if(!await home.get('meta/info'))throw Error('seznama s to kodo ni');
  /* Hofer: ob kliku v aplikaciji sprožimo opravilo v Claudu, ki pri Nakupku poišče manjkajoče cene in jih zapiše v ločen nabiralnik.
     V nabiralniku so samo imena stvari in cene. Vrne število iskanih stvari, 0 = nič za iskati, -1 = ni uspelo. */
  const keys=await home.get('meta/zagon')||{},box=clean(keys.box)||clean(process.env.HOFER_CODE);
  if(box&&box!==code&&!keys.box&&(await home.get('meta/box'))?.c!==box)await home.set('meta/box',{c:box});
  const hofer=(async()=>{if(!box||box===code||!keys.cl||process.env.GITHUB_EVENT_NAME!=='workflow_dispatch')return 0;
    const n=(await missing(fb.home(box))).length;if(!n)return 0;
    const r=await fetch(process.env.CLAUDE_URL||'https://api.anthropic.com/v1/claude_code/routines/trig_012JBCoRopQJdmy1gb2ztS4G/fire',{method:'POST',headers:{authorization:'Bearer '+keys.cl,'anthropic-version':'2023-06-01','content-type':'application/json'},body:'{}',signal:AbortSignal.timeout(30000)});
    console.log('hofer sprožen',r.status);return r.ok?n:-1})().catch(e=>{console.log('hofer napaka',e.message);return -1});
  const items=(await home.list('items')).filter(i=>!i.done).sort((a,b)=>(b.at||0)-(a.at||0)),hist=(await home.list('history')).sort((a,b)=>(b.n||0)-(a.n||0)).slice(0,60),
    BASIC=['Mleko','Kruh','Jajca','Maslo','Banane','Jogurt','Sir','Testenine','Kava','Paradižnik','Toaletni papir'],W=new Map();
  for(const n of [...items.map(i=>i.name),...hist.map(h=>h.name),...BASIC])if(n&&/\p{L}{2}/u.test(n)&&!W.has(key(n)))W.set(key(n),String(n).slice(0,80));
  await Promise.all(Object.entries(TRGOVINE).map(async([s,f])=>{
    const Q=JSON.parse((await home.get('meta/prices-'+s))?.j||'{}'),cache=new Map();
    /* Shranjene cene veljajo 20 ur; ob vsakem zagonu iščemo samo nove in zastarele. */
    const todo=[...W].filter(([k])=>!(now-Q[k]?.t<20*HOUR)).slice(0,MAX);let n=0,err=0;
    for(const [k,name] of todo){const q=query(name);
      try{if(!cache.has(q)){cache.set(q,await f(q));await wait(1500)}
        const m=match(name,cache.get(q));
        Q[k]={t:now,h:m.h.slice(0,6).map(slim),l:m.l.slice(0,6).map(slim)};n++}
      catch(e){err++;console.log(s,'napaka',e.message);/* Če trgovina dostop zavrne, je ne nadlegujemo. */if([401,403,429].includes(e.status)||err>3)break;await wait(3000)}}
    for(const k in Q)if(!W.has(k)&&now-Q[k].t>3*24*HOUR||now-Q[k].t>7*24*HOUR)delete Q[k];
    if(n)await home.set('meta/prices-'+s,{s,at:now,j:JSON.stringify(Q)});
    console.log(s,'osveženih',n,'napak',err);if(err&&!n)failed=1}));
  await home.set('meta/run',{at:Date.now(),h:await hofer})}
catch(e){console.log('Napaka:',e.message);failed=1}
finally{await fb.end()}
process.exit(failed);
