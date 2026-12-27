"""Missouri: MoDOT posted state bridges, low clearances and commercial zones.

All from MoDOT's public map server, the one behind its motor carrier map (traveler.modot.org/mcmaps):
https://mapping.modot.mo.gov/arcgis/rest/services/BaseMap/StateBridges/MapServer
1. layer 1, State Bridge Points: APPROVED_POSTING_CATEGORY with APPROVED_TON1-3. What the codes say on the sign
   (MoDOT Engineering Policy Guide 753.15 and 903.2.53; older S- codes in 171.12):
     S-1, SW-1, CZ-1  no posting            S-3, SW-2  every vehicle, ton1
     SW-3, LR-3  single unit ton1           SW-4  combination ton1          SW-5, LR-5  single ton1, combination ton2
     S-4  use the centerline of the bridge  S-5  centerline, trucks over ton1 15 mph   S-7  trucks over ton1 15 mph
     S-9  6-axle trucks over ton1 15 mph    S-11  trucks over ton1 15 mph, limit ton2
     S-15  single unit and others (the data has the larger number, others, first)
     S-16  trucks over ton1 15 mph, single unit ton2, others ton3     S-17  the same on the centerline
     S-C3, CZ-2..CZ-5  commercial zone loads: like 2..5 above; 40 tons and up only touches loads over 80,000 lb
     FT-1  fire trucks only                 S-CD, S-CD-CIF, K-...  closed
   LR = lane restricted (one lane). County and city bridges come from the federal bridge layer.
2. layer 4, Vertical Clearance: QUERY_INCHES (under 15 ft here)
3. layer 6, Commercial Zone: codes 3 (all routes) and 4 (all but Interstates); 15 ft high, 22,400 lb an axle

The service's copyright line is "Missouri Department of Transportation"; no license stated.

Writes data/mo-truck.geojson: points k=bridge (n road, x crossing, c county, id, all/one/cmb tons for every vehicle,
single unit, combination; slow = tons over which 15 mph applies, slow6 the same for 6-axle trucks; mid = use the
centerline; lane = one lane; cz = commercial zone sign; shut), lines k=zone (n city, all = 1 when Interstates count too).
Writes data/mo-clearances.geojson: points id, inches, route, over, county.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

BASE = 'https://mapping.modot.mo.gov/arcgis/rest/services/BaseMap/StateBridges/MapServer/'
OUT = 'data/mo-truck.geojson'
CLEAR = 'data/mo-clearances.geojson'
MIN = {'bridge': 200, 'zone': 5, 'clear': 80}   # fewer means a broken download: keep the old ones
BOX = (-95.9, 35.9, -89.0, 40.7)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
NONE = {'', 'S-1', 'SW-1', 'CZ-1', 'LR-1X', 'FT-1', 'K-1'}
ROADS = {'IS': 'I-', 'US': 'US ', 'MO': 'MO ', 'RT': 'Route ', 'BU': 'Business ', 'LP': 'Loop ', 'SP': 'Spur ',
         'AL': 'Alternate ', 'OR': 'Outer road ', 'RP': 'Ramp ', 'CRD': '', 'CST': '', 'BUS': 'Business '}


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(layer, where, fields, order, extra=None, page=1000):
    offset = 0
    while True:
        params = {'where': where, 'outFields': fields, 'outSR': '4326', 'orderByFields': order, 'f': 'geojson',
                  'returnGeometry': 'true', 'resultOffset': offset, 'resultRecordCount': page}
        params.update(extra or {})
        data = get(BASE + '%d/query' % layer, params)
        got = data.get('features', [])
        for f in got:
            yield f.get('properties') or {}, f.get('geometry')
        more = data.get('exceededTransferLimit') or (data.get('properties') or {}).get('exceededTransferLimit')
        if not got or (len(got) < page and not more):
            return
        offset += len(got)
        time.sleep(1)


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '') else ''


def road(kind, name):
    kind, name = tidy(kind), tidy(name)
    if kind == 'RP':   # "IS35N TO INDEPENDENCE AVE"
        name = re.sub(r'\bIS ?(\d+)', r'I-\1', name)
    if kind in ('CRD', 'CST', 'RP'):
        name = re.sub(r"[A-Za-z']{3,}", lambda m: m.group(0).capitalize(), name)
        name = re.sub(r'\bTO\b', 'to', re.sub(r'\b(ST|RD|DR|LN)\b', lambda m: m.group(0).capitalize(), name))
    return (ROADS.get(kind, kind + ' ') + name).strip().replace(' ST ', ' St ')


WORDS = {'CST': '', 'CRD': '', 'RP': 'ramp', 'RT': 'Route', 'RVR': 'River', 'CR': 'Creek', 'BR': 'Branch', 'DTCH': 'Ditch',
         'RR': 'Railroad', 'LK': 'Lake', 'FK': 'Fork', 'BYU': 'Bayou', 'MO': 'MO', 'US': 'US', 'TO': 'to', 'OF': 'of',
         'OVER': 'over', 'PED': 'footbridge', 'LIT': 'Little', 'MID': 'Middle', 'BU': 'Business', 'OR': 'Outer road', 'ST': 'St',
         'BNSF': 'BNSF', 'KCT': 'KCT', 'MNA': 'MNA', 'KCS': 'KCS', 'UP': 'UP', 'METROLINK': 'MetroLink'}


def crossing(text):
    """MoDOT's short words for what a bridge crosses: "IS 44, CST 4TH ST" -> "I-44, 4th St"."""
    text = re.sub(r'\bIS ?(\d+)', r'I-\1', tidy(text).upper())
    words = [WORDS[w.strip(',')] + (',' if w.endswith(',') and WORDS[w.strip(',')] else '') if w.strip(',') in WORDS
             else w if re.match(r'I-|[A-Z]{1,2}\d*,?$', w) else w.capitalize() for w in text.split()]
    return ' '.join(w for w in words if w).strip(', ')


