import json,urllib.request as r,urllib.parse as u,time,math,concurrent.futures as cf
UA={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def one(s):
    n,(x,y),h=s;dy=h/110540;dx=h/(111320*math.cos(math.radians(y)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{x-dx},{y-dy},{x+dx},{y+dy}','bboxSR':4326,'imageSR':3857,'size':'340,340','format':'jpg','f':'image'})
    for t in range(5):
        try:open(f'scratch/{n}.jpg','wb').write(r.urlopen(r.Request(U,headers=UA),timeout=60).read());return
        except Exception as e:time.sleep(4)
    print('no',n,flush=True)
with cf.ThreadPoolExecutor(5) as p:list(p.map(one,json.load(open('scratch/shots.json'))))
# hand
