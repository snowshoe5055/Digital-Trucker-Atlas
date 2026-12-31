"""Look only: DeKalb County GA truck route layers and Municode section 17-361."""
import json, urllib.request, urllib.parse, os, subprocess
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
os.makedirs('data/raw/dek', exist_ok=True)
def get(u, q=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), headers=UA), timeout=90).read()
seen = {}
for t in ('dekalb truck route', 'dekalb county truck', 'stonecrest truck', 'stonecrest freight', 'dekalb truck restriction', 'tucker truck route'):
    try:
        for r in json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 60, 'q': t + ' (type:"Feature Service" OR type:"Map Service")'}))['results']:
            seen[r['id']] = r
    except Exception as e: print(t, e)
n = 0
for i, r in seen.items():
    print(i, '|', r['title'], '|', r['owner'], '|', r.get('extent'), '|', (r.get('licenseInfo') or '')[:200].replace('\n', ' '), '|', r.get('url'))
    e = r.get('extent') or [[0, 0], [0, 0]]
    if r.get('url') and (-84.6 < e[0][0] < -83.8 or 'dekalb' in (r['title'] + r['owner']).lower() or 'stonecrest' in (r['title'] + r['owner']).lower()):
        try:
            for l in json.loads(get(r['url'], {'f': 'json'})).get('layers', []):
                if 'truck' in l['name'].lower() or 'freight' in l['name'].lower() or 'truck' in r['title'].lower():
                    d = json.loads(get('%s/%s' % (r['url'], l['id']), {'f': 'json'}))
                    g = get('%s/%s/query' % (r['url'], l['id']), {'f': 'geojson', 'where': '1=1', 'outFields': '*', 'outSR': 4326})
                    open('data/raw/dek/%s_%s.geojson' % (i[:8], l['id']), 'wb').write(g); json.dump(r, open('data/raw/dek/%s_item.json' % i[:8], 'w'))
                    print('   LAYER', l['name'], d.get('geometryType'), len(g), [f['name'] for f in d.get('fields', [])], d.get('editingInfo'), d.get('copyrightText'))
        except Exception as x: print('   ', x)
