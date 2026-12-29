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
b=G+'/Operations/ITD_Bridge_PT/MapServer/0'; m=get(b); fs=[f['name'] for f in m['fields']]; print('FIELDS',fs[48:])
x=get(b+'/query',where='1=1',outFields='*',resultRecordCount=1,returnGeometry='false')['features'][0]['attributes']; print('EG',json.dumps({k:x.get(k) for k in fs[48:]}))
import re
def cnt(u,f,w='1=1'):
    r=get(u+'/query',where=w,groupByFieldsForStatistics=f,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]));print('CNT',f,[tuple(y['attributes'].values()) for y in r.get('features',[])][:70] or str(r)[:200],flush=True)
for f in fs[48:]:
    if re.search('actual|status|SingleLane|RouteColor|TruckNetworkCode|VertReferenceUnderCodeDesc',f,re.I): cnt(b,f)
P=G+'/GDWarehouse/PlanningFreightRail/MapServer/'
for l,f in((1,'RouteCode'),(1,'RoadType'),(2,'ExtraLengthComboCode'),(5,'CodeColor'),(5,'RouteWeightCapacityCode')):
    cnt(P+str(l),f); print('   dom',[ (q['name'],(q.get('domain') or {}).get('codedValues')) for q in get(P+str(l)).get('fields',[]) if q['name']==f]); 
for l in(1,2,5): print('DESC',l,(get(P+str(l)).get('description') or '')[:1500]); print('REND',json.dumps((get(P+str(l)).get('drawingInfo') or {}).get('renderer',{}).get('uniqueValueInfos') and [(u['value'],u['label']) for u in get(P+str(l))['drawingInfo']['renderer']['uniqueValueInfos']]))

f='BRKEY,StructureName,Features,Location,CommonRoadName,Milepost,BridgeOwnership,CountyName,VerticalClearanceFeet,VerticalClearanceOverFeet,VertReferenceUnderCodeDesc,VerticalClearanceUnderFeet,ServiceTypeUnderDesc,VertClearanceActualPosting,VertClearanceRecommendedPosting'
for w in("VertClearanceActualPosting>0","VerticalClearanceUnderFeet>0 AND VerticalClearanceUnderFeet<14.5","VerticalClearanceOverFeet>0 AND VerticalClearanceOverFeet<14.5","VerticalClearanceFeet>0 AND VerticalClearanceFeet<14.5"):
    print('W',w,get(b+'/query',where=w,returnCountOnly='true'))
    for y in (get(b+'/query',where=w,outFields=f,resultRecordCount=14,returnGeometry='false').get('features') or []): print('  ',json.dumps(tidy(y['attributes'])))
f='BRKEY,Features,Location,CommonRoadName,StructureStatusDesc,IdahoTruck3ActualFieldPosting,IdahoTruck3S2ActualFieldPosting,IdahoTruck33ActualFieldPosting,AxleWgtLimitActualPosting,IdahoTruck3S2RecommendedPosting,InspectionDate'
for y in (get(b+'/query',where="IdahoTruck3S2ActualFieldPosting IS NOT NULL",outFields=f,resultRecordCount=12,returnGeometry='false').get('features') or []): print('  P',json.dumps(tidy(y['attributes'])))
