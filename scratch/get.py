# moved plazas
import json,urllib.request as r,urllib.parse as u,time,math
UA={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}
P=json.load(open('scratch/pl.json'));H=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
out={}
for k in range(0,len(P),20):
    q='[out:json][timeout:90];('
    for s,n,d,(x,y),src in P[k:k+20]:
        a=f'(around:1200,{y},{x})';q+=f'nwr{a}[highway~"^(services|rest_area)$"];nwr{a}[amenity=fuel];'
    q+=');out tags center;'
    for t in range(9):
        try:
            d=json.load(r.urlopen(r.Request(H[t%3],data=u.urlencode({'data':q}).encode(),headers=UA),timeout=110))
            if d['elements']:
                for e in d['elements']:out[e['type']+str(e['id'])]=e
                break
        except Exception as e:print(k,t,e,flush=True)
        time.sleep(12)
    time.sleep(5)
print(len(out));json.dump(out,open('scratch/osm.json','w'))
for i,(s,n,d,(x,y),src) in enumerate(P):
    h=450;dy=h/110540;dx=h/(111320*math.cos(math.radians(y)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{x-dx},{y-dy},{x+dx},{y+dy}','bboxSR':4326,'imageSR':3857,'size':'600,600','format':'jpg','f':'image'})
    for t in range(4):
        try:open(f'scratch/q{i}.jpg','wb').write(r.urlopen(r.Request(U,headers=UA),timeout=60).read());break
        except Exception as e:print(i,e,flush=True);time.sleep(5)
