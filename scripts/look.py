import re,json,urllib.request,urllib.parse
UA={'User-Agent':'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def get(u,**p):
    p.setdefault('f','json')
    try:
        with urllib.request.urlopen(urllib.request.Request(u+'?'+urllib.parse.urlencode(p),headers=UA),timeout=60) as r: return json.load(r)
    except Exception as e: return {'error':str(e)[:150]}

A='https://dotmaps.wi.gov/arcgis/rest/services'
def show(u,n=3,w='1=1'):
    m=get(u);print('##',u,m.get('error') or m.get('name'),m.get('geometryType'),get(u+'/query',where=w,returnCountOnly='true').get('count'),'max',m.get('maxRecordCount'))
    print('  about',re.sub('<[^>]+>',' ',(m.get('description')or''))[:900],'|',m.get('copyrightText'))
    print('  F',[(x['name'],x.get('alias'),(x.get('domain')or{}).get('codedValues') and [(c['code'],c['name']) for c in x['domain']['codedValues']][:20]) for x in m.get('fields')or[]])
    for x in get(u+'/query',where=w,outFields='*',outSR=4326,resultRecordCount=n,returnGeometry='false').get('features',[]): print('  R',json.dumps({k:v for k,v in x['attributes'].items() if v not in(None,'',' ')})[:2200])
def cnt(u,f,w='1=1'):
    r=get(u+'/query',where=w,groupByFieldsForStatistics=f,outStatistics=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}]));print('CNT',f,[tuple(y['attributes'].values()) for y in r.get('features',[])][:60] or str(r)[:200])

import time,subprocess,html
def raw(u):
    try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0'}),timeout=60).read()
    except Exception as e: print('RAW',u,str(e)[:150]);return b''

O='https://services5.arcgis.com/0pgGLzT0Nh7FVjon/arcgis/rest/services/'
for n in('WeightRestrictionsData','Truck_Parking_511_Public','Connecting_Highways'):
    e=get(O+n+'/FeatureServer');print('SVC',n,e.get('error'),[(l['id'],l['name']) for l in e.get('layers',[])],(e.get('serviceDescription')or'')[:300])
    for l in e.get('layers',[])[:8]: show(O+n+'/FeatureServer/%d'%l['id'],2)
for n in('SAFETY_WEIGHT_ENFORCEMENT_FACILITIES','PARKING_TURNOUTS','WAYSIDES'):
    u=A+'/agohub/'+n+'/MapServer/0';show(u,1)
    for x in get(u+'/query',where='1=1',outFields='*',returnGeometry='false').get('features',[])[:60]: print('  P',[v for k,v in x['attributes'].items() if v not in(None,'',' ') and not re.search('BOX|OBJECTID|PICNIC|HCP|HANDI|RESTROOM|PET|WIFI|VEND|PLAY|DRINK',k)])
for x in get(A+'/agohub/SAFETY_REST_AREAS/MapServer/0/query',where='1=1',outFields='*',returnGeometry='false').get('features',[]):
    a=x['attributes'];print('REST',a['PROPERTY_NAME'],'|',a['STATUS'],'|',a['HIGHWAY'],'|',a['LATITUDE'],a['LONGITUDE'],a['TRUCK_PARKING_SPACES'])
subprocess.run('sudo apt-get install -y -qq poppler-utils >/dev/null 2>&1',shell=True)
for n in('shared/height-clearance','shared/bridges-ht','shared/bridges-posted','com-drv-vehs/mtr-car-trkr/ssnl-wt-rsrctns/postedroadslist'):
    b=raw('https://wisconsindot.gov/Documents/dmv/%s.pdf'%n);open('/tmp/x.pdf','wb').write(b);t=subprocess.run('pdftotext -layout /tmp/x.pdf -',shell=True,capture_output=True,text=True).stdout;print('DOC',n,len(b),len(t.splitlines()),'lines');print('\n'.join(re.sub(' {3,}','  ',l) for l in t.splitlines() if l.strip()))
t=raw('https://wisconsindot.gov/Pages/dmv/com-drv-vehs/mtr-car-trkr/mc-safety/scale-locations.aspx').decode('utf8','replace');print('SCALES',re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>',' ',t[t.find('ontent_Area3') if 'ontent_Area3' in t else 0:])))[-6000:])
