import json,re,time,urllib.request,urllib.parse
def get(u,data=None,t=150):
    for i in range(4):
        try: return urllib.request.urlopen(urllib.request.Request(u,data=data,headers={'User-Agent':'Digital Trucker Atlas (github.com/snowshoe5055)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(8)
    print('FAIL',u[:120],err); return b''
R=json.load(open('data/raw/dc/rows.json'))
q='[out:json][timeout:120];('+''.join('way(around:14,%f,%f)[highway~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified|service|living_street|motorway_link|trunk_link|primary_link|secondary_link|tertiary_link)$"];'%(r['at'][1],r['at'][0]) for r in R)+');out tags geom;'
q2='[out:json][timeout:120];(way[highway][maxheight](38.79,-77.12,39.0,-76.9);node[maxheight](38.79,-77.12,39.0,-76.9);way[highway][maxweight](38.79,-77.12,39.0,-76.9);nwr[amenity=weighbridge](38.79,-77.12,39.0,-76.9););out tags geom;'
for n,x in (('osm_under',q),('osm_height',q2)):
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        d=get(h,urllib.parse.urlencode({'data':x}).encode())
        if d: break
    open('data/raw/dc/%s.json'%n,'wb').write(d); print(n,len(d))
print(get('https://catalog.data.gov/dataset/weigh-in-motion-sites')[:1] and re.findall(r'https?://[^"\\ ]*(?:MapServer|dcgis|opendata)[^"\\ ]*',get('https://catalog.data.gov/dataset/weigh-in-motion-sites').decode('utf8','replace'))[:20])
B='https://maps2.dcgis.dc.gov/dcgis/rest/services/DCGIS_DATA/'
for s in ('Transportation_TrafficVolume_WebMercator','Transportation_Sensors_WebMercator','Transportation_Commerce_WebMercator'):
    d=json.loads(get(B+s+'/MapServer?f=json') or '{}'); print(s,[(l['id'],l['name']) for l in d.get('layers',[])])
    for l in d.get('layers',[]):
        if re.search('weigh|motion',l['name'],re.I): print(get(B+s+'/MapServer/%d/query?where=1%%3D1&outFields=*&outSR=4326&f=geojson'%l['id'])[:5000])
for q in ('weigh in motion DDOT','"I-295 Weigh Station"'):
    for r in json.loads(get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'num':15,'f':'json'})) or '{}').get('results',[]): print(q,'|',r['title'],r['type'],r.get('url'),r['owner'])
