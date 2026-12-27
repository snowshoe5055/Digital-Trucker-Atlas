import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=3,data=None):
    for t in range(n):
        try:
            return json.loads(r.urlopen(r.Request(U,data=data,headers=UA),timeout=120).read())
        except Exception as e:print(U[:200],e,flush=True);time.sleep(4)
L='https://gis.iowadot.gov/rams/rest/services/lrs/FeatureServer/'
q=lambda i,**k:go(L+str(i)+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
def allrows(i,fields='*',where='1=1',geom=True,page=2000,**k):
    rows=[];off=0
    while True:
        x=q(i,outFields=fields,where=where,resultOffset=off,resultRecordCount=page,orderByFields='OBJECTID',returnGeometry=str(geom).lower(),**k);fs=(x or {}).get('features',[])
        rows+=fs;off+=len(fs)
        if not fs or not (x.get('exceededTransferLimit') or len(fs)==page):return rows
out={}
for i in (157,111,163,110,41,129):
    j=go(L+f'{i}?f=json') or {};out[f'{i}']={'desc':j.get('description'),'geom':j.get('geometryType'),'fields':[(f['name'],[(c['code'],c['name']) for c in ((f.get('domain') or {}).get('codedValues') or [])][:15]) for f in j.get('fields',[])],'n':q(i,returnCountOnly='true'),'rows':(q(i,outFields='*',resultRecordCount=3) or {}).get('features')}
json.dump(out,open('scratch/look4.json','w'))
t=allrows(82,'OBJECTID,ROUTE_ID,FROM_MEASURE,TO_MEASURE,EFFECTIVE_END_DATE,TRUCK_ROUTE',maxAllowableOffset='0.0002',geometryPrecision=5)
print('truck',len(t));json.dump(t,open('scratch/truck.json','w'),separators=(',',':'))
for i in (157,111,163):
    n=(out[str(i)]['n'] or {}).get('count',0)
    if n<40000:
        a=allrows(i);print(i,len(a));json.dump(a,open(f'scratch/s{i}.json','w'),separators=(',',':'))
