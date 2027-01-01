import sys,base64,subprocess
from playwright.sync_api import sync_playwright
k=sys.argv[1];fr=[float(x) for x in sys.argv[2].split(',')] if len(sys.argv)>2 else None
with sync_playwright() as p:
    b=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--allow-file-access-from-files','--no-sandbox']);pg=b.new_page();pg.on('pageerror',lambda e:print('ERR',e));pg.goto('file:///home/claude/work/charts/v.html');pg.evaluate('ready')
    get=lambda t:base64.b64decode(pg.evaluate("([k,t])=>{draw(k,t);return c.toDataURL('image/jpeg',.94).split(',')[1]}",[k,t]))
    if fr:
        for i,t in enumerate(fr): open(f's{k}{i}.jpg','wb').write(get(t))
    else:
        n=int(pg.evaluate(f'DUR.{k}')*30)
        e=subprocess.Popen(f'ffmpeg -v error -y -f image2pipe -c:v mjpeg -r 30 -i - -c:v libx264 -crf 17 -preset medium -pix_fmt yuv420p t{k}.mp4 && mv t{k}.mp4 {k}.mp4',shell=True,stdin=subprocess.PIPE)
        for i in range(n): e.stdin.write(get(i/30))
        e.stdin.close();print(k,n,e.wait())
