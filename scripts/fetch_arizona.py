"""Arizona: length limits, posted heights, posted bridges, ports of entry, rest areas and Phoenix's through truck routes.

Writes data/az-truck.geojson         k len = length limit for legal trucks (max feet, hard 1 = nobody longer, not even with a permit),
                                     k weight = low weight limit, k route = Phoenix through truck route, k bridge = posted bridge (tons)
       data/az-clearances.geojson    posted heights of 14 ft or less from ADOT's Table 4
       data/official-stops/AZ-weigh.geojson and AZ-rest.geojson

LIMITS and HEIGHTS are typed by hand from ADOT's Table 4 master list of 07/10/2025 (Ariz. Admin. Code R17-6-412; azdot.gov
refuses GitHub's servers) and placed with ADOT's mile posts and road lines (AZGeo). Port hours: ADOT's port page, December 2026.
PHOENIX is City Code 36-160, drawn on OpenStreetMap's streets (data/raw/az-phoenix.json, by hand).
Run offline: python scripts/fetch_arizona.py FOLDER (with mp, shs, bwr2 and rest .geojson in it).
"""
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

ORG = 'https://services6.arcgis.com/clPWQMwZfdWn4MQZ/arcgis/rest/services/'
OTHER = 'https://services1.arcgis.com/XAiBIVuto7zeZj1B/arcgis/rest/services/'
LAYERS = {'mp': ORG + 'Mileposts_View/FeatureServer/0', 'shs': ORG + 'ADOT_StateHighwaySystem_SHS_view/FeatureServer/0',
          'bwr2': ORG + 'Bridge_Weight_Restrictions/FeatureServer/2', 'rest': OTHER + 'RestAreas/FeatureServer/0'}

# route id, from mile, to mile, name, badge, max feet, hard, words
C = 'Longer needs a class C permit from ADOT first.'
LIMITS = [
    ('S 088', 202.84, 220.20, 'AZ 88 (Apache Trail)', 40, 0, 'From the Apache Trail marker to the end of the pavement.\n' + C),
    ('S 088', 220.20, 226.60, 'AZ 88 (Apache Trail), Fish Creek Hill', 40, 1, 'Dirt road, one lane in places. ADOT gives no permits over 40 ft here.\nOver 20,000 lb needs a class C permit.'),
    ('S 088', 226.60, 242.40, 'AZ 88 (Apache Trail)', 40, 0, 'From the ADOT yard to AZ 188. Mostly dirt.\n' + C),
    ('S 089', 271.91, 275.62, 'AZ 89 southbound, Yarnell Hill', 40, 0, 'Southbound (downhill) side only.\n' + C),
    ('S 089', 295.00, 309.00, 'AZ 89, Wilhoit to Prescott', 40, 0, 'Over 8 ft wide also needs a permit.\n' + C),
    ('SA089', 330.10, 348.00, 'AZ 89A over Mingus Mountain, Jerome', 50, 0, 'From Old Fain Road to Clarkdale. Over 8 ft wide also needs a permit.\n' + C),
    ('SA089', 374.14, 390.18, 'AZ 89A, Oak Creek Canyon', 50, 0, 'From AZ 179 in Sedona to Oak Creek Vista. Use I-17.\n' + C),
    ('S 366', 118.60, 143.20, 'AZ 366 (Swift Trail)', 40, 0, 'Mount Graham. Closed in winter.\n' + C),
    ('U 191', 179.36, 215.41, 'US 191 (Coronado Trail)', 40, 0, 'North of Morenci. Steep, with switchbacks.\n' + C),
]
WEIGHTS = [('S 473', 0.0, 10.03, 'AZ 473, Hawley Lake', 10, "ADOT's road table lists 20,000 lb for this road. Closed in winter.")]
# route id, mile, road, what's above, inches, words, id
HEIGHTS = [
    ('SB010', 305.80, 'Business I-10, Benson', 'AZ 80 and the railroad', 168, "Both directions: 14' 0\".\nTwo bridges close together.", 'b10'),
    ('SB040', 195.96, 'Business I-40, Flagstaff', 'the railroad', 165, "13' 9\"", 'b40-rr'),
    ('S 084', 177.66, 'AZ 84, Casa Grande', 'the railroad', 163, "Eastbound sign: 13' 7\". Westbound: 14' 0\".\nADOT's table still says 13' 3\" for eastbound, from before the road work in February 2024.", '84-rr')   # sign read by the owner, December 2026,
    ('U 060', 110.24, 'US 60, Wickenburg', 'Washington St, the railroad and Frontier St', 163, "Westbound: 13' 7\". Eastbound: 13' 10\".\nThree bridges close together.", '60-110'),
    ('S 288', 262.44, 'AZ 288, over the Salt River', '', 147, "12' 3\" (steel over the bridge)", '288'),
    ('S 088', 209.62, 'AZ 88, over First Water Creek', '', 168, "14' 0\" (steel over the bridge)", '88-209'),
    ('S 088', 211.05, 'AZ 88, over Boulder Canyon', '', 168, "14' 0\" (steel over the bridge)", '88-211'),
]
# From Yuma County's own list: old US 80 under the railroad at Ligurta
COUNTY = [(-114.29255, 32.67469, 'Old US 80 at Ligurta', 'the railroad', 162, "Yuma County: 13' 6\"", 'yuma-ligurta')]

