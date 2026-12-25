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
const key=n=>norm(n).replace(/[^a-z0-9]+/g,'-').replace(/^-|-$/g,'').slice(0,80)||'x';
const UN='(?:x|kg|g|dag|dkg|l|dl|ml|kom|kos|kosa|kosi|kosov|zavitek|zavitka|zavitki|paket|paketa|paketi|steklenic\\w*|vre[cč]k\\w*)';
const parse=t=>{t=t.trim().replace(/\s+/g,' ');let m;
  if(m=t.match(new RegExp('^(\\d+(?:[.,]\\d+)?\\s?'+UN+'?)\\s+(.+)$','i')))return{name:m[2],qty:m[1].replace(/\s?x$/i,'')};
  if(m=t.match(new RegExp('^(.+?)\\s+(x?\\s?\\d+(?:[.,]\\d+)?\\s?'+UN+'?)$','i')))return{name:m[1],qty:m[2].replace(/\s?x\s?/i,'')};
  return{name:t,qty:''}};

/* ---- stanje ---- */
let db=null,items=[],cards=[],hist=new Map(),live={items:false,cards:false},canWrite=true,editing=null,cediting=null,shown=null;
const DEF=['Mleko','Kruh','Jajca','Maslo','Banane','Jogurt','Sir','Testenine','Kava','Paradižnik','Toaletni papir'];
const store={get(k){try{return JSON.parse(localStorage.getItem('nn-'+k))||[]}catch{return[]}},set(k,v){try{localStorage.setItem('nn-'+k,JSON.stringify(v))}catch{}}};
const str=v=>v==null?'':String(v);
const note=t=>{$('note').hidden=!t;$('note').firstElementChild.textContent=t||''};
let tt;const toast=(t,undo)=>{const b=$('toast');b.firstElementChild.textContent=t;const u=b.lastElementChild;u.hidden=!undo;u.onclick=()=>{b.hidePopover();undo?.()};
  if(b.matches(':popover-open'))b.hidePopover();b.showPopover();clearTimeout(tt);tt=setTimeout(()=>b.matches(':popover-open')&&b.hidePopover(),undo?6000:3500)};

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
const TICK='<svg width="18" height="18" fill="none" stroke="currentColor" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"><path d="m3 10 4 4 8-10"/></svg>';
const mkRow=x=>{
  if(x.h){const li=el('li');if(x.h==='done'){li.className='gone';li.append(el('h2',0,'V vozičku'));const b=el('button','link','Počisti kupljeno');b.onclick=clearDone;li.append(b)}else li.append(el('h2',0,x.t));return li}
  const li=el('li','item'),b=el('button','tick'),m=el('button','more');b.setAttribute('role','checkbox');
  const box=el('span','box');box.innerHTML=TICK;b.append(box,el('span','nm'),el('span','qty'));
  m.innerHTML='<svg width="22" height="22" fill="currentColor"><circle cx="4" cy="11" r="2"/><circle cx="11" cy="11" r="2"/><circle cx="18" cy="11" r="2"/></svg>';
  b.onclick=()=>toggle(x.k);m.onclick=()=>openEdit(x.k);li.append(b,m);return li};
const upRow=(li,x)=>{if(x.h)return;const i=x.i;li.classList.toggle('on',!!i.done);const b=li.firstChild;b.setAttribute('aria-checked',!!i.done);
  const n=b.children[1],y=b.children[2];if(n.textContent!==str(i.name))n.textContent=str(i.name);if(y.textContent!==str(i.qty))y.textContent=str(i.qty);y.hidden=!i.qty;li.lastChild.setAttribute('aria-label','Uredi '+str(i.name))};
