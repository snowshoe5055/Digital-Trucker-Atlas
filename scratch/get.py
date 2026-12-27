import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=2):
    for t in range(n):
        try:return json.loads(r.urlopen(r.Request(U,headers=UA),timeout=60).read())
        except Exception as e:print(U[:160],e,flush=True);time.sleep(3)
A='https://services.arcgis.com/8lRhdTsQyJpO52F1/ArcGIS/rest/services/';G='https://gis.iowadot.gov/agshost/rest/services/'
q=lambda U,**k:go(U+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
out={}
def look(U,sample=3):
    j=go(U+'?f=json')
    if not j:return
    n=q(U,returnCountOnly='true');s=q(U,outFields='*',resultRecordCount=sample)
    out[U]={'name':j.get('name'),'copy':j.get('copyrightText'),'desc':(j.get('description') or '')[:400],'geom':j.get('geometryType'),'n':n,'fields':[(f['name'],f['alias'],[(c['code'],c['name']) for c in ((f.get('domain') or {}).get('codedValues') or [])][:60]) for f in j.get('fields',[])],'rows':[x['attributes'] for x in (s or {}).get('features',[])]}
for x in ('Sign_View/FeatureServer/0','Sign_View/FeatureServer/1','Leg17Bridges_Posting/FeatureServer/0','Leg17Bridges/FeatureServer/0','All_Systems_Permit/FeatureServer/0','Rest_Area_TPIMS/FeatureServer/1','CARS511_Iowa_View/FeatureServer/0','Bridgelet_View/FeatureServer/0'):look(A+x)
for x in ('Rest_Areas_All/FeatureServer/0','Rest_Areas_All/FeatureServer/1','Rest_Areas_All/FeatureServer/2','Rest_Areas_All/FeatureServer/3','Weigh_Scale_View/FeatureServer/0'):
    look(A+x,1);out[A+x+'#all']=q(A+x,outFields='*')
cat={}
for f in ('Bridges_Structures','RAMS','Traffic','Traffic_Safety','Traffic_Operations','Maintenance','Hosted','Systems_Planning','Roadside_Development','Emergency'):
    j=go(G+f+'?f=json') or {}
    for s in j.get('services',[]):
        d=go(G+s['name']+'/'+s['type']+'?f=json',1) or {}
        cat[s['name']+'/'+s['type']]=[(l['id'],l['name']) for l in d.get('layers',[])]
json.dump(out,open('scratch/look.json','w'));json.dump(cat,open('scratch/cat.json','w'),indent=0)