# Placed on the lots in USGS aerial photos (highway ports); ADOT's own point for the offices in towns
PORTS = [
    (-114.4712, 33.6126, 'Ehrenberg Port of Entry', 'I-10 eastbound, mile 3.8. Hours: Tue to Fri 6 am to 4 pm', 0),
    (-109.1806, 32.2579, 'San Simon Port of Entry', 'I-10 westbound, mile 383.3. Hours: Mon to Fri 6 am to 4 pm', 0),
    (-114.4204, 34.7230, 'Topock Port of Entry', 'I-40 eastbound, mile 3.8. Hours: Tue to Fri 6 am to midnight', 0),
    (-114.4209, 34.7242, 'Topock Port of Entry', 'I-40 westbound, mile 3.8. Hours: Tue to Fri 6 am to midnight', 0),
    (-109.3220, 35.2238, 'Sanders Port of Entry', 'I-40 westbound, mile 340. Hours: Sun to Thu 7 am to 5 pm', 0),
    (-109.3212, 35.2228, 'Sanders Port of Entry (small lot)', 'I-40 eastbound, mile 340. Hours: Sun to Thu 7 am to 5 pm', 0),
    (-114.6122, 32.7144, 'Yuma Port of Entry', 'I-8 eastbound, mile 1. Hours: Mon to Fri 6 am to 6 pm', 0),
    (-114.6106, 32.7096, 'Yuma Port of Entry', 'I-8 westbound, mile 1. Hours: Mon to Sat, times vary', 0),
    (-114.1205, 35.2180, 'Kingman Port of Entry', 'US 93 southbound, mile 67. Hours: Mon to Thu 7 am to 5 pm', 0),
    (-109.0907, 36.9230, 'Teec Nos Pos Port of Entry', 'US 160, mile 465. Hours: Mon to Thu 6 am to 4 pm (daylight saving time)', 0),
    (-111.4986, 36.9512, 'Page Port of Entry', 'US 89, mile 551. Hours: Mon to Thu 6 am to 4 pm', 0),
    (-109.5170, 31.3835, 'Douglas Port of Entry', 'AZ 80, mile 370.5. Hours: Mon to Fri 8 am to 4 pm', 0),
    (-109.57855, 31.35305, 'Douglas Port of Entry (US 191)', '2065 N Highway 191. Hours: Mon to Fri 8 am to 4 pm', 1),
    (-110.96568, 31.33407, 'Nogales Mariposa Port of Entry', 'AZ 189 at the border. Hours: Mon to Fri 8 am to 8 pm, Sat 8 am to 6 pm', 1),
    (-114.78215, 32.48539, 'San Luis II Port of Entry', 'At the commercial border crossing. Hours: Mon to Fri 8 am to 6 pm, Sat 8 am to 3 pm', 1),
    (-114.62489, 32.72630, 'Yuma Business 8 Port of Entry', '150 N 4th Ave. Hours: Mon to Fri 7 am to 5 pm', 1),
    (-112.52731, 36.95995, 'Fredonia Port of Entry', 'US 89A, 699 N Main St. Hours: Mon to Thu 6 am to 4 pm', 1),
    (-114.29472, 34.15621, 'Parker Port of Entry', '310 California Ave. Hours: Tue to Fri 7 am to 5 pm', 1),
]
# truck spaces: the federal truck parking survey (2019) and ADOT news (January 2026) for Sunset Point
SPACES = {'Sunset Point': 46, 'Haviland': 7, 'Meteor Crater': 32, 'Painted Cliffs': 11, 'Salt River Canyon': 2, 'Mohawk': 10,
          'Burnt Well': 30, 'Bouse Wash': 12, 'Ehrenberg': 15, 'Sacaton': 15, 'Texas Canyon': 22, 'San Simon': 17, 'McGuireville': 20, 'Canoa': 14}
