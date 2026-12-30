s=open('scripts/look1.py').read(); exec(s[:s.index("ORG='https")])
G='https://gis.ne.gov/Enterprise/rest/services'
def info(u,tag,get=True,where='1=1',mx=30000):
    for l in (js(u+'?f=json').get('layers') or []):
        q=js('%s/%d?f=json'%(u,l['id'])); n=js('%s/%d/query'%(u,l['id']),{'where':where,'returnCountOnly':'true','f':'json'}).get('count')
        ed=((q.get('editingInfo') or {}).get('dataLastEditDate') or (q.get('editingInfo') or {}).get('lastEditDate') or 0)/1000
        print('LAYER',tag,l['id'],l['name'],q.get('geometryType'),n,time.strftime('%Y-%m-%d',time.gmtime(ed)),(q.get('copyrightText') or '')[:150],'|',re.sub('<[^>]+>','',q.get('description') or '')[:250])
        print('FIELDS',tag,l['id'],[(f['name'],(f.get('alias') or '')[:28]) for f in q.get('fields') or []])
        if get and n and n<mx:
            z=layer('%s/%d'%(u,l['id']),where); save('%s_%d.json'%(tag,l['id']),z); print('ROW',tag,str([f['properties'] for f in z[:2]])[:1500])

E='https://gis.ne.gov/dot/rest/services/'
for n in ('PostedBridgesDOT','ClosedBridgesDOT'):
    info(E+n+'/MapServer',n)
info(E+'TruckParkingUtilizationDOT/FeatureServer','parking')
for n in ('PostedBridgesDOT','ClosedBridgesDOT'):
    x=js(E+n+'/MapServer/info/iteminfo?f=json'); print('INFO',n,str(x)[:1500]); x=js(E+n+'/MapServer?f=json'); print('SVC',n,x.get('serviceDescription'),x.get('copyrightText'),x.get('description'),x.get('documentInfo'))
r=js('https://gis.ne.gov/portal/sharing/rest/search?'+urllib.parse.urlencode({'q':'title:PostedBridgesDOT OR title:ClosedBridgesDOT','f':'json','num':10}))
for x in r.get('results',[]): print('LIC',x['title'],x['type'],re.sub('<[^>]+>','',x.get('licenseInfo') or '')[:800],x.get('accessInformation'),re.sub('<[^>]+>','',x.get('description') or '')[:900])
