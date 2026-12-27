import json,urllib.request as r,urllib.parse as u,time,concurrent.futures as cf
UA={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}
P=json.load(open('scratch/ra.json'));H=['https://overpass-api.de/api/interpreter','https://overpass.private.coffee/api/interpreter','https://overpass.kumi.systems/api/interpreter']
A={};W={};bad=[]
def ask(q,t):
    d=json.load(r.urlopen(r.Request(H[t%3],data=u.urlencode({'data':q}).encode(),headers=UA),timeout=100))
    if 'remark' in d and 'error' in d['remark']:raise RuntimeError(d['remark'][:80])
    return d['elements']
for k in range(0,len(P),25):
    B=P[k:k+25]
    q='[out:json][timeout:80];('+''.join(f'nwr(around:900,{p[4][1]},{p[4][0]})[highway~"^(services|rest_area)$"];' for p in B)+')->.a;.a out tags bb center;('+''.join(f'way(around:350,{p[4][1]},{p[4][0]})[highway~"^(motorway|trunk|primary|secondary)$"];' for p in B)+');out tags geom;'
    for t in range(8):
        try:
            for e in ask(q,t):
                (W if e['tags'].get('highway') in('motorway','trunk','primary','secondary') else A)[e['type']+str(e['id'])]=e
            break
        except Exception as x:print(k,t,x,flush=True);time.sleep(10)
    else:bad.append(k)
    time.sleep(2)
for w in W.values():
    w['g']=[[round(a['lon'],6),round(a['lat'],6)] for a in w.pop('geometry')];w['tags']={a:b for a,b in w['tags'].items() if a in('ref','highway','oneway','name')};w.pop('nodes',None)
json.dump({'a':list(A.values()),'w':list(W.values()),'bad':bad},open('scratch/osm.json','w'),separators=(',',':'));print(len(A),len(W),bad)
