import json,os,re,urllib.request,urllib.parse,time
os.makedirs('data/raw/nm',exist_ok=True)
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

def pages(u,where='1=1',out='*',prec=5):
    m=ok(u); n=min(1000,m.get('maxRecordCount') or 1000); got=[]
    while 1:
        r=J(u+'/query?'+urllib.parse.urlencode({'where':where,'outFields':out,'outSR':4326,'f':'geojson','resultOffset':len(got),'resultRecordCount':n,'geometryPrecision':prec,'orderByFields':'OBJECTID'})); f=r.get('features',[]); got+=f
        if not f or not ((r.get('properties') or {}).get('exceededTransferLimit') or len(f)==n): return m,got
O='https://services.arcgis.com/hOpd7wfnKm16p9D9/arcgis/rest/services/'
S=O+'Sign/FeatureServer/0'
m=ok(S); print('SIGN',m.get('description','')[:900],m.get('maxRecordCount'),m.get('editingInfo'),[f['name'] for f in m['fields']])
r=J(S+'/query?'+urllib.parse.urlencode({'where':'1=1','groupByFieldsForStatistics':'MUTCDCODE,MUTCDNAME','outStatistics':json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]),'f':'json','resultRecordCount':2000}))
for f in sorted(r.get('features',[]),key=lambda f:-f['attributes']['n']): a=f['attributes']; print('C',a['MUTCDCODE'],'|',a['MUTCDNAME'],'|',a['n'])
W=" OR ".join("UPPER(SIGNTEXT) LIKE '%%%s%%'"%w for w in ('TRUCK','CLEARANCE','TONS','WEIGHT','AXLE','SEMI','TRAILER','HAZARDOUS','HAZMAT','CHAIN','GRADE','RUNAWAY','LENGTH','WEIGH ','PORT OF ENTRY','VEHICLES OVER','COMMERCIAL','REST AREA','LBS'))+" OR MUTCDCODE LIKE 'W12%' OR MUTCDCODE LIKE 'R12%' OR MUTCDCODE LIKE 'R5-2%' OR MUTCDCODE LIKE 'R14%' OR MUTCDCODE LIKE 'W7%' OR MUTCDCODE LIKE 'W1-13%' OR MUTCDCODE LIKE 'M4-4%' OR MUTCDCODE LIKE 'W10-5%'"
keep='OBJECTID,COUNTY,ROUTENAME,ROUTEID,DIRECTION,MEASURE,MUTCDNAME,MUTCDCODE,MUTCDCATEGORY,SIGNTEXT,MILE_POST,FACING_DIRECTION,MOUNTING_LOCATION,CONDITION,COMMENTS,LATITUDE,LONGITUDE,COLLECTION_DATE'
have=[f['name'] for f in m['fields']]; keep=','.join(k for k in keep.split(',') if k in have)
m,g=pages(S,W,keep); print('GOT',len(g)); json.dump({'type':'FeatureCollection','features':g},open('data/raw/nm/signs.geojson','w'),separators=(',',':'))
for n in ('Bridges/FeatureServer/0','National_Bridge_Inventory/FeatureServer/0','NMDOT_Rest_Areas/FeatureServer/0','Ports_of_Entry/FeatureServer/0','I40_Truck_Parking/FeatureServer/0','I40_Geometric_Climbing_Lanes/FeatureServer/0'):
    if 'National' in n: continue
    m,g=pages(O+n); print('GET',n,len(g),(m.get('description') or '')[:300]); json.dump({'type':'FeatureCollection','features':g},open('data/raw/nm/%s.geojson'%n.split('/')[0],'w'),separators=(',',':'))
for u in ('TruckRoutes_1','TruckBannedRoads_1'):
    m,g=pages('https://services7.arcgis.com/p0Gk2nDbPs7KEqSZ/arcgis/rest/services/%s/FeatureServer/0'%u); print('WSP',u,len(g),m.get('extent'),[f['properties'] for f in g[:2]])
q=ok(O.rstrip('/')); print('ALLSVC',' '.join(x['name'] for x in q['services']))
qs={'x':'nwr["highway"~"^(services|rest_area)$"](31.3,-109.06,37.01,-103.0);','h':'nwr["maxheight"](31.3,-109.06,37.01,-103.0);','w':'way["maxweight"](31.3,-109.06,37.01,-103.0);','p':'nwr["highway"="weigh_station"](31.3,-109.06,37.01,-103.0);way["service"="weigh_station"](31.3,-109.06,37.01,-103.0);'}
for k,q in qs.items():
    for srv in ('https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter')*2:
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(srv,urllib.parse.urlencode({'data':'[out:json][timeout:170];('+q+');out center tags;'}).encode(),{'User-Agent':'Digital Trucker Atlas'}),timeout=200)); json.dump(r['elements'],open('data/raw/nm/osm_%s.json'%k,'w')); print('OP',k,len(r['elements'])); break
        except Exception as e: print('OPFAIL',srv,e); time.sleep(5)
