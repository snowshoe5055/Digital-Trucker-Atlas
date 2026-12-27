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
import math
q=lambda U,**k:go(U+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
out={}
MP='https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/';SP='https://services1.arcgis.com/9meaaHE3uiba0zr8/arcgis/rest/services/'
import re
names=[MP+'2025_Bridge_Clearance_List_Updated/FeatureServer']
j=go(SP[:-1]+'?f=json') or {}
names+=[s['url'] for s in j.get('services',[]) if re.search(r'truck|clearanc|freight|weight|low_?bridge|bridge_?r|haz',s['name'],re.I)][:15]
for U in names:
    j=go(U+'?f=json') or {}
    for l in j.get('layers',[]):
        L=U+'/%d'%l['id'];m=go(L+'?f=json') or {};a=q(L,outFields='*',resultRecordCount=1500) or {}
        out[L]={'name':l['name'],'edit':(m.get('editingInfo') or {}).get('lastEditDate'),'desc':(m.get('description') or '')[:300],'copy':m.get('copyrightText'),'f':[f['name'] for f in m.get('fields',[])],'rows':[{**f['attributes'],'g':f.get('geometry')} for f in a.get('features',[])]}
json.dump(out,open('scratch/city.json','w'))
def img(n,lat,lon,h):
    dy=h/110540;dx=h/(111320*math.cos(math.radians(lat)))
    b=raw('https://basemap.nationalmap.gov/arcgis/rest/services/USGSImageryOnly/MapServer/export?'+u.urlencode({'bbox':f'{lon-dx},{lat-dy},{lon+dx},{lat+dy}','bboxSR':4326,'imageSR':3857,'size':'1000,1000','format':'jpg','f':'image'}),4)
    if b:open('scratch/p_'+n+'.jpg','wb').write(b)
for n,la,lo in (('Worthington',43.63715,-95.5459),('Saginaw',46.8441,-92.46166),('ClarksGrove',43.73853,-93.31938),('ForestLake',45.23161,-93.02941),('DaytonPort',45.2469,-93.50326),('Erskine',47.65625,-95.96963),('StCroix',44.95806,-92.78929)):img(n,la,lo,300)
img('Moorhead',46.8425,-96.715,1500);img('Carlton1',46.672,-92.452,1700);img('Carlton2',46.690,-92.440,1700)
for a in ('2951 41st St S, Moorhead, MN 56560','2900 41st St S, Moorhead, MN'):
    j=go('https://geocoding.geo.census.gov/geocoder/locations/onelineaddress?'+u.urlencode({'address':a,'benchmark':'Public_AR_Current','format':'json'})) or {};print(a,[(m['matchedAddress'],m['coordinates']) for m in (j.get('result') or {}).get('addressMatches',[])])
for n,U in (('i35e.html','https://www.revisor.mn.gov/statutes/cite/161.12'),('i35e2.html','https://www.dot.state.mn.us/metro/projects/i35estpaul/'),('duluth.html','https://duluthmn.gov/public-works-utilities/engineering/truck-routes/')):
    b=raw(U,1)
    if b:open('scratch/'+n,'wb').write(b)
