import json,urllib.request as r,urllib.parse as u,time,os
g=json.load(open('scratch/groups.json'))
H=['https://overpass-api.de/api/interpreter','https://overpass.kumi.systems/api/interpreter','https://overpass.private.coffee/api/interpreter']
out={}
for i,x in enumerate(g):
    lat=sum(s[2][1] for s in x)/len(x);lon=sum(s[2][0] for s in x)/len(x)
    q=f'[out:json][timeout:60];(way(around:2000,{lat},{lon})[railway];way(around:2000,{lat},{lon})[highway~"^(mo|tr|pr|se|te|un|re)"];way(around:2000,{lat},{lon})[man_made];);out tags geom;'
    for t in range(9):
        try:
            d=json.load(r.urlopen(r.Request(H[t%3],data=u.urlencode({'data':q}).encode(),headers={'User-Agent':'DigitalTruckerAtlas/1.0 (github.com/snowshoe5055/Digital-Trucker-Atlas)'}),timeout=90))
            if d['elements']: out[i]=d['elements'];break
        except Exception as e: print(i,t,e,flush=True)
        time.sleep(8)
    print(i,len(out.get(i,[])),flush=True);time.sleep(2)
json.dump(out,open('scratch/osm.json','w'),separators=(',',':'))
