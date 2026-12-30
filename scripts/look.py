import time,concurrent.futures as cf
import functools
print=functools.partial(print,flush=True)
import json,urllib.request,urllib.parse,os,re,ssl
os.makedirs('data/raw/mke',exist_ok=True)
C=ssl.create_default_context()
def J(u,q=None,t=12,raw=False):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,urllib.parse.urlencode(q).encode() if q else None,{'User-Agent':'Mozilla/5.0 Digital Trucker Atlas'}),timeout=t,context=C).read()
        return r if raw else json.loads(r)
    except Exception as e: print('ERR',u[:110],str(e)[:90]); return b'' if raw else {}
K=re.compile(r'truck|heavy|weight|clearance|height|bridge|freight|haul|restrict|structure',re.I)
for base in ('https://milwaukeemaps.milwaukee.gov/arcgis/rest/services','https://itmdapps.milwaukee.gov/arcgis/rest/services','https://lio.milwaukeecountywi.gov/arcgis/rest/services','https://services1.arcgis.com/5ly0cVV70qsN8Soc/arcgis/rest/services','https://services2.arcgis.com/s1wgJQKbKJihhhaT/arcgis/rest/services'):
    d=J(base+'?f=json'); S=d.get('services',[]); 
    for f in d.get('folders',[]): S+=J(base+'/'+f+'?f=json').get('services',[])
    print('SERVICES',[s['name'] for s in S]); T0=time.time(); print('SERVER',base,len(S),d.get('folders'))
    for s in S:
        u=s.get('url') or base+'/'+s['name']+'/'+s['type']
        if s['type'] not in('MapServer','FeatureServer'): continue
        if time.time()-T0>240 or not (K.search(s['name']) or re.search('transp|dpw|traffic|street|road|public',s['name'],re.I)): continue
        L=J(u+'?f=json').get('layers',[])
        for l in L:
            if K.search(l['name']) or K.search(s['name']): print('  LAYER',u.replace(base,''),l['id'],l['name'])
for q in ('Milwaukee truck routes','Milwaukee heavy traffic','Milwaukee truck restrictions','Milwaukee bridge clearance','Milwaukee freight'):
    for r in J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' AND (type:"Feature Service" OR type:"Map Service")','num':25,'f':'json'})).get('results',[]): print('AGOL',q,'|',r['title'],'|',r['owner'],'|',r.get('url'),'|',(r.get('licenseInfo') or '')[:80])
for q in ('truck','bridge','heavy'):
    for r in J('https://data.milwaukee.gov/api/3/action/package_search?rows=30&q='+q).get('result',{}).get('results',[]): print('CKAN',q,r['name'],r.get('license_title'))
for n,u in (('ch101.pdf','https://city.milwaukee.gov/ImageLibrary/Groups/ccClerk/Ordinances/Volume-1/CH101.pdf'),):
    b=J(u,raw=True,t=60); print('PDF',n,len(b),b[:8])
    if b[:4]==b'%PDF': open('data/raw/mke/'+n,'wb').write(b)
Q={'h':'way["highway"]["maxheight"](42.84,-88.10,43.20,-87.82);','hs':'node["maxheight"](42.84,-88.10,43.20,-87.82);','w':'way["highway"][~"^maxweight"~"."](42.84,-88.10,43.20,-87.82);','t':'way["highway"][~"^(hgv|goods|truck)"~"."](42.84,-88.10,43.20,-87.82);'}
for k,q in Q.items():
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        r=J(h,{'data':'[out:json][timeout:90];(%s);out geom tags;'%q},t=100)
        if r.get('elements') is not None: json.dump(r['elements'],open('data/raw/mke/osm_%s.json'%k,'w')); print('OSM',k,len(r['elements'])); break
B='https://geo.dot.gov/server/rest/services'
u='https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query'
r=J(u,{'where':"STATE_CODE_001='55' AND COUNTY_CODE_003='079'",'outFields':'*','returnGeometry':'true','outSR':4326,'f':'geojson','resultRecordCount':2000},t=90)
json.dump(r.get('features',[]),open('data/raw/mke/nbi.json','w')); print('NBI',len(r.get('features',[])),str(r)[:200] if not r.get('features') else '')
