"""DeKalb County, Georgia truck routes -> data/ga-dekalb.geojson (n road; w = 1 where Chamblee has planned truck limits, 2 Moreland Avenue, 3 Bouldercrest Road: see below).

City of Stonecrest's "Truck Routes" layer (CC BY 4.0, February 2022), drawn from the county code, section 17-361.
Run by hand: the layer has not changed since 2022. Offline: python scripts/fetch_dekalb.py FILE.geojson
"""
import json
import re
import sys
import urllib.request

URL = ('https://services8.arcgis.com/2Oj4p0oK7rnTYNHA/arcgis/rest/services/Truck_Routes_view/FeatureServer/0/query'
       '?where=1%3D1&outFields=FULLNAME&outSR=4326&f=geojson')
FULL = {'Rd': 'Road', 'Dr': 'Drive', 'Hwy': 'Highway', 'Ave': 'Avenue', 'St': 'Street', 'Blvd': 'Boulevard', 'Pkwy': 'Parkway', 'Ctr': 'Center', 'Pl': 'Place', 'Xing': 'Crossing',
        'N': 'North', 'S': 'South', 'E': 'East', 'W': 'West', 'Dekalb': 'DeKalb', 'Lavista': 'LaVista', 'Ponce': 'Ponce'}
# Chamblee's transportation plan, in the county's 2022 needs report (Peachtree Road only in part, so not marked)
CHAMBLEE = {'Chamblee Dunwoody Road', 'Malone Drive', 'Miller Drive', 'Pierce Drive'}


def slim(line, tol=0.00003):
    """Leave out points that don't change the line by more than about 10 ft"""
    if len(line) < 3:
        return line
    (ax, ay), (bx, by) = line[0], line[-1]
    size = ((bx - ax) ** 2 + (by - ay) ** 2) ** .5 or 1e-12
    far, at = max((abs((bx - ax) * (ay - y) - (ax - x) * (by - ay)) / size if size > 1e-9 else abs(x - ax) + abs(y - ay), i) for i, (x, y) in enumerate(line[1:-1], 1))
    return slim(line[:at + 1])[:-1] + slim(line[at:]) if far > tol else [line[0], line[-1]]


# Bouldercrest Road: a "no trucks" sign stands at 33.65218, -84.28502 (Street View, December 2026), so the route stops where the limit starts.
# Moreland Avenue: volunteers mapped signs against long trucks, none seen at 33.76027, -84.34917 in Street View
BOULDERCREST = 33.6581
NOTES = {'Moreland Avenue': 2, 'Bouldercrest Road': 3}

rows = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else urllib.request.urlopen(URL, timeout=120))['features']
if len(rows) < 80:
    raise SystemExit('only %d roads' % len(rows))
out = []
for f in rows:
    name = ' '.join(FULL.get(w, w) for w in re.sub(r' (NE|SE)$', '', f['properties']['FULLNAME']).split())
    g = f['geometry']
    lines = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    if name == 'Bouldercrest Road':
        lines = [[p for p in line if p[1] >= BOULDERCREST] for line in lines]
    out.append({'type': 'Feature', 'properties': dict(n=name, **({'w': 1} if name in CHAMBLEE else {'w': NOTES[name]} if name in NOTES else {})),
                'geometry': {'type': 'MultiLineString', 'coordinates': [slim([[round(x, 5), round(y, 5)] for x, y, *_ in line]) for line in lines]}})
out.sort(key=lambda f: (f['properties']['n'], f['geometry']['coordinates'][0][0]))
json.dump({'type': 'FeatureCollection', 'features': out}, open('data/ga-dekalb.geojson', 'w'), separators=(',', ':'))
print(len(out), 'roads;', ', '.join(sorted({f['properties']['n'] for f in out})))
