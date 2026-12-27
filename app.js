{
const cfg=window.FIREBASE_CONFIG,$=i=>document.getElementById(i);
const el=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
const norm=s=>String(s).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/đ/g,'d').trim();
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,8);

/* Oddelki v vrstnem redu hoje po trgovini; zmaga najdaljša ključna beseda. */
const CATS=[
['sad','Sadje in zelenjava','jabolk,banan,hrusk,limon,pomaranc,mandarin,grozdj,jagod,borovnic,malin,avokad,kivi,ananas,mang,lubenic,melon,breskv,marelic,sliv,cesnj,solat,rukol,spinac,paradiznik,kumar,paprik,cebul,cesen,cesn,krompir,koren,bucke,buck,bucn,brokol,cvetac,zelj,ohrovt,gob,sampinjon,por,fizol strocji,peters,bazilik,ingver,redkv,jajcev,pesa,strocji fizol,buca,sadj,zelenjav,radic,motovilec,zelen,cili'],
['kruh','Kruh in pecivo','kruh,zemlj,strucn,struck,bombet,rogljic,toast,tortilj,burek,pecivo,krof,baget,lepinj,prepecen,kajzeric'],
['mle','Mlečno in jajca','mlek,jogurt,sir,skut,maslo,masla,smetan,jajc,jajca,mozzarel,mocarel,parmezan,kefir,mascarpon,feta,fete,puding,margarin,namaz sirni,ricot,sir za,gorgonzol,kajmak,vlecen,listnat,listi'],
['meso','Meso in ribe','meso,mesa,piscan,piscanc,govedin,svinjin,mleto,sunk,salam,prsut,slanin,hrenovk,klobas,cevapcic,burger,puran,rib,losos,tun svez,lignj,kozic,pasteta,zrezk,skamp,pancet,svinjsk,govej,goveje kosti,file,rebra'],
['shr','Shramba','testenin,makaron,spaget,riz,mok,sladkor,sol,olje,olja,kis,konzerv,tun,fizol,cicerik,lec,koruz,paradiznikova,pelat,passat,omak,kecap,majonez,gorcic,med,marmelad,kosmic,ovsen,musli,kvas,pecilni,zacimb,poper,juh,jusn,pesto,nutell,kakav,polent,kuskus,kvinoj,oliv,pasta,kokosovo mleko,zelenjavna jusna,zeleni pesto,kokos,curry,mleta paprik,mleta kumin,cili v,kumin,lovor,origan,cimet,muskat,drobtin,njoki,kasa,jesprenj,pasirani paradiznik,ajvar,cemaz,rozin,cezan,soj,gorcic,rezanc,listi za lazanj,kisle kumaric,buc sem,bucna semen,bucno olj,sladkor,moka,koren peters,vanil'],
['prig','Sladko in slano','cokolad,piskot,bonbon,cips,keks,oresk,oreh,mandlj,kikirik,kokic,smoki,grisin,krekerj,napolitank,zvecil,prest'],
['pij','Pijača','vod,sok,pivo,piva,vino,vina,kav,caj,cola,kokt,radensk,sirup,mineraln,mineralna voda,ledeni caj,tonik,gin,energijsk'],
['zam','Zamrznjeno','zamrznj,sladoled,pic,pizz,pomfri,led'],
['dom','Dom in čiščenje','toaletn,papir,brisack,papirnat,prask,detergent,mehcalec,cistil,vreck,vrec,smeti,folij,gobic,tablet,baterij,zarnic,svec,serviet,peki papir,alufolij,domestos'],
['nega','Osebna nega','sampon,mil,gel za,zobna pasta,zobn,scetk,dezodorant,krem,vlozk,tampon,britv,robck,robc,balzam,vat,palck,obliz,lekadol,vitamin,plenic'],
['ziv','Za živali','mack,pasj,pes hran,psa,brikete,pesek za,posip'],
['dru','Drugo','']];
const KW=CATS.flatMap(([id,,k])=>k?k.split(',').map(w=>[w,id]):[]).sort((a,b)=>b[0].length-a[0].length);
const guess=n=>{const s=' '+norm(n);return hist.get(key(n))?.cat||(KW.find(([w])=>s.includes(' '+w))||[0,'dru'])[1]};
/* Sličica izdelka: slike.js pove, kateri začetek besede pomeni katero sliko; sicer velja slika oddelka. */
const PICS=(window.SLIKE||'').split('\n').map(l=>l.split('|')),PW=PICS.flatMap(([id,,k])=>k.split(',').map(w=>[w,id])).sort((a,b)=>b[0].length-a[0].length),NAMES=[0,1,2].flatMap(j=>PICS.flatMap(([,n])=>n.split(',')[j]||[]));
const DISH=(window.JEDI||'').split(',').map(x=>x.split(':'));
const CP={sad:'leafy-green',kruh:'bread',mle:'glass-of-milk',meso:'cut-of-meat',shr:'jar',prig:'cookie',pij:'cup-with-straw',zam:'ice',dom:'bubbles',nega:'lotion-bottle',ziv:'paw-prints',dru:'shopping-bags'};
const HUE={sad:110,kruh:34,mle:212,meso:352,shr:44,prig:22,pij:190,zam:200,dom:262,nega:318,ziv:78,dru:240};
const picOf=(n,cat)=>{const s=' '+norm(n);return PW.find(([w])=>s.includes(' '+w))?.[1]||CP[cat]||CP.dru};
const setPic=(e,id,h)=>{if(e.dataset.p!==id){e.dataset.p=id;e.innerHTML=`<svg viewBox="0 0 32 32" aria-hidden="true"><use href="slike.svg#${id}"/></svg>`}e.style.setProperty('--h',h??240);return e};
const itemPic=(e,n,cat)=>setPic(e,picOf(n,cat),HUE[cat]);
const key=n=>norm(n).replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80)||'x';
const UN='(?:x|kg|g|dag|dkg|l|dl|ml|kom|kos|kosa|kosi|kosov|zavitek|zavitka|zavitki|paket|paketa|paketi|steklenic\\w*|vre[cč]k\\w*)';
const parse=t=>{t=t.trim().replace(/\s+/g,' ');let m;
  if(m=t.match(new RegExp('^(\\d+(?:[.,]\\d+)?\\s?'+UN+'?)\\s+(.+)$','i')))return{name:m[2],qty:m[1].replace(/\s?x$/i,'')};
  if(m=t.match(new RegExp('^(.+?)\\s+(x?\\s?\\d+(?:[.,]\\d+)?\\s?'+UN+'?)$','i')))return{name:m[1],qty:m[2].replace(/\s?x\s?/i,'')};
  return{name:t,qty:''}};

/* ---- trgovine: oznaka, ime, barva, stran z uradnimi katalogi ---- */
const SHOPS=[['spar','Spar','#2f7d3b','https://www.spar.si/letak'],['lidl','Lidl','#0a6aa8','https://www.lidl.si/'],['hofer','Hofer','#1c2f6e','https://www.hofer.si/aktualni-letaki-in-brosure'],['euro','Eurospin','#f2c230','https://www.eurospin.si/']];
const shop=id=>SHOPS.find(s=>s[0]===id);
const today=()=>new Date().toLocaleDateString('sv');
const usual=n=>{const s=hist.get(key(n))?.st;return shop(s)?s:''};
/* Trgovina iz znižanja velja samo do konca akcije. */
const deal=i=>i.o&&shop(i.s)&&str(i.o.b)>=today()?i.o:null;
const shopOf=i=>i.o&&!deal(i)?usual(i.name):shop(i.s)?i.s:'';
const dept=i=>{const n=CATS.findIndex(c=>c[0]===i.cat);return n<0?CATS.length:n};
const eur=n=>Number(n).toFixed(2).replace('.',',')+' €';
const mark=(e,id)=>{const s=shop(id);e.hidden=!s;if(s){txt(e,s[1]);e.style.setProperty('--c',s[2])}return e};
let byShop=false;

/* ---- stanje ---- */
let db=null,items=[],cards=[],hist=new Map(),live={items:false,cards:false},canWrite=true,editing=null,cediting=null,shown=null;
const DEF=['Mleko','Kruh','Jajca','Maslo','Banane','Jogurt','Sir','Testenine','Kava','Paradižnik','Toaletni papir'];
const store={get(k){try{return JSON.parse(localStorage.getItem('nn-'+k))||[]}catch{return[]}},set(k,v){try{localStorage.setItem('nn-'+k,JSON.stringify(v))}catch{}}};
const str=v=>v==null?'':String(v);
const note=t=>{$('note').hidden=!t;$('note').firstElementChild.textContent=t||''};
let tt;const toast=(t,undo)=>{const b=$('toast');b.firstElementChild.textContent=t;const u=b.lastElementChild;u.hidden=!undo;u.onclick=()=>{b.hidePopover();undo?.()};
  if(b.matches(':popover-open'))b.hidePopover();[...document.querySelectorAll('dialog[open]')].pop()?.append(b);b.showPopover();clearTimeout(tt);tt=setTimeout(()=>b.matches(':popover-open')&&b.hidePopover(),undo?6000:3500)};

/* Vsak dokument ima svojo vrsto, zato se pisanja istega dokumenta ne prekrivajo. */
const qs=new Map();
const RO='Baza zavrača spremembe. Preveri pravila v Firebase.';
const save=(k,fn)=>{
  if(!db){toast('Ni povezave s skupnim seznamom, sprememba ni shranjena.');return Promise.resolve(false)}
  if(!canWrite){toast(RO);return Promise.resolve(false)}
  const p=(qs.get(k)||Promise.resolve()).then(async()=>{for(let i=0;;i++)try{await fn();return true}catch(e){
    if(e?.code==='unavailable'&&!i){await new Promise(r=>setTimeout(r,600+Math.random()*600));continue}
    if(e?.code==='invalid_argument'){canWrite=false;note(RO)}
    toast(e?.code==='quota_exceeded'?'Shramba je polna. Počisti kupljeno in poskusi znova.':'Sprememba ni shranjena. Poskusi znova.');render();return false}});qs.set(k,p);return p};
const strip=({id,...d})=>d;

/* ---- izris ---- */
const sync=(box,list,make,upd)=>{const old=new Map([...box.children].map(e=>[e.dataset.k,e]));let at=box.firstElementChild;
  for(const x of list){let e=old.get(x.k);if(e)old.delete(x.k);else{e=make(x);e.dataset.k=x.k}upd(e,x);if(e===at)at=at.nextElementSibling;else box.insertBefore(e,at)}
  old.forEach(e=>e.remove())};
const TICK='<svg width="18" height="18" viewBox="0 0 18 18" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="m3 10 4 4 8-10"/></svg>';
const mkRow=x=>{
  if(x.h){const li=el('li','h'),b=el('button','link');li.append(el('h2'),b);b.onclick=x.h==='done'?clearDone:()=>openCard(b.dataset.c);if(x.h==='done'){li.classList.add('gone');b.textContent='Počisti kupljeno'}return li}
  const li=el('li','item'),b=el('button','tick'),m=el('button','more');b.setAttribute('role','checkbox');
  const pc=el('span','pic'),box=el('span','box'),nm=el('span','nm'),o=el('small');box.innerHTML=TICK;nm.append(el('span'),o);o.append(el('span','qty'),el('span','st'),el('span','due'));b.append(box,nm,el('span','pr'));m.append(pc);
  b.onclick=()=>toggle(x.k);m.onclick=()=>openEdit(x.k);li.append(b,m);return li};
const txt=(e,t)=>{if(e.textContent!==t)e.textContent=t;e.hidden=!t};
const upRow=(li,x)=>{if(x.h){li.firstChild.textContent=x.t;if(x.h!=='done'){const c=x.c,s=shop(x.h.slice(2));if(s&&x.h[1]==='-'){li.classList.add('sh');li.style.cssText=`--c:${s[2]};--i:${ink(s[2])}`}txt(li.lastChild,c?'Pokaži kartico':'');li.lastChild.dataset.c=c?.id||''}return}
  const i=x.i,b=li.firstChild,pc=li.lastChild.firstChild,[,nm,pr]=b.children,[n,o]=nm.children,[y,st,due]=o.children,s=shopOf(i),d=i.done?null:deal(i);li.classList.toggle('on',!!i.done);b.setAttribute('aria-checked',!!i.done);
  itemPic(pc,i.name,CATS.some(c=>c[0]===i.cat)?i.cat:'dru');txt(n,str(i.name));txt(y,str(i.qty));mark(st,byShop&&!i.done?'':s);txt(due,d?(d.r&&d.b?'do\u00a0'+day(d.b):str(d.x)):'');txt(pr,d?eur(d.c):'');pr.classList.toggle('sale',!!d?.r);
  o.hidden=!i.qty&&st.hidden&&due.hidden;b.title=d?str(d.n):'';li.lastChild.setAttribute('aria-label','Uredi '+str(i.name))};
/* Vrstice se ob premiku zapeljejo na novo mesto, da se vidi, kam je stvar šla. */
const still=matchMedia('(prefers-reduced-motion: reduce)');
const flip=(box,f)=>{const a=new Map([...box.children].map(e=>[e,e.offsetTop]));f();if(still.matches||!a.size||a.size>90||!box.offsetParent)return;
  for(const e of box.children){const o=a.get(e),d=o==null?0:o-e.offsetTop;if(o==null)e.animate([{opacity:0},{opacity:1}],220);else if(d)e.animate([{transform:`translateY(${d}px)`},{transform:'none'}],{duration:280,easing:'cubic-bezier(.2,.8,.2,1)'})}};
