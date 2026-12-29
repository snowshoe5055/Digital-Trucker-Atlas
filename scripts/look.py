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
q="MUTCD LIKE 'W12-2%' OR MUTCD LIKE 'W12-3%' OR MUTCD LIKE 'R12-%' OR MUTCD LIKE 'R5-2%' OR MUTCD LIKE 'R5-4%' OR UPPER(LEGEND) LIKE '%28000 GVW%'"
x=get(u+'/query',where=q,outFields='ROUTE,UDOT_BMP,TRAVEL_DIR,FACING_DIR,UTPOSITION,MUTCD,LEGEND,COMMENTS,BEG_LAT,BEG_LONG,COLL_DATE',returnGeometry='false',resultRecordCount=2000).get('features',[])
import time
for y in x:
    a=y['attributes'];t=re.sub(r'\s+',' ',a['LEGEND'] or '')
    if a['MUTCD'].upper().startswith('W12') and re.match(r'1[5-8]',t): continue
    print('Q',a['ROUTE'],a['UDOT_BMP'],a['TRAVEL_DIR'],a['FACING_DIR'],a['UTPOSITION'],a['MUTCD'],'|',t,'|',a['COMMENTS'],'|',a['BEG_LAT'],a['BEG_LONG'],time.strftime('%Y-%m',time.gmtime((a['COLL_DATE'] or 0)/1000)))
v='https://central.udot.utah.gov/central/rest/services/UDOT/UDOTBridgesOpenData/MapServer/0'
O='STRUCTURE_NUMBER,STRUCT_NAME,ROADWAY_NAME,LOCATION,FACILITY,OWNER_NAME,MIN_VERT_CLEARANCE_OVER,MIN_VERT_CLEARANCE_UNDER,UNDER_ROUTENUM,UNDER_ROADWAY_NAME,UNDER_MILEPOST,LATITUDE,LONGITUDE,INSPECTION_DATE'
r=get(v+'/query',where='(MIN_VERT_CLEARANCE_OVER>4 AND MIN_VERT_CLEARANCE_OVER<14.6) OR (MIN_VERT_CLEARANCE_UNDER>4 AND MIN_VERT_CLEARANCE_UNDER<14.6)',outFields=O,returnGeometry='false')
print(str(r)[:200] if not r.get('features') else len(r['features']))
for y in r.get('features',[]):
    a=y['attributes'];a['INSPECTION_DATE']=time.strftime('%Y-%m',time.gmtime((a['INSPECTION_DATE'] or 0)/1000));print('B',list(a.values()))
import subprocess,urllib.request
q=urllib.request.Request('https://connect.udot.utah.gov/wp-content/uploads/2026/04/Secondary-Highways-with-Additional-Restrictions-Sept-2025.pdf',headers={'User-Agent':'Mozilla/5.0'})
try:
    open('/tmp/a.pdf','wb').write(urllib.request.urlopen(q,timeout=60).read());print(subprocess.run('sudo apt-get install -y -qq poppler-utils >/dev/null 2>&1; pdftotext -layout /tmp/a.pdf -',shell=True,capture_output=True,text=True).stdout)
except Exception as e: print('PDF',e)
