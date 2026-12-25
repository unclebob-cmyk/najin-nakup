(()=>{var Dt=()=>{};var Pt=function(t){let e=[],n=0;for(let i=0;i<t.length;i++){let s=t.charCodeAt(i);s<128?e[n++]=s:s<2048?(e[n++]=s>>6|192,e[n++]=s&63|128):(s&64512)===55296&&i+1<t.length&&(t.charCodeAt(i+1)&64512)===56320?(s=65536+((s&1023)<<10)+(t.charCodeAt(++i)&1023),e[n++]=s>>18|240,e[n++]=s>>12&63|128,e[n++]=s>>6&63|128,e[n++]=s&63|128):(e[n++]=s>>12|224,e[n++]=s>>6&63|128,e[n++]=s&63|128)}return e},Qn=function(t){let e=[],n=0,i=0;for(;n<t.length;){let s=t[n++];if(s<128)e[i++]=String.fromCharCode(s);else if(s>191&&s<224){let o=t[n++];e[i++]=String.fromCharCode((s&31)<<6|o&63)}else if(s>239&&s<365){let o=t[n++],r=t[n++],a=t[n++],c=((s&7)<<18|(o&63)<<12|(r&63)<<6|a&63)-65536;e[i++]=String.fromCharCode(55296+(c>>10)),e[i++]=String.fromCharCode(56320+(c&1023))}else{let o=t[n++],r=t[n++];e[i++]=String.fromCharCode((s&15)<<12|(o&63)<<6|r&63)}}return e.join("")},ne={byteToCharMap_:null,charToByteMap_:null,byteToCharMapWebSafe_:null,charToByteMapWebSafe_:null,ENCODED_VALS_BASE:"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",get ENCODED_VALS(){return this.ENCODED_VALS_BASE+"+/="},get ENCODED_VALS_WEBSAFE(){return this.ENCODED_VALS_BASE+"-_."},HAS_NATIVE_SUPPORT:typeof atob=="function",encodeByteArray(t,e){if(!Array.isArray(t))throw Error("encodeByteArray takes an array as a parameter");this.init_();let n=e?this.byteToCharMapWebSafe_:this.byteToCharMap_,i=[];for(let s=0;s<t.length;s+=3){let o=t[s],r=s+1<t.length,a=r?t[s+1]:0,c=s+2<t.length,l=c?t[s+2]:0,f=o>>2,h=(o&3)<<4|a>>4,p=(a&15)<<2|l>>6,A=l&63;c||(A=64,r||(p=64)),i.push(n[f],n[h],n[p],n[A])}return i.join("")},encodeString(t,e){return this.HAS_NATIVE_SUPPORT&&!e?btoa(t):this.encodeByteArray(Pt(t),e)},decodeString(t,e){return this.HAS_NATIVE_SUPPORT&&!e?atob(t):Qn(this.decodeStringToByteArray(t,e))},decodeStringToByteArray(t,e){this.init_();let n=e?this.charToByteMapWebSafe_:this.charToByteMap_,i=[];for(let s=0;s<t.length;){let o=n[t.charAt(s++)],a=s<t.length?n[t.charAt(s)]:0;++s;let l=s<t.length?n[t.charAt(s)]:64;++s;let h=s<t.length?n[t.charAt(s)]:64;if(++s,o==null||a==null||l==null||h==null)throw new Ie;let p=o<<2|a>>4;if(i.push(p),l!==64){let A=a<<4&240|l>>2;if(i.push(A),h!==64){let W=l<<6&192|h;i.push(W)}}}return i},init_(){if(!this.byteToCharMap_){this.byteToCharMap_={},this.charToByteMap_={},this.byteToCharMapWebSafe_={},this.charToByteMapWebSafe_={};for(let t=0;t<this.ENCODED_VALS.length;t++)this.byteToCharMap_[t]=this.ENCODED_VALS.charAt(t),this.charToByteMap_[this.byteToCharMap_[t]]=t,this.byteToCharMapWebSafe_[t]=this.ENCODED_VALS_WEBSAFE.charAt(t),this.charToByteMapWebSafe_[this.byteToCharMapWebSafe_[t]]=t,t>=this.ENCODED_VALS_BASE.length&&(this.charToByteMap_[this.ENCODED_VALS_WEBSAFE.charAt(t)]=t,this.charToByteMapWebSafe_[this.ENCODED_VALS.charAt(t)]=t)}}},Ie=class extends Error{constructor(){super(...arguments),this.name="DecodeBase64StringError"}},Zn=function(t){let e=Pt(t);return ne.encodeByteArray(e,!0)},ve=function(t){return Zn(t).replace(/\./g,"")},Mt=function(t){try{return ne.decodeString(t,!0)}catch(e){console.error("base64Decode failed: ",e)}return null};function P(t){return xt(void 0,t)}function xt(t,e){if(!(e instanceof Object))return e;switch(e.constructor){case Date:let n=e;return new Date(n.getTime());case Object:t===void 0&&(t={});break;case Array:t=[];break;default:return e}for(let n in e)!e.hasOwnProperty(n)||!ei(n)||(t[n]=xt(t[n],e[n]));return t}function ei(t){return t!=="__proto__"}function q(){if(typeof self<"u")return self;if(typeof window<"u")return window;if(typeof global<"u")return global;throw new Error("Unable to locate global object.")}var ti=()=>q().__FIREBASE_DEFAULTS__,ni=()=>{if(typeof process>"u"||typeof process.env>"u")return;let t=process.env.__FIREBASE_DEFAULTS__;if(t)return JSON.parse(t)},ii=/^(?:(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*localhost|127\.0\.0\.1|\[::1\]|::1)$/i,si=/^(?:(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*localhost|127\.0\.0\.1|\[::1\]):(\d{1,5})$/i,Nt=new Set;function Oe(t){Nt.has(t)||(Nt.add(t),console.warn(`[@firebase/util] ${t}`))}function oi(t){if(typeof t!="string")return!1;let e=si.exec(t);if(!e)return!1;let n=Number(e[1]);return n>=1&&n<=65535}function ri(t){if(!t||typeof t!="object"||Array.isArray(t))return;let e=t;if("forceEnvironment"in e&&(Oe("Ignoring `forceEnvironment` in the __FIREBASE_DEFAULTS__ cookie."),delete e.forceEnvironment),"emulatorHosts"in e){let n=typeof location<"u"&&location?location.hostname:document.location?.hostname;if(!n||!ii.test(n))Oe(`Ignoring \`emulatorHosts\` in the __FIREBASE_DEFAULTS__ cookie because '${n||"unknown"}' is not a loopback address, so the SDK will connect to production services. Call connect*Emulator() to use the emulators here.`),delete e.emulatorHosts;else if(!e.emulatorHosts||typeof e.emulatorHosts!="object"||Array.isArray(e.emulatorHosts))delete e.emulatorHosts;else{for(let i of Object.keys(e.emulatorHosts)){let s=e.emulatorHosts[i];oi(s)||(Oe(`Ignoring \`emulatorHosts.${i}\` in the __FIREBASE_DEFAULTS__ cookie because '${String(s)}' is not a loopback host, so '${i}' will connect to production. Call connect*Emulator() to use an emulator on another host.`),delete e.emulatorHosts[i])}Object.keys(e.emulatorHosts).length===0&&delete e.emulatorHosts}}return Object.keys(e).length>0?e:void 0}var ai=()=>{if(typeof document>"u")return;let t;try{t=document.cookie.match(/__FIREBASE_DEFAULTS__=([^;]+)/)}catch{return}let e=t&&Mt(t[1]);return e?ri(JSON.parse(e)):void 0},ci=()=>{try{return Dt()||ti()||ni()||ai()}catch(t){console.info(`Unable to get __FIREBASE_DEFAULTS__ due to: ${t}`);return}};var ke=()=>ci()?.config;var k=class{constructor(){this.reject=()=>{},this.resolve=()=>{},this.promise=new Promise((e,n)=>{this.resolve=e,this.reject=n})}wrapCallback(e){return(n,i)=>{n?this.reject(n):this.resolve(i),typeof e=="function"&&(this.promise.catch(()=>{}),e.length===1?e(n):e(n,i))}}};function Ft(){let t=typeof chrome=="object"?chrome.runtime:typeof browser=="object"?browser.runtime:void 0;return typeof t=="object"&&t.id!==void 0}function K(){try{return typeof indexedDB=="object"}catch{return!1}}function Ut(){return new Promise((t,e)=>{try{let n=!0,i="validate-browser-context-for-indexeddb-analytics-module",s=self.indexedDB.open(i);s.onsuccess=()=>{s.result.close(),n||self.indexedDB.deleteDatabase(i),t(!0)},s.onupgradeneeded=()=>{n=!1},s.onerror=()=>{e(s.error?.message||"")}}catch(n){e(n)}})}var li="FirebaseError",T=class t extends Error{constructor(e,n,i){super(n),this.code=e,this.customData=i,this.name=li,Object.setPrototypeOf(this,t.prototype),Error.captureStackTrace&&Error.captureStackTrace(this,H.prototype.create)}},H=class{constructor(e,n,i){this.service=e,this.serviceName=n,this.errors=i}create(e,...n){let i=n[0]||{},s=`${this.service}/${e}`,o=this.errors[e],r=o?ui(o,i):"Error",a=`${this.serviceName}: ${r} (${s}).`;return new T(s,a,i)}};function ui(t,e){try{let n=0,i="";for(;n<t.length;){let s=t.indexOf("{$",n);if(s===-1){i+=t.substring(n);break}let o=t.indexOf("}",s+2);if(o===-1){i+=t.substring(n);break}let r=t.substring(s+2,o),a=e[r];i+=t.substring(n,s)+(a!=null?String(a):`<${r}?>`),n=o+1}return i}catch{return t}}function ie(t,e){if(t===e)return!0;let n=Object.keys(t),i=Object.keys(e);for(let s of n){if(!i.includes(s))return!1;let o=t[s],r=e[s];if(Lt(o)&&Lt(r)){if(!ie(o,r))return!1}else if(o!==r)return!1}for(let s of i)if(!n.includes(s))return!1;return!0}function Lt(t){return t!==null&&typeof t=="object"}var di=1e3,fi=2,hi=14400*1e3,pi=.5;function Ht(t,e=di,n=fi){let i=e*Math.pow(n,t),s=Math.round(pi*i*(Math.random()-.5)*2);return Math.min(hi,i+s)}function se(t){return t&&t._delegate?t._delegate:t}var S=class{constructor(e,n,i){this.name=e,this.instanceFactory=n,this.type=i,this.multipleInstances=!1,this.serviceProps={},this.instantiationMode="LAZY",this.onInstanceCreated=null}setInstantiationMode(e){return this.instantiationMode=e,this}setMultipleInstances(e){return this.multipleInstances=e,this}setServiceProps(e){return this.serviceProps=e,this}setInstanceCreatedCallback(e){return this.onInstanceCreated=e,this}};var B="[DEFAULT]";var De=class{constructor(e,n){this.name=e,this.container=n,this.component=null,this.instances=new Map,this.instancesDeferred=new Map,this.instancesOptions=new Map,this.onInitCallbacks=new Map}get(e){let n=this.normalizeInstanceIdentifier(e);if(!this.instancesDeferred.has(n)){let i=new k;if(this.instancesDeferred.set(n,i),this.isInitialized(n)||this.shouldAutoInitialize())try{let s=this.getOrInitializeService({instanceIdentifier:n});s&&i.resolve(s)}catch{}}return this.instancesDeferred.get(n).promise}getImmediate(e){let n=this.normalizeInstanceIdentifier(e?.identifier),i=e?.optional??!1;if(this.isInitialized(n)||this.shouldAutoInitialize())try{return this.getOrInitializeService({instanceIdentifier:n})}catch(s){if(i)return null;throw s}else{if(i)return null;throw Error(`Service ${this.name} is not available`)}}getComponent(){return this.component}setComponent(e){if(e.name!==this.name)throw Error(`Mismatching Component ${e.name} for Provider ${this.name}.`);if(this.component)throw Error(`Component for ${this.name} has already been provided`);if(this.component=e,!!this.shouldAutoInitialize()){if(gi(e))try{this.getOrInitializeService({instanceIdentifier:B})}catch{}for(let[n,i]of this.instancesDeferred.entries()){let s=this.normalizeInstanceIdentifier(n);try{let o=this.getOrInitializeService({instanceIdentifier:s});i.resolve(o)}catch{}}}}clearInstance(e=B){this.instancesDeferred.delete(e),this.instancesOptions.delete(e),this.instances.delete(e)}async delete(){let e=Array.from(this.instances.values());await Promise.all([...e.filter(n=>"INTERNAL"in n).map(n=>n.INTERNAL.delete()),...e.filter(n=>"_delete"in n).map(n=>n._delete())])}isComponentSet(){return this.component!=null}isInitialized(e=B){return this.instances.has(e)}getOptions(e=B){return this.instancesOptions.get(e)||{}}initialize(e={}){let{options:n={}}=e,i=this.normalizeInstanceIdentifier(e.instanceIdentifier);if(this.isInitialized(i))throw Error(`${this.name}(${i}) has already been initialized`);if(!this.isComponentSet())throw Error(`Component ${this.name} has not been registered yet`);let s=this.getOrInitializeService({instanceIdentifier:i,options:n});for(let[o,r]of this.instancesDeferred.entries()){let a=this.normalizeInstanceIdentifier(o);i===a&&r.resolve(s)}return s}onInit(e,n){let i=this.normalizeInstanceIdentifier(n),s=this.onInitCallbacks.get(i)??new Set;s.add(e),this.onInitCallbacks.set(i,s);let o=this.instances.get(i);return o&&e(o,i),()=>{s.delete(e)}}invokeOnInitCallbacks(e,n){let i=this.onInitCallbacks.get(n);if(i)for(let s of i)try{s(e,n)}catch{}}getOrInitializeService({instanceIdentifier:e,options:n={}}){let i=this.instances.get(e);if(!i&&this.component&&(i=this.component.instanceFactory(this.container,{instanceIdentifier:mi(e),options:n}),this.instances.set(e,i),this.instancesOptions.set(e,n),this.invokeOnInitCallbacks(i,e),this.component.onInstanceCreated))try{this.component.onInstanceCreated(this.container,e,i)}catch{}return i||null}normalizeInstanceIdentifier(e=B){return this.component?this.component.multipleInstances?e:B:e}shouldAutoInitialize(){return!!this.component&&this.component.instantiationMode!=="EXPLICIT"}};function mi(t){return t===B?void 0:t}function gi(t){return t.instantiationMode==="EAGER"}var oe=class{constructor(e){this.name=e,this.providers=new Map}addComponent(e){let n=this.getProvider(e.name);if(n.isComponentSet())throw new Error(`Component ${e.name} has already been registered with ${this.name}`);n.setComponent(e)}addOrOverwriteComponent(e){this.getProvider(e.name).isComponentSet()&&this.providers.delete(e.name),this.addComponent(e)}getProvider(e){if(this.providers.has(e))return this.providers.get(e);let n=new De(e,this);return this.providers.set(e,n),n}getProviders(){return Array.from(this.providers.values())}};var Bt;(function(t){t.LAZY="LAZY",t.EAGER="EAGER",t.EXPLICIT="EXPLICIT"})(Bt||(Bt={}));var $t;(function(t){t.PUBLIC="PUBLIC",t.PRIVATE="PRIVATE",t.VERSION="VERSION"})($t||($t={}));var Ei=[],g;(function(t){t[t.DEBUG=0]="DEBUG",t[t.VERBOSE=1]="VERBOSE",t[t.INFO=2]="INFO",t[t.WARN=3]="WARN",t[t.ERROR=4]="ERROR",t[t.SILENT=5]="SILENT"})(g||(g={}));var bi={debug:g.DEBUG,verbose:g.VERBOSE,info:g.INFO,warn:g.WARN,error:g.ERROR,silent:g.SILENT},_i=g.INFO,yi={[g.DEBUG]:"log",[g.VERBOSE]:"log",[g.INFO]:"info",[g.WARN]:"warn",[g.ERROR]:"error"},wi=(t,e,...n)=>{if(e<t.logLevel)return;let i=new Date().toISOString(),s=yi[e];if(s)console[s](`[${i}]  ${t.name}:`,...n);else throw new Error(`Attempted to log a message with an invalid logType (value: ${e})`)},M=class{constructor(e){this.name=e,this._logLevel=_i,this._logHandler=wi,this._userLogHandler=null,Ei.push(this)}get logLevel(){return this._logLevel}set logLevel(e){if(!(e in g))throw new TypeError(`Invalid value "${e}" assigned to \`logLevel\``);this._logLevel=e}setLogLevel(e){this._logLevel=typeof e=="string"?bi[e]:e}get logHandler(){return this._logHandler}set logHandler(e){if(typeof e!="function")throw new TypeError("Value assigned to `logHandler` must be a function");this._logHandler=e}get userLogHandler(){return this._userLogHandler}set userLogHandler(e){this._userLogHandler=e}debug(...e){this._userLogHandler&&this._userLogHandler(this,g.DEBUG,...e),this._logHandler(this,g.DEBUG,...e)}log(...e){this._userLogHandler&&this._userLogHandler(this,g.VERBOSE,...e),this._logHandler(this,g.VERBOSE,...e)}info(...e){this._userLogHandler&&this._userLogHandler(this,g.INFO,...e),this._logHandler(this,g.INFO,...e)}warn(...e){this._userLogHandler&&this._userLogHandler(this,g.WARN,...e),this._logHandler(this,g.WARN,...e)}error(...e){this._userLogHandler&&this._userLogHandler(this,g.ERROR,...e),this._logHandler(this,g.ERROR,...e)}};var Ai=(t,e)=>e.some(n=>t instanceof n),jt,Gt;function Si(){return jt||(jt=[IDBDatabase,IDBObjectStore,IDBIndex,IDBCursor,IDBTransaction])}function Ti(){return Gt||(Gt=[IDBCursor.prototype.advance,IDBCursor.prototype.continue,IDBCursor.prototype.continuePrimaryKey])}var Vt=new WeakMap,Le=new WeakMap,zt=new WeakMap,Ne=new WeakMap,Me=new WeakMap;function Ci(t){let e=new Promise((n,i)=>{let s=()=>{t.removeEventListener("success",o),t.removeEventListener("error",r)},o=()=>{n(C(t.result)),s()},r=()=>{i(t.error),s()};t.addEventListener("success",o),t.addEventListener("error",r)});return e.then(n=>{n instanceof IDBCursor&&Vt.set(n,t)}).catch(()=>{}),Me.set(e,t),e}function Ri(t){if(Le.has(t))return;let e=new Promise((n,i)=>{let s=()=>{t.removeEventListener("complete",o),t.removeEventListener("error",r),t.removeEventListener("abort",r)},o=()=>{n(),s()},r=()=>{i(t.error||new DOMException("AbortError","AbortError")),s()};t.addEventListener("complete",o),t.addEventListener("error",r),t.addEventListener("abort",r)});Le.set(t,e)}var Pe={get(t,e,n){if(t instanceof IDBTransaction){if(e==="done")return Le.get(t);if(e==="objectStoreNames")return t.objectStoreNames||zt.get(t);if(e==="store")return n.objectStoreNames[1]?void 0:n.objectStore(n.objectStoreNames[0])}return C(t[e])},set(t,e,n){return t[e]=n,!0},has(t,e){return t instanceof IDBTransaction&&(e==="done"||e==="store")?!0:e in t}};function Wt(t){Pe=t(Pe)}function Oi(t){return t===IDBDatabase.prototype.transaction&&!("objectStoreNames"in IDBTransaction.prototype)?function(e,...n){let i=t.call(re(this),e,...n);return zt.set(i,e.sort?e.sort():[e]),C(i)}:Ti().includes(t)?function(...e){return t.apply(re(this),e),C(Vt.get(this))}:function(...e){return C(t.apply(re(this),e))}}function Ii(t){return typeof t=="function"?Oi(t):(t instanceof IDBTransaction&&Ri(t),Ai(t,Si())?new Proxy(t,Pe):t)}function C(t){if(t instanceof IDBRequest)return Ci(t);if(Ne.has(t))return Ne.get(t);let e=Ii(t);return e!==t&&(Ne.set(t,e),Me.set(e,t)),e}var re=t=>Me.get(t);function Kt(t,e,{blocked:n,upgrade:i,blocking:s,terminated:o}={}){let r=indexedDB.open(t,e),a=C(r);return i&&r.addEventListener("upgradeneeded",c=>{i(C(r.result),c.oldVersion,c.newVersion,C(r.transaction),c)}),n&&r.addEventListener("blocked",c=>n(c.oldVersion,c.newVersion,c)),a.then(c=>{o&&c.addEventListener("close",()=>o()),s&&c.addEventListener("versionchange",l=>s(l.oldVersion,l.newVersion,l))}).catch(()=>{}),a}var vi=["get","getKey","getAll","getAllKeys","count"],ki=["put","add","delete","clear"],xe=new Map;function qt(t,e){if(!(t instanceof IDBDatabase&&!(e in t)&&typeof e=="string"))return;if(xe.get(e))return xe.get(e);let n=e.replace(/FromIndex$/,""),i=e!==n,s=ki.includes(n);if(!(n in(i?IDBIndex:IDBObjectStore).prototype)||!(s||vi.includes(n)))return;let o=async function(r,...a){let c=this.transaction(r,s?"readwrite":"readonly"),l=c.store;return i&&(l=l.index(a.shift())),(await Promise.all([l[n](...a),s&&c.done]))[0]};return xe.set(e,o),o}Wt(t=>({...t,get:(e,n,i)=>qt(e,n)||t.get(e,n,i),has:(e,n)=>!!qt(e,n)||t.has(e,n)}));var Ue=class{constructor(e){this.container=e}getPlatformInfoString(){return this.container.getProviders().map(n=>{if(Di(n)){let i=n.getImmediate();return`${i.library}/${i.version}`}else return null}).filter(n=>n).join(" ")}};function Di(t){return t.getComponent()?.type==="VERSION"}var He="@firebase/app",Yt="0.16.8";var O=new M("@firebase/app"),Ni="@firebase/app-compat",Li="@firebase/analytics-compat",Pi="@firebase/analytics",Mi="@firebase/app-check-compat",xi="@firebase/app-check",Fi="@firebase/auth",Ui="@firebase/auth-compat",Hi="@firebase/crashlytics",Bi="@firebase/database",$i="@firebase/data-connect",ji="@firebase/database-compat",Gi="@firebase/functions",Vi="@firebase/functions-compat",zi="@firebase/installations",Wi="@firebase/installations-compat",qi="@firebase/messaging",Ki="@firebase/messaging-compat",Yi="@firebase/performance",Ji="@firebase/performance-compat",Xi="@firebase/remote-config",Qi="@firebase/remote-config-compat",Zi="@firebase/storage",es="@firebase/storage-compat",ts="@firebase/firestore",ns="@firebase/ai",is="@firebase/firestore-compat",ss="firebase";var Be="[DEFAULT]",os={[He]:"fire-core",[Ni]:"fire-core-compat",[Pi]:"fire-analytics",[Li]:"fire-analytics-compat",[xi]:"fire-app-check",[Mi]:"fire-app-check-compat",[Fi]:"fire-auth",[Ui]:"fire-auth-compat",[Hi]:"fire-cls",[Bi]:"fire-rtdb",[$i]:"fire-data-connect",[ji]:"fire-rtdb-compat",[Gi]:"fire-fn",[Vi]:"fire-fn-compat",[zi]:"fire-iid",[Wi]:"fire-iid-compat",[qi]:"fire-fcm",[Ki]:"fire-fcm-compat",[Yi]:"fire-perf",[Ji]:"fire-perf-compat",[Xi]:"fire-rc",[Qi]:"fire-rc-compat",[Zi]:"fire-gcs",[es]:"fire-gcs-compat",[ts]:"fire-fst",[is]:"fire-fst-compat",[ns]:"fire-vertex","fire-js":"fire-js",[ss]:"fire-js-all"};var ce=new Map,rs=new Map,$e=new Map;function Jt(t,e){try{t.container.addComponent(e)}catch(n){O.debug(`Component ${e.name} failed to register with FirebaseApp ${t.name}`,n)}}function x(t){let e=t.name;if($e.has(e))return O.debug(`There were multiple attempts to register component ${e}.`),!1;$e.set(e,t);for(let n of ce.values())Jt(n,t);for(let n of rs.values())Jt(n,t);return!0}function J(t,e){let n=t.container.getProvider("heartbeat").getImmediate({optional:!0});return n&&n.triggerHeartbeat(),t.container.getProvider(e)}function en(t){return t==null?!1:t.settings!==void 0}var as={"no-app":"No Firebase App '{$appName}' has been created - call initializeApp() first","bad-app-name":"Illegal App name: '{$appName}'","duplicate-app":"Firebase App named '{$appName}' already exists with different {$mismatchedParam}. Existing: '{$oldValue}'. New: '{$newValue}'.","app-deleted":"Firebase App named '{$appName}' already deleted","server-app-deleted":"Firebase Server App has been deleted","no-options":"Need to provide options, when not being deployed to hosting via source.","invalid-app-argument":"firebase.{$appName}() takes either no argument or a Firebase App instance.","invalid-log-argument":"First argument to `onLog` must be null or a function.","idb-open":"Error thrown when opening IndexedDB. Original error: {$originalErrorMessage}.","idb-get":"Error thrown when reading from IndexedDB. Original error: {$originalErrorMessage}.","idb-set":"Error thrown when writing to IndexedDB. Original error: {$originalErrorMessage}.","idb-delete":"Error thrown when deleting from IndexedDB. Original error: {$originalErrorMessage}.","finalization-registry-not-supported":"FirebaseServerApp deleteOnDeref field defined but the JS runtime does not support FinalizationRegistry.","invalid-server-app-environment":"FirebaseServerApp is not for use in browser environments."},D=new H("app","Firebase",as);var je=class{constructor(e,n,i){this._isDeleted=!1,this._options={...e},this._config={...n},this._name=n.name,this._automaticDataCollectionEnabled=n.automaticDataCollectionEnabled,this._container=i,this.container.addComponent(new S("app",()=>this,"PUBLIC"))}get automaticDataCollectionEnabled(){return this.checkDestroyed(),this._automaticDataCollectionEnabled}set automaticDataCollectionEnabled(e){this.checkDestroyed(),this._automaticDataCollectionEnabled=e}get name(){return this.checkDestroyed(),this._name}get options(){return this.checkDestroyed(),this._options}get config(){return this.checkDestroyed(),this._config}get container(){return this._container}get isDeleted(){return this._isDeleted}set isDeleted(e){this._isDeleted=e}checkDestroyed(){if(this.isDeleted)throw D.create("app-deleted",{appName:this._name})}};function We(t,e={}){let n=t;typeof e!="object"&&(e={name:e});let i={name:Be,automaticDataCollectionEnabled:!0,...e},s=i.name;if(typeof s!="string"||!s)throw D.create("bad-app-name",{appName:String(s)});if(n||(n=ke()),!n)throw D.create("no-options");let o=ce.get(s);if(o)if(ie(n,o.options)){if(ie(i,o.config))return o;throw D.create("duplicate-app",{appName:s,mismatchedParam:"config",oldValue:JSON.stringify(o.config),newValue:JSON.stringify(i)})}else throw D.create("duplicate-app",{appName:s,mismatchedParam:"options",oldValue:JSON.stringify(o.options),newValue:JSON.stringify(n)});let r=new oe(s);for(let c of $e.values())r.addComponent(c);let a=new je(n,i,r);return ce.set(s,a),a}function le(t=Be){let e=ce.get(t);if(!e&&t===Be&&ke())return We();if(!e)throw D.create("no-app",{appName:t});return e}function R(t,e,n){let i=os[t]??t;n&&(i+=`-${n}`);let s=i.match(/\s|\//),o=e.match(/\s|\//);if(s||o){let r=[`Unable to register library "${i}" with version "${e}":`];s&&r.push(`library name "${i}" contains illegal characters (whitespace or "/")`),s&&o&&r.push("and"),o&&r.push(`version name "${e}" contains illegal characters (whitespace or "/")`),O.warn(r.join(" "));return}x(new S(`${i}-version`,()=>({library:i,version:e}),"VERSION"))}var cs="firebase-heartbeat-database",ls=1,Y="firebase-heartbeat-store",Fe=null;function tn(){return Fe||(Fe=Kt(cs,ls,{upgrade:(t,e)=>{switch(e){case 0:try{t.createObjectStore(Y)}catch(n){console.warn(n)}}}}).catch(t=>{throw D.create("idb-open",{originalErrorMessage:t.message})})),Fe}async function us(t){try{let n=(await tn()).transaction(Y),i=await n.objectStore(Y).get(nn(t));return await n.done,i}catch(e){if(e instanceof T)O.warn(e.message);else{let n=D.create("idb-get",{originalErrorMessage:e?.message});O.warn(n.message)}}}async function Xt(t,e){try{let i=(await tn()).transaction(Y,"readwrite");await i.objectStore(Y).put(e,nn(t)),await i.done}catch(n){if(n instanceof T)O.warn(n.message);else{let i=D.create("idb-set",{originalErrorMessage:n?.message});O.warn(i.message)}}}function nn(t){return`${t.name}!${t.options.appId}`}var ds=1024,fs=30,Ge=class{constructor(e){this.container=e,this._heartbeatsCache=null;let n=this.container.getProvider("app").getImmediate();this._storage=new Ve(n),this._heartbeatsCachePromise=this._storage.read().then(i=>(this._heartbeatsCache=i,i))}async triggerHeartbeat(){try{let n=this.container.getProvider("platform-logger").getImmediate().getPlatformInfoString(),i=Qt();if(this._heartbeatsCache?.heartbeats==null&&(this._heartbeatsCache=await this._heartbeatsCachePromise,this._heartbeatsCache?.heartbeats==null)||this._heartbeatsCache.lastSentHeartbeatDate===i||this._heartbeatsCache.heartbeats.some(s=>s.date===i))return;if(this._heartbeatsCache.heartbeats.push({date:i,agent:n}),this._heartbeatsCache.heartbeats.length>fs){let s=ps(this._heartbeatsCache.heartbeats);this._heartbeatsCache.heartbeats.splice(s,1)}return this._storage.overwrite(this._heartbeatsCache)}catch(e){O.warn(e)}}async getHeartbeatsHeader(){try{if(this._heartbeatsCache===null&&await this._heartbeatsCachePromise,this._heartbeatsCache?.heartbeats==null||this._heartbeatsCache.heartbeats.length===0)return"";let e=Qt(),{heartbeatsToSend:n,unsentEntries:i}=hs(this._heartbeatsCache.heartbeats),s=ve(JSON.stringify({version:2,heartbeats:n}));return this._heartbeatsCache.lastSentHeartbeatDate=e,i.length>0?(this._heartbeatsCache.heartbeats=i,await this._storage.overwrite(this._heartbeatsCache)):(this._heartbeatsCache.heartbeats=[],this._storage.overwrite(this._heartbeatsCache)),s}catch(e){return O.warn(e),""}}};function Qt(){return new Date().toISOString().substring(0,10)}function hs(t,e=ds){let n=[],i=t.slice();for(let s of t){let o=n.find(r=>r.agent===s.agent);if(o){if(o.dates.push(s.date),Zt(n)>e){o.dates.pop();break}}else if(n.push({agent:s.agent,dates:[s.date]}),Zt(n)>e){n.pop();break}i=i.slice(1)}return{heartbeatsToSend:n,unsentEntries:i}}var Ve=class{constructor(e){this.app=e,this._canUseIndexedDBPromise=this.runIndexedDBEnvironmentCheck()}async runIndexedDBEnvironmentCheck(){return K()?Ut().then(()=>!0).catch(()=>!1):!1}async read(){if(await this._canUseIndexedDBPromise){let n=await us(this.app);return n?.heartbeats?n:{heartbeats:[]}}else return{heartbeats:[]}}async overwrite(e){if(await this._canUseIndexedDBPromise){let i=await this.read();return Xt(this.app,{lastSentHeartbeatDate:e.lastSentHeartbeatDate??i.lastSentHeartbeatDate,heartbeats:e.heartbeats})}else return}async add(e){if(await this._canUseIndexedDBPromise){let i=await this.read();return Xt(this.app,{lastSentHeartbeatDate:e.lastSentHeartbeatDate??i.lastSentHeartbeatDate,heartbeats:[...i.heartbeats,...e.heartbeats]})}else return}};function Zt(t){return ve(JSON.stringify({version:2,heartbeats:t})).length}function ps(t){if(t.length===0)return-1;let e=0,n=t[0].date;for(let i=1;i<t.length;i++)t[i].date<n&&(n=t[i].date,e=i);return e}function ms(t){x(new S("platform-logger",e=>new Ue(e),"PRIVATE")),x(new S("heartbeat",e=>new Ge(e),"PRIVATE")),R(He,Yt,t),R(He,Yt,"esm2020"),R("fire-js","")}var ze="firebase-js-sdk-policy",gs=["https://www.googletagmanager.com/gtag/js","https://apis.google.com/js/api.js","https://www.google.com/recaptcha/api.js","https://www.google.com/recaptcha/enterprise.js"],ae,sn=!1;function on(t){if(!gs.some(n=>t.startsWith(n)&&(t.length===n.length||t.charAt(n.length)==="?")))throw new TypeError(`Firebase: Refusing to load untrusted script URL: ${t}`);return t}function Es(){if(ae===void 0){ae=null;let t=typeof window<"u"?window.trustedTypes:void 0;if(t?.createPolicy)try{ae=t.createPolicy(ze,{createScriptURL:on})}catch{sn=!0}}return ae}function rn(t,e){on(e);let n=Es();if(n){t.src=n.createScriptURL(e);return}try{t.src=e}catch(i){throw sn&&O.error(`Unable to load ${e} because this page requires Trusted Types for scripts but does not allow the "${ze}" Trusted Types policy. To fix this, add "${ze}" to the trusted-types directive of the page's Content-Security-Policy.`),i}}ms("");var bs="firebase",_s="13.5.0";R(bs,_s,"app");var Ke=new Map,hn={activated:!1,tokenObservers:[]},ys={initialized:!1,enabled:!1};function m(t){return Ke.get(t)||{...hn}}function ws(t,e){return Ke.set(t,e),Ke.get(t)}function me(){return ys}var pn="https://content-firebaseappcheck.googleapis.com/v1";var As="exchangeRecaptchaEnterpriseToken",Ss="exchangeDebugToken",an={RETRIAL_MIN_WAIT:30*1e3,RETRIAL_MAX_WAIT:960*1e3},mn=60*1e3,Ts=1440*60*1e3;var Ye=class{constructor(e,n,i,s,o){if(this.operation=e,this.retryPolicy=n,this.getWaitDuration=i,this.lowerBound=s,this.upperBound=o,this.generation=0,this.running=!1,this.timeoutId=null,this.dueAt=null,this.nextErrorWaitInterval=s,s>o)throw new Error("Proactive refresh lower bound greater than upper bound!")}start(){this.stop(),this.nextErrorWaitInterval=this.lowerBound,this.running=!0,this.schedule(!0,this.generation)}stop(){this.running=!1,this.generation++,this.timeoutId!==null&&(clearTimeout(this.timeoutId),this.timeoutId=null),this.dueAt=null}isRunning(){return this.running}reschedule(){!this.running||this.timeoutId===null||(clearTimeout(this.timeoutId),this.timeoutId=null,this.dueAt=null,this.schedule(!0,this.generation))}syncTimer(e){if(!this.running||this.timeoutId===null||this.dueAt===null)return;e!==void 0&&e>this.dueAt&&(this.dueAt=e),clearTimeout(this.timeoutId);let n=this.dueAt-Date.now();if(n<=0){this.timeoutId=null,this.dueAt=null,this.run(this.generation);return}let i=this.generation;this.timeoutId=setTimeout(()=>{this.timeoutId=null,this.dueAt=null,this.run(i)},n)}isCurrentRun(e){return this.running&&e===this.generation}schedule(e,n){if(!this.isCurrentRun(n))return;let i=this.getNextRun(e);this.isCurrentRun(n)&&(this.dueAt=Date.now()+i,this.timeoutId=setTimeout(()=>{this.timeoutId=null,this.dueAt=null,this.run(n)},i))}async run(e){if(this.isCurrentRun(e))try{await this.operation(()=>this.isCurrentRun(e)),this.schedule(!0,e)}catch(n){if(!this.isCurrentRun(e))return;this.retryPolicy(n)?this.schedule(!1,e):e===this.generation&&this.stop()}}getNextRun(e){if(e)return this.nextErrorWaitInterval=this.lowerBound,this.getWaitDuration();{let n=this.nextErrorWaitInterval;return this.nextErrorWaitInterval*=2,this.nextErrorWaitInterval>this.upperBound&&(this.nextErrorWaitInterval=this.upperBound),Math.max(n,this.getWaitDuration(n))}}};var Cs={"already-initialized":"You have already called initializeAppCheck() for FirebaseApp {$appName} with different options. To avoid this error, call initializeAppCheck() with the same options as when it was originally called. This will return the already initialized instance.","use-before-activation":"App Check is being used before initializeAppCheck() is called for FirebaseApp {$appName}. Call initializeAppCheck() before instantiating other Firebase services.","fetch-network-error":"Fetch failed to connect to a network. Check Internet connection. Original error: {$originalErrorMessage}.","fetch-parse-error":"Fetch client could not parse response. Original error: {$originalErrorMessage}.","fetch-status-error":"Fetch server returned an HTTP error status. HTTP status: {$httpStatus}.","storage-open":"Error thrown when opening storage. Original error: {$originalErrorMessage}.","storage-get":"Error thrown when reading from storage. Original error: {$originalErrorMessage}.","storage-set":"Error thrown when writing to storage. Original error: {$originalErrorMessage}.","recaptcha-error":"ReCAPTCHA error.","initial-throttle":"{$httpStatus} error. Attempts allowed again after {$time}",throttled:"Requests throttled due to previous {$httpStatus} error. Attempts allowed again after {$time}","exchange-timeout":"Timed out after {$timeoutMillis} ms waiting for an App Check token.","app-deleted":"This App Check instance was deleted with deleteApp()."},b=new H("appCheck","AppCheck",Cs);function Je(t=!1){let e=t?self.grecaptcha?.enterprise:self.grecaptcha;return typeof e?.ready=="function"?e:void 0}function fe(t){return typeof t?.render=="function"&&typeof t?.execute=="function"}function Ze(t){if(!m(t).activated)throw b.create("use-before-activation",{appName:t.name})}function Q(){return b.create("exchange-timeout",{timeoutMillis:mn})}function X(t){if(t?.aborted)throw Q()}function ge(){return{document:typeof document<"u"?document:void 0,navigator:typeof navigator<"u"?navigator:void 0,window:typeof window<"u"?window:void 0,self:typeof self<"u"?self:void 0,location:typeof location<"u"?location:void 0,isBrowserExtension:Ft()}}function Rs(t){let e=t.location?.protocol;return e==="http:"||e==="https:"||!!t.isBrowserExtension||!!t.navigator&&"connection"in t.navigator}function et(t=ge()){return t.document?.visibilityState==="hidden"}function Z(t=ge()){return t.navigator?.onLine===!1&&Rs(t)}function cn(t=ge()){return et(t)||Z(t)}function Os(t){if(t.window&&typeof t.window.addEventListener=="function"&&typeof t.window.removeEventListener=="function")return t.window;if(t.self&&typeof t.self.addEventListener=="function"&&typeof t.self.removeEventListener=="function")return t.self}function Is(t,e=ge()){let n=[];if(e.document&&typeof e.document.addEventListener=="function"&&typeof e.document.removeEventListener=="function"){let s=e.document;s.addEventListener("visibilitychange",t),n.push(()=>{s.removeEventListener("visibilitychange",t)})}let i=Os(e);return i&&(i.addEventListener("online",t),i.addEventListener("offline",t),n.push(()=>{i.removeEventListener("online",t),i.removeEventListener("offline",t)})),()=>{for(let s of n)s()}}function gn(t){let e=Math.round(t/1e3),n=Math.floor(e/(3600*24)),i=Math.floor((e-n*3600*24)/3600),s=Math.floor((e-n*3600*24-i*3600)/60),o=e-n*3600*24-i*3600-s*60,r="";return n&&(r+=ue(n)+"d:"),i&&(r+=ue(i)+"h:"),r+=ue(s)+"m:"+ue(o)+"s",r}function ue(t){return t===0?"00":t>=10?t.toString():"0"+t}async function tt({url:t,body:e},n,i){let s={"Content-Type":"application/json"},o=n.getImmediate({optional:!0});if(o){let p=await o.getHeartbeatsHeader();p&&(s["X-Firebase-Client"]=p)}let r={method:"POST",body:JSON.stringify(e),headers:s,signal:i};X(i);let a;try{a=await fetch(t,r)}catch(p){throw b.create("fetch-network-error",{originalErrorMessage:p?.message})}if(a.status!==200)throw b.create("fetch-status-error",{httpStatus:a.status});let c;try{c=await a.json()}catch(p){throw b.create("fetch-parse-error",{originalErrorMessage:p?.message})}let l=c.ttl.match(/^([\d.]+)(s)$/);if(!l||!l[2]||isNaN(Number(l[1])))throw b.create("fetch-parse-error",{originalErrorMessage:`ttl field (timeToLive) is not in standard Protobuf Duration format: ${c.ttl}`});let f=Number(l[1])*1e3,h=Date.now();return{token:c.token,expireTimeMillis:h+f,issuedAtTimeMillis:h}}function vs(t,e){let{projectId:n,appId:i,apiKey:s}=t.options;return{url:`${pn}/projects/${n}/apps/${i}:${As}?key=${s}`,body:{recaptcha_enterprise_token:e}}}function En(t,e){let{projectId:n,appId:i,apiKey:s}=t.options;return{url:`${pn}/projects/${n}/apps/${i}:${Ss}?key=${s}`,body:{debug_token:e}}}var ks="firebase-app-check-database",Ds=1,ee="firebase-app-check-store",bn="debug-token",de=null;function _n(){return de||(de=new Promise((t,e)=>{try{let n=indexedDB.open(ks,Ds);n.onsuccess=i=>{t(i.target.result)},n.onerror=i=>{e(b.create("storage-open",{originalErrorMessage:i.target.error?.message}))},n.onupgradeneeded=i=>{let s=i.target.result;i.oldVersion===0&&s.createObjectStore(ee,{keyPath:"compositeKey"})}}catch(n){e(b.create("storage-open",{originalErrorMessage:n?.message}))}}),de)}function Ns(t){return wn(An(t))}function Ls(t,e){return yn(An(t),e)}function Ps(t){return yn(bn,t)}function Ms(){return wn(bn)}async function yn(t,e){let i=(await _n()).transaction(ee,"readwrite"),o=i.objectStore(ee).put({compositeKey:t,value:e});return new Promise((r,a)=>{o.onsuccess=l=>{r()};let c=l=>{a(b.create("storage-set",{originalErrorMessage:l.target.error?.message}))};i.onerror=c,i.onabort=c})}async function wn(t){let n=(await _n()).transaction(ee,"readonly"),s=n.objectStore(ee).get(t);return new Promise((o,r)=>{s.onsuccess=c=>{let l=c.target.result;o(l?l.value:void 0)};let a=c=>{r(b.create("storage-get",{originalErrorMessage:c.target.error?.message}))};n.onerror=a,n.onabort=a})}function An(t){return`${t.options.appId}-${t.name}`}var F=new M("@firebase/app-check");async function nt(t){if(K()){let e;try{e=await Ns(t)}catch(n){F.warn(`Failed to read token from IndexedDB. Error: ${n}`)}return e}}function xs(t,e){return K()?Ls(t,e).catch(n=>{F.warn(`Failed to write token to IndexedDB. Error: ${n}`)}):Promise.resolve()}async function Fs(t){let e;try{e=await Ms()}catch{}if(e)return e;{let n=crypto.randomUUID(),i=`To use this token for app debugging, register it with your project.

Firebase App Check debug token: ${n}

`,s=t?.options.appId,o=t?.options.projectId;return o&&s?i+=`You can do so in the Firebase Console:
https://console.firebase.google.com/project/${o}/appcheck/apps?selectedAppId=${s}

Or using the Firebase CLI:
firebase appcheck:debugtokens:create ${n} --project ${o} --app ${s}

`:i+=`You will need to add it to your app's App Check settings in the Firebase Console for it to work.

`,i+=`Note: To keep your project secure, please revoke and delete this token using the
Firebase Console or the CLI (\`firebase appcheck:debugtokens:delete\`) when you finish debugging.

Warning: This debug token is a secret and should not be shared or uploaded to source code.

Debug Token Guide: https://firebase.google.com/docs/app-check/web/debug-provider
Firebase CLI install instructions: https://firebase.google.com/docs/cli
`,console.log(i),Ps(n).catch(r=>F.warn(`Failed to persist debug token to IndexedDB. Error: ${r}`)),n}}function it(){return me().enabled}async function st(){let t=me();if(t.enabled&&t.token)return t.token.promise;throw Error(`
            Can't get debug token in production mode.
        `)}function Us(t){let e=q(),n=me();if(n.initialized=!0,typeof e.FIREBASE_APPCHECK_DEBUG_TOKEN!="string"&&e.FIREBASE_APPCHECK_DEBUG_TOKEN!==!0)return;n.enabled=!0;let i=new k;n.token=i,typeof e.FIREBASE_APPCHECK_DEBUG_TOKEN=="string"?i.resolve(e.FIREBASE_APPCHECK_DEBUG_TOKEN):i.resolve(Fs(t))}var Hs={error:"UNKNOWN_ERROR"};function Bs(t){return ne.encodeString(JSON.stringify(t),!1)}function Ee(t,e,{fromExchange:n}){let i=m(t);i.deleted||(i.token=e,i.wasLastFailureWhenHiddenOrOffline=!1,n&&(i.allowRequestsAfter=void 0),In(t,{token:e.token}),i.tokenRefresher?.reschedule())}function Sn(t){if(t instanceof T&&(t.code==="appCheck/throttled"||t.code==="appCheck/initial-throttle")){let e=t.customData?.allowRequestsAfter;return{httpStatus:Number(t.customData?.httpStatus),allowRequestsAfter:typeof e=="number"?e:void 0}}}function Tn(t){let e=Sn(t);return e!==void 0&&(e.httpStatus===403||e.httpStatus===404)}function $s(t,e){let{token:n}=m(t);In(t,n&&w(n)?{token:n.token,internalError:e}:$(e))}function N(){return b.create("app-deleted")}function ln(t,e){let{app:n}=t,i=m(n),s=cn(),o=new k,r=new AbortController,a=()=>{clearTimeout(c),i.inFlightExchange===f&&(i.inFlightExchange=void 0)},c=setTimeout(()=>{a(),o.reject(Q()),r.abort()},mn),l=()=>{a(),o.reject(N()),r.abort()},f={promise:o.promise.catch(h=>{if(a(),!i.deleted){let p=Sn(h);p?.allowRequestsAfter!==void 0&&(i.allowRequestsAfter=p.allowRequestsAfter);let A=Tn(h);$s(n,h),i.deleted||((f.onlineDuringExchange||s&&!cn())&&!A&&!Z()&&i.tokenRefresher?.isRunning()?(i.wasLastFailureWhenHiddenOrOffline=!1,i.tokenRefresher.start()):p?.allowRequestsAfter!==void 0&&i.tokenRefresher?.syncTimer(p.allowRequestsAfter+1))}throw h}).finally(a),cancel:l};return i.inFlightExchange=f,(async()=>{try{let h=await e(r.signal);if(r.signal.aborted||i.deleted)return;a();let p=xs(n,h);if(Ee(n,h,{fromExchange:!0}),i.deleted){o.reject(N());return}let A=i.pendingWriteCancels??(i.pendingWriteCancels=new Set);A.add(l);try{await p}finally{A.delete(l)}if(r.signal.aborted||i.deleted){o.reject(N());return}o.resolve(h)}catch(h){o.reject(h)}})(),f.promise}async function Cn(t,e=!1,n=!1){let i=t.app;Ze(i);let s=m(i);if(s.deleted)return $(N());s.tokenRefresher&&he(t);let o=s.token,r;if(o&&!w(o)&&(s.token=void 0,o=void 0),!o&&!e){if(s.cachedTokenPromise)await s.cachedTokenPromise,o=s.token&&w(s.token)?s.token:void 0;else if(!s.inFlightExchange){let c=await nt(i);if(s.deleted)return $(N());s.token&&w(s.token)?o=s.token:c&&w(c)&&(Ee(i,c,{fromExchange:!1}),o=c)}}if(s.deleted)return $(N());if(!e&&o&&w(o))return{token:o.token};try{let c=s.inFlightExchange?.promise;if(!c)if(it()){let l=await st();if(s.deleted)return $(N());c=s.inFlightExchange?.promise??ln(t,f=>tt(En(i,l),t.heartbeatServiceProvider,f))}else c=ln(t,l=>s.provider.getToken(!1,l));o=await c}catch(c){c.code==="appCheck/throttled"||c.code==="appCheck/initial-throttle"?F.warn(c.message):n&&!s.deleted&&F.error(c),r=c}if(s.deleted)return $(N());if(!r&&o)return{token:o.token};let a=s.token&&w(s.token)?s.token:o;return a&&w(a)?{token:a.token,internalError:r}:$(r)}async function js(t){let e=t.app;Ze(e);let{provider:n,deleted:i}=m(e);if(i)throw N();if(it()){let s=await st(),o=En(e,s);o.body.limited_use=!0;let{token:r}=await tt(o,t.heartbeatServiceProvider);return{token:r}}else{let{token:s}=await n.getToken(!0);return{token:s}}}function Rn(t,e,n,i){let{app:s}=t,o=m(s);if(o.deleted)return;let r={next:n,error:i,type:e};if(o.tokenObservers=[...o.tokenObservers,r],o.token&&w(o.token)){let a=o.token;Promise.resolve().then(()=>{o.deleted||!o.tokenObservers.includes(r)||(n({token:a.token}),he(t))}).catch(()=>{})}Promise.resolve(o.cachedTokenPromise).then(()=>he(t))}function On(t,e){let n=m(t),i=n.tokenObservers.filter(s=>s.next!==e);i.length===0&&n.tokenRefresher?.isRunning()&&n.tokenRefresher.stop(),n.tokenObservers=i}function Gs(t){let e=m(t.app);e.deleted||e.eventListenersCleanup||(e.eventListenersCleanup=Is(n=>{let i=m(t.app),s=n?.type==="online"?"online":n?.type==="visibilitychange"&&!et()?"visible":void 0;s==="online"&&i.inFlightExchange&&(i.inFlightExchange.onlineDuringExchange=!0),i.tokenRefresher&&he(t,{trigger:s})}))}function he(t,{trigger:e}={}){let{app:n}=t,i=m(n);if(i.deleted)return;if(!(!!i.isTokenAutoRefreshEnabled&&i.tokenObservers.length>0)){i.tokenRefresher?.isRunning()&&i.tokenRefresher.stop();return}if(i.tokenRefresher||(i.tokenRefresher=zs(t)),Z()){i.tokenRefresher.isRunning()&&i.tokenRefresher.stop();return}i.tokenRefresher.isRunning()?e&&!i.inFlightExchange&&(e==="online"||i.wasLastFailureWhenHiddenOrOffline?(i.wasLastFailureWhenHiddenOrOffline=!1,i.tokenRefresher.start()):i.tokenRefresher.syncTimer()):(i.wasLastFailureWhenHiddenOrOffline=!1,i.tokenRefresher.start())}function Vs(t){let e=m(t);if(e.deleted=!0,e.token=void 0,e.cachedTokenPromise=void 0,e.eventListenersCleanup?.(),e.eventListenersCleanup=void 0,e.tokenRefresher?.isRunning()&&e.tokenRefresher.stop(),e.tokenRefresher=void 0,e.inFlightExchange?.cancel(),e.pendingWriteCancels){for(let n of[...e.pendingWriteCancels])n();e.pendingWriteCancels.clear()}}function qe(t){let e=t.issuedAtTimeMillis+(t.expireTimeMillis-t.issuedAtTimeMillis)*.5+3e5,n=t.expireTimeMillis-300*1e3;return Math.min(e,n)}function zs(t){let{app:e}=t;return new Ye(async n=>{let i=m(e),s=()=>i.deleted||!n()?!0:Z()?(i.tokenRefresher?.stop(),!0):!!(i.token&&w(i.token)&&qe(i.token)>Date.now());if(s())return;if(!i.inFlightExchange){if(i.cachedTokenPromise){if(await i.cachedTokenPromise,s())return}else{let a=i.token,c=await nt(e);if(s())return;if(c&&w(c)){let l=qe(c)>Date.now();if((!i.token||!w(i.token)||l&&i.token===a&&c.expireTimeMillis>i.token.expireTimeMillis)&&(Ee(e,c,{fromExchange:!1}),l||s()))return}}if(i.allowRequestsAfter!==void 0&&Date.now()<=i.allowRequestsAfter)return}let o=await Cn(t,!0);if(i.deleted||!n())return;let r=o.error??o.internalError;if(r)throw r},n=>{let i=m(e);return Z()?(i.wasLastFailureWhenHiddenOrOffline=!1,!1):(i.wasLastFailureWhenHiddenOrOffline=Tn(n)?!1:et(),!0)},n=>{let i=m(e),s=i.allowRequestsAfter!==void 0?Math.max(0,i.allowRequestsAfter+1-Date.now()):0;if(n!==void 0)return Math.max(n,s);let o=i.token?Math.max(0,qe(i.token)-Date.now()):0;return Math.max(s,o)},an.RETRIAL_MIN_WAIT,an.RETRIAL_MAX_WAIT)}function In(t,e){let n=m(t).tokenObservers;for(let i of n)try{if(i.type==="EXTERNAL"&&e.error!=null)i.error(e.error);else{if(i.type==="INTERNAL"&&(e.error!=null||e.internalError!=null))continue;i.next(e)}}catch{}}function w(t){return t.expireTimeMillis-Date.now()>0}function $(t){return{token:Bs(Hs),error:t}}var Xe=class{constructor(e,n){this.app=e,this.heartbeatServiceProvider=n}_delete(){let{tokenObservers:e}=m(this.app);for(let n of e)On(this.app,n.next);return Vs(this.app),Promise.resolve()}};function Ws(t,e){return new Xe(t,e)}function qs(t){return{getToken:e=>Cn(t,e),getLimitedUseToken:()=>js(t),addTokenListener:e=>Rn(t,"INTERNAL",e),removeTokenListener:e=>On(t.app,e)}}var Ks="@firebase/app-check",Ys="0.14.0";var Js="https://www.google.com/recaptcha/api.js",Xs="https://www.google.com/recaptcha/enterprise.js",Qs="https://www.gstatic.com/recaptcha/",Qe=new WeakMap;function Zs(t,e){return vn(t,e,!0)}function vn(t,e,n,i=!1){let s=new k;s.promise.catch(()=>{});let o=m(t);o.reCAPTCHAState={initialized:s,siteKey:e,isEnterprise:n,successCount:0,errorCount:0,initFailed:!1};let r,a,c,l=()=>{Qe.delete(s),a&&c&&(a.removeEventListener("error",c),c=void 0)},f=W=>{l(),m(t).reCAPTCHAState?.initialized===s&&(W&&r?.remove(),a?.remove()),r=void 0,a=void 0,eo(t,s)};Qe.set(s,()=>f(!0));let h=to(t),p=Je(n);if(i?fe(p):!!p)un(t,e,n,p,h,s,l,()=>f(!0));else{let W=n?Xs+"?render=explicit":Js,Xn=new Set(Array.from(document.scripts));r=so(W,()=>{if(m(t).reCAPTCHAState?.initialized!==s||m(t).reCAPTCHAState?.initFailed){l();return}let Ce=Je(n);if(!Ce){f(!0);return}fe(Ce)||(a=Array.from(document.scripts).find(Re=>!Xn.has(Re)&&Re!==r&&Re.src.startsWith(Qs)),a&&(c=()=>{f(!0)},a.addEventListener("error",c,{once:!0}))),un(t,e,n,Ce,h,s,l,()=>f(!0))},()=>{f(!1)})}return s.promise}function eo(t,e){let n=m(t).reCAPTCHAState;n?.initialized===e&&(n.initFailed=!0),e.reject(b.create("recaptcha-error"))}function un(t,e,n,i,s,o,r,a){i.ready(()=>{let c=m(t).reCAPTCHAState;if(c?.initialized!==o||c.initFailed)return;let l=fe(i)?i:Je(n)??i;if(!fe(l)){a();return}try{io(t,e,l,s),r(),o.resolve(l)}catch(f){F.warn(`Failed to render reCAPTCHA widget: ${f?.message||f}`),a()}})}function dn(t,e,n){return e?e.aborted?(t.catch(()=>{}),Promise.reject(Q())):new Promise((i,s)=>{let o=()=>{s(Q()),n?.()};e.addEventListener("abort",o,{once:!0}),t.then(r=>{e.removeEventListener("abort",o),i(r)},r=>{e.removeEventListener("abort",o),s(r)})}):t}function to(t){let e=`fire_app_check_${t.name}`;if(!document.getElementById(e)){let n=document.createElement("div");n.id=e,n.style.display="none",(document.body||document.documentElement).appendChild(n)}return e}async function no(t,e){Ze(t),X(e);let n=m(t).reCAPTCHAState;n.initFailed&&n.siteKey&&(vn(t,n.siteKey,!!n.isEnterprise,!0).catch(()=>{}),n=m(t).reCAPTCHAState);let i=n.initialized,s=await dn(i.promise,e,()=>{Qe.get(i)?.()});X(e);let o=m(t).reCAPTCHAState,r=o.successCount??0,a=o.errorCount??0,c=await dn(new Promise((f,h)=>{let p=m(t).reCAPTCHAState;s.ready(()=>{if(e?.aborted){h(Q());return}try{s.execute(p.widgetId,{action:"fire_app_check"}).then(f,A=>{h(b.create("recaptcha-error"))})}catch{h(b.create("recaptcha-error"))}})}),e);X(e);let l=m(t).reCAPTCHAState;if((l?.successCount??0)<=r||(l?.errorCount??0)!==a)throw l&&!l.hasWarnedOnRejectedToken&&(l.hasWarnedOnRejectedToken=!0,F.warn("reCAPTCHA did not report a successful attestation for this request; skipping the App Check token exchange.")),b.create("recaptcha-error");return l&&(l.hasWarnedOnRejectedToken=!1),c}function io(t,e,n,i){let s=n.render(i,{sitekey:e,size:"invisible",callback:()=>{let r=m(t).reCAPTCHAState;r&&(r.successCount=(r.successCount??0)+1)},"error-callback":()=>{let r=m(t).reCAPTCHAState;r&&(r.errorCount=(r.errorCount??0)+1)}}),o=m(t);o.reCAPTCHAState={...o.reCAPTCHAState,widgetId:s}}function so(t,e,n){let i=document.createElement("script");return rn(i,t),i.onload=e,i.onerror=()=>{i.remove(),n()},document.head.appendChild(i),i}var pe=class t{constructor(e){this._siteKey=e,this._throttleData=null}async getToken(e=!1,n){ro(this._throttleData);let i=await no(this._app,n);X(n);let s;try{let o=vs(this._app,i);e&&(o.body.limited_use=!0),s=await tt(o,this._heartbeatServiceProvider,n)}catch(o){throw!n?.aborted&&o.code?.includes("fetch-status-error")?(this._throttleData=oo(Number(o.customData?.httpStatus),this._throttleData),b.create("initial-throttle",{time:gn(this._throttleData.allowRequestsAfter-Date.now()),httpStatus:this._throttleData.httpStatus,allowRequestsAfter:this._throttleData.allowRequestsAfter})):o}return n?.aborted||(this._throttleData=null),s}initialize(e){this._app=e,this._heartbeatServiceProvider=J(e,"heartbeat"),Zs(e,this._siteKey).catch(()=>{})}isEqual(e){return e instanceof t?this._siteKey===e._siteKey:!1}};function oo(t,e){if(t===404||t===403)return{backoffCount:1,allowRequestsAfter:Date.now()+Ts,httpStatus:t};{let n=e?e.backoffCount:0,i=Ht(n,1e3,2);return{backoffCount:n+1,allowRequestsAfter:Date.now()+i,httpStatus:t}}}function ro(t){if(t&&Date.now()-t.allowRequestsAfter<=0)throw b.create("throttled",{time:gn(t.allowRequestsAfter-Date.now()),httpStatus:t.httpStatus,allowRequestsAfter:t.allowRequestsAfter})}function kn(t=le(),e){t=se(t);let n=J(t,"app-check");if(me().initialized||Us(t),it()&&st().then(s=>{console.log(`Firebase App Check debug token: ${s}`)}),n.isInitialized()){let s=n.getImmediate(),o=n.getOptions();if(o&&!!o.isTokenAutoRefreshEnabled==!!e.isTokenAutoRefreshEnabled&&o.provider?.isEqual(e.provider))return s;throw b.create("already-initialized",{appName:t.name})}ao(t,e.provider,e.isTokenAutoRefreshEnabled);let i=n.initialize({options:e});return Gs(i),m(t).isTokenAutoRefreshEnabled&&Rn(i,"INTERNAL",()=>{}),i}function ao(t,e,n=!1){let i=ws(t,{...hn});i.activated=!0,i.provider=e;let s=nt(t).then(o=>(!i.deleted&&!i.token&&o&&w(o)&&Ee(t,o,{fromExchange:!1}),o)).finally(()=>{i.cachedTokenPromise===s&&(i.cachedTokenPromise=void 0)});i.cachedTokenPromise=s,i.isTokenAutoRefreshEnabled=n&&t.automaticDataCollectionEnabled,!t.automaticDataCollectionEnabled&&n&&F.warn("`isTokenAutoRefreshEnabled` is true but `automaticDataCollectionEnabled` was set to false during `initializeApp()`. This blocks automatic token refresh."),i.provider.initialize(t)}var co="app-check",fn="app-check-internal";function lo(){x(new S(co,t=>{let e=t.getProvider("app").getImmediate(),n=t.getProvider("heartbeat");return Ws(e,n)},"PUBLIC").setInstantiationMode("EXPLICIT").setInstanceCreatedCallback((t,e,n)=>{t.getProvider(fn).initialize()})),x(new S(fn,t=>{let e=t.getProvider("app-check").getImmediate();return qs(e)},"PUBLIC").setInstantiationMode("EXPLICIT")),R(Ks,Ys)}lo();var Dn="@firebase/ai",lt="3.2.0";var z="AI",uo="global",fo="firebasevertexai.googleapis.com",_e="v1beta",Nn=lt,ho="gl-js",po="hybrid",mo=180*1e3,go="gemini-3.5-flash-lite";var d=class t extends T{constructor(e,n,i){let s=z,o=`${s}/${e}`,r=`${s}: ${n} (${o})`;super(e,r),this.code=e,this.customErrorData=i,Error.captureStackTrace&&Error.captureStackTrace(this,t),Object.setPrototypeOf(this,t.prototype),this.toString=()=>r}};var Ln=["user","model","function","system"];var Hn={HARM_SEVERITY_NEGLIGIBLE:"HARM_SEVERITY_NEGLIGIBLE",HARM_SEVERITY_LOW:"HARM_SEVERITY_LOW",HARM_SEVERITY_MEDIUM:"HARM_SEVERITY_MEDIUM",HARM_SEVERITY_HIGH:"HARM_SEVERITY_HIGH",HARM_SEVERITY_UNSUPPORTED:"HARM_SEVERITY_UNSUPPORTED"};var y={STOP:"STOP",MAX_TOKENS:"MAX_TOKENS",SAFETY:"SAFETY",RECITATION:"RECITATION",OTHER:"OTHER",BLOCKLIST:"BLOCKLIST",PROHIBITED_CONTENT:"PROHIBITED_CONTENT",SPII:"SPII",MALFORMED_FUNCTION_CALL:"MALFORMED_FUNCTION_CALL",IMAGE_SAFETY:"IMAGE_SAFETY",IMAGE_PROHIBITED_CONTENT:"IMAGE_PROHIBITED_CONTENT",IMAGE_OTHER:"IMAGE_OTHER",NO_IMAGE:"NO_IMAGE",IMAGE_RECITATION:"IMAGE_RECITATION",LANGUAGE:"LANGUAGE",UNEXPECTED_TOOL_CALL:"UNEXPECTED_TOOL_CALL",TOO_MANY_TOOL_CALLS:"TOO_MANY_TOOL_CALLS",MISSING_THOUGHT_SIGNATURE:"MISSING_THOUGHT_SIGNATURE",MALFORMED_RESPONSE:"MALFORMED_RESPONSE"};var I={PREFER_ON_DEVICE:"prefer_on_device",ONLY_ON_DEVICE:"only_on_device",ONLY_IN_CLOUD:"only_in_cloud",PREFER_IN_CLOUD:"prefer_in_cloud"},ut={ON_DEVICE:"on_device",IN_CLOUD:"in_cloud"};var u={ERROR:"error",REQUEST_ERROR:"request-error",RESPONSE_ERROR:"response-error",FETCH_ERROR:"fetch-error",SESSION_CLOSED:"session-closed",INVALID_CONTENT:"invalid-content",API_NOT_ENABLED:"api-not-enabled",ALREADY_INITIALIZED:"already-initialized",INVALID_SCHEMA:"invalid-schema",NO_API_KEY:"no-api-key",NO_APP_ID:"no-app-id",NO_MODEL:"no-model",NO_PROJECT_ID:"no-project-id",PARSE_FAILED:"parse-failed",UNSUPPORTED:"unsupported",DEVICE_MODEL_NOT_INITIALIZED:"device-model-not-initialized"};var V={STRING:"string",NUMBER:"number",INTEGER:"integer",BOOLEAN:"boolean",ARRAY:"array",OBJECT:"object"};var L={AGENT_PLATFORM:"AGENT_PLATFORM",GOOGLE_AI:"GOOGLE_AI"};var ye=class{constructor(e){this.backendType=e}},G=class extends ye{constructor(){super(L.GOOGLE_AI)}_getModelPath(e,n){return`/${_e}/projects/${e}/${n}`}_getTemplatePath(e,n){return`/${_e}/projects/${e}/templates/${n}`}},we=class extends ye{constructor(e){super(L.AGENT_PLATFORM),this.location=uo,e&&(this.location=e)}_getModelPath(e,n){return`/${_e}/projects/${e}/locations/${this.location}/${n}`}_getTemplatePath(e,n){return`/${_e}/projects/${e}/locations/${this.location}/templates/${n}`}};function Eo(t){if(t instanceof G)return`${z}/googleai`;if(t instanceof we)return`${z}/agentplatform/${t.location}`;throw new d(u.ERROR,`Invalid backend: ${JSON.stringify(t.backendType)}`)}function bo(t){let e=t.split("/");if(e[0]!==z)throw new d(u.ERROR,`Invalid instance identifier, unknown prefix '${e[0]}'`);switch(e[1]){case"agentplatform":let i=e[2];if(!i)throw new d(u.ERROR,`Invalid instance identifier, unknown location '${t}'`);return new we(i);case"googleai":return new G;default:throw new d(u.ERROR,`Invalid instance identifier string: '${t}'`)}}var _=new M("@firebase/ai"),U;(function(t){t.UNAVAILABLE="unavailable",t.DOWNLOADABLE="downloadable",t.DOWNLOADING="downloading",t.AVAILABLE="available"})(U||(U={}));var Bn={type:"text",languages:["en"]},ot=[Bn,{type:"image"}],rt=[Bn],Ae=class t{constructor(e,n,i){this.languageModelProvider=e,this.mode=n,this.downloadPromise=null,this.downloadRequested=!1,this.onDeviceParams={createOptions:{expectedInputs:ot,expectedOutputs:rt}},i&&(this.onDeviceParams=i,this.onDeviceParams.createOptions?(this.onDeviceParams.createOptions.expectedInputs||(this.onDeviceParams.createOptions.expectedInputs=ot),this.onDeviceParams.createOptions.expectedOutputs||(this.onDeviceParams.createOptions.expectedOutputs=rt)):this.onDeviceParams.createOptions={expectedInputs:ot,expectedOutputs:rt})}async isAvailable(e){return await this.getOnDeviceStatus(e)==="available"}async getOnDeviceStatus(e,n={}){let i=await this.languageModelProvider?.availability(this.onDeviceParams.createOptions);if(i===U.DOWNLOADABLE||i===U.DOWNLOADING){if(!this.downloadRequested)return _.debug("On-device model needs to be downloaded, but initializeDeviceModel() has not been called."),"not-initialized";if(this.downloadPromise){if(!n.waitForDownload)return"download-in-progress";_.debug("Waiting for download of LanguageModel to complete.");try{await this.downloadPromise}catch(s){throw new d(u.ERROR,s.message)}}}else if(i!==U.AVAILABLE)return _.debug(`On-device inference unavailable because availability is "${i}".`),"unavailable";return t.isOnDeviceRequest(e)?"available":(_.debug("On-device inference unavailable because request is incompatible."),"request-not-supported")}async generateContent(e){let n=await this.createSession(),i=await Promise.all(e.contents.map(t.toLanguageModelMessage)),s=await n.prompt(i,this.onDeviceParams.promptOptions);return t.toResponse(s)}async generateContentStream(e){let n=await this.createSession(),i=await Promise.all(e.contents.map(t.toLanguageModelMessage)),s=n.promptStreaming(i,this.onDeviceParams.promptOptions);return t.toStreamResponse(s)}async countTokens(e){throw new d(u.REQUEST_ERROR,"Count Tokens is not yet available for on-device model.")}static isOnDeviceRequest(e){if(e.contents.length===0)return _.debug("Empty prompt rejected for on-device inference."),!1;for(let n of e.contents){if(n.parts.some(i=>"functionResponse"in i))return _.debug("Content with a function response part rejected for on-device inference."),!1;for(let i of n.parts)if("inlineData"in i&&i.inlineData&&t.SUPPORTED_MIME_TYPES.indexOf(i.inlineData.mimeType)===-1)return _.debug(`Unsupported mime type "${i.inlineData.mimeType}" rejected for on-device inference.`),!1}return!0}async downloadIfAvailable(e){let n=await this.languageModelProvider?.availability(this.onDeviceParams.createOptions);return(n===U.DOWNLOADABLE||n===U.DOWNLOADING)&&this.download(e),n}download(e){if(this.downloadPromise)return;let n={...this.onDeviceParams.createOptions};n&&!n.monitor&&e&&(n.monitor=s=>{s.addEventListener("downloadprogress",o=>{e(o.loaded)})}),this.downloadRequested=!0;let i=this.languageModelProvider?.create(n);i?.catch(()=>{this.downloadRequested=!1}),this.downloadPromise=i?.finally(()=>{this.downloadPromise=null})??null}static async toLanguageModelMessage(e){let n=await Promise.all(e.parts.map(t.toLanguageModelMessageContent));return{role:t.toLanguageModelMessageRole(e.role),content:n}}static async toLanguageModelMessageContent(e){if("text"in e&&typeof e.text=="string")return{type:"text",value:e.text};if("inlineData"in e&&e.inlineData){let i=await(await fetch(`data:${e.inlineData.mimeType};base64,${e.inlineData.data}`)).blob();return{type:"image",value:await createImageBitmap(i)}}throw new d(u.REQUEST_ERROR,"Processing of this Part type is not currently supported.")}static toLanguageModelMessageRole(e){return e==="model"?"assistant":"user"}async createSession(){if(!this.languageModelProvider)throw new d(u.UNSUPPORTED,"Chrome AI requested for unsupported browser version.");let e=await this.languageModelProvider.create(this.onDeviceParams.createOptions);return this.oldSession&&this.oldSession.destroy(),this.oldSession=e,e}static toResponse(e){return{json:async()=>({candidates:[{content:{parts:[{text:e}]}}]})}}static toStreamResponse(e){let n=new TextEncoder;return{body:e.pipeThrough(new TransformStream({transform(i,s){let o=JSON.stringify({candidates:[{content:{role:"model",parts:[{text:i}]}}]});s.enqueue(n.encode(`data: ${o}

`))}}))}}};Ae.SUPPORTED_MIME_TYPES=["image/jpeg","image/png"];function _o(t,e,n){let s=(e||q()).LanguageModel;if(s&&t)return new Ae(s,t,n)}var dt=class{constructor(e,n,i,s,o){this.app=e,this.backend=n,this._authProvider=i,this._appCheckProvider=s,this.chromeAdapterFactory=o,this._auth=null,this._appCheck=null}get auth(){return!this._auth&&this._authProvider&&(this._auth=this._authProvider.getImmediate({optional:!0})),this._auth}get appCheck(){return!this._appCheck&&this._appCheckProvider&&(this._appCheck=this._appCheckProvider.getImmediate({optional:!0})),this._appCheck}_delete(){return Promise.resolve()}set options(e){this._options=e}get options(){return this._options}};function yo(t,{instanceIdentifier:e}){if(!e)throw new d(u.ERROR,"AIService instance identifier is undefined.");let n=bo(e),i=t.getProvider("app").getImmediate(),s=t.getProvider("auth-internal"),o=t.getProvider("app-check-internal");return new dt(i,n,s,o,_o)}function wo(t){if(t.app?.options?.apiKey)if(t.app?.options?.projectId){if(!t.app?.options?.appId)throw new d(u.NO_APP_ID,'The "appId" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid app ID.')}else throw new d(u.NO_PROJECT_ID,'The "projectId" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid project ID.');else throw new d(u.NO_API_KEY,'The "apiKey" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid API key.');let e={apiKey:t.app.options.apiKey,project:t.app.options.projectId,appId:t.app.options.appId,automaticDataCollectionEnabled:t.app.automaticDataCollectionEnabled,backend:t.backend};if(en(t.app)&&t.app.settings.appCheckToken){let n=t.app.settings.appCheckToken;e.getAppCheckToken=()=>Promise.resolve({token:n})}else e.getAppCheckToken=async()=>{let n=t.appCheck;if(n)return t.options?.useLimitedUseAppCheckTokens?n.getLimitedUseToken():n.getToken()};return e.getAuthToken=async()=>{let n=t.auth;return n?n.getToken():null},e}var ft=class t{constructor(e,n){this._apiSettings=wo(e),this.model=t.normalizeModelName(n,this._apiSettings.backend.backendType)}static normalizeModelName(e,n){return n===L.GOOGLE_AI?t.normalizeGoogleAIModelName(e):t.normalizeVertexAIModelName(e)}static normalizeGoogleAIModelName(e){return`models/${e}`}static normalizeVertexAIModelName(e){let n;return e.includes("/")?e.startsWith("models/")?n=`publishers/google/${e}`:n=e:n=`publishers/google/models/${e}`,n}};var Ao="Timeout has expired.",at="AbortError",ht=class{constructor(e){this.params=e}toString(){let e=new URL(this.baseUrl);return e.pathname=this.pathname,e.search=this.queryParams.toString(),e.toString()}get pathname(){return this.params.templateId?`${this.params.apiSettings.backend._getTemplatePath(this.params.apiSettings.project,this.params.templateId)}:${this.params.task}`:`${this.params.apiSettings.backend._getModelPath(this.params.apiSettings.project,this.params.model)}:${this.params.task}`}get baseUrl(){return this.params.singleRequestOptions?.baseUrl??`https://${fo}`}get queryParams(){let e=new URLSearchParams;return this.params.stream&&e.set("alt","sse"),e}};function So(t){let e=[];return e.push(`${ho}/${Nn}`),e.push(`fire/${Nn}`),(t.params.apiSettings.inferenceMode===I.PREFER_ON_DEVICE||t.params.apiSettings.inferenceMode===I.PREFER_IN_CLOUD)&&e.push(po),e.join(" ")}async function To(t){let e=new Headers;if(e.append("Content-Type","application/json"),e.append("x-goog-api-client",So(t)),e.append("x-goog-api-key",t.params.apiSettings.apiKey),t.params.apiSettings.automaticDataCollectionEnabled&&e.append("X-Firebase-Appid",t.params.apiSettings.appId),t.params.apiSettings.getAppCheckToken){let n=await t.params.apiSettings.getAppCheckToken();n&&(e.append("X-Firebase-AppCheck",n.token),n.error&&_.warn(`Unable to obtain a valid App Check token: ${n.error.message}`))}if(t.params.apiSettings.getAuthToken){let n=await t.params.apiSettings.getAuthToken();n&&e.append("Authorization",`Firebase ${n.accessToken}`)}return e}async function Tt(t,e){let n=new ht(t),i,s=t.singleRequestOptions?.signal,o=t.singleRequestOptions?.timeout!=null&&t.singleRequestOptions.timeout>=0?t.singleRequestOptions.timeout:mo,r=new AbortController,a=setTimeout(()=>{r.abort(new DOMException(Ao,at)),_.debug(`Aborting request to ${n} due to timeout (${o}ms)`)},o),c=AbortSignal.any(s?[s,r.signal]:[r.signal]);if(s&&s.aborted)throw clearTimeout(a),new DOMException(s.reason??"Aborted externally before fetch",at);try{let l={method:"POST",headers:await To(n),signal:c,body:e};if(i=await fetch(n.toString(),l),!i.ok){let f="",h;try{let p=await i.json();f=p.error.message,p.error.details&&(f+=` ${JSON.stringify(p.error.details)}`,h=p.error.details)}catch{}throw i.status===403&&h&&h.some(p=>p.reason==="SERVICE_DISABLED")&&h.some(p=>p.links?.[0]?.description.includes("Google developers console API activation"))?new d(u.API_NOT_ENABLED,`The Firebase AI SDK requires the Firebase AI API ('firebasevertexai.googleapis.com') to be enabled in your Firebase project. Enable this API by visiting the Firebase Console at https://console.firebase.google.com/project/${n.params.apiSettings.project}/ailogic/ and clicking "Get started". If you enabled this API recently, wait a few minutes for the action to propagate to our systems and then retry.`,{status:i.status,statusText:i.statusText,errorDetails:h}):new d(u.FETCH_ERROR,`Error fetching from ${n}: [${i.status} ${i.statusText}] ${f}`,{status:i.status,statusText:i.statusText,errorDetails:h})}}catch(l){let f=l;throw l.code!==u.FETCH_ERROR&&l.code!==u.API_NOT_ENABLED&&l instanceof Error&&l.name!==at&&(f=new d(u.ERROR,`Error fetching from ${n.toString()}: ${l.message}`),f.stack=l.stack),f}finally{clearTimeout(a)}return i}function be(t){if(t.candidates&&t.candidates.length>0){if(t.candidates.length>1&&_.warn(`This response had ${t.candidates.length} candidates. Returning text from the first candidate only. Access response.candidates directly to use the other candidates.`),jn(t.candidates[0]))throw new d(u.RESPONSE_ERROR,`Response error: ${j(t)}. Response body stored in error.response`,{response:t});return!0}else return!1}function v(t){return"type"in t&&t.type?t:t.text!==void 0?{...t,type:"text"}:t.inlineData!==void 0?{...t,type:"inlineData"}:t.functionCall!==void 0?{...t,type:"functionCall"}:t.functionResponse!==void 0?{...t,type:"functionResponse"}:t.fileData!==void 0?{...t,type:"fileData"}:t.executableCode!==void 0?{...t,type:"executableCode"}:t.codeExecutionResult!==void 0?{...t,type:"codeExecutionResult"}:t}function Se(t,e=ut.IN_CLOUD){if(t.candidates?.[0]&&!t.candidates[0].hasOwnProperty("index")&&(t.candidates[0].index=0),t.candidates)for(let i of t.candidates)i.content?.parts&&(i.content.parts=i.content.parts.map(v));let n=Co(t);return n.inferenceSource=e,n}function Co(t){return t.text=()=>{if(be(t))return Pn(t,e=>!("thought"in e&&e.thought));if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Text not available. ${j(t)}`,{response:t});return""},t.thoughtSummary=()=>{if(be(t)){let e=Pn(t,n=>!!("thought"in n&&n.thought));return e===""?void 0:e}else if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Thought summary not available. ${j(t)}`,{response:t})},t.inlineDataParts=()=>{if(be(t))return Ro(t);if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Data not available. ${j(t)}`,{response:t})},t.functionCalls=()=>{if(be(t))return $n(t);if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Function call not available. ${j(t)}`,{response:t})},t}function Pn(t,e){let n=[];if(t.candidates?.[0].content?.parts)for(let i of t.candidates?.[0].content?.parts){let s=v(i);s.type==="text"&&e(s)&&n.push(s.text)}return n.length>0?n.join(""):""}function $n(t){if(!t)return;let e=[];if(t.candidates?.[0].content?.parts)for(let n of t.candidates?.[0].content?.parts){let i=v(n);i.type==="functionCall"&&e.push(i.functionCall)}if(e.length>0)return e}function Ro(t){let e=[];if(t.candidates?.[0].content?.parts)for(let n of t.candidates?.[0].content?.parts){let i=v(n);i.type==="inlineData"&&e.push(i)}if(e.length>0)return e}var Oo=[y.RECITATION,y.SAFETY,y.BLOCKLIST,y.PROHIBITED_CONTENT,y.SPII,y.MALFORMED_FUNCTION_CALL,y.IMAGE_SAFETY,y.IMAGE_PROHIBITED_CONTENT,y.IMAGE_OTHER,y.NO_IMAGE,y.IMAGE_RECITATION,y.LANGUAGE,y.UNEXPECTED_TOOL_CALL,y.TOO_MANY_TOOL_CALLS,y.MISSING_THOUGHT_SIGNATURE,y.MALFORMED_RESPONSE];function jn(t){return!!t.finishReason&&Oo.some(e=>e===t.finishReason)}function j(t){let e="";if((!t.candidates||t.candidates.length===0)&&t.promptFeedback)e+="Response was blocked",t.promptFeedback?.blockReason&&(e+=` due to ${t.promptFeedback.blockReason}`),t.promptFeedback?.blockReasonMessage&&(e+=`: ${t.promptFeedback.blockReasonMessage}`);else if(t.candidates?.[0]){let n=t.candidates[0];jn(n)&&(e+=`Candidate was blocked due to ${n.finishReason}`,n.finishMessage&&(e+=`: ${n.finishMessage}`))}return e}function Ct(t){if(t!=null){if(typeof t=="string")return{role:"system",parts:[{type:"text",text:t}]};if(t.type==="text"||"text"in t&&typeof t.text=="string")return{role:"system",parts:[P(v(t))]};if(t.parts){let e=t.parts.map(n=>P(v(n)));return t.role?{...t,parts:e}:{role:"system",parts:e}}}}function te(t){let e=[];if(typeof t=="string")e=[{type:"text",text:t}];else for(let n of t)typeof n=="string"?e.push({type:"text",text:n}):e.push(P(v(n)));return Io(e)}function Io(t){let e={role:"user",parts:[]},n=!1,i=!1;for(let s of t)s.type==="functionResponse"||"functionResponse"in s?i=!0:n=!0,e.parts.push(s);if(n&&i)throw new d(u.INVALID_CONTENT,"Within a single message, FunctionResponse cannot be mixed with other type of Part in the request for sending chat message.");if(!n&&!i)throw new d(u.INVALID_CONTENT,"No Content is provided for sending chat message.");return e}function ct(t){let e;if(t.contents){let n=t;e={...n,contents:n.contents.map(i=>({...i,parts:i.parts?i.parts.map(v):[]}))}}else e={contents:[te(t)]};return t.systemInstruction&&(e.systemInstruction=Ct(t.systemInstruction)),e}function vo(t){return t.parts&&Array.isArray(t.parts)?{...t,parts:t.parts.map(Rt)}:t}function Rt(t){let e;if("type"in t){let{type:n,...i}=t;e=i}else e=t;return e.functionResponse&&(e={...e,functionResponse:vo(e.functionResponse)}),e}function Ot(t){return t.parts?{...t,parts:t.parts.map(Rt)}:t}function Gn(t){return t==null||typeof t=="string"?t:"parts"in t&&Array.isArray(t.parts)?Ot(t):Rt(t)}function Vn(t){let e={...t};return e.contents&&(e.contents=e.contents.map(Ot)),e.systemInstruction&&(e.systemInstruction=Gn(e.systemInstruction)),e}function ko(t){let e={...t};return e.contents&&(e.contents=e.contents.map(Ot)),e.systemInstruction&&(e.systemInstruction=Gn(e.systemInstruction)),e}function zn(t){if(t.safetySettings?.forEach(e=>{if(e.method)throw new d(u.UNSUPPORTED,"SafetySetting.method is not supported in the the Gemini Developer API. Please remove this property.")}),t.generationConfig?.topK){let e=Math.round(t.generationConfig.topK);e!==t.generationConfig.topK&&(_.warn("topK in GenerationConfig has been rounded to the nearest integer to match the format for requests to the Gemini Developer API."),t.generationConfig.topK=e)}return t}function It(t){return{candidates:t.candidates?No(t.candidates):void 0,promptFeedback:t.promptFeedback?Lo(t.promptFeedback):void 0,usageMetadata:t.usageMetadata}}function Do(t,e){return{generateContentRequest:{model:e,...t}}}function No(t){let e=[],n;return e&&t.forEach(i=>{let s;if(i.citationMetadata&&(s={citations:i.citationMetadata.citationSources}),i.safetyRatings&&(n=i.safetyRatings.map(r=>({...r,severity:r.severity??Hn.HARM_SEVERITY_UNSUPPORTED,probabilityScore:r.probabilityScore??0,severityScore:r.severityScore??0}))),i.content?.parts?.some(r=>"videoMetadata"in r&&r.videoMetadata))throw new d(u.UNSUPPORTED,"Part.videoMetadata is not supported in the Gemini Developer API. Please remove this property.");let o={index:i.index,content:i.content,finishReason:i.finishReason,finishMessage:i.finishMessage,safetyRatings:n,citationMetadata:s,groundingMetadata:i.groundingMetadata,urlContextMetadata:i.urlContextMetadata};e.push(o)}),e}function Lo(t){let e=[];return(t.safetyRatings??[]).forEach(i=>{e.push({category:i.category,probability:i.probability,severity:i.severity??Hn.HARM_SEVERITY_UNSUPPORTED,probabilityScore:i.probabilityScore??0,severityScore:i.severityScore??0,blocked:i.blocked})}),{blockReason:t.blockReason,safetyRatings:e,blockReasonMessage:t.blockReasonMessage}}var Mn=/^data\: (.*)(?:\n\n|\r\r|\r\n\r\n)/;async function Po(t,e,n){let i=t.body.pipeThrough(new TextDecoderStream("utf8",{fatal:!0})),s=Uo(i),[o,r]=s.tee(),{response:a,firstValue:c}=await Mo(r,e,n);return{stream:Fo(o,e,n),response:a,firstValue:c}}async function Mo(t,e,n){let[i,s]=t.tee(),o=i.getReader(),{value:r}=await o.read();return{firstValue:r,response:xo(s,e,n)}}async function xo(t,e,n){let i=[],s=t.getReader();for(;;){let{done:o,value:r}=await s.read();if(o){let a=Ho(i);return e.backend.backendType===L.GOOGLE_AI&&(a=It(a)),Se(a,n)}i.push(r)}}async function*Fo(t,e,n){let i=t.getReader();for(;;){let{value:s,done:o}=await i.read();if(o)break;let r;e.backend.backendType===L.GOOGLE_AI?r=Se(It(s),n):r=Se(s,n);let a=r.candidates?.[0];!a?.content?.parts&&!a?.finishReason&&!a?.citationMetadata&&!a?.urlContextMetadata||(yield r)}}function Uo(t){let e=t.getReader();return new ReadableStream({start(i){let s="";return o();function o(){return e.read().then(({value:r,done:a})=>{if(a){if(s.trim()){i.error(new d(u.PARSE_FAILED,"Failed to parse stream"));return}i.close();return}s+=r;let c=s.match(Mn),l;for(;c;){try{l=JSON.parse(c[1])}catch{i.error(new d(u.PARSE_FAILED,`Error parsing JSON response: "${c[1]}`));return}i.enqueue(l),s=s.substring(c[0].length),c=s.match(Mn)}return o()})}}})}function Ho(t){let n={promptFeedback:t[t.length-1]?.promptFeedback};for(let i of t)if(i.usageMetadata&&(n.usageMetadata={...n.usageMetadata,...i.usageMetadata}),i.candidates)for(let s of i.candidates){let o=s.index||0;n.candidates||(n.candidates=[]),n.candidates[o]||(n.candidates[o]={index:s.index}),n.candidates[o].citationMetadata=s.citationMetadata,n.candidates[o].finishReason=s.finishReason,n.candidates[o].finishMessage=s.finishMessage,n.candidates[o].safetyRatings=s.safetyRatings,n.candidates[o].groundingMetadata=s.groundingMetadata;let r=s.urlContextMetadata;if(typeof r=="object"&&r!==null&&Object.keys(r).length>0&&(n.candidates[o].urlContextMetadata=r),s.content){if(!s.content.parts)continue;n.candidates[o].content||(n.candidates[o].content={role:s.content.role||"user",parts:[]});for(let a of s.content.parts){if("text"in a&&a.text==="")continue;if(Object.keys(a).length===0)throw new d(u.INVALID_CONTENT,"Part should have at least one property, but there are none. This is likely caused by a malformed response from the backend.");let c=v({...a});Object.keys(c).length>0&&n.candidates[o].content.parts.push(c)}}}return n}var Bo=[u.FETCH_ERROR,u.ERROR,u.API_NOT_ENABLED];function pt(){return new d(u.API_NOT_ENABLED,"Local LanguageModel API not available in this environment.")}async function Wn(t,e,n,i,s){let o=async()=>({response:await i(),inferenceSource:ut.ON_DEVICE}),r=async()=>({response:await s(),inferenceSource:ut.IN_CLOUD}),a=async()=>n?n.isAvailable(t):!1;switch(e){case void 0:case I.ONLY_IN_CLOUD:return r();case I.ONLY_ON_DEVICE:{let c=n?await n.getOnDeviceStatus(t,{waitForDownload:!0}):"unavailable";switch(c){case"available":case"request-not-supported":return o();case"not-initialized":throw new d(u.DEVICE_MODEL_NOT_INITIALIZED,"The on-device model has not been downloaded. Call initializeDeviceModel() after a user interaction to start the download before making on-device requests.");case"unavailable":throw pt();case"download-in-progress":throw new d(u.ERROR,"On-device model download is still in progress.");default:{let l=c;throw new d(u.ERROR,`Unexpected on-device status: ${l}`)}}}case I.PREFER_ON_DEVICE:return await a()?o():r();case I.PREFER_IN_CLOUD:try{return await r()}catch(c){if(c instanceof d&&Bo.includes(c.code)&&await a())return o();throw c}default:throw new d(u.ERROR,`Unexpected inference mode: ${e}`)}}async function $o(t,e,n,i){return n=Vn(n),t.backend.backendType===L.GOOGLE_AI&&(n=zn(n)),Tt({task:"streamGenerateContent",model:e,apiSettings:t,stream:!0,singleRequestOptions:i},JSON.stringify(n))}async function qn(t,e,n,i,s){let o=await Wn(n,t.inferenceMode,i,()=>i.generateContentStream(n),()=>$o(t,e,n,s));return Po(o.response,t,o.inferenceSource)}async function jo(t,e,n,i){return n=Vn(n),t.backend.backendType===L.GOOGLE_AI&&(n=zn(n)),Tt({model:e,task:"generateContent",apiSettings:t,stream:!1,singleRequestOptions:i},JSON.stringify(n))}async function Kn(t,e,n,i,s){let o=await Wn(n,t.inferenceMode,i,()=>i.generateContent(n),()=>jo(t,e,n,s)),r=await Go(o.response,t);return{response:Se(r,o.inferenceSource)}}async function Go(t,e){let n=await t.json();return e.backend.backendType===L.GOOGLE_AI?It(n):n}var xn="SILENT_ERROR",Fn=10,mt=class{constructor(e,n,i){this.params=n,this.requestOptions=i,this._history=[],this._sendPromise=Promise.resolve(),this._apiSettings=e}async getHistory(){return await this._sendPromise,P(this._history).map(e=>({...e,parts:e.parts?e.parts.map(v):[]}))}async _sendMessage(e,n){let i={};await this._sendPromise;let s=[];return this._sendPromise=this._sendPromise.then(async()=>{let o,r=0,a=this.requestOptions?.maxSequentialFunctionCalls??Fn;do{let c;if(o){r++;let h=await this._callFunctionsAsNeeded(o);c=te(h)}else c=te(e);let l=this._formatRequest(c,[...s]);s.push(c);let f=await this._callGenerateContent(l,n);if(f)if(i=f,o=this._getCallableFunctionCalls(f.response),f.response.candidates&&f.response.candidates.length>0){let h={parts:f.response.candidates?.[0].content.parts||[],role:f.response.candidates?.[0].content.role||"model"};s.push(P(h))}else{let h=j(f.response);h&&_.warn(`sendMessage() was unsuccessful. ${h}. Inspect response object for details.`)}else o=void 0}while(o&&r<a);o&&r>=a&&_.warn(`Automatic function calling exceeded the limit of ${a} function calls. Returning last model response.`)}),await this._sendPromise,this._history=this._history.concat(s),i}async _sendMessageStream(e,n){await this._sendPromise;let i=[],o=(async()=>{let r,a=0,c=this.requestOptions?.maxSequentialFunctionCalls??Fn,l;do{let f;if(r){a++;let p=await this._callFunctionsAsNeeded(r);f=te(p)}else f=te(e);let h=this._formatRequest(f,[...i]);if(i.push(f),l=await this._callGenerateContentStream(h,n),r=this._getCallableFunctionCalls(l.firstValue),r&&l.firstValue&&l.firstValue.candidates&&l.firstValue.candidates.length>0){let p={...l.firstValue.candidates[0].content};p.role||(p.role="model"),i.push(p)}}while(r&&a<c);return r&&a>=c&&_.warn(`Automatic function calling exceeded the limit of ${c} function calls. Returning last model response.`),{stream:l.stream,response:l.response}})();return this._sendPromise=this._sendPromise.then(async()=>o).catch(r=>{throw new Error(xn)}).then(r=>r.response).then(r=>{if(r.candidates&&r.candidates.length>0){this._history=this._history.concat(i);let a={...r.candidates[0].content};a.role||(a.role="model"),this._history.push(P(a))}else{let a=j(r);a&&_.warn(`sendMessageStream() was unsuccessful. ${a}. Inspect response object for details.`)}}).catch(r=>{r.message!==xn&&r.name!=="AbortError"&&_.error(r)}),o}_getCallableFunctionCalls(e){let n=this.params?.tools?.find(s=>s.functionDeclarations);if(!n?.functionDeclarations)return;let i=$n(e);if(i){for(let s of i)if(!n.functionDeclarations?.some(r=>r.name===s.name&&typeof r.functionReference=="function"))return;return i}}async _callFunctionsAsNeeded(e){let n=[],i=[],s=this.params?.tools?.find(o=>o.functionDeclarations);if(s&&s.functionDeclarations){for(let r of e){let a=s.functionDeclarations.find(c=>c.name===r.name);if(a?.functionReference){let c=Promise.resolve(a.functionReference(r.args)).catch(l=>{let f=new d(u.ERROR,`Error in user-defined function "${a.name}": ${l.message}`);throw f.stack=l.stack,f});n.push({name:r.name,id:r.id,results:c}),i.push(c)}}await Promise.all(i);let o=[];for(let{name:r,id:a,results:c}of n){let l={name:r,response:await c};a&&(l.id=a),o.push({type:"functionResponse",functionResponse:l})}return o}else throw new d(u.REQUEST_ERROR,'No function declarations were provided in "tools".')}};var Vo=["text","inlineData","functionCall","functionResponse","thought","thoughtSignature"],zo={user:["text","inlineData","functionResponse"],function:["functionResponse"],model:["text","functionCall","thought","thoughtSignature"],system:["text"]},Un={user:["model"],function:["model"],model:["user","function"],system:[]};function Wo(t){let e=null;for(let n of t){let{role:i,parts:s}=n;if(!e&&i!=="user")throw new d(u.INVALID_CONTENT,`First Content should be with role 'user', got ${i}`);if(!Ln.includes(i))throw new d(u.INVALID_CONTENT,`Each item should include role field. Got ${i} but valid roles are: ${JSON.stringify(Ln)}`);if(!Array.isArray(s))throw new d(u.INVALID_CONTENT,"Content should have 'parts' property with an array of Parts");if(s.length===0)throw new d(u.INVALID_CONTENT,"Each Content should have at least one part");let o={text:0,inlineData:0,functionCall:0,functionResponse:0,thought:0,thoughtSignature:0,fileData:0,executableCode:0,codeExecutionResult:0};for(let a of s){if(a.type)o[a.type]+=1;else for(let c of["text","inlineData","functionCall","functionResponse","fileData","executableCode","codeExecutionResult"])c in a&&(o[c]+=1);"thought"in a&&a.thought&&(o.thought+=1),"thoughtSignature"in a&&a.thoughtSignature&&(o.thoughtSignature+=1)}let r=zo[i];for(let a of Vo)if(!r.includes(a)&&o[a]>0)throw new d(u.INVALID_CONTENT,`Content with role '${i}' can't contain '${a}' part`);if(e&&!Un[i].includes(e.role))throw new d(u.INVALID_CONTENT,`Content with role '${i}' can't follow '${e.role}'. Valid previous roles: ${JSON.stringify(Un)}`);e=n}}var gt=class extends mt{constructor(e,n,i,s,o){super(e,s,o),this.model=n,this.chromeAdapter=i,this.params=s,this.requestOptions=o,s?.history&&(Wo(s.history),this._history=P(s.history)),this.params?.systemInstruction!=null&&(this.params={...this.params,systemInstruction:Ct(this.params.systemInstruction)})}_formatRequest(e,n){return{safetySettings:this.params?.safetySettings,generationConfig:this.params?.generationConfig,tools:this.params?.tools,toolConfig:this.params?.toolConfig,systemInstruction:this.params?.systemInstruction,contents:[...this._history,...n,e]}}_callGenerateContent(e,n){return Kn(this._apiSettings,this.model,e,this.chromeAdapter,{...this.requestOptions,...n})}_callGenerateContentStream(e,n){return qn(this._apiSettings,this.model,e,this.chromeAdapter,{...this.requestOptions,...n})}async sendMessage(e,n){return this._sendMessage(e,n)}async sendMessageStream(e,n){return this._sendMessageStream(e,n)}};async function qo(t,e,n,i){n=ko(n);let s="";if(t.backend.backendType===L.GOOGLE_AI){let r=Do(n,e);s=JSON.stringify(r)}else s=JSON.stringify(n);return(await Tt({model:e,task:"countTokens",apiSettings:t,stream:!1,singleRequestOptions:i},s)).json()}async function Ko(t,e,n,i){if(t.inferenceMode===I.ONLY_ON_DEVICE)throw new d(u.UNSUPPORTED,"countTokens() is not supported for on-device models.");return qo(t,e,n,i)}var Et=class extends ft{constructor(e,n,i,s){super(e,n.model),this.chromeAdapter=s,this.generationConfig=n.generationConfig||{},Yo(this.generationConfig),this.safetySettings=n.safetySettings||[],this.tools=n.tools,this.toolConfig=n.toolConfig,this.systemInstruction=Ct(n.systemInstruction),this.requestOptions=i||{},s&&(this._apiSettings.inferenceMode=s.mode)}async initializeDeviceModel(e){let n=this._apiSettings.inferenceMode;if(!n||n===I.ONLY_IN_CLOUD)return;if(!this.chromeAdapter){if(n===I.ONLY_ON_DEVICE)throw pt();return}if(await this.chromeAdapter.downloadIfAvailable(e)===U.UNAVAILABLE){let s=pt();if(n===I.ONLY_ON_DEVICE)throw s;_.debug(s.message)}await this.chromeAdapter.downloadPromise}async generateContent(e,n){let i=ct(e);return Kn(this._apiSettings,this.model,{generationConfig:this.generationConfig,safetySettings:this.safetySettings,tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,...i},this.chromeAdapter,{...this.requestOptions,...n})}async generateContentStream(e,n){let i=ct(e),{stream:s,response:o}=await qn(this._apiSettings,this.model,{generationConfig:this.generationConfig,safetySettings:this.safetySettings,tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,...i},this.chromeAdapter,{...this.requestOptions,...n});return{stream:s,response:o}}startChat(e){return new gt(this._apiSettings,this.model,this.chromeAdapter,{tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,generationConfig:this.generationConfig,safetySettings:this.safetySettings,...e},this.requestOptions)}async countTokens(e,n){let i=ct(e);return Ko(this._apiSettings,this.model,i,{...this.requestOptions,...n})}};function Yo(t){if(t.thinkingConfig?.thinkingBudget!=null&&t.thinkingConfig?.thinkingLevel)throw new d(u.UNSUPPORTED,"Cannot set both thinkingBudget and thinkingLevel in a config.");if(t.responseSchema!=null&&t.responseJsonSchema!=null)throw new d(u.UNSUPPORTED,"Cannot set both responseSchema and responseJsonSchema in a config.");if((t.responseSchema!=null||t.responseJsonSchema!=null)&&t.responseMimeType!=="application/json"&&t.responseMimeType!=="text/x.enum")throw new d(u.UNSUPPORTED,'responseMimeType must be set to "application/json" or "text/x.enum" if responseSchema or responseJsonSchema are set.')}var E=class{constructor(e){if(!e.type&&!e.anyOf)throw new d(u.INVALID_SCHEMA,"A schema must have either a 'type' or an 'anyOf' array of sub-schemas.");for(let n in e)this[n]=e[n];this.type=e.type,this.format=e.hasOwnProperty("format")?e.format:void 0,this.nullable=e.hasOwnProperty("nullable")?!!e.nullable:!1}toJSON(){let e={type:this.type};for(let n in this)this.hasOwnProperty(n)&&this[n]!==void 0&&(n!=="required"||this.type===V.OBJECT)&&(e[n]=this[n]);return e}static array(e){return new wt(e,e.items)}static object(e){return new At(e,e.properties,e.optionalProperties)}static string(e){return new Te(e)}static enumString(e){return new Te(e,e.enum)}static integer(e){return new bt(e)}static number(e){return new _t(e)}static boolean(e){return new yt(e)}static anyOf(e){return new St(e)}},bt=class extends E{constructor(e){super({type:V.INTEGER,...e})}},_t=class extends E{constructor(e){super({type:V.NUMBER,...e})}},yt=class extends E{constructor(e){super({type:V.BOOLEAN,...e})}},Te=class extends E{constructor(e,n){super({type:V.STRING,...e}),this.enum=n}toJSON(){let e=super.toJSON();return this.enum&&(e.enum=this.enum),e}},wt=class extends E{constructor(e,n){super({type:V.ARRAY,...e}),this.items=n}toJSON(){let e=super.toJSON();return e.items=this.items.toJSON(),e}},At=class extends E{constructor(e,n,i=[]){super({type:V.OBJECT,...e}),this.properties=n,this.optionalProperties=i}toJSON(){let e=super.toJSON();e.properties={...this.properties};let n=[];if(this.optionalProperties){for(let i of this.optionalProperties)if(!this.properties.hasOwnProperty(i))throw new d(u.INVALID_SCHEMA,`Property "${i}" specified in "optionalProperties" does not exist.`)}for(let i in this.properties)this.properties.hasOwnProperty(i)&&(e.properties[i]=this.properties[i].toJSON(),this.optionalProperties.includes(i)||n.push(i));return n.length>0&&(e.required=n),delete e.optionalProperties,e}},St=class extends E{constructor(e){if(e.anyOf.length===0)throw new d(u.INVALID_SCHEMA,"The 'anyOf' array must not be empty.");super({...e,type:void 0}),this.anyOf=e.anyOf}toJSON(){let e=super.toJSON();return this.anyOf&&Array.isArray(this.anyOf)&&(e.anyOf=this.anyOf.map(n=>n.toJSON())),e}};var Jo="audio-processor",xr=`
  class AudioProcessor extends AudioWorkletProcessor {
    constructor(options) {
      super();
      this.targetSampleRate = options.processorOptions.targetSampleRate;
      // 'sampleRate' is a global variable available inside the AudioWorkletGlobalScope,
      // representing the native sample rate of the AudioContext.
      this.inputSampleRate = sampleRate;
    }

    /**
     * This method is called by the browser's audio engine for each block of audio data.
     * Input is a single input, with a single channel (input[0][0]).
     */
    process(inputs) {
      const input = inputs[0];
      if (input && input.length > 0 && input[0].length > 0) {
        const pcmData = input[0]; // Float32Array of raw audio samples.
        
        // Simple linear interpolation for resampling.
        const resampled = new Float32Array(Math.round(pcmData.length * this.targetSampleRate / this.inputSampleRate));
        const ratio = pcmData.length / resampled.length;
        for (let i = 0; i < resampled.length; i++) {
          resampled[i] = pcmData[Math.floor(i * ratio)];
        }

        // Convert Float32 (-1, 1) samples to Int16 (-32768, 32767)
        const resampledInt16 = new Int16Array(resampled.length);
        for (let i = 0; i < resampled.length; i++) {
          const sample = Math.max(-1, Math.min(1, resampled[i]));
          if (sample < 0) {
            resampledInt16[i] = sample * 32768;
          } else {
            resampledInt16[i] = sample * 32767;
          }
        }
        
        this.port.postMessage(resampledInt16);
      }
      // Return true to keep the processor alive and processing the next audio block.
      return true;
    }
  }

  // Register the processor with a name that can be used to instantiate it from the main thread.
  registerProcessor('${Jo}', AudioProcessor);
`;function Yn(t=le(),e){t=se(t);let n=J(t,z),i=e?.backend??new G,s=Eo(i),o=n.getImmediate({identifier:s}),r=o.options;if(r){let a=e?.useLimitedUseAppCheckTokens,c=!!r.useLimitedUseAppCheckTokens;if(a!=null&&!!a!==c)throw new d(u.ALREADY_INITIALIZED,`getAI() has already been called for app "${t.name}" and this backend with useLimitedUseAppCheckTokens: ${c}. This option cannot be changed after the AI instance has been initialized. Pass the desired options to the first getAI() call for this app and backend, or omit useLimitedUseAppCheckTokens to reuse the existing instance.`);return o}return o.options={useLimitedUseAppCheckTokens:e?.useLimitedUseAppCheckTokens??!1},o}var Xo=["mode","onDeviceParams","inCloudParams"];function Jn(t,e,n){let i=e,s;if(i.mode){for(let a of Object.keys(e))Xo.includes(a)||_.warn(`When a hybrid inference mode is specified (mode is currently set to ${i.mode}), "${a}" cannot be configured at the top level. Configuration for in-cloud and on-device must be done separately in inCloudParams and onDeviceParams. Configuration values set outside of inCloudParams and onDeviceParams will be ignored.`);s=i.inCloudParams||{model:go}}else s=e;if(!s.model)throw new d(u.NO_MODEL,"Must provide a model name. Example: getGenerativeModel({ model: 'my-model-name' })");let o=t.chromeAdapterFactory?.(i.mode,typeof window>"u"?void 0:window,i.onDeviceParams),r=new Et(t,s,n,o);return r._apiSettings.inferenceMode=i.mode,r}function Qo(){x(new S(z,yo,"PUBLIC").setMultipleInstances(!0)),R(Dn,lt),R(Dn,lt,"esm2020")}Qo();var vt=t=>E.array({items:E.string(),description:t}),Zo=E.object({properties:{ime_jedi:E.string({description:"Ime jedi. Prazno, \u010De pro\u0161nja ni za jed."}),stevilo_oseb:E.integer({description:"Za koliko oseb so koli\u010Dine. 4, \u010De uporabnik ne pove druga\u010De."}),cas_v_minutah:E.integer({description:"Skupni \u010Das priprave in kuhanja v minutah"}),sestavine:vt('Vsaka sestavina posebej, npr. "500 g mleto meso", "3 jajca", "2 \u017Elici ~olj\u010Dno olje", "~sol"'),postopek:vt('Koraki v velelniku, npr. "\u010Cebulo sesekljaj in jo zlato prepra\u017Ei."'),priloge:E.array({description:"Natanko 3 razli\u010Dne priloge, najprimernej\u0161a prva. Prazno, \u010De jed prilogo \u017Ee vsebuje ali je ne potrebuje.",items:E.object({properties:{ime_priloge:E.string({description:'Kratko ime, npr. "Ri\u017E" ali "Pire krompir"'}),sestavine_priloge:vt('Samo sestavine priloge, v enaki obliki kot pri jedi, npr. "300 g ri\u017E"'),priprava:E.string({description:"Priprava priloge v dveh do \u0161tirih stavkih, z razmerjem vode, \u010Dasom in znakom, da je pripravljena"})}})})}}),er=`Si izku\u0161en kuhar in pi\u0161e\u0161 recepte v pravilni knji\u017Eni sloven\u0161\u010Dini za doma\u010Do kuhinjo v Sloveniji.
Uporabnik napi\u0161e, kaj bi jedel. Vrni en preverjen, izvedljiv recept, ki upo\u0161teva vse njegove \u017Eelje, omejitve in alergije. Koli\u010Dine naj bodo za toliko oseb, kot \u017Eeli, sicer za 4 osebe, in naj bodo za to \u0161tevilo smiselne. Pri tradicionalnih jedeh se dr\u017Ei obi\u010Dajnih sestavin.
Sestavine: najprej koli\u010Dina, nato enota, nato ime v imenovalniku, kakor na nakupovalnem seznamu, npr. "500 g mleto meso", "2 plo\u010Devinki pelati", "3 jajca", "2 dl sladka smetana", "2 stroka \u010Desen".
Dovoljene enote: g, kg, ml, dl, l, \u017Elica, \u017Eli\u010Dka, strok, \u0161\u010Depec, plo\u010Devinka, vre\u010Dka, kozarec, lon\u010Dek, \u0161opek, zavitek, rezina; kose napi\u0161i samo s \u0161tevilom, npr. "2 \u010Debula". Brez opomb v oklepajih.
Pred ime osnovne zaloge, torej pred sol, poper, vsako olje, kis, suhe za\u010Dimbe in majhne koli\u010Dine moke ali sladkorja, vedno daj znak ~, npr. "2 \u017Elici ~olj\u010Dno olje", "1 \u017Eli\u010Dka ~mleta paprika", "~sol".
Vse sestavine iz postopka morajo biti na seznamu sestavin. Izberi, kar se dobi v obi\u010Dajni slovenski trgovini.
Postopek: 6 do 10 podrobnih korakov v velelniku druge osebe ednine, brez \u0161tevilk, razumljivih tudi za\u010Detniku. Za\u010Dni s pripravo: kako veliko narezati posamezno sestavino in kaj prej segreti. Pri vsakem koraku toplotne obdelave navedi mo\u010D ognja ali temperaturo pe\u010Dice, \u010Das in znak, po katerem se prepozna, da je pripravljeno (barva, gostota, mehkoba). Dodaj kratek nasvet tam, kjer gre rado kaj narobe. Koraki naj si sledijo tako, da je vse hkrati toplo.
V postopku ne navajaj skupnih koli\u010Din s seznama, ker se te prera\u010Dunajo po \u0161tevilu oseb; pi\u0161i npr. "polovico masla" ali "vode v dvakratni koli\u010Dini ri\u017Ea".
Pri mesu, ribah in jajcih natan\u010Dno navedi, kako se prepozna, da so varno pe\u010Deni, pri perutnini tudi 75 \xB0C v sredini.
Priloge: \u010De se jed obi\u010Dajno je s prilogo, npr. meso ali riba v omaki, priloge ne vklju\u010Di v sestavine jedi, ampak predlagaj natanko 3 razli\u010Dne priloge, ki se k njej najbolje podajo, za enako \u0161tevilo oseb in ob upo\u0161tevanju istih omejitev in alergij. \u010Ce uporabnik prilogo dolo\u010Di sam ali jo jed \u017Ee vsebuje (testenine, ri\u017Eota, pica, enolon\u010Dnica), in pri juhah ter sladicah, naj bo seznam prilog prazen.
\u010Ce pro\u0161nja ni povezana s hrano, vrni prazno ime in prazne sezname.`,kt=null;window.NakupAI=async(t,e,n)=>{if(!kt){let s=We(t,"ai");kn(s,{provider:new pe(e.key),isTokenAutoRefreshEnabled:!0}),kt=Jn(Yn(s,{backend:new G}),{model:e.model,systemInstruction:er,generationConfig:{responseMimeType:"application/json",responseSchema:Zo,maxOutputTokens:8192}},{timeout:45e3})}let i=JSON.parse((await kt.generateContent(n)).response.text());return{t:i.ime_jedi,p:i.stevilo_oseb,m:i.cas_v_minutah,s:i.sestavine,d:i.postopek,pr:(i.priloge||[]).map(s=>({n:s.ime_priloge,s:s.sestavine_priloge,d:s.priprava}))}};})();
/*! Bundled license information:

@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/util/dist/index.esm.js:
@firebase/logger/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2022 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
  (**
   * @license
   * Copyright 2017 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2021 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
  (**
   * @license
   * Copyright 2022 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2020 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2025 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/util/dist/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2025 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/component/dist/esm/index.esm.js:
@firebase/app/dist/esm/index.esm.js:
@firebase/app/dist/esm/index.esm.js:
@firebase/app/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/app/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2019 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2023 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/app/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2019 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2026 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

firebase/app/dist/esm/index.esm.js:
@firebase/app-check/dist/esm/index.esm.js:
@firebase/app-check/dist/esm/index.esm.js:
@firebase/app-check/dist/esm/index.esm.js:
@firebase/app-check/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2020 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/app-check/dist/esm/index.esm.js:
@firebase/app-check/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2021 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2024 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/ai/dist/esm/index.esm.js:
@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2024 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2025 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2025 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2024 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2026 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2024 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
  (**
   * @license
   * Copyright 2025 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)

@firebase/ai/dist/esm/index.esm.js:
  (**
   * @license
   * Copyright 2026 Google LLC
   *
   * Licensed under the Apache License, Version 2.0 (the "License");
   * you may not use this file except in compliance with the License.
   * You may obtain a copy of the License at
   *
   *   http://www.apache.org/licenses/LICENSE-2.0
   *
   * Unless required by applicable law or agreed to in writing, software
   * distributed under the License is distributed on an "AS IS" BASIS,
   * WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   * See the License for the specific language governing permissions and
   * limitations under the License.
   *)
*/