const cardOf=id=>{const n=norm(shop(id)?.[1]||'-');return cards.find(c=>words(c.name).some(w=>w===n))};
/* Črtice na kartici so narisane iz njene številke, zato je vsaka drugačna. */
const lines24=n=>{let x=0,d='';for(const c of str(n).padEnd(12,n||'0').slice(0,22)){const v=c.charCodeAt(0),w=1+v%4;d+=`M${x} 0h${w}v9h-${w}z`;x+=w+1+(v>>1)%3}return`<svg viewBox="0 0 ${x} 9" preserveAspectRatio="none" aria-hidden="true"><path d="${d}"/></svg>`};
const plural=n=>n%100===1?'stvar':'stvari';
const ink=c=>{const n=parseInt(c.slice(1),16),f=v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4;const L=.2126*f(n>>16)+.7152*f(n>>8&255)+.0722*f(n&255);return L>.24?'#1a1010':'#fff'};
const col=c=>/^#[0-9a-f]{6}$/i.test(c)?c:'#5a2a6b';
function render(){
  const open=items.filter(i=>!i.done),done=items.filter(i=>i.done).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)),L=[];
  const by=open.some(shopOf);$('sort').hidden=!by;[...$('sort').children].forEach(b=>b.setAttribute('aria-pressed',(b.dataset.by==='shop')===byShop));
  if(by&&byShop)for(const [id,t] of [...SHOPS,['','Kjer koli']]){const g=open.filter(i=>shopOf(i)===id).sort((a,b)=>dept(a)-dept(b)||(a.at||0)-(b.at||0));if(g.length){L.push({k:'s-'+id,h:'s-'+id,t,c:cardOf(id)});g.forEach(i=>L.push({k:i.id,i}))}}
  else for(const [id,t] of CATS){const g=open.filter(i=>(CATS.some(c=>c[0]===i.cat)?i.cat:'dru')===id).sort((a,b)=>(a.at||0)-(b.at||0));if(g.length){L.push({k:'h-'+id,h:id,t});g.forEach(i=>L.push({k:i.id,i}))}}
  if(done.length){L.push({k:'h-done',h:'done',t:'V vozičku'});done.forEach(i=>L.push({k:i.id,i}))}
  flip($('rows'),()=>sync($('rows'),L,mkRow,upRow));
  const ready=live.items||items.length;
  $('noitems').hidden=!live.items||items.length>0;
  $('sub').textContent=!ready?($('note').hidden?'Nalagam seznam …':'Seznam trenutno ni dosegljiv.'):open.length?`Še ${open.length} ${plural(open.length)} za kupiti`+(done.length?`, ${done.length} v vozičku`:''):done.length?'Vse je v vozičku':'Seznam je prazen';
  $('ehint').hidden=!open.length||!!ls.get('nn-ed');$('ready').hidden=!!open.length||!done.length;
  tiles($('starters'),items.length?[]:favs().slice(0,9));if($('adlg').open)drawAdd();
  const C=[...cards].sort((a,b)=>str(a.name).localeCompare(str(b.name),'sl'));
  sync($('cards'),C.map(c=>({k:c.id,c})),x=>{const b=el('button','card');b.append(el('b'),el('span'),el('i'));b.onclick=()=>openCard(x.k);return b},(b,{c})=>{b.style.background=col(c.color);b.style.color=ink(col(c.color));b.children[0].textContent=str(c.name);b.children[1].textContent=str(c.note)||'… '+str(c.number).slice(-4);if(b.dataset.n!==str(c.number)){b.dataset.n=str(c.number);b.children[2].innerHTML=lines24(c.number)}});
  $('nocards').hidden=!live.cards||cards.length>0;
  drawShop();
}

/* ---- seznam ---- */
function addText(t){
  const parts=t.replace(/(\d),(?=\d)/g,'$1\u0001').split(/[\n;,]/).map(s=>s.replace(/\u0001/g,',').trim()).filter(Boolean);
  const jobs=[];let last;
  for(const p of parts){let{name,qty}=parse(p);name=name[0].toUpperCase()+name.slice(1,80);const k=key(name),had=items.find(i=>key(i.name)===k);
    if(had){last=had.id;const ch={...(qty?{qty}:{}),...(had.done?{done:false,at:Date.now(),qty}:{})};if(Object.keys(ch).length)jobs.push([had.id,()=>db.doc('items/'+had.id).update(ch)])}
    else{const id=uid();last=id;const d={name,qty,cat:guess(name),s:usual(name),done:false,at:Date.now()+jobs.length};jobs.push([id,()=>db.doc('items/'+id).set(d)])}}
  lastId=last||null;if(!jobs.length&&last){flash(last);toast('To je že na seznamu.');return Promise.resolve(true)}
  return Promise.all(jobs.map(j=>save(...j))).then(r=>{if(last)flash(last);return r.every(Boolean)})}
function flash(id){const e=[...$('rows').children].find(x=>x.dataset.k===id);if(!e)return;e.classList.remove('flash');void e.offsetWidth;e.classList.add('flash');e.onanimationend=()=>e.classList.remove('flash');e.scrollIntoView({block:'nearest'})}
$('add').onsubmit=async e=>{e.preventDefault();const i=$('new'),t=i.value;if(!t.trim())return;i.value='';$('sug').scrollTop=0;if(!await addText(t)&&!i.value)i.value=t;drawAdd()};
/* Zaslon za dodajanje: polje je na vrhu, da ga tipkovnica nikoli ne prekrije; pod njim so ploščice. */
let lastId=null;
const QT={sad:'500 g,1 kg,2 kg,2,4',mle:'2,4,1 l,2 l,10',meso:'300 g,500 g,1 kg,2',shr:'2,3,500 g,1 kg,1 l',pij:'2,6,1 l,1.5 l'};
const favs=()=>{const seen=new Set(),fav=[...hist.values()].sort((a,b)=>(b.n||0)-(a.n||0)).map(h=>str(h.name));return[...fav,...DEF,...NAMES].filter(n=>{const k=key(n);return n&&!seen.has(k)&&seen.add(k)})};
const onList=n=>items.find(i=>!i.done&&key(i.name)===key(n));
function tiles(box,L,tap){sync(box,L.map(n=>({k:key(n),n})),x=>{const b=el('button','tile');b.type='button';b.append(el('span','pic'),el('span'));const m=el('span','box');m.innerHTML=TICK;b.append(m);b.onmousedown=e=>e.preventDefault();b.onclick=()=>pickTile(b.dataset.n);return b},
  (b,x)=>{b.dataset.n=x.n;itemPic(b.firstChild,x.n,guess(x.n));txt(b.children[1],x.n);const on=!!onList(x.n);b.classList.toggle('on',on);b.setAttribute('aria-pressed',on)})}
function pickTile(n){const had=onList(n),v=$('new').value;
  if(had&&!v.trim()){if(lastId===had.id)lastId=null;save(had.id,()=>db.doc('items/'+had.id).delete()).then(ok=>ok&&toast(str(had.name)+' ni več na seznamu.',()=>save(had.id,()=>db.doc('items/'+had.id).set(strip(had)))));return}
  /* Pri tipkanju ploščica zamenja zadnjo začeto besedo, količina in prejšnje stvari pa ostanejo. */
  const cut=v.search(/[^,;]*$/),q=v.trim()?parse(v.slice(cut)).qty:'';$('new').value='';addText(v.slice(0,cut)+n+(q?' '+q:'')).then(drawAdd)}
function drawAdd(){const v=$('new').value,q=norm(parse(v.slice(v.search(/[^,;]*$/))||' ').name),L=favs(),F=q?L.filter(n=>words(n).some(w=>w.startsWith(q))||norm(n).startsWith(q)).slice(0,12):L.slice(0,36);
  $('sugh').textContent=q?(F.length?'Predlogi':'Dodaj z gumbom +'):hist.size?'Pogosto kupljata':'Predlogi';tiles($('sug'),F);
  const i=items.find(x=>x.id===lastId),B=$('last');B.hidden=!i||!!q;if(i){const cat=str(i.cat),t=B.lastElementChild;itemPic(B.firstElementChild,i.name,cat);t.firstElementChild.textContent=str(i.name)+(i.qty?', '+i.qty:' je na seznamu');
    const O=(QT[cat]||'2,3,4,6').split(',').map(x=>x.replace('.',','));if(t.dataset.k!==i.id){t.dataset.k=i.id;t.lastElementChild.replaceChildren(...O.map(o=>{const b=el('button',0,o);b.type='button';b.onmousedown=e=>e.preventDefault();b.onclick=()=>{const n=items.find(x=>x.id===t.dataset.k);if(n)save(n.id,()=>db.doc('items/'+n.id).update({qty:n.qty===o?'':o}))};return b}))}
    [...t.lastElementChild.children].forEach(b=>b.setAttribute('aria-pressed',b.textContent===str(i.qty)))}}
$('new').oninput=()=>drawAdd();
$('plus').onclick=()=>{lastId=null;$('adlg').showModal();drawAdd();$('new').focus()};
/* Tipkovnica na iPhonu ne skrči strani, zato se zaslon prilagodi vidnemu delu. */
window.visualViewport?.addEventListener('resize',()=>$('adlg').style.setProperty('--vh',visualViewport.height+'px'));
$('rcards').onclick=()=>{go('cards');scrollTo(0,0)};
const remember=(i,plus,st)=>{const k=key(i.name),h=hist.get(k);return()=>db.doc('history/'+k).set({name:str(i.name),cat:str(i.cat)||'dru',st:st??str(h?.st),n:Math.max(0,(h?.n||0)+plus)})};
function toggle(id){const i=items.find(x=>x.id===id);if(!i)return;const done=!i.done;if(done)navigator.vibrate?.(12);
  save(id,()=>db.doc('items/'+id).update({done,doneAt:done?Date.now():0})).then(ok=>ok&&save('h'+key(i.name),remember(i,done?1:-1)))}
function clearDone(){const old=items.filter(i=>i.done);save('clear',async()=>{for(const i of old)await db.doc('items/'+i.id).delete()}).then(ok=>ok&&toast('Kupljeno je počiščeno.',()=>save('clear',async()=>{for(const i of old)await db.doc('items/'+i.id).set(strip(i))})))}
$('ecat').append(...CATS.map(([v,t])=>new Option(t,v)));$('eshop').append(new Option('Kjer koli',''),...SHOPS.map(([v,t])=>new Option(t,v)));$('ms').append(new Option('Izberi',''),...SHOPS.map(([v,t])=>new Option(t,v)));
function openEdit(id){const i=items.find(x=>x.id===id);if(!i)return;ls.set('nn-ed','1');$('ehint').hidden=true;editing=id;$('ename').value=str(i.name);$('eqty').value=str(i.qty);$('ecat').value=CATS.some(c=>c[0]===i.cat)?i.cat:'dru';$('eshop').value=shopOf(i);$('edit').showModal()}
$('ef').onsubmit=e=>{e.preventDefault();const id=editing,i=items.find(x=>x.id===id),n=$('ename').value.trim();if(!n)return;$('edit').close();if(!i)return toast('Ta izdelek je medtem izbrisan.');
  const s=$('eshop').value,moved=s!==shopOf(i),d={name:n,qty:$('eqty').value.trim(),cat:$('ecat').value,...(moved||key(n)!==key(i.name)?{s,o:null}:{})};
  /* Ročno izbrana trgovina velja tudi za naslednjič. */
  save(id,()=>db.doc('items/'+id).update(d)).then(ok=>ok&&(moved||d.cat!==i.cat)&&save('h'+key(n),remember(d,0,moved?s:undefined)))};
$('edel').onclick=()=>{const i=items.find(x=>x.id===editing);$('edit').close();if(i)save(i.id,()=>db.doc('items/'+i.id).delete()).then(ok=>ok&&toast('Izdelek je izbrisan.',()=>save(i.id,()=>db.doc('items/'+i.id).set(strip(i)))))};

/* ---- kartice ---- */
const FM=[['auto','Samodejno'],['EAN13','EAN-13'],['EAN8','EAN-8'],['UPC','UPC'],['CODE128','Code 128'],['CODE39','Code 39'],['ITF','ITF'],['codabar','Codabar'],['QR','QR'],['AZTEC','Aztec'],['PDF417','PDF417'],['DATAMATRIX','Data Matrix']];
const COL=['#cf2e1c','#e8720c','#f2c230','#2f7d3b','#0a6aa8','#1c2f6e','#6b2a7a','#c4307a','#4a3a36'];
const PRE=[['Mercator Pika','#cf2e1c'],['Spar Plus','#2f7d3b'],['Tuš klub','#2f7d3b'],['dm','#1c2f6e'],['Müller','#e8720c'],['Petrol klub','#cf2e1c'],['IKEA Family','#0a6aa8'],['Decathlon','#0a6aa8'],['Hervis','#e8720c'],['Big Bang','#cf2e1c']];
$('cfmt').append(...FM.map(([v,t])=>new Option(t,v)));
COL.forEach((c,i)=>{const l=el('label'),r=el('input');r.type='radio';r.name='col';r.value=c;r.id='col'+i;r.setAttribute('aria-label','Barva '+(i+1));l.style.background=c;l.append(r);$('cols').append(l)});
const setCol=c=>{const r=[...$('cols').querySelectorAll('input')];(r.find(x=>x.value===c)||r[0]).checked=true};
PRE.forEach(([n,c])=>{const b=el('button',0,n);b.type='button';b.style.cssText=`background:${c};color:${ink(c)}`;b.onclick=()=>{$('cname').value=n;setCol(c)};$('pre').append(b)});
const ean=s=>{const d=[...s].map(Number),c=d.pop();return(10-d.reverse().reduce((a,x,i)=>a+x*(i%2?1:3),0)%10)%10===c};
const auto=n=>/^\d{13}$/.test(n)&&ean(n)?'EAN13':/^\d{8}$/.test(n)&&ean(n)?'EAN8':/^\d{12}$/.test(n)&&ean(n)?'UPC':/^[\x20-\x7e]{1,48}$/.test(n)?'CODE128':'QR';
const libs={};const lib=(p,g)=>libs[p]||=new Promise((ok,no)=>{const s=el('script');s.src='lib/'+p;s.onload=()=>ok(window[g]);s.onerror=()=>{delete libs[p];s.remove();no(Error('lib'))};document.head.append(s)});
const jsb=()=>lib('JsBarcode.all.min.js','JsBarcode'),qrl=()=>lib('qrcode.js','qrcode'),bw=()=>lib('bwip-js-min.js','bwipjs');
const NS='http://www.w3.org/2000/svg';
async function draw(num,fmt){
  if(fmt==='QR'){const Q=await qrl();Q.stringToBytes=Q.stringToBytesFuncs['UTF-8'];const r=Q(0,'M');r.addData(num);r.make();const n=r.getModuleCount(),s=document.createElementNS(NS,'svg'),p=document.createElementNS(NS,'path');let d='';
    for(let y=0;y<n;y++)for(let x=0;x<n;x++)if(r.isDark(y,x))d+=`M${x+4} ${y+4}h1v1h-1z`;p.setAttribute('d',d);s.setAttribute('viewBox',`0 0 ${n+8} ${n+8}`);s.setAttribute('shape-rendering','crispEdges');s.setAttribute('class','qr');s.append(p);return s}
  const two={AZTEC:'azteccode',PDF417:'pdf417',DATAMATRIX:'datamatrix'}[fmt];
  if(two){const B=await bw(),c=el('canvas');B.toCanvas(c,{bcid:two,text:num,scale:fmt==='PDF417'?3:7,padding:4,backgroundcolor:'FFFFFF'});return c}
  const J=await jsb(),s=document.createElementNS(NS,'svg');let ok=true;
  J(s,num,{format:fmt,displayValue:false,height:fmt==='CODE128'&&num.length>16?84:76,width:2,margin:0,marginLeft:22,marginRight:22,background:'#ffffff',flat:true,valid:v=>ok=v});
  if(!ok)throw Error('invalid');
  const w=parseFloat(s.getAttribute('width')),h=parseFloat(s.getAttribute('height'));s.setAttribute('viewBox',`0 0 ${w} ${h}`);s.removeAttribute('width');s.removeAttribute('height');s.removeAttribute('style');s.setAttribute('class','one');s.setAttribute('shape-rendering','crispEdges');return s}