def place(name):
    return tidy(name).title().replace('Mcdonald', 'McDonald').replace('Ste. ', 'Ste. ')


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, (a[1] - b[1]) * 110540)


def inside(c):
    return BOX[0] < c[0] < BOX[2] and BOX[1] < c[1] < BOX[3]


def rule(code, t1, t2, t3):
    """The sign's limits for one posting code, or None when nothing is posted for legal loads."""
    if code in NONE:
        return None
    if 'CD' in code or 'CIF' in code:
        return {'shut': 1}
    base = {'S-3': {'all': t1}, 'S-C3': {'all': t1, 'cz': 1}, 'S-4': {'mid': 1}, 'S-5': {'mid': 1, 'slow': t1},
            'S-7': {'slow': t1}, 'S-9': {'slow6': t1}, 'S-11': {'slow': t1, 'all': t2},
            'S-15': {'one': min(t1, t2), 'cmb': max(t1, t2)}, 'S-16': {'slow': t1, 'one': t2, 'cmb': t3},
            'S-17': {'mid': 1, 'slow': t1, 'one': t2, 'cmb': t3}}.get(code)
    if base is None:
        family, _, number = code.partition('-')
        if family not in ('SW', 'LR', 'CZ') or number not in ('1', '2', '3', '4', '5'):
            return {'odd': code}
        base = {'1': {}, '2': {'all': t1}, '3': {'one': t1}, '4': {'cmb': t1}, '5': {'one': t1, 'cmb': t2}}[number]
        if family == 'LR':
            base['lane'] = 1
        if family == 'CZ':
            base['cz'] = 1
    base = {k: v for k, v in base.items() if v}
    if base.get('cz') and min([base[k] for k in ('all', 'one', 'cmb') if k in base] or [99]) >= 40:
        return None   # only for commercial zone loads over 80,000 lb
    return base


def bridges():
    fields = ('STRUC_DESIGN_NO,FEATURE_INTERSECTED,COUNTY,APPROVED_POSTING_CATEGORY,APPROVED_TON1,APPROVED_TON2,'
              'APPROVED_TON3,TWAY_DESG,TWAY_NAME')
    feats, odd, skipped = [], {}, 0
    for p, g in rows(1, "APPROVED_POSTING_CATEGORY NOT IN ('S-1','SW-1','CZ-1')", fields, 'OBJECTID'):
        if not g or not inside(g['coordinates']):
            continue
        if tidy(p.get('TWAY_DESG')) == 'PVT':   # MoDOT-owned bridges on private drives
            continue
        limits = rule(tidy(p.get('APPROVED_POSTING_CATEGORY')),
                      *[int(p.get('APPROVED_TON%d' % i) or 0) for i in (1, 2, 3)])
        if limits is None:
            skipped += 1
            continue
        if 'odd' in limits:
            odd[limits['odd']] = odd.get(limits['odd'], 0) + 1
            continue
        if not limits:
            continue
        c = [round(v, 5) for v in g['coordinates'][:2]]
        name, number = road(p.get('TWAY_DESG'), p.get('TWAY_NAME')), tidy(p.get('STRUC_DESIGN_NO'))
        twin = next((f for f in feats if f['properties']['id'] == number and
                     meters(f['geometry']['coordinates'], c) < 60 and
                     all(f['properties'].get(k) == v for k, v in limits.items())), None)
        if twin:   # a bridge is listed once for each road it carries
            if name not in twin['properties']['n'].split(', '):
                twin['properties']['n'] += ', ' + name
            continue
        props = {'k': 'bridge', 'n': name, 'x': crossing(p.get('FEATURE_INTERSECTED')),
                 'c': place(p.get('COUNTY')), 'id': number}
        props.update(limits)
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c},
                      'properties': {k: v for k, v in props.items() if v not in (None, '')}})
    print('  signs only for commercial zone loads or fire trucks, left out: %d; unknown codes: %s' % (skipped, odd))
    return feats


