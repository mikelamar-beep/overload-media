"""Two stills of the real app's Filters page (made-up member): 'Just my state' picked, then 'Anywhere'.
  HS_DIST=<demo build> python3 screens.py OUTDIR      see ../ugc/README.md"""
import os,sys,re
OUT=sys.argv[1];here=os.path.dirname(os.path.abspath(__file__));s=open(here+'/../ugc/rec.py').read()
s=s[:s.index("    W=(412,732,1080/412)")].replace("DOCS={} if Q['scene']!='chat' else {","DOCS={").replace("json.load(open(sys.argv[1]))","{'scene':'filters'}").replace("OUT=sys.argv[2]","OUT=sys.argv[1]")
s=s.replace("os.path.abspath(__file__)","'"+here+"/../ugc/x'")
s+='''
    pg=page(360,740,3,'/filters');pg.evaluate("()=>{T('Cancel').style.marginRight='78px'}")
    tap="t=>{let e=T(t);while(e&&!e.hasAttribute('tabindex'))e=e.parentElement;e.click()}"
    pg.evaluate(tap,'Just my state (or country)');pg.wait_for_timeout(400);pg.screenshot(path=OUT+'/state.png')
    print(pg.evaluate("()=>{const r=T('Anywhere').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]}"))
    pg.evaluate(tap,'Anywhere');pg.wait_for_timeout(400);pg.screenshot(path=OUT+'/anywhere.png');b.close()
'''
exec(compile(s,'rec','exec'))
