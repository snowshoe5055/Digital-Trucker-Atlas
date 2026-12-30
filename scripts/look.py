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
P={'geometryPrecision':5}
print('SVC',J(A+'Bridge_Weight_Restrictions/FeatureServer?f=json').get('layers'),J(A+'Bridge_Weight_Restrictions/FeatureServer?f=json').get('serviceDescription'))
for l in J(A+'Bridge_Weight_Restrictions/FeatureServer?f=json').get('layers',[]): grab('bwr%d'%l['id'],A+'Bridge_Weight_Restrictions/FeatureServer/%d'%l['id'],extra=P)
grab('mp',A+'Mileposts_View/FeatureServer/0',extra=P)
grab('rest',D+'RestAreas/FeatureServer/0',extra=P); grab('ports',D+'Port_of_Entries/FeatureServer/0',extra=P); grab('wim',A+'ADOT_WIM_Locations/FeatureServer/0',extra=P)
grab('shs',A+'ADOT_StateHighwaySystem_SHS_view/FeatureServer/0',extra=P)
import collections
d=json.load(open('data/raw/az/shs.geojson'));d['features']=[{'type':'Feature','properties':{k:f['properties'][k] for k in('RouteId','FromMeasure','ToMeasure')},'geometry':f['geometry']} for f in d['features'] if re.match(r'\s*(S|U|I|SA|SB|UA|UB|UX|SX|IB|SL|UT|UL|SY)[A-Z]? *\d',f['properties']['RouteId'])]
print(len(d['features']),sorted({f['properties']['RouteId'].strip()[:12] for f in d['features']}))
json.dump(d,open('data/raw/az/shs.geojson','w'),separators=(',',':'))
for u in ('https://maps.phoenix.gov/pub/rest/services/Public/TrafficRestrictions/MapServer?f=json','https://gis.mesaaz.gov/mesaaz/rest/services/Transportation/GCX_mTrac_Restrictions/MapServer?f=json','https://gis.tucsonaz.gov/arcgis/rest/services/PublicMaps/OpenData_Transportation/MapServer?f=json'):
    print(u[:60],[(l['id'],l['name']) for l in J(u).get('layers',[])])
print(J('https://gis.tucsonaz.gov/arcgis/rest/services/PublicMaps/OpenData_Transportation/MapServer/1/query?where=1%3D1&outFields=*&resultRecordCount=2&f=geojson'))
nb='https://geo.dot.gov/server/rest/services/Hosted/National_Bridge_Inventory/FeatureServer/0'
f=J(nb+'?f=json'); print([x['name'] for x in f.get('fields',[])][:140])
E='x'
subprocess=__import__('subprocess'); print(subprocess.run('du -a data/raw/az',shell=True,capture_output=True,text=True).stdout)
