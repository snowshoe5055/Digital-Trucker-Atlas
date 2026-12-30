import json,os,re,urllib.request,urllib.parse,subprocess,html
os.makedirs('data/raw/dc',exist_ok=True)
def get(u,t=90):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e
    print('FAIL',u,err); return b''
B='https://maps2.dcgis.dc.gov/dcgis/rest/services/'
for svc in ('DDOT/Parking','DCGIS_DATA/Transportation_Rail_Bus_WebMercator','DCGIS_DATA/Transportation_WebMercator','DCGIS_DATA/Transportation_Signs_Signals_Lights_WebMercator','DCGIS_DATA/Transportation_Roads_WebMercator','DCGIS_DATA/Transportation_Mobility_WebMercator'):
    d=json.loads(get(B+svc+'/MapServer?f=json') or '{}')
    print('##',svc,[(l['id'],l['name']) for l in d.get('layers',[])] if 'Parking' in svc else [(l['id'],l['name']) for l in d.get('layers',[]) if re.search('truck|bridge|clear|height|weight|tunnel|load|freight|overpass|weigh',l['name'],re.I)],d.get('error',''))
print('##',[s['name'] for s in json.loads(get(B+'DDOT?f=json') or '{}').get('services',[])])
print('##',[s['name'] for s in json.loads(get(B+'DCGIS_DATA?f=json') or '{}').get('services',[]) if 'ransp' in s['name']])
def grab(name,url):
    out=[];o=0
    while True:
        d=json.loads(get(url+'/query?'+urllib.parse.urlencode({'where':'1=1','outFields':'*','outSR':4326,'f':'geojson','resultOffset':o,'resultRecordCount':1000})) or '{}')
        f=d.get('features',[]);out+=f;o+=len(f)
        if len(f)<1000: break
    print('##',name,len(out),out and out[0]['properties']); json.dump({'type':'FeatureCollection','features':out},open('data/raw/dc/%s.geojson'%name,'w'))
grab('through',B+'DCGIS_DATA/Transportation_Rail_Bus_WebMercator/MapServer/104')
grab('p3',B+'DDOT/Parking/MapServer/3'); grab('p4',B+'DDOT/Parking/MapServer/4')
print(json.loads(get(B+'DDOT/Parking/MapServer/4?f=json') or '{}').get('description'))
p=get('https://godcgo.com/wp-content/uploads/DC-Truck-Map-2023_091423-compressed_FINAL-WEB.pdf')
print('pdf',len(p)); open('data/raw/dc/map.pdf','wb').write(p)
for n in ('2500','2501','2502','2503','2504','2505','2506','2510','2511','2200','4019','4020','2405'):
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'(?s)<(script|style).*?</\1>|<[^>]+>',' ',get('http://dcrules.elaws.us/dcmr/18-'+n).decode('utf8','replace'))))
    print('\n@@',n,t[:7000])
s=json.loads(get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'owner:DCGISopendata truck OR title:"DC Truck Map" OR title:"Truck Map" DDOT freight','num':60,'f':'json'})) or '{}')
for r in s.get('results',[]): print(r['title'],'|',r['type'],'|',r.get('url'),r['id'],r['owner'])