const plural=n=>n%100===1?'stvar':'stvari';
const ink=c=>{const n=parseInt(c.slice(1),16),f=v=>(v/=255)<=.03928?v/12.92:((v+.055)/1.055)**2.4;const L=.2126*f(n>>16)+.7152*f(n>>8&255)+.0722*f(n&255);return L>.24?'#1a1010':'#fff'};
const col=c=>/^#[0-9a-f]{6}$/i.test(c)?c:'#5a2a6b';
function render(){
  const open=items.filter(i=>!i.done),done=items.filter(i=>i.done).sort((a,b)=>(b.doneAt||0)-(a.doneAt||0)),L=[];
  for(const [id,t] of CATS){const g=open.filter(i=>(CATS.some(c=>c[0]===i.cat)?i.cat:'dru')===id).sort((a,b)=>(a.at||0)-(b.at||0));if(g.length){L.push({k:'h-'+id,h:id,t});g.forEach(i=>L.push({k:i.id,i}))}}
  if(done.length){L.push({k:'h-done',h:'done'});done.forEach(i=>L.push({k:i.id,i}))}
  sync($('rows'),L,mkRow,upRow);
  const ready=live.items||items.length;
  $('noitems').hidden=!live.items||items.length>0;
  $('sub').textContent=!ready?($('note').hidden?'Nalagam seznam …':'Seznam trenutno ni dosegljiv.'):open.length?`Še ${open.length} ${plural(open.length)} za kupiti`+(done.length?`, ${done.length} v vozičku`:''):done.length?'Vse je v vozičku':'Seznam je prazen';
  const have=new Set(open.map(i=>key(i.name))),fav=[...hist.values()].sort((a,b)=>(b.n||0)-(a.n||0)).map(h=>str(h.name));
  const seen=new Set(),S=[...fav,...DEF].filter(n=>{const k=key(n);return n&&!have.has(k)&&!seen.has(k)&&seen.add(k)}).slice(0,10);
  sync($('sug'),S.map(n=>({k:key(n),n})),x=>{const b=el('button');b.type='button';b.onclick=()=>addText(b.textContent);return b},(b,x)=>b.textContent=x.n);
  const C=[...cards].sort((a,b)=>str(a.name).localeCompare(str(b.name),'sl'));
  sync($('cards'),C.map(c=>({k:c.id,c})),x=>{const b=el('button','card');b.append(el('b'),el('span'));b.onclick=()=>openCard(x.k);return b},(b,{c})=>{b.style.background=col(c.color);b.style.color=ink(col(c.color));b.firstChild.textContent=str(c.name);b.lastChild.textContent=str(c.note)||str(c.number)});
  $('nocards').hidden=!live.cards||cards.length>0;
}

/* ---- seznam ---- */
function addText(t){
  const parts=t.replace(/(\d),(?=\d)/g,'$1\u0001').split(/[\n;,]/).map(s=>s.replace(/\u0001/g,',').trim()).filter(Boolean);
  const jobs=[];let last;
  for(const p of parts){let{name,qty}=parse(p);name=name[0].toUpperCase()+name.slice(1,80);const k=key(name),had=items.find(i=>key(i.name)===k);
    if(had){last=had.id;const ch={...(qty?{qty}:{}),...(had.done?{done:false,at:Date.now(),qty}:{})};if(Object.keys(ch).length)jobs.push([had.id,()=>db.doc('items/'+had.id).update(ch)])}
    else{const id=uid();last=id;const d={name,qty,cat:guess(name),done:false,at:Date.now()+jobs.length};jobs.push([id,()=>db.doc('items/'+id).set(d)])}}
  if(!jobs.length&&last){flash(last);toast('To je že na seznamu.');return Promise.resolve(true)}
  return Promise.all(jobs.map(j=>save(...j))).then(r=>{if(last)flash(last);return r.every(Boolean)})}
function flash(id){const e=[...$('rows').children].find(x=>x.dataset.k===id);if(!e)return;e.classList.remove('flash');void e.offsetWidth;e.classList.add('flash');e.onanimationend=()=>e.classList.remove('flash');e.scrollIntoView({block:'nearest'})}
$('add').onsubmit=async e=>{e.preventDefault();const i=$('new'),t=i.value;if(!t.trim())return;i.value='';if(!await addText(t)&&!i.value)i.value=t};
const remember=(i,plus)=>{const k=key(i.name),h=hist.get(k);return()=>db.doc('history/'+k).set({name:str(i.name),cat:str(i.cat)||'dru',n:Math.max(0,(h?.n||0)+plus)})};
function toggle(id){const i=items.find(x=>x.id===id);if(!i)return;const done=!i.done;
  save(id,()=>db.doc('items/'+id).update({done,doneAt:done?Date.now():0})).then(ok=>ok&&save('h'+key(i.name),remember(i,done?1:-1)))}