def zones():
    feats = []
    for p, g in rows(6, 'COMM_CODE IN (3,4)', 'OBJECTID,COMMERCIAL_ZONE_NM,COMM_CODE', 'OBJECTID',
                     extra={'maxAllowableOffset': '0.0004'}):
        if not g:
            continue
        polygons = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        rings = [[[round(c[0], 5), round(c[1], 5)] for c in poly[0]] for poly in polygons]
        rings = [r for r in rings if meters([min(c[0] for c in r), min(c[1] for c in r)],
                                            [max(c[0] for c in r), max(c[1] for c in r)]) > 1500]   # slivers
        if rings:
            name = tidy(p.get('COMMERCIAL_ZONE_NM')).title().replace('St Joseph', 'St. Joseph')
            feats.append({'type': 'Feature', 'geometry': {'type': 'MultiLineString', 'coordinates': rings},
                          'properties': {'k': 'zone', 'n': name, 'all': 1 if p.get('COMM_CODE') == 3 else 0}})
    return feats


# Left off at the atlas owner's word (Dec 27, 2026: "no" low bridge there). MoDOT lists Route CC at 9 ft 7 in under the
# railroad and the USGS photo shows the road passing under it, so ask again before trusting this; to put it back, empty the set.
LEFT_OFF = {'RB07302'}


def clearances():
    fields = 'STRUCTURE_ID,ROUTE_DESIGNATION,ROUTE_CHECK,DIRECTION,COUNTY_NAME,MYDESCRIPTION,QUERY_INCHES,STRUC_DESIGN_NO'
    spots = []
    for p, g in rows(4, 'QUERY_INCHES < 180 AND QUERY_INCHES > 84', fields, 'STRUCTURE_ID,QUERY_INCHES'):
        if not g or not inside(g['coordinates']):
            continue
        if tidy(p.get('ROUTE_DESIGNATION')) == 'BK':   # bike trails on the same road
            continue
        c = [round(v, 5) for v in g['coordinates'][:2]]
        inches = int(math.floor(float(p['QUERY_INCHES'])))
        name = road(p.get('ROUTE_DESIGNATION'), p.get('ROUTE_CHECK'))
        way = {'N': 'northbound', 'S': 'southbound', 'E': 'eastbound', 'W': 'westbound'}.get(tidy(p.get('DIRECTION')), '')
        number = tidy(p.get('STRUC_DESIGN_NO'))
        if number in LEFT_OFF:
            continue
        twin = next((s for s in spots if s['no'] == number and s['inches'] == inches and meters(s['c'], c) < 40), None)
        if twin:   # one overpass, several road names or both directions
            if name not in twin['routes']:
                twin['routes'].append(name)
            if way != twin['way']:
                twin['way'] = ''
            continue
        under = re.search(r'\bUnder (.+)$', tidy(p.get('MYDESCRIPTION')))
        spots.append({'c': c, 'no': number, 'inches': inches, 'routes': [name], 'way': way,
                      'over': crossing(re.sub(r' [NSEW]$', '', under.group(1))) if under else '',
                      'county': place(p.get('COUNTY_NAME'))})
    return [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': s['c']},
             'properties': {'id': '%s-%d-%d' % (s['no'], s['inches'], i), 'inches': s['inches'],
                            'route': ', '.join(s['routes'][:3]) + (' ' + s['way'] if s['way'] else ''),
                            'over': s['over'], 'county': s['county']}} for i, s in enumerate(spots)]


def load(path):
    try:
        with open(path) as f:
            return json.load(f).get('features', [])
    except (OSError, ValueError):
        return []


def save(path, feats):
    with open(path, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': feats}, f, separators=(',', ':'))
    print('wrote %s (%d features)' % (path, len(feats)))


def main():
    old = {'clear': load(CLEAR)}
    for f in load(OUT):
        old.setdefault(f['properties'].get('k'), []).append(f)
    parts, broken = {}, False
    for kind, fn in (('bridge', bridges), ('zone', zones), ('clear', clearances)):
        try:
            got = fn()
        except Exception as err:
            print('%s download failed: %s' % (kind, err))
            got = []
        print('%s: %d' % (kind, len(got)))
        if len(got) < MIN[kind]:
            print('  too few; keeping the old %d' % len(old.get(kind, [])))
            got, broken = old.get(kind, []), True
        parts[kind] = got
    if parts['bridge'] or parts['zone']:
        save(OUT, parts['zone'] + parts['bridge'])
    if parts['clear']:
        save(CLEAR, parts['clear'])
    if broken:
        raise SystemExit('some Missouri downloads failed; the old data was kept')


if __name__ == '__main__':
    main()
