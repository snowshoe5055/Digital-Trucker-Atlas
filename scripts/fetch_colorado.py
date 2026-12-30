"""Colorado: low clearances, posted state bridges, chain-up areas, mountain road rules, weigh stations.

Writes data/co-truck.geojson         k rule = a stretch of road (h: ban, lane or chain; q badge, n name, t words), k bridge = posted bridge
                                       (a single truck, b tractor-trailer, d truck and trailer, tons; no tons = black on CDOT's map, none listed),
                                       k chain = chain-up area (d direction, m mile)
       data/co-clearances.geojson    heights under 15 ft 0 in on CDOT's list (m = highest part, d = each direction)
       data/official-stops/CO-weigh.geojson

All from CDOT's own map layers (freight.colorado.gov). Heights: for "A over B" the truck is on B, whatever highway the row is filed under; ROADS below
says which road it is, checked by hand in December 2026. Weight limits: CDOT colors bridges for overweight permits (yellow, orange, black). Black ones and
the few others with tons are posted. The tons are for the three trucks on the sign.
RULES, typed in December 2026: Senate Bill 24-100 (left lane and chains), CDOT's restriction list (CO 82), the National Park Service (US 34).
The lines are cut out of CDOT's highway lines by milepost. Work zones, closures and oversize permit rules are not here: they change every week (cotrip.org).
WEIGH: the State Patrol's port of entry list and CDOT's port layer, each scale found on USGS aerial photos.
Run offline: python scripts/fetch_colorado.py FOLDER (with the LAYERS as .geojson files in it).
"""
import collections
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

