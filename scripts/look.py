import re,json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}

A='https://dotmaps.wi.gov/arcgis/rest/services'
d=get(A);print('ROOT',d.get('error'),d.get('folders'))
for f in d.get('folders',[]):
    e=get(A+'/'+f);print('FOLDER',f,[x['name'].split('/')[-1] for x in e.get('services',[])])
def show(u,n=3,w='1=1'):
    m=get(u);print('##',u,m.get('error') or m.get('name'),m.get('geometryType'),get(u+'/query',where=w,returnCountOnly='true').get('count'),'max',m.get('maxRecordCount'))
    print('  about',re.sub('<[^>]+>',' ',(m.get('description')or''))[:900],'|',m.get('copyrightText'))
    print('  F',[(x['name'],x.get('alias'),(x.get('domain')or{}).get('codedValues') and [(c['code'],c['name']) for c in x['domain']['codedValues']][:20]) for x in m.get('fields')or[]])
    for x in get(u+'/query',where=w,outFields='*',outSR=4326,resultRecordCount=n,returnGeometry='false').get('features',[]): print('  R',json.dumps({k:v for k,v in x['attributes'].items() if v not in(None,'',' ')})[:2200])
def cnt(u,f,w='1=1'):
    r=get(u+'/query',where=w,groupByFieldsForStatistics=f,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]));print('CNT',f,[tuple(y['attributes'].values()) for y in r.get('features',[])][:60] or str(r)[:200])
show(A+'/agohub/WEIGHT_RESTRICTED_BRIDGES/MapServer/0',5)
show(A+'/agohub/STRUCTURES_INVENTORY/MapServer/0',4)
show(A+'/agohub/SAFETY_REST_AREAS/MapServer/0',4)
show(A+'/agohub/MILE_MARKERS/MapServer/0',2)
M='https://maps.cityofmadison.com/arcgis/rest/services/'
show(M+'Public/OPEN_DATA_TE/MapServer/27',4)
e=get(M+'Traffic/Truck_Routes/MapServer');print(e.get('error'),[(l['id'],l['name']) for l in e.get('layers',[])])
for l in e.get('layers',[])[:6]: show(M+'Traffic/Truck_Routes/MapServer/%d'%l['id'],2)
