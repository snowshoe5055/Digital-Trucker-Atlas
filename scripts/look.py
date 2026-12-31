"""Look only: road names around the Massachusetts bridges (OpenStreetMap)."""
import json, urllib.request, urllib.parse, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
P = json.load(open('scripts/ids.json')); out = {}; H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
for i in range(0, len(P), 120):
    q = '[out:json][timeout:120];(' + ''.join('way(around:35,%s,%s)[highway][highway!~"^(footway|path|cycleway|steps|pedestrian|corridor|proposed|construction)$"];' % tuple(p) for p in P[i:i + 120]) + ');out tags geom;'
    for k in range(10):
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request(H[k % 4], urllib.parse.urlencode({'data': q}).encode(), UA), timeout=140).read())
            if j.get('remark'): raise RuntimeError(j['remark'][:80])
            break
        except Exception as e: print(i, H[k % 4], str(e)[:80]); time.sleep(8); j = {'elements': []}
    for e in j['elements']: out[e['id']] = {'id': e['id'], 't': {a: b for a, b in e['tags'].items() if a in ('name', 'ref', 'highway', 'bridge', 'layer', 'maxheight', 'maxweight', 'oneway', 'access', 'tunnel')}, 'g': [(round(z['lon'], 6), round(z['lat'], 6)) for z in e['geometry']]}
    print(i, len(j['elements']), len(out)); time.sleep(3)
json.dump(list(out.values()), open('data/raw/ma/roads.json', 'w'), separators=(',', ':'))
