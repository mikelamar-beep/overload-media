// DEMO ONLY: in-memory stand-in for Firebase so the real app can be filmed with made-up members.
class Timestamp { constructor(ms){this.ms=ms;this.seconds=Math.floor(ms/1000);} toMillis(){return this.ms;} toDate(){return new Date(this.ms);} static now(){return new Timestamp(Date.now());} static fromMillis(m){return new Timestamp(m);} }
const Y=new Date().getFullYear();
const base={intent:'marriage',diet:'vegetarian',sabbath:'strict',faithActivity:'active',churchInvolvement:'weekly',baptism:'baptized',ellenWhite:'inspired',health:'mindful',photoPaths:[''],ageMin:24,ageMax:38,ageSet:true,location:null,verification:{status:'none'},onboarded:true,isActive:true,searchRange:'anywhere',timeline:'1-2-years',wantsKids:'want',hasKids:'no',maritalHistory:'never'};
const P=window.__PHOTOS||{};
const D={
 'profiles/me':{...base,uid:'me',firstName:'Naomi',gender:'woman',birthDate:`${Y-29}-01-01`,state:'GA',city:'Gainesville',churchName:'Gainesville Church',bio:'',prompts:[],photos:[P.me||''],dealbreakers:{}},
 'profiles/him':{...base,uid:'him',firstName:'Daniel',gender:'man',birthDate:`${Y-31}-01-01`,state:'GA',city:'Duluth',churchName:'Duluth Church',photos:[P.him||''],photoCheck:{status:'verified'},health:'relaxed',bio:'Physical therapist, weekend hiker, decent cook. Sabbath afternoons are for a trail and a long talk.',prompts:[{id:'potluck-dish',answer:'Enchiladas. Bring a container.'}],openingMove:'What does your perfect Sabbath look like?',dateIdeas:['nature-walk','church-lunch']},
 'profiles/b2':{...base,uid:'b2',firstName:'Marcus',gender:'man',birthDate:`${Y-33}-01-01`,state:'GA',city:'Decatur',churchName:'Atlanta Belvedere',photos:[P.b2||P.him||''],bio:'',prompts:[]},
 'config/launch':{allFree:true},'config/testers':{uids:[],noPlus:[]},
 'swipes/him_me':{from:'him',to:'me',action:'add',at:Timestamp.now()},
};
Object.assign(D,window.__DOCS||{});
const subs=new Set(); window.__stamp=(p,ms)=>Object.assign(D[p],{at:new Timestamp(ms)});const ping=()=>setTimeout(()=>subs.forEach(f=>f()),0);
const res=(v)=>v&&v.__ts?Timestamp.now():v&&v.__union?v.__union:v;
const put=(path,data,merge)=>{const cur=merge?{...(D[path]||{})}:{};for(const[k,v]of Object.entries(data)){if(k.includes('.')){const[a,b]=k.split('.');cur[a]={...(cur[a]||{}),[b]:res(v)};}else cur[k]=v&&v.__union?[...new Set([...(cur[k]||[]),...v.__union])]:res(v);}D[path]=cur;ping();};
const snapDoc=(path)=>({id:path.split('/').pop(),exists:()=>path in D,data:()=>D[path],ref:{path},metadata:{hasPendingWrites:false}});
const runQ=(q)=>{let L=Object.keys(D).filter(k=>k.startsWith(q.path+'/')&&k.slice(q.path.length+1).indexOf('/')<0).map(snapDoc);
 for(const c of q.cs||[]){if(c.t==='w')L=L.filter(d=>{const v=d.data()[c.f];return c.o==='=='?v===c.v:c.o==='in'?c.v.includes(v):c.o==='array-contains'?(v||[]).includes(c.v):true;});if(c.t==='o')L.sort((a,b)=>{const x=a.data()[c.f],y=b.data()[c.f];const m=(x?.toMillis?.()??x??0)-(y?.toMillis?.()??y??0);return c.d==='desc'?-m:m;});if(c.t==='l')L=L.slice(0,c.n);}
 return{docs:L,size:L.length,empty:!L.length,forEach:f=>L.forEach(f)};};
let auto=0;
const user={uid:'me',email:'demo@example.com',displayName:'Naomi',getIdToken:async()=>'x'};
const auth={currentUser:user};
const calls={
 getStack:(d)=>d&&d.preview?{count:null}:{cards:(window.__STACK||['him']).filter(i=>!D['swipes/me_'+i]).map(i=>({profile:{...D['profiles/'+i]}})),empty:null},
};
module.exports={Timestamp,
 getApps:()=>[],getApp:()=>({}),initializeApp:()=>({}),
 getAuth:()=>auth,initializeAuth:()=>auth,getReactNativePersistence:()=>({}),connectAuthEmulator(){},onAuthStateChanged:(a,f)=>{setTimeout(()=>f(user),0);return()=>{};},signOut:async()=>{},deleteUser:async()=>{},createUserWithEmailAndPassword:async()=>({user}),signInWithEmailAndPassword:async()=>({user}),sendPasswordResetEmail:async()=>{},getAdditionalUserInfo:()=>null,GoogleAuthProvider:class{},signInWithPopup:async()=>({user}),
 getFirestore:()=>({}),connectFirestoreEmulator(){},
 collection:(r,...p)=>({path:p.join('/')}),
 doc:(r,...p)=>p.length?{path:p.join('/'),id:p[p.length-1]}:{path:r.path+'/m'+(++auto),id:'m'+auto},
 query:(c,...cs)=>({path:c.path,cs}),where:(f,o,v)=>({t:'w',f,o,v}),orderBy:(f,d)=>({t:'o',f,d}),limit:(n)=>({t:'l',n}),
 getDoc:async(r)=>snapDoc(r.path),getDocs:async(q)=>runQ(q),
 setDoc:async(r,d,o)=>put(r.path,d,!!o),updateDoc:async(r,d)=>put(r.path,d,true),deleteDoc:async(r)=>{delete D[r.path];ping();},
 addDoc:async(c,d)=>{const p=c.path+'/m'+(++auto);put(p,d);return{id:'m'+auto,path:p};},
 onSnapshot:(q,...a)=>{const f=a.find(x=>typeof x==='function');let last;const run=()=>{const s=q.cs?runQ(q):(q.path.split('/').length%2?runQ(q):snapDoc(q.path));const key=JSON.stringify(s.docs?s.docs.map(d=>[d.id,d.data()]):s.data()||null);if(key!==last){last=key;f(s);}};subs.add(run);setTimeout(run,0);return()=>subs.delete(run);},
 serverTimestamp:()=>({__ts:1}),arrayUnion:(...v)=>({__union:v}),arrayRemove:()=>({__union:[]}),increment:(n)=>n,deleteField:()=>undefined,
 writeBatch:()=>{const ops=[];const b={set:(r,d,o)=>(ops.push(()=>put(r.path,d,!!o)),b),update:(r,d)=>(ops.push(()=>put(r.path,d,true)),b),delete:(r)=>(ops.push(()=>delete D[r.path]),b),commit:async()=>{ops.forEach(f=>f());ping();}};return b;},
 getFunctions:()=>({}),connectFunctionsEmulator(){},httpsCallable:(f,n)=>async(d)=>{const c=calls[n];if(!c)throw Object.assign(new Error('demo: '+n),{code:'unavailable'});return{data:c(d)};},
 getStorage:()=>({}),connectStorageEmulator(){},ref:()=>({}),uploadBytes:async()=>({}),getDownloadURL:async()=>'',deleteObject:async()=>{},
 __put:put,__D:D};
if(typeof window!=='undefined')window.__demo=module.exports;
