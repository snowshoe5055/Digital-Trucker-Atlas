import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=3):
    for t in range(n):
        try:return r.urlopen(r.Request(U,headers=UA),timeout=60).read()
        except Exception as e:print(U[:140],e,flush=True);time.sleep(4)
def save(n,U):
    b=go(U)
    if b:open('scratch/'+n,'wb').write(b);print(n,len(b),b[:12],flush=True)
for n,m in (('guide.pdf',1146),('clear-log.pdf',1147),('parking.pdf',15010),('oneway.pdf',1121)):save(n,f'https://iowadot.gov/media/{m}/download')
save('maps.html','https://www.iowadot.gov/motor-carriers/maps')
save('scales.json','https://data.iowa.gov/resource/9eyt-ykyw.json?$limit=500')
save('scales-view.json','https://data.iowa.gov/api/views/9eyt-ykyw.json')
save('socrata.json','https://data.iowa.gov/api/catalog/v1?domains=data.iowa.gov&search_context=data.iowa.gov&q=transportation%20road%20bridge&limit=100')
save('cmvu.html','https://dps.iowa.gov/commercial-motor-vehicle-unit-cmvu')
b=go('https://services.arcgis.com/8lRhdTsQyJpO52F1/ArcGIS/rest/services?f=json');S=json.loads(b)['services'];out=[]
print(len(S))
import re
for s in S:
    e={'name':s['name'],'type':s['type']}
    if re.search(r'truck|clear|bridge|weigh|scale|rest.?area|restrict|embargo|weight|permit|freight|commerc|park|posted|haz|spring|load|511|struct|sign|network|ltv|route',s['name'],re.I):
        x=go(s['url']+'?f=json',1)
        if x:
            j=json.loads(x);e['desc']=(j.get('serviceDescription') or '')[:200];e['layers']=[(l['id'],l['name'],l.get('geometryType')) for l in j.get('layers',[])]
    out.append(e)
json.dump(out,open('scratch/services.json','w'),indent=0)
for h in ('https://gis.iowadot.gov/agshost/rest/services?f=json','https://gis.iowadot.gov/ams/rest/services?f=json','https://gis.iowadot.gov/public/rest/services?f=json','https://gis.iowadot.gov/arcgis/rest/services?f=json','https://gis.iowadot.gov/server/rest/services?f=json'):
    b=go(h,1)
    if b:open('scratch/gis-'+h.split('/')[3]+'.json','wb').write(b);print(h,b[:300])
