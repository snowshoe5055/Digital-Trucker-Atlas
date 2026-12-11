"""North Carolina: truck route and restriction codes from NCDOT's Road Characteristics file.

NCDOT publishes NCRouteCharacteristics (statewide road arcs, updated quarterly) at
https://xfer.services.ncdot.gov/gisdot/DistDOTData/NCRouteCharacteristics.gdb.zip
The data job downloads it at most once a month and cuts out the truck rows with GDAL into
/tmp/nc-truck.geojsonseq. This script turns that into data/nc-truck.geojson.

Fields used (NCDOT field descriptions):
  TrkRoute  2 = parkway, trucks/commercial vehicles prohibited
            3 = trucks/commercial vehicles prohibited during specific periods
            4 = trucks/commercial vehicles prohibited
            5 = designated truck route (federally approved)
  PostedRoute  ordinance number: secondary road where trucks over 13,000 lb axle weight are prohibited

The file is big (tens of thousands of road pieces), so it is written as 1-degree map squares
(data/nc-truck/X_Y.json, rows [kind, name, coords, ordinance]) that the app loads as you pan.
Kinds: parkway, no, time, route, posted. A thin result keeps the squares from last time.
"""
import json
import os

IN = '/tmp/nc-truck.geojsonseq'
OUT_DIR = 'data/nc-truck'   # 1-degree map squares X_Y.json: [kind, name, coords, ordinance]
NC_CELL = 1                 # must match NC_CELL in index.html
SIMPLIFY = 0.00003          # degrees (about 3 m): drops points that don't change the drawn line
KINDS = {
    '2': ('parkway', 'Parkway: trucks and commercial vehicles prohibited.'),
    '3': ('time', 'Trucks and commercial vehicles prohibited during certain hours. Not a designated truck route.'),
    '4': ('no', 'Trucks and commercial vehicles prohibited.'),
    '5': ('route', 'NCDOT designated truck route (federally approved).'),
}
POSTED = 'Posted route: trucks over 13,000 lb axle weight prohibited by ordinance.'


def pick(props, *names):
    low = {k.lower(): v for k, v in props.items()}
    for name in names:
        v = low.get(name.lower())
        if v not in (None, '', ' '):
            return v
    return ''


def code(value):
    if value in (None, ''):
        return ''
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return str(value).strip()


def lines(geom):
    if not geom:
        return []
    if geom['type'] == 'LineString':
        return [geom['coordinates']]
    if geom['type'] == 'MultiLineString':
        return geom['coordinates']
    return []


def simplify(pts, tol=SIMPLIFY):
    """Douglas-Peucker line simplification."""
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


def main():
    if not os.path.exists(IN):
        print('no NCDOT truck file; keeping the old data')
        return
    out, counts, fields = [], {}, None   # out: [kind, name, coords, ordinance]
    with open(IN) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            p = feat.get('properties') or {}
            if fields is None:
                fields = sorted(p)
                print('fields:', fields)
                print('sample:', json.dumps(p)[:800])
            trk = code(pick(p, 'TrkRoute'))
            posted = pick(p, 'PostedRoute')
            name = pick(p, 'StreetName', 'RouteName', 'RoadName', 'Name', 'RouteNumber', 'RouteId')
            kinds = []
            if trk in KINDS:
                kinds.append(KINDS[trk])
            elif trk:
                counts['other TrkRoute ' + trk] = counts.get('other TrkRoute ' + trk, 0) + 1
            if posted:
                kinds.append(('posted', POSTED))
            for kind, rule in kinds[:1]:   # one line per road piece: the truck route code wins over posting
                counts[kind] = counts.get(kind, 0) + 1
                street = str(pick(p, 'StreetName') or '')
                route = str(pick(p, 'RouteName') or '')
                label = street if not route or route in street else (street + ' (' + route + ')' if street else route)
                for coords in lines(feat.get('geometry')):
                    pts = simplify([[round(c[0], 5), round(c[1], 5)] for c in coords])
                    if len(pts) < 2:
                        continue
                    out.append([kind, label, pts, str(posted) if kind == 'posted' else ''])
    print('pieces by kind:', json.dumps(counts))
    if len(out) < 500:
        print('only %d pieces; keeping the old squares' % len(out))
        return
    import math
    import shutil
    cells = {}
    for row in out:
        lon, lat = row[2][len(row[2]) // 2]
        cells.setdefault('%d_%d' % (math.floor(lon / NC_CELL), math.floor(lat / NC_CELL)), []).append(row)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    os.makedirs(OUT_DIR)
    total = 0
    for key, rows in cells.items():
        with open('%s/%s.json' % (OUT_DIR, key), 'w') as f:
            json.dump(rows, f, separators=(',', ':'))
        total += os.path.getsize('%s/%s.json' % (OUT_DIR, key))
    print('wrote %s: %d pieces in %d squares, %.1f MB' % (OUT_DIR, len(out), len(cells), total / 1e6))


if __name__ == '__main__':
    main()
