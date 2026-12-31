"""Look only: Oregon services and lists."""
import json, urllib.request, urllib.parse, re, os, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/or/'; os.makedirs(D, exist_ok=True)
def get(u, q=None, t=90, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
def grab(name, u, where='1=1'):
    try:
        m = json.loads(get(u, {'f': 'json'})); print('##', name, '|', m.get('name'), '|', m.get('copyrightText'), '|', re.sub('<[^>]+>', ' ', str(m.get('description')))[:200]); print('   ', [f['name'] for f in m.get('fields') or []])
        ids = json.loads(get(u + '/query', {'f': 'json', 'where': where, 'returnIdsOnly': 'true'})).get('objectIds') or []; out = []
        for i in range(0, len(ids), 100):
            j = json.loads(get(u + '/query', post={'f': 'json', 'objectIds': ','.join(map(str, ids[i:i + 100])), 'outFields': '*', 'outSR': 4326, 'geometryPrecision': 6})); out += [{'p': x['attributes'], 'g': x.get('geometry')} for x in j.get('features', [])]
        json.dump(out, open(D + name + '.json', 'w'), separators=(',', ':')); print('   ', len(ids), len(out), json.dumps(out[0]['p'])[:700] if out else '')
    except Exception as e: print('##', name, u, e)
A = 'https://gis.odot.state.or.us/arcgis1006/rest/services/'
grab('rest', 'https://services.arcgis.com/uUvqNMGPm7axC2dD/arcgis/rest/services/Rest_Areas/FeatureServer/0')
for u in ('https://www.portlandmaps.com/arcgis/rest/services/Public', 'https://www.portlandmaps.com/od/rest/services', 'https://www.portlandmaps.com/arcgis/rest/services', 'https://gis.odot.state.or.us/arcgis1006/rest/services', A + 'agol', A + 'transgis', 'https://gis.eugene-or.gov/arcgis/rest/services', 'https://gis.cityofsalem.net/arcgis/rest/services', 'https://gis.oregonmetro.gov/arcgis/rest/services', 'https://services.arcgis.com/quVN97tn06YNGj9s/ArcGIS/rest/services', 'https://services2.arcgis.com/McQ0OlIABe29rJJy/arcgis/rest/services'):
    try:
        m = json.loads(get(u, {'f': 'json'})); print('==', u, m.get('folders')); print('   ', [s['name'] for s in m.get('services', []) if len(m.get('services', [])) < 90 or re.search('freight|truck|bridge|weigh|height|clear|rest|traffic|transport', s['name'], re.I)])
    except Exception as e: print('==', u, str(e)[:90])
def walk(u):
    try:
        m = json.loads(get(u, {'f': 'json'}))
        for l in m.get('layers', []):
            if re.search('freight|truck|weigh|height|clearance|load|restric|rest area|chain', l['name'], re.I): print('    L', u, l['id'], l['name'])
    except Exception as e: print('    L', u, str(e)[:60])
for i in ('41ce389d32e74140bbf7f53702cfc7bd',):
    try:
        d = get('https://www.arcgis.com/sharing/rest/content/items/' + i + '/data', {'f': 'json'}).decode(); print('exp', i, sorted(set(re.findall(r'https?://[^"\\ ]*rest/services[^"\\ ]*|"itemId":"[0-9a-f]{32}"', d)))[:40])
        for w in sorted(set(re.findall(r'"itemId":"([0-9a-f]{32})"', d))):
            try:
                x = get('https://www.arcgis.com/sharing/rest/content/items/' + w + '/data', {'f': 'json'}).decode(); print('   ', w, sorted(set(re.findall(r'https?://[^"\\ ]*rest/services[^"\\ ]*', x)))[:30])
            except Exception as e: print('   ', w, e)
    except Exception as e: print('exp', e)
for q in ('owner:PortlandPBOT freight', 'PBOT truck', 'City of Portland Oregon freight classification', 'PBOT bridge weight', 'Portland Oregon over dimensional', 'ODOT weigh station scale Oregon motor carrier', 'Oregon port of entry scales', 'Metro regional freight network', 'Salem truck route Oregon', 'Eugene freight', 'Gresham truck', 'Beaverton truck route', 'Hillsboro truck route', 'Bend truck route', 'Medford truck route', 'Clackamas County truck', 'Washington County Oregon truck through routes', 'Oregon no through trucks'):
    try:
        j = json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 15, 'bbox': '-124.7,41.9,-116.4,46.3', 'q': q})); print('--', q); [print('   ', r['title'], '|', r['owner'], '|', r['type'], '|', r['id'], '|', r.get('url')) for r in j['results']]
    except Exception as e: print(q, e)