let lock=null;const wake=async()=>{try{if(!lock){lock=await navigator.wakeLock.request('screen');lock.addEventListener('release',()=>lock=null)}}catch{}};
async function openCard(id){const c=cards.find(x=>x.id===id);if(!c)return;shown=id;const n=str(c.number),bg=col(c.color);
  $('sname').textContent=str(c.name);$('snote').textContent=str(c.note);$('pass').style.cssText=`background:${bg};color:${ink(bg)}`;$('num').textContent=/^\d{9,}$/.test(n)?n.replace(/(\d{4})(?=\d)/g,'$1 '):n;$('num').hidden=n.length>60;
  $('bars').textContent='Rišem kodo …';if(!$('show').open)$('show').showModal();wake();
  try{const g=await draw(n,FM.some(f=>f[0]===c.format)&&c.format!=='auto'?c.format:auto(n));if(shown===id)$('bars').replaceChildren(g)}catch(e){if(shown===id)$('bars').textContent=e.message==='lib'?'Kode ni mogoče narisati brez povezave. Na blagajni povej številko.':'Številka se ne ujema z vrsto kode. Tapni Uredi in izberi drugo vrsto.'}}
$('scopy').onclick=async()=>{const c=cards.find(x=>x.id===shown);try{await navigator.clipboard.writeText(str(c.number));toast('Številka je kopirana.')}catch{toast('Kopiranje tukaj ni dovoljeno.')}};
$('sedit').onclick=()=>{const c=cards.find(x=>x.id===shown);$('show').close();if(c)openCed(c)};
const cerr=t=>{$('cerr').hidden=!t;$('cerr').textContent=t||''};
const SC='Izberi sliko';
function openCed(c,draft){cediting=c?.id||null;const d=c||draft||{};$('ctitle').textContent=c?'Uredi kartico':'Nova kartica';$('cname').value=str(d.name);$('cnum').value=str(d.number);$('cfmt').value=FM.some(f=>f[0]===d.format)?d.format:'auto';$('cnote').value=str(d.note);setCol(d.color);$('cdel').hidden=!c;$('cfile').value='';$('scant').textContent=SC;cerr();$('cedit').showModal()}
$('newcard').onclick=$('firstcard').onclick=()=>openCed();
$('cf').onsubmit=async e=>{e.preventDefault();cerr();let n=$('cnum').value.trim();if(/^[\d\s-]+$/.test(n))n=n.replace(/[\s-]/g,'');const name=$('cname').value.trim();if(!n||!name)return;
  const f=$('cfmt').value==='auto'?auto(n):$('cfmt').value;
  try{await draw(n,f)}catch(x){if(x.message!=='lib')return cerr('Ta številka ne ustreza izbrani vrsti kode. Preveri številko ali izberi Samodejno.')}
  const id=cediting||uid(),d={name,number:n,format:f,note:$('cnote').value.trim(),color:$('cols').querySelector(':checked').value,at:cards.find(c=>c.id===id)?.at||Date.now()};
  if(await save(id,()=>db.doc('cards/'+id).set(d))){$('cedit').close();toast('Kartica je shranjena.')}else cerr('Kartica ni shranjena. Poskusi znova.')};
/* Na odprti kartici izbris potrdi drugi tap, ker je pri roki na blagajni. */
const calm=()=>{$('sdel').classList.remove('sure');$('sdel').textContent='Izbriši'};let calmT=0;$('show').addEventListener('close',calm);
$('sdel').onclick=()=>{clearTimeout(calmT);if(!$('sdel').classList.contains('sure')){$('sdel').classList.add('sure');$('sdel').textContent='Izbrišem za oba?';calmT=setTimeout(calm,5000);return}
  const c=cards.find(x=>x.id===shown);$('show').close();delCard(c)};
$('cdel').onclick=()=>{const c=cards.find(x=>x.id===cediting);$('cedit').close();delCard(c)};
function delCard(c){if(c)save(c.id,()=>db.doc('cards/'+c.id).delete()).then(ok=>ok&&toast('Kartica je izbrisana.',()=>save(c.id,()=>db.doc('cards/'+c.id).set(strip(c)))))}

/* Branje kode s slike: najprej vgrajeni bralnik (Android), nato ZXing (iPhone). */
const ZF={EAN_13:'EAN13',EAN_8:'EAN8',UPC_A:'UPC',CODE_128:'CODE128',CODE_39:'CODE39',ITF:'ITF',CODABAR:'codabar',QR_CODE:'QR',AZTEC:'AZTEC',PDF_417:'PDF417',DATA_MATRIX:'DATAMATRIX'};
const zx=(Z,c)=>{const H=new Map([[Z.DecodeHintType.TRY_HARDER,true],[Z.DecodeHintType.POSSIBLE_FORMATS,Object.keys(ZF).map(k=>Z.BarcodeFormat[k])]]);
  for(const Bn of [Z.HybridBinarizer,Z.GlobalHistogramBinarizer])try{const r=new Z.MultiFormatReader();r.setHints(H);const o=r.decode(new Z.BinaryBitmap(new Bn(new Z.HTMLCanvasElementLuminanceSource(c)))),f=ZF[Z.BarcodeFormat[o.getBarcodeFormat()]];if(f)return{t:o.getText(),f}}catch{}return null};
async function read(file){
  const im=new Image(),u=URL.createObjectURL(file);
  try{im.src=u;await im.decode();
    if('BarcodeDetector'in window)try{const r=(await new BarcodeDetector().detect(im)).find(x=>ZF[x.format.toUpperCase()]);if(r)return{t:r.rawValue,f:ZF[r.format.toUpperCase()]}}catch{}
    const Z=await lib('zxing.min.js','ZXing');
    const W=im.naturalWidth,HH=im.naturalHeight,big=Math.max(W,HH);
    for(const size of [1200,1900,700])for(const a of [0,90,12,-12]){
      const k=Math.min(1,size/big),w=W*k,h=HH*k,c=el('canvas'),t=Math.abs(a)===90;c.width=Math.round(t?h:w);c.height=Math.round(t?w:h);const g=c.getContext('2d',{willReadFrequently:true});g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.translate(c.width/2,c.height/2);g.rotate(a*Math.PI/180);g.drawImage(im,-w/2,-h/2,w,h);
      const r=zx(Z,c);if(r)return r;await new Promise(r=>setTimeout(r))}
    return null}finally{URL.revokeObjectURL(u)}}
$('cfile').onchange=async e=>{const f=e.target.files[0];if(!f)return;cerr();$('scant').textContent='Berem kodo …';
  try{const r=await read(f);if(r)took(r);else{$('scant').textContent=SC;cerr('Na sliki ni bilo mogoče najti kode. Poskusi bližje in brez odseva ali prepiši številko.')}}
  catch{$('scant').textContent=SC;cerr('Slike ni bilo mogoče prebrati. Prepiši številko s kartice.')}e.target.value=''};

/* Kamera v živo. Isto kodo mora prebrati dvakrat zapored, da ni napačnega branja. */
const took=r=>{$('cnum').value=r.t;$('cfmt').value=r.f;$('scant').textContent='Koda je prebrana';navigator.vibrate?.(60);if(!$('cname').value)$('cname').focus()};
let stream=null;const stopCam=()=>{stream?.getTracks().forEach(t=>t.stop());stream=null};
$('cam').addEventListener('close',stopCam);document.addEventListener('visibilitychange',()=>document.hidden&&$('cam').open&&$('cam').close());
$('live').onclick=async()=>{cerr();const v=$('cam').querySelector('video');
  try{const Z=await lib('zxing.min.js','ZXing');stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:'environment',width:{ideal:1920},height:{ideal:1080}}});
    const own=stream;v.srcObject=own;$('cam').showModal();await v.play();const c=el('canvas'),g=c.getContext('2d',{willReadFrequently:true});let last='';
    while(stream===own){const W=v.videoWidth,H=v.videoHeight;if(W){const s=Math.min(W,H),k=Math.min(1,1000/s);c.width=c.height=Math.round(s*k);g.drawImage(v,(W-s)/2,(H-s)/2,s,s,0,0,c.width,c.height);
        const r=zx(Z,c);if(r){if(last===r.f+r.t){$('cam').close();took(r);break}last=r.f+r.t}}
      await new Promise(r=>setTimeout(r,120))}}
  catch(e){if($('cam').open)$('cam').close();stopCam();cerr(e?.name==='NotAllowedError'?'Dostop do kamere ni dovoljen. Dovoli ga v nastavitvah telefona ali izberi sliko.':'Kamera ni na voljo. Izberi sliko ali prepiši številko.')}};

/* ---- pogled, zagon ---- */
document.querySelectorAll('[data-close]').forEach(b=>b.onclick=()=>b.closest('dialog').close());
/* Kar je zunaj odprtega okna, ni dosegljivo, zato gre obvestilo vanj in se ob zaprtju vrne na stran. */
document.querySelectorAll('dialog').forEach(d=>d.addEventListener('close',()=>{const b=$('toast');if(!d.contains(b))return;const on=b.matches(':popover-open');([...document.querySelectorAll('dialog[open]')].pop()||document.body).append(b);if(on)b.showPopover()}));
document.querySelectorAll('dialog.sheet').forEach(d=>{let on;d.onpointerdown=e=>{on=e.target===d};d.onclick=e=>{if(on&&e.target===d&&!d.dataset.busy)d.close()}});
$('show').addEventListener('close',()=>{shown=null;doze()});
const doze=()=>{lock?.release().catch(()=>{});lock=null};
/* Velik naslov se ob drsenju skrči v tanko vrstico na vrhu. */
const bar=()=>document.body.classList.toggle('scr',scrollY>44);addEventListener('scroll',bar,{passive:true});
const go=t=>{document.body.dataset.tab=t;$('bar').firstElementChild.textContent={cards:'Kartice',rec:'Recepti',shop:'Trgovine'}[t]||'Najin nakup';document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.go===t))};
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{go(b.dataset.go);try{localStorage.setItem('nn-tab',b.dataset.go)}catch{}scrollTo(0,0)});

/* ---- recepti ---- */
/* Oblike enot: 1, 2, 3-4, 5+; pri ulomkih se rabi rodilnik ednine. */
const UF=Object.fromEntries(['žlica,žlici,žlice,žlic','žlička,žlički,žličke,žličk','strok,stroka,stroki,strokov','ščepec,ščepca,ščepci,ščepcev','pločevinka,pločevinki,pločevinke,pločevink','konzerva,konzervi,konzerve,konzerv','vrečka,vrečki,vrečke,vrečk','kozarec,kozarca,kozarci,kozarcev','lonček,lončka,lončki,lončkov','šopek,šopka,šopki,šopkov','zavitek,zavitka,zavitki,zavitkov','rezina,rezini,rezine,rezin','skodelica,skodelici,skodelice,skodelic'].map(s=>s.split(',')).map(f=>[f[0],f]));
const UM={g:['g',1],dag:['g',10],dkg:['g',10],kg:['g',1000],ml:['ml',1],cl:['ml',10],dl:['ml',100],l:['ml',1000]};
const UA={zl:'žlica',zlk:'žlička',cz:'žlička',kom:'',kos:'',kosa:'',kosi:'',kosov:'',x:'',strokov:'strok'};
for(const [u,f] of Object.entries(UF))for(const x of f)UA[norm(x)]=u;
const FR={'½':.5,'¼':.25,'¾':.75,pol:.5};
function ing(line){
  let s=line.replace(/^[\s•·*–-]+/,'').replace(/\s+/g,' ').trim(),basic=s.includes('~'),n=null,u='';s=s.replace('~','');
  let m=s.match(/^(?:pribl\.|ca\.?|približno)\s+(.*)$/i);if(m)s=m[1];
  if(m=s.match(/^(\d+)\s+(\d+)\/(\d+)\s*(.*)$/)){n=+m[1]+m[2]/m[3];s=m[4]}
  else if(m=s.match(/^(\d+)\/(\d+)\s*(.*)$/)){n=m[1]/m[2];s=m[3]}
  else if(m=s.match(/^(\d*)\s?([½¼¾])\s*(.*)$/)){n=(+m[1]||0)+FR[m[2]];s=m[3]}
  else if(m=s.match(/^pol\s+(.*)$/i)){n=.5;s=m[1]}
  else if(m=s.match(/^(?:\d+(?:[.,]\d+)?\s?[-–]\s?)?(\d+(?:[.,]\d+)?)\s*(.*)$/)){n=+m[1].replace(',','.');s=m[2]}
  if(m=s.match(/^([^\s\d]+?)\.?(?:\s+(.*))?$/)){const k=norm(m[1]);
    if(n!=null&&UM[k]&&m[2]){n*=UM[k][1];u=UM[k][0];s=m[2]}
    else if(k in UA&&m[2]&&(n!=null||UA[k])){n??=1;u=UA[k];s=m[2]}}
  if(!Number.isFinite(n))n=null;s=s.trim();basic||=/^(sol|((mleti|črni|beli) )*poper|((sončnično|oljčno|rastlinsko|repično|olivno) )?olje)$/i.test(s);return{n,u,name:s&&s[0].toUpperCase()+s.slice(1,80),basic}}
