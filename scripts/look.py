"""Look only: Newark NJ streets, and East Mountain Road in Westfield MA (OpenStreetMap)."""
import json, urllib.request, urllib.parse, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter']
Q = {'newark': 'way["highway"~"^(motorway|trunk|primary|secondary|tertiary|unclassified|residential|service|living_street)(_link)?$"](40.67,-74.26,40.80,-74.10);',
     'westfield': '(way["highway"](42.130,-72.705,42.142,-72.694);way["railway"](42.130,-72.705,42.142,-72.694););'}
import os; os.makedirs('data/raw/nwk', exist_ok=True)
for n, q in Q.items():
    for k in range(12):
        try:
            j = json.loads(urllib.request.urlopen(urllib.request.Request(H[k % 4], urllib.parse.urlencode({'data': '[out:json][timeout:150];' + q + 'out tags geom;'}).encode(), UA), timeout=170).read())
            if j.get('remark') or not j['elements']: raise RuntimeError(str(j.get('remark'))[:80])
            break
        except Exception as e: print(n, H[k % 4], str(e)[:80]); time.sleep(8)
    out = [{'id': e['id'], 't': e['tags'], 'g': [(round(z['lon'], 6), round(z['lat'], 6)) for z in e['geometry']]} for e in j['elements']]
    print(n, len(out)); json.dump(out, open('data/raw/nwk/%s.json' % n, 'w'), separators=(',', ':')); time.sleep(3)
