import json,os,re,time,urllib.parse,urllib.request
D='data/raw/ks/'; os.makedirs(D,exist_ok=True)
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
B='https://kanplan.ksdot.gov/arcgis_web_adaptor/rest/services'
c=js(B+'?f=json'); S=c.get('services',[])
for f in c.get('folders',[]): S+=js(B+'/'+f+'?f=json').get('services',[])
print(len(S),'services'); print(' '.join(s['name']+':'+s['type'][:3] for s in S))
WANT=re.compile(r'Vertical_Clear|Posted_Bridge|Restricted_Bridge|rest_?area|weigh|truck|freight|restrict|long_comb|turnpike|scale|parking|NHS|national_net|load',re.I)
done=set()
for s in S:
    if s['type'] not in('MapServer','FeatureServer') or s['name'] in done or not WANT.search(s['name']): continue
    done.add(s['name']); u='%s/%s/%s'%(B,s['name'],s['type']); m=js(u+'?f=json')
    for l in m.get('layers',[]):
        q=js('%s/%d?f=json'%(u,l['id'])); n=js('%s/%d/query'%(u,l['id']),{'where':'1=1','returnCountOnly':'true','f':'json'}).get('count')
        print('LAYER',s['name'],l['id'],l['name'],q.get('geometryType'),n,[f['name'] for f in q.get('fields') or []][:40])
        if n and n<6000: save('kp_%s_%d.json'%(s['name'].replace('/','_'),l['id']),layer('%s/%d'%(u,l['id'])))
for s in('State_Bridges','Non_State_Bridges'):
    for x in S:
        if x['name'].endswith('/'+s) and x['type']=='MapServer':
            q=js(B+'/'+x['name']+'/MapServer/0?f=json'); print('FIELDS',s,[f['name']+'|'+f['alias'] for f in q.get('fields',[])])
for q in('Wichita truck routes','Topeka truck routes','Kansas City Kansas truck routes','Wyandotte County truck route','Overland Park truck routes','Olathe truck routes','Salina truck routes','Lawrence Kansas truck routes','Johnson County Kansas truck','Lenexa truck routes','Hutchinson Kansas truck routes','Kansas truck restrictions','KDOT rest areas','KDOT truck parking','Kansas weigh station','Manhattan Kansas truck route','Sedgwick County posted bridges','Kansas bridge posting county'):
    r=js('https://www.arcgis.com/sharing/rest/search?'+urllib.parse.urlencode({'q':q+' (type:"Feature Service" OR type:"Map Service")','f':'json','num':8}))
    for x in r.get('results',[]): print('AGOL',q,'|',x['title'],'|',x['owner'],'|',x.get('url'))
N='https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0'
save('nbi.json',layer(N,"STATE_CODE_001='20' AND (OPEN_CLOSED_POSTED_041 IN ('K','P','R','B','D','E','G') OR (VERT_CLR_UND_REF_054A='H' AND VERT_CLR_UND_054B>0 AND VERT_CLR_UND_054B<4.9) OR (VERT_CLR_OVER_MT_053>0 AND VERT_CLR_OVER_MT_053<4.9))"))
SV=['https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter']
A='[out:json][timeout:240];area["ISO3166-2"="US-KS"]["admin_level"="4"]->.a;'
for n,q in {'osm_h':'nwr(area.a)["maxheight"];out center tags;','osm_w':'(way(area.a)["highway"][~"^maxweight"~"."];);out center tags;','osm_t':'(way(area.a)["highway"]["hgv"];way(area.a)["highway"][~"^hgv:"~"."];way(area.a)["highway"]["maxlength"];);out geom tags;','osm_stop':'(nwr(area.a)["highway"~"^(rest_area|services)$"];nwr(area.a)["amenity"="weighbridge"];nwr(area.a)["highway"="weigh_station"];);out center tags;'}.items():
    for i in range(6):
        r=raw(SV[i%3],{'data':A+q},260,1)
        try: e=json.loads(r)['elements']
        except Exception: e=[]
        if e: break
        time.sleep(6)
    print(n,len(e)); save(n+'.json',e)
b=raw('https://lawrenceks.gov/wp-content/uploads/2020/07/Truck_Routes_Map_2020.pdf')
if b: open(D+'lawrence.pdf','wb').write(b)
