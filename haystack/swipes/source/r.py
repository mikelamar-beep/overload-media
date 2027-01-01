import base64,sys
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files','--no-sandbox']);pg=b.new_page();pg.on('pageerror',lambda e:print('ERR',e));pg.on('console',lambda m:print(m.text));pg.goto('file:///home/claude/work/swipe/s.html');pg.evaluate('ready')
    for k,n in pg.evaluate('cnt').items():
        for i in range(n): open(f'{k}{i+1}.jpg','wb').write(base64.b64decode(pg.evaluate("([k,i])=>{draw(k,i);return c.toDataURL('image/jpeg',.93).split(',')[1]}",[k,i])))
        print(k,n)