NOTES = {'Parks': 'For trucks only: 39 spaces, both sides together', 'Christensen': 'For trucks only: 21 spaces, both sides together', 'Sentinel': "Probably closed: ADOT's map lists it as out of service. Check az511.gov"}
WAYS = {'EB': 'eastbound', 'WB': 'westbound', 'NB': 'northbound', 'SB': 'southbound'}
ONE_LOT = {'Sunset Point': 'both directions', 'Salt River Canyon': 'both directions', 'Hassayampa': 'both directions', 'Navajo Bridge': 'both directions'}

# City Code 36-160: name in OpenStreetMap, west, south, east, north, title
PHOENIX = [
    ('Buckeye Road', -112.2376, 33.43, -112.0995, 33.44, 'Buckeye Rd, west of 19th Ave'),
    ('Washington Street', -112.0480, 33.44, -111.9610, 33.45, 'Washington St, east of 16th St'),
    ('Jefferson Street', -112.0480, 33.44, -112.0296, 33.45, 'Jefferson St, 16th St to 26th St'),
    ('16th Street', -112.0940, 33.4290, -112.0470, 33.4484, '16th St, Washington St to I-17'),
    ('19th Avenue', -112.1002, 33.4300, -112.0995, 33.4420, '19th Ave, Lincoln St to I-17'),
    ('7th Street', -112.0656, 33.4290, -112.0645, 33.4425, '7th St, Lincoln St to I-17'),
    ('Lincoln Street', -112.1125, 33.44, -112.0650, 33.45, 'Lincoln St, 7th St to I-17'),
    ('Grant Street', -112.1125, 33.44, -112.0650, 33.45, 'Grant St, 7th St to I-17'),
]


def get(name, where='1=1'):
    if len(sys.argv) > 1:
        return json.load(open('%s/%s.geojson' % (sys.argv[1], name)))['features']
    out = []
    while True:
        url = LAYERS[name] + '/query?' + urllib.parse.urlencode({'where': where, 'outFields': '*', 'outSR': 4326, 'f': 'geojson',
                                                                 'geometryPrecision': 5, 'resultOffset': len(out), 'resultRecordCount': 1000})
        for turn in range(4):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Digital Trucker Atlas'})
                page = json.load(urllib.request.urlopen(req, timeout=120))
                break
            except Exception:
                if turn == 3:
                    raise
                time.sleep(10)
        got = page.get('features', [])
        out += got
        if not got or not ((page.get('properties') or {}).get('exceededTransferLimit') or len(got) == 1000):
            return out


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def lines(g):
    if not g or not g.get('coordinates'):
        return []
    return [g['coordinates']] if g['type'] == 'LineString' else [c for c in g['coordinates'] if c]


