"""Seminole County, Florida truck signs -> data/fl-seminole.geojson

r what the sign says, g gross weight in pounds, d the way traffic it faces is going, a roads next to the sign, c 1 = "ahead"/"use bypass" kind of sign.
Source: Seminole County Traffic Engineering sign inventory, "truck restrictions" layer (no restrictions, as is), updated through December 2026.
Only unincorporated Seminole County. Left out: "trucks entering highway" warnings and signs marked removed.
The layer has no street names: data/raw/fl-seminole-roads.json lists the nearest OpenStreetMap roads for each sign.
Offline: python scripts/fetch_seminole.py FILE.geojson
"""
import json
import re
import sys
import urllib.request

URL = 'https://services3.arcgis.com/n4VF6lyYfB5kizho/arcgis/rest/services/truck_restrictions/FeatureServer/0/query?where=1%3D1&outFields=*&outSR=4326&f=geojson'
WAY = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}
ROADS = json.load(open('data/raw/fl-seminole-roads.json'))


def rule(note):
    """(words, pounds, 1 if it only points to a rule) or None to leave the sign out"""
    t = ' '.join(re.sub(r'[/.]', ' ', note.upper()).split())
    if 'ENTER' in t or t.startswith('REMOVED -') or t.startswith('REMOVED (') or 'TRUCK EXIT' in t:
        return None
    if 'NOLAN' in t:
        return 'Truck restriction ahead on Nolan Road', 0, 1
    if 'BYPASS' in t:
        return 'Through trucks use the bypass', 0, 1
    if 'U TURN' in t:
        return 'All trucks make a U-turn', 0, 1
    if '5 TONS' in t:
        return 'No trucks over 5 tons', 10000, 0
    m = re.search(r'\b(20|26)[ ,]?000\b', t)
    if m:
        return 'No trucks over %s,000 lb' % m[1], int(m[1]) * 1000, 0
    if 'LOCAL' in t or 'EXCEPT' in t:
        return 'No trucks, local deliveries only', 0, 0
    for street, name in (('HUNT CLUB', 'Hunt Club Boulevard'), ('GEORGIA', 'Georgia'), ('LOCKWOOD', 'Lockwood Boulevard'), ('BENNETT', 'the road west of Bennett')):
        if street in t:
            return 'No trucks on ' + name if street != 'BENNETT' else 'No trucks west of Bennett', 0, 0
    if 'WT' in t:
        return 'No trucks over a set weight: read the sign', 0, 0
    if 'NO T' in t or 'NO TRUCK' in t:
        return 'No trucks', 0, 0
    raise SystemExit('new wording, look at it: ' + note)


rows = json.load(open(sys.argv[1]) if len(sys.argv) > 1 else urllib.request.urlopen(URL, timeout=120))['features']
if len(rows) < 150:
    raise SystemExit('only %d signs' % len(rows))
out, left = [], 0
for f in sorted(rows, key=lambda f: f['geometry']['coordinates']):
    p, (x, y) = f['properties'], [round(v, 6) for v in f['geometry']['coordinates'][:2]]
    r = rule(p['Notes'] or '')
    if not r or not (-81.6 < x < -80.9 and 28.5 < y < 28.95):
        left += 1
        continue
    way = re.match(r'(NB|SB|EB|WB)\b', p['Notes']) or re.search(r'\b(sb)$', p['Notes'])
    seen_none = [round(x, 4), round(y, 4)] == [-81.4441, 28.7078]      # Hunt Club Boulevard: no sign in Street View, December 2026
    q = {'r': r[0], 'g': r[1], 'c': r[2], 'x': int(seen_none), 'd': WAY[way[1].upper()] if way else '', 'a': ' and '.join(ROADS.get(p['AssetID'], []))}
    twin = next((o for o in out if o[1]['r'] == q['r'] and abs(o[0][0] - x) < .0003 and abs(o[0][1] - y) < .00027), None)
    if twin:                                  # two signs with the same words at one corner
        if twin[1]['d'] != q['d']:
            twin[1]['d'] = ''
        continue
    out.append(([x, y], q))
json.dump({'type': 'FeatureCollection', 'features': [
    {'type': 'Feature', 'properties': {k: v for k, v in q.items() if v}, 'geometry': {'type': 'Point', 'coordinates': at}} for at, q in out]},
    open('data/fl-seminole.geojson', 'w'), separators=(',', ':'))
count = {}
for _, q in out:
    count[q['r']] = count.get(q['r'], 0) + 1
print(len(rows), 'signs,', left, 'left out,', len(out), 'spots;', count)