const num=n=>String(Math.round(n*100)/100).replace('.',',');
/* shop: v trgovini kupiš cele kose, kozarce in pločevinke. */
function amt(n,u,shop){if(n==null)return'';
  if(u==='g'||u==='ml'){n=n>=20?Math.round(n/5)*5:Math.max(1,Math.round(n));return n>=1000?num(n/1000)+(u==='g'?' kg':' l'):num(n)+' '+u}
  n=shop&&!/^žli/.test(u)?Math.ceil(n-.01):Math.max(.5,Math.ceil(n*2-.01)/2);if(!u)return num(n);
  const f=UF[u],k=n%100;return num(n)+' '+(n%1?f[f[0].endsWith('a')?2:1]:k===1?f[0]:k===2?f[1]:k===3||k===4?f[2]:f[3])}
/* Sešteje količini; če enoti nista združljivi, obe zapiše eno ob drugo. */
const plus=(a,b)=>{if(!a||!b)return a||b;const out=[];let hit=false;const y=ing(b+' q');
  for(const p of a.split(' + ')){const x=ing(p+' q');if(!hit&&x.n!=null&&y.n!=null&&x.u===y.u&&x.name===y.name){hit=true;out.push(amt(x.n+y.n,x.u))}else out.push(p)}
  if(!hit)out.push(b);return out.join(' + ').slice(0,60)};

let own=[],tag='',cur=null,people=4,off=new Map(),recEd=null;
const TAGS=[['','Vsi'],['moji','Najini'],['hitro','Do pol ure'],['meso','Z mesom'],['brez','Brez mesa'],['juha','Juhe in enolončnice'],['test','Testenine'],['sladko','Sladko']];
const lines=v=>Array.isArray(v)?v.map(str):[],
  kc=v=>{v=Math.round(+v);return v>0&&v<1e5?v:0},
  cleanSides=v=>(Array.isArray(v)?v:[]).map(x=>({n:str(x?.n).trim().slice(0,40),s:lines(x?.s).map(y=>y.trim().slice(0,120)).filter(Boolean).slice(0,15),d:str(x?.d).replaceAll('~','').slice(0,600),e:kc(x?.e)})).filter(x=>x.n&&x.s.length).slice(0,3),
  all=()=>[...own.map(r=>({id:r.id,own:true,t:str(r.t),k:'',g:'moji',p:+r.p||4,s:lines(r.s),d:lines(r.d),url:str(r.url),e:kc(r.e),pr:cleanSides(r.pr)})).sort((a,b)=>a.t.localeCompare(b.t,'sl')),...(window.RECIPES||[])];
const STOP=new Set('nekaj kaj bi rad rada kuhal kuhala skuhal skuhala skuhati jedel jedla danes jutri recept recepta recepte kosilo vecerjo vecerja za ali in pa se mi me na po iz od brez dobrega dobro hitrega hitro sladkega lahkega zelim hocem prosim'.split(' '));
const stem=w=>{w=w.replace('piscanec','piscanc');return w.length>4?w.replace(/(ami|emi|ega|emu|em|om|imi|im|jo|ih|a|e|i|o|u)$/,''):w.length>3?w.replace(/[aeiou]$/,''):w};
const words=s=>norm(s).split(/[^a-z0-9]+/).filter(Boolean);
/* Čas v iskanju: "v 30 min", "do pol ure", "v eni uri", "hitro" pomenijo najdaljši čas priprave. */
const TIME=/\b(?:(?:do|v|pod|najvec|max|cca|okoli) )*(?:(\d+)\s?(?:minut\w*|min|m)\b\.?|(pol ure)\b|(\d+|ena|eni|eno) ur\w*|(uro|uri)\b)/;
const limit=q=>{const s=norm(q),m=s.match(TIME);return m?{max:m[1]?+m[1]:m[2]?30:m[3]>0?m[3]*60:60,s:s.replace(m[0],' ')}:{max:/\bhitr/.test(s)?30:0,s}};
function search(q){const {max,s}=limit(q),T=words(s).filter(w=>w.length>1&&!STOP.has(w)).map(stem).filter(w=>w.length>1),A=all().filter(r=>!max||(r.m?r.m<=max:T.length));if(!T.length)return A;
  const hit=(s,t)=>words(s).some(w=>w.replace('piscanec','piscanc').startsWith(t));
  const S=A.map(r=>{let n=0,c=0,e=0;for(const t of T){const v=hit(r.t,t)?5:hit(r.k||'',t)?3:r.s.some(x=>!x.includes('~')&&hit(x,t))?2:0;if(v)c++;if(v===5)e++;n+=v}return{r,n,c,e}}).filter(x=>x.c).sort((a,b)=>b.c-a.c||b.n-a.n);
  /* Če je v naslovu vse iskano, je to prava jed; sicer naj bo zadetkov vsaj pet. */
  const top=S.filter(x=>x.c===S[0].c);return(S.some(x=>x.e===T.length)?top:S.slice(0,Math.max(5,top.length))).map(x=>x.r)}
const DH={sladko:326,juha:14,test:38,meso:352,brez:112,moji:212};
const dishPic=(e,r)=>{const t=' '+norm(r.t),g=r.g.split(' ');return setPic(e,DISH.find(([w])=>t.includes(' '+w))?.[1]||PW.find(([w])=>t.includes(' '+w))?.[1]||'fork-and-knife-with-plate',DH[Object.keys(DH).find(k=>g.includes(k))]??262)};
function drawRecs(){const q=$('rq').value.trim(),L=search(q).filter(r=>!tag||r.g.split(' ').includes(tag));
  sync($('recs'),L.map(r=>({k:r.id,r})),x=>{const li=el('li'),b=el('button');b.append(el('b'),el('span'),el('span','pic'));b.onclick=()=>openRec(x.k);li.append(b);return li},
    (li,{r})=>{const[b,s,q]=li.firstChild.children;dishPic(q,r);li.firstChild.style.setProperty('--h',q.style.getPropertyValue('--h'));b.textContent=r.t;s.textContent=(r.own?'Najin recept':r.m+' min')+', za '+r.p+(r.p===1?' osebo':r.p===2?' osebi':r.p<5?' osebe':' oseb')});
  drawAi(q);$('norec').hidden=L.length>0||!$('rideas').hidden;$('norec').querySelector('h2').textContent=q?'Tega recepta še ni v zbirki.':'Tukaj še ni receptov.';$('rweb').hidden=!q;if(q&&AI?.key)$('norec').querySelector('p').textContent='Z gumbom zgoraj ti recepte predlaga umetna inteligenca. Lahko pa ga poiščeš na spletu in prekopiraš sestavine.';$('rweb').href='https://www.google.com/search?q='+encodeURIComponent('recept '+q)}
$('rq').oninput=()=>{$('raerr').hidden=true;drawRecs()};/* Zaviti oklepaji so nujni: vrnjeni false bi preklical vsako tipko. */
$('rq').onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
$('rtags').append(...TAGS.map(([v,t])=>{const b=el('button',0,t);b.setAttribute('aria-pressed',v===tag);b.onclick=()=>{tag=v;[...$('rtags').children].forEach(x=>x.setAttribute('aria-pressed',x===b));drawRecs()};return b}));

/* Priloge za 4 osebe za recepte, ki svojih nimajo. */
const SIDES={riz:{n:'Riž',e:1050,s:['300 g riž','~sol'],d:'Riž speri, da je voda bistra. Daj ga v dvakratno količino osoljene vode, zavri in pokritega na najnižjem ognju kuhaj 12 do 15 minut, da vpije vodo. Vmes ga ne mešaj. Odstavi, pokritega pusti še 5 minut in razrahljaj z vilicami.'},
  test:{n:'Testenine',e:1420,s:['400 g testenine','~sol'],d:'Zavri velik lonec dobro osoljene vode. Testenine kuhaj minuto manj, kot piše na embalaži, in vmes premešaj. Pred odcejanjem prihrani skodelico vode. Zmešaj jih z omako in nekaj žlicami prihranjene vode, da se je oprimejo.'},
  pire:{n:'Pire krompir',e:1090,s:['1 kg krompir','2 dl mleko','40 g maslo','~sol'],d:'Krompir olupi, nareži na enake kose in ga daj v hladno osoljeno vodo. Od vretja kuhaj 15 do 20 minut, da ga nož zlahka prebode. Odcedi, pusti minuto, da izpari, in pretlači. Dodaj maslo in po malem vroče mleko, da je pire gladek.'},
  pecen:{n:'Pečen krompir',e:1010,s:['1 kg krompir','3 žlice ~oljčno olje','~rožmarin','~sol'],d:'Pečico segrej na 200 °C. Krompir nareži na enako velike krhlje, osuši in zmešaj z oljem, rožmarinom in soljo. Razporedi ga v eni plasti in peci 40 do 45 minut. Po 20 minutah ga obrni. Pripravljen je, ko je zunaj zlato rjav, znotraj pa mehak.'},
  kruh:{n:'Kruh',e:1250,s:['1 bel kruh'],d:'Kruh nareži in po želji popeci.'},
  solata:{n:'Zelena solata',e:260,s:['1 zelena solata','2 žlici ~oljčno olje','1 žlica ~kis','~sol'],d:'Solato operi, osuši in tik pred serviranjem začini z oljem, kisom in soljo.'}};
const FULL=/(^| )(riz|testenin|spaget|makaron|rezanc|krompir|polent|kruh|njoki|tortilj|lepinj|bombet|toast|kas|jesprenj|listi|vlecen|moka za)/;
const sides=r=>{if(r.pr?.length)return r.pr;const g=r.g.split(' '),t=norm(r.t);
  if(r.ai||g.includes('sladko')||g.includes('juha')||/juha|solat|torta|kolac|sladoled|smuti/.test(t))return[];
  if(/omlet/.test(t))return[SIDES.kruh,SIDES.solata,SIDES.pecen];if(/sarma/.test(t)||/segedin|golaz/.test(t)&&!r.s.some(x=>FULL.test(norm(x))))return[SIDES.pire,SIDES.kruh,SIDES.pecen];
  if(r.s.some(x=>!/^\d+ zlic/.test(norm(x))&&FULL.test(norm(x))))return[];return[SIDES.riz,SIDES.test,SIDES.pire]};
let side=null;
const sbase=()=>side.p||(Object.values(SIDES).includes(side)?4:cur.p);
const parts=()=>[...scaled(cur.s,cur.p,'j'),...(side?scaled(side.s,sbase(),'p'):[])];
const scaled=(S,base,k)=>S.map(ing).filter(x=>x.name).map(x=>({...x,k,q:amt(x.n==null?null:x.n*people/base,x.u),b:amt(x.n==null?null:x.n*people/base,x.u,true)})).map((x,i)=>({...x,id:k+i}));
const chosen=()=>parts().filter(x=>off.get(x.id)??!x.basic);
const things=n=>{const m=n%100;return n+(m===1?' stvar':m===2?' stvari':m===3||m===4?' stvari':' stvari')};
/* Ocena kalorij za izbrano število oseb, skupaj z izbrano prilogo. */
const round=(n,k)=>(Math.max(k,Math.round(n/k)*k)).toLocaleString('sl-SI');
function drawKcal(){const has=!!cur.e,n=cur.e*people/cur.p+(side?.e?side.e*people/sbase():0);$('rkcal').hidden=!has;$('restk').hidden=has||!AI?.key;
  if(has)$('rkcal').textContent='Celoten recept'+(side?.e?' s prilogo':'')+(side&&!side.e?' brez priloge':'')+': približno '+round(n,50)+' kcal'+(people>1?', na osebo '+round(n/people,10):'')}
function drawRec(){drawKcal();$('rp').textContent=people;$('rminus').disabled=people<2;
  $('ring').replaceChildren(...parts().flatMap(x=>{const li=el('li'),l=el('label'),c=el('input');c.type='checkbox';c.id='ring-'+x.id;c.checked=off.get(x.id)??!x.basic;c.onchange=()=>{off.set(x.id,c.checked);cta()};l.append(c,itemPic(el('i','pic'),x.name,guess(x.name)),el('span',0,x.name),el('em',0,x.q));li.append(l);if(x.id!=='p0')return[li];const h=el('li');h.append(el('h3',0,'Priloga: '+side.n));return[h,li]}));cta()}
function drawSides(){const S=sides(cur);$('rside').hidden=!S.length;
  $('rsides').replaceChildren(...[null,...S].map((x,i)=>{const b=el('button',0,x?x.n:'Brez');b.id='rs'+i;b.setAttribute('aria-pressed',side===x);b.onclick=()=>{side=x;for(const k of off.keys())if(k[0]==='p')off.delete(k);drawSides();drawRec();$('rs'+i).focus({preventScroll:true})};return b}));
  $('rsteps').replaceChildren(...cur.d.map(t=>el('li',0,t)),...(side?.d?[el('li',0,'Priloga: '+side.d)]:[]))}
