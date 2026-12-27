import json,urllib.request as r,urllib.parse as u,math,time
UA={'User-Agent':'Mozilla/5.0 (DigitalTruckerAtlas)'}
g=json.load(open('scratch/pa93.json'))['features'];out={}
def raw(U):return r.urlopen(r.Request(U,headers=UA),timeout=90).read()
def img(n,x,y,h):
    dy=h/110540;dx=h/(111320*math.cos(math.radians(y)))
    U='https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{x-dx},{y-dy},{x+dx},{y+dy}','bboxSR':4326,'imageSR':3857,'size':'500,500','format':'jpg','f':'image'})
    for t in range(4):
        try:open(f'scratch/{n}.jpg','wb').write(raw(U));return
        except Exception as e:time.sleep(4)
for i,f in enumerate(g):
    c=f['geometry']['coordinates'];c=c if f['geometry']['type']=='LineString' else c[0];x,y=c[0]
    d=.0025
    q=json.loads(raw('https://gis.penndot.pa.gov/arcgis/rest/services/opendata/roadwaysegments/MapServer/0/query?'+u.urlencode({'geometry':f'{x-d},{y-d},{x+d},{y+d}','geometryType':'esriGeometryEnvelope','inSR':4326,'outSR':4326,'spatialRel':'esriSpatialRelIntersects','outFields':'ST_RT_NO,TRAF_RT_NO_PREFIX,TRAF_RT_NO,TRAF_RT_NO2,TRAF_RT_NO_PREFIX2,STREET_NAME,DIR_IND,ROUTE_DIR,CTY_CODE,SEG_NO,FAC_TYPE','f':'geojson'})))
    out[i]=[(a['properties'],a['geometry']) for a in q['features']];img('p%d'%i,*c[len(c)//2],220)
VA=[f for f in json.load(open('scratch/ramps.json'))['features'] if f['properties']['s']=='VA']
for i,f in enumerate(VA):img('v%d'%i,*f['geometry']['coordinates'],220)
json.dump(out,open('scratch/near.json','w'))
