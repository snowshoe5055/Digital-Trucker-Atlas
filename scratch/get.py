import json,urllib.request as r,urllib.parse as u,time,math
C=json.load(open('scratch/cand.json'))
def img(name,lon,lat,half):
    dy=half/110540;dx=half/(111320*math.cos(math.radians(lat)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{lon-dx},{lat-dy},{lon+dx},{lat+dy}','bboxSR':4326,'imageSR':3857,'size':'700,700','format':'jpg','f':'image'})
    for t in range(4):
        try:
            open(f'scratch/{name}.jpg','wb').write(r.urlopen(r.Request(U,headers={'User-Agent':'DigitalTruckerAtlas/1.0'}),timeout=60).read());return
        except Exception as e:print(name,e,flush=True);time.sleep(5)
for k,(x,y) in C.items():
    img('n'+k,x,y,90);img('w'+k,x,y,450)
H=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
out={}
for k,R in (('1',9000),('2',14000),('4',9000),('6',9000),('12',2500),('18',400),('26',2500),('29',3000),('32',3000),('7',900)):
    x,y=C[k];a=f'(around:{R},{y},{x})'
    big=R>3000
    q=f'[out:json][timeout:90];(way{a}[bridge][railway];way{a}[bridge][highway];way{a}[highway][maxheight];way{a}[highway][tunnel];'+(f'way{a}[highway][ref];' if big else f'way{a}[railway];way{a}[highway];way{a}[man_made];node{a}[man_made];')+');out tags geom;'
    for t in range(9):
        try:
            d=json.load(r.urlopen(r.Request(H[t%3],data=u.urlencode({'data':q}).encode(),headers={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}),timeout=120))
            if d['elements']: out[k]=d['elements'];break
        except Exception as e:print(k,t,e,flush=True)
        time.sleep(8)
json.dump(out,open('scratch/osm2.json','w'),separators=(',',':'))