const cta=()=>{const n=chosen().length;$('rgo').disabled=!n;$('rgo').textContent=n?'Dodaj '+things(n)+' na seznam':'Označi, kaj potrebujeta'};
const openRec=id=>{const r=all().find(r=>r.id===id);if(r)showRec(r)};
function showRec(r){cur=r;dishPic($('rhero').firstElementChild,r);$('rhero').style.setProperty('--h',$('rhero').firstElementChild.style.getPropertyValue('--h'));$('rcook').hidden=!r.d.length;people=cur.p;off=new Map();$('rname').textContent=cur.t;$('rmeta').textContent=cur.own?'Najin recept':cur.m+' minut. '+(cur.ai?'Sestavila ga je umetna inteligenca, zato pri alergijah preveri sestavine.':'Označi, česar doma nimata.');$('raiact').hidden=!cur.ai;$('rsave').disabled=false;$('rsave').textContent='Shrani med najine';
  side=null;drawSides();const ok=/^https:\/\//.test(cur.url||'');$('rlink').hidden=!ok;if(ok)$('rlink').href=cur.url;$('redit').hidden=!cur.own;drawRec();if(!$('rdlg').open)$('rdlg').showModal();$('rdlg').scrollTop=0}
$('rminus').onclick=()=>{if(people>1){people--;drawRec()}};$('rplus').onclick=()=>{if(people<30){people++;drawRec()}};
$('rgo').onclick=()=>{
  /* Iste sestavine se združijo s tistimi, ki so že na seznamu. */
  const M=new Map();for(const x of chosen()){const k=key(x.name),h=M.get(k);if(h)h.qty=plus(h.qty,x.b);else M.set(k,{name:x.name,qty:x.b})}
  const undo=[];let n=0;const jobs=[...M].map(([k,x])=>{const had=items.find(i=>key(i.name)===k);
    if(had){const old=strip(had),qty=had.done?x.qty:plus(str(had.qty),x.qty);undo.push([had.id,()=>db.doc('items/'+had.id).set(old)]);return[had.id,()=>db.doc('items/'+had.id).update({qty,done:false,...(had.done?{at:Date.now()}:{})})]}
    const id=uid(),d={name:x.name,qty:x.qty,cat:guess(x.name),s:usual(x.name),done:false,at:Date.now()+n++};undo.push([id,()=>db.doc('items/'+id).delete()]);return[id,()=>db.doc('items/'+id).set(d)]});
  $('rdlg').close();Promise.all(jobs.map(j=>save(...j))).then(r=>r.every(Boolean)&&toast(cur.t+(side?' in '+side.n.toLowerCase():'')+': '+things(jobs.length)+' na seznamu.',()=>undo.forEach(j=>save(...j))))};

/* ---- kuhanje po korakih ---- */
let step=0,STEPS=[],timers=[],ac=null;
const hits=(name,t)=>{const N=words(name.split(/ (?:za|z|s|v|brez) /)[0]).map(stem),w=N[N.length-1];return w?.length>2&&words(t).some(x=>{const y=stem(x);return y===w||w.length>4&&x.startsWith(w.slice(0,-1))})};
const clock=s=>{const h=Math.floor(s/3600),m=Math.floor(s/60)%60;return(h?h+':'+String(m).padStart(2,'0'):m)+':'+String(s%60).padStart(2,'0')};
/* Časi v besedilu koraka; pri razponu odšteva krajšega, da se jed pravočasno preveri. */
const times=t=>[...t.matchAll(/(\d+)(?:\s*(?:do|–|-)\s*\d+)?\s*(minut\w*|min\b|ur[aeio]?\b|sekund\w*)|pol ure/gi)].map(m=>m[1]?m[1]*(/^m/i.test(m[2])?60:/^u/i.test(m[2])?3600:1):1800).filter((x,i,a)=>x>=20&&x<=6*3600&&a.indexOf(x)===i).slice(0,3);
const ingLi=x=>{const li=el('li');li.append(itemPic(el('span','pic'),x.name,guess(x.name)),el('span',0,x.name),el('b',0,x.q));return li};
function drawCook(){const t=STEPS[step],P=parts(),H=P.filter(x=>x.k===t.k&&hits(x.name,t.t)),last=step===STEPS.length-1;
  $('cname2').textContent=cur.t+(side?', '+side.n.toLowerCase():'');$('cn').textContent=(t.k==='p'?'Priloga, korak ':'Korak ')+(step+1)+' od '+STEPS.length;$('ctext').textContent=t.t;
  $('cseg').replaceChildren(...STEPS.map((_,i)=>el('i',i<=step?'on':'')));$('cing').replaceChildren(...H.map(ingLi));$('call').replaceChildren(...P.map(ingLi));
  $('cset').replaceChildren(...times(t.t).map(s=>{const b=el('button',0,'Odštevaj '+(s%3600===0?count(s/3600,'uro','uri','ure','ur'):s<60?s+' s':s/60+' min'));b.onclick=()=>{ac||=new(window.AudioContext||window.webkitAudioContext)();ac.resume?.();timers.push({end:Date.now()+s*1000,n:step+1,t:cur.t});drawTimers()};return b}));
  $('cprev').disabled=!step;$('cnext').textContent=last?'Končano':'Naprej';$('cbody').scrollTop=0}
function drawTimers(){$('ctimers').replaceChildren(...timers.map(t=>{const s=Math.max(0,Math.ceil((t.end-Date.now())/1000)),b=el('button',s?'':'up',s?'Korak '+t.n+': '+clock(s):'Korak '+t.n+': čas je potekel');b.setAttribute('aria-label',b.textContent+'. Tapni za ustavitev.');b.onclick=()=>{timers=timers.filter(x=>x!==t);drawTimers()};return b}))}
const beep=()=>{try{for(const d of [0,.3,.6,1.2,1.5,1.8]){const o=ac.createOscillator(),g=ac.createGain();o.frequency.value=880;g.gain.setValueAtTime(.25,ac.currentTime+d);g.gain.exponentialRampToValueAtTime(.001,ac.currentTime+d+.22);o.connect(g).connect(ac.destination);o.start(ac.currentTime+d);o.stop(ac.currentTime+d+.25)}}catch{}};
setInterval(()=>{if(!timers.length)return;for(const t of timers)if(!t.rung&&t.end<=Date.now()){t.rung=true;beep();navigator.vibrate?.([300,150,300,150,300]);toast(t.t+', korak '+t.n+': čas je potekel.')}
  if($('cook').open)drawTimers();else timers=timers.filter(t=>!t.rung)},500);
const turn=n=>{if(step+n>=STEPS.length)return $('cook').close();step=Math.max(0,step+n);drawCook()};
$('rcook').onclick=()=>{STEPS=[...cur.d.map(t=>({t,k:'j'})),...(side?.d?[{t:side.d,k:'p'}]:[])];step=0;$('cook').querySelector('details').open=false;drawCook();drawTimers();$('cook').showModal();wake()};
$('cnext').onclick=()=>turn(1);$('cprev').onclick=()=>turn(-1);
$('cook').addEventListener('close',doze);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&($('cook').open||shown))wake()});
{let x=0,y=0;const c=$('cbody');c.addEventListener('touchstart',e=>{x=e.touches[0].clientX;y=e.touches[0].clientY},{passive:true});c.addEventListener('touchend',e=>{const t=e.changedTouches[0],d=t.clientX-x;if(Math.abs(d)>70&&Math.abs(d)>2*Math.abs(t.clientY-y)&&(d>0||step<STEPS.length-1))turn(d<0?1:-1)},{passive:true})}

/* Umetna inteligenca: recept po želji, če je v config.js vpisan ključ. */
const AI=window.AI_CONFIG;let thinking='',busyIdea='',wish='',given=[],ideas=null;const made=new Map();
function drawAi(q){const I=ideas?.q===norm(q)&&q?ideas:null;
  $('rai').hidden=!AI?.key||!(q||thinking)||!!I;$('rai').disabled=!!thinking;$('rai').textContent=thinking||'Predlagaj recepte: '+q;
  $('rideas').hidden=!I;if(!I)return;$('rmore').disabled=!!thinking;$('rmore').textContent=thinking&&!busyIdea?thinking:'Predlagaj še pet';$('rown').hidden=!$('recs').children.length;
  /* Vsak predlog dobi drugo sličico: najprej po naslovu, nato po opisu. */
  const used=new Set(),art=x=>{const C=[x.t,x.o].flatMap(v=>{const t=' '+norm(v);return[...DISH,...PW].filter(([w])=>t.includes(' '+w)).map(w=>w[1])}),id=C.find(c=>!used.has(c))||C[0]||'fork-and-knife-with-plate';used.add(id);return id};
  $('ideas').replaceChildren(...I.L.map(x=>{const li=el('li'),b=el('button'),d=el('span','tx'),p=el('span','pr');d.append(el('b',0,x.t),el('small',0,busyIdea===x.t?'Sestavljam recept …':x.o));p.append(el('b',0,x.m+' min'));b.append(setPic(el('span','pic'),art(x),24),d,p);b.disabled=!!thinking&&busyIdea!==x.t;b.onclick=()=>openIdea(x);li.append(b);return li}))}
/* Skupni okvir za klice: en naenkrat, razumljive napake. */
async function askAi(say,fn){if(thinking)return;const inDlg=$('rdlg').open,fail=t=>{if(inDlg&&$('rdlg').open)toast(t);else{$('raerr').textContent=t;$('raerr').hidden=false;$('raerr').scrollIntoView({block:'nearest'})}};
  if(!navigator.onLine)return fail('Za nov recept potrebuješ internet.');
  thinking=say;$('raerr').hidden=true;$('rother').disabled=true;$('rother').textContent=inDlg?'Sestavljam …':'Predlagaj drugačnega';drawRecs();
  try{await fn(await lib('ai.js','NakupAI'),fail)}
  catch(e){console.error(e);const m=str(e?.message);fail(/429|402|quota|exhausted|billing|credit/i.test(m)?'Umetna inteligenca je dosegla omejitev porabe. Poskusi pozneje.':/app.?check|recaptcha|401|403/i.test(m)?'Umetna inteligenca je zavrnila dostop. Preveri AI Logic in App Check v Firebase. ('+m.slice(0,160)+')':'Recepta ni bilo mogoče sestaviti. Poskusi znova.')}
  finally{thinking=busyIdea='';$('rother').disabled=false;$('rother').textContent='Predlagaj drugačnega';drawRecs()}}
const NOFOOD='Iz tega ne znam sestaviti recepta. Napiši jed ali sestavine.';
/* Zunaj teh meja na osebo je ocena skoraj gotovo napačna. */
const okK=(e,p)=>{const n=kc(e)/(p||4);return n>=40&&n<=2500?kc(e):0};
async function compose(f,text){const r=await f(cfg,AI,text),s=lines(r?.s).map(x=>x.trim().slice(0,120)).filter(Boolean).slice(0,40),t=str(r?.t).trim().slice(0,80);
  return t&&s.length?{id:'ai',ai:true,t,k:'',g:'',m:Math.max(1,Math.round(+r.m)||30),p:Math.min(30,Math.max(1,Math.round(+r.p)||4)),s,e:okK(r.e,r.p),pr:cleanSides(r.pr),d:lines(r.d).map(x=>x.replace(/^\d+[.)]\s+/,'').replaceAll('~','').slice(0,1000)).slice(0,20)}:null}
/* Splošna želja da pet predlogov, točno imenovana jed pa takoj recept. */
const askIdeas=(q,more)=>askAi(more?'Iščem še pet …':'Iščem predloge …',async(f,fail)=>{const old=more?ideas:{L:[]},have=[...old.L.map(x=>x.t),...search(q).slice(0,12).map(r=>r.t)],r=await f.ideas(cfg,AI,q.slice(0,200),have);
  const seen=new Set(old.L.map(x=>key(x.t))),L=(Array.isArray(r?.l)?r.l:[]).map(x=>({t:str(x?.t).trim().slice(0,80),m:Math.max(1,Math.round(+x?.m)||30),o:str(x?.o).trim().slice(0,140)})).filter(x=>x.t&&!seen.has(key(x.t))&&seen.add(key(x.t))).slice(0,5);
  if(L.length){ideas={q:norm(q),w:q,L:[...old.L,...L]};return}
  if(more)return fail('Drugih predlogov trenutno ni.');if(!r?.x)return fail(NOFOOD);
  thinking='Sestavljam recept …';drawRecs();const c=await compose(f,q.slice(0,200));if(!c)return fail(NOFOOD);wish=q;given=[c.t];if(document.body.dataset.tab==='rec'&&!document.querySelector('dialog[open]'))showRec(c)});
function openIdea(x){const w=ideas.w,k=norm(w)+'|'+x.t,show=c=>{wish=w;given=ideas.L.map(y=>y.t);showRec(c)};if(thinking)return;if(made.has(k))return show(made.get(k));busyIdea=x.t;
  askAi('Sestavljam recept …',async(f,fail)=>{const c=await compose(f,'Jed: '+x.t+' ('+x.o+'). Priprava naj traja največ '+x.m+' minut. Upoštevaj tudi prvotno željo: '+w.slice(0,200));if(!c)return fail('Tega recepta ni bilo mogoče sestaviti. Izberi drugega.');made.set(k,c);if(document.body.dataset.tab==='rec'&&!document.querySelector('dialog[open]'))show(c)})}
$('rai').onclick=()=>askIdeas($('rq').value.trim());$('rmore').onclick=()=>askIdeas(ideas.w,true);
$('rother').onclick=()=>askAi('Sestavljam recept …',async(f,fail)=>{const c=await compose(f,wish.slice(0,200)+'\n\nPredlagaj drugačno jed ali izvedbo, kot so bile te: '+given.join(', '));if(!c)return fail(NOFOOD);given.push(c.t);if($('rdlg').open)showRec(c)});
$('restk').onclick=async()=>{const c=cur,b=$('restk');if(thinking)return;b.disabled=true;b.textContent='Ocenjujem …';await askAi('Ocenjujem kalorije …',async(f,fail)=>{const r=await f.kcal(cfg,AI,c),e=okK(r?.e,c.p);if(!e)return fail('Kalorij ni bilo mogoče oceniti. Poskusi znova.');
  c.e=e;c.pr=(c.pr||[]).map((x,i)=>({...x,e:kc(r.pr?.[i])}));if(cur===c)side=side&&c.pr.find(x=>x.n===side.n)||side;if(cur===c&&$('rdlg').open){drawSides();drawRec()}
  if(c.own)save(c.id,()=>db.doc('meta/'+c.id).update({e,pr:c.pr}))});b.disabled=false;b.textContent='Oceni kalorije'};
