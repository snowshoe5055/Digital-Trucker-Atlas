import json,os,re,urllib.request,urllib.parse,collections
os.makedirs('data/raw/dc',exist_ok=True)
def get(u,t=90):
    for i in range(3):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e
    print('FAIL',u,err); return b''
B='https://maps2.dcgis.dc.gov/dcgis/rest/services/'
def grab(name,url):
    out=[];o=0
    while True:
        d=json.loads(get(url+'/query?'+urllib.parse.urlencode({'where':'1=1','outFields':'*','outSR':4326,'f':'geojson','resultOffset':o,'resultRecordCount':1000})) or '{}')
        f=d.get('features',[]);out+=f;o+=len(f)
        if len(f)<1000: break
    print('##',name,len(out),out and out[0]['properties'])
    if out: json.dump({'type':'FeatureCollection','features':out},open('data/raw/dc/%s.geojson'%name,'w'))
for svc in ('DDOT/Bridges','DDOT/Tunnels','DDOT/DdotAssets','DDOT/Inspections','DDOT/Signs','DDOT/TruckRoutes','DDOT/Freight'):
    for k in ('MapServer','FeatureServer'):
        d=json.loads(get(B+svc+'/%s?f=json'%k) or '{}')
        print('##',svc,k,[(l['id'],l['name']) for l in d.get('layers',[])],d.get('error',''))
        if svc=='DDOT/Bridges' and k=='MapServer':
            for l in d.get('layers',[]): grab('br%d'%l['id'],B+svc+'/MapServer/%d'%l['id'])
print([s['name'] for s in json.loads(get(B+'DDOT?f=json') or '{}').get('services',[])][38:])
for n in (9,71,133): grab('t%d'%n,B+'DCGIS_DATA/Transportation_WebMercator/MapServer/%d'%n)
for q in ('"truck map" "District of Columbia"','DDOT vertical clearance','DDOT freight truck','"DC truck" ddot','freight.ddot.dc.gov','posted clearance DC DDOT tunnel'):
    s=json.loads(get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'num':40,'f':'json'})) or '{}')
    for r in s.get('results',[]): print(q,'|',r['title'],'|',r['type'],'|',r.get('url'),r['id'],r['owner'])
s=get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'freight.ddot.dc.gov type:"Hub Page"','num':50,'f':'json'}))
print(s[:300])
h=json.loads(get('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'title:"Oversize/Overweight Vehicles"','num':20,'f':'json'})) or '{}')
for r in h.get('results',[]):
    print('OSOW',r['title'],r['id'],r['owner'],r['type']); print(re.sub(r'<[^>]+>',' ',get('https://www.arcgis.com/sharing/rest/content/items/%s/data?f=json'%r['id']).decode('utf8','replace'))[:9000])
