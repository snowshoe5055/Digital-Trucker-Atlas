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

P='https://gis.ne.gov/portal/sharing/rest/'
for it in ('2b0d57ee88fb40c68e1060187d792da3','061c81dd136842c3b185c08325e62fef'):
    x=js(P+'content/items/'+it+'?f=json'); print('ITEM',it,x.get('title'),x.get('type'),x.get('url'),'LIC',re.sub('<[^>]+>','',x.get('licenseInfo') or '')[:900],'ACC',x.get('accessInformation'),'|',re.sub('<[^>]+>','',x.get('description') or '')[:900])
    if x.get('url') and 'rest/services' in x['url']:
        u=re.sub(r'/\d+$','',x['url']); info(u,'posted')
r=js(P+'search?'+urllib.parse.urlencode({'q':'bridge OR truck OR weigh OR restriction OR clearance','f':'json','num':100}))
for x in r.get('results',[]): print('PORT',x['title'],'|',x['type'],'|',x['owner'],'|',x.get('url'))
d=raw(P+'content/items/061c81dd136842c3b185c08325e62fef/data?f=json') or b''
print('APPURL',sorted(set(re.findall(rb'https://[^"\\ ]+(?:rest/services|items)[^"\\ ]*',d)))[:20]); print('APPITEMS',sorted(set(re.findall(rb'"itemId":"([0-9a-f]{32})"',d))))
for m in sorted(set(re.findall(rb'"itemId":"([0-9a-f]{32})"',d))):
    m=m.decode(); x=js(P+'content/items/'+m+'?f=json'); print('SUB',m,x.get('title'),x.get('type'),x.get('url'))
    w=raw(P+'content/items/'+m+'/data?f=json') or b''
    for u in sorted(set(re.findall(rb'"url":"([^"]+rest/services[^"]+)"',w))): print('SUBURL',m,u.decode())
info('https://services1.arcgis.com/tIBLyYZX96jUntYm/arcgis/rest/services/Truck_Routes_Viewer_Layer/FeatureServer','omahav')
info(G+'/Highways/FeatureServer','hwy')
