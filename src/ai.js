/* Vir za lib/ai.js. Gradnja (firebase 13.5.0): npx esbuild src/ai.js --bundle --minify --format=iife --outfile=lib/ai.js */
import {initializeApp} from 'firebase/app';
import {initializeAppCheck,ReCaptchaEnterpriseProvider} from 'firebase/app-check';
import {getAI,getGenerativeModel,GoogleAIBackend,Schema} from 'firebase/ai';

const list=d=>Schema.array({items:Schema.string(),description:d});
const schema=Schema.object({properties:{
  ime_jedi:Schema.string({description:'Ime jedi. Prazno, če prošnja ni za jed.'}),
  stevilo_oseb:Schema.integer({description:'Za koliko oseb so količine. 4, če uporabnik ne pove drugače.'}),
  cas_v_minutah:Schema.integer({description:'Skupni čas priprave in kuhanja v minutah'}),
  sestavine:list('Vsaka sestavina posebej, npr. "500 g mleto meso", "3 jajca", "2 žlici ~oljčno olje", "~sol"'),
  postopek:list('Koraki v velelniku, npr. "Čebulo sesekljaj in jo zlato prepraži."'),
  priloge:Schema.array({description:'Natanko 3 različne priloge, najprimernejša prva. Prazno, če jed prilogo že vsebuje ali je ne potrebuje.',items:Schema.object({properties:{
    ime_priloge:Schema.string({description:'Kratko ime, npr. "Riž" ali "Pire krompir"'}),
    sestavine_priloge:list('Samo sestavine priloge, v enaki obliki kot pri jedi, npr. "300 g riž"'),
    priprava:Schema.string({description:'Priprava priloge v dveh do štirih stavkih, z razmerjem vode, časom in znakom, da je pripravljena'})}})})}});
const RULES=`Si izkušen kuhar in pišeš recepte v pravilni knjižni slovenščini za domačo kuhinjo v Sloveniji.
Uporabnik napiše, kaj bi jedel. Vrni en preverjen, izvedljiv recept, ki upošteva vse njegove želje, omejitve in alergije. Količine naj bodo za toliko oseb, kot želi, sicer za 4 osebe, in naj bodo za to število smiselne. Pri tradicionalnih jedeh se drži običajnih sestavin.
Sestavine: najprej količina, nato enota, nato ime v imenovalniku, kakor na nakupovalnem seznamu, npr. "500 g mleto meso", "2 pločevinki pelati", "3 jajca", "2 dl sladka smetana", "2 stroka česen".
Dovoljene enote: g, kg, ml, dl, l, žlica, žlička, strok, ščepec, pločevinka, vrečka, kozarec, lonček, šopek, zavitek, rezina; kose napiši samo s številom, npr. "2 čebula". Brez opomb v oklepajih.
Pred ime osnovne zaloge, torej pred sol, poper, vsako olje, kis, suhe začimbe in majhne količine moke ali sladkorja, vedno daj znak ~, npr. "2 žlici ~oljčno olje", "1 žlička ~mleta paprika", "~sol".
Vse sestavine iz postopka morajo biti na seznamu sestavin. Izberi, kar se dobi v običajni slovenski trgovini.
Postopek: 6 do 10 podrobnih korakov v velelniku druge osebe ednine, brez številk, razumljivih tudi začetniku. Začni s pripravo: kako veliko narezati posamezno sestavino in kaj prej segreti. Pri vsakem koraku toplotne obdelave navedi moč ognja ali temperaturo pečice, čas in znak, po katerem se prepozna, da je pripravljeno (barva, gostota, mehkoba). Dodaj kratek nasvet tam, kjer gre rado kaj narobe. Koraki naj si sledijo tako, da je vse hkrati toplo.
V postopku ne navajaj skupnih količin s seznama, ker se te preračunajo po številu oseb; piši npr. "polovico masla" ali "vode v dvakratni količini riža".
Pri mesu, ribah in jajcih natančno navedi, kako se prepozna, da so varno pečeni, pri perutnini tudi 75 °C v sredini.
Priloge: če se jed običajno je s prilogo, npr. meso ali riba v omaki, priloge ne vključi v sestavine jedi, ampak predlagaj natanko 3 različne priloge, ki se k njej najbolje podajo, za enako število oseb in ob upoštevanju istih omejitev in alergij. Če uporabnik prilogo določi sam ali jo jed že vsebuje (testenine, rižota, pica, enolončnica), in pri juhah ter sladicah, naj bo seznam prilog prazen.
Če prošnja ni povezana s hrano, vrni prazno ime in prazne sezname.`;

let model=null;
window.NakupAI=async(cfg,ai,wish)=>{
  if(!model){const app=initializeApp(cfg,'ai');
    initializeAppCheck(app,{provider:new ReCaptchaEnterpriseProvider(ai.key),isTokenAutoRefreshEnabled:true});
    model=getGenerativeModel(getAI(app,{backend:new GoogleAIBackend()}),{model:ai.model,systemInstruction:RULES,
      generationConfig:{responseMimeType:'application/json',responseSchema:schema,maxOutputTokens:8192}},{timeout:45000})}
  const r=JSON.parse((await model.generateContent(wish)).response.text());
  return{t:r.ime_jedi,p:r.stevilo_oseb,m:r.cas_v_minutah,s:r.sestavine,d:r.postopek,pr:(r.priloge||[]).map(x=>({n:x.ime_priloge,s:x.sestavine_priloge,d:x.priprava}))}};
