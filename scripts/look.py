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
d=J(T+'?f=json'); N=[x['name'] for x in d.get('services',[])]; print('INV',[x for x in N if re.search('invent|rhino|roadway|pavement|RDBD|control',x,re.I)])
for s in ('BRIDGE_LRBM','TXDOT_BRIDGES_LRBM','TxDOT_Vertical_Clearances','TxDOT_Bridges','TxDOT_Bridges_SNBI'):
    m=ok(T+'/'+s+'/FeatureServer/0'); print('DATE',s,m.get('editingInfo'),[(f['name'],f.get('alias')) for f in m.get('fields',[]) if re.search('clr|vert|post|BRKEY|NBR|rstr',f['name'],re.I)][:60])
for s in [x for x in N if re.search('roadway_invent|rhino',x,re.I)]:
    m=ok(T+'/'+s+'/FeatureServer'); print('RINV',s,[(l['id'],l['name']) for l in m.get('layers',[])])
    for l in m.get('layers',[])[:2]:
        u=T+'/'+s+'/FeatureServer/%d'%l['id']; q=ok(u); fs=[f['name'] for f in q.get('fields',[])]; print(l['id'],q.get('editingInfo'),fs)
        for c in ('LOAD_GROSS','LOAD_AXLE','LOAD_TAND'):
            if c in fs: print(c,json.dumps(J(u+'/query?'+urllib.parse.urlencode({'where':c+'>0','groupByFieldsForStatistics':c,'outStatistics':json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]),'f':'json'})).get('features'))[:1500])
K=sorted(set(json.load(open('data/raw/tx/keys.json'))))
for svc in ('TxDOT_Bridges','TxDOT_Bridges_SNBI'):
    m=ok(T+'/'+svc+'/FeatureServer/0'); fs=[f['name'] for f in m.get('fields',[])]
    for kf in [f for f in fs if re.search('BRKEY|STRUCTURE_N|ID01|BRDG_NBR|STRC_NBR|STRUC_NBR',f,re.I)]:
        got=[]
        for a in range(0,len(K),40):
            got+=J(T+'/'+svc+'/FeatureServer/0/query?'+urllib.parse.urlencode({'where':kf+" IN ('"+"','".join(K[a:a+40])+"')",'outFields':'*','outSR':4326,'f':'geojson'})).get('features',[])
        print('MATCH',svc,kf,len(got),json.dumps(got[0]['properties'])[:4000] if got else '')
        if got: json.dump({'type':'FeatureCollection','features':got},open('data/raw/tx/%s_low.geojson'%svc,'w')); break
