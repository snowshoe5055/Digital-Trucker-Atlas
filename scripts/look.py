import json,os,re,urllib.request,urllib.parse,time
os.makedirs('data/raw/tx',exist_ok=True)
def get(u,t=120,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(3)
    print('FAIL',u[:160],err); return b''
def J(u):
    try: return json.loads(get(u) or '{}')
    except Exception: print('BAD',u[:120]); return {}
T='https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services'
import collections
def ok(u): return J(u+'?f=json')
def grab(name,url,where='1=1',keep=None,page=2000):
    out=[]
    m=ok(url); page=min(page,m.get('maxRecordCount') or 1000)
    print('\nMETA',name,m.get('name'),m.get('geometryType'),page,[f['name'] for f in m.get('fields') or []],re.sub('<[^>]+>',' ',m.get('description') or '')[:500],m.get('copyrightText'))
    while True:
        d=J(url+'/query?'+urllib.parse.urlencode({'where':where,'outFields':'*','outSR':4326,'f':'geojson','geometryPrecision':5,'resultOffset':len(out),'resultRecordCount':page}))
        f=d.get('features',[]);out+=f
        if len(f)<page and not (d.get('properties') or {}).get('exceededTransferLimit') or not f: break
    if keep:
        for f in out: f['properties']={k:f['properties'].get(k) for k in keep}
    print('##',name,len(out),json.dumps(out[0]['properties'])[:1800] if out else '')
    json.dump({'type':'FeatureCollection','features':out},open('data/raw/tx/%s.geojson'%name,'w'),separators=(',',':'))
    return out
d=J(T+'?f=json'); N=[x['name'] for x in d.get('services',[])]; print('LZ',[x for x in N if re.search('load|zone|restrict|weight|lrbm|clear|truck|freight|ramp|weigh|scale|enforce|tunnel',x,re.I)])
u=T+'/TxDOT_Bridges_SNBI/FeatureServer/0'
def pages(u,where,out='*',n=1000,geom='true',prec=6):
    got=[]; o=0
    while 1:
        r=J(u+'/query?'+urllib.parse.urlencode({'where':where,'outFields':out,'outSR':4326,'f':'geojson','resultOffset':o,'resultRecordCount':n,'orderByFields':'OBJECTID','geometryPrecision':prec,'returnGeometry':geom})); f=r.get('features',[]); got+=f; o+=len(f)
        if not f or not (r.get('exceededTransferLimit') or (r.get('properties')or{}).get('exceededTransferLimit') or len(f)==n): return got
for w in ('MIN_VERT_CLRNC>0 AND MIN_VERT_CLRNC<14.6','H13_HWY_MIN_VERT_CLRNC>0 AND H13_HWY_MIN_VERT_CLRNC<14.6'):
    try:
        g=pages(u,w); print('LOW',w,len(g)); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/snbi_%s.geojson'%w[:3],'w'))
    except Exception as e: print('FAILLOW',w,e)
u=T+'/TxDOT_Roadway_Inventory_2019/FeatureServer/0'
g=pages(u,'LOAD_GROSS>0 OR LOAD_AXLE>0 OR LOAD_TAND>0','OBJECTID,RIA_RTE_ID,FRM_DFO,TO_DFO,HWY,LOAD_GROSS,LOAD_AXLE,LOAD_TAND,CO,RDBD_ID',1000,'true',5); print('LOADS',len(g)); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/loads19.geojson','w'))
for s in ('TruckRoutesStreets','TruckRoutesFrwys'):
    m=ok('https://services2.arcgis.com/rwnOSbfKSwyTBcwN/arcgis/rest/services/'+s+'/FeatureServer'); print('DAL',s,[(l['id'],l['name']) for l in m.get('layers',[])])
    for l in m.get('layers',[]):
        q='https://services2.arcgis.com/rwnOSbfKSwyTBcwN/arcgis/rest/services/%s/FeatureServer/%d'%(s,l['id']); g=pages(q,'1=1'); print(l['name'],len(g),g[0]['properties'] if g else '',ok(q).get('editingInfo')); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/%s_%d.geojson'%(s,l['id']),'w'))
for nm,q in (('odessa','https://services6.arcgis.com/96XBo0KviQ3nV6zg/arcgis/rest/services/Truck_Routes_(public_view)/FeatureServer'),('laporte','https://services3.arcgis.com/K8W2oZWmBOVHwjhP/arcgis/rest/services/REGULAR_TRUCK_ROUTE_Web_AppBuilder_Single_Services/FeatureServer'),('laporteH','https://services3.arcgis.com/K8W2oZWmBOVHwjhP/arcgis/rest/services/HIGH_FREQUENCY_TRUCK_ROUTE_Web_AppBuilder_Single_Services/FeatureServer'),('laporteZ','https://services3.arcgis.com/K8W2oZWmBOVHwjhP/arcgis/rest/services/HAZARDOUS_CARGO_TRUCK_ROUTE_Web_AppBuilder_Single_Services/FeatureServer')):
    m=ok(q); 
    for l in m.get('layers',[]):
        qq=q+'/%d'%l['id']; mm=ok(qq); g=pages(qq,'1=1') if mm.get('geometryType') else []; xs=[c for f in g[:1] if f['geometry'] for c in [json.dumps(f['geometry']['coordinates'])[:60]]]; print('CITY',nm,l['id'],l['name'],mm.get('geometryType'),len(g),g[0]['properties'] if g else '',xs,mm.get('editingInfo')); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/%s_%d.geojson'%(nm,l['id']),'w'))
def find(q,own=''):
    r=ok('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' AND (type:"Feature Service" OR type:"Map Service")','num':12,'f':'json'}))
    for x in r.get('results',[]): print('Q',q,'|',x['title'],'|',x['owner'],'|',x.get('url'))
for c in ('Austin','Houston','San Antonio','El Paso','Laredo','Corpus Christi','Lubbock','Amarillo','Waco','Killeen','Midland','Beaumont','Brownsville','McAllen','Tyler','Abilene','Wichita Falls','Pasadena','Arlington','College Station','Round Rock','Georgetown','New Braunfels','Temple','Conroe','Baytown','Longview'):
    find('"truck route" AND '+c)
find('title:"truck routes" AND texas'); find('hazmat route AND texas'); find('load zoned roads texas'); find('title:"load zone" AND txdot'); find('DPS weigh station texas')
