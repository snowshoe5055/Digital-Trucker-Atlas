import json,urllib.request as r,urllib.parse as u,time
UA={'User-Agent':'Mozilla/5.0 (compatible; DigitalTruckerAtlas/1.0; +https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
def go(U,n=3):
    for t in range(n):
        try:return json.loads(r.urlopen(r.Request(U,headers=UA),timeout=90).read())
        except Exception as e:print(U[:200],e,flush=True);time.sleep(3)
A='https://services.arcgis.com/8lRhdTsQyJpO52F1/ArcGIS/rest/services/';G='https://gis.iowadot.gov/agshost/rest/services/'
q=lambda U,**k:go(U+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
out={}
for x in ('Bridges_Structures/Bridges_Structures/FeatureServer/0','Bridges_Structures/Bridges_Structures_SNBI/FeatureServer/0'):
    j=go(G+x+'?f=json') or {}
    s=q(G+x,outFields='*',resultRecordCount=4)
    out[x]={'j':{k:j.get(k) for k in('name','description','copyrightText','maxRecordCount')},'n':q(G+x,returnCountOnly='true'),'fields':[(f['name'],f['alias'],[(c['code'],c['name']) for c in ((f.get('domain') or {}).get('codedValues') or [])][:40]) for f in j.get('fields',[])],'rows':[a['attributes'] for a in (s or {}).get('features',[])]}
S=A+'Sign_View/FeatureServer/0'
st=json.dumps([{'statisticType':'count','onStatisticField':'OBJECTID','outStatisticFieldName':'n'}])
for f in ('MUTCD_FED','MUTCD_IOWA','SUBCATEGORY'):
    out['stat-'+f]=[a['attributes'] for a in (q(S,groupByFieldsForStatistics=f,outStatistics=st) or {}).get('features',[])]
W="UPPER(MESSAGE) LIKE '%TRUCK%' OR UPPER(MESSAGE) LIKE '%TONS%' OR UPPER(MESSAGE) LIKE '% TON%' OR UPPER(MESSAGE) LIKE '%WEIGHT%' OR UPPER(MESSAGE) LIKE '%EMBARGO%' OR UPPER(MESSAGE) LIKE '%CLEARANCE%' OR UPPER(MESSAGE) LIKE '%HAZ%' OR SUBCATEGORY='Overhead Low Clearance' OR MUTCD_FED LIKE 'W12%' OR MUTCD_FED LIKE 'R12%' OR MUTCD_FED LIKE 'R14%' OR MUTCD_FED LIKE 'R5-2%' OR MUTCD_IOWA LIKE 'W12%' OR MUTCD_IOWA LIKE 'R12%' OR UPPER(DESCRIPTION) LIKE '%TRUCK%' OR UPPER(DESCRIPTION) LIKE '%WEIGHT%' OR UPPER(DESCRIPTION) LIKE '%CLEARANCE%' OR UPPER(DESCRIPTION) LIKE '%LOAD%'"
rows=[];off=0
while True:
    j=q(S,where=W,outFields='OBJECTID,SIGNTYPE,SUBCATEGORY,MUTCD_IOWA,MUTCD_FED,MESSAGE,DESCRIPTION,REMARKS,COMMENTS,STATUS,DATEINSTALLED,SIGNFACEDIRECTION,GLOBALID_REL',resultOffset=off,resultRecordCount=1000,orderByFields='OBJECTID')
    fs=(j or {}).get('features',[]);rows+=[{**f['attributes'],'c':[round(f['geometry']['x'],5),round(f['geometry']['y'],5)] if f.get('geometry') else None} for f in fs];off+=len(fs)
    if not fs or not j.get('exceededTransferLimit'):break
print('signs',len(rows));json.dump(rows,open('scratch/signs.json','w'),separators=(',',':'))
json.dump(out,open('scratch/look2.json','w'))
