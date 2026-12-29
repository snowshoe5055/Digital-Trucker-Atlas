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

Q='https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/'
for u in(Q+'PortsOfEntry/FeatureServer/0',Q+'TruckParkingSupply/FeatureServer/1'):
    m=get(u);print('F',u,m.get('copyrightText'),(m.get('description') or '')[:300],[f['name'] for f in m.get('fields',[])]);all(u)
print(get('https://www.arcgis.com/sharing/rest/search',q='owner:UDOT_Admin (rest area OR port of entry OR weigh)',num=30).get('results') and [(r['title'],r.get('url'),r['owner']) for r in get('https://www.arcgis.com/sharing/rest/search',q='Utah (rest area OR "port of entry" OR weigh station) type:"Feature Service"',num=60)['results']])
T='https://roads.udot.utah.gov/server/rest/services/Public/Mile_Point_Tenth_Measures_Open_Data/MapServer/0'
import collections
for r in('0009P','0128P','0148P','0039P','0224P','0190P','0210P','0261P','0014P','0092P','0143P','0153P','0031P','0012P'):
    x=get(T+'/query',where="RTwithDIR='%s'"%r,outFields='Measure,XCOORD,YCOORD',orderByFields='Measure',returnGeometry='false').get('features',[]);print('M',r,len(x),[list(y['attributes'].values()) for y in x[:1]+x[-1:]])
