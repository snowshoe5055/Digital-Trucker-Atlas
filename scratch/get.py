import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=3):
    for t in range(n):
        try:return json.loads(r.urlopen(r.Request(U,headers=UA),timeout=120).read())
        except Exception as e:print(U[:200],e,flush=True);time.sleep(4)
L='https://gis.iowadot.gov/rams/rest/services/lrs/FeatureServer/111/query?'
rows=[];off=0
while True:
    x=go(L+u.urlencode({'where':"EFFECTIVE_END_DATE IS NULL AND STRUCTURE_CODE IN ('2','A','B','C','D','E')",'outFields':'*','f':'json','outSR':4326,'resultOffset':off,'resultRecordCount':2000,'orderByFields':'OBJECTID','geometryPrecision':6}));fs=(x or {}).get('features',[])
    rows+=[{**{k:v for k,v in f['attributes'].items() if v is not None},'g':(f.get('geometry') or {}).get('paths')} for f in fs];off+=len(fs)
    if not fs or not (x.get('exceededTransferLimit') or len(fs)==2000):break
print(len(rows),str(x)[:200] if not rows else '');json.dump(rows,open('scratch/under.json','w'),separators=(',',':'))
