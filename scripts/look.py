import json,os,re,urllib.request,urllib.parse,time
os.makedirs('data/raw/tx',exist_ok=True)
def get(u,t=120,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (Digital Trucker Atlas)'}),timeout=t).read()
        except Exception as e: err=e; time.sleep(3)
    print('FAIL',u[:160],err); return b''
def J(u):
    try: return json.loads(get(u) or '{}')
    except Exception: print('BAD',u[:120]); return {}
T='https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services'
d=J(T+'?f=json'); N=[x['name'] for x in d.get('services',[])]; print('TXDOT',len(N),[x for x in N if re.search('truck|freight|bridge|clear|load|zone|rest|weigh|safety|height|weight|park|hazard|hazmat|ramp|tunnel|lane|inspect|restrict|turnpike|ferr',x,re.I)])
def item(i):
    m=J('https://www.arcgis.com/sharing/rest/content/items/%s?f=json'%i); print('ITEM',i,m.get('title'),m.get('type'),m.get('url'),m.get('owner')); return m
for i in ('924e24bf80fb4542a66bcf708c056250','0126e7969bfb4f6bb92b9b59091c1acb'):
    m=item(i)
    if 'Map' in (m.get('type') or ''):
        w=J('https://www.arcgis.com/sharing/rest/content/items/%s/data?f=json'%i)
        for l in w.get('operationalLayers',[])+w.get('tables',[]): print('  LAYER',l.get('title'),l.get('url'),l.get('itemId'))
seen=set()
for q in ('TxDOT load restricted bridges','TxDOT load zoned roads','TxDOT vertical clearances','TxDOT safety rest areas','TxDOT rest area','Texas weigh station DPS','Texas truck inspection border safety','TxDOT truck parking','TxDOT hazardous material route','TxDOT freight network','Houston truck route','Dallas truck route','San Antonio truck route','Austin truck route','Fort Worth truck route','El Paso truck route','Laredo truck route','Corpus Christi truck route','Lubbock truck route','Amarillo truck route','Arlington Texas truck route','Texas truck lane restriction','Galveston truck route','Brownsville truck route','McAllen truck route','Midland Odessa truck route','Waco truck route','Plano truck route','Irving truck route','Beaumont truck route','Texas runaway truck ramp'):
    for r in J('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' (type:"Feature Service" OR type:"Map Service")','num':15,'f':'json','bbox':'-107,25.8,-93.4,36.6'})).get('results',[]):
        if r['id'] not in seen and re.search('truck|freight|haz|weigh|rest|clear|load|bridge|inspect|ramp',r['title'],re.I): seen.add(r['id']); print(q[:22],'|',r['title'],'|',r['owner'],'|',r.get('url'))
for s in N:
    if re.search('Vertical_Clear|Load|Rest_Area|Safety_Rest|Weigh|Truck|Restrict',s,re.I):
        d=J(T+'/'+urllib.parse.quote(s)+'/FeatureServer?f=json')
        for l in d.get('layers',[])+d.get('tables',[]):
            u=T+'/'+urllib.parse.quote(s)+'/FeatureServer/%d'%l['id']
            print('\nLYR',s,l['id'],l['name'],J(u+'/query?where=1%3D1&returnCountOnly=true&f=json').get('count'),json.dumps((J(u+'/query?where=1%3D1&outFields=*&resultRecordCount=1&outSR=4326&f=geojson').get('features') or [{}])[0])[:1500])
open('data/raw/tx/ok.txt','w').write('ok')
