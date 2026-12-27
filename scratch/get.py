import json,urllib.request as r,urllib.parse as u,time,math
for i,(k,(x,y)) in enumerate(json.load(open('scratch/pts.json')).items()):
    h=230;dy=h/110540;dx=h/(111320*math.cos(math.radians(y)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{x-dx},{y-dy},{x+dx},{y+dy}','bboxSR':4326,'imageSR':3857,'size':'900,900','format':'jpg','f':'image'})
    for t in range(4):
        try:open(f'scratch/p{i}.jpg','wb').write(r.urlopen(r.Request(U,headers={'User-Agent':'DigitalTruckerAtlas/1.0'}),timeout=60).read());break
        except Exception as e:print(e);time.sleep(5)
