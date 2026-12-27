"""Films the real Haystack app (made-up members) frame by frame, timed to the voice.
  python3 rec.py cues.json OUTDIR      HS_DIST = the demo web build (see README.md)"""
import sys,json,threading,http.server,os,base64
from playwright.sync_api import sync_playwright
ROOT=os.environ.get('HS_DIST','/home/claude/hsdemo/dist-web');OUT=sys.argv[2];Q=json.load(open(sys.argv[1]));FPS=30
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(s,p):
        p=p.split('?')[0];p=p[4:] if p.startswith('/web') else p;f=ROOT+p
        return f if os.path.isfile(f) else ROOT+'/index.html'
    def log_message(s,*a):pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',0),H);threading.Thread(target=srv.serve_forever,daemon=True).start()
U=f'http://127.0.0.1:{srv.server_port}/web'
photo='data:image/jpeg;base64,'+base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'him.jpg'),'rb').read()).decode()
JS='''()=>{window.S=()=>{let b=null;document.querySelectorAll('div').forEach(d=>{const r=d.getBoundingClientRect();if(d.scrollHeight>d.clientHeight+60&&getComputedStyle(d).overflowY!='visible'&&getComputedStyle(d).overflowY!='hidden'&&r.width>300&&r.height>300)b=d});return b};
window.T=(t)=>{let b=null;document.querySelectorAll('div,span').forEach(e=>{if(e.children.length==0&&e.textContent.replace('✓','').trim()==t&&e.getBoundingClientRect().width)b=e});return b};
for(const[t,k]of[['Cancel','marginLeft'],['Save','marginRight']]){const e=T(t);if(e&&location.pathname.endsWith('filters'))e.style[k]='16px'}
const st=document.createElement('style');st.textContent='*{outline:none!important}#dot{position:fixed;width:46px;height:46px;margin:-23px;border-radius:50%;background:rgba(40,30,20,.32);border:2px solid rgba(255,255,255,.85);z-index:99999;pointer-events:none;opacity:0}#ring{position:fixed;border:4px solid #C8922E;border-radius:14px;z-index:99998;pointer-events:none;opacity:0;box-sizing:border-box}';document.head.append(st);
for(const i of['dot','ring']){const d=document.createElement('div');d.id=i;document.body.append(d)}}'''
HER='her.jpg'
b64=lambda n:'data:image/jpeg;base64,'+base64.b64encode(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),n),'rb').read()).decode()
Q_HER='What does a perfect Sabbath afternoon look like to you?'
import datetime
Yr=datetime.date.today().year
P0=dict(intent='marriage',sabbath='strict',faithActivity='active',churchInvolvement='weekly',baptism='baptized',ellenWhite='inspired',health='mindful',photoPaths=[''],ageMin=22,ageMax=36,ageSet=True,location=None,verification={'status':'none'},onboarded=True,isActive=True,searchRange='anywhere',timeline='1-2-years',wantsKids='want',hasKids='no',maritalHistory='never',bio='',prompts=[])
DOCS={} if Q['scene']!='chat' else {'profiles/me':{**P0,'uid':'me','firstName':'Marcus','gender':'man','birthDate':f'{Yr-28}-01-01','state':'GA','city':'Decatur','churchName':'Belvedere','photos':[''],'diet':'vegetarian','dateIdeas':['picnic']},
 'profiles/her':{**P0,'uid':'her','firstName':'Leah','gender':'woman','birthDate':f'{Yr-27}-01-01','state':'GA','city':'Marietta','churchName':'Marietta Church','photos':[b64(HER)],'diet':'vegetarian','photoCheck':{'status':'verified'},'openingMove':Q_HER,'prompts':[{'id':'potluck-dish','answer':'Mac and cheese. It goes first.'}],'dateIdeas':['picnic','farmers-market']},
 'matches/her_me':{'users':['her','me'],'createdBy':'me','lastMessage':'','messagedBy':[]}}
