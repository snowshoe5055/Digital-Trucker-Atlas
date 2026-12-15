"""Kentucky: truck network and truck weight classes from KYTC's Highway Information System (HIS).

Source: KYTC Spatial Services, "Ky_AllRoad_Assets_Flattened" (HIS assets on the state-maintained roads,
updated weekly), public ArcGIS map service:
  https://kygisserver.ky.gov/arcgis/rest/services/WGS84WM_Services/Ky_AllRoad_Assets_Flattened_WGS84WM/MapServer/0
KYTC data is provided as is and may be viewed, copied, distributed and used (KYTC DataMart disclaimer).

Fields used (KYTC HIS metadata, transportation.ky.gov/Planning/Documents/TR.pdf and TW.pdf):
  NATL_Truck_Network_Comm_Veh_Acc  truck network (the service gives the words, e.g. "No Trucks Allowed"):
      1 federal designated truck route, 2 state designated truck route, 3 parkway, no trucks allowed,
      4 not a designated truck route, 5 no trucks allowed
  Truck_Weight_Limit_Class  weight class (603 KAR 5:066; the service gives e.g. "44 000 lbs maximum"):
      AAA 80,000 lb, AA 62,000 lb, A 44,000 lb, C 36,000 lb gross

Only roads that differ from the normal are kept: designated truck routes (blue), no-trucks roads (red)
and roads with a weight class under AAA (brown dots). The values are read from the service first and
printed in the report, so a change in KYTC's coding shows up there.

Writes 1-degree map squares data/ky-truck/X_Y.json, rows [kind, name, coords, rule]:
kind route, no, weight. A thin download keeps the squares from last time.

`python scripts/fetch_kentucky.py rest` (run before build_stops.py) writes KYTC's own rest areas, welcome
centers and trucker rest havens to data/official-stops/KY-rest.geojson, from KYTC Division of Planning's
"Rest Area Locations" layer on ArcGIS Online (the production copy of the test-maps.kytc.ky.gov service):
  https://services2.arcgis.com/CcI36Pduqd0OR4W9/arcgis/rest/services/Rest_Area_Locations/FeatureServer/0
Truck space counts come from the FHWA truck parking survey within 400 m, as for Michigan. Location only.
"""
import json
import math
import os
import shutil
import time
import urllib.parse
import urllib.request

URL = ('https://kygisserver.ky.gov/arcgis/rest/services/WGS84WM_Services/'
       'Ky_AllRoad_Assets_Flattened_WGS84WM/MapServer/0/query')
NET = 'NATL_Truck_Network_Comm_Veh_Acc'
WT = 'Truck_Weight_Limit_Class'
OUT_DIR = 'data/ky-truck'
KY_CELL = 1          # must match KY_CELL in index.html
PAGE = 2000          # the service's maxRecordCount
SIMPLIFY = 0.00003   # degrees (about 3 m), as for North Carolina
MIN_ROWS = 300       # fewer than this means a broken download: keep last month's squares
NET_CODES = {
    '1': ('route', 'Federal designated truck route (National Truck Network).'),
    '2': ('route', 'State designated truck route.'),
    '3': ('no', 'Parkway: no trucks allowed (KYTC truck network).'),
    '5': ('no', 'No trucks allowed (KYTC truck network).'),
}
WEIGHT_RULES = {
    'AA': 'KYTC weight class AA: 62,000 lb gross limit.',
    'A': 'KYTC weight class A: 44,000 lb gross limit.',
    'C': 'KYTC weight class C: 36,000 lb gross limit.',
}


def get(params, tries=3):
    body = urllib.parse.urlencode(params).encode()
    for attempt in range(tries):
        try:
            request = urllib.request.Request(URL, data=body,
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=300) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('KYTC service did not answer')


def distinct(field):
    data = get({'where': '1=1', 'outFields': field, 'returnDistinctValues': 'true',
                'returnGeometry': 'false', 'f': 'json'})
    return sorted({(f['attributes'].get(field) or '').strip() for f in data.get('features', [])})


def net_kind(value):
    """(kind, rule) for a truck network value, or None for roads that are not special.
    The service gives the words (e.g. "Federal Designated Truck Route"); the description field is only
    the stretch of road ("From KY 348 to US 641"), so it is not used for the rule."""
    code = value.split()[0].rstrip('.-:') if value else ''
    if code in NET_CODES:
        return NET_CODES[code]
    text = value.lower()
    if 'parkway' in text and 'no truck' in text:
        return NET_CODES['3']
    if 'no truck' in text:
        return NET_CODES['5']
    if 'designated' in text and 'not' not in text:
        return NET_CODES['1'] if 'federal' in text else NET_CODES['2']
    return None