function clearDone(){const old=items.filter(i=>i.done);save('clear',async()=>{for(const i of old)await db.doc('items/'+i.id).delete()}).then(ok=>ok&&toast('Kupljeno je počiščeno.',()=>save('clear',async()=>{for(const i of old)await db.doc('items/'+i.id).set(strip(i))})))}
$('ecat').append(...CATS.map(([v,t])=>new Option(t,v)));
function openEdit(id){const i=items.find(x=>x.id===id);if(!i)return;editing=id;$('ename').value=str(i.name);$('eqty').value=str(i.qty);$('ecat').value=CATS.some(c=>c[0]===i.cat)?i.cat:'dru';$('edit').showModal()}
$('ef').onsubmit=e=>{e.preventDefault();const id=editing,i=items.find(x=>x.id===id),n=$('ename').value.trim();if(!n)return;$('edit').close();if(!i)return toast('Ta izdelek je medtem izbrisan.');
  const d={name:n,qty:$('eqty').value.trim(),cat:$('ecat').value};save(id,()=>db.doc('items/'+id).update(d)).then(ok=>ok&&d.cat!==i.cat&&save('h'+key(d.name),remember(d,0)))};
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
  J(s,num,{format:fmt,displayValue:false,height:fmt==='CODE128'&&num.length>16?70:52,width:2,margin:0,marginLeft:22,marginRight:22,background:'#ffffff',flat:true,valid:v=>ok=v});
  if(!ok)throw Error('invalid');
  const w=parseFloat(s.getAttribute('width')),h=parseFloat(s.getAttribute('height'));s.setAttribute('viewBox',`0 0 ${w} ${h}`);s.removeAttribute('width');s.removeAttribute('height');s.removeAttribute('style');s.setAttribute('class','one');s.setAttribute('shape-rendering','crispEdges');return s}