class Roads:
    """ADOT's road lines and mile posts, so a mile post number becomes a spot on the road"""

    def __init__(self):
        self.posts, self.pieces = {}, {}
        for f in get('mp'):
            p = f['properties']
            self.posts.setdefault(self.name(p['RouteId']), []).append((p['Measure'], p['MPNumber'], self.other(p['RouteId'])))
        for f in get('shs'):
            p = f['properties']
            if len(p['RouteId'].strip()) < 8 or self.other(p['RouteId']):
                self.pieces.setdefault((self.name(p['RouteId']), self.other(p['RouteId'])), []).append((p['FromMeasure'], p['ToMeasure'], lines(f['geometry'])))

    @staticmethod
    def name(route_id):
        return route_id.strip()[:5]

    @staticmethod
    def other(route_id):       # the other carriageway or another part of a business route: "  S 089                       0 "
        return route_id.strip()[5:].strip()

    def measure(self, route, mile, part):
        posts = sorted({(n, m) for m, n, o in self.posts.get(route, []) if o == part})
        if not posts:
            return None
        below = [x for x in posts if x[0] <= mile]
        above = [x for x in posts if x[0] > mile]
        if below and above and above[0][0] - below[-1][0] < 12:
            a, b = below[-1], above[0]
            return a[1] + (mile - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
        near = min(posts, key=lambda x: abs(x[0] - mile))
        return near[1] + mile - near[0] if abs(near[0] - mile) < 3 else None

    def stretch(self, route, start, end, part=''):
        a, b = self.measure(route, start, part), self.measure(route, end, part)
        if a is None or b is None:
            raise RuntimeError('no mile posts for %s %s to %s' % (route, start, end))
        out = []
        for lo, hi, paths in sorted(self.pieces.get((route, part), []), key=lambda x: x[0]):
            if hi <= a or lo >= b or not paths:
                continue
            points = [p for path in paths for p in path]
            run = [0]
            for p, q in zip(points, points[1:]):
                run.append(run[-1] + meters(p, q))
            keep = [[round(p[0], 5), round(p[1], 5)] for p, d in zip(points, run) if a - .003 <= lo + (hi - lo) * d / (run[-1] or 1) <= b + .003]
            if len(keep) > 1:
                out.append(keep)
        if not out:
            raise RuntimeError('no road line for %s %s to %s' % (route, start, end))
        return out

    def spot(self, route, mile):
        parts = {o for m, n, o in self.posts.get(route, []) if abs(n - mile) < 3}
        for part in sorted(parts):
            m = self.measure(route, mile, part)
            for lo, hi, paths in self.pieces.get((route, part), []):
                if m is not None and lo <= m <= hi and paths:
                    points = [p for path in paths for p in path]
                    want, total = 0, sum(meters(p, q) for p, q in zip(points, points[1:]))
                    want = total * (m - lo) / ((hi - lo) or 1)
                    for p, q in zip(points, points[1:]):
                        d = meters(p, q)
                        if d >= want and d:
                            return [round(p[k] + want / d * (q[k] - p[k]), 5) for k in (0, 1)]
                        want -= d
                    return points[-1][:2]
        return None


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def phoenix():
    ways = json.load(open('data/raw/az-phoenix.json'))
    out = []
    for name, w, s, e, n, title in PHOENIX:
        keep = [c for street, c in ways if street.endswith(name) and all(w <= x <= e and s <= y <= n for x, y in (c[0], c[-1], c[len(c) // 2]))]
        print('   Phoenix %s: %d pieces' % (title, len(keep)))
        out.append(feature('MultiLineString', keep, {'k': 'route', 'n': title}))
    return out


def bridges():
    out, seen = [], set()
    for f in get('bwr2'):
        p = f['properties']
        words = re.sub(r'\s+', ' ', p.get('Sign_Message') or '').strip()
        m = re.search(r'Weight Limit (\d+) Tons', words)
        if not m or int(m[1]) >= 40 or not f.get('geometry') or p['Structure_Number'] in seen:   # 40 tons is the ordinary legal weight
            continue
        seen.add(p['Structure_Number'])
        out.append(feature('Point', [round(x, 5) for x in f['geometry']['coordinates'][:2]],
                           {'k': 'bridge', 't': int(m[1]), 'n': re.sub(r'\s*SFR$', '', p['Posted_Location_Name'].strip()), 'id': str(p['Structure_Number']),
                            'r': 'I-40 south frontage road, mile 300.75' if str(p['Structure_Number']) == '2057' else 'Route ' + p['Route'].strip()}))
    return out


def rest():
    out = []
    for f in get('rest'):
        p = f['properties']
        if not (p.get('Owner') or '').startswith('ADOT') or p['Type'] != 'Rest Area' or not f.get('geometry'):
            continue
        m = re.match(r'(.+?) Rest Area(?: \((\w\w)\))?', p['Name'])
        name = m[1]
        if name == 'Mazatzal' or (p.get('Perm_Close') == 'Y' and name not in NOTES):
            continue
        road, _, mile = re.sub(r'\s+', ' ', p['ADDRESS'].replace('I - ', 'I-').replace(' (54km)', '')).partition('/')
        d = '%s %s, mile %s' % (road.strip(), ONE_LOT.get(name) or WAYS[m[2]], re.sub(r'[^\d.]', '', mile))
        if NOTES.get(name):
            d += '. ' + NOTES[name]
        out.append(feature('Point', [round(x, 5) for x in f['geometry']['coordinates'][:2]],
                           {'k': 'rest', 'n': name + ' Rest Area', 'd': d, 'p': SPACES.get(name), 'src': 'ADOT'}))
    # ADOT's layer has only the westbound lot at Meteor Crater; the eastbound one is in the federal survey
    out.append(feature('Point', [-111.00491, 35.10463], {'k': 'rest', 'n': 'Meteor Crater Rest Area', 'd': 'I-40 eastbound, mile 235', 'p': 33, 'src': 'ADOT'}))
    return sorted(out, key=lambda f: f['properties']['d'])


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    roads = Roads()
    truck = []
    for route, a, b, name, most, hard, words in LIMITS:
        paths = roads.stretch(route, a, b)
        print('   %s: %d pieces, %.1f miles (mile posts %.1f)' % (name, len(paths), sum(meters(p, q) for c in paths for p, q in zip(c, c[1:])) / 1609, b - a))
        truck.append(feature('MultiLineString', paths, {'k': 'len', 'n': name, 'm': most, 'hard': hard, 'd': words}))
    for route, a, b, name, tons, words in WEIGHTS:
        truck.append(feature('MultiLineString', roads.stretch(route, a, b), {'k': 'weight', 'n': name, 't': tons, 'd': words}))
    truck += phoenix() + bridges()
    low = []
    for route, mile, road, over, inches, words, key in HEIGHTS:
        at = roads.spot(route, mile)
        if not at:
            raise RuntimeError('no spot for %s mile %s' % (route, mile))
        low.append(feature('Point', at, {'id': key, 'inches': inches, 'road': road, 'over': over, 'words': words, 'deck': 0 if over else 1, 'mile': mile}))
    for x, y, road, over, inches, words, key in COUNTY:
        low.append(feature('Point', [x, y], {'id': key, 'inches': inches, 'road': road, 'over': over, 'words': words, 'county': 1}))
    stops = rest()
    if len(truck) < 18 or len(stops) < 20:
        raise RuntimeError('only %d truck features and %d rest areas; keeping the old files' % (len(truck), len(stops)))
    write('data/az-truck.geojson', truck)
    write('data/az-clearances.geojson', low)
    write('data/official-stops/AZ-rest.geojson', stops)
    write('data/official-stops/AZ-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'ADOT'}) for x, y, n, d, town in PORTS])
    print('Arizona: %d limits and routes, %d low clearances, %d ports of entry, %d rest areas' % (len(truck), len(low), len(PORTS), len(stops)))


if __name__ == '__main__':
    main()
