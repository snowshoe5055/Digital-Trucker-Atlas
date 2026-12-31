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
codes = "R6100 R6100A R6105 R6130 R6135 R6140 R6150 R6154 R6156L R6156R R6157 R6160 R6161 R6162A R6164V R6165 R6300 R6302 R6320 R6325 R6326 R6327 R6333 R6337 R6338 R6339 R6340 R6343 R6344 R6345 R6346 R6347 R6348 R6349 R6350 R6352 R6354 R6355 R6356 R6357 R6360 R6361 R6362 R6363 R6364 R6365 R6366 R6620 R6640 R6660 R6720 RS6327 G4496 G4497 G6130".split()
os.makedirs(D + 'signs', exist_ok=True)
for c in codes:
    try:
        r = urllib.request.urlopen(urllib.request.Request('https://pbotapps.portland.gov/sign-library/' + c, None, UA), timeout=30); b = r.read(); t = r.headers.get('Content-Type'); print(c, t, len(b), r.geturl())
        if 'html' in t:
            h = b.decode('utf8', 'replace'); print('   ', re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', h))[:300], re.findall(r'(?:src|href)="([^"]+(?:png|jpg|svg|pdf)[^"]*)"', h)[:4])
        else: open(D + 'signs/' + c + ('.png' if 'png' in t else '.jpg' if 'jp' in t else '.bin'), 'wb').write(b)
    except Exception as e: print(c, str(e)[:80])
for n, u in {'scales': 'https://www.oregon.gov/odot/MCT/Documents/MotorCarrierEnforcementTruckScales.pdf', 'sherwood': 'https://www.sherwoodoregon.gov/sites/default/files/fileattachments/Code%20Compliance/page/1741/truck_route_brochure.pdf'}.items():
    try: b = get(u); open(D + n + '.pdf', 'wb').write(b); print(n, len(b), b[:4])
    except Exception as e: print(n, e)
