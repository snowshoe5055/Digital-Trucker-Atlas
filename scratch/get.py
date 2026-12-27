import json,urllib.request as r,urllib.parse as u,time,math,collections
T0=time.time()
UA={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}
P=json.load(open('scratch/ra.json'));H=['https://overpass-api.de/api/interpreter','https://maps.mail.ru/osm/tools/overpass/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass.kumi.systems/api/interpreter']
L=open('scratch/log.txt','w')
def say(*a):print(*a,flush=True);print(*a,file=L,flush=True)
def ask(q,n=8):
    for t in range(n):
        if time.time()-T0>1700:return None
        a=time.time()
        try:
            d=json.load(r.urlopen(r.Request(H[t%4],data=u.urlencode({'data':q}).encode(),headers=UA),timeout=130))
            if 'error' in d.get('remark',''):raise RuntimeError(d['remark'][:80])
            say('ok',H[t%4][8:30],round(time.time()-a),len(d['elements']));return d['elements']
        except Exception as x:say('no',H[t%4][8:30],round(time.time()-a),str(x)[:80]);time.sleep(6)
A={};W={};miss=[]
C=collections.defaultdict(list)
for p in P:x,y=p[4];C[(math.floor(x/6)*6,math.floor(y/5)*5)].append(p)
for (x,y),B in sorted(C.items()):
    e=ask(f'[out:json][timeout:120][bbox:{y},{x},{y+5},{x+6}];nwr[highway~"^(services|rest_area)$"]->.a;.a out tags bb center;way[highway~"^(motorway|trunk|primary)$"](around.a:350);out tags geom;')
    if e is None:miss.append([x,y]);continue
    for o in e:(W if o['type']=='way' and o['tags']['highway'] in('motorway','trunk','primary') else A)[o['type']+str(o['id'])]=o
for w in W.values():
    w['g']=[[round(a['lon'],6),round(a['lat'],6)] for a in w.pop('geometry')];w['tags']={a:b for a,b in w['tags'].items() if a in('ref','highway','oneway')};w.pop('nodes',None);w.pop('bounds',None)
json.dump({'a':list(A.values()),'w':list(W.values()),'miss':miss},open('scratch/osm.json','w'),separators=(',',':'));say(len(A),len(W),miss,round(time.time()-T0));L.close()