$('rsave').onclick=async()=>{const c=cur,id='recipe-'+uid(),b=$('rsave');b.disabled=true;
  if(await save(id,()=>db.doc('meta/'+id).set({t:c.t,p:c.p,e:c.e||0,s:c.s,d:c.d,pr:c.pr||[],url:'',at:Date.now()}))){if(cur===c)b.textContent='Shranjeno'}else b.disabled=false};

/* Najini recepti so v zbirki "meta", ki jo pravila v Firebase že dovolijo. */
function openRed(r,name){recEd=r?.id||null;$('rtitle').textContent=r?'Uredi recept':'Nov recept';$('rn').value=r?.t||name||'';$('rpp').value=r?.p||4;$('ri').value=(r?.s||[]).join('\n');$('rd').value=(r?.d||[]).join('\n');$('ru').value=r?.url||'';$('rdel').hidden=!r;$('redlg').showModal()}
$('newrec').onclick=()=>openRed();$('radd').onclick=()=>openRed(null,$('rq').value.trim());$('redit').onclick=()=>{$('rdlg').close();openRed(cur)};
const split=v=>v.split('\n').map(s=>s.trim()).filter(Boolean);
$('rf').onsubmit=async e=>{e.preventDefault();const s=split($('ri').value),n=$('rn').value.trim(),t=n&&n[0].toUpperCase()+n.slice(1);if(!t||!s.length)return;const id=recEd||'recipe-'+uid(),r={t,p:Math.min(30,Math.max(1,Math.round(+$('rpp').value)||4)),s,pr:cleanSides(own.find(x=>x.id===id)?.pr),d:split($('rd').value).map(x=>x.replace(/^\d+[.)]\s+/,'')),url:$('ru').value.trim(),at:Date.now()},was=own.find(x=>x.id===id);
  /* Ob spremenjenih sestavinah stara ocena kalorij ne velja več. */
  if(was?.e&&+was.p===r.p&&lines(was.s).join()===s.join())r.e=was.e;
  if(await save(id,()=>db.doc('meta/'+id).set(r))){own=[...own.filter(x=>x.id!==id),{...r,id}];$('redlg').close();$('rq').value='';drawRecs();openRec(id)}};
$('rdel').onclick=()=>{const r=own.find(x=>x.id===recEd);$('redlg').close();if(r)save(r.id,()=>db.doc('meta/'+r.id).delete()).then(ok=>ok&&toast('Recept je izbrisan.',()=>save(r.id,()=>db.doc('meta/'+r.id).set(strip(r)))))};

/* ---- znižanja iz katalogov ---- */
let cats=[],prices=[],homeP=[],mine=[],box={},boxOff=[],boxId='',keys={},lastRun={},wait=null,most=0,picking=null,job=null,readO=null,kshop='';
const NEU=new Set('svez sveza sveze svezi domac domaca domace slovenski slovenska slovensko velik mali mala malo pakiran pakirana rinfuza xxl kos kom kg dag dl ml in ali za iz brez z s'.split(' '));
const bag=s=>new Set(words(s).filter(w=>!/\d/.test(w)&&w.length>1&&!NEU.has(w)).map(stem));
/* Cena na kilogram, liter ali kos, izračunana iz pakiranja. */
const unit=o=>{const m=str(o.p).toLowerCase().match(/^(?:(\d+)\s*[x×]\s*)?(\d+(?:[.,]\d+)?)\s*(kg|dag|g|l|dl|cl|ml|kos\w*|kom\w*)/);if(!m)return null;
  const [u,k]={kg:['kg',1],dag:['kg',.01],g:['kg',.001],l:['l',1],dl:['l',.1],cl:['l',.01],ml:['l',.001]}[m[3]]||['kos',1],q=(+m[1]||1)*+m[2].replace(',','.')*k;return q>0?{u,v:o.c/q}:null};
const iso=v=>/^\d{4}-\d\d-\d\d$/.test(v)&&!isNaN(Date.parse(v))?v:'';
const day=v=>iso(v)?+v.slice(8)+'.\u00a0'+ +v.slice(5,7)+'.':'';
const cleanO=o=>{const c=Math.round(+o?.c*100)/100,r=Math.round(+o?.r*100)/100,n=str(o?.n).trim().slice(0,90);
  return n&&c>0&&c<500?{n,v:str(o.v).trim().toLowerCase().slice(0,50),p:str(o.p).trim().slice(0,24),c,r:r>c&&r<c*10?r:0,x:str(o.x).trim().slice(0,50),a:iso(o.a),b:iso(o.b)}:null};
function setCats(v){cats=v.filter(k=>shop(k.s)).map(k=>({id:k.id,s:k.s,from:iso(k.from),to:iso(k.to),
  o:(Array.isArray(k.o)?k.o:[]).map(cleanO).filter(Boolean).map((o,i)=>({...o,id:k.id+'-'+i,s:k.s,a:o.a||iso(k.from),b:o.b||iso(k.to),e:o.b||iso(k.to),u:unit(o),V:bag(o.v),N:bag(o.v+' '+o.n)}))}))}
/* Cene iz spletnih trgovin pripravi cene/osvezi.mjs: {ključ stvari: {t: čas, h: prave, l: podobne}}. Veljajo teden dni po branju. */
const later=(t,d)=>new Date(t+d*864e5).toLocaleDateString('sv');
function setPrices(v){prices=v.filter(k=>shop(k.s)&&typeof k.j==='string').map(k=>{let q={};try{q=JSON.parse(k.j)||{}}catch{}
  const M=new Map();for(const [n,e] of Object.entries(q)){if(!(e?.t>0))continue;const w7=later(e.t,7);if(w7<today())continue;
    const L=(A,w)=>(Array.isArray(A)?A:[]).map((o,i)=>{const c=cleanO(o);return c&&{...c,id:k.s+n+w+i,s:k.s,b:c.b&&c.b<w7?c.b:w7,e:iso(o.e),h:str(o.h).slice(0,80),z:!!o.z,web:true,u:o.u&&+o.u.v>0?{u:str(o.u.u),v:+o.u.v}:unit(c)}}).filter(o=>o&&o.b>=today());
    M.set(n,{h:L(e.h,'h'),l:L(e.l,'l')})}
  return{s:k.s,at:+k.at||0,M}})}
/* ---- najine cene ----
   Cene s police, ki jih vpišeta sama: meta/price-<trgovina>-<stvar> {s,w,c,p,at}. Veljajo pol leta. */
function setMine(v){mine=v.filter(k=>shop(k.s)&&k.at>0).map(k=>{const o=cleanO({n:k.w,v:k.w,p:k.p,c:k.c});return o&&{...o,id:k.id,s:k.s,at:k.at,a:'',b:later(k.at,183),e:'',h:'vpisano '+day(later(k.at,0)),u:unit(o),V:bag(o.n),N:bag(o.n)}}).filter(o=>o&&o.b>=today()).sort((a,b)=>a.n.localeCompare(b.n,'sl'))}
const ownId=()=>'price-'+$('ms').value+'-'+key($('mn').value);let mfill='';
function drawOwn(){const o=mine.find(x=>x.id===ownId());$('mdel').hidden=!o;if(o&&mfill!==o.id){mfill=o.id;$('mc').value=o.c.toFixed(2).replace('.',',');$('mp').value=o.p}}
function openOwn(name,s){$('mf').reset();mfill='';$('merr').hidden=true;$('mlist').replaceChildren(...items.filter(i=>!i.done).map(i=>new Option(str(i.name))));$('mn').value=str(name);$('ms').value=s||'';drawOwn();
  if(name&&!$('mp').value){const f=find(name);$('mp').value=[...f.hit,...f.like].find(o=>unit(o))?.p||''}$('mdlg').showModal()}
$('mown').onclick=$('mplus').onclick=()=>openOwn('');$('ms').onchange=$('mn').onchange=drawOwn;
$('mf').onsubmit=e=>{e.preventDefault();const w=$('mn').value.trim(),s=$('ms').value,c=+$('mc').value.replace(/[€\s]/g,'').replace(',','.'),p=$('mp').value.trim().toLowerCase(),
    bad=!/\p{L}{2}/u.test(w)?'Vpiši ime izdelka.':!s?'Izberi trgovino.':!(c>0&&c<500)?'Vpiši ceno, na primer 1,19.':!unit({p,c})?'Vpiši pakiranje s količino, na primer 190 g, 1 l ali 10 kos.':'';
  $('merr').hidden=!bad;$('merr').textContent=bad;if(bad)return;const id=ownId(),n=w[0].toUpperCase()+w.slice(1);
  save(id,()=>db.doc('meta/'+id).set({s,w:n,c:Math.round(c*100)/100,p,at:Date.now()})).then(ok=>ok&&toast(n+', '+shop(s)[1]+': '+eur(c)));$('mdlg').close()};
$('mdel').onclick=()=>{const o=mine.find(x=>x.id===ownId());$('mdlg').close();if(o)save(o.id,()=>db.doc('meta/'+o.id).delete()).then(ok=>ok&&toast('Cena je izbrisana.',()=>save(o.id,()=>db.doc('meta/'+o.id).set({s:o.s,w:o.n,c:o.c,p:o.p,at:o.at}))))};
/* Prave ponudbe: ista vrsta izdelka. Podobne: vse besede so v imenu, zato jih potrdi človek. */
const byPrice=L=>{const c={};L.forEach(o=>o.u&&(c[o.u.u]=(c[o.u.u]||0)+1));const m=Object.keys(c).sort((a,b)=>c[b]-c[a])[0],v=o=>o.u?.u===m&&m?o.u.v:null;
  return L.sort((a,b)=>{const x=v(a),y=v(b);return x!=null&&y!=null?x-y:x!=null?-1:y!=null?1:a.c-b.c})};
function find(name){const w=[...bag(name)],t=today(),hit=[],like=[];if(w.length)for(const k of [...cats,{o:mine}])for(const o of k.o){if(o.b<t)continue;
    if(o.V.size===w.length&&w.every(x=>o.V.has(x)))(o.a>t?like:hit).push(o);else if(w.every(x=>o.N.has(x)))like.push(o)}
  const n=key(name);for(const p of prices){const e=p.M.get(n);if(e){for(const o of e.h)(o.a>t?like:hit).push(o);like.push(...e.l)}}
  /* Ista ponudba s strani trgovine in prek Nakupka naj bo na seznamu enkrat. */
  const S=new Set(),once=o=>{const k=[o.s,o.c,o.u?Math.round(o.u.v*100):o.n].join();return!S.has(k)&&!!S.add(k)};
  /* Cene, ki zahtevajo več kosov ali kupon, so za navadnimi. */
  const L=byPrice(hit).filter(once),extra=o=>o.z||/\b([2-9]|\d\d)\b|kupon/i.test(o.x);return{hit:[...L.filter(o=>!extra(o)),...L.filter(extra)],like:byPrice(like).filter(once)}}
/* Izbere trgovine, ki pokrijejo največ stvari; pri enakem številu odloči cena. */
function plan(){const F=items.filter(i=>!i.done).map(i=>({i,...find(i.name)})),H=F.filter(f=>f.hit.length),S=[...new Set(H.flatMap(f=>f.hit.map(o=>o.s)))];
  let best=null;for(let m=1;m<1<<S.length;m++){const set=S.filter((_,j)=>m>>j&1);if(most&&set.length>most)continue;
    let n=0,cost=0;for(const f of H){const k=f.hit.findIndex(o=>set.includes(o.s));if(k>=0){n++;cost+=k}}
    if(!best||n>best.n||n===best.n&&(cost<best.cost||cost===best.cost&&set.length<best.set.length))best={set,n,cost}}
  const got=H.map(f=>({i:f.i,o:f.hit.find(o=>best.set.includes(o.s))})).filter(x=>x.o);
  return{got,like:F.filter(f=>!got.some(x=>x.i===f.i)&&(f.hit.length||f.like.length)).map(f=>({i:f.i,b:f.hit[0],n:f.hit.length+f.like.length})),none:F.filter(f=>!f.hit.length&&!f.like.length).map(f=>f.i)}}
const terms=o=>[o.n.replace(/\s/g,'').toLowerCase().includes(str(o.p).replace(/\s/g,'').replace(/kos$/,'/1'))?'':o.p,o.x,o.h,o.a>today()?'od\u00a0'+day(o.a):'',o.e?'do\u00a0'+day(o.e):''].filter(Boolean).join(', ');
const priceEl=o=>{const e=el('span',o.r?'pr sale':'pr');e.append(el('b',0,eur(o.c)));if(o.r)e.append(el('s',0,eur(o.r)));return e};
const when=t=>{const d=new Date(t),h=d.toLocaleTimeString('sl-SI',{hour:'2-digit',minute:'2-digit'});return later(t,0)===today()?'danes ob '+h:day(later(t,0))};
const count=(n,a,b,c,d)=>{const m=n%100;return n+' '+(m===1?a:m===2?b:m===3||m===4?c:d)};
/* ---- iskanje cen na zahtevo ----
   Gumb zažene opravilo Cene na GitHubu, to pa po potrebi še Clauda, ki pri Nakupku preveri Hofer, Lidl in Eurospin. Cene pridejo nazaj skozi bazo. */
const putPrices=()=>setPrices([...homeP.filter(r=>r.s!=='hofer'||!box.hofer),...Object.values(box)]);
function openBox(c){if(c===boxId||c===home)return;boxId=c;boxOff.forEach(f=>f());box={};boxOff=c?['hofer','lidl','euro'].map(s=>fs.doc('homes/'+c+'/meta/prices-'+s).onSnapshot(d=>{delete box[s];if(d.exists)box[s]={...d.data(),s};putPrices();render()},console.error)):[]}
/* Stvari s seznama, ki jih v tej trgovini nismo našli, da prazno mesto ni videti kot napaka. */
function lacks(id){const P=prices.filter(p=>p.s===id),N=[...new Set(items.filter(i=>!i.done).filter(i=>{const E=P.map(p=>p.M.get(key(i.name))).filter(Boolean);return E.length&&E.every(e=>!e.h.length)}).map(i=>str(i.name)))];
  return N.length?'Brez cene: '+N.slice(0,4).join(', ')+(N.length>4?' in še '+(N.length-4):''):''}