CDOT = 'https://services.arcgis.com/yzB9WM8W0BO3Ql7d/ArcGIS/rest/services/'
LAYERS = {
    'heights': (CDOT + 'Bridges_Vertical_Clearance/FeatureServer/0', 'Minimum_Clearance__inches_ < 180'),
    'weights': (CDOT + 'Bridge_Weight_Limit/FeatureServer/0', '1=1'),
    'chains': (CDOT + 'Chain_Stations/FeatureServer/0', '1=1'),
    'highways': (CDOT + 'PILOT_ESCORT_HIGHWAYS_Updated/FeatureServer/0', '1=1'),
}
NS, EW = ('northbound', 'southbound'), ('eastbound', 'westbound')
# CDOT's bridge number: the road the truck is on, what is overhead, its directions. Bridges side by side over the same road are one spot.
ROADS = {
    'E-17-A': ('CO 265 (Brighton Boulevard)', 'the railroad', NS),
    'J-09-C': ('the US 50 service road west of Gunnison', 'the steel truss of the Gunnison River bridge', None),
    'J-09-D': ('the US 50 service road west of Gunnison', 'the steel truss of the second Gunnison River bridge', None),
    'F-15-AY': ('US 6 (Clear Creek Canyon)', 'Tunnel No. 1', EW), 'F-15-AX': ('US 6 (Clear Creek Canyon)', 'Tunnel No. 2', EW),
    'F-15-AW': ('US 6 (Clear Creek Canyon)', 'Tunnel No. 3', EW), 'F-15-Y': ('US 6 (Clear Creek Canyon)', 'Tunnel No. 5', EW),
    'F-15-X': ('US 6 (Clear Creek Canyon)', 'Tunnel No. 6', EW),
    'E-16-EO': ('I-25', 'Speer Boulevard', NS), 'E-16-EW': ('I-25', 'Speer Boulevard', NS),
    'C-17-AS': ('a county road at I-25 mile 249', 'I-25', None), 'C-17-AT': ('a county road at I-25 mile 249', 'I-25', None),
    'D-20-G': ('CO 144', 'I-76', None), 'C-22-AT': ('Hospital Road', 'I-76', None),
    'A-17-AG': ('the frontage road at I-25 mile 290', 'I-25', None), 'A-17-AH': ('the frontage road at I-25 mile 290', 'I-25', None),
    'A-17-AE': ('the frontage road at I-25 mile 289', 'I-25', None), 'A-17-AF': ('the frontage road at I-25 mile 289', 'I-25', None),
    'A-17-AI': ('the frontage road at I-25 mile 291', 'I-25', None), 'A-17-AJ': ('the frontage road at I-25 mile 291', 'I-25', None),
    'F-16-DA': ('I-25', '23rd Avenue', NS), 'E-16-YA': ('I-25', '15th Street', NS),
    'I-17-FW': ('US 24 Business (Colorado Springs)', 'a sign bridge', EW),
    'K-18-R': ('US 50 Business eastbound (Pueblo)', 'the steel truss of the Arkansas River bridge', None),
    'D-19-R': ('County Road 386', 'I-76', None), 'D-19-S': ('County Road 386', 'I-76', None),
    'F-16-UA': ('the north access road at US 285 mile 239', 'US 285', None),
    'L-06-P': ('US 550 (south of Ouray)', 'the tunnel', NS), 'F-13-X & F-13-Y': ('I-70', 'the Eisenhower Tunnel', EW),
    'C-21-BB': ('Barlow Road (County Road 20)', 'I-76', None), 'C-21-BA': ('Barlow Road (County Road 20)', 'I-76', None),
    'F-08-BI': ('the ramp at I-70 mile 125 (Glenwood Canyon)', 'I-70 eastbound', None),
    'F-09-AS': ('US 6', 'the steel truss of the Eagle River bridge', EW),
    'F-20-BA': ('the US 40 frontage road (Yale Avenue)', 'I-70', None), 'F-20-BB': ('the US 40 frontage road (Yale Avenue)', 'I-70', None),
    'B-15-E': ('CO 14 (Poudre Canyon)', 'the tunnel', EW), 'F-14-Y': ('I-70', 'the I-70 Business bridge at Idaho Springs', EW),
    'D-15-AS': ('CO 119 (Boulder Canyon)', 'the tunnel', None),
    'E-16-YF': ('US 36', '80th Avenue', EW), 'E-16-YK': ('US 36', 'a footbridge', EW), 'E-16-FK': ('US 36', 'CO 121 (Wadsworth)', EW), 'E-16-HV': ('US 36', 'CO 121 (Wadsworth)', EW),
    'E-16-FO': ('US 36', 'CO 95 (Sheridan)', EW), 'E-16-KZ': ('US 36', 'CO 170 (McCaslin)', EW), 'E-16-QT': ('US 36', 'Cherryvale Road', EW), 'E-16-XU': ('US 36', 'CO 128 (120th Avenue)', EW),
    'E-17-EK': ('US 85', 'the railroad', NS), 'E-17-EM': ('US 6', 'the railroad', None),
    'H-17-W': ('CO 105', 'the railroad', None), 'K-01-C': ('CO 90', 'the steel truss of the Dolores River bridge', EW),
    'F-08-AJ': ('the I-70 service road at mile 133', 'the steel truss of the Colorado River bridge', None),
    'E-15-C': ('CO 72', 'the railroad', None), 'F-16-EK': ('US 6', 'CO 88 (Federal Boulevard)', EW), 'F-16-EL': ('US 6', 'Knox Court', EW),
    'F-17-CO': ('CO 88 (Belleview Avenue)', 'I-25', EW), 'E-16-DI': ('CO 95 (Sheridan Boulevard)', 'I-70', NS),
    'G-04-B': ('US 6', 'the railroad', None), 'C-22-A': ('County Road 24', 'I-76', None), 'L-22-H': ('US 50', 'the railroad', EW),
}
STREAMS = {'ELK CREEK': 'Elk Creek', 'SHOSHONE INTAKE AR': 'the Shoshone intake', 'FOUNTAIN CREEK': 'Fountain Creek', 'COW CREEK AR': 'Cow Creek', 'BOB CREEK CANAL': 'the Bob Creek Canal',
           'N FK PURGATOIRE RIVER': 'the North Fork Purgatoire River', 'DRAW': 'a draw', 'LOUDEN CANAL': 'the Louden Canal', 'LOW LINE DITCH': 'the Low Line Ditch',
           'SH 69 ML OVER DRAW': 'a draw', 'SAGUACHE CREEK': 'Saguache Creek', 'OVER SOUTH PLATTE RIVER': 'the South Platte River', 'CR 8 OVER I-76': 'I-76'}
