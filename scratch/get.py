import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def raw(U,n=2):
    for t in range(n):
        try:return r.urlopen(r.Request(U,headers=UA),timeout=60).read()
        except Exception as e:print(U[:170],e,flush=True);time.sleep(3)
def go(U,n=2):
    b=raw(U,n)
    try:return json.loads(b) if b else None
    except ValueError:print('not json',U[:120],b[:80]);return None
import math
def img(n,lat,lon,h):
    dy=h/110540;dx=h/(111320*math.cos(math.radians(lat)))
    b=raw('https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{lon-dx},{lat-dy},{lon+dx},{lat+dy}','bboxSR':4326,'imageSR':3857,'size':'1000,1000','format':'jpg','f':'image'}),4)
    if b:open('scratch/p_'+n+'.jpg','wb').write(b)
img('Moorhead',46.8462,-96.692,450);img('Moorhead2',46.8462,-96.682,450);img('CarltonN',46.6721,-92.4650,110);img('CarltonS',46.6726,-92.4672,110)
