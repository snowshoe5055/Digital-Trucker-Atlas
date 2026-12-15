"""Single restrictions found by hand (laws, city notices, news releases, signs) that no dataset covers.

The road shape comes from OpenStreetMap through Overpass, so each entry only needs the road, the area,
and what the restriction says. Writes data/manual-restrictions.geojson. Each feature carries its popup
text and kind: 'no' (no trucks, red dashes) or 'local' (no through trucks / local access only, orange).

Three ways an entry picks its road pieces:
  query + end_name     a road query, cut off at a named place (the Tail of the Dragon)
  street + frm + to    one city street from one cross street to another: the street's shape between the
                       two crossings (shared nodes), within 60 m of the line between them. All streets of
                       one box come in a single Overpass query
  ring                 roads inside a ring road (Atlanta's I-285): points inside the ring, leaving out the
                       last 400 m before the ring so the interchanges themselves aren't marked
An entry that finds nothing keeps its pieces from the last file, so a busy server never drops a restriction;
the whole step gives Overpass at most 15 minutes.
OpenStreetMap data (c) OpenStreetMap contributors, ODbL.
"""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

OUT = 'data/manual-restrictions.geojson'
# Tried in turn: one server's bad gateway (502) or busy reply shouldn't fail the whole step
OVERPASS_SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
                    'https://overpass.private.coffee/api/interpreter']

# Southwest Detroit truck ban (City of Detroit, effective Oct 6, 2025): https://detroitmi.gov/node/98251
DET_BOX = (42.285, -83.175, 42.345, -83.06)
DET_NOTE = ('Source: City of Detroit, Southwest Detroit truck restrictions, effective Oct 6, 2025 '
            '(detroitmi.gov/node/98251). Obey posted signs.')
DET_AREA = ('Part of the Southwest Detroit truck ban: also all streets between Vernor, the I-75 Service Drive '
            'and Woodmere, unless posted. Livernois Junction intermodal traffic: use the approved routes '
            '(I-94 Exit 212/212A).')
I75_SD = r'Fisher|Service Dr|I-75'
DET_NO = [   # street, from, to (regular expressions on OpenStreetMap street names)
    ('Livernois (Vernor to I-75 Service Dr.)', r'^Livernois', r'Vernor', I75_SD),
    ('Dragoon (Vernor to I-75 Service Dr.)', r'^Dragoon', r'Vernor', I75_SD),
    ('Clark (Toledo to I-75 Service Dr.)', r'^Clark ', r'^Toledo', I75_SD),
    ('Scotten (Toledo to I-75 Service Dr.)', r'^Scotten', r'^Toledo', I75_SD),
    ('W. Grand Blvd. (Toledo to I-75 Service Dr.)', r'Grand Boulevard|Grand Blvd', r'^Toledo', I75_SD),
    ('Lonyo (St. John to Michigan Ave.)', r'^Lonyo', r'^(Saint|St.?) John', r'^Michigan Av'),
    ('Central (Parkwood to Michigan Ave.)', r'^Central', r'^Parkwood', r'^Michigan Av'),
    ('Toledo (Livernois to Clark)', r'^Toledo', r'^Livernois', r'^Clark '),
]
DET_LOCAL = [
    ('Central (John Kronk to Parkwood)', r'^Central', r'^John Kronk', r'^Parkwood'),
    ('Lonyo (John Kronk to St. John)', r'^Lonyo', r'^John Kronk', r'^(Saint|St.?) John'),
    ('Vernor (Woodmere to Dix)', r'Vernor', r'^Woodmere', r'^Dix'),
    ('Vernor (I-75 Service Dr. to Livernois)', r'Vernor', I75_SD, r'^Livernois'),
    ('Springwells (Vernor to I-75 Service Dr.)', r'^Springwells', r'Vernor', I75_SD),
]

