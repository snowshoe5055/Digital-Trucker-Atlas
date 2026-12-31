"""Look only: terms, fields and data of the official city layers found."""
import json, re, urllib.request, urllib.parse, os, time, html
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
ids = json.load(open('scripts/ids.json'))
def get(u, t=30, **p):
    if p: u += '?' + urllib.parse.urlencode(p)
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u.replace(' ', '%20'), headers=UA), timeout=t) as r: return json.loads(r.read())
        except Exception as e: err = str(e)[:90]; time.sleep(2)
    return {'err': err}
clean = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', s or ''))).strip()
def one(i):
    it = get('https://www.arcgis.com/sharing/rest/content/items/' + i, f='json'); o = {'where': ids[i][0], 'title': it.get('title'), 'owner': it.get('owner'), 'type': it.get('type'), 'license': clean(it.get('licenseInfo'))[:1800], 'desc': clean(it.get('description'))[:700], 'snippet': it.get('snippet'), 'credit': it.get('accessInformation'), 'mod': time.strftime('%Y-%m', time.gmtime((it.get('modified') or 0)/1000)), 'url': it.get('url'), 'layers': []}
    urls = []
    if it.get('type') == 'Web Map':
        d = get('https://www.arcgis.com/sharing/rest/content/items/%s/data' % i, f='json')
        urls = [l['url'] for l in d.get('operationalLayers', []) if l.get('url')]
        for l in d.get('operationalLayers', []): urls += [l['url'] + '/%s' % s['id'] for s in l.get('layers', []) if l.get('url') and 'id' in s and False]
    elif it.get('url'): urls = [it['url']]
    for u in urls[:8]:
        m = get(u, f='json')
        subs = [u] if re.search(r'/\d+$', u) else [u + '/%d' % l['id'] for l in m.get('layers', [])][:8]
        for s in subs:
            m = get(s, f='json'); n = get(s + '/query', where='1=1', returnCountOnly='true', f='json').get('count')
            L = {'url': s, 'name': m.get('name'), 'geom': m.get('geometryType'), 'n': n, 'copyright': m.get('copyrightText'), 'fields': [f['name'] for f in m.get('fields') or []], 'rend': [x.get('label') for x in ((m.get('drawingInfo') or {}).get('renderer') or {}).get('uniqueValueInfos', [])][:12], 'edit': time.strftime('%Y-%m', time.gmtime(((m.get('editingInfo') or {}).get('lastEditDate') or 0)/1000))}
            if n and n < 6000:
                F = []
                for off in range(0, n, 1000):
                    g = get(s + '/query', 60, where='1=1', outFields='*', outSR=4326, f='geojson', resultOffset=off, resultRecordCount=1000, geometryPrecision=6)
                    F += g.get('features') or []
                L['got'] = len(F); L['sample'] = [f['properties'] for f in F[:3]]
                json.dump({'type': 'FeatureCollection', 'features': F}, open('data/raw/keno/l_%s_%s.geojson' % (i[:8], s.rsplit('/', 1)[1]), 'w'), separators=(',', ':'))
                L['file'] = 'l_%s_%s' % (i[:8], s.rsplit('/', 1)[1])
            o['layers'].append(L)
    return i, o
os.makedirs('data/raw/keno', exist_ok=True)
with ThreadPoolExecutor(8) as ex: R = dict(ex.map(one, ids))
json.dump(R, open('data/raw/keno/detail.json', 'w'), indent=0)
print(len(R), sum(len(o['layers']) for o in R.values()))
