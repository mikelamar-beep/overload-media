"""Films the real Haystack app (made-up members) for the phone in the shot, frame by frame.
  python3 app.py cues.json OUTDIR      HS_DIST = demo web build, see ../ugc/README.md
Scenes: sheet (chat > calendar > suggest a date), diet (profile scroll), answer (Opening Move)."""
import sys,json,threading,http.server,os,base64,datetime
from playwright.sync_api import sync_playwright
HERE=os.path.dirname(os.path.abspath(__file__));ROOT=os.environ.get('HS_DIST','/home/claude/hsdemo/dist-web');OUT=sys.argv[2];Q=json.load(open(sys.argv[1]));FPS=30
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s,p):
        p=p.split('?')[0];p=p[4:] if p.startswith('/web') else p;f=ROOT+p
        return f if os.path.isfile(f) else ROOT+'/index.html'
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/web';Y=datetime.date.today().year
b64=lambda n:'data:image/jpeg;base64,'+base64.b64encode(open(f'{HERE}/../ugc/{n}','rb').read()).decode()
P0=dict(intent='marriage',sabbath='strict',faithActivity='active',churchInvolvement='weekly',baptism='baptized',ellenWhite='inspired',health='mindful',photoPaths=[''],ageMin=22,ageMax=36,ageSet=True,location=None,verification={'status':'none'},onboarded=True,isActive=True,searchRange='anywhere',timeline='1-2-years',wantsKids='want',hasKids='no',maritalHistory='never',bio='',prompts=[],diet='vegetarian')
woman={**P0,'firstName':'Leah','gender':'woman','birthDate':f'{Y-27}-01-01','state':'GA','city':'Marietta','churchName':'Marietta Church','photos':[b64('her.jpg')],'photoCheck':{'status':'verified'}}
man={**P0,'firstName':'Daniel','gender':'man','birthDate':f'{Y-31}-01-01','state':'GA','city':'Duluth','churchName':'Duluth Church','photos':[b64('him.jpg')],'photoCheck':{'status':'verified'}}
ideas=Q.get('ideas',['church-lunch','hymn-sing','picnic'])
other=man if Q.get('match')=='man' else woman;mine=woman if other is man else man
other={**other,'uid':'her','dateIdeas':Q.get('their_ideas',ideas),'bio':Q.get('bio','')};mine={**mine,'uid':'me','dateIdeas':[]}
if Q.get('opening'):other['openingMove']=Q['opening']
DOCS={'profiles/me':mine,'profiles/her':other,'matches/her_me':{'users':['her','me'],'createdBy':'me','lastMessage':'x' if Q.get('chat') else '','messagedBy':['her','me'] if Q.get('chat') else []}}
MSG=Q.get('chat',[])
for i,(w,t) in enumerate(MSG):DOCS[f'matches/her_me/messages/s{i}']={'from':w,'text':t}
JS='''()=>{window.T=(t)=>{let b=null;document.querySelectorAll('div,span').forEach(e=>{if(e.children.length==0&&e.textContent.replace('✓','').trim()==t&&e.getBoundingClientRect().width)b=e});return b};
window.S=()=>{let b=null;document.querySelectorAll('div').forEach(d=>{const r=d.getBoundingClientRect(),o=getComputedStyle(d).overflowY;if(d.scrollHeight>d.clientHeight+60&&o!='visible'&&o!='hidden'&&r.width>200&&r.height>300)b=d});return b};
{const e=T('•••');if(e)e.style.marginRight='10px'}
const st=document.createElement('style');st.textContent='*{outline:none!important;caret-color:transparent}#dot{position:fixed;width:40px;height:40px;margin:-20px;border-radius:50%;background:rgba(40,30,20,.30);border:2px solid rgba(255,255,255,.9);z-index:99999;pointer-events:none;opacity:0}#ring{position:fixed;border:3.5px solid #C8922E;border-radius:12px;z-index:99998;pointer-events:none;opacity:0;box-sizing:border-box}#press{position:fixed;background:rgba(200,146,46,.20);border-radius:12px;z-index:99997;pointer-events:none;opacity:0}';document.head.append(st);
for(const i of['dot','ring','press']){const d=document.createElement('div');d.id=i;document.body.append(d)}}'''
ease=lambda x:0 if x<=0 else 1 if x>=1 else x*x*(3-2*x)
def lerp(k,t):
    if t<=k[0][0]:return k[0][1]
    for (a,x),(b,y) in zip(k,k[1:]):
        if t<b:return x+(y-x)*ease((t-a)/(b-a))
    return k[-1][1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    c=b.new_context(viewport={'width':300,'height':612},device_scale_factor=3,is_mobile=True,has_touch=True);pg=c.new_page()
    pg.add_init_script('window.__STACK=["her"];window.__PHOTOS={};window.__DOCS='+json.dumps(DOCS)+';')
    pg.add_init_script('''const go=()=>{if(!window.__stamp)return setTimeout(go,5);let i=0,n=Date.now();for(const k of Object.keys(window.__DOCS))if(k.includes('/messages/'))window.__stamp(k,n-6e5+(i++)*3e4)};go()''')
    pg.goto(U+('/profile/her' if Q['scene']=='diet' else '/chat/her_me'));pg.wait_for_timeout(3500);pg.evaluate(JS)
    d=OUT+'/app';os.makedirs(d,exist_ok=True);done=set();typed=0
    dur=Q['dur'];taps=Q.get('taps',[])        # [time, text, 'finger'|'dot']
    scroll=None
    if Q['scene']=='diet':
        top=lambda t:pg.evaluate("t=>{const e=T(t),s=S();return e.getBoundingClientRect().top-s.getBoundingClientRect().top+s.scrollTop}",t)
        y1,y2=top('Diet')-300,top('First-date ideas')-250
        a,z=Q['at'];scroll=[(0,0),(.25,0),(a,y1),(z,y1),(z+.7,y2)]
    for f in range(round(dur*FPS)+2):
        t=f/FPS
        if scroll:
            pg.evaluate("y=>{S().scrollTop=y}",lerp(scroll,t))
            if a-.05<=t<z:pg.evaluate("([t,o])=>{const e=T(t);if(!e)return;const r=e.parentElement.getBoundingClientRect(),d=ring;d.style.left=(r.left-7)+'px';d.style.width=(r.width+14)+'px';d.style.top=(r.top-1)+'px';d.style.height=(r.height+3)+'px';d.style.opacity=o}",['Diet',min(1,(t-a+.05)/.12)])
            else:pg.evaluate("()=>{ring.style.opacity=0}")
        if Q.get('type'):
            ty=Q['type'];n=int(len(ty['text'])*min(1,max(0,(t-ty['from'])/(ty['to']-ty['from']))))
            if n>typed and t<ty['to']+.05:pg.locator('textarea').first.fill(ty['text'][:n]);typed=n
        if Q.get('reply') and t>=Q['reply'][1] and 'r' not in done:
            done.add('r');pg.evaluate("t=>{const p='matches/her_me/messages/reply';window.__demo.__put(p,{from:'her',text:t,at:{__ts:1}})}",Q['reply'][0])
        for i,(at,txt,kind) in enumerate(taps):
            if at-.12<=t<at+.10 and i not in done:
                pg.evaluate("([t,k,o])=>{const e=T(t);if(!e)return;const r=e.getBoundingClientRect();if(k=='dot'){dot.style.left=(r.left+r.width/2)+'px';dot.style.top=(r.top+r.height/2)+'px';dot.style.opacity=o}else{let q=e;while(q&&!q.hasAttribute('tabindex'))q=q.parentElement;const s=(q||e).getBoundingClientRect();press.style.left=s.left+'px';press.style.top=s.top+'px';press.style.width=s.width+'px';press.style.height=s.height+'px';press.style.opacity=o}}",[txt,kind,1])
            if t>=at and i not in done:
                done.add(i);r=pg.evaluate("t=>{let e=T(t);if(!e)return null;const r=e.getBoundingClientRect(),y=(r.top+r.height/2)/innerHeight;while(e&&!e.hasAttribute('tabindex'))e=e.parentElement;(e||T(t)).click();return y}",txt)
                print(f'tap "{txt}" at {t:.2f}s, screen height {r}')
                assert r is not None,'not on screen: '+txt
            if i in done and t>=at+.08:pg.evaluate("()=>{dot.style.opacity=0;press.style.opacity=0}")
        pg.screenshot(path=f'{d}/{f:04d}.jpg',type='jpeg',quality=95)
    b.close()
