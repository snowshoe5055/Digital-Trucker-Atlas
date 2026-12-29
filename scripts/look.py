import re,json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}
seen=set()
for q in ('WisDOT truck route','WisDOT long truck','Wisconsin truck operators map','WisDOT weight restricted bridges','Wisconsin posted bridge weight','WisDOT vertical clearance','WisDOT bridge','WisDOT structures','Wisconsin frozen road spring thaw','WisDOT weigh station','WisDOT rest area','WisDOT OSOW','Milwaukee truck route','Milwaukee heavy traffic route','Milwaukee weight limit','Madison Wisconsin truck route','Madison Wisconsin weight limit','Green Bay truck route','Racine Kenosha truck route','Dane County truck'):
    for typ in ('Feature Service','Map Service'):
        r=get('https://www.arcgis.com/sharing/rest/search',q=q+' type:"%s"'%typ,num=15)
        for x in r.get('results',[]):
            if x['id'] in seen: continue
            seen.add(x['id'])
            if re.search('wis|milw|madison|dane|green ?bay|racine|kenosha|dot',(x['title']+x['owner']+(x.get('url')or'')+(x.get('snippet')or'')).lower()): print('S',q,'|',x['title'],'|',x['owner'],'|',x.get('url'),'|',(x.get('snippet')or'')[:90].replace('\n',' '))
for u in ('https://dotgisportal.wi.gov/arcgis/rest/services','https://gis.dot.wi.gov/arcgis/rest/services','https://data-wisdot.opendata.arcgis.com/api/search/v1/collections','https://milwaukeemaps.milwaukee.gov/arcgis/rest/services','https://maps.cityofmadison.com/arcgis/rest/services','https://services5.arcgis.com/0pWcI7pU7hQhQhQh/arcgis/rest/services'):
    d=get(u);print('ROOT',u,d.get('error'),d.get('folders'),[s['name'] for s in d.get('services',[])][:80])
    for f in d.get('folders') or []:
        if re.search('trans|dot|public|dpw|road|truck|bridge|open|street|traffic',f,re.I): e=get(u+'/'+f);print('  FOLDER',f,e.get('error'),[s['name'] for s in e.get('services',[])][:80])
