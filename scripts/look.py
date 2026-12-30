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
NBI='https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query'
g=[]; o=0
while 1:
    r=J(NBI+'?'+urllib.parse.urlencode({'where':"STATE_CODE_001='48' AND ((VERT_CLR_UND_REF_054A = 'H' AND VERT_CLR_UND_054B > 0 AND VERT_CLR_UND_054B < 4.572) OR (VERT_CLR_OVER_MT_053 > 0 AND VERT_CLR_OVER_MT_053 < 4.572))",'outFields':'OBJECTID,STRUCTURE_NUMBER_008,VERT_CLR_UND_REF_054A,VERT_CLR_UND_054B,VERT_CLR_OVER_MT_053,FEATURES_DESC_006A,FACILITY_CARRIED_007,LOCATION_009,YEAR_BUILT_027','outSR':4326,'resultOffset':o,'resultRecordCount':1000,'f':'geojson'})); f=r.get('features',[]); g+=f; o+=len(f)
    if len(f)<1000: break
print('NBI',len(g),g[0]['properties'] if g else r); json.dump({'type':'FeatureCollection','features':g},open('data/raw/tx/nbi.geojson','w'))
def find(q):
    r=J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' AND (type:"Feature Service" OR type:"Map Service")','num':12})+'&f=json&z=1')
    for x in r.get('results',[]): print('Q',q[:40],'|',x['title'],'|',x['owner'],'|',x.get('url'))
for c in ('Austin','Houston','San Antonio','El Paso','Laredo','Corpus Christi','Lubbock','Amarillo','Waco','Killeen','Midland','Beaumont','Brownsville','McAllen','Tyler','Abilene','Wichita Falls','Pasadena','Arlington','College Station','Round Rock','Georgetown','New Braunfels','Temple','Conroe','Baytown','Longview'):
    find('"truck route" AND '+c)
find('title:"hazardous materials routes" AND owner:TPP_GIS'); find('title:"truck routes" AND texas'); find('hazmat route AND texas'); find('load zoned roads texas'); find('title:"load zone" AND txdot'); find('DPS weigh station texas')
