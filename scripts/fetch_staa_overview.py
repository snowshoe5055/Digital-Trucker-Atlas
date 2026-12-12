"""A light, simplified copy of the federal STAA National Network for the zoomed-out view.

The app normally loads full-detail routes in 1-degree squares once you zoom in. This file lets the map
show the whole network when zoomed out. The server simplifies the lines (about 1 km tolerance), and
the tiny pieces are joined into long lines and simplified again (about 500 m). Writes data/staa-overview.geojson. Run by .github/workflows/staa-overview.yml.
"""
import collections
import json
import time
import urllib.parse
import urllib.request

NN_URL = ('https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/'
          'NTAD_National_Network/FeatureServer/0/query')
OUT = 'data/staa-overview.geojson'
PAGE = 2000
TOLERANCE = 0.005  # degrees, about 500 m: plenty for a zoomed-out view

def merge(lines):
    # join pieces end to end where exactly two pieces meet
    ends = collections.defaultdict(list)
    segs = {}
    for i, l in enumerate(lines):
        l = [tuple(p) for p in l]
        if l[0] == l[-1] and len(l) < 3: continue
        segs[i] = l
        ends[l[0]].append(i); ends[l[-1]].append(i)
    used = set(); out = []
    def walk(line, i):
        while True:
            end = line[-1]
            nxt = [j for j in ends[end] if j not in used and j != i]
            if len(ends[end]) != 2 or not nxt: return line
            j = nxt[0]; used.add(j); s = segs[j]
            line = line + (s[1:] if s[0] == end else s[::-1][1:]); i = j
    for i, l in segs.items():
        if i in used: continue
        used.add(i)
        line = walk(list(l), i)
        line = walk(line[::-1], i)
        out.append(line)
    return out
def dp(pts, tol):
    if len(pts) < 3: return pts
    keep = [0, len(pts)-1]; stack = [(0, len(pts)-1)]
    while stack:
        a, b = stack.pop(); (x1,y1),(x2,y2) = pts[a], pts[b]
        dx, dy = x2-x1, y2-y1; n = (dx*dx+dy*dy) or 1e-12
        best, bi = 0, -1
        for k in range(a+1, b):
            x, y = pts[k]
            t = max(0, min(1, ((x-x1)*dx+(y-y1)*dy)/n))
            d = (x-x1-t*dx)**2 + (y-y1-t*dy)**2
            if d > best: best, bi = d, k
        if best > tol*tol: keep.append(bi); stack += [(a, bi), (bi, b)]
    return [pts[k] for k in sorted(keep)]


def get(params):
    url = NN_URL + '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.load(response)
        except Exception as err:
            if attempt == 2:
                raise
            print('  %s; trying again in a minute' % err)
            time.sleep(60)


def main():
    out = []
    last = 0
    for page in range(2000):
        # Ask for the next pieces after the last id seen; the server stops answering big offsets.
        data = get({'where': 'NN > 0 AND OBJECTID > %d' % last, 'outFields': 'OBJECTID', 'orderByFields': 'OBJECTID',
                    'outSR': '4326', 'f': 'geojson', 'maxAllowableOffset': '0.01', 'geometryPrecision': '3',
                    'resultRecordCount': PAGE})
        got = data.get('features', [])
        before = last
        for f in got:
            last = max(last, (f.get('properties') or {}).get('OBJECTID') or f.get('id') or 0)
            g = f.get('geometry')
            if not g:
                continue
            parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
            for part in parts:
                if len(part) >= 2:
                    out.append([p[:2] for p in part])
        print('page %d: %d features, up to id %d' % (page, len(got), last))
        if not got or last == before:
            break
        time.sleep(1)
    print('downloaded %d pieces' % len(out))
    lines = [dp(line, TOLERANCE) for line in merge(out)]
    feats = [json.dumps({'type': 'Feature', 'properties': {},
                         'geometry': {'type': 'LineString', 'coordinates': [[round(x, 3), round(y, 3)] for x, y in line]}},
                        separators=(',', ':')) for line in lines]
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(feats) + '\n]}\n')
    print('wrote %s: %d lines' % (OUT, len(feats)))


if __name__ == '__main__':
    main()
