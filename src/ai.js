/* Vir za lib/ai.js. Gradnja (firebase 13.5.0): npx esbuild src/ai.js --bundle --minify --format=iife --outfile=lib/ai.js */
import {initializeApp} from 'firebase/app';
import {initializeAppCheck,ReCaptchaEnterpriseProvider} from 'firebase/app-check';
import {getAI,getGenerativeModel,GoogleAIBackend,Schema} from 'firebase/ai';

const list=d=>Schema.array({items:Schema.string(),description:d});
const schema=Schema.object({properties:{
  t:Schema.string({description:'Ime jedi. Prazno, če prošnja ni za jed.'}),
  m:Schema.integer({description:'Skupni čas v minutah'}),
  p:Schema.integer({description:'Število oseb'}),
  s:list('Sestavine, vsaka posebej, npr. "500 g mleto meso", "2 žlici ~olje"'),
  d:list('Koraki postopka')}});
const RULES=`Si izkušen kuhar in pišeš recepte v slovenščini za domačo kuhinjo v Sloveniji.
Uporabnik napiše, kaj bi jedel. Vrni en preverjen, izvedljiv recept, ki upošteva vse njegove želje, omejitve in alergije. Če ne pove drugače, je za 4 osebe.
Sestavine: najprej količina, nato enota, nato ime v imenovalniku ednine ali množine, kakor bi ga zapisal na nakupovalni seznam, npr. "500 g mleto meso", "2 pločevinki pelati", "3 jajca", "2 dl sladka smetana".
Dovoljene enote: g, kg, ml, dl, l, žlica, žlička, strok, ščepec, pločevinka, vrečka, kozarec, lonček, šopek, zavitek, rezina; kose napiši samo s številom. Brez opomb v oklepajih.
Pred ime osnovne zaloge (sol, poper, olje, kis, začimbe, malo moke ali sladkorja) daj znak ~, npr. "2 žlici ~oljčno olje", "~sol".
Vse sestavine iz postopka morajo biti na seznamu sestavin. Izberi, kar se dobi v običajni slovenski trgovini.
Postopek: 3 do 8 kratkih korakov brez številk, s temperaturami in časi. Pri mesu, ribah in jajcih navedi, kdaj so varno pečeni.
Če prošnja ni povezana s hrano, vrni prazno ime in prazna seznama.`;

let model=null;
window.NakupAI=async(cfg,ai,wish)=>{
  if(!model){const app=initializeApp(cfg,'ai');
    initializeAppCheck(app,{provider:new ReCaptchaEnterpriseProvider(ai.key),isTokenAutoRefreshEnabled:true});
    model=getGenerativeModel(getAI(app,{backend:new GoogleAIBackend()}),{model:ai.model,systemInstruction:RULES,
      generationConfig:{responseMimeType:'application/json',responseSchema:schema,maxOutputTokens:4096}},{timeout:45000})}
  return JSON.parse((await model.generateContent(wish)).response.text())};
