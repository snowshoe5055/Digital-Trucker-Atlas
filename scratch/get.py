import json,urllib.request as r,urllib.parse as u,time,math
C=json.load(open('scratch/cand.json'));D=json.load(open('scratch/cand2.json'));UA={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=4):
    for t in range(n):
        try:return r.urlopen(r.Request(U,headers=UA),timeout=60).read()
        except Exception as e:print(U[:120],e,flush=True);time.sleep(5)
for k,(lon,lat) in D.items():
    half=60 if k[0]!='7' else 220
    dy=half/110540;dx=half/(111320*math.cos(math.radians(lat)))
    b=go('https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{lon-dx},{lat-dy},{lon+dx},{lat+dy}','bboxSR':4326,'imageSR':3857,'size':'1000,1000','format':'jpg','f':'image'}))
    if b:open(f'scratch/z{k}.jpg','wb').write(b)
out={}
for k,(x,y) in list(C.items())+list(D.items()):
    d=.004
    b=go('https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query?'+u.urlencode({'geometry':f'{x-d},{y-d},{x+d},{y+d}','geometryType':'esriGeometryEnvelope','inSR':4326,'outSR':4326,'where':'1=1','outFields':'*','f':'geojson'}))
    if b:out[k]=json.loads(b).get('features',[])
json.dump(out,open('scratch/nbi.json','w'))
for k,U in (('arch','https://en.wikipedia.org/w/api.php?action=query&format=json&prop=coordinates|extracts&explaintext=1&generator=search&gsrlimit=3&gsrsearch='+u.quote('Highway 61 Arch Blytheville Arkansas Missouri state line')),
            ('eagle','https://en.wikipedia.org/w/api.php?action=query&format=json&prop=extracts&explaintext=1&titles=War_Eagle_Bridge')):
    b=go(U)
    if b:open(f'scratch/{k}.json','wb').write(b)