CARRIES = {'F-08-L': 'Hanging Lake rest area access road', 'L-05-C': 'Farm road off US 550', 'C-16-AB': 'Access road east of US 287', 'I-17-H': 'US 24 Business (Colorado Springs)', 'O-03-J': 'US 160 Business (Mancos)',
           'D-18-BO': 'County Road 8'}
PLACES = {'I-17-H': (-104.885, 38.856494), 'A-25-AR': (-102.804986, 40.843236)}     # rows with no point: CDOT's own columns, and the federal list
GONE = {'E-17-FX'}      # the old I-70 viaduct in Denver, taken down in 2022

SB100 = 'State law (SB 24-100).'
CHAINS = 'September 1 to May 31, commercial vehicles of 16,001 lb or more must carry enough chains (or approved traction devices) on this road, even in dry weather.\nWhen the chain law is on, you must put them on.'
LEFT = 'Commercial vehicles may not use the far left lane here, except when the law requires or allows them to pass.\nBoth directions. ' + SB100
RULES = [   # route pieces with mileposts, kind, badge, name, words
    ([('070A', 115.5, 131)], 'lane', 'KEEP RIGHT', 'I-70 Glenwood Canyon, miles 115.5 to 131', LEFT + '\nSpeeding fines for commercial drivers can be doubled in the canyon where signs say so.'),
    ([('070A', 169.5, 173)], 'lane', 'KEEP RIGHT', 'I-70 Dowd Junction, miles 169.5 to 173', LEFT),
    ([('070A', 180, 190.5)], 'lane', 'KEEP RIGHT', 'I-70 Vail Pass, miles 180 to 190.5', LEFT),
    ([('070A', 205.5, 221)], 'lane', 'KEEP RIGHT', 'I-70 Eisenhower Tunnel approaches, miles 205.5 to 221', LEFT),
    ([('070A', 224, 228.5)], 'lane', 'KEEP RIGHT', 'I-70 Georgetown Hill, miles 224 to 228.5', LEFT),
    ([('070A', 243, 247)], 'lane', 'KEEP RIGHT', 'I-70 Floyd Hill, miles 243 to 247', LEFT),
    ([('082A', 42, 79)], 'ban', '35 FT', 'CO 82 Independence Pass, miles 42 to 79', 'No vehicles over 35 ft long, any time the pass is open. No tractor-trailers.\nThe pass is closed in winter.'),
    ([('034A', 15, 59)], 'ban', 'NO SEMIS', 'US 34 Trail Ridge Road (Rocky Mountain National Park)', 'The park does not allow tractor-trailers. Two and three axle trucks need a commercial permit.\nThe road over the top is closed in winter.'),
    ([('070A', 133, 259)], 'chain', 'CHAINS', 'I-70, Dotsero to Morrison (miles 133 to 259)', CHAINS),
    ([('009B', 63, 63.732), ('009C', 64.673, 97)], 'chain', 'CHAINS', 'CO 9, Fairplay to Frisco (miles 63 to 97)', CHAINS),
    ([('040A', 0, 256)], 'chain', 'CHAINS', 'US 40, west of Empire (mile 256)', CHAINS),
    ([('050A', 31.76, 225)], 'chain', 'CHAINS', 'US 50, west of Salida (mile 225)', CHAINS),
    ([('160A', 0, 304)], 'chain', 'CHAINS', 'US 160, west of Walsenburg (mile 304)', CHAINS),
    ([('285A', 0, 34.102), ('285B', 51.159, 126.48), ('285C', 126.853, 148.065), ('285D', 161.789, 250)], 'chain', 'CHAINS', 'US 285, west of Morrison (mile 250)', CHAINS),
    ([('550A', 0, 16.561), ('550B', 20.916, 130)], 'chain', 'CHAINS', 'US 550, New Mexico to Montrose (miles 0 to 130)', CHAINS),
]
STATIONS = {    # CDOT's names in capitals or with mileposts, spelled out
    'LARKSPUR REST AREA (CLOSED) | CHAIN STATION MP-170': 'Larkspur (old rest area)',
}
WEIGH = [   # on the scale or the scale house
    (-108.60822, 37.31429, 'Cortez port of entry', 'US 160 and US 491, south of Cortez, both directions'),
    (-105.61254, 39.76491, 'Dumont port of entry', 'I-70 eastbound, mile 234'),
    (-105.61618, 39.76623, 'Dumont port of entry', 'I-70 westbound, mile 234'),
    (-105.00037, 40.55680, 'Fort Collins port of entry', 'I-25 northbound, mile 267'),
    (-105.00120, 40.55670, 'Fort Collins port of entry', 'I-25 southbound, mile 267'),
    (-103.89767, 40.24471, 'Fort Morgan port of entry', 'I-76 eastbound, mile 74'),
    (-103.89790, 40.24566, 'Fort Morgan port of entry', 'I-76 westbound, mile 74'),
    (-102.62752, 38.11450, 'Lamar port of entry', 'US 50 and US 287 eastbound, north of Lamar'),
    (-102.62800, 38.11510, 'Lamar port of entry', 'US 50 and US 287 westbound, north of Lamar'),
    (-103.68570, 39.27290, 'Limon port of entry', 'I-70 eastbound, mile 360'),
    (-103.68570, 39.27380, 'Limon port of entry', 'I-70 westbound, mile 360'),
    (-108.81964, 39.17815, 'Loma port of entry', 'I-70 eastbound, mile 14, near the Utah line'),
    (-108.82512, 39.18085, 'Loma port of entry', 'I-70 westbound, mile 14, near the Utah line'),
    (-104.86363, 39.10040, 'Monument port of entry', 'I-25 northbound, mile 161'),
    (-104.86464, 39.10050, 'Monument port of entry', 'I-25 southbound, mile 161'),
    (-104.82080, 40.19350, 'Platteville port of entry', 'US 85, mile 249, in the middle of the road, both directions'),
    (-104.52010, 37.13670, 'Trinidad port of entry', 'I-25 exit 11, both directions. The scale is on the northbound side'),
]


