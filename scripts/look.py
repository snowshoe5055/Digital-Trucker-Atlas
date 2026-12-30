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
f=grab('clear',T+'/TxDOT_Vertical_Clearances/FeatureServer/0'); print(collections.Counter(x['properties']['STATUS'] for x in f)); 
low=[x for x in f if re.search('below|less|under|1[0-4]',(x['properties']['STATUS'] or ''),re.I)]; json.dump({'type':'FeatureCollection','features':low},open('data/raw/tx/clear.geojson','w'),separators=(',',':'))
grab('rest',T+'/TxDOT_Safety_Rest_Areas/FeatureServer/0'); grab('park',T+'/Truck_Parking_Inventory/FeatureServer/0')
for s in ('BRIDGE_LRBM','TXDOT_BRIDGES_LRBM'):
    d=ok(T+'/'+s+'/FeatureServer'); print('SVC',s,[(l['id'],l['name']) for l in d.get('layers',[])])
    for l in d.get('layers',[]): grab(s[:6]+'_%d'%l['id'],T+'/'+s+'/FeatureServer/%d'%l['id'])
for b in ('https://maps.dot.state.tx.us/ArcGIS/rest/services','https://maps.dot.state.tx.us/arcgis/rest/services','https://maps.txdot.gov/arcgis/rest/services'):
    d=J(b+'?f=json'); print('OLD',b,d.get('folders'),[x['name'] for x in d.get('services',[])][:100])
    for s in ('LoadZone','LRBM'):
        e=J(b+'/'+s+'/MapServer?f=json'); print(s,[(l['id'],l['name']) for l in e.get('layers',[])+e.get('tables',[])])
        for l in e.get('layers',[]): 
            if not l.get('subLayerIds'): grab(s+'_%d'%l['id'],b+'/'+s+'/MapServer/%d'%l['id'])
D='https://services2.arcgis.com/rwnOSbfKSwyTBcwN/arcgis/rest/services/'
grab('dal_st',D+'TruckRoutesStreets/FeatureServer/0'); grab('dal_fw',D+'TruckRoutesFrwys/FeatureServer/0')
grab('ftw','https://mapitwest.fortworthtexas.gov/ags/rest/services/FWGISData/FW_GIS_DATA/MapServer/49'); 
d=ok('https://geospatial.nctcog.org/map/rest/services/Transportation/DFWMaps_Freight/MapServer'); print('NCT',[(l['id'],l['name']) for l in d.get('layers',[])]); grab('dfwlane','https://geospatial.nctcog.org/map/rest/services/Transportation/DFWMaps_Freight/MapServer/5')
for l in d.get('layers',[]):
    if re.search('truck|route|restrict',l['name'],re.I) and l['id']!=5: grab('nct_%d'%l['id'],'https://geospatial.nctcog.org/map/rest/services/Transportation/DFWMaps_Freight/MapServer/%d'%l['id'])
for b in ('https://maps.austintexas.gov/arcgis/rest/services','https://services.sanantonio.gov/arcgis/rest/services','https://gis.sanantonio.gov/arcgis/rest/services','https://mycity2.houstontx.gov/pubgis02/rest/services','https://gis.elpasotexas.gov/arcgis/rest/services','https://geogimstest.houstontx.gov/arcgis/rest/services','https://gis.cctexas.com/arcgis/rest/services','https://gis.ci.lubbock.tx.us/arcgis/rest/services','https://gis.arlingtontx.gov/agsext2/rest/services','https://gis.h-gac.com/arcgis/rest/services','https://gis.cityoflaredo.com/arcgis/rest/services','https://gis.amarillo.gov/arcgis/rest/services'):
    d=J(b+'?f=json'); print('\nCITY',b,(d.get('folders') or [])[:60])
    for f in ['']+(d.get('folders') or [])[:40]:
        e=d if not f else J(b+'/'+f+'?f=json')
        for x in e.get('services',[]):
            if re.search('trans|street|traffic|truck|freight|road|bridge|mobil',x['name'],re.I) and x['type'] in('MapServer','FeatureServer'):
                l=J(b+'/'+x['name']+'/'+x['type']+'?f=json'); h=[(y['id'],y['name']) for y in l.get('layers',[]) if re.search('truck|freight|haul|clearance|weight|load',y['name'],re.I)]
                if h: print('  ',x['name'],h)
seen=set()
for q in ('truck route San Antonio','truck route Austin','truck route El Paso','truck route Houston','truck route Laredo','truck route Lubbock','truck route Corpus Christi','truck route Arlington TX','truck route Garland','truck route Mesquite TX','truck route Grand Prairie','truck route Irving','truck route Plano','truck route McKinney','truck route Frisco','truck route Denton','truck route Amarillo','truck route Waco','truck route Abilene','truck route Midland','truck route Odessa','truck route Tyler','truck route Round Rock','truck route New Braunfels','truck route College Station','truck route Pasadena TX','truck route Brownsville','truck routes'):
    for r in J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'num':25,'f':'json','bbox':'-107,25.8,-93.4,36.6'})).get('results',[]):
        if r['id'] not in seen and re.search('truck',r['title'],re.I) and re.search('rout|restrict',r['title'],re.I): seen.add(r['id']); print('Q',q[12:],'|',r['title'],'|',r['type'],'|',r['owner'],'|',r.get('url'),r['id'])
print(__import__('subprocess').run('du -a data/raw/tx',shell=True,capture_output=True,text=True).stdout)
