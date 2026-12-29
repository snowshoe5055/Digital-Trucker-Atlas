import re
import json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}
def tidy(x): return {k:(v[:90] if isinstance(v,str) else v) for k,v in x.items() if v not in(None,'',' ',0)}
def svc(u,want=None):
    d=get(u); ls=d.get('layers',[])+d.get('tables',[]); print('##',u,d.get('error') or '',[(l['id'],l['name']) for l in ls][:60],(d.get('copyrightText') or '')[:200],flush=True)
    for l in ls:
        if want is not None and not any(w in l['name'].lower() for w in want): continue
        if l.get('subLayerIds'): continue
        v=u+'/%d'%l['id']; m=get(v); n=get(v+'/query',where='1=1',returnCountOnly='true').get('count')
        print('  LAYER',l['id'],l['name'],m.get('geometryType'),n,[f['name'] for f in m.get('fields') or []][:60])
        f=get(v+'/query',where='1=1',outFields='*',resultRecordCount=2,returnGeometry='false').get('features') or []
        for x in f: print('     eg',json.dumps(tidy(x['attributes']))[:900],flush=True)
def all(u,f='*',w='1=1',n=300):
    r=get(u+'/query',where=w,outFields=f,outSR=4326,resultRecordCount=n)
    if 'features' not in r: print('  ERR',str(r)[:200])
    for x in r.get('features',[]): print('  R',json.dumps(tidy(x['attributes'])),x.get('geometry') if not (x.get('geometry') or {}).get('paths') else 'line')
def cnt(u,f,w='1=1'):
    r=get(u+'/query',where=w,groupByFieldsForStatistics=f,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]));print('CNT',f,[tuple(y['attributes'].values()) for y in r.get('features',[])][:80] or str(r)[:200],flush=True)
P='https://services.arcgis.com/pA2nEVnB6tquxgOW/arcgis/rest/services/'

for n in('Signs','Sign_Faces'):
    svc(P+n+'/FeatureServer')
    l=(get(P+n+'/FeatureServer').get('layers') or [{'id':0}])[0]['id'];u=P+n+'/FeatureServer/%d'%l;m=get(u);fs=[f['name'] for f in m.get('fields',[])];print('F',fs,m.get('copyrightText'))
    x=get(u+'/query',where='1=1',outFields='*',resultRecordCount=2).get('features');print('EG',json.dumps([y['attributes'] for y in x or []])[:3000])
    L=[f for f in fs if re.search('LEGEND|TEXT|DESC|MUTCD',f,re.I)]
    for f in L:
        if re.search('MUTCD',f,re.I): cnt(u,f,"%s LIKE 'R12%%' OR %s LIKE 'W12%%' OR %s LIKE 'R5%%' OR %s LIKE 'W7%%'"%(f,f,f,f))
        for w in('TRUCK','WEIGHT','CLEARANCE','GVW','SEMI','COMMERCIAL VEH'): cnt(u,f,"UPPER(%s) LIKE '%%%s%%'"%(f,w))
u=P+'UDOT_Structures__Open_Data_/FeatureServer/0';svc(P+'UDOT_Structures__Open_Data_/FeatureServer')
for v in(u,'https://central.udot.utah.gov/central/rest/services/UDOT/UDOTBridgesOpenData/MapServer/0'):
    m=get(v);print('F',v,[f['name'] for f in m.get('fields',[])],(m.get('description') or '')[:400]);print('N',get(v+'/query',where='1=1',returnCountOnly='true'))
    x=get(v+'/query',where='1=1',outFields='*',resultRecordCount=2).get('features');print('EG',json.dumps(x)[:3500])
v='https://central.udot.utah.gov/central/rest/services/UDOT/UDOTBridgesPublicByShed/MapServer/0';m=get(v);print('F',[f['name'] for f in m.get('fields',[])])
