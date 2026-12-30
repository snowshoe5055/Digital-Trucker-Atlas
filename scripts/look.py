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
N=[x['name'] for x in ok(T).get('services',[])]; print('ALL',sorted(set(N)))
for s in ('OnSystem_Bridges','OffSystem_Bridges','Bridges_Turnpike','Load_Posted_Bridges','Bridges_Posted_15Tons','PortsOfEntry_WeighStations','RestAreaParking','MPR_RestParking_Interstates'):
    fs=ok(T+'/'+s+'/FeatureServer')
    for l in fs.get('layers',[])[:4]:
        m,g=pages(T+'/%s/FeatureServer/%d'%(s,l['id'])); print('LAY',s,l['id'],l['name'],m.get('geometryType'),len(g),m.get('editingInfo'),re.sub('<[^>]+>',' ',m.get('description') or '')[:200]); print('   P',json.dumps(g[0]['properties'])[:3500] if g else ''); json.dump({'type':'FeatureCollection','features':g},open('data/raw/ok/%s_%d.geojson'%(s,l['id']),'w'),separators=(',',':'))
for nm,q in (('enid','https://services6.arcgis.com/LIvKKeLD11lMmJuJ/arcgis/rest/services/Truck_Routes/FeatureServer'),('enidT','https://services6.arcgis.com/LIvKKeLD11lMmJuJ/arcgis/rest/services/Enid_Transportation/FeatureServer'),('tcbr','https://services6.arcgis.com/afI6w4ZBSVtA8tmF/arcgis/rest/services/Editable_Bridge_Structures_view/FeatureServer')):
    for l in ok(q).get('layers',[]):
        m,g=pages(q+'/%d'%l['id']); print('LAY',nm,l['id'],l['name'],m.get('geometryType'),len(g),m.get('editingInfo')); print('   P',json.dumps(g[0]['properties'])[:1200] if g else ''); json.dump({'type':'FeatureCollection','features':g},open('data/raw/ok/%s_%d.geojson'%(nm,l['id']),'w'),separators=(',',':'))
import subprocess
b=get('https://oklahoma.gov/content/dam/ok/en/odot/about-us/laws-rules/size-and-weight-permits/size-weight-restrictions/restriction-list.pdf')
if b:
    open('/tmp/r.pdf','wb').write(b); subprocess.run(['pdftotext','-layout','/tmp/r.pdf','data/raw/ok/restrict.txt']); print('PDF',len(b))
P=get('https://oklahoma.gov/odot/about-us/laws-rules/size-and-weight-permits.html').decode('utf8','replace'); print('LINKS',sorted(set(re.findall(r'href="([^"]*(?:pdf|map|bridge|clear)[^"]*)"',P)))[:60])
