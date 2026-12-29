import json, urllib.request, urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=90) as r: return json.load(r)
    except Exception as e: return {'error':str(e)}
def show(t,x,n=2500): print('##',t,json.dumps(x)[:n],flush=True)

W='https://data.wsdot.wa.gov/arcgis/rest/services/'
def q(u,where='1=1',**p):
    p.setdefault('outFields','*'); d=get(u+'/query',where=where,outSR=4326,**p); return d.get('features') or d
def tidy(x): return {k:(v.strip() if isinstance(v,str) else v) for k,v in x.items() if v not in(None,'',' ',0)}
P='https://services.arcgis.com/IYrj3otxNjPsrTRD/arcgis/rest/services/'
for n in('WA_TruckParkingLocations_2024','HighwayRedundancy_gdb'):
    d=get(P+n+'/FeatureServer')
    for l in d.get('layers',[])+d.get('tables',[]):
        u=P+n+'/FeatureServer/%d'%l['id']; m=get(u); show(n+' '+l['name'],{'f':[f['name'] for f in m.get('fields',[])],'g':m.get('geometryType'),'n':get(u+'/query',where='1=1',returnCountOnly='true').get('count'),'c':m.get('copyrightText')},1500)
        f=q(u,resultRecordCount=3); show('eg',[tidy(x['attributes']) for x in f] if isinstance(f,list) else f,2500)
u=P+'HighwayRedundancy_gdb/FeatureServer'
u='https://services6.arcgis.com/GWxg6t7KXELn1thE/arcgis/rest/services/Weigh_Stations/FeatureServer/0'; f=q(u); show('psrc weigh',[(tidy(x['attributes']),x.get('geometry')) for x in f] if isinstance(f,list) else f,4000)
S='https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/'
for n in('SDOT_Street_Signs','Bridges_(Active)','Seattle_Transportation_Plan_Freight_Network'):
    d=get(S+n+'/FeatureServer')
    for l in d.get('layers',[])[:3]:
        u=S+n+'/FeatureServer/%d'%l['id']; m=get(u); show(n+' '+l['name'],{'f':[f['name'] for f in m.get('fields',[])],'n':get(u+'/query',where='1=1',returnCountOnly='true').get('count')},2500)
        f=q(u,resultRecordCount=2); show('eg',[tidy(x['attributes']) for x in f] if isinstance(f,list) else f,3000)
        flds=[f['name'] for f in m.get('fields',[])]
        for fld in flds:
            if fld.upper() in('TEXT','SIGNTEXT','DESCRIPTION','CUSTOMTEXT','UNITDESC','SIGNTYPE','CATEGORY','STANDARD_TEXT','CUSTOM_TEXT','STANDARDTEXT') and 'Sign' in n:
                for w in("LIKE '%TRUCK%'","LIKE '%CLEARANCE%'","LIKE '%TON%'","LIKE '%GVW%'"):
                    r=get(u+'/query',where='UPPER(%s) %s'%(fld,w),groupByFieldsForStatistics=fld,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':flds[0],'outStatisticFieldName':'n'}])); show(fld+w,[tuple(x['attributes'].values()) for x in r.get('features',[])][:60] or r,3500)
b=W+'Shared/BridgeData/MapServer/2'
m=get(b)
for f in m.get('fields',[]):
    if f['name'] in('LoadPostingStatus','MainListingCode','OnUnderCode','RouteServiceType','RailroadServiceType'): show(f['name'],f,2500)
print('DESC',str(m.get('description'))[:4000])
for st in('C','PP','PR','N','PM','PA','PD','TR','TO','TP','SO','SP'):
    f=q(b,"LoadPostingStatus='%s'"%st,outFields='StructureId,StructureName,StructureLocation,CityName,CrossingDescription,FeatureName,Latitude,Longitude',resultRecordCount=4,returnGeometry='false'); show('status '+st,[tuple(tidy(x['attributes']).values()) for x in f] if isinstance(f,list) else f,900)
f=q(b,"MinVertClrncUnderBridge>0 AND MinVertClrncUnderBridge<1400",outFields='StructureId,StructureName,StructureLocation,CityName,Owner,OnUnderCode,CrossingDescription,FeatureName,FeatureType,RouteNumber,MinVertClrncUnderBridge,HwyMinVertClrnc,RailroadMinVertClrnc,RouteServiceType,SNBIReportFlag,Latitude,Longitude',returnGeometry='false',resultRecordCount=70); [print('U',json.dumps(tidy(x['attributes']))) for x in f]
A='https://www.arcgis.com/sharing/rest/search'
for s in('owner:*spokane* truck','"designated truck routes" washington','truck routes owner:COSGIS','truck route vancouver wa clark county','truck routes everett snohomish','truck routes yakima','truck routes tri-cities kennewick pasco','truck routes bellingham','truck routes renton','truck routes auburn wa','city of tacoma truck restricted','port of tacoma heavy haul','weight restricted roads county washington bridge posted'):
    d=get(A,q='(%s) AND (type:"Feature Service" OR type:"Map Service")'%s,num=10,bbox='-124.9,45.5,-116.9,49.05'); print('SEARCH',s); [print('   ',x['title'],'|',x['owner'],'|',x.get('url'),'|',str(x.get('licenseInfo'))[:90].replace('\n',' ')) for x in d.get('results',[])]