def get(name):
    url, where = LAYERS[name]
    if len(sys.argv) > 1:
        d = json.load(open('%s/%s.geojson' % (sys.argv[1], name)))
        return d if isinstance(d, list) else d['features']

    def ask(q):
        for turn in range(4):
            try:
                page = json.load(urllib.request.urlopen(urllib.request.Request(url + '/query?' + urllib.parse.urlencode(q),
                                                                               headers={'User-Agent': 'Digital Trucker Atlas'}), timeout=180))
                if 'error' in page:
                    raise RuntimeError(str(page)[:200])
                return page
            except Exception:
                if turn == 3:
                    raise
                time.sleep(15)
    ids = sorted(ask({'where': where, 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or [])
    out = []
    for i in range(0, len(ids), 50):
        out += ask({'objectIds': ','.join(map(str, ids[i:i + 50])), 'outFields': '*', 'outSR': 4326, 'geometryPrecision': 6, 'f': 'geojson'})['features']
    if len(out) != len(ids):
        raise RuntimeError('%s: %d of %d' % (name, len(out), len(ids)))
    return out


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in ('', None, 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def label(inches):
    return '%d\' %d"' % divmod(inches, 12)


def on_road(highways, number, xy):
    """CDOT rounds the longitude to about 300 ft. Move the point straight east or west onto its highway, if that is close."""
    best = None
    for f in highways:
        if f['properties']['HighwayNumber'] != number:
            continue
        line = f['geometry']['coordinates']
        for u, v in zip(line, line[1:]):
            if (u[1] - xy[1]) * (v[1] - xy[1]) <= 0 and u[1] != v[1]:
                x = u[0] + (v[0] - u[0]) * (xy[1] - u[1]) / (v[1] - u[1])
                if abs(x - xy[0]) < .0008 and (best is None or abs(x - xy[0]) < abs(best - xy[0])):
                    best = x
    return [round(best if best is not None else xy[0], 5), round(xy[1], 5)]


def heights(highways):
    spots = collections.OrderedDict()
    for f in get('heights'):
        p = f['properties']
        low, high, name = p['Minimum_Clearance__inches_'], p['Maximum_Clearance__inches_'], (p['Bridge_Name'] or '').strip()
        if not low or low >= 180 or not f['geometry']:
            continue
        if name not in ROADS:
            print('   not in ROADS: %s %s %s %s' % (name, p['Highway_Type_and_Number'], p['Feature_intersected'], label(low)))
            m = re.match(r'(.+) over (.+)', p['Feature_intersected'] or '')
            road, over, ways = (m[2].strip(), m[1].strip(), None) if m else (p['Highway_Type_and_Number'], '', None)
        else:
            road, over, ways = ROADS[name]
        xy = f['geometry']['coordinates'][:2]
        far = sum(1 for k, o in spots.items() if k[:2] == (road, over) and meters(o['xy'], xy) > 500)     # another bridge with the same words
        s = spots.setdefault((road, over, far), {'xy': xy, 'number': p['Highway_Number'], 'id': re.sub(r'\W+', '', name), 'low': {}, 'high': 0, 'ways': ways})
        way = p['Direction'] if p['Direction'] in ('N/E', 'S/W') else 'both'
        s['low'][way] = min(low, s['low'].get(way, 999))
        s['high'] = max(s['high'], high or 0)
    out = []
    for (road, over, far), s in spots.items():
        low = min(s['low'].values())
        detail = ''
        if s['ways'] and len(s['low']) == 2 and len(set(s['low'].values())) == 2:
            detail = '%s %s, %s %s' % (s['ways'][0].capitalize(), label(s['low']['N/E']), s['ways'][1], label(s['low']['S/W']))
        out.append(feature('Point', on_road(highways, s['number'], s['xy']), {'id': s['id'], 'inches': low, 'road': road, 'over': over, 'd': detail,
                                                                     'm': s['high'] if s['high'] - low >= 6 else 0}))
    out.sort(key=lambda f: (f['properties']['inches'], f['properties']['id']))
    return out


def tons(text):
    try:
        n = float(text)
        return int(n) if n == int(n) else n
    except (TypeError, ValueError):
        return 0


def bridges(highways):
    out = []
    for f in get('weights'):
        p = f['properties']
        n = [tons(p[k]) for k in ('Truck_Type', 'Truck_Ty_1', 'Truck_Ty_2')]
        key = (p['BRKEY'] or '').strip()
        if key in GONE or (p['ColorValue'] != 'Black' and not all(n)):
            continue
        xy = f['geometry']['coordinates'][:2] if f['geometry'] else PLACES.get(key)
        if not xy or abs(xy[0]) < 1:
            print('   no spot for %s %s' % (key, p['Label']))
            continue
        under = ' '.join((p['FEATINT'] or '').split()).upper()
        out.append(feature('Point', [round(xy[0], 5), round(xy[1], 5)], {'k': 'bridge', 'n': CARRIES.get(key) or re.sub(r'^(?:SH |CO-)', 'CO ', p['Label']),
                                                                         'o': STREAMS.get(under, under.title()), 'a': n[0], 'b': n[1], 'd': n[2], 'm': round(p['MPOST'], 1) if p['MPOST'] else 0}))
    # black since CDOT's restriction list of December 2026, not on the bridge layer yet
    at = cut(highways, '085A', 128.36, 128.38)[0]
    out.append(feature('Point', at, {'k': 'bridge', 'n': 'US 85', 'o': 'bridge J-18-M', 'm': 128.4}))
    return out


def cut(highways, route, a, b):
    """The part of CDOT's line between two mileposts. The lines have no mileposts along them, only at their ends."""
    out = []
    for p, line in sorted(((f['properties'], f['geometry']['coordinates']) for f in highways if f['properties']['Route'] == route), key=lambda x: x[0]['BeginRefPoint']):
        lo, hi = p['BeginRefPoint'], p['EndRefPoint']
        if hi <= a or lo >= b:
            continue
        total = sum(meters(u, v) for u, v in zip(line, line[1:]))
        gone, part = 0, []
        for u, v in zip(line, line[1:]):
            step = meters(u, v)
            for t in ([0] if not gone else []) + [1]:
                mile = lo + (hi - lo) * (gone + step * t) / total
                if a <= mile <= b:
                    part.append(u if not t else v)
            gone += step
        if not part:        # shorter than the gap between two points of the line
            part = [min(line, key=lambda c: abs(line.index(c) / len(line) - (a - lo) / (hi - lo)))]
        out += [[round(c[0], 5), round(c[1], 5)] for c in part]
    if not out:
        raise RuntimeError('no line for %s %s-%s' % (route, a, b))
    return out


def simple(line, tolerance):
    """Fewer points, never more than tolerance meters off."""
    keep, todo = {0, len(line) - 1}, [(0, len(line) - 1)]
    while todo:
        i, j = todo.pop()
        a, b = line[i], line[j]
        kx, ky = 111320 * math.cos(math.radians(a[1])), 110540
        bx, by = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
        far, at = 0, None
        for n in range(i + 1, j):
            x, y = (line[n][0] - a[0]) * kx, (line[n][1] - a[1]) * ky
            t = max(0, min(1, (x * bx + y * by) / (bx * bx + by * by))) if bx or by else 0
            d = math.hypot(x - t * bx, y - t * by)
            if d > far:
                far, at = d, n
        if far > tolerance:
            keep.add(at)
            todo += [(i, at), (at, j)]
    return [line[n] for n in sorted(keep)]


def rules(highways):
    out = []
    for parts, kind, badge, name, words in RULES:
        lines = [simple(cut(highways, *part), 12) for part in parts]
        out.append(feature('MultiLineString', lines, {'k': 'rule', 'h': kind, 'q': badge, 'n': name, 't': words}))
    return out


def chains():
    ways = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}
    out = []
    for f in get('chains'):
        p = f['properties']
        name = STATIONS.get(p['NAME']) or re.sub(r'\s*(?:\b(?:EB|WB|NB|SB|EASTBOUND|WESTBOUND)\b|\bCHAIN(?:-UP)? STATION\b|\bMP-\d+)', '', p['NAME'], flags=re.I).strip().title()
        out.append(feature('Point', [round(c, 5) for c in f['geometry']['coordinates'][:2]], {'k': 'chain', 'n': name, 'd': '%s %s, mile %g' % (p['Highway1'], ways[p['DIRECTION']], p['BegRefPoint'])}))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    highways = get('highways')
    low, posted, roads, stations = heights(highways), bridges(highways), rules(highways), chains()
    if len(low) < 40 or len(posted) < 12 or len(stations) < 18:
        raise RuntimeError('only %d low clearances, %d posted bridges, %d chain-up areas; keeping the old files' % (len(low), len(posted), len(stations)))
    write('data/co-truck.geojson', roads + posted + stations)
    write('data/co-clearances.geojson', low)
    write('data/official-stops/CO-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'Colorado State Patrol and CDOT port of entry lists, USGS aerial photos'}) for x, y, n, d in WEIGH])
    print('Colorado: %d spots under 15 ft (%d of them 14 ft 0 in or less), %d posted bridges (%d with no tons listed), %d road rules, %d chain-up areas, %d weigh stations'
          % (len(low), sum(f['properties']['inches'] <= 168 for f in low), len(posted), sum('b' not in f['properties'] for f in posted), len(roads), len(stations), len(WEIGH)))


if __name__ == '__main__':
    main()
