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
G='https://gisp.itd.idaho.gov/server/rest/services'
svc(G+'/GDWarehouse/PlanningFreightRail/MapServer',[''])
svc(G+'/Operations/ITD_Bridge_PT/MapServer',[''])
svc(G+'/Operations/WinterOperationsLayers_2026/MapServer',['chain','truck','pass','turn'])
for n in('GDWarehouse/Planning','GDWarehouse/RoadNetwork_Other','GDWarehouse/LocalRoadInventory','GDWarehouse/IntelligentTransportationSystems','Reference/ITD_FacilityPoint'): svc(G+'/'+n+'/MapServer',['truck','freight','weight','restrict','clear','post','ramp','129'])
def all(u,f='*',w='1=1'):
    for x in get(u+'/query',where=w,outFields=f,outSR=4326,resultRecordCount=300).get('features',[]): print('  R',json.dumps(tidy(x['attributes'])),x.get('geometry') if not (x.get('geometry') or {}).get('paths') else 'line')
all(G+'/GDWarehouse/Assets/MapServer/4','Name,Location,Type'); all(G+'/GDWarehouse/Assets/MapServer/5','FacilityName,CommonRoadName')
all('https://services.arcgis.com/pA2nEVnB6tquxgOW/arcgis/rest/services/Trucks_Restricted_Signs/FeatureServer/0','ROUTE,TRAVEL_DIR,LEGEND,MILE_POST,MUTCD_DESC,COLL_DATE')
