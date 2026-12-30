"""Kansas: low clearances, posted and closed state bridges, Topeka truck routes, rest areas, turnpike service areas and weigh stations.

Writes data/ks-truck.geojson         k bridge = posted state bridge (a single truck, b tractor-trailer, d truck and trailer, tons; c 1 = closed,
                                       2 = a turnpike bridge KDOT lists as closed while the turnpike is open), k route = Topeka truck route
       data/ks-clearances.geojson    heights under 15 ft 0 in on the state system and the Kansas Turnpike, the lowest direction (d = each direction)
       data/official-stops/KS-rest.geojson and KS-weigh.geojson

KDOT's Vertical_Clearances layer 0 has up to six roads under each bridge (ROUTE1 = I0003500-NB, VERT_CLEAR1 = 14'9").
KDOT's State_Bridges layer: OPPOSTCL Weight = posted, Closed. Its DES_LOAD_POST_33 column holds the lowest number (25, 8), DES_LOAD_POST_3 the
highest: the column names are the wrong way round. KDOT's Posted_Bridges layer has the same three as LOAD_A, B, C in the order of the signs
(single truck, tractor-trailer, truck and trailer), and that order is used here.
County and city bridges are not here: KDOT's list says which are posted but not the tons, and the federal dots on the map already show those.
STOPS and WEIGH, typed in December 2026: KDOT's rest area list and the Highway Patrol's weigh station page, each lot found on USGS aerial photos.
Run offline: python scripts/fetch_kansas.py FOLDER (with the LAYERS as .geojson files in it).
"""
import collections
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

KDOT = 'https://kanplan.ksdot.gov/arcgis_web_adaptor/rest/services/Structures/'
LAYERS = {
    'clearances': (KDOT + 'Vertical_Clearances/MapServer/0', '1=1'),
    'bridges': (KDOT + 'State_Bridges/MapServer/0', "OPPOSTCL IN ('Weight','Closed')"),
    'topeka': ('https://services1.arcgis.com/EvtgI3PZ9PyCGJZS/arcgis/rest/services/Topeka_Truck_Routes/FeatureServer/0', '1=1'),
}
NAMES = {   # KDOT's short words, spelled out
    'Pedestrian Bicyle': 'a bike path bridge', 'Matfieldcatl Xing': 'Matfield cattle crossing', 'Rp To & From Kta': 'the US 56 ramps', 'Andover Ic Ramp': 'the Andover ramp',
    'Auburn R': 'Auburn Road', 'Clark Rd(SW 69th': 'SW 69th Street', 'I-35 To US 54': 'the I-35 to US 54 ramp', 'Prairie Cntr Rd': 'Prairie Center Road', 'Old K-15 El': 'old K-15',
    'Skol railroad': 'SK&O railroad', 'Golden St.': 'Golden Street', 'Fees St.': 'Fees Street', 'Local Road': 'a local road', 'Local Rd': 'A local road', 'Ks River,Rr Yard,3 Str': 'the Kansas River and rail yard',
    'Kansas River,3 Rr,5 St': 'the Kansas River', 'I-70 &I-670 Hwys': 'I-70 and I-670', 'a county road, US 81 Alt': 'US 81 Alternate', 'East Forkwolf Creek': 'East Fork Wolf Creek',
    'Prairie Dog Cr Drainage': 'Prairie Dog Creek drainage', 'Cottonwood R Ovfl,Rd': 'Cottonwood River overflow', 'Hydraulic Ave.': 'Hydraulic Avenue', 'I-70 eastbound/ westbound': 'I-70',
    'NE 70th Ave (Left)': 'NE 70th Avenue', 'Stream': 'a stream', 'Mill St': 'Mill Street', 'Abandoned railroad': 'an old railroad bridge', 'East 200th': 'East 200th Street',
}
WAYS = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}

