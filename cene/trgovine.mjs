/* Branje javno prikazanih cen iz spletnih trgovin. Samo za osebno rabo: cene se ne objavljajo, zapišejo se le v zasebni seznam. */
import {PRAVILA,SVEZE,ODDELEK_SVEZE} from './pravila.mjs';
const UA={'user-agent':'NajinNakup/1.0 (osebni nakupovalni seznam)','accept-language':'sl-SI'};
const get=async u=>{const r=await fetch(u,{headers:UA,signal:AbortSignal.timeout(25000)});if(!r.ok)throw Object.assign(Error('HTTP '+r.status),{status:r.status});return r};
const r2=n=>Math.round(n*100)/100;
/* Ceno na enoto računamo sami iz pakiranja; podatek trgovine je le rezerva. */
export const unitOf=(p,c)=>{const m=p.match(/^(?:(\d+)\s*[x×]\s*)?(\d+(?:[.,]\d+)?)\s*(kg|dag|g|l|dl|cl|ml|kos)/);if(!m)return null;const[u,k]={kg:['kg',1],dag:['kg',.01],g:['kg',.001],l:['l',1],dl:['l',.1],cl:['l',.01],ml:['l',.001],kos:['kos',1]}[m[3]],q=(+m[1]||1)*+m[2].replace(',','.')*k;return q>0?{u,v:c/q}:null};
const BASE={kg:['kg',1],g:['kg',.001],l:['l',1],ml:['l',.001],kos:['kos',1],kom:['kos',1]};
const packOf=n=>{const m=n.match(/(\d+\s*[x×]\s*)?\d+(?:[.,]\d+)?\s*(?:kg|dag|g|ml|cl|dl|l)\b/gi)||n.match(/\b\d+\s*\/\s*1\b|\b\d+\s*kos\w*/gi);return m?m.at(-1).replace(/(\d+)\s*\/\s*1\b/,'$1 kos').replace(/(\d)([a-z])/i,'$1 $2').toLowerCase():''};

