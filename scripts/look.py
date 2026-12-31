"""Look only: is NYC's open truck route file newer than the October 2026 change; SCDOT and MassDOT low bridges."""
import json, urllib.request, urllib.parse, time, re
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
def get(u, t=60, raw=False, **p):
    if p: u += '?' + urllib.parse.urlencode(p)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: b = r.read(); return b if raw else json.loads(b)
        except Exception as e: err = str(e)[:120]; time.sleep(2)
    return b'' if raw else {'err': err}
day = lambda s: time.strftime('%Y-%m-%d', time.gmtime(s or 0))
m = get('https://data.cityofnewyork.us/api/views/jjja-shxy.json')
print('NYC', m.get('name'), 'rows', day(m.get('rowsUpdatedAt')), 'view', day(m.get('viewLastModified')), 'pub', day(m.get('publicationDate')), m.get('err'))
print(json.dumps(m.get('metadata', {}).get('custom_fields', {}))[:700]); print((m.get('description') or '')[:500])
n = get('https://data.cityofnewyork.us/resource/jjja-shxy.geojson', 120, **{'$limit': 100000}); F = n.get('features', []); print('features now', len(F)); print(F[0]['properties'] if F else n)
json.dump(n, open('data/raw/keno/nyc.geojson', 'w'))
open('data/raw/keno/nyc-changes.pdf', 'wb').write(get('https://www.nyc.gov/html/dot/downloads/pdf/truck-route-network-redesign-changes-2026.pdf', raw=True))
for name, q in (('SC', 'BRI_LOW_CLEARANCE owner:gallowayra_SCDOT'), ('MA', '(title:"Bridges" OR title:"MassDOT Bridges") AND (owner:MassDOT* OR orgid:hGdibHYSPO59RG1h)'), ('MA2', 'massdot bridges type:"Feature Service"')):
    for r in get('https://www.arcgis.com/sharing/rest/search', q=q, num=12, f='json').get('results', []): print(name, r['title'], '|', r['owner'], '|', r['type'], '|', day(r['modified'] / 1000), '|', re.sub('<[^>]+>', ' ', r.get('licenseInfo') or '')[:160], '|', r.get('url'))
u = 'https://services1.arcgis.com/VaY7cY9pvUYUP1Lf/arcgis/rest/services/BRI_LOW_CLEARANCE/FeatureServer'
m = get(u, f='json'); print('SC layers', m.get('layers'), m.get('copyrightText'), m.get('serviceDescription'))
for l in m.get('layers', []):
    g = get(u + '/%d/query' % l['id'], where='1=1', outFields='*', outSR=4326, f='geojson'); f = g.get('features', []); print(l['name'], len(f), f[0]['properties'] if f else g); json.dump(g, open('data/raw/keno/sc_%d.geojson' % l['id'], 'w'))
for u in ('https://gis.atlantaga.gov/dpcd/rest/services/OpenData/MapServer/6', 'http://gis.atlantaga.gov/dpcd/rest/services/OpenData/MapServer?f=json'): print(u, str(get(u, 20, f='json'))[:300])
