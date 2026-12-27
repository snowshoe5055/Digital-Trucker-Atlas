import json,urllib.request as r,urllib.parse as u,math,time
UA={'User-Agent':'Mozilla/5.0 (DigitalTruckerAtlas)'}
g=json.load(open('scratch/pa93.json'))['features'];out={}
def raw(U):return r.urlopen(r.Request(U,headers=UA),timeout=90).read()
import os
def img(n,x,y,h):
    if os.path.exists(f'scratch/{n}.jpg'):return
    dy=h/110540;dx=h/(111320*math.cos(math.radians(y)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{x-dx},{y-dy},{x+dx},{y+dy}','bboxSR':4326,'imageSR':3857,'size':'500,500','format':'jpg','f':'image'})
    for t in range(8):
        try:
            b=raw(U)
            if b[:2]!=b'\xff\xd8':raise RuntimeError(b[:80])
            open(f'scratch/{n}.jpg','wb').write(b);return
        except Exception as e:time.sleep(4)
for i,f in enumerate(g):
    c=f['geometry']['coordinates'];c=c if f['geometry']['type']=='LineString' else c[0];x,y=c[0]
    img('p%d'%i,*c[len(c)//2],220)
VA=[f for f in json.load(open('scratch/ramps.json'))['features'] if f['properties']['s']=='VA']
for i,f in enumerate(VA):img('v%d'%i,*f['geometry']['coordinates'],220)

