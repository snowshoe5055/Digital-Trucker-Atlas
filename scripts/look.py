"""Look only: truck route codes in NYC's street centerline file (NYC Open Data)."""
import json, urllib.request, urllib.parse, time
from collections import Counter
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
def get(u, t=120, **p):
    if p: u += '?' + urllib.parse.urlencode(p)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: return json.loads(r.read())
        except Exception as e: err = str(e)[:120]; time.sleep(2)
    return {'err': err}
for q in ('centerline', 'lion'):
    for r in get('https://api.us.socrata.com/api/catalog/v1', q=q, domains='data.cityofnewyork.us', search_context='data.cityofnewyork.us', limit=8).get('results', []): print(r['resource']['id'], r['resource']['name'], r['resource']['type'], r['resource'].get('data_updated_at'), [c for c in r['resource'].get('columns_field_name', []) if 'truck' in c])
for i in ('inkn-q76z', '3mf9-qshr'):
    m = get('https://data.cityofnewyork.us/api/views/%s.json' % i); print(i, m.get('name'), time.strftime('%Y-%m-%d', time.gmtime(m.get('rowsUpdatedAt') or 0)), [(c['fieldName'], (c.get('description') or '')[:300]) for c in m.get('columns', []) if 'truck' in c['fieldName'].lower()], json.dumps(m.get('metadata', {}).get('custom_fields', {}))[:300])
    tf = next((c['fieldName'] for c in m.get('columns', []) if 'truck' in c['fieldName'].lower()), None)
    if not tf: continue
    print(get('https://data.cityofnewyork.us/resource/%s.json' % i, **{'$select': '%s,count(*)' % tf, '$group': tf}))
    g = get('https://data.cityofnewyork.us/resource/%s.geojson' % i, 180, **{'$where': tf + ' is not null', '$limit': 200000}); F = g.get('features', []); print(len(F), F[0]['properties'] if F else str(g)[:300])
    if F: json.dump(g, open('data/raw/keno/cscl.geojson', 'w'), separators=(',', ':')); break