def weight_rule(value):
    """Rule for a weight class under 80,000 lb. Values look like "44 000 lbs maximum" (or a class letter)."""
    digits = ''.join(ch for ch in value if ch.isdigit())
    if digits:
        lb = int(digits)
        if lb >= 80000 or lb < 1000:
            return None
        letter = {62000: 'AA', 44000: 'A', 36000: 'C'}.get(lb)
        return 'KYTC weight class%s: %s lb gross limit.' % (' ' + letter if letter else '', format(lb, ','))
    cls = value.upper().replace('CLASS', '').strip()
    if cls in ('', 'AAA'):
        return None
    return WEIGHT_RULES.get(cls) or 'KYTC weight class %s.' % cls


def pages(where, fields):
    offset = 0
    while True:
        data = get({'where': where, 'outFields': fields, 'returnGeometry': 'true', 'outSR': '4326',
                    'geometryPrecision': '5', 'orderByFields': 'OBJECTID', 'resultOffset': offset,
                    'resultRecordCount': PAGE, 'f': 'geojson'})
        feats = data.get('features', [])
        yield from feats
        if len(feats) < PAGE and not data.get('exceededTransferLimit'):
            return
        offset += len(feats)
        time.sleep(1)   # be gentle with KYTC's server


def simplify(pts, tol=SIMPLIFY):
    """Douglas-Peucker: drops only points that don't change the drawn line (same as fetch_nc.py)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = pts[a], pts[b]
        dx, dy = x1 - x0, y1 - y0
        norm = (dx * dx + dy * dy) ** 0.5
        best, idx = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * (x - x0) - dx * (y - y0)) / norm if norm else ((x - x0) ** 2 + (y - y0) ** 2) ** 0.5
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def lines(geom):
    if not geom:
        return []
    if geom['type'] == 'LineString':
        return [geom['coordinates']]
    if geom['type'] == 'MultiLineString':
        return geom['coordinates']
    return []


def join(rows):
    """Join pieces of the same road and rule that meet end to start (the service breaks roads at every asset)."""
    groups = {}
    for kind, name, pts, rule in rows:
        groups.setdefault((kind, name, rule), []).append(pts)
    out = []
    for (kind, name, rule), parts in groups.items():
        starts = {}
        for i, p in enumerate(parts):
            starts.setdefault(tuple(p[0]), []).append(i)
        used = [False] * len(parts)
        has_before = set()
        for p in parts:
            for i in starts.get(tuple(p[-1]), []):
                has_before.add(i)
        order = [i for i in range(len(parts)) if i not in has_before] + list(range(len(parts)))
        for i in order:
            if used[i]:
                continue
            used[i] = True
            line = list(parts[i])
            while True:
                nxt = next((j for j in starts.get(tuple(line[-1]), []) if not used[j]), None)
                if nxt is None:
                    break
                used[nxt] = True
                line.extend(parts[nxt][1:])
            out.append([kind, name, line, rule])
    return out


def quote(values):
    return ','.join("'%s'" % v.replace("'", "''") for v in values)


def main():
    nets = distinct(NET)
    print('truck network values:', json.dumps(nets))
    weights = distinct(WT)
    print('weight class values:', json.dumps(weights))
    net_rules = {v: net_kind(v) for v in nets if v and net_kind(v)}
    wt_rules = {v: weight_rule(v) for v in weights if v and weight_rule(v)}
    print('kept network values:', json.dumps(net_rules))
    print('kept weight values:', json.dumps(wt_rules))
    clauses = []
    if net_rules:
        clauses.append('%s IN (%s)' % (NET, quote(net_rules)))
    if wt_rules:
        clauses.append('%s IN (%s)' % (WT, quote(wt_rules)))
    if not clauses:
        print('no truck network or weight class values found; keeping the old squares')
        return
    rows, counts, seen = [], {}, 0
    fields = ','.join([NET, WT, 'Road_Name', 'Route_Label'])
    for feat in pages(' OR '.join(clauses), fields):
        seen += 1
        p = feat.get('properties') or {}
        road = (p.get('Road_Name') or '').strip()
        label = (p.get('Route_Label') or '').strip()
        name = road if not label or label in road else (road + ' (' + label + ')' if road else label)
        kinds = []
        net = net_rules.get((p.get(NET) or '').strip())
        if net:
            kinds.append(net)
        wt = wt_rules.get((p.get(WT) or '').strip())
        if wt:
            kinds.append(('weight', wt))
        for kind, rule in kinds:
            counts[kind] = counts.get(kind, 0) + 1
            for coords in lines(feat.get('geometry')):
                pts = [[round(c[0], 5), round(c[1], 5)] for c in coords]
                pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
                pts = simplify(pts)
                if len(pts) >= 2:
                    rows.append([kind, name, pts, rule])
    print('road pieces read: %d; by kind: %s' % (seen, json.dumps(counts)))
    rows = join(rows)
    print('after joining: %d lines' % len(rows))
    if len(rows) < MIN_ROWS:
        print('only %d lines; keeping the old squares' % len(rows))
        return
    cells = {}
    for row in rows:
        lon, lat = row[2][len(row[2]) // 2]
        cells.setdefault('%d_%d' % (math.floor(lon / KY_CELL), math.floor(lat / KY_CELL)), []).append(row)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    os.makedirs(OUT_DIR)
    total = 0
    for key, cell_rows in cells.items():
        path = '%s/%s.json' % (OUT_DIR, key)
        with open(path, 'w') as f:
            json.dump(cell_rows, f, separators=(',', ':'))
        total += os.path.getsize(path)
    with open(OUT_DIR + '/index.json', 'w') as f:
        json.dump(sorted(cells), f)
    print('wrote %s: %d lines in %d squares, %.1f MB' % (OUT_DIR, len(rows), len(cells), total / 1e6))


REST_URL = ('https://services2.arcgis.com/CcI36Pduqd0OR4W9/arcgis/rest/services/'
            'Rest_Area_Locations/FeatureServer/0/query')
REST_OUT = 'data/official-stops/KY-rest.geojson'
FEDERAL = 'data/truck-parking.geojson'
# KYTC Facility_Type -> build_stops.py kind; trucker rest havens are truck parking
REST_KINDS = {'rest area': 'rest', 'welcome center': 'rest', 'service center': 'plaza',
              'trucker rest haven': 'parking'}


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def rest():
    params = {'where': '1=1', 'outFields': 'DESCRIPTION,Facility_Type', 'returnGeometry': 'true',
              'outSR': '4326', 'f': 'geojson'}
    data = None
    for attempt in range(3):
        try:
            request = urllib.request.Request(REST_URL + '?' + urllib.parse.urlencode(params),
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            break
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            data = None
            time.sleep(20)
    if data is None:
        raise RuntimeError('KYTC rest area service did not answer')
    feats = data.get('features', [])
    print('KYTC rest areas: %d' % len(feats))
    fed = [f for f in json.load(open(FEDERAL))['features'] if f['properties'].get('s') == 'KY']
    counts, out = {}, []
    for f in feats:
        p = f.get('properties') or {}
        g = f.get('geometry') or {}
        if g.get('type') != 'Point':
            continue
        ftype = (p.get('Facility_Type') or '').strip()
        counts[ftype or '(blank)'] = counts.get(ftype or '(blank)', 0) + 1
        c = [round(g['coordinates'][0], 5), round(g['coordinates'][1], 5)]
        kind = REST_KINDS.get(ftype.lower(), 'rest')
        props = {'k': kind, 'n': (p.get('DESCRIPTION') or ftype or 'Rest area').strip(), 'src': 'KYTC'}
        if kind == 'rest':
            props['t'] = 1
        near = [x for x in fed if meters(c, x['geometry']['coordinates']) < 400]
        if near and near[0]['properties'].get('p'):
            props['p'] = near[0]['properties']['p']
        out.append({'type': 'Feature', 'properties': props, 'geometry': {'type': 'Point', 'coordinates': c}})
    print('by type:', json.dumps(counts))
    print('with FHWA truck space counts: %d' % sum(1 for x in out if 'p' in x['properties']))
    if len(out) < 15:
        print('only %d points; keeping the old file' % len(out))
        return
    os.makedirs(os.path.dirname(REST_OUT), exist_ok=True)
    with open(REST_OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('wrote %s: %d points' % (REST_OUT, len(out)))


if __name__ == '__main__':
    import sys
    if sys.argv[1:] == ['rest']:
        rest()
    else:
        main()
