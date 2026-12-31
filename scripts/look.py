"""Look only: Wyoming truck data."""
import json, urllib.request, urllib.parse, os, re
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/wy/'; os.makedirs(D, exist_ok=True)
def get(u, q=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), headers=UA), timeout=90).read()
B = 'https://webapp.dot.state.wy.us/ao/vertical_clearances/'
for n, u in {'clear': B + 'vc/v1/clearances', 'posted': B + 'lpb/v1/load_posted_structures', 'restr': B + 'sizeandweight/v1/restrictions'}.items():
    try:
        t = get(u); open(D + n + '.json', 'wb').write(t); j = json.loads(t); print(n, len(t), list(j)[:8] if isinstance(j, dict) else len(j), {k: v for k, v in j.items() if k != 'items'} if isinstance(j, dict) else '')
        if isinstance(j, dict) and j.get('hasMore'):
            items = j['items']
            while j.get('hasMore'):
                j = json.loads(get(u, {'offset': len(items), 'limit': j.get('limit', 25)})); items += j['items']
            json.dump({'items': items}, open(D + n + '.json', 'w')); print('  all', len(items))
    except Exception as e: print(n, e)
for n, u in {'swr': 'https://dot.state.wy.us/home/trucking_commercial_vehicles/size_weight_restrictions.html', 'mtn': 'https://whp.wyo.gov/commercial-carrier/mountain-road-information', 'poe': 'https://whp.wyo.gov/commercial-carrier/ports-of-entry', 'cc': 'https://whp.wyo.gov/commercial-carrier', 'loc': 'https://whp.wyo.gov/troopers/troop-locations', 'info': 'https://whp.wyo.gov/commercial-carrier/trucking-operations-information', 'priv': 'https://dot.state.wy.us/home/privacy.html', 'chain': 'https://www.wyoroad.info/highway/chainlaw.html', 'wind': 'https://dot.state.wy.us/home/travel/wyoming-wind.html', 'media': 'https://wyoroad.info/pls/Browse/MEDIA.Statewide', 'rest': 'https://dot.state.wy.us/home/travel/rest_areas.html', 'tp': 'https://www.wyoroad.info/highway/truckparking.html'}.items():
    try:
        t = get(u).decode('utf-8', 'replace'); open(D + n + '.html', 'w').write(t); print('PAGE', n, len(t))
    except Exception as e: print('PAGE', n, e)
seen = {}
for t in ('WYDOT truck', 'WYDOT rest area', 'WYDOT port of entry', 'Wyoming truck parking', 'Wyoming chain up', 'WYDOT', 'Cheyenne truck route', 'Casper truck route', 'Laramie truck route', 'Gillette truck route', 'Wyoming truck route', 'Rock Springs truck route', 'Sheridan truck route', 'WYDOT mile markers', 'Wyoming runaway truck ramp'):
    try:
        for r in json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 60, 'q': t + ' (type:"Feature Service" OR type:"Map Service")'}))['results']: seen[r['id']] = r
    except Exception as e: print(t, e)
for i, r in seen.items():
    e = r.get('extent') or [[0, 0], [0, 0]]
    if ('wyoming' in json.dumps([r['title'], r['snippet'], r['owner'], r.get('tags')]).lower() or 'wydot' in json.dumps(r).lower() or (len(e) == 2 and -111.3 < e[0][0] < -104 and 40.8 < e[0][1] < 45.1)):
        print(i, '|', r['title'], '|', r['owner'], '|', re.sub('<[^>]+>', '', r.get('licenseInfo') or '')[:120].replace('\n', ' '), '|', r.get('url'))
for u in ('https://gis.dot.state.wy.us/arcgis/rest/services', 'https://gisservices.dot.state.wy.us/arcgis/rest/services', 'https://map.wyoroad.info/arcgis/rest/services', 'https://services.wygisc.org/HostGIS/rest/services'):
    try: j = json.loads(get(u, {'f': 'json'})); print(u, j.get('folders'), [s['name'] for s in j.get('services', [])][:60])
    except Exception as e: print(u, e)
