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
T='https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services'
import collections
def ok(u): return J(u+'?f=json')
def grab(name,url,where='1=1',keep=None,page=2000):
    out=[]
    m=ok(url); page=min(page,m.get('maxRecordCount') or 1000)
    print('\nMETA',name,m.get('name'),m.get('geometryType'),page,[f['name'] for f in m.get('fields') or []],re.sub('<[^>]+>',' ',m.get('description') or '')[:500],m.get('copyrightText'))
    while True:
        d=J(url+'/query?'+urllib.parse.urlencode({'where':where,'outFields':'*','outSR':4326,'f':'geojson','geometryPrecision':5,'resultOffset':len(out),'resultRecordCount':page}))
        f=d.get('features',[]);out+=f
        if len(f)<page and not (d.get('properties') or {}).get('exceededTransferLimit') or not f: break
    if keep:
        for f in out: f['properties']={k:f['properties'].get(k) for k in keep}
    print('##',name,len(out),json.dumps(out[0]['properties'])[:1800] if out else '')
    json.dump({'type':'FeatureCollection','features':out},open('data/raw/tx/%s.geojson'%name,'w'),separators=(',',':'))
    return out
def pages(u,where,out='*',n=1000,geom='true',prec=6):
    got=[]; o=0
    while 1:
        r=J(u+'/query?'+urllib.parse.urlencode({'where':where,'outFields':out,'outSR':4326,'f':'geojson','resultOffset':o,'resultRecordCount':n,'orderByFields':'OBJECTID','geometryPrecision':prec,'returnGeometry':geom})); f=r.get('features',[]); got+=f; o+=len(f)
        if not f or not (r.get('exceededTransferLimit') or (r.get('properties')or{}).get('exceededTransferLimit') or len(f)==n): return got
N=[x['name'] for x in J(T+'?f=json').get('services',[])]; C=[x for x in N if re.search('marker|milepost|mile_point|reference',x,re.I)]; print('MK',C)
for x in C:
    m=ok(T+'/'+x+'/FeatureServer')
    for l in m.get('layers',[]):
        q=ok(T+'/%s/FeatureServer/%d'%(x,l['id'])); F=[f['name'] for f in q.get('fields',[])]; g=J(T+'/%s/FeatureServer/%d/query?'%(x,l['id'])+urllib.parse.urlencode({'where':'1=1','outFields':'*','resultRecordCount':2,'f':'json','returnGeometry':'false'})); print('MKL',x,l['id'],l['name'],q.get('geometryType'),[f['attributes'] for f in g.get('features',[])])
P=T+'/TxDOT_Reference_Markers/FeatureServer/0'
g=[]
q=ok(P); fs=[f['name'] for f in q.get('fields',[])]; print('RM',fs)
if fs:
    rn=[f for f in fs if re.search('RTE_NM|RTE_ID|HWY',f)][0]; o=0
    while 1:
        f=J(P+'/query?'+urllib.parse.urlencode({'where':rn+" LIKE 'IH%' OR "+rn+" LIKE 'US0287%' OR "+rn+" LIKE 'US0281%' OR "+rn+" LIKE 'US0077%' OR "+rn+" LIKE 'US0059%'",'outFields':'*','outSR':4326,'f':'geojson','geometryPrecision':5,'resultOffset':o,'resultRecordCount':1000})).get('features',[]); g+=f; o+=len(f)
        if len(f)<1000: break
print('RMN',len(g),g[:2]); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/marks.geojson','w'))