RESTRICTIONS = [
    {
        'kind': 'no',
        'title': 'No trucks over 30 feet',
        'name': 'US 129 "Tail of the Dragon", Blount County, TN',
        'desc': 'From the Tennessee/North Carolina line (Deals Gap) to Tabcat Bridge (log mile 11.19). '
                'Applies to vehicles over 30 feet long.',
        'note': 'Source: TDOT news release, Dec 2, 2014. Obey posted signs.',
        # US 129 inside Tennessee, near the Dragon; cut off at Tabcat Bridge
        'query': ('area["ISO3166-2"="US-TN"]->.tn;'
                  'way["highway"]["ref"~"(^|;)US 129($|;)"](area.tn)(35.45,-84.05,35.60,-83.88);'),
        'end_name': 'Tabcat',
        'end_box': (35.40, -84.10, 35.70, -83.80),
        'fallback_end_lat': 35.545,
    },
    {
        'kind': 'local',
        'title': 'No through trucks inside I-285',
        'name': 'I-75, I-85, I-20 and GA 400 inside the Perimeter (I-285), Atlanta',
        'desc': 'Vehicles with more than six wheels and commercial vehicles may use these Interstates inside '
                'I-285 only to pick up or deliver inside the Perimeter, or to reach their terminal, a repair '
                'shop or the driver\'s home inside it. Through trucks use I-285. Fine $150 ($1,000 during a '
                'declared winter weather emergency).',
        'note': 'Source: Georgia law, O.C.G.A. 40-6-51. Obey posted signs.',
        'box': (33.60, -84.62, 34.00, -84.18),
        'ring': '(^|;)I 285($|;)',
        'roads': '(^|;)(I 75|I 85|I 20|GA 400|SR 400)($|;)',
    },
] + [
    {'kind': 'no', 'title': 'No truck traffic', 'name': '%s, Southwest Detroit' % name,
     'desc': 'No truck traffic. ' + DET_AREA, 'note': DET_NOTE,
     'box': DET_BOX, 'street': st, 'frm': a, 'to': b}
    for name, st, a, b in DET_NO
] + [
    {'kind': 'local', 'title': 'Local truck access only', 'name': '%s, Southwest Detroit' % name,
     'desc': 'Trucks only for local deliveries on this stretch. ' + DET_AREA, 'note': DET_NOTE,
     'box': DET_BOX, 'street': st, 'frm': a, 'to': b}
    for name, st, a, b in DET_LOCAL
]


START = time.time()
BUDGET = 15 * 60   # seconds for the whole step; after that, entries keep their pieces from the last file


def overpass(query):
    body = urllib.parse.urlencode({'data': '[out:json][timeout:60];' + query}).encode()
    last_error = None
    for attempt in range(2):
        for server in OVERPASS_SERVERS:
            if time.time() - START > BUDGET:
                raise RuntimeError('out of time for Overpass (%d s)' % BUDGET)
            try:
                request = urllib.request.Request(server, data=body,
                                                 headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
                with urllib.request.urlopen(request, timeout=75) as response:
                    return json.load(response)
            except Exception as err:
                last_error = err
                print('  %s: %s' % (server, err))
        time.sleep(20)
    raise RuntimeError('all Overpass servers failed: %s' % last_error)


def box_text(box):
    return '(%s,%s,%s,%s)' % box


def xy(p, lat0):
    """Lon/lat to metres (flat, fine for a few km)."""
    return (p[0] * 111320 * math.cos(math.radians(lat0)), p[1] * 110540)


def runs(points, keep):
    """Split a way into pieces of consecutive kept points."""
    out, cur = [], []
    for p, k in zip(points, keep):
        if k:
            cur.append(p)
        else:
            if len(cur) >= 2:
                out.append(cur)
            cur = []
    if len(cur) >= 2:
        out.append(cur)
    return out


def way_points(way):
    return [[round(g['lon'], 6), round(g['lat'], 6)] for g in way.get('geometry', [])]


def by_end(item):
    ways = overpass(item['query'] + 'out geom;')['elements']
    end_lat = item.get('fallback_end_lat')
    if item.get('end_name'):
        ends = overpass('way["name"~"%s",i]%s;out center;' % (item['end_name'], box_text(item['end_box'])))['elements']
        lats = [e['center']['lat'] for e in ends if 'center' in e]
        if lats:
            end_lat = min(lats)
        print('  end point: %s (found %d matches)' % (end_lat, len(lats)))
    pieces = []
    for way in ways:
        pts = [p for p in way_points(way) if end_lat is None or p[1] <= end_lat]
        if len(pts) >= 2:
            pieces.append(pts)
    return pieces


STREET_CACHE = {}


def street_ways(item):
    """All named streets of every entry in the same box, in one query (kept for the other entries)."""
    box = item['box']
    if box not in STREET_CACHE:
        names = '|'.join(sorted({x for e in RESTRICTIONS if e.get('box') == box and 'street' in e
                                 for x in (e['street'], e['frm'], e['to'])}))
        q = 'way["highway"]["name"~"%s",i]%s;out body geom;' % (names, box_text(box))
        STREET_CACHE[box] = [w for w in overpass(q)['elements'] if w['type'] == 'way']
        print('  %d named street ways in the box' % len(STREET_CACHE[box]))
    return STREET_CACHE[box]


def named(ways, pattern):
    rx = re.compile(pattern, re.I)
    return [w for w in ways if rx.search((w.get('tags') or {}).get('name', ''))]


def crossing(street, cross):
    """Middle of the nodes the street shares with the cross street (two for a divided road)."""
    where = {}
    for w in street:
        for nid, g in zip(w.get('nodes', []), w.get('geometry', [])):
            where[nid] = (g['lon'], g['lat'])
    other = {nid for w in cross for nid in w.get('nodes', [])}
    pts = [where[n] for n in where if n in other]
    if not pts:
        return None
    return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)], len(pts)


