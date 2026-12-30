import json,os,re,time,urllib.parse,urllib.request
D='data/raw/co/'; os.makedirs(D,exist_ok=True)
UA={'User-Agent':'Digital Trucker Atlas'}
def raw(u,d=None,t=60,n=3):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u,urllib.parse.urlencode(d).encode() if d else None,UA),timeout=t).read()
        except Exception as x: e=x; time.sleep(4)
    print('  ERR',u[:150],e); return None
def js(u,d=None,t=60):
    r=raw(u,d,t)
    try: return json.loads(r) if r else {}
    except Exception: print('  notjson',u[:120],r[:80]); return {}
def save(n,o): json.dump(o,open(D+n,'w'),separators=(',',':'))
def layer(u,where='1=1',extra=None):
    out=[];ids=js(u+'/query',{'where':where,'returnIdsOnly':'true','f':'json'}).get('objectIds') or []
    for i in range(0,len(ids),200):
        r=js(u+'/query',{'objectIds':','.join(map(str,ids[i:i+200])),'outFields':'*','outSR':4326,'geometryPrecision':6,'f':'geojson',**(extra or {})}); out+=r.get('features',[])
    print('  got',u[-60:],len(out),'of',len(ids),flush=True); return out
ORG='https://services.arcgis.com/yzB9WM8W0BO3Ql7d/ArcGIS/rest/services'
S=js(ORG+'?f=json').get('services',[]); print(len(S),'services'); print(' | '.join(s['name'] for s in S))
W=re.compile(r'bridge|weight|restrict|clearance|height|vertical|truck|freight|lvc|chain|runaway|port_?of|weigh|rest_?area|hazmat|length|oversize|osow|pilot|summer|parking|tunnel|grade',re.I)
for s in S:
    if not W.search(s['name']) or s['type']!='FeatureServer': continue
    u=ORG+'/'+s['name']+'/FeatureServer'
    for l in (js(u+'?f=json').get('layers') or []):
        q=js('%s/%d?f=json'%(u,l['id'])); n=js('%s/%d/query'%(u,l['id']),{'where':'1=1','returnCountOnly':'true','f':'json'}).get('count')
        print('LAYER',s['name'],l['id'],l['name'],q.get('geometryType'),n,time.strftime('%Y-%m-%d',time.gmtime(((q.get('editingInfo') or {}).get('dataLastEditDate') or (q.get('editingInfo') or {}).get('lastEditDate') or 0)/1000)),[f['name'] for f in q.get('fields') or []][:26])
        if n and n<4000: save('%s_%d.json'%(s['name'],l['id']),layer('%s/%d'%(u,l['id'])))
b=raw('https://docs.google.com/spreadsheets/d/1W-18efEobtNCKjJRJKs0AjcNqcDA22ATaGA2Ql0GC8A/export?format=csv')
if b: open(D+'restrictions.csv','wb').write(b); print('sheet',len(b))
for n,x in {'mtn':'https://freight.colorado.gov/sites/freight/files/documents/CDOT_MountainRulesChainLaw_4Pager_Website.pdf','legal':'https://freight.colorado.gov/sites/g/files/lrnvjt896/files/documents/CDOT%20FYI%20Legal%20Load%20and%20Permit%20Info_0.pdf'}.items():
    b=raw(x,n=1)
    if b: open(D+n+'.pdf','wb').write(b)
SV=['https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter']
A='[out:json][timeout:240];area["ISO3166-2"="US-CO"]["admin_level"="4"]->.a;'
for n,q in {'osm_h':'nwr(area.a)["maxheight"];out center tags;','osm_w':'(way(area.a)["highway"][~"^maxweight"~"."];);out center tags;','osm_t':'(way(area.a)["highway"]["hgv"];way(area.a)["highway"][~"^hgv:"~"."];way(area.a)["highway"]["maxlength"];);out geom tags;','osm_stop':'(nwr(area.a)["highway"~"^(rest_area|services)$"];nwr(area.a)["amenity"="weighbridge"];nwr(area.a)["highway"="weigh_station"];);out center tags;'}.items():
    for i in range(6):
        r=raw(SV[i%3],{'data':A+q},260,1)
        try: e=json.loads(r)['elements']
        except Exception: e=[]
        if e: break
        time.sleep(6)
    print(n,len(e)); save(n+'.json',e)
