"""Real Haystack screens (made-up members) for duo.py: each filter before and after the tap, then stack, profile, chat.
  HS_DIST=<demo build> python3 duo_screens.py OUTDIR     prints tap points (0-1 of the screen)"""
import sys,os,json
here=os.path.dirname(os.path.abspath(__file__));OUT=sys.argv[1];s=open(here+'/../ugc/rec.py').read()
s=s[:s.index("    W=(412,732,1080/412)")].replace("DOCS={} if Q['scene']!='chat' else {","DOCS={").replace("json.load(open(sys.argv[1]))","{'scene':'filters'}").replace("OUT=sys.argv[2]","OUT=sys.argv[1]").replace("os.path.abspath(__file__)","'"+here+"/../ugc/x'").replace("['her' if DOCS else 'him']","WHO")
s=s.replace("with sync_playwright()","WHO=['him']\nwith sync_playwright()")+'''
    tap="t=>{let e=T(t);while(e&&!e.hasAttribute('tabindex'))e=e.parentElement;const r=e.getBoundingClientRect();e.click();return [(r.left+r.width/2)/innerWidth,(r.top+r.height/2)/innerHeight]}"
    R={}
    for n,first,pick in (('sabbath','Keep it fully, sundown to sundown','Keep it fully, sundown to sundown'),('diet','Vegan','Clean meats only'),('ellen','Inspired counsel, I read her daily','Inspired counsel, I read her daily'),('marriage','Ready to marry in the next 1–2 years','Ready to marry in the next 1–2 years')):
        pg=page(360,740,3,'/filters');pg.evaluate("()=>{T('Cancel').style.marginRight='78px'}")
        pg.evaluate("t=>{S().scrollTop+=T(t).getBoundingClientRect().top-210}",first);pg.wait_for_timeout(400);pg.screenshot(path=f'{OUT}/{n}-0.png')
        R[n]=pg.evaluate(tap,pick);pg.wait_for_timeout(400);pg.screenshot(path=f'{OUT}/{n}-1.png')
    for n,u in (('stack','/stack'),('profile','/profile/him')):
        try:pg=page(360,740,3,u);pg.wait_for_timeout(500);pg.screenshot(path=f'{OUT}/{n}.png');print(n,pg.evaluate('()=>document.body.innerText').replace(chr(10),' | ')[:500])
        except Exception as e:print(n,str(e)[:200])
    json.dump(R,open(OUT+'/taps.json','w'));print(R);b.close()
'''
exec(compile(s,'s','exec'))