WEIGH = [   # on the scale house or scale lane
    (-97.65290, 39.79870, 'Belleville weigh station', 'US 81 southbound, 1 mile south of US 36. Listed hours: Monday to Friday 7 am to 11 pm'),
    (-102.04380, 39.32940, 'Kanorado weigh station', 'I-70 eastbound, near the Colorado line. Listed hours: Monday to Friday 7 am to 5 pm'),
    (-100.82460, 37.08890, 'Liberal weigh station', 'US 54 eastbound, 5 miles east of Liberal. Listed hours: Monday to Friday 6 am to 5 pm'),
    (-94.84981, 38.83146, 'Olathe weigh station', 'I-35 northbound, mile 213. Listed hours: Monday to Friday 6 am to 3 pm'),
    (-94.85133, 38.83198, 'Olathe weigh station', 'I-35 southbound, mile 213. Listed hours: Monday to Friday 4 am to 3 pm'),
    (-97.33710, 37.02267, 'South Haven weigh station', 'I-35 northbound (Kansas Turnpike), near the Oklahoma line. Listed hours: Monday to Friday 6 am to 5 pm'),
    (-96.25150, 39.06586, 'Wabaunsee weigh station', 'I-70 westbound, 1 mile west of McFarland. Oversize: have your permit before you pull in. Listed hours: Monday to Friday 7 am to 3 pm'),
    (-96.25155, 39.06496, 'Wabaunsee weigh station', 'I-70 eastbound, 1 mile west of McFarland. Oversize: have your permit before you pull in. Listed hours: Monday to Friday 7 am to 3 pm, some nights 6 pm to 2 am'),
]
# spot in the photo: the photo's middle (KDOT's point) and the lot's pixel in it (480 x 340, .010 degrees wide); kind, name, road, truck spaces, toilets
STOPS = [
    (39.0656, -96.6143, 235, 200, 'Geary County Rest Area', 'I-70 eastbound, mile 309', 14, 1),
    (39.0664, -96.6227, 242, 146, 'Geary County Rest Area', 'I-70 westbound, mile 310', 10, 1),
    (38.9259, -97.3961, 315, 90, 'Solomon Rest Area', 'I-70 westbound, mile 265', 12, 1),
    (38.9259, -97.3961, 305, 162, 'Solomon Rest Area', 'I-70 eastbound, mile 265', 12, 1),
    (38.8565, -98.1332, 231, 137, 'Ellsworth County Rest Area', 'I-70 westbound, mile 224', 10, 1),
    (38.8566, -98.1224, 162, 222, 'Ellsworth County Rest Area', 'I-70 eastbound, mile 224', 8, 1),
    (38.9630, -97.6412, 173, 247, 'Ottawa County Rest Area', 'US 81 southbound', 5, 1),
    (38.9630, -97.6412, 308, 262, 'Ottawa County Rest Area', 'US 81 northbound', 5, 1),
    (38.4818, -97.6206, 271, 165, 'McPherson County Rest Area', 'I-135 northbound, mile 68', 10, 1),
    (38.4859, -97.6202, 200, 160, 'McPherson County Rest Area', 'I-135 southbound, mile 68', 10, 1),
    (37.6624, -96.5129, 348, 100, 'Beaumont Rest Area', 'US 400, 1 mile east of Beaumont', 9, 1),
    (37.9557, -98.7092, 255, 201, 'Stafford County Rest Area', 'US 50, 6 miles west of Stafford', 6, 1),
    (37.9305, -97.3279, 201, 76, 'Harvey County Rest Area', 'I-135 southbound, mile 23', 12, 1),
    (37.9305, -97.3279, 264, 111, 'Harvey County Rest Area', 'I-135 northbound, mile 23', 12, 1),
    (38.4664, -99.5585, 238, 176, 'Alexander Rest Area', 'K-96, west of Alexander', 0, 1),
    (38.0590, -100.4613, 200, 137, 'Kalvesta Rest Area', 'K-156, near K-23', 6, 1),
    (37.8581, -100.5219, 266, 197, 'Ingalls Rest Area', 'US 50, 4 miles west of Ingalls', 5, 1),
    (37.4917, -99.8856, 182, 197, 'Bloom Rest Area', 'US 54, Bloom', 3, 1),
    (39.0609, -96.1200, 183, 192, 'Paxico Rest Area', 'I-70 westbound, mile 336', 14, 1),
    (39.0609, -96.1200, 188, 284, 'Paxico Rest Area', 'I-70 eastbound, mile 336', 12, 1),
    (39.7877, -100.0029, 281, 190, 'Norton Reservoir Rest Area', 'K-383, near Norton', 10, 1),
    (39.3657, -101.1556, 237, 195, 'Colby Rest Area', 'I-70 eastbound, mile 49', 10, 1),
    (39.3657, -101.1499, 238, 137, 'Colby Rest Area', 'I-70 westbound, mile 48', 10, 1),
    (39.3290, -101.9159, 240, 126, 'Ruleton Rest Area', 'I-70 westbound, mile 7', 10, 1),
    (39.3293, -101.9028, 241, 238, 'Ruleton Rest Area', 'I-70 eastbound, mile 8', 12, 1),
    (38.9958, -99.7889, 227, 136, 'WaKeeney Rest Area', 'I-70 westbound, mile 133', 10, 1),
    (38.9991, -99.8050, 238, 196, 'WaKeeney Rest Area', 'I-70 eastbound, mile 132', 10, 1),
    (38.2585, -94.6716, 262, 162, 'Linn County Rest Area', 'US 69 at K-52', 16, 1),
    (39.0989, -100.4247, 166, 117, 'Grainfield Rest Area', 'I-70 westbound, mile 97', 10, 1),
    (39.1000, -100.4303, 322, 217, 'Grainfield Rest Area', 'I-70 eastbound, mile 97', 10, 1),
    (38.5272, -95.4036, 158, 172, 'Homewood Rest Area', 'I-35 southbound, mile 175', 13, 1),
    (38.5272, -95.4036, 118, 292, 'Homewood Rest Area', 'I-35 northbound, mile 175', 13, 1),
    (37.3498, -95.5280, 271, 200, 'Montgomery County Rest Area', 'US 169 at US 400', 9, 1),
    (37.8369, -95.9884, 262, 182, 'Greenwood County Rest Area', 'US 54, 2 miles west of K-105', 3, 1),
    (38.8592, -98.8152, 238, 182, 'Russell Rest Area', 'I-70 westbound, mile 187', 10, 0),
    (38.8578, -98.8150, 235, 161, 'Russell Rest Area', 'I-70 eastbound, mile 187', 10, 0),
]
PLAZAS = [  # Kansas Turnpike service areas, in the middle of the road: both directions use the same lot. Truck spaces from FHWA's survey
    (-97.32250, 37.36590, 'Belle Plaine Service Area', 'Kansas Turnpike (I-35), both directions', 55),
    (-96.98150, 37.76620, 'Towanda Service Area', 'Kansas Turnpike (I-35), both directions', 65),
    (-96.57960, 38.09510, 'Matfield Green Service Area', 'Kansas Turnpike (I-35), both directions', 0),
    (-96.18490, 38.47100, 'Emporia Service Area', 'Kansas Turnpike (I-335), both directions', 17),
    (-95.50910, 39.01950, 'Topeka Service Area', 'Kansas Turnpike (I-70), both directions', 61),
    (-95.13610, 39.01970, 'Lawrence Service Area', 'Kansas Turnpike (I-70), both directions', 80),
]

