// Captures real Overload screens for one lift from a local web build of the app. node cap.js <lift>
const http=require('http'),fs=require('fs'),path=require('path'),pp=require('puppeteer-core');
const ROOT='/tmp/web',DAY=864e5,now=Date.now();
const srv=http.createServer((q,r)=>{let p=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));if(!fs.existsSync(p)||fs.statSync(p).isDirectory())p=ROOT+'/index.html';
 r.setHeader('content-type',{'.js':'text/javascript','.html':'text/html','.ttf':'font/ttf','.png':'image/png'}[path.extname(p)]||'application/octet-stream');fs.createReadStream(p).pipe(r)});
const P={hammer:{groups:['biceps','triceps','forearms'],lifts:[['hammer',[30,30,30,30,35,35,35]],['inccurl',[20,20,25,25,25,25,30]],['pushdown',[50,50,55,55,60,60,65]],['f_dumbbell_bicep_curl',[25,25,25,30,30,30,30]]]},
 incline:{groups:['chest','shoulders','triceps'],lifts:[['incdb',[55,55,55,60,60,60,65]],['pecdeck',[110,115,120,125,130,135,140]],['dbsp',[45,45,50,50,50,55,55]],['pushdown',[50,50,55,55,60,60,65]]]},
 lateral:{groups:['shoulders','traps'],lifts:[['lat',[20,20,20,20,25,25,25]],['dbsp',[45,45,50,50,50,55,55]],['facepull',[40,45,45,50,50,55,55]],['x_rev_pecdeck',[70,75,80,80,85,90,90]]]}};
const RT={hammer:[12,13,14,15,12,13,14],incline:[10,11,12,10,11,12,10],lateral:[12,13,14,15,12,13,14]},TODAY={hammer:14,incline:11,lateral:14};
function state(k,phase){const c=P[k],s=[];
 for(let i=0;i<7;i++)s.push({id:'s'+i,ts:now-(7*(7-i)-2)*DAY-3*36e5,day:'volume',minutes:45,exercises:c.lifts.map(([key,w])=>({key,sets:[RT[k][i],RT[k][i]-1,RT[k][i]-1].map(r=>({w:w[i],r,d:2}))}))});
 if(phase==='after')s.push({id:'today',ts:now-36e5,day:'volume',minutes:44,exercises:c.lifts.map(([key,w])=>({key,sets:[TODAY[k],TODAY[k]-1,TODAY[k]-1].map(r=>({w:w[6],r,d:2}))}))});
 s.reverse();
 const items=c.lifts.map(([key,w],j)=>({key,sets:[0,1,2].map(i=>({w:w[6],r:TODAY[k],d:2,done:j===0&&i===0&&phase!=='plan',target:{w:w[6],r:TODAY[k]}}))}));
 const draft=phase==='after'||phase==='hist'?null:{id:'d',minutes:45,groups:c.groups,day:'volume',deload:false,startedAt:phase==='plan'?null:now-(6*60+24)*1000,items,note:'',pro:true,prShot:null};
 return {sessions:s,prefs:{},settings:{weeklyGoal:4,restAlerts:false,healthSync:false,supersets:false,reminders:{on:false,days:[],hour:18},cardioGoal:true,unit:'lb',bodyweight:180,sex:'m',analytics:false},draft,builds:[now-DAY],meta:{reviewAskedAt:now,proOfferShown:true,earlyOfferShown:true,freeDone:true,freeUsed:3,firstOpened:true,sourceAsked:true,restAsked:true,reminderOffered:true,recapSeen:['2026-11','2026-12','2026']},profile:{goal:'muscle',days:4,split:'upper_lower',minutes:45,experience:'some',age:'25_39'},deleted:[],customs:[],cardio:[],editedAt:now}}
(async()=>{srv.listen(8099);const b=await pp.launch({executablePath:process.env.CHROME_BIN||'/usr/bin/google-chrome',args:['--no-sandbox','--hide-scrollbars']});
 const lifts=process.argv.slice(2).length?process.argv.slice(2):Object.keys(P);
 for(const k of lifts){fs.mkdirSync('out/'+k,{recursive:true});
{const pg=await b.newPage();await pg.setViewport({width:402,height:815,deviceScaleFactor:3,isMobile:true,hasTouch:true});
   await pg.setRequestInterception(true);pg.on('request',r=>r.url().startsWith('http://localhost:8099')||r.url().startsWith('data:')||r.url().startsWith('blob:')?r.continue():r.abort());
   await pg.evaluateOnNewDocument(s=>{localStorage.clear();localStorage.setItem('overload-state-v1',s)},JSON.stringify(state(k,'hist')));
   await pg.goto('http://localhost:8099/',{waitUntil:'load'});await new Promise(r=>setTimeout(r,5000));
   const click=t=>pg.evaluate(t=>{const e=[...document.querySelectorAll('*')].filter(x=>x.childElementCount===0&&x.textContent.trim().startsWith(t)).pop();if(!e)return 'no '+t;let n=e;while(n&&n.getAttribute&&!n.getAttribute('tabindex')&&!n.getAttribute('role'))n=n.parentElement;(n||e).click();return 'ok'},t);

   const W=ms=>new Promise(r=>setTimeout(r,ms));const tap=t=>pg.evaluate(t=>{const e=[...document.querySelectorAll('*')].filter(x=>x.childElementCount===0&&x.textContent.trim()===t).pop();if(!e)return null;let n=e;while(n&&n.getAttribute&&!n.getAttribute('tabindex')&&!n.getAttribute('role'))n=n.parentElement;const r=(n||e).getBoundingClientRect();(n||e).click();return [(r.left+r.width/2)/innerWidth,(r.top+r.height/2)/innerHeight]},t);
   const top=(t,y)=>pg.evaluate((t,y)=>{const e=[...document.querySelectorAll('*')].filter(x=>x.childElementCount===0&&x.textContent.trim().toLowerCase()===t.toLowerCase()).pop();let n=e.parentElement;while(n&&!(n.scrollHeight>n.clientHeight+50&&/auto|scroll/.test(getComputedStyle(n).overflowY)))n=n.parentElement;n.scrollTop+=e.getBoundingClientRect().top-y;return n.scrollTop},t,y);
   const R={};fs.mkdirSync('pick',{recursive:true});const shot=n=>pg.screenshot({path:`pick/${n}.png`});
   await click('Change');await W(1500);await top('MUSCLE GROUPS',110);await W(500);await shot('m0');R.push=await tap('Push');await W(900);await shot('m1');
   await top('TIME',110);await W(500);await shot('t0');R.time=await tap('30 min');await W(900);await shot('t1');
   const bt=await pg.evaluate(()=>{const e=[...document.querySelectorAll('*')].filter(x=>x.childElementCount===0&&/^Build .* workout/.test(x.textContent.trim())).pop();return e&&e.textContent});console.log(bt);
   await tap(bt);await W(2500);await shot('plan');console.log(pg.url(),JSON.stringify(R),await pg.evaluate(()=>document.body.innerText.replace(/\n/g,' | ').slice(0,700)));
  }}
 await b.close();srv.close()})();