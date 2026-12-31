"""Look only: MassDOT's statewide bridge layer (clearances, weight postings) and the height/weight signs OpenStreetMap has in Massachusetts."""
import json, urllib.request, urllib.parse, time, re, os
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
def get(u, t=40, data=None, tries=3, **p):
    if p: u += '?' + urllib.parse.urlencode(p)
    err = ''
    for i in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(u.replace(' ', '%20'), headers=UA, data=data), timeout=t) as r: return json.loads(r.read())
        except Exception as e: err = str(e)[:120]; time.sleep(3)
    return {'err': err}
clean = lambda s: re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', s or '')).strip()
day = lambda s: time.strftime('%Y-%m-%d', time.gmtime((s or 0) / 1000))
cand = {}
for q in ('MassDOT Bridges type:"Feature Service"', 'title:"Bridges" owner:*MassDOT*', 'massdot bridge clearance', 'massachusetts bridges underClearanceM', 'title:"MassDOT Bridges"'):
    for r in get('https://www.arcgis.com/sharing/rest/search', q=q, num=30, f='json').get('results', []):
        if re.search('bridge', r['title'], re.I) and re.search('mass|geodot', (r.get('owner') or '') + ' ' + (r.get('url') or '') + ' ' + r['title'], re.I) and r['id'] not in cand:
            cand[r['id']] = r; print('ITEM', r['id'], '|', r['title'], '|', r['owner'], '|', r['type'], '|', day(r['modified']), '|', r.get('url'), '| LIC', clean(r.get('licenseInfo'))[:500], '|', (r.get('snippet') or '')[:200])
urls = [r['url'] for r in cand.values() if r.get('url') and 'Server' in r['url']]
for root in ('https://gis.massdot.state.ma.us/arcgis/rest/services', 'https://gisstg.massdot.state.ma.us/arcgis/rest/services', 'https://gisprod.massdot.state.ma.us/arcgis/rest/services'):
    for f in ('', '/Assets', '/Structures', '/Bridges'):
        m = get(root + f, 20, tries=1, f='json'); S = m.get('services', [])
        print('ROOT', root + f, m.get('err') or m.get('error') or '', m.get('folders'), [s['name'] for s in S if re.search('bridge|clear|struct|post', s['name'], re.I)])
        urls += [root + '/' + s['name'] + '/' + s['type'] for s in S if re.search('bridge|clear', s['name'], re.I)]
best = None; seen = set()
for u in urls:
    if u in seen: continue
    seen.add(u); m = get(u, 25, tries=1, f='json')
    for l in ([{'id': int(u.rsplit('/', 1)[1])}] if re.search(r'/\d+$', u) else m.get('layers', []))[:12]:
        b = re.sub(r'/\d+$', '', u) + '/%d' % l['id']; k = get(b, 25, tries=1, f='json'); n = get(b + '/query', 25, tries=1, where='1=1', returnCountOnly='true', f='json').get('count'); F = [x['name'] for x in k.get('fields') or []]
        print('LAYER', b, k.get('name'), n, 'max', k.get('maxRecordCount'), 'edit', day((k.get('editingInfo') or {}).get('dataLastEditDate')), clean(k.get('copyrightText'))[:80], F[:60])
        if n and 'underClearanceM' in F and (best is None or n > best[1]): best = (b, n, k.get('maxRecordCount') or 1000, k.get('objectIdField') or 'OBJECTID')
os.makedirs('data/raw/ma', exist_ok=True)
if best:
    b, n, step, oid = best; F = []
    for off in range(0, n, min(step, 1000)):
        F += get(b + '/query', 90, where='1=1', outFields='*', outSR=4326, f='geojson', orderByFields=oid, resultOffset=off, resultRecordCount=min(step, 1000)).get('features') or []
    print('BEST', best, len(F)); json.dump({'type': 'FeatureCollection', 'features': F}, open('data/raw/ma/bridges.geojson', 'w'), separators=(',', ':'))
Q = '[out:json][timeout:150];area["ISO3166-2"="US-MA"]->.a;(way(area.a)[highway][maxheight];node(area.a)[maxheight];way(area.a)[highway]["maxheight:physical"];way(area.a)[highway]["maxheight:signed"];way(area.a)[highway][maxweight];way(area.a)[highway]["maxweight:hgv"];);out tags geom;'
for h in ('https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter', 'https://overpass.kumi.systems/api/interpreter') * 2:
    j = get(h, 170, tries=1, data=urllib.parse.urlencode({'data': Q}).encode()); print('OSM', h, len(j.get('elements', [])), j.get('err', ''))
    if j.get('elements'): json.dump(j['elements'], open('data/raw/ma/osm.json', 'w'), separators=(',', ':')); break
    time.sleep(8)
