s=open('scripts/look1.py').read(); exec(s[:s.index("ORG='https")])
seen=set()
for q in ('Nebraska DOT bridge','NDOT Nebraska truck','Nebraska vertical clearance','Nebraska posted bridges','Nebraska rest areas','Nebraska weigh station','Nebraska truck parking','Nebraska truck routes','Omaha truck routes','Lincoln Nebraska truck routes','Grand Island truck route','Nebraska highway restrictions width','Nebraska DOR bridge clearance','Nebraska oversize overweight','Sarpy County truck route','Bellevue Nebraska truck route','Kearney truck route','Norfolk Nebraska truck route','Fremont Nebraska truck route','Nebraska heavy haul','NDOT load posting','Nebraska State Patrol weigh'):
    r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' (type:"Feature Service" OR type:"Map Service")','f':'json','num':15}))
    for x in r.get('results',[]):
        if x['id'] in seen or not x.get('url'): continue
        e=x.get('extent') or []
        try: ok=-105<e[0][0]<-94 and 39<e[0][1]<43.5
        except Exception: ok=False
        if not ok or not re.search(r'truck|bridge|clear|rest|weigh|post|limit|route|freight|restrict|height|haul|park|sign',x['title'],re.I): continue
        seen.add(x['id']); print('AGOL',x['title'],'|',x['owner'],'|',x['url'],'|',(x.get('licenseInfo') or '')[:60].replace('\n',' '))
for b in ('https://gis.ne.gov/Enterprise/rest/services','https://gis.ne.gov/agency/rest/services','https://giscat.ne.gov/enterprise/rest/services','https://gis.dot.nebraska.gov/arcgis/rest/services','https://dogis.org/arcgis/rest/services','https://gis.lincoln.ne.gov/public/rest/services','https://gis.lincoln.ne.gov/arcgis/rest/services','https://gis.dogis.org/arcgis/rest/services'):
    r=js(b+'?f=json',t=40); print('SRV',b,r.get('folders'),[z['name'] for z in r.get('services',[])][:60])
    for f in (r.get('folders') or [])[:60]:
        if re.search(r'DOT|Road|Trans|Street|Bridge|Public|Infra|Open|LTU|PW',f,re.I):
            z=js(b+'/'+f+'?f=json',t=40); print('FOLD',b,f,[y['name']+'/'+y['type'] for y in z.get('services',[])][:80])
N='https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0'
save('nbi.json',layer(N,"STATE_CODE_001='31' AND ((VERT_CLR_UND_REF_054A='H' AND VERT_CLR_UND_054B>0 AND VERT_CLR_UND_054B<4.9) OR (VERT_CLR_OVER_MT_053>0 AND VERT_CLR_OVER_MT_053<4.9) OR (OPEN_CLOSED_POSTED_041 IN ('P','R','K','B','D','E') AND OWNER_022='01'))"))
A='area["ISO3166-2"="US-NE"]["admin_level"="4"]->.a;'
for k,q in {'osm_h':'(way(area.a)["highway"]["maxheight"];node(area.a)["traffic_sign"]["maxheight"];);out geom tags;','osm_w':'way(area.a)["highway"]["maxweight"];out geom tags;','osm_t':'way(area.a)["highway"]["hgv"];out geom tags;','osm_stop':'(nwr(area.a)["amenity"="weighbridge"];nwr(area.a)["highway"~"rest_area|services"];);out center tags;'}.items():
    for h in ('https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter'):
        r=js(h,{'data':'[out:json][timeout:170];'+A+q},t=200)
        if r.get('elements'): save(k+'.json',r['elements']); print('OSM',k,len(r['elements'])); break
