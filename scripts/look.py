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
import concurrent.futures as cf
def layers(u):
    m=ok(u); out=[]
    for l in (m.get('layers') or []):
        if l.get('subLayerIds'): continue
        x=ok('%s/%s'%(u,l['id'])); c=J('%s/%s/query?where=1%%3D1&returnCountOnly=true&f=json'%(u,l['id']))
        out.append('L %s/%s | %s | %s | n=%s | %s'%(u.split('/rest/services/')[-1],l['id'],l['name'],(x.get('geometryType') or '')[12:],c.get('count'),','.join(f['name'] for f in (x.get('fields') or []))[:420]))
    return out
KEY=re.compile(r'truck|freight|bridg|clear|weight|post|port|rest|weigh|restrict|height|load|ramp|park|tunnel|overs|chain|haul|poe|sign|lane|haz|NHS|network',re.I)
todo=[]
O='https://services.arcgis.com/hOpd7wfnKm16p9D9/arcgis/rest/services'
s=[x['name'] for x in ok(O).get('services',[])]; print('ORG',len(s),' '.join(s))
todo+=['%s/%s/FeatureServer'%(O,n) for n in s if KEY.search(n)]
for G in ('https://gis.dot.nm.gov/epermit/rest/services','https://gis.dot.nm.gov/arcgis/rest/services','https://gis.dot.nm.gov/server/rest/services'):
    r=ok(G); print('SRV',G,[x['name'] for x in r.get('services',[])],r.get('folders'))
    for f in r.get('folders') or []:
        q=ok(G+'/'+f); print('  F',f,[x['name']+':'+x['type'] for x in q.get('services',[])])
        todo+=['%s/%s/%s'%(G,x['name'],x['type']) for x in q.get('services',[]) if KEY.search(x['name']) and x['type'] in('MapServer','FeatureServer')]
with cf.ThreadPoolExecutor(8) as e:
    for o in e.map(layers,todo[:90]):
        for l in o: print(l)
for q in ('New Mexico truck route','NMDOT truck restriction','Albuquerque truck route','Las Cruces truck route','Santa Fe truck route','Roswell truck route','Farmington truck route','Rio Rancho truck route','Hobbs truck route','Carlsbad New Mexico truck','New Mexico port of entry','New Mexico rest area','NMDOT vertical clearance','New Mexico posted bridge','NMDOT freight','Clovis New Mexico truck route'): find(q,12)
for u in ('https://www.dot.nm.gov/multimodal-planning-and-programs/ports-of-entry/','https://www.dot.nm.gov/travel-information/rest-areas/','https://www.dot.nm.gov/'):
    b=get(u); print('PAGE',u,len(b)); t=re.sub(r'\s+',' ',re.sub(r'<[^>]+>',' ',re.sub(r'(?s)<(script|style).*?</\1>','',b.decode('utf8','ignore'))));
    if 'ports' in u or 'rest-' in u: print(t[:7000])
    for h in sorted(set(re.findall(r'href="([^"]+)"',b.decode('utf8','ignore')))):
        if KEY.search(h): print('  H',h)
open('data/raw/nm/log.txt','w').write('done')
