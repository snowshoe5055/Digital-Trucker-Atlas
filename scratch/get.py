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
A='https://services.arcgis.com/qWbGMYB49y8mLbRt/arcgis/rest/services/';M='https://webgis.dot.state.mn.us/65agsf1/rest/services/'
q=lambda U,**k:go(U+'/query?'+u.urlencode({'where':'1=1','f':'json','outSR':4326,**k}))
out={}
for U in (M+'sdw_infra/BRIDGES/FeatureServer/0',M+'sdw_infra/REST_AREAS/FeatureServer/0',M+'sdw_incdt/NATL_TRUCK_NETWORK/FeatureServer/0',A+'Current_Load_Limits_(hosted)_view/FeatureServer',A+'Exceptions_view/FeatureServer',A+'Frost_Zones_view/FeatureServer','https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/Truck_Routes/FeatureServer','https://services.arcgis.com/sLe4VrKqV1JxToKz/arcgis/rest/services/MnDOT_Truck_Parking_Data_with_Attachments/FeatureServer'):
    j=go(U+'?f=json') or {}
    for L in ([U] if U[-2:]=='/0' else [U+'/%d'%l['id'] for l in j.get('layers',[])]):
        m=j if L==U else go(L+'?f=json') or {}
        out[L]={'name':m.get('name'),'copy':m.get('copyrightText'),'desc':(m.get('description') or '')[:900],'geom':m.get('geometryType'),'n':q(L,returnCountOnly='true'),'edit':(m.get('editingInfo') or {}).get('lastEditDate'),'fields':[(f['name'],f.get('alias'),[(c['code'],c['name']) for c in ((f.get('domain') or {}).get('codedValues') or [])][:20]) for f in m.get('fields',[])],'rows':[f['attributes'] for f in (q(L,outFields='*',resultRecordCount=4,returnGeometry='false') or {}).get('features',[])]}
B=M+'sdw_infra/BRIDGES/FeatureServer/0'
rows=[];off=0
while True:
    x=q(B,outFields='*',resultOffset=off,resultRecordCount=1000,orderByFields='OBJECTID');fs=(x or {}).get('features',[])
    rows+=[{**{k:v for k,v in f['attributes'].items() if v not in(None,'')},'c':[round(f['geometry'][z],5) for z in 'xy'] if f.get('geometry') and 'x' in f['geometry'] else None} for f in fs];off+=len(fs)
    if not fs:break
print('bridges',len(rows));json.dump(rows,open('scratch/bridges.json','w'),separators=(',',':'))
out['rest']=q(M+'sdw_infra/REST_AREAS/FeatureServer/0',outFields='*')
json.dump(out,open('scratch/look.json','w'))
for n,U in [('weigh.html','https://www.dot.mn.gov/cvo/weigh-stations.html'),('book.html','https://www.dot.state.mn.us/cvo/mntruckbook/index.html'),('stp.pdf','https://www.stpaul.gov/sites/default/files/public-works/2026dtbridgemap34x22.pdf'),('ll.html','https://www.dot.state.mn.us/loadlimits/index.html'),('commons.html','https://gisdata.mn.gov/dataset?q=truck'),('sec4.pdf','https://www.dot.state.mn.us/cvo/mntruckbook/2022/section-04.pdf')]+[('book%02d.pdf'%i,'https://www.dot.state.mn.us/cvo/mntruckbook/section-%02d.pdf'%i) for i in range(1,9)]+[(f's{s}.html','https://www.revisor.mn.gov/statutes/cite/'+s) for s in ('169.80','169.81','169.824','169.826','169.87','169.14','169.18','169.832','169.85','169.72')]:
    b=raw(U)
    if b:open('scratch/'+n,'wb').write(b)
sp=[]
for x in ('St Paul truck route','Saint Paul truck routes','stpaul low clearance bridges','Duluth truck route','truck route Hennepin','truck route Bloomington','truck route Rochester MN','truck route St Cloud','Minneapolis bridge clearance','Minneapolis truck restriction','Minnesota posted roads tonnage','county road weight limits Minnesota','axle weight limit Minnesota county'):
    j=go('https://www.arcgis.com/sharing/rest/search?'+u.urlencode({'q':'('+x+') AND type:"Feature Service"','num':25,'f':'json'})) or {}
    sp+=[(i['title'],i['owner'],i.get('url'),(i.get('snippet') or '')[:120],i.get('extent')) for i in j.get('results',[])]
json.dump(sp,open('scratch/more.json','w'))
