s=open('scripts/look1.py').read(); exec(s[:s.index("ORG='https")])
G='https://gis.ne.gov/Enterprise/rest/services'
r=js(G+'?f=json'); names=sorted({z['name'] for z in r.get('services',[])}); print('ALL',names)
for b in ('https://gis.ne.gov/agency/rest/services',): print('ALL2',sorted({z['name'] for z in js(b+'?f=json').get('services',[])}))
def info(u,tag,get=True,where='1=1',mx=30000):
    for l in (js(u+'?f=json').get('layers') or []):
        q=js('%s/%d?f=json'%(u,l['id'])); n=js('%s/%d/query'%(u,l['id']),{'where':where,'returnCountOnly':'true','f':'json'}).get('count')
        ed=((q.get('editingInfo') or {}).get('dataLastEditDate') or (q.get('editingInfo') or {}).get('lastEditDate') or 0)/1000
        print('LAYER',tag,l['id'],l['name'],q.get('geometryType'),n,time.strftime('%Y-%m-%d',time.gmtime(ed)),(q.get('copyrightText') or '')[:150],'|',re.sub('<[^>]+>','',q.get('description') or '')[:250])
        print('FIELDS',tag,l['id'],[(f['name'],(f.get('alias') or '')[:28]) for f in q.get('fields') or []])
        if get and n and n<mx:
            z=layer('%s/%d'%(u,l['id']),where); save('%s_%d.json'%(tag,l['id']),z); print('ROW',tag,str([f['properties'] for f in z[:2]])[:1500])
info('https://services1.arcgis.com/tIBLyYZX96jUntYm/arcgis/rest/services/Truck_Routes/FeatureServer','omaha')
info(G+'/Bridges/FeatureServer','bridges'); info(G+'/Rest_Areas/FeatureServer','rest')
for n in names:
    if re.search(r'highway|road|street|transport|weigh|truck|freight|restric|milepost|reference|sign',n,re.I): info(G+'/'+n+'/FeatureServer',n.replace('/','_'),get=False)
info('https://gis.lincoln.ne.gov/public/rest/services/LTUEngineeringServices/LincolnBridges/MapServer','lbridge')
L='https://gis.lincoln.ne.gov/public/rest/services/'
for z in ('LTUTraffic/TrafficManagement','LTUStreetMaintenance/StreetMaintenance','LTUTraffic/Markings'):
    print('LINC',z,[(l['id'],l['name']) for l in js(L+z+'/MapServer?f=json').get('layers',[])])
for f in ('InformationServices','CityCounty','CountyEngineer','EmergencyManagement','Planning'):
    for z in js(L+f+'?f=json').get('services',[]):
        ls=[(l['id'],l['name']) for l in js(L+z['name']+'/'+z['type']+'?f=json').get('layers',[]) or [] if re.search(r'truck|bridge|clearance|street|weight|route',l['name'],re.I)]
        if ls: print('LINC2',z['name'],z['type'],ls[:12])
for h,q in (('omaha.maps.arcgis.com','owner:nanothstine_omaha'),('','lincoln nebraska truck route owner:*lincoln*')):
    r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'f':'json','num':60})); print('OWN',[(x['title'],x['type'],(x.get('licenseInfo') or '')[:80],x.get('url')) for x in r.get('results',[])][:40])
for n,u in (('lincoln_routes.pdf','https://www.lincoln.ne.gov/files/sharedassets/public/v/2/ltu/transportation/traffic-engineering/truck-routes.pdf'),('legal.pdf','https://dot.nebraska.gov/media/y1idsekz/legal-sizes-weights.pdf')):
    b=raw(u); 
    if b: open(D+n,'wb').write(b); print('PDF',n,len(b))
