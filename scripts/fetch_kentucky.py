"""Kentucky: truck network and truck weight classes from KYTC's Highway Information System (HIS).

Source: KYTC Spatial Services, "Ky_AllRoad_Assets_Flattened" (HIS assets on the state-maintained roads,
updated weekly), public ArcGIS map service:
  https://kygisserver.ky.gov/arcgis/rest/services/WGS84WM_Services/Ky_AllRoad_Assets_Flattened_WGS84WM/MapServer/0
KYTC data is provided as is and may be viewed, copied, distributed and used (KYTC DataMart disclaimer).

Fields used (KYTC HIS metadata, transportation.ky.gov/Planning/Documents/TR.pdf and TW.pdf):
  NATL_Truck_Network_Comm_Veh_Acc / NATL_Truck_Network_Route_Desc  truck network:
      1 federal designated truck route, 2 state designated truck route, 3 parkway, no trucks allowed,
      4 not a designated truck route, 5 no trucks allowed
  Truck_Weight_Limit_Class / Truck_Weight_Route_Description  weight class (603 KAR 5:066):
      AAA 80,000 lb, AA 62,000 lb, A 44,000 lb, C 36,000 lb gross

Only roads that differ from the normal are kept: designated truck routes (blue), no-trucks roads (red)
and roads with a weight class under AAA (brown dots). The values are read from the service first and
printed in the report, so a change in KYTC's coding shows up there.

Writes 1-degree map squares data/ky-truck/X_Y.json, rows [kind, name, coords, rule]:
kind route, no, weight. A thin download keeps the squares from last time.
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
NET, NET_DESC = 'NATL_Truck_Network_Comm_Veh_Acc', 'NATL_Truck_Network_Route_Desc'
WT, WT_DESC = 'Truck_Weight_Limit_Class', 'Truck_Weight_Route_Description'
OUT_DIR = 'data/ky-truck'
KY_CELL = 1          # must match KY_CELL in index.html
PAGE = 2000          # the service's maxRecordCount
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


def distinct(field, desc):
    data = get({'where': '1=1', 'outFields': field + ',' + desc, 'returnDistinctValues': 'true',
                'returnGeometry': 'false', 'f': 'json'})
    return [((f['attributes'].get(field) or '').strip(), (f['attributes'].get(desc) or '').strip())
            for f in data.get('features', [])]


def net_kind(value, desc):
    """(kind, rule) for a truck network value, or None for roads that are not special."""
    code = value.split()[0].rstrip('.-:') if value else ''
    if code in NET_CODES:
        return NET_CODES[code]
    text = (value + ' ' + desc).lower()
    said = (desc or value).rstrip('.') + ' (KYTC truck network).'
    if 'no truck' in text:
        return 'no', said
    if 'designated' in text and 'not' not in text:
        return 'route', said
    return None


def weight_rule(value, desc):
    cls = value.upper().replace('CLASS', '').strip()
    if cls in ('', 'AAA'):
        return None
    return WEIGHT_RULES.get(cls) or ('KYTC weight class %s%s.' % (cls, (': ' + desc) if desc else ''))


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
    nets = distinct(NET, NET_DESC)
    print('truck network values:', json.dumps(nets))
    weights = distinct(WT, WT_DESC)
    print('weight class values:', json.dumps(weights))
    net_rules = {v: net_kind(v, d) for v, d in nets if v and net_kind(v, d)}
    wt_rules = {v: weight_rule(v, d) for v, d in weights if v and weight_rule(v, d)}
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


if __name__ == '__main__':
    main()
