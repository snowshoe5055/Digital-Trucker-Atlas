import json,os,time,urllib.parse,urllib.request
os.makedirs('data/raw/heights',exist_ok=True)
UA={'User-Agent':'Digital Trucker Atlas'}
have=set(os.listdir('data/raw/heights'))
ST='AL AR AZ CA CT DC DE FL GA IA ID IL IN KY LA MA MD ME MI MN MO MS NC NH NJ NY OH PA RI SC TN UT VA VT WA WI WV'.split()
FIPS=dict(AL='01',AR='05',AZ='04',CA='06',CT='09',DC='11',DE='10',FL='12',GA='13',IA='19',ID='16',IL='17',IN='18',KY='21',LA='22',MA='25',MD='24',ME='23',MI='26',MN='27',MO='29',MS='28',NC='37',NH='33',NJ='34',NY='36',OH='39',PA='42',RI='44',SC='45',TN='47',UT='49',VA='51',VT='50',WA='53',WI='55',WV='54')
SRV=['https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter']
def osm(s):
    q='[out:json][timeout:240];area["ISO3166-2"="US-%s"]["admin_level"="4"]->.a;way(area.a)["highway"]["maxheight"];out center tags;'%s
    for i in range(8):
        u=SRV[i%4]
        try:
            r=json.load(urllib.request.urlopen(urllib.request.Request(u,urllib.parse.urlencode({'data':q}).encode(),UA),timeout=260))
            if r['elements']: return [[e['id'],round(e['center']['lon'],6),round(e['center']['lat'],6),e['tags'].get('maxheight'),e['tags'].get('highway'),e['tags'].get('name',''),e['tags'].get('ref',''),e['tags'].get('source:maxheight','')] for e in r['elements'] if 'center' in e]
            print('  empty',s,u,r.get('remark'))
        except Exception as x: print('  fail',s,u,x); time.sleep(8)
def nbi(s):
    URL=os.environ.get('NBI') or 'https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0/query'
    out=[]
    while 1:
        p={'where':"STATE_CODE_001='%s' AND ((VERT_CLR_UND_REF_054A='H' AND VERT_CLR_UND_054B>0 AND VERT_CLR_UND_054B<5.2) OR (VERT_CLR_OVER_MT_053>0 AND VERT_CLR_OVER_MT_053<5.2))"%FIPS[s],'outFields':'OBJECTID,VERT_CLR_UND_REF_054A,VERT_CLR_UND_054B,VERT_CLR_OVER_MT_053,FEATURES_DESC_006A,FACILITY_CARRIED_007','outSR':4326,'f':'geojson','resultOffset':len(out),'resultRecordCount':300,'orderByFields':'OBJECTID'}
        for k in range(6):
          try: r=json.load(urllib.request.urlopen(urllib.request.Request(URL+'?'+urllib.parse.urlencode(p),headers=UA),timeout=120)); break
          except Exception as x: print('  retry',s,x); time.sleep(10)
        f=r.get('features',[]); out+=[[x['properties'].get(k) for k in p['outFields'].split(',')]+x['geometry']['coordinates'][:2] for x in f if x.get('geometry')]
        if not f: return out
for s in ST:  # second pass: what is missing
    for n,g in (('osm',osm),('nbi',nbi)):
        fn='%s_%s.json'%(n,s)
        if fn in have: continue
        try: r=g(s)
        except Exception as x: r=None; print('ERR',n,s,x)
        print(n,s,len(r) if r else r,flush=True)
        if r: json.dump(r,open('data/raw/heights/'+fn,'w'),separators=(',',':'))
