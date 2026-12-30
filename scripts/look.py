import json,os,re,time,urllib.parse,urllib.request
s=open('scripts/look1.py').read(); exec(s[:s.index("ORG='https")])
seen=set()
for q in('Denver truck routes','Colorado Springs truck routes','Aurora Colorado truck routes','Fort Collins truck routes','Greeley truck routes','Pueblo truck routes','Grand Junction truck routes','Lakewood Colorado truck routes','Arvada truck routes','Commerce City truck routes','Loveland truck routes','Longmont truck routes','Boulder County truck restrictions','Weld County truck route','Adams County Colorado truck routes','Thornton truck routes','Westminster Colorado truck routes','Broomfield truck routes','Centennial Colorado truck routes','Englewood Colorado truck route','CDOT Port of Entry','Colorado weigh station port of entry','CDOT truck restrictions','Larimer County truck'):
    r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' (type:"Feature Service" OR type:"Map Service")','f':'json','num':10}))
    for x in r.get('results',[]):
        if x['id'] in seen or not re.search(r'truck|port of entry|weigh',x['title'],re.I): continue
        seen.add(x['id']); print('AGOL',q,'|',x['title'],'|',x['owner'],'|',x.get('url'),'|',x.get('extent'))
F='BRKEY,FACILITY_CARRIED,FEATINT,PRECISE_LAT,PRECISE_LON,BRIDGE_STATUS,OWNER'
B='https://services.arcgis.com/yzB9WM8W0BO3Ql7d/ArcGIS/rest/services/BridgeConditionforDashboard/FeatureServer/0'
print([f['name'] for f in js(B+'?f=json').get('fields',[])])
N='https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0'
save('nbi.json',layer(N,"STATE_CODE_001='08' AND (OPEN_CLOSED_POSTED_041 IN ('K','P','R','B','D','E','G') OR (VERT_CLR_UND_REF_054A='H' AND VERT_CLR_UND_054B>0 AND VERT_CLR_UND_054B<4.9) OR (VERT_CLR_OVER_MT_053>0 AND VERT_CLR_OVER_MT_053<4.9))"))