OTHERS = [  # not on KDOT's list, but in FHWA's survey, and the lot is there in the aerial photos
    (-100.74980, 37.15021, 'Arkalon roadside park', 'US 54, near Arkalon', 5),
    (-95.73890, 37.96115, 'Yates Center roadside park', 'US 75, north of Yates Center', 3),
]


def get(name):
    url, where = LAYERS[name]
    if len(sys.argv) > 1:
        return json.load(open('%s/%s.geojson' % (sys.argv[1], name)))['features']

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
    for i in range(0, len(ids), 100):
        out += ask({'objectIds': ','.join(map(str, ids[i:i + 100])), 'outFields': '*', 'outSR': 4326, 'geometryPrecision': 6, 'f': 'geojson'})['features']
    if len(out) != len(ids):
        raise RuntimeError('%s: %d of %d' % (name, len(out), len(ids)))
    return out


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in ('', None, 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def tidy(words):
    """KDOT's capitals as road names: I70 HWY, WB -> I-70 westbound."""
    t = ' '.join(str(words or '').replace('*', '').split())
    t = re.sub(r'\bI-?(\d+)', r'I-\1', t)
    t = re.sub(r'\b(?:US?-?|U-)(\d+)', r'US \1', t)
    t = re.sub(r'\bK-?(\d+)', r'K-\1', t)
    t = re.sub(r'\bRS(\d+)( ?LT| ?RT)?\b', 'a county road', t)
    t = re.sub(r'\bHWY\b|\bHIGHWAY\b|\(KTA\)', '', t, flags=re.I)
    t = re.sub(r'\bUP\b(?! RAIL)|\bUP RAIL(ROAD|WAY)', 'Union Pacific railroad', t)
    t = re.sub(r'\b(EAST|WEST|NORTH|SOUTH)BOUND\b', lambda m: m.group(0).lower(), t)
    t = re.sub(r'\bK (\d+)', r'K-\1', t)
    t = re.sub(r'\b(ATSF|BNSF) RAIL(ROAD|WAY)', 'BNSF railroad', t)
    t = re.sub(r'\bRAILWAY\b', 'railroad', t)
    t = ' '.join(t.replace(' ,', ',').split()).strip(' ,')
    t = re.sub(r',? ?\b(NB|SB|EB|WB)\b', lambda m: ' ' + WAYS[m.group(1)], t)
    t = re.sub(r"\b[A-Z][A-Z']+\b", lambda m: m.group(0) if m.group(0) in ('US', 'BNSF', 'SW', 'SE', 'NW', 'NE') else m.group(0).capitalize(), t)
    t = re.sub(r'\b(\d+)(ST|ND|RD|TH)\b', lambda m: m.group(0).lower(), t)
    t = re.sub(r'\bRailroad\b', 'railroad', t).replace(' Of ', ' of ').strip()
    return NAMES.get(t, t)


def route(code):
    """I0003500-NB -> I-35, NB"""
    m = re.fullmatch(r'([IUK])(\d{5})(\w)(\d)-(NB|SB|EB|WB)', code.strip())
    kind = {'I': 'I-', 'U': 'US ', 'K': 'K-'}[m.group(1)]
    return kind + str(int(m.group(2))) + {'0': '', 'S': ' Spur', 'B': ' Business', 'A': ' Alternate'}.get(m.group(3), ''), m.group(5)


def label(inches):
    return '%d\' %d"' % divmod(inches, 12)


def heights():
    out = []
    for f in get('clearances'):
        p = f['properties']
        seen = collections.OrderedDict()
        for i in range(1, 7):
            code, text = p.get('ROUTE%d' % i), (p.get('VERT_CLEAR%d' % i) or '').strip()
            m = re.fullmatch(r'(\d+)\'\s*(\d+)"', text)
            if not code or not m:
                continue
            inches = int(m.group(1)) * 12 + int(m.group(2))
            if inches < 96:             # a typing mistake on KDOT's list (I-135 in Salina, 1'5")
                print('   left out: %s %s' % (code, text))
                continue
            seen[route(code)] = inches
        if not seen or min(seen.values()) >= 180:
            continue
        low = min(seen, key=seen.get)
        pike = '(KTA)' in (p['FTCR_DESCR'] or '')
        detail = ', '.join('%s %s' % (WAYS[way] if len({r for r, w in seen}) == 1 else r + ' ' + WAYS[way], label(h)) for (r, way), h in seen.items()) if len(set(seen.values())) > 1 else ''
        x, y = f['geometry']['coordinates'][:2]
        out.append(feature('Point', [round(x, 5), round(y, 5)], {'id': p['STR_NAME'], 'inches': seen[low], 'road': low[0] + (' (Kansas Turnpike)' if pike else ''),
                                                                 'over': tidy(p['FUNC_DESCR']), 'd': detail[:1].upper() + detail[1:]}))
    out.sort(key=lambda f: (f['properties']['inches'], f['properties']['id']))
    return out


def bridges():
    out = []
    for f in get('bridges'):
        p = f['properties']
        x, y = f['geometry']['coordinates'][:2]
        tons = [int(p[k] or 0) for k in ('DES_LOAD_POST_33', 'DES_LOAD_POST_3S2', 'DES_LOAD_POST_3')]
        closed = p['OPPOSTCL'] == 'Closed'
        if not closed and not all(tons):
            print('   posted, no tons listed: %s %s' % (p['STR_NAME'], p['FACILITY']))
            continue
        name = tidy(p['FACILITY']).replace('K-900 Parks Route', 'Park road')
        out.append(feature('Point', [round(x, 5), round(y, 5)], {'k': 'bridge', 'n': name + (' (Kansas Turnpike)' if '(KTA)' in p['FACILITY'] else ''), 'o': tidy(p['FEATINT']),
                                                                 'a': 0 if closed else tons[0], 'b': 0 if closed else tons[1], 'd': 0 if closed else tons[2],
                                                                 'y': (p.get('COUNTYNAME') or '').strip().title().replace('Mcph', 'McPh'),
                                                                 'c': 0 if not closed else 2 if name.startswith('I-') else 1}))
    return out


def routes():
    groups = collections.OrderedDict()
    for f in get('topeka'):
        g = f['geometry']
        if not g:
            continue
        lines = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        name = re.sub(r'\b(?!SW\b|SE\b|NW\b|NE\b)[A-Z]+\b', lambda m: m.group(0).capitalize(), f['properties']['LABEL'] or '')
        name = re.sub(r'(\d)(St|Nd|Rd|Th)\b', lambda m: m.group(1) + m.group(2).lower(), re.sub(r'\d+(ST|ND|RD|TH)\b', lambda m: m.group(0).lower(), name))
        groups.setdefault(name, []).extend([[round(c[0], 5), round(c[1], 5)] for c in line] for line in lines)
    return [feature('MultiLineString', join(lines), {'k': 'route', 'n': name}) for name, lines in sorted(groups.items())]


def join(lines):
    """Glue the city's block-long pieces end to end, so the file stays small."""
    lines = [list(l) for l in lines if len(l) > 1]
    going = True
    while going:
        going = False
        ends = {}
        for i, l in enumerate(lines):
            for e in (0, -1):
                ends.setdefault(tuple(l[e]), []).append(i)
        for spot, who in ends.items():
            if len(who) == 2 and who[0] != who[1]:
                a, b = lines[who[0]], lines[who[1]]
                a = a if tuple(a[-1]) == spot else a[::-1]
                b = b if tuple(b[0]) == spot else b[::-1]
                lines = [l for i, l in enumerate(lines) if i not in who] + [a + b[1:]]
                going = True
                break
    return lines


def stops():
    out = []
    for lat, lon, px, py, name, road, spaces, toilets in STOPS:
        out.append(feature('Point', [round(lon + (px - 240) * .010 / 480, 5), round(lat - (py - 170) * .0058792 / 340, 5)],
                           {'k': 'rest', 'n': name, 'd': road, 'p': spaces, 't': toilets, 'src': 'KDOT, USGS aerial photos'}))
    for x, y, name, road, spaces in OTHERS:
        out.append(feature('Point', [x, y], {'k': 'rest', 'n': name, 'd': road, 'p': spaces, 'src': 'FHWA truck parking survey, USGS aerial photos'}))
    for x, y, name, road, spaces in PLAZAS:
        out.append(feature('Point', [x, y], {'k': 'plaza', 'n': name, 'd': road, 'p': spaces, 't': 1, 'src': 'FHWA truck parking survey, OpenStreetMap, USGS aerial photos'}))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    low, posted, streets = heights(), bridges(), routes()
    if len(low) < 60 or len(posted) < 10 or len(streets) < 30:
        raise RuntimeError('only %d low clearances, %d posted bridges, %d Topeka streets; keeping the old files' % (len(low), len(posted), len(streets)))
    write('data/ks-truck.geojson', streets + posted)
    write('data/ks-clearances.geojson', low)
    write('data/official-stops/KS-rest.geojson', stops())
    write('data/official-stops/KS-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'Kansas Highway Patrol, USGS aerial photos'}) for x, y, n, d in WEIGH])
    print('Kansas: %d heights under 15 ft (%d of them 14 ft 0 in or less), %d posted or closed state bridges (%d closed), %d Topeka truck route streets, %d rest areas and service areas, %d weigh stations'
          % (len(low), sum(f['properties']['inches'] <= 168 for f in low), len(posted), sum(f['properties'].get('c') == 1 for f in posted), len(streets), len(stops()), len(WEIGH)))


if __name__ == '__main__':
    main()
