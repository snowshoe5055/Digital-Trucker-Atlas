import json,urllib.request,urllib.parse,os
os.makedirs('data/raw/al',exist_ok=True)
Q={'b50':'way["ref"~"AL 50"]["bridge"];','wind':'way["waterway"]["name"~"Wind Creek|Tallapoosa River"](32.55,-86.05,32.85,-85.55);','all50':'way["ref"~"AL 50(;|$)"];'}
for k,q in Q.items():
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(h,urllib.parse.urlencode({'data':'[out:json][timeout:60];(%s);out geom tags;'%q}).encode(),{'User-Agent':'Digital Trucker Atlas'}),timeout=90))
            json.dump(r['elements'],open('data/raw/al/%s.json'%k,'w'))
            for e in r['elements']:
                g=e['geometry']; t=e['tags']; print('WAY',k,round(min(p['lat'] for p in g),4),round(max(p['lat'] for p in g),4),round(min(p['lon'] for p in g),4),round(max(p['lon'] for p in g),4),e['id'],t.get('ref'),t.get('name'),t.get('highway'),t.get('maxweight'),{a:b for a,b in t.items() if 'weight' in a or 'bridge' in a},round((g[0]['lat']+g[-1]['lat'])/2,5),round((g[0]['lon']+g[-1]['lon'])/2,5),len(g))
            break
        except Exception as x: print('ERRO',k,h,x)
import urllib.request,io,os,time,concurrent.futures as cf
from PIL import Image,ImageDraw
exec(open('scripts/tiles.py').read()); os.makedirs('data/raw/al',exist_ok=True)
W,HT=480,340 # 2
def tile(a,w):
    n,la,lo=a; h=w*HT/W*.83
    u='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?bbox=%.6f,%.6f,%.6f,%.6f&bboxSR=4326&imageSR=3857&size=%d,%d&format=jpg&f=image'%(lo-w/2,la-h/2,lo+w/2,la+h/2,W,HT)
    for i in range(4):
        try: im=Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Digital Trucker Atlas'}),timeout=60).read())).convert('RGB'); break
        except Exception as e: im=Image.new('RGB',(W,HT),'gray'); time.sleep(3)
    d=ImageDraw.Draw(im); d.rectangle((0,0,150,13),fill='black'); d.text((3,1),n,fill='yellow'); d.line((W/2-6,HT/2,W/2+6,HT/2),fill='red'); d.line((W/2,HT/2-6,W/2,HT/2+6),fill='red')
    for x in range(0,W,60): d.line((x,HT-5,x,HT),fill='yellow')
    for y in range(0,HT,60): d.line((0,y,5,y),fill='yellow')
    return im
for nm,L,w,per in (('st',A,.010,12),('br',B,.004,12)):
    with cf.ThreadPoolExecutor(6) as e: T=list(e.map(lambda a:tile(a,w),L))
    for k in range(0,len(T),per):
        g=T[k:k+per]; s=Image.new('RGB',(W*4+12,(HT+4)*((len(g)+3)//4)),'white')
        for i,t in enumerate(g): s.paste(t,((i%4)*(W+4),(i//4)*(HT+4)))
        s.save('data/raw/al/sheet_%s%d.jpg'%(nm,k//per),quality=88); print('SHEET',nm,k//per)
# 2b
# 3
# 4
# again
