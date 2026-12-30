s=open('scripts/look1.py').read().replace('raw/co','raw/al'); exec(s[:s.index("ORG='https")])
N='https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0'
a=layer(N,"STATE_CODE_001='01' AND (OPEN_CLOSED_POSTED_041 IN ('P','R','B','D','E','K','G') OR FACILITY_CARRIED_007 LIKE '%SR%212%' OR STRUCTURE_NUMBER_008 LIKE '%7755%' OR STRUCTURE_NUMBER_008 LIKE '%2844%' OR STRUCTURE_NUMBER_008 LIKE '%928%' OR STRUCTURE_NUMBER_008 LIKE '%16258%')"); save('nbi.json',a)
for f in a:
    p=f['properties']; n=p['STRUCTURE_NUMBER_008'].strip()
    if re.search('7755|2844|0928|16258',n) or p['OWNER_022']=='01': print('NBI',n,p['OPEN_CLOSED_POSTED_041'],p['OWNER_022'],'|',p['FACILITY_CARRIED_007'],'|',p['FEATURES_DESC_006A'],'|',p['LOCATION_009'],'|',p['KILOPOINT_011'],'op',p['OPERATING_RATING_064'],'inv',p['INVENTORY_RATING_066'],'post',p['POSTING_EVAL_070'],p['YEAR_BUILT_027'],p['DATE_OF_INSPECT_090'],f['geometry']['coordinates'])
for u in ('http://aldotgis.dot.state.al.us/pubgis2/rest/services/AGOL/PostedBridgesStatewide','https://aldotgis.dot.state.al.us/pubgis2/rest/services/AGOL/PostedBridgesStatewide'):
    for k in('MapServer','FeatureServer'):
        r=js(u+'/'+k+'?f=json',t=40); print('OLD',u[:8],k,str(r)[:500])
        for l in r.get('layers',[]):
            z=layer('%s/%s/%d'%(u,k,l['id'])); save('old_%d.json'%l['id'],z); print('OLDROW',str(z[:3])[:1500])
r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':'Alabama posted bridges (type:"Feature Service" OR type:"Map Service")','f':'json','num':30}))
for x in r.get('results',[]): print('AGOL',x['title'],'|',x['owner'],'|',x.get('url'),'|',x.get('extent'))