function drawFind(){
  let t='';if(wait){const age=Date.now()-wait.at,done=(lastRun.at||0)>wait.at,h=done&&lastRun.h>0&&!((box.hofer?.at||0)>wait.at);
    if(age>(done?8:5)*6e4){t=done?'Hoferjevih cen tokrat ni bilo mogoče dobiti. Druge so osvežene.':'Iskanje traja predolgo. Poskusi znova čez nekaj minut.';wait=null}
    else if(!done)t='Berem cene v trgovinah Spar, Lidl in Eurospin …';else if(h)t='Spar je osvežen. Hofer, Lidl in Eurospin še preverjam pri Nakupku. To traja nekaj minut.';
    else{t=lastRun.h<0?'Cene so osvežene, Nakupka pa ni bilo mogoče vprašati, zato manjkajo Hoferjeve.':(box.hofer&&!lastRun.h?'Hofer, Lidl in Eurospin so danes že preverjeni, nove cene dobijo ponoči.':'Cene so osvežene.')+(lacks('hofer')?' Česar trgovina nima, piše spodaj pri virih cen.':'');wait=null}
    $('pst').textContent=t;$('pst').hidden=false}
  const run=!!wait&&!((lastRun.at||0)>wait.at);$('pfind').disabled=run;$('pfind').textContent=run?'Iščem cene …':'Poišči cene';$('pfind').hidden=!keys.gh||!items.some(i=>!i.done);
  /* Seznami drugih parov nimajo ključev; cene jim osvežuje urnik. */
  const auto=!keys.gh&&!!lastRun.auto;$('pkeys').hidden=auto;if(auto){$('pst').textContent='Cene se osvežijo same, čez dan približno na dve uri.';$('pst').hidden=false}}
setInterval(()=>{if(wait)drawFind()},5000);
const RUN='https://api.github.com/repos/unclebob-cmyk/najin-nakup/actions/workflows/cene.yml/dispatches';
$('pfind').onclick=async()=>{if(wait)return;if(!keys.gh)return openKeys();
  const say=t=>{wait=null;drawFind();$('pst').textContent=t;$('pst').hidden=false},names=[...new Map(items.filter(i=>!i.done&&/\p{L}{2}/u.test(str(i.name))).map(i=>[key(i.name),str(i.name).slice(0,80)])).values()].slice(0,40);
  wait={at:Date.now()};drawFind();
  try{if(boxId)await Promise.race([fs.doc('homes/'+boxId+'/meta/list').set({j:JSON.stringify(names),at:Date.now()}),new Promise((_,no)=>setTimeout(()=>no(Error('timeout')),10000))]);
    const r=await fetch(RUN,{method:'POST',headers:{authorization:'Bearer '+keys.gh,accept:'application/vnd.github+json','content-type':'application/json'},body:'{"ref":"main"}'});
    if([401,403,404].includes(r.status)){say('GitHub je ključ zavrnil. Preveri ga ali ustvari novega.');return openKeys()}if(!r.ok)throw Error('GitHub '+r.status)}
  catch(e){console.error(e);say('Iskanja ni bilo mogoče zagnati. Preveri internet in poskusi znova.')}};
function openKeys(){$('zgh').value=str(keys.gh);$('zcl').value=str(keys.cl);$('zbox').value=nice(clean(keys.box)||boxId||'');$('zerr').hidden=true;$('zdlg').showModal()}
$('pkeys').onclick=openKeys;
$('zf').onsubmit=e=>{e.preventDefault();const gh=$('zgh').value.trim(),cl=$('zcl').value.trim(),raw=$('zbox').value.trim(),box=clean(raw),bad=!/^(github_pat_|ghp_)\w{20,}$/.test(gh)?'Ključ za GitHub se začne z github_pat_. Preveri, ali je kopiran v celoti.':cl&&!/^sk-ant-[\w-]{20,}$/.test(cl)?'Ključ za Claude se začne s sk-ant-. Preveri, ali je kopiran v celoti.':raw&&!box?'Koda nabiralnika ima 16 črk in številk.':box&&box===home?'To je koda vajinega seznama. Vpiši kodo nabiralnika.':cl&&!box?'Za Hofer vpiši še kodo nabiralnika.':'';
  $('zerr').hidden=!bad;$('zerr').textContent=bad;if(bad)return;db.doc('meta/zagon').set({gh,cl,box});$('zdlg').close();toast('Shranjeno za oba telefona.')};
function drawShop(){
  drawFind();
  const t=today(),active=cats.filter(k=>k.o.some(o=>o.b>=t)),P=active.length||prices.length||mine.length?plan():{got:[],like:[],none:[]},L=[];
  for(const [id,n] of SHOPS){const g=P.got.filter(x=>x.o.s===id);if(g.length){L.push({k:'h-'+id,h:n,s:id,sum:g.reduce((a,x)=>a+x.o.c,0)});g.forEach(x=>L.push({k:x.i.id,...x}))}}
  if(P.like.length){L.push({k:'h-like',h:'Druge možnosti'});P.like.forEach(x=>L.push({k:x.i.id+'-l',...x}))}
  $('prow').replaceChildren(...L.map(x=>{const li=el('li');if(x.h){li.className='h';if(x.s)li.style.cssText=`--c:${shop(x.s)[2]};--i:${ink(shop(x.s)[2])}`;li.append(el('h3',x.s?'':'o',x.h));if(x.sum)li.append(el('span',0,eur(x.sum)));return li}
    const b=el('button'),d=el('span','tx');b.append(itemPic(el('span','pic'),x.i.name,x.i.cat));d.append(el('b',0,str(x.i.name)),el('small',0,x.o?x.o.n+(terms(x.o)?', '+terms(x.o):''):x.b?'Na voljo v trgovini '+shop(x.b.s)[1]:count(x.n,'podobna ponudba','podobni ponudbi','podobne ponudbe','podobnih ponudb')));b.append(d);if(x.o||x.b)b.append(priceEl(x.o||x.b));b.onclick=()=>openPick(x.i.id);li.append(b);return li}));
  /* Vsota velja za po eno pakiranje, ker količine na seznamu niso vedno v enakih enotah kot v trgovini. */
  const G=P.got,sum=G.reduce((a,x)=>a+x.o.c,0),less=G.reduce((a,x)=>a+(x.o.r?x.o.r-x.o.c:0),0);$('psum').hidden=!G.length;
  $('psum').firstElementChild.textContent=eur(sum);txt($('psum').children[1],less>=.01?'prihranek '+eur(less):'');$('psum').lastElementChild.textContent='Po eno pakiranje. Cena je najdena za '+things(G.length)+'.';
  $('pnone').hidden=!L.length||!P.none.length;$('pnone').textContent='Še brez cene: '+P.none.map(i=>str(i.name)).join(', ')+'.';
  $('plan').hidden=!L.length;$('pgo').hidden=$('pmax').hidden=!P.got.length;$('noplan').hidden=!!L.length;
  const [a,b]=!active.length&&!prices.length&&!mine.length?['Kje je ta teden ceneje?','Ko bodo cene prebrane, bosta tu videla, kje je katera stvar z vajinega seznama cenejša.']:items.some(i=>!i.done)?['Za ta seznam še ni cen.',keys.gh?'Tapni »Poišči cene« in v nekaj minutah se pokažejo tukaj.':lastRun.auto?'Za nove stvari se cene preberejo ob naslednjem osveževanju.':'Dodaj katalog trgovine in aplikacija bo poiskala, kaj s seznama je v akciji.']:['Seznam je prazen.','Ko nanj kaj dodata, tukaj vidita, kje je to ceneje.'];
  $('noplan').querySelector('h2').textContent=a;$('noplan').querySelector('p').textContent=b;
  [...$('pmax').children].forEach(b=>b.setAttribute('aria-pressed',+b.dataset.n===most));
  $('mrow').replaceChildren(...mine.map(o=>{const li=el('li'),b=el('button'),d=el('span','tx');d.append(mark(el('span','st'),o.s),el('b',0,o.n),el('small',0,terms(o)));b.append(d,priceEl(o));b.onclick=()=>openOwn(o.n,o.s);li.append(b);return li}));
  $('srow').replaceChildren(...SHOPS.map(([id,n])=>{const li=el('li'),b=el('button'),d=el('span','tx'),K=active.filter(k=>k.s===id),c=K.reduce((s,k)=>s+k.o.filter(o=>o.b>=t).length,0),end=K.map(k=>k.to).sort().pop(),W=prices.filter(p=>p.s===id).sort((a,b)=>b.at-a.at)[0],nak=!!W&&box[id]?.at===W.at,no=lacks(id),old=W&&Date.now()-W.at>(id==='hofer'?7:2)*864e5;
    d.append(mark(el('span','st'),id),el('small',0,W&&!K.length?(old?'Cene niso osvežene od ':(nak?'Cene prek Nakupka, ':'Spletne cene, '))+when(W.at):K.length?count(c,'znižanje','znižanji','znižanja','znižanj')+', velja do '+day(end)+(W?(nak?', cene prek Nakupka ':', spletne cene ')+when(W.at):''):'Ni veljavnega kataloga'));if(no)d.append(el('small',0,no));b.append(d,el('span','link',K.length?'Uredi':W?'Dodaj katalog':'Dodaj'));b.setAttribute('aria-label',(K.length?'Uredi katalog ':'Dodaj katalog ')+n);b.onclick=()=>openCat(id);li.append(b);return li}))}
[['1','Ena trgovina'],['2','Dve'],['0','Najceneje']].forEach(([n,t])=>{const b=el('button',0,t);b.dataset.n=n;b.onclick=()=>{most=+n;try{localStorage.setItem('nn-most',n)}catch{}drawShop()};$('pmax').append(b)});
const slim=o=>({n:o.n,c:o.c,r:o.r||0,x:o.x,b:o.b});
/* Zapiše trgovine na seznam; razveljavitev vrne prejšnje. */
const assign=(L,msg)=>{const old=L.map(([i])=>[i.id,{s:i.s??'',o:i.o??null}]),put=(id,d)=>save(id,()=>db.doc('items/'+id).update(d));
  return Promise.all(L.map(([i,o])=>put(i.id,o?{s:o.s,o:slim(o)}:{s:usual(i.name),o:null}))).then(r=>r.every(Boolean)&&toast(msg,()=>old.forEach(x=>put(...x))))};
$('pgo').onclick=()=>{const G=plan().got,rest=items.filter(i=>!i.done&&i.o&&!G.some(x=>x.i.id===i.id));setSort(true);go('list');scrollTo(0,0);assign([...G.map(x=>[x.i,x.o]),...rest.map(i=>[i,null])],'Seznam je razporejen po trgovinah.')};
function openPick(id){const i=items.find(x=>x.id===id);if(!i)return;picking=id;const f=find(i.name),btn=o=>{const li=el('li'),b=el('button'),d=el('span','tx');d.append(mark(el('span','st'),o.s),el('b',0,o.n),el('small',0,terms(o)));b.append(d,priceEl(o));if(o.u&&!/^1 /.test(o.p))b.lastChild.append(el('small',0,eur(o.u.v)+'/'+o.u.u));b.onclick=()=>{$('odlg').close();const n=items.find(x=>x.id===picking);if(n)assign([[n,o]],str(n.name)+': '+shop(o.s)[1])};li.append(b);return li};
  $('oname').textContent=str(i.name);const H=t=>{const li=el('li');li.append(el('h3',0,t));return li};
  $('orow').replaceChildren(...f.hit.map(btn),...(f.like.length?[H('Podobno'),...f.like.slice(0,20).map(btn)]:[]));$('onone').hidden=!shopOf(i);$('oown').onclick=()=>{$('odlg').close();openOwn(i.name)};$('odlg').showModal();$('odlg').scrollTop=0}
$('onone').onclick=()=>{$('odlg').close();const i=items.find(x=>x.id===picking);if(i)save(i.id,()=>db.doc('items/'+i.id).update({s:'',o:null}))};
const setSort=v=>{byShop=v;try{localStorage.setItem('nn-sort',v?'shop':'')}catch{}render()};
[...$('sort').children].forEach(b=>b.onclick=()=>setSort(b.dataset.by==='shop'));
try{byShop=localStorage.getItem('nn-sort')==='shop';most=+localStorage.getItem('nn-most')||0}catch{}

/* Branje kataloga: strani PDF se narišejo na telefonu in posamično pošljejo umetni inteligenci. */
const kmsg=(t,bad)=>{$('kst').textContent=t||'';$('kst').hidden=!t;$('kst').classList.toggle('err',!!bad)};
function openCat(id){kshop=id;const s=shop(id);$('kname').textContent='Katalog: '+s[1];$('klink').href=s[3];$('klink').textContent='Odpri stran trgovine '+s[1];$('kfile').value='';readO=null;kmsg(AI?.key?'':'Umetna inteligenca ni vklopljena.',true);$('kscan').hidden=!AI?.key;$('kres').hidden=true;drawKat();$('kdlg').showModal();$('kdlg').scrollTop=0}
function drawKat(){const K=cats.filter(k=>k.s===kshop&&k.o.some(o=>o.b>=today()));$('khave').replaceChildren(...K.map(k=>{const li=el('li'),b=el('button','link','Izbriši');li.append(el('span',0,`Od ${day(k.from)} do ${day(k.to)}, ${count(k.o.length,'izdelek','izdelka','izdelki','izdelkov')}`),b);
  b.onclick=()=>{db&&fs.doc('homes/'+home+'/meta/'+k.id).get().then(d=>{const old=d.data();save(k.id,()=>db.doc('meta/'+k.id).delete()).then(ok=>{if(ok){li.remove();old&&toast('Katalog je izbrisan.',()=>save(k.id,()=>db.doc('meta/'+k.id).set(old)))}})}).catch(bad)};return li}))}