ease=lambda x:0 if x<=0 else 1 if x>=1 else x*x*(3-2*x)
def lerp(keys,t):
    if t<=keys[0][0]:return keys[0][1]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if t<b:return x+(y-x)*ease((t-a)/(b-a))
    return keys[-1][1]
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome')
    def page(w,h,s,path):
        c=b.new_context(viewport={'width':w,'height':h},device_scale_factor=s,is_mobile=True,has_touch=True);pg=c.new_page()
        pg.add_init_script('window.__STACK='+json.dumps(['her' if DOCS else 'him'])+';window.__DOCS='+json.dumps(DOCS)+';window.__PHOTOS='+json.dumps({'him':photo}));pg.goto(U+path);pg.wait_for_timeout(3500);pg.evaluate(JS);return pg
    top=lambda pg,t:pg.evaluate("t=>{const e=T(t),s=S();return e.getBoundingClientRect().top-s.getBoundingClientRect().top+s.scrollTop}",t)
    def film(pg,name,dur,scroll,taps=(),rings=(),act=None):
        d=f'{OUT}/{name}';os.makedirs(d,exist_ok=True);done=set()
        for f in range(round(dur*FPS)):
            t=f/FPS
            if act:act(t,f)
            if len(scroll)>1:pg.evaluate("y=>{const s=S();if(s)s.scrollTop=y}",lerp(scroll,t))
            for i,(at,txt) in enumerate(taps):
                if t>=at-.18 and t<at+.25:
                    o=min(1,(t-at+.18)/.12,(at+.25-t)/.12)
                    pg.evaluate("([t,o])=>{const d=document.getElementById('dot'),e=T(t);d.style.opacity=o;if(!e)return;const r=e.getBoundingClientRect();d.style.left=(r.left+r.width/2)+'px';d.style.top=(r.top+r.height/2)+'px';d.style.opacity=o}",[txt,o])
                elif i in done: pg.evaluate("()=>{dot.style.opacity=0}")
                if t>=at and i not in done:
                    done.add(i);pg.evaluate("t=>{let e=T(t);if(!e){console.warn('no '+t);throw Error('not on screen: '+t)}while(e&&!e.hasAttribute('tabindex'))e=e.parentElement;(e||T(t)).click()}",txt)
            pg.evaluate("()=>{ring.style.opacity=0}")
            for a,z,txt in rings:
                if a<=t<z: pg.evaluate("([t,o])=>{const e=T(t);if(!e)return;const r=e.parentElement.getBoundingClientRect(),d=document.getElementById('ring');d.style.left=(r.left-10)+'px';d.style.width=(r.width+20)+'px';d.style.top=(r.top-1)+'px';d.style.height=(r.height+4)+'px';d.style.opacity=o}",[txt,min(1,(t-a)/.12)])
            pg.screenshot(path=f'{d}/{f:04d}.jpg',type='jpeg',quality=95)
    W=(412,732,1080/412)
    qa,qb=Q['a'],Q['b'];d=qa['dur']
    if Q['scene']=='filters':     # sets Sabbath + diet dealbreakers, then his profile
        page(390,844,2,'/stack').screenshot(path=f'{OUT}/hand.png')
        pg=page(*W,'/filters');y=top(pg,'Diet')
        film(pg,'a',d,[(0,y-250),(.1*d,y-250),(.38*d,y-120)],[(qa['tap'],'Keep it fully, sundown to sundown'),(qa['tap']+.55,'Vegetarian')])
        pg=page(*W,'/profile/him');c=qb;y1,y2,y3=top(pg,'Home church'),top(pg,'Diet'),top(pg,'Timeline')
        film(pg,'b',c['dur'],[(0,0),(max(.05,c['church']-.4),0),(c['church'],y1-250),(c['diet']-.3,y1-250),(c['diet'],y2-300),(c['marriage']-.3,y2-300),(c['marriage'],y3-300)],(),[(c['church'],c['diet']-.25,'Home church'),(c['diet'],c['marriage']-.25,'Diet'),(c['marriage'],99,'Timeline')])
    if Q['scene']=='chat':        # her Opening Move, his typed answer, then a date idea
        page(390,844,2,'/stack').screenshot(path=f'{OUT}/hand.png')
        W=(340,604,1080/340);pg=page(*W,'/chat/her_me');film(pg,'a',d,[(0,0)],[(qa['tap'],'Answer ›')],[(.15,qa['tap'],Q_HER)])
        pg.wait_for_timeout(300);A_="Church, lunch, then a trail until sundown 😄"
        def act(t,f):
            n=int(len(A_)*min(1,max(0,(t-.1)/max(.3,qb['send']-.25))))
            if t<qb['send'] and n>act.n:pg.locator('textarea').first.fill(A_[:n]);act.n=n
        act.n=0
        film(pg,'b',qb['dur'],[(0,0)],[(qb['send'],'Send'),(qb['calendar'],'📅'),(qb['suggest']+.35,'A park picnic')],(),act)
    b.close()
