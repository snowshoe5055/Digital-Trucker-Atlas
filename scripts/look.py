import time,concurrent.futures as cf
import functools
print=functools.partial(print,flush=True)
import json,urllib.request,urllib.parse,os,re,ssl
os.makedirs('data/raw/keno',exist_ok=True)
C=ssl.create_default_context()
def J(u,q=None,t=12,raw=False):
    try:
        r=urllib.request.urlopen(urllib.request.Request(u,urllib.parse.urlencode(q).encode() if q else None,{'User-Agent':'Mozilla/5.0 Digital Trucker Atlas'}),timeout=t,context=C).read()
        return r if raw else json.loads(r)
    except Exception as e: print('ERR',u[:110],str(e)[:90]); return b'' if raw else {}
K=re.compile(r'truck|heavy|weight|clearance|height|bridge|freight|haul|restrict|structure',re.I)
for base in ('https://mapping.kenoshacountywi.gov/arcgis/rest/services','https://gis.kenoshacounty.org/arcgis/rest/services','https://mapping.kenoshacounty.org/arcgis/rest/services','https://gis.kenosha.org/arcgis/rest/services','https://maps.kenosha.org/arcgis/rest/services'):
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
for q in ('Kenosha truck routes','Kenosha heavy traffic','Kenosha truck restrictions','Kenosha bridge clearance','Kenosha freight'):
    for r in J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' AND (type:"Feature Service" OR type:"Map Service")','num':25,'f':'json'})).get('results',[]): print('AGOL',q,'|',r['title'],'|',r['owner'],'|',r.get('url'),'|',(r.get('licenseInfo') or '')[:80])
Q={'h':'way["highway"]["maxheight"](42.49,-88.31,42.67,-87.75);','hs':'node["maxheight"](42.49,-88.31,42.67,-87.75);','w':'way["highway"][~"^maxweight"~"."](42.49,-88.31,42.67,-87.75);','t':'way["highway"][~"^(hgv|goods|truck)"~"."](42.49,-88.31,42.67,-87.75);'}
for k,q in Q.items():
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        r=J(h,{'data':'[out:json][timeout:90];(%s);out geom tags;'%q},t=100)
        if r.get('elements') is not None: json.dump(r['elements'],open('data/raw/keno/osm_%s.json'%k,'w')); print('OSM',k,len(r['elements'])); break
B='https://geo.dot.gov/server/rest/services'
u='https://services.arcgis.com/xOi1kZaI0eWDREZv/arcgis/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query'
r=J(u,{'where':"STATE_CODE_001='55' AND COUNTY_CODE_003='059'",'outFields':'*','returnGeometry':'true','outSR':4326,'f':'geojson','resultRecordCount':2000},t=90)
json.dump(r.get('features',[]),open('data/raw/keno/nbi.json','w')); print('NBI',len(r.get('features',[])),str(r)[:200] if not r.get('features') else '')
