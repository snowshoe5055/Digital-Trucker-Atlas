"""Look only: NYC street centerline shapes (NYC Open Data inkn-q76z) near the October 2026 truck route changes."""
import json, urllib.request, urllib.parse, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
V = [f for f in json.load(open('data/raw/keno/ny_859300_0.geojson'))['features'] if not (f['properties']['RouteType'] or '').strip()]
cells = set()
def walk(c):
    if isinstance(c[0], (int, float)): cells.add((int(c[0] * 1000), int(c[1] * 1000)))
    else: [walk(x) for x in c]
for f in V: walk(f['geometry']['coordinates'])
near = {(x + a, y + b) for x, y in cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
out = []
for off in range(0, 200000, 25000):
    u = 'https://data.cityofnewyork.us/resource/inkn-q76z.geojson?' + urllib.parse.urlencode({'$select': 'the_geom,full_street_name,physicalid,truck_route_type,boroughcode,rw_type', '$limit': 25000, '$offset': off, '$order': 'physicalid'})
    for i in range(4):
        try: F = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=180).read())['features']; break
        except Exception as e: print(off, str(e)[:100]); time.sleep(5); F = []
    for f in F:
        g = f.get('geometry')
        if not g: continue
        L = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        if any((int(p[0] * 1000), int(p[1] * 1000)) in near for l in L for p in l): out.append(f)
    print(off, len(F), len(out))
    if len(F) < 25000: break
json.dump({'type': 'FeatureCollection', 'features': out}, open('data/raw/keno/cscl-near.geojson', 'w'), separators=(',', ':'))
