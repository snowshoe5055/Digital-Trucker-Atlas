"""Look only: Seminole County FL truck signs, and roads around them."""
import json, urllib.request, urllib.parse, os, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
os.makedirs('data/raw/sem', exist_ok=True)
def get(u, q=None, post=None, t=170):
    return json.loads(urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read())
U = 'https://services3.arcgis.com/n4VF6lyYfB5kizho/arcgis/rest/services/'
json.dump(get('https://www.arcgis.com/sharing/rest/content/items/315c4f539b2f40e18accdfbb64780ffb', {'f': 'json'}), open('data/raw/sem/item.json', 'w'))
d = get(U + 'truck_restrictions/FeatureServer/0', {'f': 'json'}); json.dump(d, open('data/raw/sem/layer.json', 'w'))
g = get(U + 'truck_restrictions/FeatureServer/0/query', {'f': 'geojson', 'where': '1=1', 'outFields': '*', 'outSR': 4326}); json.dump(g, open('data/raw/sem/signs.geojson', 'w')); print(len(g['features']))
for s in get(U, {'f': 'json'})['services']:
    if any(w in s['name'].lower() for w in ('sign', 'truck', 'traffic', 'bridge', 'clear', 'freight', 'weight')): print(s['name'], s['type'])
P = [f['geometry']['coordinates'] for f in g['features'] if f['geometry']]
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
q = '[out:json][timeout:150];(' + ''.join('way(around:45,%.6f,%.6f)[highway][highway!~"^(footway|path|cycleway|steps|pedestrian|proposed|construction)$"];' % (p[1], p[0]) for p in P) + ');out tags geom;'
for k in range(12):
    try:
        j = get(H[k % 3], post={'data': q})
        if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
        break
    except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
json.dump([{'id': e['id'], 't': e['tags'], 'g': [(z['lon'], z['lat']) for z in e['geometry']]} for e in j['elements']], open('data/raw/sem/roads.json', 'w')); print(len(j['elements']))