const jpg=c=>{const d=c.toDataURL('image/jpeg',.82).split(',')[1];c.width=c.height=0;return d};
const SIDE=1800,MAXP=80;
async function sheets(files){const out=[];
  for(const f of files)if(f.type==='application/pdf'||/\.pdf$/i.test(f.name)){
    const L=await import('./lib/pdf.min.mjs');L.GlobalWorkerOptions.workerSrc=new URL('lib/pdf.worker.min.mjs',document.baseURI).href;
    const doc=await L.getDocument({data:await f.arrayBuffer(),isEvalSupported:false}).promise;
    for(let n=1;n<=doc.numPages;n++){const pg=await doc.getPage(n),v=pg.getViewport({scale:1}),two=v.width>v.height*1.15?2:1;
      /* Dvojno stran razdeli na pol, da ostane drobni tisk berljiv. */
      for(let h=0;h<two;h++)out.push(async()=>{const w=v.width/two,k=SIDE/Math.max(w,v.height),c=el('canvas');c.width=Math.round(w*k);c.height=Math.round(v.height*k);
        await pg.render({canvasContext:c.getContext('2d'),viewport:pg.getViewport({scale:k,offsetX:-h*w*k}),background:'#fff'}).promise;pg.cleanup();return jpg(c)})}}
  else out.push(async()=>{const im=new Image(),u=URL.createObjectURL(f);try{im.src=u;await im.decode();const k=Math.min(1,SIDE/Math.max(im.naturalWidth,im.naturalHeight)),c=el('canvas');c.width=Math.round(im.naturalWidth*k);c.height=Math.round(im.naturalHeight*k);c.getContext('2d').drawImage(im,0,0,c.width,c.height);return jpg(c)}finally{URL.revokeObjectURL(u)}});
  return out}
$('kfile').onchange=async e=>{const files=[...e.target.files];e.target.value='';if(!files.length||job)return;if(!navigator.onLine)return kmsg('Za branje kataloga potrebuješ internet.',true);
  const me=job={},stop=()=>job!==me,name=shop(kshop)[1];$('kdlg').dataset.busy=1;$('kscan').hidden=true;$('kres').hidden=true;kmsg('Odpiram katalog …');wake();let fatal=null,lost=0,done=0;
  try{const f=await lib('ai.js','NakupAI'),S=await sheets(files);if(stop())return;if(S.length>MAXP)throw Error('toolong');
    const R=[];let next=0,turn=Promise.resolve();const say=()=>stop()||kmsg(`Prebranih ${done} od ${S.length} strani. Pusti aplikacijo odprto.`);say();
    await Promise.all(Array.from({length:4},async()=>{while(next<S.length&&!fatal&&!stop()){const n=next++;
      try{const img=await(turn=turn.catch(()=>{}).then(S[n]));for(let i=0;;i++)try{if(stop())return;R[n]=await f.page(cfg,AI,name,today(),img);break}catch(x){console.error(x);const m=str(x?.message);
          if(/app.?check|recaptcha|401|403|402|billing|credit/i.test(m)){fatal=x;return}if(i){lost++;break}await new Promise(r=>setTimeout(r,/429|quota|exhausted/i.test(m)?8000:1500))}}
      catch(x){console.error(x);lost++}
      done++;say()}}));
    if(stop())return;if(fatal)throw fatal;
    const seen=new Set(),O=R.flatMap(r=>Array.isArray(r?.o)?r.o:[]).map(cleanO).filter(o=>{if(!o)return false;const k=key(o.n)+o.p+o.c;return!seen.has(k)&&seen.add(k)}).slice(0,900);
    if(!O.length)throw Error(lost?'pages':'none');
    const D=R.filter(r=>r&&iso(r.a)&&iso(r.b)&&r.a<=r.b),c={};D.forEach(r=>c[r.a+r.b]=(c[r.a+r.b]||0)+1);const top=Object.keys(c).sort((a,b)=>c[b]-c[a])[0];
    readO=O;$('kfrom').value=top?top.slice(0,10):today();$('kto').value=top?top.slice(10):'';$('kres').hidden=false;
    kmsg(`Najdeno: ${count(O.length,'izdelek','izdelka','izdelki','izdelkov')}.`+(lost?` Neprebrane strani: ${lost}.`:'')+(top?' Preveri datuma in shrani.':' Datuma nisem našel, vpiši ga in shrani.'));$('ksave').scrollIntoView({block:'nearest'})}
  catch(x){if(stop())return;console.error(x);const m=str(x?.message);$('kscan').hidden=false;kmsg(m==='toolong'?`Naenkrat lahko prebereš največ ${MAXP} strani.`:m==='none'?'V tej datoteki ni bilo mogoče najti izdelkov s ceno.':m==='pages'?'Strani ni bilo mogoče prebrati. Preveri internet in poskusi znova.':/429|402|quota|exhausted|billing|credit/i.test(m)?'Umetna inteligenca je dosegla omejitev porabe. Poskusi pozneje.':/app.?check|recaptcha|401|403/i.test(m)?'Umetna inteligenca je zavrnila dostop. Preveri AI Logic in App Check v Firebase.':/password/i.test(m)?'PDF je zaklenjen z geslom.':'Kataloga ni bilo mogoče odpreti. Izberi PDF ali posnetke zaslona.',true)}
  finally{if(!stop()){job=null;delete $('kdlg').dataset.busy}if(!shown){doze()}}};
$('kdlg').addEventListener('close',()=>{job=null;readO=null;delete $('kdlg').dataset.busy});
$('kf').onsubmit=async e=>{e.preventDefault();if(!readO)return;const from=$('kfrom').value,to=$('kto').value;if(!iso(from)||!iso(to)||to<from)return kmsg('Končni datum mora biti za začetnim.',true);if(to<today())return kmsg('Ta katalog je že potekel.',true);
  const id='offers-'+kshop+'-'+uid(),s=kshop,o=readO,old=cats.filter(k=>k.to<today()||k.s===s&&k.from===from&&k.to===to);
  if(await save(id,()=>db.doc('meta/'+id).set({s,from,to,o,at:Date.now()}))){old.forEach(k=>save(k.id,()=>db.doc('meta/'+k.id).delete()));$('kdlg').close();toast(`${shop(s)[1]}: ${count(o.length,'izdelek','izdelka','izdelki','izdelkov')} iz kataloga.`)}};

/* ---- sinhronizacija: Firestore, ki hrani tudi kopijo za delo brez povezave ---- */
const AB='ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
const newCode=()=>[...crypto.getRandomValues(new Uint8Array(16))].map(b=>AB[b%32]).join('');
const nice=c=>c.replace(/(.{4})(?=.)/g,'$1-');
const clean=t=>{const s=String(t).split('#').pop().toUpperCase().replace(/[^A-Z0-9]/g,'');return s.length===16&&[...s].every(c=>AB.includes(c))?s:null};
const ls={get(k){try{return localStorage.getItem(k)}catch{return null}},set(k,v){try{v==null?localStorage.removeItem(k):localStorage.setItem(k,v)}catch{}}};
const standalone=navigator.standalone===true||matchMedia('(display-mode: standalone)').matches;
const ios=/iPhone|iPad|iPod/.test(navigator.userAgent)||(/Mac/.test(navigator.platform)&&navigator.maxTouchPoints>1);
let fs=null,auth=null,home=null;

const bad=e=>{console.error(e);toast(e?.code==='resource-exhausted'?'Dnevna omejitev baze je dosežena. Poskusi jutri.':'Sprememba ni shranjena. Poskusi znova.')};
/* Brez povezave se zapis potrdi šele pozneje, zato nanj ne čakamo. */
const wrap=code=>({
  doc:p=>{const r=fs.doc('homes/'+code+'/'+p),go=w=>{w.catch(bad);return Promise.resolve()};return{set:d=>go(r.set(d)),update:d=>go(r.update(d)),delete:()=>go(r.delete())}},
  collection:c=>fs.collection('homes/'+code+'/'+c)});

async function signIn(){
  if(!fs){firebase.initializeApp(cfg);auth=firebase.auth();fs=firebase.firestore();try{await fs.enablePersistence({synchronizeTabs:true})}catch(e){console.warn(e)}}
  const u=await new Promise(r=>{const off=auth.onAuthStateChanged(x=>{off();r(x)})});if(!u)await auth.signInAnonymously()}

let offT=null;
async function connect(code){
  home=code;$('pair').hidden=true;$('mycode').textContent=nice(code);items=store.get('items');cards=store.get('cards');render();
  try{await signIn()}catch(e){console.error(e);note('Za prvi zagon potrebuješ internet.');render();addEventListener('online',()=>connect(code),{once:true});return}
  db=wrap(code);
  const dead=e=>{console.error(e);note('Baza je zavrnila dostop. Preveri pravila v Firebase.');render()};
  const sub=(n,set)=>db.collection(n).onSnapshot({includeMetadataChanges:true},sn=>{
    if(n==='items'){if(sn.metadata.fromCache)offT||=setTimeout(()=>note('Brez povezave. Spremembe se uskladijo, ko bo internet spet na voljo.'),4000);else{clearTimeout(offT);offT=null;note()}}
    if(sn.metadata.fromCache&&sn.empty&&!live[n])return;
    live[n]=true;set(sn.docs.map(d=>({...d.data(),id:d.id})));render()},dead);
  sub('items',v=>store.set('items',items=v));sub('cards',v=>store.set('cards',cards=v));sub('history',v=>hist=new Map(v.map(h=>[h.id,h])));
  sub('meta',v=>{setCats(v.filter(r=>r.id.startsWith('offers-')));homeP=v.filter(r=>r.id.startsWith('prices-'));keys=v.find(r=>r.id==='zagon')||{};lastRun=v.find(r=>r.id==='run')||{};openBox(clean(keys.box)||clean(v.find(r=>r.id==='box')?.c));putPrices();setMine(v.filter(r=>r.id.startsWith('price-')));own=v.filter(r=>r.id.startsWith('recipe-'));drawRecs()});
}

/* ---- povezovanje telefonov ---- */
const perr=t=>{$('perr').hidden=!t;$('perr').textContent=t||''};
const copy=async t=>{try{await navigator.clipboard.writeText(t);toast('Koda je kopirana.')}catch{toast('Kopiranje ni uspelo. Kodo označi ročno.')}};
function pair(){
  $('pair').hidden=false;const c=clean(location.hash);
  if(!cfg){$('ptext').textContent='Aplikacija še ni povezana z bazo. V config.js manjkajo podatki projekta Firebase.';document.querySelectorAll('.go').forEach(e=>e.hidden=true);return}
  if(c)$('jcode').value=nice(c);
  const first=ios&&!standalone;$('pios').hidden=$('pskip').hidden=!first;document.querySelectorAll('.go').forEach(e=>e.hidden=first);
  if(first&&c){$('pcode').hidden=false;$('pcode').querySelector('.code').textContent=nice(c);$('pcopy').onclick=()=>copy(nice(c))}
}
$('pskip').onclick=()=>{$('pskip').hidden=$('pios').hidden=true;document.querySelectorAll('.go').forEach(e=>e.hidden=false)};
const enter=c=>{ls.set('nn-home',c);history.replaceState(null,'',location.pathname);return connect(c)};
let busy=false;const once=async f=>{if(busy)return;busy=true;perr();try{await f()}catch(e){console.error(e);perr(e?.code==='permission-denied'?'Baza je zavrnila dostop. Preveri pravila v Firebase.':'Povezava ni uspela. Preveri internet in poskusi znova.')}finally{busy=false}};
$('pnew').onclick=()=>once(async()=>{await signIn();const c=newCode();
  await Promise.race([fs.doc('homes/'+c+'/meta/info').set({at:Date.now()}),new Promise((_,no)=>setTimeout(()=>no(Error('timeout')),12000))]);await enter(c);$('ldlg').showModal()});
$('pj').onsubmit=e=>{e.preventDefault();const c=clean($('jcode').value);if(!c)return perr('Koda ima 16 črk in številk. Preveri, ali je prepisana v celoti.');
  once(async()=>{await signIn();const s=await fs.doc('homes/'+c+'/meta/info').get({source:'server'});if(!s.exists)return perr('Seznama s to kodo ni. Preveri kodo na prvem telefonu.');await enter(c)})};
$('link').onclick=()=>$('ldlg').showModal();
$('lcopy').onclick=()=>copy(nice(home));
const invite=()=>location.origin+location.pathname+'#'+home;
$('lshare').onclick=async()=>{const text='Najin nakup: odpri povezavo in namesti aplikacijo. Koda: '+nice(home);
  if(navigator.share)try{await navigator.share({title:'Najin nakup',text,url:invite()});return}catch(e){if(e.name==='AbortError')return}
  try{await navigator.clipboard.writeText(text+'\n'+invite());toast('Povabilo je kopirano.')}catch{toast('Pošlji kodo in naslov te strani ročno.')}};
let sure=0;$('leave').onclick=()=>{if(Date.now()-sure>4000){sure=Date.now();$('leave').textContent='Tapni še enkrat za odklop';setTimeout(()=>$('leave').textContent='Odklopi ta telefon',4000);return}
  ['nn-home','nn-items','nn-cards'].forEach(k=>ls.set(k,null));location.reload()};
let ask=null;addEventListener('beforeinstallprompt',e=>{e.preventDefault();ask=e;$('install').hidden=false});
$('install').onclick=async()=>{await ask?.prompt();ask=null;$('install').hidden=true};

{const t=ls.get('nn-tab');go(['cards','rec','shop'].includes(t)?t:'list')}
drawRecs();
/* Nova različica se prikaže takoj, razen če kdo ravno kaj piše. */
if('serviceWorker'in navigator&&navigator.serviceWorker.controller)navigator.serviceWorker.addEventListener('controllerchange',()=>{if(!document.querySelector('dialog[open]')&&!$('new').value&&!timers.length)location.reload()});
if('serviceWorker'in navigator)navigator.serviceWorker.register('sw.js').then(r=>{
  /* Telefon aplikacijo pogosto le obudi iz ozadja, zato novo različico preverimo ob vsakem prikazu. */
  document.addEventListener('visibilitychange',()=>document.hidden||r.update().catch(()=>{}))}).catch(console.warn);
navigator.storage?.persist?.().catch(()=>{});
const saved=clean(ls.get('nn-home')||'');if(saved&&cfg)connect(saved);else pair();
}
