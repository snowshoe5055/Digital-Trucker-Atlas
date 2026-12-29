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

u=P+'Signs/FeatureServer/0'
q="MUTCD LIKE 'W12-%' OR MUTCD LIKE 'R12-%' OR MUTCD LIKE 'R5-2%' OR MUTCD LIKE 'R5-4%' OR MUTCD LIKE 'W12%'"
r=get(u+'/query',where=q,groupByFieldsForStatistics='MUTCD,MUTCD_DESC,LEGEND',outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]))
for y in r.get('features',[]) or [{'attributes':r}]: print('S',list(y['attributes'].values()))
q2=("UPPER(LEGEND) LIKE '%PROHIBITED%' OR UPPER(LEGEND) LIKE '%NO TRUCK%' OR UPPER(LEGEND) LIKE '%NOT RECOMMENDED%' OR UPPER(LEGEND) LIKE '%WEIGHT%LIMIT%' OR UPPER(LEGEND) LIKE '%CLOSED TO%' OR UPPER(LEGEND) LIKE '%NO SEMI%'"
 " OR UPPER(LEGEND) LIKE '%GVW%' OR UPPER(LEGEND) LIKE '%FT LONG%' OR UPPER(LEGEND) LIKE '%NO THRU%' OR UPPER(LEGEND) LIKE '%NO THROUGH%'")
x=get(u+'/query',where=q2,outFields='ROUTE,UDOT_BMP,TRAVEL_DIR,MUTCD,LEGEND,BEG_LAT,BEG_LONG,COLL_DATE',returnGeometry='false',resultRecordCount=2000).get('features',[])
for y in x:
    a=y['attributes'];t=re.sub(r'\s+',' ',a['LEGEND'])
    if re.search('LEFT LANE|LEFT 2|SPEED|MUST STOP|MUST ENTER|PEDEST|BICYC|NO TRUCK PARK|SNOW|^50|^END|DOG|HUNT|FIREWORK|ALCOHOL|LITTER',t,re.I): continue
    print('Q',a['ROUTE'],a['UDOT_BMP'],a['TRAVEL_DIR'],a['MUTCD'],'|',t,'|',a['BEG_LAT'],a['BEG_LONG'])
R='https://roads.udot.utah.gov/server/rest/services/Public/'
svc(R+'Mile_Point_Tenth_Measures_Open_Data/MapServer');svc(R+'UDOT_Routes/MapServer')
