import json,os,re,urllib.request,urllib.parse,time
os.makedirs('data/raw/az',exist_ok=True)
def get(u,t=120,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(3)
    print('FAIL',u[:160],err); return b''
def J(u):
    try: return json.loads(get(u) or '{}')
    except Exception as e: print('BAD',u[:120]); return {}
A='https://services6.arcgis.com/clPWQMwZfdWn4MQZ/arcgis/rest/services/';D='https://services1.arcgis.com/XAiBIVuto7zeZj1B/arcgis/rest/services/'
def grab(name,url,where='1=1',extra={}):
    out=[]
    while True:
        d=J(url+'/query?'+urllib.parse.urlencode(dict({'where':where,'outFields':'*','outSR':4326,'f':'geojson','resultOffset':len(out),'resultRecordCount':1000},**extra)))
        f=d.get('features',[]);out+=f
        if not f or len(f)<200 and not d.get('properties',{}).get('exceededTransferLimit'): break
    print('##',name,len(out),json.dumps(out[0]['properties'])[:2500] if out else ''); json.dump({'type':'FeatureCollection','features':out},open('data/raw/az/%s.geojson'%name,'w'),separators=(',',':'))
for s in (A+'Mileposts_View',D+'Milepost_Reference',A+'viewADOT_NBIStructures',D+'RestAreas',D+'RestArea',D+'Port_of_Entries',A+'ADOT_StateHighwaySystem_SHS_view',A+'ADOT_WIM_Locations',A+'ADOT_ATIS_Public_view',D+'10th_Mileposts'):
    d=J(s+'/FeatureServer?f=json'); print('\nSVC',s.split('/')[-1],[(l['id'],l['name']) for l in d.get('layers',[])],(d.get('copyrightText') or '')[:200])
    for l in d.get('layers',[])[:3]:
        if '10th' in s: 
            print(J(s+'/FeatureServer/%d/query?where=1%%3D1&returnCountOnly=true&f=json'%l['id']),J(s+'/FeatureServer/%d/query?where=1%%3D1&outFields=*&resultRecordCount=1&outSR=4326&f=geojson'%l['id'])); continue
        grab(s.split('/')[-1]+'_%d'%l['id'],s+'/FeatureServer/%d'%l['id'],extra={'geometryPrecision':5})
d=J(A[:-1]+'?f=json'); print('\nADOT all',[x['name'] for x in d.get('services',[]) if re.search('truck|freight|bridge|clear|post|rest|port|weight|length|mile|bypass|parking|height|commercial|tunnel|ramp',x['name'],re.I)])
d=J(D[:-1]+'?f=json'); print('\nADOT1 all',[x['name'] for x in d.get('services',[]) if re.search('truck|freight|bridge|clear|post|rest|port|weight|length|mile|bypass|parking|height|commercial|tunnel|ramp',x['name'],re.I)])
for s in ('https://maps.phoenix.gov/pub/rest/services','https://maps.phoenix.gov/arcgis/rest/services','https://gis.tucsonaz.gov/arcgis/rest/services','https://gis.tucsonaz.gov/public/rest/services','https://mapdata.tucsonaz.gov/arcgis/rest/services','https://gisdata.pima.gov/arcgis1/rest/services','https://gis.maricopa.gov/arcgis/rest/services','https://gis.mesaaz.gov/mesaaz/rest/services','https://gis.tempe.gov/arcgis/rest/services','https://gis.flagstaffaz.gov/arcgis/rest/services','https://geo.azmag.gov/arcgis/rest/services','https://gis.yumacountyaz.gov/arcgis/rest/services'):
    d=J(s+'?f=json'); print('\nCITY',s,d.get('folders'),[x['name'] for x in d.get('services',[])][:80])
    for f in d.get('folders') or []:
        e=J(s+'/'+f+'?f=json')
        for x in e.get('services',[]):
            if re.search('trans|street|traffic|truck|freight|road|bridge',x['name'],re.I):
                l=J(s+'/'+x['name']+'/'+x['type']+'?f=json'); print('  ',x['name'],[(y['id'],y['name']) for y in l.get('layers',[]) if re.search('truck|freight|haul|clearance|bridge|weight|load',y['name'],re.I)])
seen=set()
for q in ('phoenix truck restricted streets','Phoenix Arizona "truck route"','Tucson "truck route"','Tucson Arizona truck restrictions streets','MAG freight Maricopa truck','Pima Association of Governments freight truck','Mesa Arizona truck routes streets','Chandler Arizona truck route','Peoria Arizona truck route','Gilbert Arizona truck route','Scottsdale truck route'):
    for r in J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q,'num':12,'f':'json'})).get('results',[]):
        if r['id'] not in seen and re.search('truck|freight|haul',r['title'],re.I): seen.add(r['id']); print(q[:24],'|',r['title'],'|',r['type'],'|',r['owner'],'|',r.get('url'),r['id'])
