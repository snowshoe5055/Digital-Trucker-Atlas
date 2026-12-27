import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def raw(U,n=3):
    for t in range(n):
        try:return r.urlopen(r.Request(U,headers=UA),timeout=90).read()
        except Exception as e:print(U[:200],e,flush=True);time.sleep(3)
def go(U,n=3):
    b=raw(U,n)
    try:return json.loads(b) if b else None
    except ValueError:return None
q=lambda U,**k:go(U+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
out={}
L='https://gis.iowadot.gov/rams/rest/services/lrs/FeatureServer'
j=go(L+'?f=json') or {};out['rams']=[(l['id'],l['name']) for l in j.get('layers',[])+j.get('tables',[])]
out['truck']=go(L+'/82?f=json')
out['truckn']=q(L+'/82',returnCountOnly='true');out['truckrow']=q(L+'/82',outFields='*',resultRecordCount=3)
st=lambda f:json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}])
B='https://gis.iowadot.gov/agshost/rest/services/Bridges_Structures/Bridges_Structures/FeatureServer/0'
for g in ('NBI41','NBI41,NBI22','RESTRICTIONS','NBI1','NBI54A'):
    out['b-'+g]=[a['attributes'] for a in (q(B,groupByFieldsForStatistics=g,outStatistics=st(g)) or {}).get('features',[])]
F='OBJECTID,NBI1,NBI6,NBI7,NBI9,NBI8,NBI22,NBI41,NBI70,NBI5B,NBI5D,NBI10_FEET,NBI10_INCHES,NBI53_FEET,NBI53_INCHES,NBI54A,NBI54B_FEET,NBI54B_INCHES,VERTUNDERCLEAR_FEET,VERTUNDERCLEAR_INCHES,NBI16,NBI17,BRIDGE_ID,ROUTENAME,RESTRICTIONS,ACTUAL_TONS_3_3_STATE,ACTUAL_TONS_3S3_STATE,ACTUAL_TONS_4_STATE,ACTUAL_TONS_3_3_COUNTY,ACTUAL_TONS_3S3_COUNTY,ACTUAL_TONS_4_COUNTY,NBI90'
rows=[];off=0
while True:
    x=q(B,outFields=F,resultOffset=off,resultRecordCount=2000,orderByFields='OBJECTID');fs=(x or {}).get('features',[])
    rows+=[{**{k:v for k,v in f['attributes'].items() if v is not None},'c':[round(f['geometry'][z],5) for z in 'xy'] if f.get('geometry') else None} for f in fs];off+=len(fs)
    if not fs:break
print('bridges',len(rows));json.dump(rows,open('scratch/bridges.json','w'),separators=(',',':'))
find=[]
for t in ('"truck route" iowa','truck routes Des Moines Iowa','truck routes Cedar Rapids','truck routes Davenport Iowa','truck routes Sioux City','truck routes Council Bluffs','truck routes Waterloo Iowa','truck routes Dubuque','truck routes Ames Iowa','truck routes Iowa City','truck routes Ankeny','truck routes West Des Moines'):
    x=go('https://www.arcgis.com/sharing/rest/search?'+u.urlencode({'q':t+' AND (type:"Feature Service" OR type:"Map Service")','num':20,'f':'json'})) or {}
    find+=[(t,i['title'],i['owner'],i.get('url'),(i.get('snippet') or '')[:120],i.get('extent')) for i in x.get('results',[])]
out['find']=find
json.dump(out,open('scratch/look3.json','w'))
for s in ('321.285','321.297','321.457','321.463','321.456','321.471','321.473','321.474','321.442','321.477','321.476'):
    b=raw(f'https://www.legis.iowa.gov/docs/code/2027/{s}.pdf',2) or raw(f'https://www.legis.iowa.gov/docs/code/{s}.pdf',1)
    if b:open(f'scratch/c{s}.pdf','wb').write(b)
for n,m in (('embargo',1137),('springmap',1132)):
    b=raw(f'https://iowadot.gov/media/{m}/download')
    if b:open(f'scratch/{n}.pdf','wb').write(b)
for n,U in (('hf1132','https://www.legis.iowa.gov/docs/publications/iactc/91.2/CH1132.pdf'),('dsm','https://councildocs.dsm.city/ordinances/13984.pdf')):
    b=raw(U)
    if b:open(f'scratch/{n}.pdf','wb').write(b)
