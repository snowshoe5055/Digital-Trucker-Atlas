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

R='https://gis.dot.nm.gov/epermit/rest/services/Network_Layers/Route_Measures/MapServer/'
ids=['US82','US380','NM14','NM112','NM126','NM165','NM4','NM15','NM35','NM152','NM78','NM159','NM434','NM503','NM556','NM423','NM45','NM47','NM137','NM570','NM150','NM518','NM130','NM475','NM41','NM531','NM599','NM1','NM122']
out={}
for l in (0,1):
    r=J(R+'%d/query?'%l+urllib.parse.urlencode({'where':'RouteId IN (%s)'%','.join("'%s%s'"%(n,d) for n in ids for d in 'PM'),'outFields':'RouteId,FromDate,ToDate','returnM':'true','outSR':4326,'geometryPrecision':6,'f':'json'}))
    if 'features' not in r: print('RM',l,str(r)[:300])
    for f in r.get('features',[]): out.setdefault(f['attributes']['RouteId'],[]).append(f); 
for k,v in sorted(out.items()): print('RM',k,len(v),[(f['attributes']['FromDate'],f['attributes']['ToDate'],len(f['geometry']['paths']),f['geometry'].get('hasM'),f['geometry']['paths'][0][0],f['geometry']['paths'][-1][-1]) for f in v][:3])
json.dump(out,open('data/raw/nm/lines.json','w'),separators=(',',':'))
for u in ('TruckRoutes_1','TruckBannedRoads_1'):
    U='https://services7.arcgis.com/p0Gk2nDbPs7KEqSZ/arcgis/rest/services/'+u+'/FeatureServer'
    print('INFO',u,ok(U).get('serviceItemId'),J(U.replace(U,'https://www.arcgis.com/sharing/rest/content/items/%s'%ok(U).get('serviceItemId'))+'?f=json').get('description'),ok(U+'/0').get('editingInfo'))
    m,g=pages(U+'/0'); json.dump({'type':'FeatureCollection','features':g},open('data/raw/nm/sf_%s.geojson'%u,'w'),separators=(',',':'))
r=J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'owner:Jay.puckett_wsp5','num':40,'f':'json'}))
for x in r.get('results',[]): print('PK',x['title'],x['type'],time.strftime('%Y-%m',time.gmtime(x['modified']/1000)),(x.get('snippet') or '')[:120])