def between(points, a, b, side=60, slack=15):
    """Keep points whose foot falls between a and b and lie within `side` metres of the line a-b."""
    lat0 = (a[1] + b[1]) / 2
    ax, ay = xy(a, lat0)
    bx, by = xy(b, lat0)
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    if length < 1:
        return []
    keep = []
    for p in points:
        px, py = xy(p, lat0)
        along = ((px - ax) * dx + (py - ay) * dy) / length
        off = abs((px - ax) * dy - (py - ay) * dx) / length
        keep.append(-slack <= along <= length + slack and off <= side)
    return keep


def by_street(item):
    ways = street_ways(item)
    street = named(ways, item['street'])
    a = crossing(street, [w for w in named(ways, item['frm']) if w not in street])
    b = crossing(street, [w for w in named(ways, item['to']) if w not in street])
    if not a or not b:
        print('  cross street not found: from %s, to %s' % ('ok' if a else 'MISSING', 'ok' if b else 'MISSING'))
        return []
    print('  from %s (%d nodes) to %s (%d nodes)' % (a[0], a[1], b[0], b[1]))
    lat0 = a[0][1]
    (ax, ay), (bx, by) = xy(a[0], lat0), xy(b[0], lat0)
    if math.hypot(ax - bx, ay - by) < 150:
        print('  crossings only %d m apart: a name probably matched the wrong street; check this entry by hand'
              % math.hypot(ax - bx, ay - by))
        return []
    pieces = []
    for way in street:
        pts = way_points(way)
        pieces += runs(pts, between(pts, a[0], b[0]))
    return pieces


def hull(points):
    """Convex hull (monotone chain), counter-clockwise."""
    pts = sorted(set(map(tuple, points)))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def inside(p, poly):
    hit = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > p[1]) != (yj > p[1]) and p[0] < (xj - xi) * (p[1] - yi) / (yj - yi) + xi:
            hit = not hit
        j = i
    return hit


def by_ring(item, gap=400):
    q = 'way["highway"="motorway"]["ref"~"%s|%s"]%s;out geom;' % (item['ring'], item['roads'], box_text(item['box']))
    found = overpass(q)['elements']
    ring_rx, road_rx = re.compile(item['ring']), re.compile(item['roads'])
    ring_ways = [w for w in found if ring_rx.search((w.get('tags') or {}).get('ref', ''))]
    ways = [w for w in found if w not in ring_ways and road_rx.search((w.get('tags') or {}).get('ref', ''))]
    ring_pts = [p for w in ring_ways for p in way_points(w)]
    if len(ring_pts) < 50:
        print('  ring road not found (%d points)' % len(ring_pts))
        return []
    poly = hull(ring_pts)
    lat0 = sum(p[1] for p in ring_pts) / len(ring_pts)
    ring_xy = [xy(p, lat0) for p in ring_pts[::3]]
    pieces = []
    for way in ways:
        pts = way_points(way)
        keep = []
        for p in pts:
            px, py = xy(p, lat0)
            keep.append(inside(p, poly) and min(math.hypot(px - rx, py - ry) for rx, ry in ring_xy) > gap)
        pieces += runs(pts, keep)
    print('  ring %d points, %d road ways' % (len(ring_pts), len(ways)))
    return pieces


def main():
    old = {}
    if os.path.exists(OUT):
        with open(OUT) as f:
            for feat in json.load(f).get('features', []):
                old.setdefault(feat['properties'].get('name'), []).append(feat)
    features = []
    for item in RESTRICTIONS:
        print(item['name'])
        try:
            if 'ring' in item:
                pieces = by_ring(item)
            elif 'street' in item:
                pieces = by_street(item)
            else:
                pieces = by_end(item)
        except Exception as err:
            print('  failed: %s' % err)
            pieces = []
        props = {k: item[k] for k in ('kind', 'title', 'name', 'desc', 'note')}
        if pieces:
            for pts in pieces:
                features.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': pts},
                                 'properties': props})
            print('  %d road pieces' % len(pieces))
        else:
            kept = old.get(item['name'], [])
            for feat in kept:
                feat['properties'] = props
            features += kept
            print('  NOTHING FOUND: kept %d pieces from the last file' % len(kept))
        time.sleep(2)
    if features:
        with open(OUT, 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('%d pieces in all' % len(features))


if __name__ == '__main__':
    main()
