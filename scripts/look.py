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
for q in('UDOT structures bridges','Utah bridges structures vertical clearance UDOT open data','UDOT posted bridge weight limit','Utah truck restrictions UDOT','UDOT chain up area','UDOT rest area','Salt Lake City trucks','Utah county bridges load posting','UDOT signs inventory 2023','UDOT view area rest stop','UDOT weigh in motion port of entry'):
    for own in('',' owner:UDOT_Admin'):
        d=get('https://www.arcgis.com/sharing/rest/search',q=q+own+' (type:"Feature Service" OR type:"Map Service")',num=10)
        print('SEARCH',q+own);[print('   ',r['title'],'|',r['owner'],'|',r.get('url')) for r in d.get('results',[])]
d=get('https://www.arcgis.com/sharing/rest/search',q='owner:UDOT_Admin',num=100);print('ADMIN',[(r['title'],r.get('url')) for r in d.get('results',[])])
all(P+'Trucks_Restricted_Signs/FeatureServer/0','ROUTE,TRAVEL_DIR,LEGEND,MILE_POST,MUTCD_DESC,COLL_DATE')
all(P+'Runaway_Truck_Ramps_2023/FeatureServer/0','Route_Name,Milepost,TRAVEL_DIRECTION,LEGEND,COLL_DATE')
all('https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/PortsOfEntry/FeatureServer/0','NAME,CITY,ADDRESS')
all(P+'TruckParkingSupply/FeatureServer/1','Route,Type,Name,Exit_Numbe,Milepost,Location,Spaces',"Type NOT LIKE '%Commercial%'")
all(P+'WinterChainsRequiredRoutes/FeatureServer/1','County,StateRd,Description,FMP,TMP,CHAINSIGN')
u=P+'Freight_Network_High_Clearance_Routes/FeatureServer/0';cnt(u,'Clearance_Level')
u='https://services6.arcgis.com/KaHXE9OkiB9e63uE/arcgis/rest/services/UDOT_Structures_Open_Data_Copy/FeatureServer/0'
all(u,'STRUCTURE_,STRUCT_NAM,ROADWAY_NA,OWNER_NAME,MIN_VERT_C,MIN_VERT_1,UNDER_ROAD,UNDER_ROUT,LATITUDE,LONGITUDE,INSPECTION','(MIN_VERT_1>0 AND MIN_VERT_1<14) OR (MIN_VERT_C>0 AND MIN_VERT_C<14)',80)