let lock=null;const wake=async()=>{try{lock||=await navigator.wakeLock.request('screen')}catch{}};
async function openCard(id){const c=cards.find(x=>x.id===id);if(!c)return;shown=id;const n=str(c.number),bg=col(c.color);
  $('sname').textContent=str(c.name);$('snote').textContent=str(c.note);$('shead').style.cssText=`background:${bg};color:${ink(bg)}`;$('num').textContent=/^\d{9,}$/.test(n)?n.replace(/(\d{4})(?=\d)/g,'$1 '):n;$('num').hidden=n.length>60;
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
$('cdel').onclick=()=>{const c=cards.find(x=>x.id===cediting);$('cedit').close();if(c)save(c.id,()=>db.doc('cards/'+c.id).delete()).then(ok=>ok&&toast('Kartica je izbrisana.',()=>save(c.id,()=>db.doc('cards/'+c.id).set(strip(c)))))};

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
document.querySelectorAll('dialog.sheet').forEach(d=>{let on;d.onpointerdown=e=>{on=e.target===d};d.onclick=e=>{if(on&&e.target===d)d.close()}});
$('show').addEventListener('close',()=>{shown=null;lock?.release().catch(()=>{});lock=null});
const go=t=>{document.body.dataset.tab=t;document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',b.dataset.go===t))};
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
  cleanSides=v=>(Array.isArray(v)?v:[]).map(x=>({n:str(x?.n).trim().slice(0,40),s:lines(x?.s).map(y=>y.trim().slice(0,120)).filter(Boolean).slice(0,15),d:str(x?.d).replaceAll('~','').slice(0,600)})).filter(x=>x.n&&x.s.length).slice(0,3),
  all=()=>[...own.map(r=>({id:r.id,own:true,t:str(r.t),k:'',g:'moji',p:+r.p||4,s:lines(r.s),d:lines(r.d),url:str(r.url),pr:cleanSides(r.pr)})).sort((a,b)=>a.t.localeCompare(b.t,'sl')),...(window.RECIPES||[])];
const STOP=new Set('nekaj kaj bi rad rada kuhal kuhala skuhal skuhala skuhati jedel jedla danes jutri recept recepta recepte kosilo vecerjo vecerja za ali in pa se mi me na po iz od brez dobrega dobro hitrega hitro sladkega lahkega zelim hocem prosim'.split(' '));
const stem=w=>{w=w.replace('piscanec','piscanc');return w.length>4?w.replace(/(ami|emi|ega|emu|em|om|imi|im|jo|ih|a|e|i|o|u)$/,''):w.length>3?w.replace(/[aeiou]$/,''):w};
const words=s=>norm(s).split(/[^a-z0-9]+/).filter(Boolean);
function search(q){const T=words(q).filter(w=>w.length>1&&!STOP.has(w)).map(stem).filter(w=>w.length>1);if(!T.length)return all();
  const hit=(s,t)=>words(s).some(w=>w.replace('piscanec','piscanc').startsWith(t));
  const S=all().map(r=>{let n=0,c=0;for(const t of T){const v=hit(r.t,t)?5:hit(r.k||'',t)?3:r.s.some(x=>!x.includes('~')&&hit(x,t))?2:0;if(v)c++;n+=v}return{r,n,c}}).filter(x=>x.c);
  const top=Math.max(0,...S.map(x=>x.c));return S.filter(x=>x.c===top).sort((a,b)=>b.n-a.n).map(x=>x.r)}
function drawRecs(){const q=$('rq').value.trim(),L=search(q).filter(r=>!tag||r.g.split(' ').includes(tag));
  sync($('recs'),L.map(r=>({k:r.id,r})),x=>{const li=el('li'),b=el('button');b.append(el('b'),el('span'));b.onclick=()=>openRec(x.k);li.append(b);return li},
    (li,{r})=>{const[b,s]=li.firstChild.children;b.textContent=r.t;s.textContent=(r.own?'Najin recept':r.m+' min')+', za '+r.p+(r.p===1?' osebo':r.p===2?' osebi':r.p<5?' osebe':' oseb')});
  drawAi(q);$('norec').hidden=L.length>0;$('norec').querySelector('h2').textContent=q?'Tega recepta še ni v zbirki.':'Tukaj še ni receptov.';$('rweb').hidden=!q;if(q&&AI?.key)$('norec').querySelector('p').textContent='Sestavi ga lahko umetna inteligenca z gumbom zgoraj. Lahko pa ga poiščeš na spletu in prekopiraš sestavine.';$('rweb').href='https://www.google.com/search?q='+encodeURIComponent('recept '+q)}
$('rq').oninput=()=>{$('raerr').hidden=true;drawRecs()};/* Zaviti oklepaji so nujni: vrnjeni false bi preklical vsako tipko. */
$('rq').onkeydown=e=>{if(e.key==='Enter')e.target.blur()};
$('rtags').append(...TAGS.map(([v,t])=>{const b=el('button',0,t);b.setAttribute('aria-pressed',v===tag);b.onclick=()=>{tag=v;[...$('rtags').children].forEach(x=>x.setAttribute('aria-pressed',x===b));drawRecs()};return b}));

/* Priloge za 4 osebe za recepte, ki svojih nimajo. */
const SIDES={riz:{n:'Riž',s:['300 g riž','~sol'],d:'Riž speri, da je voda bistra. Daj ga v dvakratno količino osoljene vode, zavri in pokritega na najnižjem ognju kuhaj 12 do 15 minut, da vpije vodo. Vmes ga ne mešaj. Odstavi, pokritega pusti še 5 minut in razrahljaj z vilicami.'},
  test:{n:'Testenine',s:['400 g testenine','~sol'],d:'Zavri velik lonec dobro osoljene vode. Testenine kuhaj minuto manj, kot piše na embalaži, in vmes premešaj. Pred odcejanjem prihrani skodelico vode. Zmešaj jih z omako in nekaj žlicami prihranjene vode, da se je oprimejo.'},
  pire:{n:'Pire krompir',s:['1 kg krompir','2 dl mleko','40 g maslo','~sol'],d:'Krompir olupi, nareži na enake kose in ga daj v hladno osoljeno vodo. Od vretja kuhaj 15 do 20 minut, da ga nož zlahka prebode. Odcedi, pusti minuto, da izpari, in pretlači. Dodaj maslo in po malem vroče mleko, da je pire gladek.'},
  pecen:{n:'Pečen krompir',s:['1 kg krompir','3 žlice ~oljčno olje','~rožmarin','~sol'],d:'Pečico segrej na 200 °C. Krompir nareži na enako velike krhlje, osuši in zmešaj z oljem, rožmarinom in soljo. Razporedi ga v eni plasti in peci 40 do 45 minut. Po 20 minutah ga obrni. Pripravljen je, ko je zunaj zlato rjav, znotraj pa mehak.'},
  kruh:{n:'Kruh',s:['1 bel kruh'],d:'Kruh nareži in po želji popeci.'},
  solata:{n:'Zelena solata',s:['1 zelena solata','2 žlici ~oljčno olje','1 žlica ~kis','~sol'],d:'Solato operi, osuši in tik pred serviranjem začini z oljem, kisom in soljo.'}};
const FULL=/(^| )(riz|testenin|spaget|makaron|rezanc|krompir|polent|kruh|njoki|tortilj|lepinj|bombet|toast|kas|jesprenj|listi|vlecen|moka za)/;
const sides=r=>{if(r.pr?.length)return r.pr;const g=r.g.split(' '),t=norm(r.t);
  if(r.ai||g.includes('sladko')||g.includes('juha')||/juha|solat|torta|kolac|sladoled|smuti/.test(t))return[];
  if(/omlet/.test(t))return[SIDES.kruh,SIDES.solata,SIDES.pecen];if(/sarma/.test(t)||/segedin|golaz/.test(t)&&!r.s.some(x=>FULL.test(norm(x))))return[SIDES.pire,SIDES.kruh,SIDES.pecen];
  if(r.s.some(x=>!/^\d+ zlic/.test(norm(x))&&FULL.test(norm(x))))return[];return[SIDES.riz,SIDES.test,SIDES.pire]};
let side=null;
const parts=()=>[...scaled(cur.s,cur.p,'j'),...(side?scaled(side.s,side.p||(Object.values(SIDES).includes(side)?4:cur.p),'p'):[])];
const scaled=(S,base,k)=>S.map(ing).filter(x=>x.name).map(x=>({...x,k,q:amt(x.n==null?null:x.n*people/base,x.u),b:amt(x.n==null?null:x.n*people/base,x.u,true)})).map((x,i)=>({...x,id:k+i}));
const chosen=()=>parts().filter(x=>off.get(x.id)??!x.basic);
const things=n=>{const m=n%100;return n+(m===1?' stvar':m===2?' stvari':m===3||m===4?' stvari':' stvari')};
function drawRec(){$('rp').textContent=people;$('rminus').disabled=people<2;
  $('ring').replaceChildren(...parts().flatMap(x=>{const li=el('li'),l=el('label'),c=el('input');c.type='checkbox';c.id='ring-'+x.id;c.checked=off.get(x.id)??!x.basic;c.onchange=()=>{off.set(x.id,c.checked);cta()};l.append(c,el('span',0,x.name),el('em',0,x.q));li.append(l);if(x.id!=='p0')return[li];const h=el('li');h.append(el('h3',0,'Priloga: '+side.n));return[h,li]}));cta()}
function drawSides(){const S=sides(cur);$('rside').hidden=!S.length;
  $('rsides').replaceChildren(...[null,...S].map((x,i)=>{const b=el('button',0,x?x.n:'Brez');b.id='rs'+i;b.setAttribute('aria-pressed',side===x);b.onclick=()=>{side=x;for(const k of off.keys())if(k[0]==='p')off.delete(k);drawSides();drawRec();$('rs'+i).focus({preventScroll:true})};return b}));
  $('rsteps').replaceChildren(...cur.d.map(t=>el('li',0,t)),...(side?.d?[el('li',0,'Priloga: '+side.d)]:[]))}
const cta=()=>{const n=chosen().length;$('rgo').disabled=!n;$('rgo').textContent=n?'Dodaj '+things(n)+' na seznam':'Označi, kaj potrebujeta'};
const openRec=id=>{const r=all().find(r=>r.id===id);if(r)showRec(r)};
function showRec(r){cur=r;people=cur.p;off=new Map();$('rname').textContent=cur.t;$('rmeta').textContent=cur.own?'Najin recept':cur.m+' minut. '+(cur.ai?'Sestavila ga je umetna inteligenca, zato pri alergijah preveri sestavine.':'Označi, česar doma nimata.');$('raiact').hidden=!cur.ai;$('rsave').disabled=false;$('rsave').textContent='Shrani med najine';
  side=null;drawSides();const ok=/^https:\/\//.test(cur.url||'');$('rlink').hidden=!ok;if(ok)$('rlink').href=cur.url;$('redit').hidden=!cur.own;drawRec();if(!$('rdlg').open)$('rdlg').showModal();$('rdlg').scrollTop=0}
$('rminus').onclick=()=>{if(people>1){people--;drawRec()}};$('rplus').onclick=()=>{if(people<30){people++;drawRec()}};
$('rgo').onclick=()=>{
  /* Iste sestavine se združijo s tistimi, ki so že na seznamu. */
  const M=new Map();for(const x of chosen()){const k=key(x.name),h=M.get(k);if(h)h.qty=plus(h.qty,x.b);else M.set(k,{name:x.name,qty:x.b})}
  const undo=[];let n=0;const jobs=[...M].map(([k,x])=>{const had=items.find(i=>key(i.name)===k);
    if(had){const old=strip(had),qty=had.done?x.qty:plus(str(had.qty),x.qty);undo.push([had.id,()=>db.doc('items/'+had.id).set(old)]);return[had.id,()=>db.doc('items/'+had.id).update({qty,done:false,...(had.done?{at:Date.now()}:{})})]}
    const id=uid(),d={name:x.name,qty:x.qty,cat:guess(x.name),done:false,at:Date.now()+n++};undo.push([id,()=>db.doc('items/'+id).delete()]);return[id,()=>db.doc('items/'+id).set(d)]});
  $('rdlg').close();Promise.all(jobs.map(j=>save(...j))).then(r=>r.every(Boolean)&&toast(cur.t+(side?' in '+side.n.toLowerCase():'')+': '+things(jobs.length)+' na seznamu.',()=>undo.forEach(j=>save(...j))))};

/* Umetna inteligenca: recept po želji, če je v config.js vpisan ključ. */
const AI=window.AI_CONFIG;let thinking=false,wish='',given=[];
function drawAi(q){$('rai').hidden=!AI?.key||!(q||thinking);$('rai').disabled=thinking;$('rai').textContent=thinking?'Sestavljam recept …':'Sestavi recept: '+q}
async function askAi(q,again){if(thinking)return;const fail=t=>{if(again&&$('rdlg').open)toast(t);else{$('raerr').textContent=t;$('raerr').hidden=false}};
  if(!navigator.onLine)return fail('Za nov recept potrebuješ internet.');
  if(!again)given=[];wish=q;thinking=true;$('raerr').hidden=true;$('rother').disabled=true;$('rother').textContent=again?'Sestavljam …':'Predlagaj drugačnega';drawAi(q);
  try{const f=await lib('ai.js','NakupAI'),r=await f(cfg,AI,q.slice(0,200)+(given.length?'\n\nPredlagaj drugačno jed ali izvedbo, kot so bile te: '+given.join(', '):''));
    const s=lines(r?.s).map(x=>x.trim().slice(0,120)).filter(Boolean).slice(0,40),t=str(r?.t).trim().slice(0,80);
    if(!t||!s.length)fail('Iz tega ne znam sestaviti recepta. Napiši jed ali sestavine.');
    else if(again&&!$('rdlg').open);
    else{given.push(t);showRec({id:'ai',ai:true,t,k:'',g:'',m:Math.max(1,Math.round(+r.m)||30),p:Math.min(30,Math.max(1,Math.round(+r.p)||4)),s,pr:cleanSides(r.pr),d:lines(r.d).map(x=>x.replace(/^\d+[.)]\s+/,'').replaceAll('~','').slice(0,1000)).slice(0,20)})}}
  catch(e){console.error(e);const m=str(e?.message);fail(/429|402|quota|exhausted|billing|credit/i.test(m)?'Umetna inteligenca je dosegla omejitev porabe. Poskusi pozneje.':/app.?check|recaptcha|401|403/i.test(m)?'Umetna inteligenca je zavrnila dostop. Preveri AI Logic in App Check v Firebase. ('+m.slice(0,160)+')':'Recepta ni bilo mogoče sestaviti. Poskusi znova.')}
  finally{thinking=false;$('rother').disabled=false;$('rother').textContent='Predlagaj drugačnega';drawAi($('rq').value.trim())}}
$('rai').onclick=()=>askAi($('rq').value.trim());$('rother').onclick=()=>askAi(wish,true);
$('rsave').onclick=async()=>{const c=cur,id='recipe-'+uid(),b=$('rsave');b.disabled=true;
  if(await save(id,()=>db.doc('meta/'+id).set({t:c.t,p:c.p,s:c.s,d:c.d,pr:c.pr||[],url:'',at:Date.now()}))){if(cur===c)b.textContent='Shranjeno'}else b.disabled=false};

/* Najini recepti so v zbirki "meta", ki jo pravila v Firebase že dovolijo. */
function openRed(r,name){recEd=r?.id||null;$('rtitle').textContent=r?'Uredi recept':'Nov recept';$('rn').value=r?.t||name||'';$('rpp').value=r?.p||4;$('ri').value=(r?.s||[]).join('\n');$('rd').value=(r?.d||[]).join('\n');$('ru').value=r?.url||'';$('rdel').hidden=!r;$('redlg').showModal()}
$('newrec').onclick=()=>openRed();$('radd').onclick=()=>openRed(null,$('rq').value.trim());$('redit').onclick=()=>{$('rdlg').close();openRed(cur)};
const split=v=>v.split('\n').map(s=>s.trim()).filter(Boolean);
$('rf').onsubmit=async e=>{e.preventDefault();const s=split($('ri').value),n=$('rn').value.trim(),t=n&&n[0].toUpperCase()+n.slice(1);if(!t||!s.length)return;const id=recEd||'recipe-'+uid(),r={t,p:Math.min(30,Math.max(1,Math.round(+$('rpp').value)||4)),s,pr:cleanSides(own.find(x=>x.id===id)?.pr),d:split($('rd').value).map(x=>x.replace(/^\d+[.)]\s+/,'')),url:$('ru').value.trim(),at:Date.now()};
  if(await save(id,()=>db.doc('meta/'+id).set(r))){own=[...own.filter(x=>x.id!==id),{...r,id}];$('redlg').close();$('rq').value='';drawRecs();openRec(id)}};
$('rdel').onclick=()=>{const r=own.find(x=>x.id===recEd);$('redlg').close();if(r)save(r.id,()=>db.doc('meta/'+r.id).delete()).then(ok=>ok&&toast('Recept je izbrisan.',()=>save(r.id,()=>db.doc('meta/'+r.id).set(strip(r)))))};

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
  sub('meta',v=>{own=v.filter(r=>r.id.startsWith('recipe-'));drawRecs()});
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

{const t=ls.get('nn-tab');go(['cards','rec'].includes(t)?t:'list')}
drawRecs();
/* Nova različica se prikaže takoj, razen če kdo ravno kaj piše. */
if('serviceWorker'in navigator&&navigator.serviceWorker.controller)navigator.serviceWorker.addEventListener('controllerchange',()=>{if(!document.querySelector('dialog[open]')&&!$('new').value)location.reload()});
if('serviceWorker'in navigator)navigator.serviceWorker.register('sw.js').then(r=>{
  /* Telefon aplikacijo pogosto le obudi iz ozadja, zato novo različico preverimo ob vsakem prikazu. */
  document.addEventListener('visibilitychange',()=>document.hidden||r.update().catch(()=>{}))}).catch(console.warn);
navigator.storage?.persist?.().catch(()=>{});
const saved=clean(ls.get('nn-home')||'');if(saved&&cfg)connect(saved);else pair();
}
