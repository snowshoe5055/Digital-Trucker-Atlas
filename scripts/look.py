import json,os,re,urllib.request,urllib.parse,time
os.makedirs('data/raw/tx',exist_ok=True)
def get(u,t=120,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(3)
    print('FAIL',u[:160],err); return b''
def J(u):
    try: return json.loads(get(u) or '{}')
    except Exception: print('BAD',u[:120]); return {}
import collections
def ok(u): return J(u+'?f=json')
def find(q,n=25):
    r=J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' AND (type:"Feature Service" OR type:"Map Service")','num':n})+'&f=json&z=1')
    for x in r.get('results',[]): print('Q',q[:45],'|',x['title'],'|',x['owner'],'|',x.get('url'))
T='https://services6.arcgis.com/RBtoEUQ2lmN0K3GY/arcgis/rest/services'
def pages(u,where='1=1',out='*',prec=5):
    m=ok(u); n=min(1000,m.get('maxRecordCount') or 1000); got=[]
    while 1:
        r=J(u+'/query?'+urllib.parse.urlencode({'where':where,'outFields':out,'outSR':4326,'f':'geojson','resultOffset':len(got),'resultRecordCount':n,'geometryPrecision':prec})); f=r.get('features',[]); got+=f
        if not f or not ((r.get('properties') or {}).get('exceededTransferLimit') or len(f)==n): return m,got
for h in ('https://services6.arcgis.com/RBtoEUQ2lmN0K3GY/ArcGIS/rest/services/MPR_RestParking_Interstates/FeatureServer','https://services7.arcgis.com/p6OX6CjG8lXHZvik/arcgis/rest/services/ODOT_LRTP_Statewide_Basemap/FeatureServer'):
    d=ok(h); print('SVC',h[-60:],[(l['id'],l['name']) for l in d.get('layers',[])+d.get('tables',[])],d.get('error'))
    for l in d.get('layers',[]):
        if re.search('rest|park|port|weigh|truck|plaza|freight',l['name'],re.I):
            m,g=pages(h+'/%d'%l['id']); print('LAY',l['id'],l['name'],len(g),m.get('editingInfo'),g[0]['properties'] if g else ''); json.dump({'type':'FeatureCollection','features':g},open('data/raw/ok/x%s_%d.geojson'%(h.split('/')[-2][:6],l['id']),'w'))
qs={'x':'nwr["highway"~"^(services|rest_area)$"](33.6,-103.1,37.05,-94.4);','h':'nwr["maxheight"](33.6,-100.05,37.05,-94.4);nwr["maxheight"](36.4,-103.1,37.05,-100);'}
for k,q in qs.items():
    for srv in ('https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter')*2:
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(srv,urllib.parse.urlencode({'data':'[out:json][timeout:170];('+q+');out center tags;'}).encode(),{'User-Agent':'Digital Trucker Atlas'}),timeout=200)); json.dump(r['elements'],open('data/raw/ok/osm_%s.json'%k,'w')); print('OP',k,len(r['elements'])); break
        except Exception as e: print('OPFAIL',srv,e); time.sleep(5)
