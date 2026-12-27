import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def raw(U,n=2):
    for t in range(n):
        try:return r.urlopen(r.Request(U,headers=UA),timeout=60).read()
        except Exception as e:print(U[:170],e,flush=True);time.sleep(3)
def go(U,n=2):
    b=raw(U,n)
    try:return json.loads(b) if b else None
    except ValueError:print('not json',U[:120],b[:80]);return None
out={}
def walk(base,folder='',depth=0):
    j=go(base+folder+'?f=json',1) or {}
    for s in j.get('services',[]):
        n=s['name'];d=go(base+n+'/'+s['type']+'?f=json',1) if s['type'] in('MapServer','FeatureServer') else {}
        out[base+n+'/'+s['type']]=[(l['id'],l['name'],l.get('geometryType')) for l in (d or {}).get('layers',[])]
    if depth<1:
        for f in j.get('folders',[]):walk(base,f,1)
for b in ('https://webgis.dot.state.mn.us/65agsf1/rest/services/','https://webgis.dot.state.mn.us/server/rest/services/','https://webgis.dot.state.mn.us/arcgis/rest/services/','https://dotapp9.dot.state.mn.us/lrs/rest/services/','https://mndotgis.dot.state.mn.us/arcgis/rest/services/','https://gis.dot.state.mn.us/arcgis/rest/services/'):walk(b)
ck={}
for q in ('truck','bridge','weigh station','rest area','vertical clearance','weight restriction','freight','spring load','mndot','truck route'):
    j=go('https://gisdata.mn.gov/api/3/action/package_search?'+u.urlencode({'q':q,'rows':60})) or {}
    for p in (j.get('result') or {}).get('results',[]):ck[p['name']]={'t':p['title'],'n':(p.get('notes') or '')[:250],'org':(p.get('organization') or {}).get('title'),'r':[(x.get('format'),x.get('url')) for x in p.get('resources',[])]}
ag=[]
for q in ('MnDOT truck','Minnesota truck route','Minnesota bridge clearance','MnDOT weigh station','MnDOT rest area','Minneapolis truck routes','St Paul truck routes','Duluth truck routes','Rochester Minnesota truck routes','Bloomington Minnesota truck routes','Minnesota weight restricted road','Minnesota seasonal load limits','owner:MnDOT','MnDOT bridge','Hennepin County truck'):
    j=go('https://www.arcgis.com/sharing/rest/search?'+u.urlencode({'q':'('+q+') AND (type:"Feature Service" OR type:"Map Service")','num':50,'f':'json','bbox':'-97.3,43.4,-89.4,49.4'})) or {}
    ag+=[(q,i['title'],i['owner'],i.get('url'),(i.get('snippet') or '')[:140],i.get('extent')) for i in j.get('results',[])]
json.dump({'svc':out,'ckan':ck,'agol':ag},open('scratch/mn.json','w'))