async function spar(q){
  const t=await(await get('https://online.spar.si/search?name='+encodeURIComponent(q))).text();
  /* Izdelki so v podatkih, ki jih stran sama pošlje brskalniku. */
  const s=[...t.matchAll(/self\.__next_f\.push\(\[1,"((?:[^"\\]|\\.)*)"\]\)/g)].map(m=>JSON.parse('"'+m[1]+'"')).join('');
  if(!s.includes('"searchTerm"'))throw Error('nepričakovana stran');
  const out=new Map();for(const m of s.matchAll(/"product":(?=\{"name")/g)){const o=object(s,m.index+m[0].length);if(!o||!o.isAvailable||out.has(o.sku))continue;
    const P=o.promotion?.isActive&&o.promotion.type==='specialPrice'?o.promotion.conditions?.find(x=>x.price>0&&x.price<o.price&&!(x.quantity>1)):null,c=P?P.price:o.price,p=o.unit==='KG'||/tehtano/i.test(o.name)?'1 kg':packOf(o.name),B=BASE[str(o.subUnit).toLowerCase()];
    out.set(o.sku,{n:nice(o.name),seg:o.name.split(',')[0],brand:str(o.brand),cat:str(o.categoriesData?.find(x=>x.level===3)?.categoryNamesPath||o.categories?.[0]?.name),c:r2(c),r:P?r2(o.price):0,
      p,x:'',h:'',e:P?str(o.promotion.endDateTime).slice(0,10):'',u:unitOf(p,c)||(B&&o.subQty>0?{u:B[0],v:c/(o.subQty*B[1])}:null)})}
  return[...out.values()]}
const str=v=>v==null?'':String(v);
const nice=n=>{n=n.trim().replace(/\s+/g,' ').toLowerCase();return n[0].toUpperCase()+n.slice(1).replace(/, ([a-zčšž])/g,(_,a)=>', '+a.toUpperCase())};
/* Prebere en objekt JSON od danega mesta naprej. */
function object(s,i){let d=0,q=false;for(let j=i;j<s.length;j++){const c=s[j];if(q){if(c==='\\')j++;else if(c==='"')q=false}else if(c==='"')q=true;else if(c==='{')d++;else if(c==='}'&&!--d)try{return JSON.parse(s.slice(i,j+1))}catch{return null}}return null}

/* Lidl na spletu objavlja aktualne ponudbe, ne celotnega izbora. */
async function lidl(q){
  const d=await(await get('https://www.lidl.si/q/api/search?assortment=SI&locale=sl_SI&version=2.1.0&fetchsize=60&q='+encodeURIComponent(q))).json(),day=t=>t?new Date(t*1000).toLocaleDateString('sv',{timeZone:'Europe/Ljubljana'}):'',now=day(Date.now()/1000),soon=day(Date.now()/1000+10*86400);
  if(!Array.isArray(d.items))throw Error('nepričakovan odgovor');
  return d.items.map(x=>x.gridbox?.data).filter(o=>o?.price?.price>0&&!/non/i.test(o.category||'')).map(o=>{const P=o.price,c=P.price,r=P.oldPrice>c?P.oldPrice:0,p=packOf(str(P.packaging?.text))||(/kg/i.test(P.basePrice?.text||'')&&!P.packaging?.text?'1 kg':'');
    return{n:o.fullTitle,seg:o.fullTitle.replace(str(o.brand?.name),'').trim(),brand:str(o.brand?.name),cat:str(o.keyfacts?.wonCategoryPrimary).split('/').slice(2).join('/'),k:1,c:r2(c),r:r2(r),p,x:'',h:'',a:day(o.storeStartDate),b:day(o.storeEndDate),e:day(o.storeEndDate),u:unitOf(p,c)}}).filter(o=>o.b>=now&&o.a<=soon)}

/* Eurospin ima vse tedenske akcije na eni strani, zato jo preberemo enkrat na zagon. */
let letak;
function eurospin(){return letak||=(async()=>{
  const t=await(await get('https://www.eurospin.si/akcije/')).text(),now=new Date().toLocaleDateString('sv',{timeZone:'Europe/Ljubljana'}),txt=(b,re)=>str(re.exec(b)?.[1]).replace(/<[^>]+>/g,' ').replace(/&nbsp;/g,' ').replace(/&#0?39;|&#8217;/g,"'").replace(/&amp;/g,'&').replace(/&#8211;/g,'-').replace(/&quot;|&#822[01];/g,'"').replace(/\s+/g,' ').trim(),num=x=>+str(x).replace(',','.');
  const B=t.split('class="sn_promo_grid_item"').slice(1);if(!B.length)throw Error('nepričakovana stran');
  /* Na strani ni leta: konec je prvi tak datum od predvčerajšnjim naprej. */
  const iso=(d,m,y)=>`${y}-${m.padStart(2,'0')}-${d.padStart(2,'0')}`,Y=+now.slice(0,4);
  return B.map(b=>{const D=/date_current_promo">\s*(\d+)\.(\d+)\.?\s*-\s*(\d+)\.(\d+)/.exec(b),n=txt(b,/itemprop="name"[^>]*>([\s\S]*?)<\/h2>/),brand=txt(b,/itemprop="brand"[^>]*>([\s\S]*?)<\/div>/),c=num(/itemprop="price">\s*(\d+[.,]\d\d)/.exec(b)?.[1]),old=num(/class="i_price">\s*(\d+[.,]\d\d)/.exec(b)?.[1]),info=txt(b,/class="i_price_info">([\s\S]*?)<\/div>/);
    if(!D||!n||!(c>0))return null;let e=iso(D[3],D[4],Y);if(Date.parse(now)-Date.parse(e)>150*864e5)e=iso(D[3],D[4],Y+1);let a=iso(D[1],D[2],+e.slice(0,4));if(a>e)a=iso(D[1],D[2],e.slice(0,4)-1);
    const kos=/(\d+)\s*(?:kos|rol)/i.exec(n),p=packOf(info.split(' - ')[0])||packOf(n.replace(/\d+([.,]\d+)?\s*vol.*/i,''))||(kos?kos[1]+' kos':/^\s*(na|za|cena za)?\s*kg/i.test(info)?'1 kg':''),x=/za (kg|l) (\d+[.,]\d\d)/.exec(info);
    return{n:nice(brand&&!norm(n).includes(norm(brand))?n+', '+brand:n),seg:n,brand,cat:'',k:1,c:r2(c),r:old>c?r2(old):0,p,x:'',h:'',a,b:e,e,u:unitOf(p,c)||(x?{u:x[1],v:num(x[2])}:null)}}).filter(o=>o&&o.b>=now)})()}

export const TRGOVINE={spar,lidl,euro:eurospin};

/* ---- ujemanje ---- */
const norm=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d');
const stem=w=>{w=w.replace('piscanec','piscanc');return w.length>4?w.replace(/(ami|emi|ega|emu|em|om|imi|im|jo|ih|a|e|i|o|u)$/,''):w.length>3?w.replace(/[aeiou]$/,''):w};
/* Besede, ki izdelka ne spremenijo v kaj drugega. */
const NEU=new Set('svez surov slovensk domac trajn sveze cajn navadn izbran klasik klasicn classic original premium pakiran pakir narezan narezek rinfuz bel rjav bio eko velik mal polnomast delno posnet pasteriziran homogeniziran alpsk xxl kos kg vrst raztres postrezen gastr'.split(' ').map(w=>w));
const words=s=>norm(s).split(/[^a-z0-9%]+/).filter(w=>w.length>1&&!/\d/.test(w)).map(stem);
const LINK=/^(z|s|za|iz|brez|v|od|na|pri|okus|nadomest|napitek|namaz)$/;
const rule=name=>PRAVILA.find(([r])=>r.test(norm(name).trim()))?.[1];
/* Kaj vpišemo v iskalnik trgovine. */
export const query=name=>rule(name)?.q||name;
export function match(name,L){
  const P=rule(name),ok=(o,c,n,x)=>(!c||c.test(norm(o.cat)))&&(!n||n.test(norm(o.n)))&&!x?.test(norm(o.n));
  /* Lidl in Eurospin nimata podrobnih oddelkov, zato odloča ime pred prvim predlogom (»piškoti z mlekom« niso mleko). */
  if(L[0]?.k){const has=(o,q)=>{const a=norm(o.seg).split(/[^a-z0-9%]+/).filter(Boolean),i=a.findIndex((w,j)=>j&&LINK.test(w)),W=(i<0?a:a.slice(0,i)).map(stem);return words(q).every(w=>W.includes(w))},fresh=SVEZE.test(norm(name))||P?.c===undefined?0:P.c.source.startsWith('svez[ea] (');
    const S=L.filter(o=>has(o,name)||P&&has(o,P.q||name)||P?.t?.test(norm(o.n))),h=S.filter(o=>!P?.x?.test(norm(o.n))&&(!P?.n||P.n.test(norm(o.n)))&&(!(fresh||SVEZE.test(norm(name)))||ODDELEK_SVEZE.test(norm(o.cat))&&!/(ml|l)$/.test(o.p))&&(P||match(name,[{...o,k:0,cat:''}]).h.length||SVEZE.test(norm(name))));
    return{h:order(h),l:S.filter(o=>!h.includes(o))}}
  if(P){const h=L.filter(o=>ok(o,P.c,P.n,P.x));return{h:order(h),l:L.filter(o=>!h.includes(o)&&(P.n?P.n.test(norm(o.n)):true)&&(!P.c||norm(o.cat).split('/').at(-2)===norm(h[0]?.cat||'').split('/').at(-2)))}}
  const I=words(name).filter(w=>!NEU.has(w)||words(name).length===1),raw=I.length?I:words(name),same=(a,b)=>a.length===b.length&&a.every(w=>b.includes(w));
  const S=L.map((o,i)=>{const own=raw.every(w=>words(o.brand).includes(w));const b=new Set(words(o.brand)),all=norm(o.seg).split(/[^a-z0-9%]+/).filter(w=>w&&!/\d/.test(w)),cut=all.findIndex((w,j)=>j&&LINK.test(w)),seg=(cut<0?all:all.slice(0,cut)).filter(w=>w.length>1).map(stem),
      core=seg.filter(w=>raw.includes(w)||!NEU.has(w)&&!b.has(w)),W=words(o.n);
    const t=!raw.every(w=>W.includes(w))?0:own||cut<0&&same(core,raw)?3:cut<0&&raw.every((w,j)=>core[j]===w)?2:1;return{o,t,i}}).filter(x=>x.t);
  /* Oddelek, v katerem je največ natančnih zadetkov, izloči npr. čokoladna jajca. */
  const n={};S.forEach(x=>{n[x.o.cat]=(n[x.o.cat]||0)+(x.t===3?3:x.t===2?1:.2)/(1+x.i/10)});const top=Object.keys(n).sort((a,b)=>n[b]-n[a])[0],near=c=>c===top||c.split('/').slice(0,-1).join('/')===top.split('/').slice(0,-1).join('/');
  const fresh=SVEZE.test(norm(name))&&words(name).length<3,hit=S.filter(x=>fresh?ODDELEK_SVEZE.test(norm(x.o.cat)):x.t===3&&near(x.o.cat)||x.t===2&&x.o.cat===top),like=S.filter(x=>!hit.includes(x));
  return{h:order(hit.map(x=>x.o)),l:like.sort((a,b)=>b.t-a.t||a.i-b.i).map(x=>x.o)}}
/* Po ceni na enoto; paketi po več kosov so za posameznimi. */
export function order(L){const c={};L.forEach(o=>o.u&&(c[o.u.u]=(c[o.u.u]||0)+1));const m=Object.keys(c).sort((a,b)=>c[b]-c[a])[0],v=o=>o.u?.u===m&&m?o.u.v:1e6+o.c,pack=o=>o.z;L.forEach(o=>{const q=o.u&&o.u.u!=='kos'?o.c/o.u.v:0;o.z=/\d\s*[x×]/i.test(o.p)||q>5.01?1:0});return L.sort((a,b)=>pack(a)-pack(b)||v(a)-v(b))}
