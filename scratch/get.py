import traceback
import subprocess as s,sys,os,time,threading,http.server,functools
if 'go' not in sys.argv:
    s.run([sys.executable,'-m','pip','install','-q','--break-system-packages','playwright','pillow'],check=True)
    sys.exit(s.run([sys.executable,'-u',__file__,'go']).returncode)
s.run(['git','clone','-q','--depth','1','-b','reports','https://github.com/snowshoe5055/Digital-Trucker-Atlas.git','/tmp/a'],check=True)
from PIL import Image,ImageDraw
im=Image.new('RGB',(3000,2000),(20,90,60));d=ImageDraw.Draw(im);d.rectangle((900,600,2100,1400),fill='white');d.text((1000,900),"TEST PICTURE",fill='black',font_size=130);im.save('/tmp/t.jpg')
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a):pass
threading.Thread(target=http.server.ThreadingHTTPServer(('127.0.0.1',8123),functools.partial(Q,directory='/tmp/a')).serve_forever,daemon=True).start()
from playwright.sync_api import sync_playwright
L=open('scratch/log.txt','w')
def say(*a):print(*a,flush=True);print(*a,file=L,flush=True)
with sync_playwright() as pw:
    b=pw.chromium.launch(channel='chrome',args=['--use-gl=swiftshader','--enable-unsafe-swiftshader'])
    p=b.new_page(viewport={'width':390,'height':700});p.on('console',lambda m:'eport' in m.text and say('console',m.text[:300]));p.on('pageerror',lambda e:say('ERR',str(e)[:200]))
    p.on('response',lambda r:'google' in r.url and 'macros' in r.url and say('http',r.status,r.url[:60]))
    p.goto('http://127.0.0.1:8123/index.html');p.wait_for_timeout(4000);p.check('#terms-check');p.click('#terms-agree');p.wait_for_timeout(1500)
    p.click('#report-toggle');p.click('[data-kind=road]');p.fill('#report-spot','41.60337, -84.40683');p.click('#report-find');p.wait_for_timeout(3000);say('spot info:',p.inner_text('#report-spot-info'))
    p.fill('#report-text','TEST from setup. Not a real problem.');p.set_input_files('#report-files','/tmp/t.jpg');p.wait_for_timeout(1500)
    t=time.time();p.click('#report-send');p.wait_for_selector('#report-done:not([hidden])',timeout=100000);say('result:',p.inner_text('#report-result'),round(time.time()-t,1),'s');p.screenshot(path='scratch/end.png')
L.close();os._exit(0)
