"""Look only: newer NYC truck route layers from city accounts, compared with the open data file of March 2026."""
import json, urllib.request, urllib.parse, time, re
from collections import Counter
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
def get(u, t=60, **p):
    if p: u += '?' + urllib.parse.urlencode(p)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u.replace(' ', '%20'), headers=UA), timeout=t) as r: return json.loads(r.read())
        except Exception as e: err = str(e)[:120]; time.sleep(2)
    return {'err': err}
day = lambda s: time.strftime('%Y-%m-%d', time.gmtime((s or 0) / 1000))
seen = {}
for q in ('truck route owner:pdrew2_NYCDOT', 'truck owner:mocej.nyc.data', 'title:"truck route" owner:*NYCDOT*', 'LION truck route NYC DOT', 'NYC truck routes 2026', 'title:"NYC Truck" ', 'owner:DCP_Regional truck'):
    for r in get('https://www.arcgis.com/sharing/rest/search', q=q, num=40, sortField='modified', sortOrder='desc', f='json').get('results', []):
        if re.search('truck|lion', r['title'], re.I) and r['modified'] > 1767225600000 and r['type'] in ('Feature Service', 'Map Service', 'Web Map', 'Web Mapping Application', 'Dashboard', 'Web Experience'): seen[r['id']] = r
for i, r in seen.items(): print(i, '|', r['title'], '|', r['owner'], '|', r['type'], '|', day(r['modified']), '|', re.sub('<[^>]+>', ' ', r.get('licenseInfo') or '')[:120], '|', (r.get('snippet') or '')[:160], '|', r.get('url'))
for i, r in seen.items():
    if not re.search('NYCDOT|mocej|DCP|jsapi', r['owner']) or not r.get('url'): continue
    m = get(r['url'], f='json')
    for l in m.get('layers', [])[:4]:
        u = r['url'] + '/%d' % l['id']; k = get(u, f='json'); n = get(u + '/query', where='1=1', returnCountOnly='true', f='json').get('count')
        print('##', r['title'], r['owner'], l['name'], n, 'data edit', day((k.get('editingInfo') or {}).get('dataLastEditDate')), [f['name'] for f in k.get('fields', [])][:60])
        fl = [f['name'] for f in k.get('fields', []) if re.search('route|truck|type|status|change|add|remov|reg|date', f['name'], re.I)]
        for f in fl[:14]:
            c = get(u + '/query', where='1=1', groupByFieldsForStatistics=f, outStatistics=json.dumps([{'statisticType': 'count', 'onStatisticField': k.get('objectIdField') or 'OBJECTID', 'outStatisticFieldName': 'n'}]), f='json').get('features', [])
            if 0 < len(c) < 26: print('   ', f, [(x['attributes'].get(f), x['attributes'].get('n') or x['attributes'].get('N')) for x in c])
        if n and n < 60000:
            F = []
            step = min(k.get('maxRecordCount') or 1000, 2000)
            for off in range(0, n, step): F += get(u + '/query', 90, where='1=1', outFields='*', outSR=4326, f='geojson', resultOffset=off, resultRecordCount=step, geometryPrecision=5).get('features') or []
            json.dump({'type': 'FeatureCollection', 'features': F}, open('data/raw/keno/ny_%s_%d.geojson' % (i[:6], l['id']), 'w'), separators=(',', ':')); print('   saved', len(F), i[:6], l['id'])
