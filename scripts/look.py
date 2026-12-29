import json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}
def tidy(x): return {k:(v[:90] if isinstance(v,str) else v) for k,v in x.items() if v not in(None,'',' ',0)}
def svc(u,want=None):
    d=get(u); ls=d.get('layers',[])+d.get('tables',[]); print('##',u,d.get('error') or '',[(l['id'],l['name']) for l in ls][:60],(d.get('copyrightText') or '')[:200],flush=True)
    for l in ls:
        if want is not None and not any(w in l['name'].lower() for w in want): continue
        if l.get('subLayerIds'): continue
        v=u+'/%d'%l['id']; m=get(v); n=get(v+'/query',where='1=1',returnCountOnly='true').get('count')
        print('  LAYER',l['id'],l['name'],m.get('geometryType'),n,[f['name'] for f in m.get('fields') or []][:60])
        f=get(v+'/query',where='1=1',outFields='*',resultRecordCount=2,returnGeometry='false').get('features') or []
        for x in f: print('     eg',json.dumps(tidy(x['attributes']))[:900],flush=True)
for q in ('ITD freight Idaho clearance','Idaho Transportation Department bridges','Idaho truck routes 129000','Idaho port of entry weigh','Idaho rest areas ITD','Boise truck route','ACHD truck route','ACHD posted bridges','Idaho runaway truck ramp','UDOT truck','UDOT bridge clearance','UDOT vertical clearance','UDOT rest areas','UDOT port of entry','UDOT restricted bridge','Utah runaway truck ramp','Salt Lake City truck route','UDOT freight network'):
    d=get('https://www.arcgis.com/sharing/rest/search',q=q+' (type:"Feature Service" OR type:"Map Service")',num=12)
    print('SEARCH',q); [print('   ',r['title'],'|',r['owner'],'|',r.get('url')) for r in d.get('results',[])]
for root in('https://gis.itd.idaho.gov/arcgisprod/rest/services','https://gis.itd.idaho.gov/arcgis/rest/services','https://maps.udot.utah.gov/randh/rest/services','https://maps.udot.utah.gov/arcgis/rest/services'):
    d=get(root); print('ROOT',root,d.get('error'),d.get('folders'),[s['name'] for s in d.get('services',[])])
    for f in d.get('folders') or []:
        e=get(root+'/'+f); print('   ',f,[s['name']+':'+s['type'] for s in e.get('services',[])][:60],flush=True)
svc('https://gis.itd.idaho.gov/arcgisprod/rest/services/GDWarehouse/Freight_And_Rail/MapServer')
