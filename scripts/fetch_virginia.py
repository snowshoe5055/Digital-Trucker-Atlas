"""Virginia: VDOT Designated Truck Routes and Restrictions.

Source: VDOT Traffic Engineering, "Designated Truck Routes and Restrictions" (Virginia Roads open data,
https://virginiaroads-vdot.opendata.arcgis.com/maps/f7bdeaebb1874a03b1d2f36803816b38/about), map service
  https://vdotgisportal.vdot.virginia.gov/env/rest/services/AGOL/Designated_Truck_Routes_and_Restrictions/FeatureServer
  layer 0  Virginia Designated Highways for STAA Vehicles (codes 1 Federal STAA routes / National Network,
           2 Virginia STAA routes off the National Network, one mile of access off the route allowed,
           3 Virginia STAA routes with no access off the route except by Virginia permit)
  layer 1  Highways with Restrictions on Vehicle Type or Length (codes 31-34 "not recommended",
           4, 10-26, 36, 60-64 restricted highways). Both layers return every record, so each layer
           keeps only its own codes.
Built from VDOT's road referencing system, updated nightly.

PERMISSION: VDOT (Ellen Porter, Legal Operations Manager, Dec 15 2026) allowed use in this free,
open-source map: the data is provided "as is", VDOT makes no warranties and disclaims all liability,
no credit is required (we credit VDOT anyway), and VDOT's logo may not be used.
See docs/permissions/README.md.

Writes 1-degree map squares data/va-truck/X_Y.json (index.json lists them), rows [kind, name, coords, rule]:
kind nn (codes 1 and 2), access (code 3: no access off the route without a permit),
no (restricted highway), advisory (not recommended for trucks). Ended restrictions are left out.
A thin download keeps the squares from last time.
"""
import json
import math
import os
import shutil
import time
import urllib.parse
import urllib.request

BASE = ('https://vdotgisportal.vdot.virginia.gov/env/rest/services/AGOL/'
        'Designated_Truck_Routes_and_Restrictions/FeatureServer/%d/query')
OUT_DIR = 'data/va-truck'
VA_CELL = 1          # must match VA_CELL in index.html
PAGE = 2000          # the service's maxRecordCount
SIMPLIFY = 0.00003   # degrees (about 3 m): drops only points that don't change the drawn line
MIN_ROWS = 200       # fewer than this means a broken download: keep last time's squares
FIELDS = ('TRUCKZONE_TYPE_CD,TRUCKZONE_TYPE_NM,TRUCKZONE_TYPE_DSC,RTE_COMMON_NM,RTE_NM,START_LABEL_TXT,'
          'END_LABEL_TXT,COMMENT_TXT,TERMINATION_DT')


def get(layer, params, tries=3):
    body = urllib.parse.urlencode(params).encode()
    for attempt in range(tries):
        try:
            request = urllib.request.Request(BASE % layer, data=body,
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=300) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('VDOT service did not answer')


def pages(layer):
    offset = 0
    while True:
        # VDOT's server refuses f=geojson and outSR (error 400), so plain JSON in its own NAD83 degrees
        # (within about a meter of WGS84, finer than the map draws)
        data = get(layer, {'where': '1=1', 'outFields': FIELDS, 'returnGeometry': 'true',
                           'orderByFields': 'OBJECTID', 'resultOffset': offset,
                           'resultRecordCount': PAGE, 'f': 'json'})
        feats = data.get('features', [])
        for f in feats:
            yield {'properties': f.get('attributes') or {},
                   'geometry': {'type': 'MultiLineString', 'coordinates': (f.get('geometry') or {}).get('paths') or []}}
        if len(feats) < PAGE and not data.get('exceededTransferLimit'):
            return
        offset += len(feats)
        time.sleep(1)   # be gentle with VDOT's server


def kind_of(layer, code):
    try:
        n = int(str(code).strip())
    except (TypeError, ValueError):
        return None
    if layer == 0:
        return {1: 'nn', 2: 'nn', 3: 'access'}.get(n)
    # Layer 1 also lists the STAA codes; only VDOT's restriction codes (as its own map draws them) are kept
    if 31 <= n <= 34:
        return 'advisory'
    if n == 4 or 10 <= n <= 26 or n == 36 or 60 <= n <= 64:
        return 'no'
    return None


def clean(text):
    return ' '.join(str(text or '').split())


def rule_of(p):
    parts = []
    # TRUCKZONE_TYPE_NM is a short code ("NoThruTruck", "NRTT"); the description says it in words
    desc = clean(p.get('TRUCKZONE_TYPE_DSC')) or clean(p.get('TRUCKZONE_TYPE_NM'))
    if desc:
        parts.append(desc.rstrip('.') + '.')
    start, end = clean(p.get('START_LABEL_TXT')), clean(p.get('END_LABEL_TXT'))
    if start or end:
        parts.append('From %s to %s.' % (start or '?', end or '?'))
    comment = clean(p.get('COMMENT_TXT'))
    if comment:
        parts.append(comment.rstrip('.') + '.')
    return ' '.join(parts)


def ended(p):
    t = p.get('TERMINATION_DT')
    return isinstance(t, (int, float)) and t / 1000 < time.time()


def simplify(pts, tol=SIMPLIFY):
    """Douglas-Peucker (same as fetch_nc.py)."""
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


def main():
    rows, counts, types = [], {}, {}
    for layer in (0, 1):
        seen = 0
        for feat in pages(layer):
            seen += 1
            p = feat.get('properties') or {}
            code = clean(p.get('TRUCKZONE_TYPE_CD'))
            key = 'layer %d code %s: %s | %s' % (layer, code, clean(p.get('TRUCKZONE_TYPE_NM')),
                                               clean(p.get('TRUCKZONE_TYPE_DSC'))[:120])
            types[key] = types.get(key, 0) + 1
            kind = kind_of(layer, code)
            if not kind:
                continue
            if ended(p):
                counts['ended (left out)'] = counts.get('ended (left out)', 0) + 1
                continue
            name = clean(p.get('RTE_COMMON_NM')) or clean(p.get('RTE_NM'))
            rule = rule_of(p) if layer == 1 else (clean(p.get('TRUCKZONE_TYPE_DSC')) or clean(p.get('TRUCKZONE_TYPE_NM')))
            for coords in lines(feat.get('geometry')):
                pts = [[round(c[0], 5), round(c[1], 5)] for c in coords]
                pts = simplify([q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]])
                if len(pts) >= 2:
                    rows.append([kind, name, pts, rule])
                    counts[kind] = counts.get(kind, 0) + 1
        print('layer %d: %d records' % (layer, seen))
    print('types:')
    for key in sorted(types):
        print('  %s  x%d' % (key, types[key]))
    print('pieces by kind:', json.dumps(counts))
    if len(rows) < MIN_ROWS:
        print('only %d pieces; keeping the old squares' % len(rows))
        return
    cells = {}
    for row in rows:
        lon, lat = row[2][len(row[2]) // 2]
        cells.setdefault('%d_%d' % (math.floor(lon / VA_CELL), math.floor(lat / VA_CELL)), []).append(row)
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
    print('wrote %s: %d pieces in %d squares, %.1f MB' % (OUT_DIR, len(rows), len(cells), total / 1e6))


if __name__ == '__main__':
    main()
