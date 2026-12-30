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
for q in ('owner:ODOT_GIS','oklahoma AND odot AND bridge','oklahoma AND "vertical clearance"','oklahoma AND (posted OR "load posted") AND bridge','oklahoma AND "weigh station"','oklahoma AND "port of entry"','oklahoma AND "rest area"','oklahoma AND "truck route"','oklahoma AND freight','oklahoma AND turnpike AND plaza','"truck route" AND tulsa','"truck route" AND "oklahoma city"','"truck routes" AND norman','"truck route" AND lawton','"truck route" AND enid','"truck route" AND edmond','"truck parking" AND oklahoma','odot oklahoma highway restrictions','oklahoma AND "low clearance"','ACOG truck route','INCOG truck route'): find(q)
for h in ('https://gis.odot.ok.gov/arcgis/rest/services','https://gis.okladot.state.ok.us/arcgis/rest/services','https://okgis.odot.ok.gov/arcgis/rest/services','https://services6.arcgis.com/RBtoEUQ2lmN0K3GY/arcgis/rest/services','https://map11.incog.org/arcgis11wa/rest/services','https://gis.okc.gov/arcgis/rest/services','https://maps.cityoftulsa.org/arcgis/rest/services','https://gis.cityoftulsa.org/arcgis/rest/services','https://maps.normanok.gov/arcgis/rest/services','https://gis.lawtonok.gov/arcgis/rest/services','https://gis.acogok.org/arcgis/rest/services'):
    d=ok(h); L=[x['name'] for x in d.get('services',[])]; print('SRV',h,d.get('folders'),len(L),[x for x in L if re.search('truck|bridge|clear|freight|weigh|rest|port|park|restrict|post|route|load|height',x,re.I)][:80])
    for f in d.get('folders') or []:
        e=ok(h+'/'+f); L=[x['name'] for x in e.get('services',[])]; k=[x for x in L if re.search('truck|bridge|clear|freight|weigh|rest_|restarea|port|restrict|post|load|height|transp',x,re.I)]
        if k: print('  ',f,k)
