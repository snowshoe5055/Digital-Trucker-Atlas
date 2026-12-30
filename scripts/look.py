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

z=layer(G+'/Highway_Mile_Markers/FeatureServer/0',"RouteID IN ('77','2','30','136','81','20','6','275')"); save('mm.json',z); print('MM',len(z),str([f['properties'] for f in z[:3]]))
