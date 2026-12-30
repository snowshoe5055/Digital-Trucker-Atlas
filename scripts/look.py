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
P=json.load(open('data/raw/tx/lowpts.json')); out=[]
import time
for a in range(30,120,10):
    q='[out:json][timeout:90];('+''.join('nwr["maxheight"](around:110,%f,%f);nwr["maxheight:physical"](around:110,%f,%f);'%(y,x,y,x) for x,y in P[a:a+10])+');out center tags;'
    for srv in ('https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter'):
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(srv,urllib.parse.urlencode({'data':q}).encode(),{'User-Agent':'Digital Trucker Atlas'}),timeout=120)); out+=r['elements']; print('OP',a,len(r['elements'])); break
        except Exception as e: print('OPFAIL',srv,e); time.sleep(5)
    time.sleep(3)
json.dump(out,open('data/raw/tx/osmheights.json','w'))
