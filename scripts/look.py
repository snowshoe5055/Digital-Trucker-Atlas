import json, urllib.request, urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=90) as r: return json.load(r)
    except Exception as e: return {'error':str(e)}
def show(t,x,n=2500): print('##',t,json.dumps(x)[:n],flush=True)
W='https://data.wsdot.wa.gov/arcgis/rest/services/'
for s in('MapServer','FeatureServer'):
    r=W+'TravelInformation/TravelInfoTruckRestrictions/'+s
    show(s,get(r),1200)
    for l in(0,1):
        d=get(r+'/%d'%l); show('%s %d'%(s,l),{'n':d.get('name'),'g':d.get('geometryType'),'f':[f['name'] for f in d.get('fields') or []],'e':d.get('error')},1500)
        show('rows',get(r+'/%d/query'%l,where='1=1',outFields='*',outSR=4326,resultRecordCount=3),3500); show('count',get(r+'/%d/query'%l,where='1=1',returnCountOnly='true'))
for v in('Scratch/Vertical_Clearance','Scratch/Vertical_Clearance_QA','Shared/VerticalClearance'):
    r=W+v+'/FeatureServer'; d=get(r); show(v,{k:d.get(k) for k in('layers','tables','error','copyrightText')},900)
    if d.get('layers'):
        for l in d['layers']+d.get('tables',[]):
            q=get(r+'/%d/query'%l['id'],where='1=1',outFields='*',outSR=4326,resultRecordCount=2,returnGeometry='true'); show(l['name'],q.get('features') or q,2200); show('count',get(r+'/%d/query'%l['id'],where='1=1',returnCountOnly='true'))
b=W+'Shared/BridgeData/MapServer/2/query'
def stat(field,where='1=1'):
    d=get(b,where=where,groupByFieldsForStatistics=field,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'ObjectID','outStatisticFieldName':'n'}])); return [tuple(f['attributes'].values()) for f in d.get('features',[])] or d
for f in('LoadPostingStatus','Owner','MainListingCode','OnUnderCode','RoutinePermitLoads'): show(f,stat(f))
print('COUNT',get(b,where='1=1',returnCountOnly='true'))
for w in('MinVertClrncUnderBridge>0 AND MinVertClrncUnderBridge<1500','MinVertClrncOverDeck>0 AND MinVertClrncOverDeck<1500','HwyMinVertClrnc>0 AND HwyMinVertClrnc<15',"LoadPostingStatus LIKE '%ost%'"):
    show(w,get(b,where=w,returnCountOnly='true')); show('eg',[{k:v for k,v in x['attributes'].items() if v not in(None,'',' ')} for x in get(b,where=w,outFields='*',resultRecordCount=2).get('features',[])],4500)
r=W+'Shared/FacilitiesData/MapServer/8/query'; show('rest',[x for x in get(r,where='1=1',outFields='*',outSR=4326,resultRecordCount=3).get('features',[])],2500)
S='https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/'
d=get(S+'Freight/FeatureServer'); show('seattle',d.get('layers'))
for l in d.get('layers',[]):
    show(l['name'],[x['attributes'] for x in get(S+'Freight/FeatureServer/%d/query'%l['id'],where='1=1',outFields='*',resultRecordCount=2).get('features',[])],1500)
d=get(S.rstrip('/')); show('seattle names',[x['name'] for x in d.get('services',[]) if any(k in x['name'].lower() for k in('bridge','clear','truck','freight','height','weight','restrict','sign'))],3000)
A='https://www.arcgis.com/sharing/rest/search'
for q in('truck route tacoma washington','truck routes spokane','truck route everett washington','truck route kent washington','truck route vancouver washington','truck routes bellevue','low clearance spokane viaduct','bridge clearance spokane','WSDOT truck parking','WSDOT rest areas','WSDOT weigh station','WSDOT chain up area','WSDOT vertical clearance','WSDOT load restricted bridges','WSDOT runaway truck ramp','WSDOT commercial vehicle restrictions','WSDOT seasonal weight restriction','53 foot trailer length restriction WSDOT'):
    d=get(A,q='(%s) AND (type:"Feature Service" OR type:"Map Service")'%q,num=12); print('SEARCH',q); [print('   ',x['title'],'|',x['owner'],'|',x.get('url'),'|',str(x.get('licenseInfo'))[:140]) for x in d.get('results',[])]
