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
u=Q+'UtahRoads/FeatureServer/0';m=get(u);print('F',m.get('error'),m.get('copyrightText'),[f['name'] for f in m.get('fields',[])])
x=get(u+'/query',where="FULLNAME IN ('900 S','600 N','N TEMPLE ST','STATE ST','700 E','400 W','MAIN ST','BECK ST','REDWOOD RD','2100 S','PARLEYS WAY','1300 E') AND (MUNI_L='SALT LAKE CITY' OR MUNI_R='SALT LAKE CITY')",groupByFieldsForStatistics='FULLNAME,DOT_RTNAME',outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]))
print([list(y['attributes'].values()) for y in x.get('features',[])] or x)
print([ (y['attributes']) for y in get(u+'/query',where="MUNI_L LIKE '%alt Lake City%'",outFields='*',resultRecordCount=2,returnGeometry='false').get('features',[])])
for n in('PortsOfEntry','TruckParkingSupply','Truck_Parking_Supply'):
  d=get(Q+n+'/FeatureServer');print(n,d.get('error'),[(l['id'],l['name']) for l in d.get('layers',[])])
x=get(P+'Signs/FeatureServer/0/query',where="UPPER(LEGEND) LIKE '%PORT OF ENTRY%' OR UPPER(LEGEND) LIKE '%MUST SCALE%' OR UPPER(LEGEND) LIKE '%WEIGH STATION%'",outFields='ROUTE,UDOT_BMP,TRAVEL_DIR,LEGEND,BEG_LAT,BEG_LONG',returnGeometry='false').get('features',[])
for y in x: print('W',list(y['attributes'].values()))
