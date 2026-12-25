(()=>{var Dt=()=>{};var Pt=function(t){let e=[],n=0;for(let s=0;s<t.length;s++){let i=t.charCodeAt(s);i<128?e[n++]=i:i<2048?(e[n++]=i>>6|192,e[n++]=i&63|128):(i&64512)===55296&&s+1<t.length&&(t.charCodeAt(s+1)&64512)===56320?(i=65536+((i&1023)<<10)+(t.charCodeAt(++s)&1023),e[n++]=i>>18|240,e[n++]=i>>12&63|128,e[n++]=i>>6&63|128,e[n++]=i&63|128):(e[n++]=i>>12|224,e[n++]=i>>6&63|128,e[n++]=i&63|128)}return e},Qn=function(t){let e=[],n=0,s=0;for(;n<t.length;){let i=t[n++];if(i<128)e[s++]=String.fromCharCode(i);else if(i>191&&i<224){let o=t[n++];e[s++]=String.fromCharCode((i&31)<<6|o&63)}else if(i>239&&i<365){let o=t[n++],r=t[n++],a=t[n++],c=((i&7)<<18|(o&63)<<12|(r&63)<<6|a&63)-65536;e[s++]=String.fromCharCode(55296+(c>>10)),e[s++]=String.fromCharCode(56320+(c&1023))}else{let o=t[n++],r=t[n++];e[s++]=String.fromCharCode((i&15)<<12|(o&63)<<6|r&63)}}return e.join("")},ne={byteToCharMap_:null,charToByteMap_:null,byteToCharMapWebSafe_:null,charToByteMapWebSafe_:null,ENCODED_VALS_BASE:"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789",get ENCODED_VALS(){return this.ENCODED_VALS_BASE+"+/="},get ENCODED_VALS_WEBSAFE(){return this.ENCODED_VALS_BASE+"-_."},HAS_NATIVE_SUPPORT:typeof atob=="function",encodeByteArray(t,e){if(!Array.isArray(t))throw Error("encodeByteArray takes an array as a parameter");this.init_();let n=e?this.byteToCharMapWebSafe_:this.byteToCharMap_,s=[];for(let i=0;i<t.length;i+=3){let o=t[i],r=i+1<t.length,a=r?t[i+1]:0,c=i+2<t.length,l=c?t[i+2]:0,f=o>>2,h=(o&3)<<4|a>>4,p=(a&15)<<2|l>>6,A=l&63;c||(A=64,r||(p=64)),s.push(n[f],n[h],n[p],n[A])}return s.join("")},encodeString(t,e){return this.HAS_NATIVE_SUPPORT&&!e?btoa(t):this.encodeByteArray(Pt(t),e)},decodeString(t,e){return this.HAS_NATIVE_SUPPORT&&!e?atob(t):Qn(this.decodeStringToByteArray(t,e))},decodeStringToByteArray(t,e){this.init_();let n=e?this.charToByteMapWebSafe_:this.charToByteMap_,s=[];for(let i=0;i<t.length;){let o=n[t.charAt(i++)],a=i<t.length?n[t.charAt(i)]:0;++i;let l=i<t.length?n[t.charAt(i)]:64;++i;let h=i<t.length?n[t.charAt(i)]:64;if(++i,o==null||a==null||l==null||h==null)throw new Ie;let p=o<<2|a>>4;if(s.push(p),l!==64){let A=a<<4&240|l>>2;if(s.push(A),h!==64){let z=l<<6&192|h;s.push(z)}}}return s},init_(){if(!this.byteToCharMap_){this.byteToCharMap_={},this.charToByteMap_={},this.byteToCharMapWebSafe_={},this.charToByteMapWebSafe_={};for(let t=0;t<this.ENCODED_VALS.length;t++)this.byteToCharMap_[t]=this.ENCODED_VALS.charAt(t),this.charToByteMap_[this.byteToCharMap_[t]]=t,this.byteToCharMapWebSafe_[t]=this.ENCODED_VALS_WEBSAFE.charAt(t),this.charToByteMapWebSafe_[this.byteToCharMapWebSafe_[t]]=t,t>=this.ENCODED_VALS_BASE.length&&(this.charToByteMap_[this.ENCODED_VALS_WEBSAFE.charAt(t)]=t,this.charToByteMapWebSafe_[this.ENCODED_VALS.charAt(t)]=t)}}},Ie=class extends Error{constructor(){super(...arguments),this.name="DecodeBase64StringError"}},Zn=function(t){let e=Pt(t);return ne.encodeByteArray(e,!0)},ve=function(t){return Zn(t).replace(/\./g,"")},Mt=function(t){try{return ne.decodeString(t,!0)}catch(e){console.error("base64Decode failed: ",e)}return null};function P(t){return xt(void 0,t)}function xt(t,e){if(!(e instanceof Object))return e;switch(e.constructor){case Date:let n=e;return new Date(n.getTime());case Object:t===void 0&&(t={});break;case Array:t=[];break;default:return e}for(let n in e)!e.hasOwnProperty(n)||!es(n)||(t[n]=xt(t[n],e[n]));return t}function es(t){return t!=="__proto__"}function q(){if(typeof self<"u")return self;if(typeof window<"u")return window;if(typeof global<"u")return global;throw new Error("Unable to locate global object.")}var ts=()=>q().__FIREBASE_DEFAULTS__,ns=()=>{if(typeof process>"u"||typeof process.env>"u")return;let t=process.env.__FIREBASE_DEFAULTS__;if(t)return JSON.parse(t)},ss=/^(?:(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*localhost|127\.0\.0\.1|\[::1\]|::1)$/i,is=/^(?:(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)*localhost|127\.0\.0\.1|\[::1\]):(\d{1,5})$/i,Nt=new Set;function Oe(t){Nt.has(t)||(Nt.add(t),console.warn(`[@firebase/util] ${t}`))}function os(t){if(typeof t!="string")return!1;let e=is.exec(t);if(!e)return!1;let n=Number(e[1]);return n>=1&&n<=65535}function rs(t){if(!t||typeof t!="object"||Array.isArray(t))return;let e=t;if("forceEnvironment"in e&&(Oe("Ignoring `forceEnvironment` in the __FIREBASE_DEFAULTS__ cookie."),delete e.forceEnvironment),"emulatorHosts"in e){let n=typeof location<"u"&&location?location.hostname:document.location?.hostname;if(!n||!ss.test(n))Oe(`Ignoring \`emulatorHosts\` in the __FIREBASE_DEFAULTS__ cookie because '${n||"unknown"}' is not a loopback address, so the SDK will connect to production services. Call connect*Emulator() to use the emulators here.`),delete e.emulatorHosts;else if(!e.emulatorHosts||typeof e.emulatorHosts!="object"||Array.isArray(e.emulatorHosts))delete e.emulatorHosts;else{for(let s of Object.keys(e.emulatorHosts)){let i=e.emulatorHosts[s];os(i)||(Oe(`Ignoring \`emulatorHosts.${s}\` in the __FIREBASE_DEFAULTS__ cookie because '${String(i)}' is not a loopback host, so '${s}' will connect to production. Call connect*Emulator() to use an emulator on another host.`),delete e.emulatorHosts[s])}Object.keys(e.emulatorHosts).length===0&&delete e.emulatorHosts}}return Object.keys(e).length>0?e:void 0}var as=()=>{if(typeof document>"u")return;let t;try{t=document.cookie.match(/__FIREBASE_DEFAULTS__=([^;]+)/)}catch{return}let e=t&&Mt(t[1]);return e?rs(JSON.parse(e)):void 0},cs=()=>{try{return Dt()||ts()||ns()||as()}catch(t){console.info(`Unable to get __FIREBASE_DEFAULTS__ due to: ${t}`);return}};var ke=()=>cs()?.config;var k=class{constructor(){this.reject=()=>{},this.resolve=()=>{},this.promise=new Promise((e,n)=>{this.resolve=e,this.reject=n})}wrapCallback(e){return(n,s)=>{n?this.reject(n):this.resolve(s),typeof e=="function"&&(this.promise.catch(()=>{}),e.length===1?e(n):e(n,s))}}};function Ft(){let t=typeof chrome=="object"?chrome.runtime:typeof browser=="object"?browser.runtime:void 0;return typeof t=="object"&&t.id!==void 0}function K(){try{return typeof indexedDB=="object"}catch{return!1}}function Ut(){return new Promise((t,e)=>{try{let n=!0,s="validate-browser-context-for-indexeddb-analytics-module",i=self.indexedDB.open(s);i.onsuccess=()=>{i.result.close(),n||self.indexedDB.deleteDatabase(s),t(!0)},i.onupgradeneeded=()=>{n=!1},i.onerror=()=>{e(i.error?.message||"")}}catch(n){e(n)}})}var ls="FirebaseError",T=class t extends Error{constructor(e,n,s){super(n),this.code=e,this.customData=s,this.name=ls,Object.setPrototypeOf(this,t.prototype),Error.captureStackTrace&&Error.captureStackTrace(this,H.prototype.create)}},H=class{constructor(e,n,s){this.service=e,this.serviceName=n,this.errors=s}create(e,...n){let s=n[0]||{},i=`${this.service}/${e}`,o=this.errors[e],r=o?us(o,s):"Error",a=`${this.serviceName}: ${r} (${i}).`;return new T(i,a,s)}};function us(t,e){try{let n=0,s="";for(;n<t.length;){let i=t.indexOf("{$",n);if(i===-1){s+=t.substring(n);break}let o=t.indexOf("}",i+2);if(o===-1){s+=t.substring(n);break}let r=t.substring(i+2,o),a=e[r];s+=t.substring(n,i)+(a!=null?String(a):`<${r}?>`),n=o+1}return s}catch{return t}}function se(t,e){if(t===e)return!0;let n=Object.keys(t),s=Object.keys(e);for(let i of n){if(!s.includes(i))return!1;let o=t[i],r=e[i];if(Lt(o)&&Lt(r)){if(!se(o,r))return!1}else if(o!==r)return!1}for(let i of s)if(!n.includes(i))return!1;return!0}function Lt(t){return t!==null&&typeof t=="object"}var ds=1e3,fs=2,hs=14400*1e3,ps=.5;function Ht(t,e=ds,n=fs){let s=e*Math.pow(n,t),i=Math.round(ps*s*(Math.random()-.5)*2);return Math.min(hs,s+i)}function ie(t){return t&&t._delegate?t._delegate:t}var S=class{constructor(e,n,s){this.name=e,this.instanceFactory=n,this.type=s,this.multipleInstances=!1,this.serviceProps={},this.instantiationMode="LAZY",this.onInstanceCreated=null}setInstantiationMode(e){return this.instantiationMode=e,this}setMultipleInstances(e){return this.multipleInstances=e,this}setServiceProps(e){return this.serviceProps=e,this}setInstanceCreatedCallback(e){return this.onInstanceCreated=e,this}};var B="[DEFAULT]";var De=class{constructor(e,n){this.name=e,this.container=n,this.component=null,this.instances=new Map,this.instancesDeferred=new Map,this.instancesOptions=new Map,this.onInitCallbacks=new Map}get(e){let n=this.normalizeInstanceIdentifier(e);if(!this.instancesDeferred.has(n)){let s=new k;if(this.instancesDeferred.set(n,s),this.isInitialized(n)||this.shouldAutoInitialize())try{let i=this.getOrInitializeService({instanceIdentifier:n});i&&s.resolve(i)}catch{}}return this.instancesDeferred.get(n).promise}getImmediate(e){let n=this.normalizeInstanceIdentifier(e?.identifier),s=e?.optional??!1;if(this.isInitialized(n)||this.shouldAutoInitialize())try{return this.getOrInitializeService({instanceIdentifier:n})}catch(i){if(s)return null;throw i}else{if(s)return null;throw Error(`Service ${this.name} is not available`)}}getComponent(){return this.component}setComponent(e){if(e.name!==this.name)throw Error(`Mismatching Component ${e.name} for Provider ${this.name}.`);if(this.component)throw Error(`Component for ${this.name} has already been provided`);if(this.component=e,!!this.shouldAutoInitialize()){if(gs(e))try{this.getOrInitializeService({instanceIdentifier:B})}catch{}for(let[n,s]of this.instancesDeferred.entries()){let i=this.normalizeInstanceIdentifier(n);try{let o=this.getOrInitializeService({instanceIdentifier:i});s.resolve(o)}catch{}}}}clearInstance(e=B){this.instancesDeferred.delete(e),this.instancesOptions.delete(e),this.instances.delete(e)}async delete(){let e=Array.from(this.instances.values());await Promise.all([...e.filter(n=>"INTERNAL"in n).map(n=>n.INTERNAL.delete()),...e.filter(n=>"_delete"in n).map(n=>n._delete())])}isComponentSet(){return this.component!=null}isInitialized(e=B){return this.instances.has(e)}getOptions(e=B){return this.instancesOptions.get(e)||{}}initialize(e={}){let{options:n={}}=e,s=this.normalizeInstanceIdentifier(e.instanceIdentifier);if(this.isInitialized(s))throw Error(`${this.name}(${s}) has already been initialized`);if(!this.isComponentSet())throw Error(`Component ${this.name} has not been registered yet`);let i=this.getOrInitializeService({instanceIdentifier:s,options:n});for(let[o,r]of this.instancesDeferred.entries()){let a=this.normalizeInstanceIdentifier(o);s===a&&r.resolve(i)}return i}onInit(e,n){let s=this.normalizeInstanceIdentifier(n),i=this.onInitCallbacks.get(s)??new Set;i.add(e),this.onInitCallbacks.set(s,i);let o=this.instances.get(s);return o&&e(o,s),()=>{i.delete(e)}}invokeOnInitCallbacks(e,n){let s=this.onInitCallbacks.get(n);if(s)for(let i of s)try{i(e,n)}catch{}}getOrInitializeService({instanceIdentifier:e,options:n={}}){let s=this.instances.get(e);if(!s&&this.component&&(s=this.component.instanceFactory(this.container,{instanceIdentifier:ms(e),options:n}),this.instances.set(e,s),this.instancesOptions.set(e,n),this.invokeOnInitCallbacks(s,e),this.component.onInstanceCreated))try{this.component.onInstanceCreated(this.container,e,s)}catch{}return s||null}normalizeInstanceIdentifier(e=B){return this.component?this.component.multipleInstances?e:B:e}shouldAutoInitialize(){return!!this.component&&this.component.instantiationMode!=="EXPLICIT"}};function ms(t){return t===B?void 0:t}function gs(t){return t.instantiationMode==="EAGER"}var oe=class{constructor(e){this.name=e,this.providers=new Map}addComponent(e){let n=this.getProvider(e.name);if(n.isComponentSet())throw new Error(`Component ${e.name} has already been registered with ${this.name}`);n.setComponent(e)}addOrOverwriteComponent(e){this.getProvider(e.name).isComponentSet()&&this.providers.delete(e.name),this.addComponent(e)}getProvider(e){if(this.providers.has(e))return this.providers.get(e);let n=new De(e,this);return this.providers.set(e,n),n}getProviders(){return Array.from(this.providers.values())}};var Bt;(function(t){t.LAZY="LAZY",t.EAGER="EAGER",t.EXPLICIT="EXPLICIT"})(Bt||(Bt={}));var $t;(function(t){t.PUBLIC="PUBLIC",t.PRIVATE="PRIVATE",t.VERSION="VERSION"})($t||($t={}));var Es=[],g;(function(t){t[t.DEBUG=0]="DEBUG",t[t.VERBOSE=1]="VERBOSE",t[t.INFO=2]="INFO",t[t.WARN=3]="WARN",t[t.ERROR=4]="ERROR",t[t.SILENT=5]="SILENT"})(g||(g={}));var bs={debug:g.DEBUG,verbose:g.VERBOSE,info:g.INFO,warn:g.WARN,error:g.ERROR,silent:g.SILENT},_s=g.INFO,ys={[g.DEBUG]:"log",[g.VERBOSE]:"log",[g.INFO]:"info",[g.WARN]:"warn",[g.ERROR]:"error"},ws=(t,e,...n)=>{if(e<t.logLevel)return;let s=new Date().toISOString(),i=ys[e];if(i)console[i](`[${s}]  ${t.name}:`,...n);else throw new Error(`Attempted to log a message with an invalid logType (value: ${e})`)},M=class{constructor(e){this.name=e,this._logLevel=_s,this._logHandler=ws,this._userLogHandler=null,Es.push(this)}get logLevel(){return this._logLevel}set logLevel(e){if(!(e in g))throw new TypeError(`Invalid value "${e}" assigned to \`logLevel\``);this._logLevel=e}setLogLevel(e){this._logLevel=typeof e=="string"?bs[e]:e}get logHandler(){return this._logHandler}set logHandler(e){if(typeof e!="function")throw new TypeError("Value assigned to `logHandler` must be a function");this._logHandler=e}get userLogHandler(){return this._userLogHandler}set userLogHandler(e){this._userLogHandler=e}debug(...e){this._userLogHandler&&this._userLogHandler(this,g.DEBUG,...e),this._logHandler(this,g.DEBUG,...e)}log(...e){this._userLogHandler&&this._userLogHandler(this,g.VERBOSE,...e),this._logHandler(this,g.VERBOSE,...e)}info(...e){this._userLogHandler&&this._userLogHandler(this,g.INFO,...e),this._logHandler(this,g.INFO,...e)}warn(...e){this._userLogHandler&&this._userLogHandler(this,g.WARN,...e),this._logHandler(this,g.WARN,...e)}error(...e){this._userLogHandler&&this._userLogHandler(this,g.ERROR,...e),this._logHandler(this,g.ERROR,...e)}};var As=(t,e)=>e.some(n=>t instanceof n),jt,Gt;function Ss(){return jt||(jt=[IDBDatabase,IDBObjectStore,IDBIndex,IDBCursor,IDBTransaction])}function Ts(){return Gt||(Gt=[IDBCursor.prototype.advance,IDBCursor.prototype.continue,IDBCursor.prototype.continuePrimaryKey])}var Vt=new WeakMap,Le=new WeakMap,Wt=new WeakMap,Ne=new WeakMap,Me=new WeakMap;function Cs(t){let e=new Promise((n,s)=>{let i=()=>{t.removeEventListener("success",o),t.removeEventListener("error",r)},o=()=>{n(C(t.result)),i()},r=()=>{s(t.error),i()};t.addEventListener("success",o),t.addEventListener("error",r)});return e.then(n=>{n instanceof IDBCursor&&Vt.set(n,t)}).catch(()=>{}),Me.set(e,t),e}function Rs(t){if(Le.has(t))return;let e=new Promise((n,s)=>{let i=()=>{t.removeEventListener("complete",o),t.removeEventListener("error",r),t.removeEventListener("abort",r)},o=()=>{n(),i()},r=()=>{s(t.error||new DOMException("AbortError","AbortError")),i()};t.addEventListener("complete",o),t.addEventListener("error",r),t.addEventListener("abort",r)});Le.set(t,e)}var Pe={get(t,e,n){if(t instanceof IDBTransaction){if(e==="done")return Le.get(t);if(e==="objectStoreNames")return t.objectStoreNames||Wt.get(t);if(e==="store")return n.objectStoreNames[1]?void 0:n.objectStore(n.objectStoreNames[0])}return C(t[e])},set(t,e,n){return t[e]=n,!0},has(t,e){return t instanceof IDBTransaction&&(e==="done"||e==="store")?!0:e in t}};function zt(t){Pe=t(Pe)}function Os(t){return t===IDBDatabase.prototype.transaction&&!("objectStoreNames"in IDBTransaction.prototype)?function(e,...n){let s=t.call(re(this),e,...n);return Wt.set(s,e.sort?e.sort():[e]),C(s)}:Ts().includes(t)?function(...e){return t.apply(re(this),e),C(Vt.get(this))}:function(...e){return C(t.apply(re(this),e))}}function Is(t){return typeof t=="function"?Os(t):(t instanceof IDBTransaction&&Rs(t),As(t,Ss())?new Proxy(t,Pe):t)}function C(t){if(t instanceof IDBRequest)return Cs(t);if(Ne.has(t))return Ne.get(t);let e=Is(t);return e!==t&&(Ne.set(t,e),Me.set(e,t)),e}var re=t=>Me.get(t);function Kt(t,e,{blocked:n,upgrade:s,blocking:i,terminated:o}={}){let r=indexedDB.open(t,e),a=C(r);return s&&r.addEventListener("upgradeneeded",c=>{s(C(r.result),c.oldVersion,c.newVersion,C(r.transaction),c)}),n&&r.addEventListener("blocked",c=>n(c.oldVersion,c.newVersion,c)),a.then(c=>{o&&c.addEventListener("close",()=>o()),i&&c.addEventListener("versionchange",l=>i(l.oldVersion,l.newVersion,l))}).catch(()=>{}),a}var vs=["get","getKey","getAll","getAllKeys","count"],ks=["put","add","delete","clear"],xe=new Map;function qt(t,e){if(!(t instanceof IDBDatabase&&!(e in t)&&typeof e=="string"))return;if(xe.get(e))return xe.get(e);let n=e.replace(/FromIndex$/,""),s=e!==n,i=ks.includes(n);if(!(n in(s?IDBIndex:IDBObjectStore).prototype)||!(i||vs.includes(n)))return;let o=async function(r,...a){let c=this.transaction(r,i?"readwrite":"readonly"),l=c.store;return s&&(l=l.index(a.shift())),(await Promise.all([l[n](...a),i&&c.done]))[0]};return xe.set(e,o),o}zt(t=>({...t,get:(e,n,s)=>qt(e,n)||t.get(e,n,s),has:(e,n)=>!!qt(e,n)||t.has(e,n)}));var Ue=class{constructor(e){this.container=e}getPlatformInfoString(){return this.container.getProviders().map(n=>{if(Ds(n)){let s=n.getImmediate();return`${s.library}/${s.version}`}else return null}).filter(n=>n).join(" ")}};function Ds(t){return t.getComponent()?.type==="VERSION"}var He="@firebase/app",Yt="0.16.8";var O=new M("@firebase/app"),Ns="@firebase/app-compat",Ls="@firebase/analytics-compat",Ps="@firebase/analytics",Ms="@firebase/app-check-compat",xs="@firebase/app-check",Fs="@firebase/auth",Us="@firebase/auth-compat",Hs="@firebase/crashlytics",Bs="@firebase/database",$s="@firebase/data-connect",js="@firebase/database-compat",Gs="@firebase/functions",Vs="@firebase/functions-compat",Ws="@firebase/installations",zs="@firebase/installations-compat",qs="@firebase/messaging",Ks="@firebase/messaging-compat",Ys="@firebase/performance",Js="@firebase/performance-compat",Xs="@firebase/remote-config",Qs="@firebase/remote-config-compat",Zs="@firebase/storage",ei="@firebase/storage-compat",ti="@firebase/firestore",ni="@firebase/ai",si="@firebase/firestore-compat",ii="firebase";var Be="[DEFAULT]",oi={[He]:"fire-core",[Ns]:"fire-core-compat",[Ps]:"fire-analytics",[Ls]:"fire-analytics-compat",[xs]:"fire-app-check",[Ms]:"fire-app-check-compat",[Fs]:"fire-auth",[Us]:"fire-auth-compat",[Hs]:"fire-cls",[Bs]:"fire-rtdb",[$s]:"fire-data-connect",[js]:"fire-rtdb-compat",[Gs]:"fire-fn",[Vs]:"fire-fn-compat",[Ws]:"fire-iid",[zs]:"fire-iid-compat",[qs]:"fire-fcm",[Ks]:"fire-fcm-compat",[Ys]:"fire-perf",[Js]:"fire-perf-compat",[Xs]:"fire-rc",[Qs]:"fire-rc-compat",[Zs]:"fire-gcs",[ei]:"fire-gcs-compat",[ti]:"fire-fst",[si]:"fire-fst-compat",[ni]:"fire-vertex","fire-js":"fire-js",[ii]:"fire-js-all"};var ce=new Map,ri=new Map,$e=new Map;function Jt(t,e){try{t.container.addComponent(e)}catch(n){O.debug(`Component ${e.name} failed to register with FirebaseApp ${t.name}`,n)}}function x(t){let e=t.name;if($e.has(e))return O.debug(`There were multiple attempts to register component ${e}.`),!1;$e.set(e,t);for(let n of ce.values())Jt(n,t);for(let n of ri.values())Jt(n,t);return!0}function J(t,e){let n=t.container.getProvider("heartbeat").getImmediate({optional:!0});return n&&n.triggerHeartbeat(),t.container.getProvider(e)}function en(t){return t==null?!1:t.settings!==void 0}var ai={"no-app":"No Firebase App '{$appName}' has been created - call initializeApp() first","bad-app-name":"Illegal App name: '{$appName}'","duplicate-app":"Firebase App named '{$appName}' already exists with different {$mismatchedParam}. Existing: '{$oldValue}'. New: '{$newValue}'.","app-deleted":"Firebase App named '{$appName}' already deleted","server-app-deleted":"Firebase Server App has been deleted","no-options":"Need to provide options, when not being deployed to hosting via source.","invalid-app-argument":"firebase.{$appName}() takes either no argument or a Firebase App instance.","invalid-log-argument":"First argument to `onLog` must be null or a function.","idb-open":"Error thrown when opening IndexedDB. Original error: {$originalErrorMessage}.","idb-get":"Error thrown when reading from IndexedDB. Original error: {$originalErrorMessage}.","idb-set":"Error thrown when writing to IndexedDB. Original error: {$originalErrorMessage}.","idb-delete":"Error thrown when deleting from IndexedDB. Original error: {$originalErrorMessage}.","finalization-registry-not-supported":"FirebaseServerApp deleteOnDeref field defined but the JS runtime does not support FinalizationRegistry.","invalid-server-app-environment":"FirebaseServerApp is not for use in browser environments."},D=new H("app","Firebase",ai);var je=class{constructor(e,n,s){this._isDeleted=!1,this._options={...e},this._config={...n},this._name=n.name,this._automaticDataCollectionEnabled=n.automaticDataCollectionEnabled,this._container=s,this.container.addComponent(new S("app",()=>this,"PUBLIC"))}get automaticDataCollectionEnabled(){return this.checkDestroyed(),this._automaticDataCollectionEnabled}set automaticDataCollectionEnabled(e){this.checkDestroyed(),this._automaticDataCollectionEnabled=e}get name(){return this.checkDestroyed(),this._name}get options(){return this.checkDestroyed(),this._options}get config(){return this.checkDestroyed(),this._config}get container(){return this._container}get isDeleted(){return this._isDeleted}set isDeleted(e){this._isDeleted=e}checkDestroyed(){if(this.isDeleted)throw D.create("app-deleted",{appName:this._name})}};function ze(t,e={}){let n=t;typeof e!="object"&&(e={name:e});let s={name:Be,automaticDataCollectionEnabled:!0,...e},i=s.name;if(typeof i!="string"||!i)throw D.create("bad-app-name",{appName:String(i)});if(n||(n=ke()),!n)throw D.create("no-options");let o=ce.get(i);if(o)if(se(n,o.options)){if(se(s,o.config))return o;throw D.create("duplicate-app",{appName:i,mismatchedParam:"config",oldValue:JSON.stringify(o.config),newValue:JSON.stringify(s)})}else throw D.create("duplicate-app",{appName:i,mismatchedParam:"options",oldValue:JSON.stringify(o.options),newValue:JSON.stringify(n)});let r=new oe(i);for(let c of $e.values())r.addComponent(c);let a=new je(n,s,r);return ce.set(i,a),a}function le(t=Be){let e=ce.get(t);if(!e&&t===Be&&ke())return ze();if(!e)throw D.create("no-app",{appName:t});return e}function R(t,e,n){let s=oi[t]??t;n&&(s+=`-${n}`);let i=s.match(/\s|\//),o=e.match(/\s|\//);if(i||o){let r=[`Unable to register library "${s}" with version "${e}":`];i&&r.push(`library name "${s}" contains illegal characters (whitespace or "/")`),i&&o&&r.push("and"),o&&r.push(`version name "${e}" contains illegal characters (whitespace or "/")`),O.warn(r.join(" "));return}x(new S(`${s}-version`,()=>({library:s,version:e}),"VERSION"))}var ci="firebase-heartbeat-database",li=1,Y="firebase-heartbeat-store",Fe=null;function tn(){return Fe||(Fe=Kt(ci,li,{upgrade:(t,e)=>{switch(e){case 0:try{t.createObjectStore(Y)}catch(n){console.warn(n)}}}}).catch(t=>{throw D.create("idb-open",{originalErrorMessage:t.message})})),Fe}async function ui(t){try{let n=(await tn()).transaction(Y),s=await n.objectStore(Y).get(nn(t));return await n.done,s}catch(e){if(e instanceof T)O.warn(e.message);else{let n=D.create("idb-get",{originalErrorMessage:e?.message});O.warn(n.message)}}}async function Xt(t,e){try{let s=(await tn()).transaction(Y,"readwrite");await s.objectStore(Y).put(e,nn(t)),await s.done}catch(n){if(n instanceof T)O.warn(n.message);else{let s=D.create("idb-set",{originalErrorMessage:n?.message});O.warn(s.message)}}}function nn(t){return`${t.name}!${t.options.appId}`}var di=1024,fi=30,Ge=class{constructor(e){this.container=e,this._heartbeatsCache=null;let n=this.container.getProvider("app").getImmediate();this._storage=new Ve(n),this._heartbeatsCachePromise=this._storage.read().then(s=>(this._heartbeatsCache=s,s))}async triggerHeartbeat(){try{let n=this.container.getProvider("platform-logger").getImmediate().getPlatformInfoString(),s=Qt();if(this._heartbeatsCache?.heartbeats==null&&(this._heartbeatsCache=await this._heartbeatsCachePromise,this._heartbeatsCache?.heartbeats==null)||this._heartbeatsCache.lastSentHeartbeatDate===s||this._heartbeatsCache.heartbeats.some(i=>i.date===s))return;if(this._heartbeatsCache.heartbeats.push({date:s,agent:n}),this._heartbeatsCache.heartbeats.length>fi){let i=pi(this._heartbeatsCache.heartbeats);this._heartbeatsCache.heartbeats.splice(i,1)}return this._storage.overwrite(this._heartbeatsCache)}catch(e){O.warn(e)}}async getHeartbeatsHeader(){try{if(this._heartbeatsCache===null&&await this._heartbeatsCachePromise,this._heartbeatsCache?.heartbeats==null||this._heartbeatsCache.heartbeats.length===0)return"";let e=Qt(),{heartbeatsToSend:n,unsentEntries:s}=hi(this._heartbeatsCache.heartbeats),i=ve(JSON.stringify({version:2,heartbeats:n}));return this._heartbeatsCache.lastSentHeartbeatDate=e,s.length>0?(this._heartbeatsCache.heartbeats=s,await this._storage.overwrite(this._heartbeatsCache)):(this._heartbeatsCache.heartbeats=[],this._storage.overwrite(this._heartbeatsCache)),i}catch(e){return O.warn(e),""}}};function Qt(){return new Date().toISOString().substring(0,10)}function hi(t,e=di){let n=[],s=t.slice();for(let i of t){let o=n.find(r=>r.agent===i.agent);if(o){if(o.dates.push(i.date),Zt(n)>e){o.dates.pop();break}}else if(n.push({agent:i.agent,dates:[i.date]}),Zt(n)>e){n.pop();break}s=s.slice(1)}return{heartbeatsToSend:n,unsentEntries:s}}var Ve=class{constructor(e){this.app=e,this._canUseIndexedDBPromise=this.runIndexedDBEnvironmentCheck()}async runIndexedDBEnvironmentCheck(){return K()?Ut().then(()=>!0).catch(()=>!1):!1}async read(){if(await this._canUseIndexedDBPromise){let n=await ui(this.app);return n?.heartbeats?n:{heartbeats:[]}}else return{heartbeats:[]}}async overwrite(e){if(await this._canUseIndexedDBPromise){let s=await this.read();return Xt(this.app,{lastSentHeartbeatDate:e.lastSentHeartbeatDate??s.lastSentHeartbeatDate,heartbeats:e.heartbeats})}else return}async add(e){if(await this._canUseIndexedDBPromise){let s=await this.read();return Xt(this.app,{lastSentHeartbeatDate:e.lastSentHeartbeatDate??s.lastSentHeartbeatDate,heartbeats:[...s.heartbeats,...e.heartbeats]})}else return}};function Zt(t){return ve(JSON.stringify({version:2,heartbeats:t})).length}function pi(t){if(t.length===0)return-1;let e=0,n=t[0].date;for(let s=1;s<t.length;s++)t[s].date<n&&(n=t[s].date,e=s);return e}function mi(t){x(new S("platform-logger",e=>new Ue(e),"PRIVATE")),x(new S("heartbeat",e=>new Ge(e),"PRIVATE")),R(He,Yt,t),R(He,Yt,"esm2020"),R("fire-js","")}var We="firebase-js-sdk-policy",gi=["https://www.googletagmanager.com/gtag/js","https://apis.google.com/js/api.js","https://www.google.com/recaptcha/api.js","https://www.google.com/recaptcha/enterprise.js"],ae,sn=!1;function on(t){if(!gi.some(n=>t.startsWith(n)&&(t.length===n.length||t.charAt(n.length)==="?")))throw new TypeError(`Firebase: Refusing to load untrusted script URL: ${t}`);return t}function Ei(){if(ae===void 0){ae=null;let t=typeof window<"u"?window.trustedTypes:void 0;if(t?.createPolicy)try{ae=t.createPolicy(We,{createScriptURL:on})}catch{sn=!0}}return ae}function rn(t,e){on(e);let n=Ei();if(n){t.src=n.createScriptURL(e);return}try{t.src=e}catch(s){throw sn&&O.error(`Unable to load ${e} because this page requires Trusted Types for scripts but does not allow the "${We}" Trusted Types policy. To fix this, add "${We}" to the trusted-types directive of the page's Content-Security-Policy.`),s}}mi("");var bi="firebase",_i="13.5.0";R(bi,_i,"app");var Ke=new Map,hn={activated:!1,tokenObservers:[]},yi={initialized:!1,enabled:!1};function m(t){return Ke.get(t)||{...hn}}function wi(t,e){return Ke.set(t,e),Ke.get(t)}function me(){return yi}var pn="https://content-firebaseappcheck.googleapis.com/v1";var Ai="exchangeRecaptchaEnterpriseToken",Si="exchangeDebugToken",an={RETRIAL_MIN_WAIT:30*1e3,RETRIAL_MAX_WAIT:960*1e3},mn=60*1e3,Ti=1440*60*1e3;var Ye=class{constructor(e,n,s,i,o){if(this.operation=e,this.retryPolicy=n,this.getWaitDuration=s,this.lowerBound=i,this.upperBound=o,this.generation=0,this.running=!1,this.timeoutId=null,this.dueAt=null,this.nextErrorWaitInterval=i,i>o)throw new Error("Proactive refresh lower bound greater than upper bound!")}start(){this.stop(),this.nextErrorWaitInterval=this.lowerBound,this.running=!0,this.schedule(!0,this.generation)}stop(){this.running=!1,this.generation++,this.timeoutId!==null&&(clearTimeout(this.timeoutId),this.timeoutId=null),this.dueAt=null}isRunning(){return this.running}reschedule(){!this.running||this.timeoutId===null||(clearTimeout(this.timeoutId),this.timeoutId=null,this.dueAt=null,this.schedule(!0,this.generation))}syncTimer(e){if(!this.running||this.timeoutId===null||this.dueAt===null)return;e!==void 0&&e>this.dueAt&&(this.dueAt=e),clearTimeout(this.timeoutId);let n=this.dueAt-Date.now();if(n<=0){this.timeoutId=null,this.dueAt=null,this.run(this.generation);return}let s=this.generation;this.timeoutId=setTimeout(()=>{this.timeoutId=null,this.dueAt=null,this.run(s)},n)}isCurrentRun(e){return this.running&&e===this.generation}schedule(e,n){if(!this.isCurrentRun(n))return;let s=this.getNextRun(e);this.isCurrentRun(n)&&(this.dueAt=Date.now()+s,this.timeoutId=setTimeout(()=>{this.timeoutId=null,this.dueAt=null,this.run(n)},s))}async run(e){if(this.isCurrentRun(e))try{await this.operation(()=>this.isCurrentRun(e)),this.schedule(!0,e)}catch(n){if(!this.isCurrentRun(e))return;this.retryPolicy(n)?this.schedule(!1,e):e===this.generation&&this.stop()}}getNextRun(e){if(e)return this.nextErrorWaitInterval=this.lowerBound,this.getWaitDuration();{let n=this.nextErrorWaitInterval;return this.nextErrorWaitInterval*=2,this.nextErrorWaitInterval>this.upperBound&&(this.nextErrorWaitInterval=this.upperBound),Math.max(n,this.getWaitDuration(n))}}};var Ci={"already-initialized":"You have already called initializeAppCheck() for FirebaseApp {$appName} with different options. To avoid this error, call initializeAppCheck() with the same options as when it was originally called. This will return the already initialized instance.","use-before-activation":"App Check is being used before initializeAppCheck() is called for FirebaseApp {$appName}. Call initializeAppCheck() before instantiating other Firebase services.","fetch-network-error":"Fetch failed to connect to a network. Check Internet connection. Original error: {$originalErrorMessage}.","fetch-parse-error":"Fetch client could not parse response. Original error: {$originalErrorMessage}.","fetch-status-error":"Fetch server returned an HTTP error status. HTTP status: {$httpStatus}.","storage-open":"Error thrown when opening storage. Original error: {$originalErrorMessage}.","storage-get":"Error thrown when reading from storage. Original error: {$originalErrorMessage}.","storage-set":"Error thrown when writing to storage. Original error: {$originalErrorMessage}.","recaptcha-error":"ReCAPTCHA error.","initial-throttle":"{$httpStatus} error. Attempts allowed again after {$time}",throttled:"Requests throttled due to previous {$httpStatus} error. Attempts allowed again after {$time}","exchange-timeout":"Timed out after {$timeoutMillis} ms waiting for an App Check token.","app-deleted":"This App Check instance was deleted with deleteApp()."},b=new H("appCheck","AppCheck",Ci);function Je(t=!1){let e=t?self.grecaptcha?.enterprise:self.grecaptcha;return typeof e?.ready=="function"?e:void 0}function fe(t){return typeof t?.render=="function"&&typeof t?.execute=="function"}function Ze(t){if(!m(t).activated)throw b.create("use-before-activation",{appName:t.name})}function Q(){return b.create("exchange-timeout",{timeoutMillis:mn})}function X(t){if(t?.aborted)throw Q()}function ge(){return{document:typeof document<"u"?document:void 0,navigator:typeof navigator<"u"?navigator:void 0,window:typeof window<"u"?window:void 0,self:typeof self<"u"?self:void 0,location:typeof location<"u"?location:void 0,isBrowserExtension:Ft()}}function Ri(t){let e=t.location?.protocol;return e==="http:"||e==="https:"||!!t.isBrowserExtension||!!t.navigator&&"connection"in t.navigator}function et(t=ge()){return t.document?.visibilityState==="hidden"}function Z(t=ge()){return t.navigator?.onLine===!1&&Ri(t)}function cn(t=ge()){return et(t)||Z(t)}function Oi(t){if(t.window&&typeof t.window.addEventListener=="function"&&typeof t.window.removeEventListener=="function")return t.window;if(t.self&&typeof t.self.addEventListener=="function"&&typeof t.self.removeEventListener=="function")return t.self}function Ii(t,e=ge()){let n=[];if(e.document&&typeof e.document.addEventListener=="function"&&typeof e.document.removeEventListener=="function"){let i=e.document;i.addEventListener("visibilitychange",t),n.push(()=>{i.removeEventListener("visibilitychange",t)})}let s=Oi(e);return s&&(s.addEventListener("online",t),s.addEventListener("offline",t),n.push(()=>{s.removeEventListener("online",t),s.removeEventListener("offline",t)})),()=>{for(let i of n)i()}}function gn(t){let e=Math.round(t/1e3),n=Math.floor(e/(3600*24)),s=Math.floor((e-n*3600*24)/3600),i=Math.floor((e-n*3600*24-s*3600)/60),o=e-n*3600*24-s*3600-i*60,r="";return n&&(r+=ue(n)+"d:"),s&&(r+=ue(s)+"h:"),r+=ue(i)+"m:"+ue(o)+"s",r}function ue(t){return t===0?"00":t>=10?t.toString():"0"+t}async function tt({url:t,body:e},n,s){let i={"Content-Type":"application/json"},o=n.getImmediate({optional:!0});if(o){let p=await o.getHeartbeatsHeader();p&&(i["X-Firebase-Client"]=p)}let r={method:"POST",body:JSON.stringify(e),headers:i,signal:s};X(s);let a;try{a=await fetch(t,r)}catch(p){throw b.create("fetch-network-error",{originalErrorMessage:p?.message})}if(a.status!==200)throw b.create("fetch-status-error",{httpStatus:a.status});let c;try{c=await a.json()}catch(p){throw b.create("fetch-parse-error",{originalErrorMessage:p?.message})}let l=c.ttl.match(/^([\d.]+)(s)$/);if(!l||!l[2]||isNaN(Number(l[1])))throw b.create("fetch-parse-error",{originalErrorMessage:`ttl field (timeToLive) is not in standard Protobuf Duration format: ${c.ttl}`});let f=Number(l[1])*1e3,h=Date.now();return{token:c.token,expireTimeMillis:h+f,issuedAtTimeMillis:h}}function vi(t,e){let{projectId:n,appId:s,apiKey:i}=t.options;return{url:`${pn}/projects/${n}/apps/${s}:${Ai}?key=${i}`,body:{recaptcha_enterprise_token:e}}}function En(t,e){let{projectId:n,appId:s,apiKey:i}=t.options;return{url:`${pn}/projects/${n}/apps/${s}:${Si}?key=${i}`,body:{debug_token:e}}}var ki="firebase-app-check-database",Di=1,ee="firebase-app-check-store",bn="debug-token",de=null;function _n(){return de||(de=new Promise((t,e)=>{try{let n=indexedDB.open(ki,Di);n.onsuccess=s=>{t(s.target.result)},n.onerror=s=>{e(b.create("storage-open",{originalErrorMessage:s.target.error?.message}))},n.onupgradeneeded=s=>{let i=s.target.result;s.oldVersion===0&&i.createObjectStore(ee,{keyPath:"compositeKey"})}}catch(n){e(b.create("storage-open",{originalErrorMessage:n?.message}))}}),de)}function Ni(t){return wn(An(t))}function Li(t,e){return yn(An(t),e)}function Pi(t){return yn(bn,t)}function Mi(){return wn(bn)}async function yn(t,e){let s=(await _n()).transaction(ee,"readwrite"),o=s.objectStore(ee).put({compositeKey:t,value:e});return new Promise((r,a)=>{o.onsuccess=l=>{r()};let c=l=>{a(b.create("storage-set",{originalErrorMessage:l.target.error?.message}))};s.onerror=c,s.onabort=c})}async function wn(t){let n=(await _n()).transaction(ee,"readonly"),i=n.objectStore(ee).get(t);return new Promise((o,r)=>{i.onsuccess=c=>{let l=c.target.result;o(l?l.value:void 0)};let a=c=>{r(b.create("storage-get",{originalErrorMessage:c.target.error?.message}))};n.onerror=a,n.onabort=a})}function An(t){return`${t.options.appId}-${t.name}`}var F=new M("@firebase/app-check");async function nt(t){if(K()){let e;try{e=await Ni(t)}catch(n){F.warn(`Failed to read token from IndexedDB. Error: ${n}`)}return e}}function xi(t,e){return K()?Li(t,e).catch(n=>{F.warn(`Failed to write token to IndexedDB. Error: ${n}`)}):Promise.resolve()}async function Fi(t){let e;try{e=await Mi()}catch{}if(e)return e;{let n=crypto.randomUUID(),s=`To use this token for app debugging, register it with your project.

Firebase App Check debug token: ${n}

`,i=t?.options.appId,o=t?.options.projectId;return o&&i?s+=`You can do so in the Firebase Console:
https://console.firebase.google.com/project/${o}/appcheck/apps?selectedAppId=${i}

Or using the Firebase CLI:
firebase appcheck:debugtokens:create ${n} --project ${o} --app ${i}

`:s+=`You will need to add it to your app's App Check settings in the Firebase Console for it to work.

`,s+=`Note: To keep your project secure, please revoke and delete this token using the
Firebase Console or the CLI (\`firebase appcheck:debugtokens:delete\`) when you finish debugging.

Warning: This debug token is a secret and should not be shared or uploaded to source code.

Debug Token Guide: https://firebase.google.com/docs/app-check/web/debug-provider
Firebase CLI install instructions: https://firebase.google.com/docs/cli
`,console.log(s),Pi(n).catch(r=>F.warn(`Failed to persist debug token to IndexedDB. Error: ${r}`)),n}}function st(){return me().enabled}async function it(){let t=me();if(t.enabled&&t.token)return t.token.promise;throw Error(`
            Can't get debug token in production mode.
        `)}function Ui(t){let e=q(),n=me();if(n.initialized=!0,typeof e.FIREBASE_APPCHECK_DEBUG_TOKEN!="string"&&e.FIREBASE_APPCHECK_DEBUG_TOKEN!==!0)return;n.enabled=!0;let s=new k;n.token=s,typeof e.FIREBASE_APPCHECK_DEBUG_TOKEN=="string"?s.resolve(e.FIREBASE_APPCHECK_DEBUG_TOKEN):s.resolve(Fi(t))}var Hi={error:"UNKNOWN_ERROR"};function Bi(t){return ne.encodeString(JSON.stringify(t),!1)}function Ee(t,e,{fromExchange:n}){let s=m(t);s.deleted||(s.token=e,s.wasLastFailureWhenHiddenOrOffline=!1,n&&(s.allowRequestsAfter=void 0),In(t,{token:e.token}),s.tokenRefresher?.reschedule())}function Sn(t){if(t instanceof T&&(t.code==="appCheck/throttled"||t.code==="appCheck/initial-throttle")){let e=t.customData?.allowRequestsAfter;return{httpStatus:Number(t.customData?.httpStatus),allowRequestsAfter:typeof e=="number"?e:void 0}}}function Tn(t){let e=Sn(t);return e!==void 0&&(e.httpStatus===403||e.httpStatus===404)}function $i(t,e){let{token:n}=m(t);In(t,n&&w(n)?{token:n.token,internalError:e}:$(e))}function N(){return b.create("app-deleted")}function ln(t,e){let{app:n}=t,s=m(n),i=cn(),o=new k,r=new AbortController,a=()=>{clearTimeout(c),s.inFlightExchange===f&&(s.inFlightExchange=void 0)},c=setTimeout(()=>{a(),o.reject(Q()),r.abort()},mn),l=()=>{a(),o.reject(N()),r.abort()},f={promise:o.promise.catch(h=>{if(a(),!s.deleted){let p=Sn(h);p?.allowRequestsAfter!==void 0&&(s.allowRequestsAfter=p.allowRequestsAfter);let A=Tn(h);$i(n,h),s.deleted||((f.onlineDuringExchange||i&&!cn())&&!A&&!Z()&&s.tokenRefresher?.isRunning()?(s.wasLastFailureWhenHiddenOrOffline=!1,s.tokenRefresher.start()):p?.allowRequestsAfter!==void 0&&s.tokenRefresher?.syncTimer(p.allowRequestsAfter+1))}throw h}).finally(a),cancel:l};return s.inFlightExchange=f,(async()=>{try{let h=await e(r.signal);if(r.signal.aborted||s.deleted)return;a();let p=xi(n,h);if(Ee(n,h,{fromExchange:!0}),s.deleted){o.reject(N());return}let A=s.pendingWriteCancels??(s.pendingWriteCancels=new Set);A.add(l);try{await p}finally{A.delete(l)}if(r.signal.aborted||s.deleted){o.reject(N());return}o.resolve(h)}catch(h){o.reject(h)}})(),f.promise}async function Cn(t,e=!1,n=!1){let s=t.app;Ze(s);let i=m(s);if(i.deleted)return $(N());i.tokenRefresher&&he(t);let o=i.token,r;if(o&&!w(o)&&(i.token=void 0,o=void 0),!o&&!e){if(i.cachedTokenPromise)await i.cachedTokenPromise,o=i.token&&w(i.token)?i.token:void 0;else if(!i.inFlightExchange){let c=await nt(s);if(i.deleted)return $(N());i.token&&w(i.token)?o=i.token:c&&w(c)&&(Ee(s,c,{fromExchange:!1}),o=c)}}if(i.deleted)return $(N());if(!e&&o&&w(o))return{token:o.token};try{let c=i.inFlightExchange?.promise;if(!c)if(st()){let l=await it();if(i.deleted)return $(N());c=i.inFlightExchange?.promise??ln(t,f=>tt(En(s,l),t.heartbeatServiceProvider,f))}else c=ln(t,l=>i.provider.getToken(!1,l));o=await c}catch(c){c.code==="appCheck/throttled"||c.code==="appCheck/initial-throttle"?F.warn(c.message):n&&!i.deleted&&F.error(c),r=c}if(i.deleted)return $(N());if(!r&&o)return{token:o.token};let a=i.token&&w(i.token)?i.token:o;return a&&w(a)?{token:a.token,internalError:r}:$(r)}async function ji(t){let e=t.app;Ze(e);let{provider:n,deleted:s}=m(e);if(s)throw N();if(st()){let i=await it(),o=En(e,i);o.body.limited_use=!0;let{token:r}=await tt(o,t.heartbeatServiceProvider);return{token:r}}else{let{token:i}=await n.getToken(!0);return{token:i}}}function Rn(t,e,n,s){let{app:i}=t,o=m(i);if(o.deleted)return;let r={next:n,error:s,type:e};if(o.tokenObservers=[...o.tokenObservers,r],o.token&&w(o.token)){let a=o.token;Promise.resolve().then(()=>{o.deleted||!o.tokenObservers.includes(r)||(n({token:a.token}),he(t))}).catch(()=>{})}Promise.resolve(o.cachedTokenPromise).then(()=>he(t))}function On(t,e){let n=m(t),s=n.tokenObservers.filter(i=>i.next!==e);s.length===0&&n.tokenRefresher?.isRunning()&&n.tokenRefresher.stop(),n.tokenObservers=s}function Gi(t){let e=m(t.app);e.deleted||e.eventListenersCleanup||(e.eventListenersCleanup=Ii(n=>{let s=m(t.app),i=n?.type==="online"?"online":n?.type==="visibilitychange"&&!et()?"visible":void 0;i==="online"&&s.inFlightExchange&&(s.inFlightExchange.onlineDuringExchange=!0),s.tokenRefresher&&he(t,{trigger:i})}))}function he(t,{trigger:e}={}){let{app:n}=t,s=m(n);if(s.deleted)return;if(!(!!s.isTokenAutoRefreshEnabled&&s.tokenObservers.length>0)){s.tokenRefresher?.isRunning()&&s.tokenRefresher.stop();return}if(s.tokenRefresher||(s.tokenRefresher=Wi(t)),Z()){s.tokenRefresher.isRunning()&&s.tokenRefresher.stop();return}s.tokenRefresher.isRunning()?e&&!s.inFlightExchange&&(e==="online"||s.wasLastFailureWhenHiddenOrOffline?(s.wasLastFailureWhenHiddenOrOffline=!1,s.tokenRefresher.start()):s.tokenRefresher.syncTimer()):(s.wasLastFailureWhenHiddenOrOffline=!1,s.tokenRefresher.start())}function Vi(t){let e=m(t);if(e.deleted=!0,e.token=void 0,e.cachedTokenPromise=void 0,e.eventListenersCleanup?.(),e.eventListenersCleanup=void 0,e.tokenRefresher?.isRunning()&&e.tokenRefresher.stop(),e.tokenRefresher=void 0,e.inFlightExchange?.cancel(),e.pendingWriteCancels){for(let n of[...e.pendingWriteCancels])n();e.pendingWriteCancels.clear()}}function qe(t){let e=t.issuedAtTimeMillis+(t.expireTimeMillis-t.issuedAtTimeMillis)*.5+3e5,n=t.expireTimeMillis-300*1e3;return Math.min(e,n)}function Wi(t){let{app:e}=t;return new Ye(async n=>{let s=m(e),i=()=>s.deleted||!n()?!0:Z()?(s.tokenRefresher?.stop(),!0):!!(s.token&&w(s.token)&&qe(s.token)>Date.now());if(i())return;if(!s.inFlightExchange){if(s.cachedTokenPromise){if(await s.cachedTokenPromise,i())return}else{let a=s.token,c=await nt(e);if(i())return;if(c&&w(c)){let l=qe(c)>Date.now();if((!s.token||!w(s.token)||l&&s.token===a&&c.expireTimeMillis>s.token.expireTimeMillis)&&(Ee(e,c,{fromExchange:!1}),l||i()))return}}if(s.allowRequestsAfter!==void 0&&Date.now()<=s.allowRequestsAfter)return}let o=await Cn(t,!0);if(s.deleted||!n())return;let r=o.error??o.internalError;if(r)throw r},n=>{let s=m(e);return Z()?(s.wasLastFailureWhenHiddenOrOffline=!1,!1):(s.wasLastFailureWhenHiddenOrOffline=Tn(n)?!1:et(),!0)},n=>{let s=m(e),i=s.allowRequestsAfter!==void 0?Math.max(0,s.allowRequestsAfter+1-Date.now()):0;if(n!==void 0)return Math.max(n,i);let o=s.token?Math.max(0,qe(s.token)-Date.now()):0;return Math.max(i,o)},an.RETRIAL_MIN_WAIT,an.RETRIAL_MAX_WAIT)}function In(t,e){let n=m(t).tokenObservers;for(let s of n)try{if(s.type==="EXTERNAL"&&e.error!=null)s.error(e.error);else{if(s.type==="INTERNAL"&&(e.error!=null||e.internalError!=null))continue;s.next(e)}}catch{}}function w(t){return t.expireTimeMillis-Date.now()>0}function $(t){return{token:Bi(Hi),error:t}}var Xe=class{constructor(e,n){this.app=e,this.heartbeatServiceProvider=n}_delete(){let{tokenObservers:e}=m(this.app);for(let n of e)On(this.app,n.next);return Vi(this.app),Promise.resolve()}};function zi(t,e){return new Xe(t,e)}function qi(t){return{getToken:e=>Cn(t,e),getLimitedUseToken:()=>ji(t),addTokenListener:e=>Rn(t,"INTERNAL",e),removeTokenListener:e=>On(t.app,e)}}var Ki="@firebase/app-check",Yi="0.14.0";var Ji="https://www.google.com/recaptcha/api.js",Xi="https://www.google.com/recaptcha/enterprise.js",Qi="https://www.gstatic.com/recaptcha/",Qe=new WeakMap;function Zi(t,e){return vn(t,e,!0)}function vn(t,e,n,s=!1){let i=new k;i.promise.catch(()=>{});let o=m(t);o.reCAPTCHAState={initialized:i,siteKey:e,isEnterprise:n,successCount:0,errorCount:0,initFailed:!1};let r,a,c,l=()=>{Qe.delete(i),a&&c&&(a.removeEventListener("error",c),c=void 0)},f=z=>{l(),m(t).reCAPTCHAState?.initialized===i&&(z&&r?.remove(),a?.remove()),r=void 0,a=void 0,eo(t,i)};Qe.set(i,()=>f(!0));let h=to(t),p=Je(n);if(s?fe(p):!!p)un(t,e,n,p,h,i,l,()=>f(!0));else{let z=n?Xi+"?render=explicit":Ji,Xn=new Set(Array.from(document.scripts));r=io(z,()=>{if(m(t).reCAPTCHAState?.initialized!==i||m(t).reCAPTCHAState?.initFailed){l();return}let Ce=Je(n);if(!Ce){f(!0);return}fe(Ce)||(a=Array.from(document.scripts).find(Re=>!Xn.has(Re)&&Re!==r&&Re.src.startsWith(Qi)),a&&(c=()=>{f(!0)},a.addEventListener("error",c,{once:!0}))),un(t,e,n,Ce,h,i,l,()=>f(!0))},()=>{f(!1)})}return i.promise}function eo(t,e){let n=m(t).reCAPTCHAState;n?.initialized===e&&(n.initFailed=!0),e.reject(b.create("recaptcha-error"))}function un(t,e,n,s,i,o,r,a){s.ready(()=>{let c=m(t).reCAPTCHAState;if(c?.initialized!==o||c.initFailed)return;let l=fe(s)?s:Je(n)??s;if(!fe(l)){a();return}try{so(t,e,l,i),r(),o.resolve(l)}catch(f){F.warn(`Failed to render reCAPTCHA widget: ${f?.message||f}`),a()}})}function dn(t,e,n){return e?e.aborted?(t.catch(()=>{}),Promise.reject(Q())):new Promise((s,i)=>{let o=()=>{i(Q()),n?.()};e.addEventListener("abort",o,{once:!0}),t.then(r=>{e.removeEventListener("abort",o),s(r)},r=>{e.removeEventListener("abort",o),i(r)})}):t}function to(t){let e=`fire_app_check_${t.name}`;if(!document.getElementById(e)){let n=document.createElement("div");n.id=e,n.style.display="none",(document.body||document.documentElement).appendChild(n)}return e}async function no(t,e){Ze(t),X(e);let n=m(t).reCAPTCHAState;n.initFailed&&n.siteKey&&(vn(t,n.siteKey,!!n.isEnterprise,!0).catch(()=>{}),n=m(t).reCAPTCHAState);let s=n.initialized,i=await dn(s.promise,e,()=>{Qe.get(s)?.()});X(e);let o=m(t).reCAPTCHAState,r=o.successCount??0,a=o.errorCount??0,c=await dn(new Promise((f,h)=>{let p=m(t).reCAPTCHAState;i.ready(()=>{if(e?.aborted){h(Q());return}try{i.execute(p.widgetId,{action:"fire_app_check"}).then(f,A=>{h(b.create("recaptcha-error"))})}catch{h(b.create("recaptcha-error"))}})}),e);X(e);let l=m(t).reCAPTCHAState;if((l?.successCount??0)<=r||(l?.errorCount??0)!==a)throw l&&!l.hasWarnedOnRejectedToken&&(l.hasWarnedOnRejectedToken=!0,F.warn("reCAPTCHA did not report a successful attestation for this request; skipping the App Check token exchange.")),b.create("recaptcha-error");return l&&(l.hasWarnedOnRejectedToken=!1),c}function so(t,e,n,s){let i=n.render(s,{sitekey:e,size:"invisible",callback:()=>{let r=m(t).reCAPTCHAState;r&&(r.successCount=(r.successCount??0)+1)},"error-callback":()=>{let r=m(t).reCAPTCHAState;r&&(r.errorCount=(r.errorCount??0)+1)}}),o=m(t);o.reCAPTCHAState={...o.reCAPTCHAState,widgetId:i}}function io(t,e,n){let s=document.createElement("script");return rn(s,t),s.onload=e,s.onerror=()=>{s.remove(),n()},document.head.appendChild(s),s}var pe=class t{constructor(e){this._siteKey=e,this._throttleData=null}async getToken(e=!1,n){ro(this._throttleData);let s=await no(this._app,n);X(n);let i;try{let o=vi(this._app,s);e&&(o.body.limited_use=!0),i=await tt(o,this._heartbeatServiceProvider,n)}catch(o){throw!n?.aborted&&o.code?.includes("fetch-status-error")?(this._throttleData=oo(Number(o.customData?.httpStatus),this._throttleData),b.create("initial-throttle",{time:gn(this._throttleData.allowRequestsAfter-Date.now()),httpStatus:this._throttleData.httpStatus,allowRequestsAfter:this._throttleData.allowRequestsAfter})):o}return n?.aborted||(this._throttleData=null),i}initialize(e){this._app=e,this._heartbeatServiceProvider=J(e,"heartbeat"),Zi(e,this._siteKey).catch(()=>{})}isEqual(e){return e instanceof t?this._siteKey===e._siteKey:!1}};function oo(t,e){if(t===404||t===403)return{backoffCount:1,allowRequestsAfter:Date.now()+Ti,httpStatus:t};{let n=e?e.backoffCount:0,s=Ht(n,1e3,2);return{backoffCount:n+1,allowRequestsAfter:Date.now()+s,httpStatus:t}}}function ro(t){if(t&&Date.now()-t.allowRequestsAfter<=0)throw b.create("throttled",{time:gn(t.allowRequestsAfter-Date.now()),httpStatus:t.httpStatus,allowRequestsAfter:t.allowRequestsAfter})}function kn(t=le(),e){t=ie(t);let n=J(t,"app-check");if(me().initialized||Ui(t),st()&&it().then(i=>{console.log(`Firebase App Check debug token: ${i}`)}),n.isInitialized()){let i=n.getImmediate(),o=n.getOptions();if(o&&!!o.isTokenAutoRefreshEnabled==!!e.isTokenAutoRefreshEnabled&&o.provider?.isEqual(e.provider))return i;throw b.create("already-initialized",{appName:t.name})}ao(t,e.provider,e.isTokenAutoRefreshEnabled);let s=n.initialize({options:e});return Gi(s),m(t).isTokenAutoRefreshEnabled&&Rn(s,"INTERNAL",()=>{}),s}function ao(t,e,n=!1){let s=wi(t,{...hn});s.activated=!0,s.provider=e;let i=nt(t).then(o=>(!s.deleted&&!s.token&&o&&w(o)&&Ee(t,o,{fromExchange:!1}),o)).finally(()=>{s.cachedTokenPromise===i&&(s.cachedTokenPromise=void 0)});s.cachedTokenPromise=i,s.isTokenAutoRefreshEnabled=n&&t.automaticDataCollectionEnabled,!t.automaticDataCollectionEnabled&&n&&F.warn("`isTokenAutoRefreshEnabled` is true but `automaticDataCollectionEnabled` was set to false during `initializeApp()`. This blocks automatic token refresh."),s.provider.initialize(t)}var co="app-check",fn="app-check-internal";function lo(){x(new S(co,t=>{let e=t.getProvider("app").getImmediate(),n=t.getProvider("heartbeat");return zi(e,n)},"PUBLIC").setInstantiationMode("EXPLICIT").setInstanceCreatedCallback((t,e,n)=>{t.getProvider(fn).initialize()})),x(new S(fn,t=>{let e=t.getProvider("app-check").getImmediate();return qi(e)},"PUBLIC").setInstantiationMode("EXPLICIT")),R(Ki,Yi)}lo();var Dn="@firebase/ai",lt="3.2.0";var W="AI",uo="global",fo="firebasevertexai.googleapis.com",_e="v1beta",Nn=lt,ho="gl-js",po="hybrid",mo=180*1e3,go="gemini-3.5-flash-lite";var d=class t extends T{constructor(e,n,s){let i=W,o=`${i}/${e}`,r=`${i}: ${n} (${o})`;super(e,r),this.code=e,this.customErrorData=s,Error.captureStackTrace&&Error.captureStackTrace(this,t),Object.setPrototypeOf(this,t.prototype),this.toString=()=>r}};var Ln=["user","model","function","system"];var Hn={HARM_SEVERITY_NEGLIGIBLE:"HARM_SEVERITY_NEGLIGIBLE",HARM_SEVERITY_LOW:"HARM_SEVERITY_LOW",HARM_SEVERITY_MEDIUM:"HARM_SEVERITY_MEDIUM",HARM_SEVERITY_HIGH:"HARM_SEVERITY_HIGH",HARM_SEVERITY_UNSUPPORTED:"HARM_SEVERITY_UNSUPPORTED"};var y={STOP:"STOP",MAX_TOKENS:"MAX_TOKENS",SAFETY:"SAFETY",RECITATION:"RECITATION",OTHER:"OTHER",BLOCKLIST:"BLOCKLIST",PROHIBITED_CONTENT:"PROHIBITED_CONTENT",SPII:"SPII",MALFORMED_FUNCTION_CALL:"MALFORMED_FUNCTION_CALL",IMAGE_SAFETY:"IMAGE_SAFETY",IMAGE_PROHIBITED_CONTENT:"IMAGE_PROHIBITED_CONTENT",IMAGE_OTHER:"IMAGE_OTHER",NO_IMAGE:"NO_IMAGE",IMAGE_RECITATION:"IMAGE_RECITATION",LANGUAGE:"LANGUAGE",UNEXPECTED_TOOL_CALL:"UNEXPECTED_TOOL_CALL",TOO_MANY_TOOL_CALLS:"TOO_MANY_TOOL_CALLS",MISSING_THOUGHT_SIGNATURE:"MISSING_THOUGHT_SIGNATURE",MALFORMED_RESPONSE:"MALFORMED_RESPONSE"};var I={PREFER_ON_DEVICE:"prefer_on_device",ONLY_ON_DEVICE:"only_on_device",ONLY_IN_CLOUD:"only_in_cloud",PREFER_IN_CLOUD:"prefer_in_cloud"},ut={ON_DEVICE:"on_device",IN_CLOUD:"in_cloud"};var u={ERROR:"error",REQUEST_ERROR:"request-error",RESPONSE_ERROR:"response-error",FETCH_ERROR:"fetch-error",SESSION_CLOSED:"session-closed",INVALID_CONTENT:"invalid-content",API_NOT_ENABLED:"api-not-enabled",ALREADY_INITIALIZED:"already-initialized",INVALID_SCHEMA:"invalid-schema",NO_API_KEY:"no-api-key",NO_APP_ID:"no-app-id",NO_MODEL:"no-model",NO_PROJECT_ID:"no-project-id",PARSE_FAILED:"parse-failed",UNSUPPORTED:"unsupported",DEVICE_MODEL_NOT_INITIALIZED:"device-model-not-initialized"};var V={STRING:"string",NUMBER:"number",INTEGER:"integer",BOOLEAN:"boolean",ARRAY:"array",OBJECT:"object"};var L={AGENT_PLATFORM:"AGENT_PLATFORM",GOOGLE_AI:"GOOGLE_AI"};var ye=class{constructor(e){this.backendType=e}},G=class extends ye{constructor(){super(L.GOOGLE_AI)}_getModelPath(e,n){return`/${_e}/projects/${e}/${n}`}_getTemplatePath(e,n){return`/${_e}/projects/${e}/templates/${n}`}},we=class extends ye{constructor(e){super(L.AGENT_PLATFORM),this.location=uo,e&&(this.location=e)}_getModelPath(e,n){return`/${_e}/projects/${e}/locations/${this.location}/${n}`}_getTemplatePath(e,n){return`/${_e}/projects/${e}/locations/${this.location}/templates/${n}`}};function Eo(t){if(t instanceof G)return`${W}/googleai`;if(t instanceof we)return`${W}/agentplatform/${t.location}`;throw new d(u.ERROR,`Invalid backend: ${JSON.stringify(t.backendType)}`)}function bo(t){let e=t.split("/");if(e[0]!==W)throw new d(u.ERROR,`Invalid instance identifier, unknown prefix '${e[0]}'`);switch(e[1]){case"agentplatform":let s=e[2];if(!s)throw new d(u.ERROR,`Invalid instance identifier, unknown location '${t}'`);return new we(s);case"googleai":return new G;default:throw new d(u.ERROR,`Invalid instance identifier string: '${t}'`)}}var _=new M("@firebase/ai"),U;(function(t){t.UNAVAILABLE="unavailable",t.DOWNLOADABLE="downloadable",t.DOWNLOADING="downloading",t.AVAILABLE="available"})(U||(U={}));var Bn={type:"text",languages:["en"]},ot=[Bn,{type:"image"}],rt=[Bn],Ae=class t{constructor(e,n,s){this.languageModelProvider=e,this.mode=n,this.downloadPromise=null,this.downloadRequested=!1,this.onDeviceParams={createOptions:{expectedInputs:ot,expectedOutputs:rt}},s&&(this.onDeviceParams=s,this.onDeviceParams.createOptions?(this.onDeviceParams.createOptions.expectedInputs||(this.onDeviceParams.createOptions.expectedInputs=ot),this.onDeviceParams.createOptions.expectedOutputs||(this.onDeviceParams.createOptions.expectedOutputs=rt)):this.onDeviceParams.createOptions={expectedInputs:ot,expectedOutputs:rt})}async isAvailable(e){return await this.getOnDeviceStatus(e)==="available"}async getOnDeviceStatus(e,n={}){let s=await this.languageModelProvider?.availability(this.onDeviceParams.createOptions);if(s===U.DOWNLOADABLE||s===U.DOWNLOADING){if(!this.downloadRequested)return _.debug("On-device model needs to be downloaded, but initializeDeviceModel() has not been called."),"not-initialized";if(this.downloadPromise){if(!n.waitForDownload)return"download-in-progress";_.debug("Waiting for download of LanguageModel to complete.");try{await this.downloadPromise}catch(i){throw new d(u.ERROR,i.message)}}}else if(s!==U.AVAILABLE)return _.debug(`On-device inference unavailable because availability is "${s}".`),"unavailable";return t.isOnDeviceRequest(e)?"available":(_.debug("On-device inference unavailable because request is incompatible."),"request-not-supported")}async generateContent(e){let n=await this.createSession(),s=await Promise.all(e.contents.map(t.toLanguageModelMessage)),i=await n.prompt(s,this.onDeviceParams.promptOptions);return t.toResponse(i)}async generateContentStream(e){let n=await this.createSession(),s=await Promise.all(e.contents.map(t.toLanguageModelMessage)),i=n.promptStreaming(s,this.onDeviceParams.promptOptions);return t.toStreamResponse(i)}async countTokens(e){throw new d(u.REQUEST_ERROR,"Count Tokens is not yet available for on-device model.")}static isOnDeviceRequest(e){if(e.contents.length===0)return _.debug("Empty prompt rejected for on-device inference."),!1;for(let n of e.contents){if(n.parts.some(s=>"functionResponse"in s))return _.debug("Content with a function response part rejected for on-device inference."),!1;for(let s of n.parts)if("inlineData"in s&&s.inlineData&&t.SUPPORTED_MIME_TYPES.indexOf(s.inlineData.mimeType)===-1)return _.debug(`Unsupported mime type "${s.inlineData.mimeType}" rejected for on-device inference.`),!1}return!0}async downloadIfAvailable(e){let n=await this.languageModelProvider?.availability(this.onDeviceParams.createOptions);return(n===U.DOWNLOADABLE||n===U.DOWNLOADING)&&this.download(e),n}download(e){if(this.downloadPromise)return;let n={...this.onDeviceParams.createOptions};n&&!n.monitor&&e&&(n.monitor=i=>{i.addEventListener("downloadprogress",o=>{e(o.loaded)})}),this.downloadRequested=!0;let s=this.languageModelProvider?.create(n);s?.catch(()=>{this.downloadRequested=!1}),this.downloadPromise=s?.finally(()=>{this.downloadPromise=null})??null}static async toLanguageModelMessage(e){let n=await Promise.all(e.parts.map(t.toLanguageModelMessageContent));return{role:t.toLanguageModelMessageRole(e.role),content:n}}static async toLanguageModelMessageContent(e){if("text"in e&&typeof e.text=="string")return{type:"text",value:e.text};if("inlineData"in e&&e.inlineData){let s=await(await fetch(`data:${e.inlineData.mimeType};base64,${e.inlineData.data}`)).blob();return{type:"image",value:await createImageBitmap(s)}}throw new d(u.REQUEST_ERROR,"Processing of this Part type is not currently supported.")}static toLanguageModelMessageRole(e){return e==="model"?"assistant":"user"}async createSession(){if(!this.languageModelProvider)throw new d(u.UNSUPPORTED,"Chrome AI requested for unsupported browser version.");let e=await this.languageModelProvider.create(this.onDeviceParams.createOptions);return this.oldSession&&this.oldSession.destroy(),this.oldSession=e,e}static toResponse(e){return{json:async()=>({candidates:[{content:{parts:[{text:e}]}}]})}}static toStreamResponse(e){let n=new TextEncoder;return{body:e.pipeThrough(new TransformStream({transform(s,i){let o=JSON.stringify({candidates:[{content:{role:"model",parts:[{text:s}]}}]});i.enqueue(n.encode(`data: ${o}

`))}}))}}};Ae.SUPPORTED_MIME_TYPES=["image/jpeg","image/png"];function _o(t,e,n){let i=(e||q()).LanguageModel;if(i&&t)return new Ae(i,t,n)}var dt=class{constructor(e,n,s,i,o){this.app=e,this.backend=n,this._authProvider=s,this._appCheckProvider=i,this.chromeAdapterFactory=o,this._auth=null,this._appCheck=null}get auth(){return!this._auth&&this._authProvider&&(this._auth=this._authProvider.getImmediate({optional:!0})),this._auth}get appCheck(){return!this._appCheck&&this._appCheckProvider&&(this._appCheck=this._appCheckProvider.getImmediate({optional:!0})),this._appCheck}_delete(){return Promise.resolve()}set options(e){this._options=e}get options(){return this._options}};function yo(t,{instanceIdentifier:e}){if(!e)throw new d(u.ERROR,"AIService instance identifier is undefined.");let n=bo(e),s=t.getProvider("app").getImmediate(),i=t.getProvider("auth-internal"),o=t.getProvider("app-check-internal");return new dt(s,n,i,o,_o)}function wo(t){if(t.app?.options?.apiKey)if(t.app?.options?.projectId){if(!t.app?.options?.appId)throw new d(u.NO_APP_ID,'The "appId" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid app ID.')}else throw new d(u.NO_PROJECT_ID,'The "projectId" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid project ID.');else throw new d(u.NO_API_KEY,'The "apiKey" field is empty in the local Firebase config. Firebase AI requires this field to contain a valid API key.');let e={apiKey:t.app.options.apiKey,project:t.app.options.projectId,appId:t.app.options.appId,automaticDataCollectionEnabled:t.app.automaticDataCollectionEnabled,backend:t.backend};if(en(t.app)&&t.app.settings.appCheckToken){let n=t.app.settings.appCheckToken;e.getAppCheckToken=()=>Promise.resolve({token:n})}else e.getAppCheckToken=async()=>{let n=t.appCheck;if(n)return t.options?.useLimitedUseAppCheckTokens?n.getLimitedUseToken():n.getToken()};return e.getAuthToken=async()=>{let n=t.auth;return n?n.getToken():null},e}var ft=class t{constructor(e,n){this._apiSettings=wo(e),this.model=t.normalizeModelName(n,this._apiSettings.backend.backendType)}static normalizeModelName(e,n){return n===L.GOOGLE_AI?t.normalizeGoogleAIModelName(e):t.normalizeVertexAIModelName(e)}static normalizeGoogleAIModelName(e){return`models/${e}`}static normalizeVertexAIModelName(e){let n;return e.includes("/")?e.startsWith("models/")?n=`publishers/google/${e}`:n=e:n=`publishers/google/models/${e}`,n}};var Ao="Timeout has expired.",at="AbortError",ht=class{constructor(e){this.params=e}toString(){let e=new URL(this.baseUrl);return e.pathname=this.pathname,e.search=this.queryParams.toString(),e.toString()}get pathname(){return this.params.templateId?`${this.params.apiSettings.backend._getTemplatePath(this.params.apiSettings.project,this.params.templateId)}:${this.params.task}`:`${this.params.apiSettings.backend._getModelPath(this.params.apiSettings.project,this.params.model)}:${this.params.task}`}get baseUrl(){return this.params.singleRequestOptions?.baseUrl??`https://${fo}`}get queryParams(){let e=new URLSearchParams;return this.params.stream&&e.set("alt","sse"),e}};function So(t){let e=[];return e.push(`${ho}/${Nn}`),e.push(`fire/${Nn}`),(t.params.apiSettings.inferenceMode===I.PREFER_ON_DEVICE||t.params.apiSettings.inferenceMode===I.PREFER_IN_CLOUD)&&e.push(po),e.join(" ")}async function To(t){let e=new Headers;if(e.append("Content-Type","application/json"),e.append("x-goog-api-client",So(t)),e.append("x-goog-api-key",t.params.apiSettings.apiKey),t.params.apiSettings.automaticDataCollectionEnabled&&e.append("X-Firebase-Appid",t.params.apiSettings.appId),t.params.apiSettings.getAppCheckToken){let n=await t.params.apiSettings.getAppCheckToken();n&&(e.append("X-Firebase-AppCheck",n.token),n.error&&_.warn(`Unable to obtain a valid App Check token: ${n.error.message}`))}if(t.params.apiSettings.getAuthToken){let n=await t.params.apiSettings.getAuthToken();n&&e.append("Authorization",`Firebase ${n.accessToken}`)}return e}async function Tt(t,e){let n=new ht(t),s,i=t.singleRequestOptions?.signal,o=t.singleRequestOptions?.timeout!=null&&t.singleRequestOptions.timeout>=0?t.singleRequestOptions.timeout:mo,r=new AbortController,a=setTimeout(()=>{r.abort(new DOMException(Ao,at)),_.debug(`Aborting request to ${n} due to timeout (${o}ms)`)},o),c=AbortSignal.any(i?[i,r.signal]:[r.signal]);if(i&&i.aborted)throw clearTimeout(a),new DOMException(i.reason??"Aborted externally before fetch",at);try{let l={method:"POST",headers:await To(n),signal:c,body:e};if(s=await fetch(n.toString(),l),!s.ok){let f="",h;try{let p=await s.json();f=p.error.message,p.error.details&&(f+=` ${JSON.stringify(p.error.details)}`,h=p.error.details)}catch{}throw s.status===403&&h&&h.some(p=>p.reason==="SERVICE_DISABLED")&&h.some(p=>p.links?.[0]?.description.includes("Google developers console API activation"))?new d(u.API_NOT_ENABLED,`The Firebase AI SDK requires the Firebase AI API ('firebasevertexai.googleapis.com') to be enabled in your Firebase project. Enable this API by visiting the Firebase Console at https://console.firebase.google.com/project/${n.params.apiSettings.project}/ailogic/ and clicking "Get started". If you enabled this API recently, wait a few minutes for the action to propagate to our systems and then retry.`,{status:s.status,statusText:s.statusText,errorDetails:h}):new d(u.FETCH_ERROR,`Error fetching from ${n}: [${s.status} ${s.statusText}] ${f}`,{status:s.status,statusText:s.statusText,errorDetails:h})}}catch(l){let f=l;throw l.code!==u.FETCH_ERROR&&l.code!==u.API_NOT_ENABLED&&l instanceof Error&&l.name!==at&&(f=new d(u.ERROR,`Error fetching from ${n.toString()}: ${l.message}`),f.stack=l.stack),f}finally{clearTimeout(a)}return s}function be(t){if(t.candidates&&t.candidates.length>0){if(t.candidates.length>1&&_.warn(`This response had ${t.candidates.length} candidates. Returning text from the first candidate only. Access response.candidates directly to use the other candidates.`),jn(t.candidates[0]))throw new d(u.RESPONSE_ERROR,`Response error: ${j(t)}. Response body stored in error.response`,{response:t});return!0}else return!1}function v(t){return"type"in t&&t.type?t:t.text!==void 0?{...t,type:"text"}:t.inlineData!==void 0?{...t,type:"inlineData"}:t.functionCall!==void 0?{...t,type:"functionCall"}:t.functionResponse!==void 0?{...t,type:"functionResponse"}:t.fileData!==void 0?{...t,type:"fileData"}:t.executableCode!==void 0?{...t,type:"executableCode"}:t.codeExecutionResult!==void 0?{...t,type:"codeExecutionResult"}:t}function Se(t,e=ut.IN_CLOUD){if(t.candidates?.[0]&&!t.candidates[0].hasOwnProperty("index")&&(t.candidates[0].index=0),t.candidates)for(let s of t.candidates)s.content?.parts&&(s.content.parts=s.content.parts.map(v));let n=Co(t);return n.inferenceSource=e,n}function Co(t){return t.text=()=>{if(be(t))return Pn(t,e=>!("thought"in e&&e.thought));if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Text not available. ${j(t)}`,{response:t});return""},t.thoughtSummary=()=>{if(be(t)){let e=Pn(t,n=>!!("thought"in n&&n.thought));return e===""?void 0:e}else if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Thought summary not available. ${j(t)}`,{response:t})},t.inlineDataParts=()=>{if(be(t))return Ro(t);if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Data not available. ${j(t)}`,{response:t})},t.functionCalls=()=>{if(be(t))return $n(t);if(t.promptFeedback)throw new d(u.RESPONSE_ERROR,`Function call not available. ${j(t)}`,{response:t})},t}function Pn(t,e){let n=[];if(t.candidates?.[0].content?.parts)for(let s of t.candidates?.[0].content?.parts){let i=v(s);i.type==="text"&&e(i)&&n.push(i.text)}return n.length>0?n.join(""):""}function $n(t){if(!t)return;let e=[];if(t.candidates?.[0].content?.parts)for(let n of t.candidates?.[0].content?.parts){let s=v(n);s.type==="functionCall"&&e.push(s.functionCall)}if(e.length>0)return e}function Ro(t){let e=[];if(t.candidates?.[0].content?.parts)for(let n of t.candidates?.[0].content?.parts){let s=v(n);s.type==="inlineData"&&e.push(s)}if(e.length>0)return e}var Oo=[y.RECITATION,y.SAFETY,y.BLOCKLIST,y.PROHIBITED_CONTENT,y.SPII,y.MALFORMED_FUNCTION_CALL,y.IMAGE_SAFETY,y.IMAGE_PROHIBITED_CONTENT,y.IMAGE_OTHER,y.NO_IMAGE,y.IMAGE_RECITATION,y.LANGUAGE,y.UNEXPECTED_TOOL_CALL,y.TOO_MANY_TOOL_CALLS,y.MISSING_THOUGHT_SIGNATURE,y.MALFORMED_RESPONSE];function jn(t){return!!t.finishReason&&Oo.some(e=>e===t.finishReason)}function j(t){let e="";if((!t.candidates||t.candidates.length===0)&&t.promptFeedback)e+="Response was blocked",t.promptFeedback?.blockReason&&(e+=` due to ${t.promptFeedback.blockReason}`),t.promptFeedback?.blockReasonMessage&&(e+=`: ${t.promptFeedback.blockReasonMessage}`);else if(t.candidates?.[0]){let n=t.candidates[0];jn(n)&&(e+=`Candidate was blocked due to ${n.finishReason}`,n.finishMessage&&(e+=`: ${n.finishMessage}`))}return e}function Ct(t){if(t!=null){if(typeof t=="string")return{role:"system",parts:[{type:"text",text:t}]};if(t.type==="text"||"text"in t&&typeof t.text=="string")return{role:"system",parts:[P(v(t))]};if(t.parts){let e=t.parts.map(n=>P(v(n)));return t.role?{...t,parts:e}:{role:"system",parts:e}}}}function te(t){let e=[];if(typeof t=="string")e=[{type:"text",text:t}];else for(let n of t)typeof n=="string"?e.push({type:"text",text:n}):e.push(P(v(n)));return Io(e)}function Io(t){let e={role:"user",parts:[]},n=!1,s=!1;for(let i of t)i.type==="functionResponse"||"functionResponse"in i?s=!0:n=!0,e.parts.push(i);if(n&&s)throw new d(u.INVALID_CONTENT,"Within a single message, FunctionResponse cannot be mixed with other type of Part in the request for sending chat message.");if(!n&&!s)throw new d(u.INVALID_CONTENT,"No Content is provided for sending chat message.");return e}function ct(t){let e;if(t.contents){let n=t;e={...n,contents:n.contents.map(s=>({...s,parts:s.parts?s.parts.map(v):[]}))}}else e={contents:[te(t)]};return t.systemInstruction&&(e.systemInstruction=Ct(t.systemInstruction)),e}function vo(t){return t.parts&&Array.isArray(t.parts)?{...t,parts:t.parts.map(Rt)}:t}function Rt(t){let e;if("type"in t){let{type:n,...s}=t;e=s}else e=t;return e.functionResponse&&(e={...e,functionResponse:vo(e.functionResponse)}),e}function Ot(t){return t.parts?{...t,parts:t.parts.map(Rt)}:t}function Gn(t){return t==null||typeof t=="string"?t:"parts"in t&&Array.isArray(t.parts)?Ot(t):Rt(t)}function Vn(t){let e={...t};return e.contents&&(e.contents=e.contents.map(Ot)),e.systemInstruction&&(e.systemInstruction=Gn(e.systemInstruction)),e}function ko(t){let e={...t};return e.contents&&(e.contents=e.contents.map(Ot)),e.systemInstruction&&(e.systemInstruction=Gn(e.systemInstruction)),e}function Wn(t){if(t.safetySettings?.forEach(e=>{if(e.method)throw new d(u.UNSUPPORTED,"SafetySetting.method is not supported in the the Gemini Developer API. Please remove this property.")}),t.generationConfig?.topK){let e=Math.round(t.generationConfig.topK);e!==t.generationConfig.topK&&(_.warn("topK in GenerationConfig has been rounded to the nearest integer to match the format for requests to the Gemini Developer API."),t.generationConfig.topK=e)}return t}function It(t){return{candidates:t.candidates?No(t.candidates):void 0,promptFeedback:t.promptFeedback?Lo(t.promptFeedback):void 0,usageMetadata:t.usageMetadata}}function Do(t,e){return{generateContentRequest:{model:e,...t}}}function No(t){let e=[],n;return e&&t.forEach(s=>{let i;if(s.citationMetadata&&(i={citations:s.citationMetadata.citationSources}),s.safetyRatings&&(n=s.safetyRatings.map(r=>({...r,severity:r.severity??Hn.HARM_SEVERITY_UNSUPPORTED,probabilityScore:r.probabilityScore??0,severityScore:r.severityScore??0}))),s.content?.parts?.some(r=>"videoMetadata"in r&&r.videoMetadata))throw new d(u.UNSUPPORTED,"Part.videoMetadata is not supported in the Gemini Developer API. Please remove this property.");let o={index:s.index,content:s.content,finishReason:s.finishReason,finishMessage:s.finishMessage,safetyRatings:n,citationMetadata:i,groundingMetadata:s.groundingMetadata,urlContextMetadata:s.urlContextMetadata};e.push(o)}),e}function Lo(t){let e=[];return(t.safetyRatings??[]).forEach(s=>{e.push({category:s.category,probability:s.probability,severity:s.severity??Hn.HARM_SEVERITY_UNSUPPORTED,probabilityScore:s.probabilityScore??0,severityScore:s.severityScore??0,blocked:s.blocked})}),{blockReason:t.blockReason,safetyRatings:e,blockReasonMessage:t.blockReasonMessage}}var Mn=/^data\: (.*)(?:\n\n|\r\r|\r\n\r\n)/;async function Po(t,e,n){let s=t.body.pipeThrough(new TextDecoderStream("utf8",{fatal:!0})),i=Uo(s),[o,r]=i.tee(),{response:a,firstValue:c}=await Mo(r,e,n);return{stream:Fo(o,e,n),response:a,firstValue:c}}async function Mo(t,e,n){let[s,i]=t.tee(),o=s.getReader(),{value:r}=await o.read();return{firstValue:r,response:xo(i,e,n)}}async function xo(t,e,n){let s=[],i=t.getReader();for(;;){let{done:o,value:r}=await i.read();if(o){let a=Ho(s);return e.backend.backendType===L.GOOGLE_AI&&(a=It(a)),Se(a,n)}s.push(r)}}async function*Fo(t,e,n){let s=t.getReader();for(;;){let{value:i,done:o}=await s.read();if(o)break;let r;e.backend.backendType===L.GOOGLE_AI?r=Se(It(i),n):r=Se(i,n);let a=r.candidates?.[0];!a?.content?.parts&&!a?.finishReason&&!a?.citationMetadata&&!a?.urlContextMetadata||(yield r)}}function Uo(t){let e=t.getReader();return new ReadableStream({start(s){let i="";return o();function o(){return e.read().then(({value:r,done:a})=>{if(a){if(i.trim()){s.error(new d(u.PARSE_FAILED,"Failed to parse stream"));return}s.close();return}i+=r;let c=i.match(Mn),l;for(;c;){try{l=JSON.parse(c[1])}catch{s.error(new d(u.PARSE_FAILED,`Error parsing JSON response: "${c[1]}`));return}s.enqueue(l),i=i.substring(c[0].length),c=i.match(Mn)}return o()})}}})}function Ho(t){let n={promptFeedback:t[t.length-1]?.promptFeedback};for(let s of t)if(s.usageMetadata&&(n.usageMetadata={...n.usageMetadata,...s.usageMetadata}),s.candidates)for(let i of s.candidates){let o=i.index||0;n.candidates||(n.candidates=[]),n.candidates[o]||(n.candidates[o]={index:i.index}),n.candidates[o].citationMetadata=i.citationMetadata,n.candidates[o].finishReason=i.finishReason,n.candidates[o].finishMessage=i.finishMessage,n.candidates[o].safetyRatings=i.safetyRatings,n.candidates[o].groundingMetadata=i.groundingMetadata;let r=i.urlContextMetadata;if(typeof r=="object"&&r!==null&&Object.keys(r).length>0&&(n.candidates[o].urlContextMetadata=r),i.content){if(!i.content.parts)continue;n.candidates[o].content||(n.candidates[o].content={role:i.content.role||"user",parts:[]});for(let a of i.content.parts){if("text"in a&&a.text==="")continue;if(Object.keys(a).length===0)throw new d(u.INVALID_CONTENT,"Part should have at least one property, but there are none. This is likely caused by a malformed response from the backend.");let c=v({...a});Object.keys(c).length>0&&n.candidates[o].content.parts.push(c)}}}return n}var Bo=[u.FETCH_ERROR,u.ERROR,u.API_NOT_ENABLED];function pt(){return new d(u.API_NOT_ENABLED,"Local LanguageModel API not available in this environment.")}async function zn(t,e,n,s,i){let o=async()=>({response:await s(),inferenceSource:ut.ON_DEVICE}),r=async()=>({response:await i(),inferenceSource:ut.IN_CLOUD}),a=async()=>n?n.isAvailable(t):!1;switch(e){case void 0:case I.ONLY_IN_CLOUD:return r();case I.ONLY_ON_DEVICE:{let c=n?await n.getOnDeviceStatus(t,{waitForDownload:!0}):"unavailable";switch(c){case"available":case"request-not-supported":return o();case"not-initialized":throw new d(u.DEVICE_MODEL_NOT_INITIALIZED,"The on-device model has not been downloaded. Call initializeDeviceModel() after a user interaction to start the download before making on-device requests.");case"unavailable":throw pt();case"download-in-progress":throw new d(u.ERROR,"On-device model download is still in progress.");default:{let l=c;throw new d(u.ERROR,`Unexpected on-device status: ${l}`)}}}case I.PREFER_ON_DEVICE:return await a()?o():r();case I.PREFER_IN_CLOUD:try{return await r()}catch(c){if(c instanceof d&&Bo.includes(c.code)&&await a())return o();throw c}default:throw new d(u.ERROR,`Unexpected inference mode: ${e}`)}}async function $o(t,e,n,s){return n=Vn(n),t.backend.backendType===L.GOOGLE_AI&&(n=Wn(n)),Tt({task:"streamGenerateContent",model:e,apiSettings:t,stream:!0,singleRequestOptions:s},JSON.stringify(n))}async function qn(t,e,n,s,i){let o=await zn(n,t.inferenceMode,s,()=>s.generateContentStream(n),()=>$o(t,e,n,i));return Po(o.response,t,o.inferenceSource)}async function jo(t,e,n,s){return n=Vn(n),t.backend.backendType===L.GOOGLE_AI&&(n=Wn(n)),Tt({model:e,task:"generateContent",apiSettings:t,stream:!1,singleRequestOptions:s},JSON.stringify(n))}async function Kn(t,e,n,s,i){let o=await zn(n,t.inferenceMode,s,()=>s.generateContent(n),()=>jo(t,e,n,i)),r=await Go(o.response,t);return{response:Se(r,o.inferenceSource)}}async function Go(t,e){let n=await t.json();return e.backend.backendType===L.GOOGLE_AI?It(n):n}var xn="SILENT_ERROR",Fn=10,mt=class{constructor(e,n,s){this.params=n,this.requestOptions=s,this._history=[],this._sendPromise=Promise.resolve(),this._apiSettings=e}async getHistory(){return await this._sendPromise,P(this._history).map(e=>({...e,parts:e.parts?e.parts.map(v):[]}))}async _sendMessage(e,n){let s={};await this._sendPromise;let i=[];return this._sendPromise=this._sendPromise.then(async()=>{let o,r=0,a=this.requestOptions?.maxSequentialFunctionCalls??Fn;do{let c;if(o){r++;let h=await this._callFunctionsAsNeeded(o);c=te(h)}else c=te(e);let l=this._formatRequest(c,[...i]);i.push(c);let f=await this._callGenerateContent(l,n);if(f)if(s=f,o=this._getCallableFunctionCalls(f.response),f.response.candidates&&f.response.candidates.length>0){let h={parts:f.response.candidates?.[0].content.parts||[],role:f.response.candidates?.[0].content.role||"model"};i.push(P(h))}else{let h=j(f.response);h&&_.warn(`sendMessage() was unsuccessful. ${h}. Inspect response object for details.`)}else o=void 0}while(o&&r<a);o&&r>=a&&_.warn(`Automatic function calling exceeded the limit of ${a} function calls. Returning last model response.`)}),await this._sendPromise,this._history=this._history.concat(i),s}async _sendMessageStream(e,n){await this._sendPromise;let s=[],o=(async()=>{let r,a=0,c=this.requestOptions?.maxSequentialFunctionCalls??Fn,l;do{let f;if(r){a++;let p=await this._callFunctionsAsNeeded(r);f=te(p)}else f=te(e);let h=this._formatRequest(f,[...s]);if(s.push(f),l=await this._callGenerateContentStream(h,n),r=this._getCallableFunctionCalls(l.firstValue),r&&l.firstValue&&l.firstValue.candidates&&l.firstValue.candidates.length>0){let p={...l.firstValue.candidates[0].content};p.role||(p.role="model"),s.push(p)}}while(r&&a<c);return r&&a>=c&&_.warn(`Automatic function calling exceeded the limit of ${c} function calls. Returning last model response.`),{stream:l.stream,response:l.response}})();return this._sendPromise=this._sendPromise.then(async()=>o).catch(r=>{throw new Error(xn)}).then(r=>r.response).then(r=>{if(r.candidates&&r.candidates.length>0){this._history=this._history.concat(s);let a={...r.candidates[0].content};a.role||(a.role="model"),this._history.push(P(a))}else{let a=j(r);a&&_.warn(`sendMessageStream() was unsuccessful. ${a}. Inspect response object for details.`)}}).catch(r=>{r.message!==xn&&r.name!=="AbortError"&&_.error(r)}),o}_getCallableFunctionCalls(e){let n=this.params?.tools?.find(i=>i.functionDeclarations);if(!n?.functionDeclarations)return;let s=$n(e);if(s){for(let i of s)if(!n.functionDeclarations?.some(r=>r.name===i.name&&typeof r.functionReference=="function"))return;return s}}async _callFunctionsAsNeeded(e){let n=[],s=[],i=this.params?.tools?.find(o=>o.functionDeclarations);if(i&&i.functionDeclarations){for(let r of e){let a=i.functionDeclarations.find(c=>c.name===r.name);if(a?.functionReference){let c=Promise.resolve(a.functionReference(r.args)).catch(l=>{let f=new d(u.ERROR,`Error in user-defined function "${a.name}": ${l.message}`);throw f.stack=l.stack,f});n.push({name:r.name,id:r.id,results:c}),s.push(c)}}await Promise.all(s);let o=[];for(let{name:r,id:a,results:c}of n){let l={name:r,response:await c};a&&(l.id=a),o.push({type:"functionResponse",functionResponse:l})}return o}else throw new d(u.REQUEST_ERROR,'No function declarations were provided in "tools".')}};var Vo=["text","inlineData","functionCall","functionResponse","thought","thoughtSignature"],Wo={user:["text","inlineData","functionResponse"],function:["functionResponse"],model:["text","functionCall","thought","thoughtSignature"],system:["text"]},Un={user:["model"],function:["model"],model:["user","function"],system:[]};function zo(t){let e=null;for(let n of t){let{role:s,parts:i}=n;if(!e&&s!=="user")throw new d(u.INVALID_CONTENT,`First Content should be with role 'user', got ${s}`);if(!Ln.includes(s))throw new d(u.INVALID_CONTENT,`Each item should include role field. Got ${s} but valid roles are: ${JSON.stringify(Ln)}`);if(!Array.isArray(i))throw new d(u.INVALID_CONTENT,"Content should have 'parts' property with an array of Parts");if(i.length===0)throw new d(u.INVALID_CONTENT,"Each Content should have at least one part");let o={text:0,inlineData:0,functionCall:0,functionResponse:0,thought:0,thoughtSignature:0,fileData:0,executableCode:0,codeExecutionResult:0};for(let a of i){if(a.type)o[a.type]+=1;else for(let c of["text","inlineData","functionCall","functionResponse","fileData","executableCode","codeExecutionResult"])c in a&&(o[c]+=1);"thought"in a&&a.thought&&(o.thought+=1),"thoughtSignature"in a&&a.thoughtSignature&&(o.thoughtSignature+=1)}let r=Wo[s];for(let a of Vo)if(!r.includes(a)&&o[a]>0)throw new d(u.INVALID_CONTENT,`Content with role '${s}' can't contain '${a}' part`);if(e&&!Un[s].includes(e.role))throw new d(u.INVALID_CONTENT,`Content with role '${s}' can't follow '${e.role}'. Valid previous roles: ${JSON.stringify(Un)}`);e=n}}var gt=class extends mt{constructor(e,n,s,i,o){super(e,i,o),this.model=n,this.chromeAdapter=s,this.params=i,this.requestOptions=o,i?.history&&(zo(i.history),this._history=P(i.history)),this.params?.systemInstruction!=null&&(this.params={...this.params,systemInstruction:Ct(this.params.systemInstruction)})}_formatRequest(e,n){return{safetySettings:this.params?.safetySettings,generationConfig:this.params?.generationConfig,tools:this.params?.tools,toolConfig:this.params?.toolConfig,systemInstruction:this.params?.systemInstruction,contents:[...this._history,...n,e]}}_callGenerateContent(e,n){return Kn(this._apiSettings,this.model,e,this.chromeAdapter,{...this.requestOptions,...n})}_callGenerateContentStream(e,n){return qn(this._apiSettings,this.model,e,this.chromeAdapter,{...this.requestOptions,...n})}async sendMessage(e,n){return this._sendMessage(e,n)}async sendMessageStream(e,n){return this._sendMessageStream(e,n)}};async function qo(t,e,n,s){n=ko(n);let i="";if(t.backend.backendType===L.GOOGLE_AI){let r=Do(n,e);i=JSON.stringify(r)}else i=JSON.stringify(n);return(await Tt({model:e,task:"countTokens",apiSettings:t,stream:!1,singleRequestOptions:s},i)).json()}async function Ko(t,e,n,s){if(t.inferenceMode===I.ONLY_ON_DEVICE)throw new d(u.UNSUPPORTED,"countTokens() is not supported for on-device models.");return qo(t,e,n,s)}var Et=class extends ft{constructor(e,n,s,i){super(e,n.model),this.chromeAdapter=i,this.generationConfig=n.generationConfig||{},Yo(this.generationConfig),this.safetySettings=n.safetySettings||[],this.tools=n.tools,this.toolConfig=n.toolConfig,this.systemInstruction=Ct(n.systemInstruction),this.requestOptions=s||{},i&&(this._apiSettings.inferenceMode=i.mode)}async initializeDeviceModel(e){let n=this._apiSettings.inferenceMode;if(!n||n===I.ONLY_IN_CLOUD)return;if(!this.chromeAdapter){if(n===I.ONLY_ON_DEVICE)throw pt();return}if(await this.chromeAdapter.downloadIfAvailable(e)===U.UNAVAILABLE){let i=pt();if(n===I.ONLY_ON_DEVICE)throw i;_.debug(i.message)}await this.chromeAdapter.downloadPromise}async generateContent(e,n){let s=ct(e);return Kn(this._apiSettings,this.model,{generationConfig:this.generationConfig,safetySettings:this.safetySettings,tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,...s},this.chromeAdapter,{...this.requestOptions,...n})}async generateContentStream(e,n){let s=ct(e),{stream:i,response:o}=await qn(this._apiSettings,this.model,{generationConfig:this.generationConfig,safetySettings:this.safetySettings,tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,...s},this.chromeAdapter,{...this.requestOptions,...n});return{stream:i,response:o}}startChat(e){return new gt(this._apiSettings,this.model,this.chromeAdapter,{tools:this.tools,toolConfig:this.toolConfig,systemInstruction:this.systemInstruction,generationConfig:this.generationConfig,safetySettings:this.safetySettings,...e},this.requestOptions)}async countTokens(e,n){let s=ct(e);return Ko(this._apiSettings,this.model,s,{...this.requestOptions,...n})}};function Yo(t){if(t.thinkingConfig?.thinkingBudget!=null&&t.thinkingConfig?.thinkingLevel)throw new d(u.UNSUPPORTED,"Cannot set both thinkingBudget and thinkingLevel in a config.");if(t.responseSchema!=null&&t.responseJsonSchema!=null)throw new d(u.UNSUPPORTED,"Cannot set both responseSchema and responseJsonSchema in a config.");if((t.responseSchema!=null||t.responseJsonSchema!=null)&&t.responseMimeType!=="application/json"&&t.responseMimeType!=="text/x.enum")throw new d(u.UNSUPPORTED,'responseMimeType must be set to "application/json" or "text/x.enum" if responseSchema or responseJsonSchema are set.')}var E=class{constructor(e){if(!e.type&&!e.anyOf)throw new d(u.INVALID_SCHEMA,"A schema must have either a 'type' or an 'anyOf' array of sub-schemas.");for(let n in e)this[n]=e[n];this.type=e.type,this.format=e.hasOwnProperty("format")?e.format:void 0,this.nullable=e.hasOwnProperty("nullable")?!!e.nullable:!1}toJSON(){let e={type:this.type};for(let n in this)this.hasOwnProperty(n)&&this[n]!==void 0&&(n!=="required"||this.type===V.OBJECT)&&(e[n]=this[n]);return e}static array(e){return new wt(e,e.items)}static object(e){return new At(e,e.properties,e.optionalProperties)}static string(e){return new Te(e)}static enumString(e){return new Te(e,e.enum)}static integer(e){return new bt(e)}static number(e){return new _t(e)}static boolean(e){return new yt(e)}static anyOf(e){return new St(e)}},bt=class extends E{constructor(e){super({type:V.INTEGER,...e})}},_t=class extends E{constructor(e){super({type:V.NUMBER,...e})}},yt=class extends E{constructor(e){super({type:V.BOOLEAN,...e})}},Te=class extends E{constructor(e,n){super({type:V.STRING,...e}),this.enum=n}toJSON(){let e=super.toJSON();return this.enum&&(e.enum=this.enum),e}},wt=class extends E{constructor(e,n){super({type:V.ARRAY,...e}),this.items=n}toJSON(){let e=super.toJSON();return e.items=this.items.toJSON(),e}},At=class extends E{constructor(e,n,s=[]){super({type:V.OBJECT,...e}),this.properties=n,this.optionalProperties=s}toJSON(){let e=super.toJSON();e.properties={...this.properties};let n=[];if(this.optionalProperties){for(let s of this.optionalProperties)if(!this.properties.hasOwnProperty(s))throw new d(u.INVALID_SCHEMA,`Property "${s}" specified in "optionalProperties" does not exist.`)}for(let s in this.properties)this.properties.hasOwnProperty(s)&&(e.properties[s]=this.properties[s].toJSON(),this.optionalProperties.includes(s)||n.push(s));return n.length>0&&(e.required=n),delete e.optionalProperties,e}},St=class extends E{constructor(e){if(e.anyOf.length===0)throw new d(u.INVALID_SCHEMA,"The 'anyOf' array must not be empty.");super({...e,type:void 0}),this.anyOf=e.anyOf}toJSON(){let e=super.toJSON();return this.anyOf&&Array.isArray(this.anyOf)&&(e.anyOf=this.anyOf.map(n=>n.toJSON())),e}};var Jo="audio-processor",xr=`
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
`;function Yn(t=le(),e){t=ie(t);let n=J(t,W),s=e?.backend??new G,i=Eo(s),o=n.getImmediate({identifier:i}),r=o.options;if(r){let a=e?.useLimitedUseAppCheckTokens,c=!!r.useLimitedUseAppCheckTokens;if(a!=null&&!!a!==c)throw new d(u.ALREADY_INITIALIZED,`getAI() has already been called for app "${t.name}" and this backend with useLimitedUseAppCheckTokens: ${c}. This option cannot be changed after the AI instance has been initialized. Pass the desired options to the first getAI() call for this app and backend, or omit useLimitedUseAppCheckTokens to reuse the existing instance.`);return o}return o.options={useLimitedUseAppCheckTokens:e?.useLimitedUseAppCheckTokens??!1},o}var Xo=["mode","onDeviceParams","inCloudParams"];function Jn(t,e,n){let s=e,i;if(s.mode){for(let a of Object.keys(e))Xo.includes(a)||_.warn(`When a hybrid inference mode is specified (mode is currently set to ${s.mode}), "${a}" cannot be configured at the top level. Configuration for in-cloud and on-device must be done separately in inCloudParams and onDeviceParams. Configuration values set outside of inCloudParams and onDeviceParams will be ignored.`);i=s.inCloudParams||{model:go}}else i=e;if(!i.model)throw new d(u.NO_MODEL,"Must provide a model name. Example: getGenerativeModel({ model: 'my-model-name' })");let o=t.chromeAdapterFactory?.(s.mode,typeof window>"u"?void 0:window,s.onDeviceParams),r=new Et(t,i,n,o);return r._apiSettings.inferenceMode=s.mode,r}function Qo(){x(new S(W,yo,"PUBLIC").setMultipleInstances(!0)),R(Dn,lt),R(Dn,lt,"esm2020")}Qo();var vt=t=>E.array({items:E.string(),description:t}),Zo=E.object({properties:{ime_jedi:E.string({description:"Ime jedi. Prazno, \u010De pro\u0161nja ni za jed."}),stevilo_oseb:E.integer({description:"Za koliko oseb so koli\u010Dine. 4, \u010De uporabnik ne pove druga\u010De."}),cas_v_minutah:E.integer({description:"Skupni \u010Das priprave in kuhanja v minutah"}),sestavine:vt('Vsaka sestavina posebej, npr. "500 g mleto meso", "3 jajca", "2 \u017Elici ~olj\u010Dno olje", "~sol"'),postopek:vt('Koraki v velelniku, npr. "\u010Cebulo sesekljaj in jo zlato prepra\u017Ei."'),priloge:E.array({description:"Natanko 3 razli\u010Dne priloge, najprimernej\u0161a prva. Prazno, \u010De jed prilogo \u017Ee vsebuje ali je ne potrebuje.",items:E.object({properties:{ime_priloge:E.string({description:'Kratko ime, npr. "Ri\u017E" ali "Pire krompir"'}),sestavine_priloge:vt('Samo sestavine priloge, v enaki obliki kot pri jedi, npr. "300 g ri\u017E"'),priprava:E.string({description:"Priprava priloge v enem ali dveh stavkih"})}})})}}),er=`Si izku\u0161en kuhar in pi\u0161e\u0161 recepte v pravilni knji\u017Eni sloven\u0161\u010Dini za doma\u010Do kuhinjo v Sloveniji.
Uporabnik napi\u0161e, kaj bi jedel. Vrni en preverjen, izvedljiv recept, ki upo\u0161teva vse njegove \u017Eelje, omejitve in alergije. Koli\u010Dine naj bodo za toliko oseb, kot \u017Eeli, sicer za 4 osebe, in naj bodo za to \u0161tevilo smiselne. Pri tradicionalnih jedeh se dr\u017Ei obi\u010Dajnih sestavin.
Sestavine: najprej koli\u010Dina, nato enota, nato ime v imenovalniku, kakor na nakupovalnem seznamu, npr. "500 g mleto meso", "2 plo\u010Devinki pelati", "3 jajca", "2 dl sladka smetana", "2 stroka \u010Desen".
Dovoljene enote: g, kg, ml, dl, l, \u017Elica, \u017Eli\u010Dka, strok, \u0161\u010Depec, plo\u010Devinka, vre\u010Dka, kozarec, lon\u010Dek, \u0161opek, zavitek, rezina; kose napi\u0161i samo s \u0161tevilom, npr. "2 \u010Debula". Brez opomb v oklepajih.
Pred ime osnovne zaloge, torej pred sol, poper, vsako olje, kis, suhe za\u010Dimbe in majhne koli\u010Dine moke ali sladkorja, vedno daj znak ~, npr. "2 \u017Elici ~olj\u010Dno olje", "1 \u017Eli\u010Dka ~mleta paprika", "~sol".
Vse sestavine iz postopka morajo biti na seznamu sestavin. Izberi, kar se dobi v obi\u010Dajni slovenski trgovini.
Postopek: 3 do 8 kratkih korakov v velelniku druge osebe ednine, brez \u0161tevilk, s temperaturami in \u010Dasi. Pri mesu, ribah in jajcih navedi, kako se prepozna, da so varno pe\u010Deni.
Priloge: \u010De se jed obi\u010Dajno je s prilogo, npr. meso ali riba v omaki, priloge ne vklju\u010Di v sestavine jedi, ampak predlagaj natanko 3 razli\u010Dne priloge, ki se k njej najbolje podajo, za enako \u0161tevilo oseb in ob upo\u0161tevanju istih omejitev in alergij. \u010Ce uporabnik prilogo dolo\u010Di sam ali jo jed \u017Ee vsebuje (testenine, ri\u017Eota, pica, enolon\u010Dnica), in pri juhah ter sladicah, naj bo seznam prilog prazen.
\u010Ce pro\u0161nja ni povezana s hrano, vrni prazno ime in prazne sezname.`,kt=null;window.NakupAI=async(t,e,n)=>{if(!kt){let i=ze(t,"ai");kn(i,{provider:new pe(e.key),isTokenAutoRefreshEnabled:!0}),kt=Jn(Yn(i,{backend:new G}),{model:e.model,systemInstruction:er,generationConfig:{responseMimeType:"application/json",responseSchema:Zo,maxOutputTokens:4096}},{timeout:45e3})}let s=JSON.parse((await kt.generateContent(n)).response.text());return{t:s.ime_jedi,p:s.stevilo_oseb,m:s.cas_v_minutah,s:s.sestavine,d:s.postopek,pr:(s.priloge||[]).map(i=>({n:i.ime_priloge,s:i.sestavine_priloge,d:i.priprava}))}};})();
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
