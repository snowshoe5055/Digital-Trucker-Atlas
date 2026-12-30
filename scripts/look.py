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
def pages(u,where,out='*',n=1000,geom='true',prec=6):
    got=[]; o=0
    while 1:
        r=J(u+'/query?'+urllib.parse.urlencode({'where':where,'outFields':out,'outSR':4326,'f':'geojson','resultOffset':o,'resultRecordCount':n,'orderByFields':'OBJECTID','geometryPrecision':prec,'returnGeometry':geom})); f=r.get('features',[]); got+=f; o+=len(f)
        if not f or not (r.get('exceededTransferLimit') or (r.get('properties')or{}).get('exceededTransferLimit') or len(f)==n): return got
for nm,q in (('longview','https://gis3.mylongview.com/map/rest/services/LV_Public/TruckRoutes_Public/MapServer'),('longviewB','https://cloud.longviewtexas.gov/arcgis/rest/services/WebMaps/WebMapServices/MapServer'),('pasadena','https://services7.arcgis.com/Ah2brHjl6hrJODma/arcgis/rest/services/a_Truck_Route/FeatureServer'),('texascity','https://services2.arcgis.com/82iS1Pc7dgs3LFZv/arcgis/rest/services/Texas_City_Truck_Routes/FeatureServer')):
    m=ok(q); print('SVC',nm,[(l['id'],l['name']) for l in m.get('layers',[])][:40],(m.get('description') or m.get('serviceDescription') or '')[:300])
    for l in m.get('layers',[]):
        if nm=='longviewB' and l['id']!=31: continue
        qq=q+'/%d'%l['id']; mm=ok(qq)
        if mm.get('geometryType')!='esriGeometryPolyline': continue
        g=J(qq+'/query?'+urllib.parse.urlencode({'where':'1=1','outFields':'*','outSR':4326,'f':'geojson','geometryPrecision':5})).get('features',[])
        print('CITY',nm,l['id'],l['name'],len(g),[f['properties'] for f in g[:3]],mm.get('editingInfo')); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/%s_%d.geojson'%(nm,l['id']),'w'))
u=T+'/TxDOT_Roadway_Inventory_2019/FeatureServer/0'; print('RI19',ok(u).get('description','')[:600])
