"""Wyoming: low clearances, posted bridges, road limits, city truck routes (Casper, Gillette), ports of entry, rest areas.

Writes data/wy-clearances.geojson  id, inches the lower of the sign and WYDOT's measurement, sign and m (inches), road, over, where, county
       data/wy-truck.geojson       k: bridge (tons: a single truck 2-3 axles, b 4-5 axles, c 6 or more axles, s semi, f truck and full trailer, g every truck),
                                      closed (point), limit (line: h ban = red, limit = violet, winter = blue dashes; q badge, n, t words), city (line: c city, n street, r route | bypass | restrict)
       data/official-stops/WY-weigh.geojson and WY-rest.geojson
Run by hand. WYDOT's own lists (webapp.dot.state.wy.us/ao/vertical_clearances: clearances, load_posted_structures, restrictions) refuse
connections from GitHub's computers, so they were read on December 31, 2026 and typed into the tables below and data/raw/wy-*.json.
Bridges posted only for emergency vehicles (EV2, EV3 signs, 105 of the 146) are left out.
Road lines: WYDOT Roadway Names (as is). Casper: "Casper Truck Routes" (as is), city code 10.88. Gillette: the streets
            in city code 11-47 to 11-55, drawn on WYDOT's roads and compared with the city's own truck route map (December 2026).
The seven road tunnels are in data/tunnel-limits.json, because the tunnel signs already show them.
"""
import json
import re

POSTED = [   # bridge, road, spot, where, tons {a, b, c, s, f, g}
    ('AJC', 'I-25 service road', 43.16197, -106.33221, 'north of Bar Nunn', dict(a=20, b=20, c=24, s=37, f=36)),
    ('CEA', 'WY 22', 43.49804, -110.87189, 'Jackson to Wilson', dict(g=30)),
    ('BQF', 'US 189', 42.52241, -110.10729, 'Big Piney, mile 104.8', dict(c=34)),
    ('BRN', 'US 191', 42.75024, -109.72639, 'Farson to Pinedale, mile 88.2', dict(c=33)),
    ('CDE', 'US 310 and WY 789', 45.00009, -108.62257, 'at the Montana line', dict(b=26, c=30)),
    ('CHS', 'US 16', 43.88009, -104.30151, 'Upton to Newcastle, mile 242.9', dict(c=32)),
    ('CJD', '', 44.4039, -108.21749, 'Basin to the US 14/16/20 junction, mile 109', dict(c=34)),
    ('CJF', 'WY 31', 44.26636, -107.87706, 'Manderson to Hyattville', dict(c=35)),
    ('CJJ', '', 44.79913, -108.43206, 'Lovell to Emblem, mile 100.5', dict(c=32)),
    ('CJL', '', 44.7687, -108.51624, 'Lovell to Emblem, mile 105.3', dict(b=24, c=26)),
    ('CPM', 'WY 159', 42.11308, -104.20624, 'north of Torrington', dict(c=35)),
    ('CSD', 'WY 239', 42.98255, -111.03134, 'at Freedom', dict(c=32)),
    ('CUD', '', 44.77625, -108.49949, 'Lovell to Emblem, mile 104.3', dict(c=34)),
    ('CUE', 'WY 320', 42.1031, -104.94795, 'north of Wheatland', dict(c=34)),
    ('CUI', 'WY 314', 41.87128, -104.81378, 'east of I-25', dict(b=25, c=28)),
    ('CUM', 'WY 319', 42.39593, -104.98365, 'south of Glendo', dict(b=28, c=30)),
    ('CWK', 'WY 410', 41.1852, -110.47806, 'west of Robertson', dict(b=25, c=31, s=39)),
    ('CXA', 'WY 432 (S Flat Road)', 43.97394, -107.99182, 'south of Worland', dict(b=28, c=29)),
    ('CXX', 'WY 92', 41.9145, -104.05858, 'near the Nebraska line', dict(b=27, c=29)),
    ('CYG', 'WY 435', 44.08239, -107.31054, 'east of US 16 near Ten Sleep', dict(b=22, c=22, s=30, f=31)),
    ('CZA', '', 42.64134, -105.1528, 'Glendo to Orin Junction, mile 224.5', dict(b=26, c=26, s=39)),
    ('DLT', 'I-80 service road', 41.75194, -106.9493, 'at the Fort Steele rest area', dict(a=22, b=27, c=35, s=40, f=40)),
    ('CIT', 'WY 12', 41.39494, -105.82251, 'WY 130 to I-80, west of Laramie', dict(a=22, b=27, c=34, s=39, f=40)),
    ('CQJ', 'WY 192', 43.68786, -106.27628, 'Kaycee to WY 387', dict(b=23, c=27, s=37)),
    ('MRV', 'US 30 service road', 42.09437, -110.95096, 'Cokeville', dict(a=9, b=9, c=10, s=14, f=14)),
    ('MRU', 'US 30 service road', 42.08815, -110.94896, 'Cokeville', dict(a=16, b=18, c=21, s=29, f=35)),
    ('CRE', 'WY 211', 41.33168, -105.14341, 'northwest of Cheyenne', dict(a=21, b=24, c=27, f=39)),
    ('AIS', 'I-25 and US 87', 42.89785, -106.34003, 'Casper, mile 191.6', dict(c=36)),
    ('AIT', 'I-25 and US 87', 42.89786, -106.34028, 'Casper, mile 191.6', dict(c=36)),
    ('EOJ', 'Culbertson Avenue (US 20 and WY 789 service road)', 44.01474, -107.97092, 'Worland', dict(b=26, c=29)),
    ('ACX', 'I-25 service road', 41.7483, -104.82926, 'Chugwater', dict(c=32)),
    ('AJX', 'I-25 service road', 43.6201, -106.57639, 'south of Kaycee', dict(c=35)),
    ('BGE', 'WY 51', 44.28066, -105.14828, 'Gillette to Moorcroft', dict(c=33)),
]
LIMITS = [   # line in data/raw/wy-lines.json, kind, badge, name, words
    ('teton', 'ban', '30 T', 'WY 22, Teton Pass (Wilson to the Idaho line)',
     'Any time: nothing over 60,000 lb.\nNovember 15 to April 1: no trailers at all.\nOver 10,000 lb or with a trailer: certify with WY 22 Safe Pass first.\n10% grades. Other way: US 26 by Alpine and Swan Valley.'),
    ('us191', 'limit', '20 T', 'US 191, Rock Springs to the Utah line', 'November 15 to April 1: no vehicles rated over 40,000 lb (GVWR) without the state\'s permission.'),
    ('wy77', 'limit', '40 T', 'WY 77, Shirley Basin Loop', 'No more than 80,000 lb.'),
    ('wy130', 'limit', '40 T', 'WY 130, Snowy Range, Centennial to Saratoga side', 'April 1 to June 30: no more than 80,000 lb.\nThe top closes every winter.'),
    ('wy130w', 'winter', 'WINTER', 'WY 130, Snowy Range', 'Closed every winter, about mid November to late May, from near mile 36 (above Centennial) to near mile 48 (above Ryan Park).'),
    ('us14a', 'winter', 'WINTER', 'US 14A, Burgess Junction to Lovell', 'Closed every winter, about late November to Memorial Day weekend, mile 76 to mile 98.\nLong grades of 8 to 10%. The state says it is not a good road for big loads.'),
    ('tisdale', 'limit', '50 T', 'I-25 service road, Tisdale', 'No more than 100,000 lb, and 20,000 lb on any axle.'),
    ('douglas', 'limit', '40 T', 'I-25 service road, southeast of Douglas', 'No more than 80,000 lb.'),
    ('baxter', 'limit', 'LOCAL', 'I-80 south service road, Baxter Road to Point of Rocks', 'Local traffic only, no more than 80,000 lb.'),
]
WEIGH = [   # the Highway Patrol's list; spots from WYDOT's building list (Laramie from OpenStreetMap)
    (-111.02464, 43.179396, 'Alpine port of entry', 'US 26 and US 89'), (-106.35783, 42.868017, 'Casper port of entry', 'US 20 and US 26 bypass, off I-25'),
    (-104.63295, 41.159055, 'Cheyenne I-80 port of entry', 'I-80, east of Cheyenne'), (-104.79508, 41.0576121, 'Cheyenne US 85 port of entry', 'US 85, south of Cheyenne'),
    (-104.85372, 41.081903, 'Cheyenne I-25 port of entry', 'I-25, south of Cheyenne'), (-111.03927, 41.245771, 'Evanston port of entry', 'I-80, at the Utah line'),
    (-108.62208, 44.967739, 'Frannie port of entry', 'US 310'), (-105.47093, 44.289372, 'Gillette port of entry', 'I-90, exit 128'), (-110.57693, 41.791368, 'Kemmerer port of entry', 'US 30 and US 189'),
    (-105.59102, 41.28341, 'Laramie port of entry', 'US 287, south of Laramie'), (-104.45371, 42.755472, 'Lusk port of entry', 'US 18, US 20 and US 85'),
    (-107.00928, 44.88712, 'Sheridan (Dietz) port of entry', 'I-90, exit 16'), (-104.34122, 44.412756, 'Sundance port of entry', 'I-90, exit 189'),
    (-104.21852, 42.077837, 'Torrington port of entry', 'US 26 and US 85'),
]
REST = [   # rest areas the federal list doesn't have (WYDOT's building list)
    (-104.32225, 41.537073, 'Meriden Rest Area', 'US 85, mile 54'), (-107.13668, 42.493656, 'Independence Rock Rest Area', 'WY 220'), (-105.35203, 43.321201, 'Cheyenne River Rest Area', 'WY 59'),
    (-105.20049, 42.65619, 'Orin Junction Rest Area', 'I-25, south of Douglas'), (-104.69738, 42.261073, 'Guernsey Rest Area', 'US 26'), (-106.64171, 43.71857, 'Kaycee Rest Area', 'I-25, exit 254'),
    (-104.48219, 42.747851, 'Lusk Rest Area', 'US 18 and US 20'), (-110.9922, 42.886771, 'Star Valley Rest Area', 'US 89, north of Afton'), (-104.22079, 43.37901, 'Mule Creek Junction Rest Area', 'US 18 and US 85'),
    (-104.97373, 44.275854, 'Moorcroft Rest Area', 'I-90, exit 153'), (-104.61106, 44.091317, 'Upton Rest Area', 'US 16'), (-107.24531, 43.075152, 'Waltman Rest Area', 'US 20 and US 26'),
    (-108.08508, 44.51006, 'Greybull Rest Area', 'US 14'), (-109.00888, 43.228702, 'Diversion Dam Rest Area', 'US 26, mile 96'), (-108.89752, 42.382159, 'South Pass Rest Area', 'WY 28'),
    (-108.18861, 42.544486, 'Sweetwater Rest Area', 'US 287 and WY 789, mile 42'), (-108.67009, 44.013759, 'Gooseberry Rest Area', 'WY 120, mile 37'),
]
STREET = {'RD': 'Road', 'ST': 'Street', 'AVE': 'Avenue', 'BLVD': 'Boulevard', 'LN': 'Lane', 'TRL': 'Trail', 'HWY': 'Highway', 'DR': 'Drive'}


def road(text):
    t = (text or '').split(' | ')[0].split(' / DEAD')[0]
    if t in ('', 'UNNAMED'):
        return ''
    if re.match(r'(I|US|WY) ?-?\d+', t):
        t = re.sub(r'\bI[ -](\d+)', r'I-\1', t).replace('SVRD', 'service road').replace('SERVICE RD', 'service road').replace('BUS', 'Business')
        parts = t.split(' / ')
        return ', '.join(parts[:-1]) + ' and ' + parts[-1] if len(parts) > 1 else t
    if t == 'MISSILE DR':
        return 'Missile Drive (WY 210)'
    t = re.sub(r' \(CITY DUMP RD\)| \(CEMETERY RD\)', '', t)
    return ' '.join(STREET.get(w, w if len(w) == 1 or w == 'TTT' else w.capitalize()) for w in t.split()).replace('Mckinley', 'McKinley')


def point(x, y, p):
    return {'type': 'Feature', 'properties': {k: v for k, v in p.items() if v not in ('', None, 0)}, 'geometry': {'type': 'Point', 'coordinates': [round(x, 6), round(y, 6)]}}


def line(paths, p):
    return {'type': 'Feature', 'properties': p, 'geometry': {'type': 'MultiLineString', 'coordinates': paths}}


def save(path, feats):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':'), ensure_ascii=False) for f in feats) + '\n]}\n')
    print(path, len(feats))


def heights():
    out = []
    for r in json.load(open('data/raw/wy-clearances.json')):
        name, over, what = road(r['road']), road(r['over']), ' '.join(r['what'].replace('*', ' ').split())
        place = re.match(r'([A-Z][\w .&/-]*?(?:Interchange|Separation))', what)
        if '15th' in what:
            name, over = '15th Street parking area, Cheyenne', 'S Greeley Highway'
        elif what.startswith('Blair Road'):
            name = 'Blair Road'
        elif name == 'N Center Street':
            name, over = 'N Center Street, Casper', 'the railroad'
        elif 'Ranch Driveway' in what and r['road'].startswith('I 25'):
            name = 'a ranch driveway'
        elif r['road'].startswith('I 25 /') and over:
            over = 'Hereford Lane'
        inches = min(r['inches'], r['sign'] or 999)
        out.append(point(r['lon'], r['lat'], {'id': r['id'], 'inches': inches, 'm': r['inches'], 'sign': r['sign'], 'road': name or 'an unnamed road', 'over': over,
                                              'where': place[1].replace('Mckinley', 'McKinley').replace('Rd Inter', 'Road Inter').replace('Blvd', 'Boulevard').replace('Point Of', 'Point of') if place else '', 'county': r['county'], 'dir': r['dir'] if r['dir'] != 'Both' else ''}))
    return out


def truck():
    names = {'CJD': 'WY 30', 'CJJ': 'WY 32', 'CJL': 'WY 32', 'CUD': 'WY 32', 'CZA': 'WY 319'}
    out = [point(x, y, dict(k='bridge', n=n or names[i], w=w, **t)) for i, n, y, x, w, t in POSTED]
    out.append(point(-104.0811, 44.54285, {'k': 'closed', 'n': 'Sand Creek Road (County Road 129), Beulah', 't': 'The I-90 bridge here was hit on October 16, 2025. The road is closed until further notice.'}))
    lines = json.load(open('data/raw/wy-lines.json'))
    out += [line(lines[key], {'k': 'limit', 'h': h, 'q': q, 'n': n, 't': t}) for key, h, q, n, t in LIMITS]
    for city in ('casper', 'gillette'):
        groups = {}
        for kind, street, paths in json.load(open('data/raw/wy-%s.json' % city)):
            s = street if city == 'gillette' else ' '.join(STREET.get(w, w if len(w) < 3 and w.isalpha() else w.lower() if w[0].isdigit() else w.capitalize()) for w in street.split())
            s = {'US Interstate I-25': 'I-25'}.get(s, s).replace('Mckinley', 'McKinley')
            groups.setdefault((kind, s), []).extend(paths)
        out += [line(p, dict({'k': 'city', 'c': city.capitalize(), 'r': kind, 'n': s}, **({'x': 1} if (kind, s) == ('restrict', 'E 13th Street') else {}))) for (kind, s), p in sorted(groups.items(), key=lambda g: ({'route': 0, 'city': 0, 'bypass': 1, 'restrict': 2}[g[0][0]], g[0][1]))]
    return out


def rest():
    out = []
    for f in json.load(open('data/truck-parking.geojson'))['features']:
        p, (x, y) = f['properties'], f['geometry']['coordinates']
        if p['s'] != 'WY':
            continue
        turnout = re.search(r'turn ?out', p['n'], re.I)
        name = 'Truck turnout' if turnout else p['n'].replace('bitter creak', 'Bitter Creek').replace('rest area', 'Rest Area').replace('Rest area', 'Rest Area')
        way = re.search(r'(east|west|north|south)bound', p['n'], re.I)
        way = way[0].lower() if way and turnout else ''
        if '25' in p['r'] or p['r'] == 'I-24':      # the survey says east and west on I-25: the east side is northbound
            way = {'eastbound': 'northbound', 'westbound': 'southbound'}.get(way, way)
        spot = 'mile ' + p['m'][3:] if p['m'].startswith('MM') else p['m'].lower()
        out.append(point(x, y, {'k': 'parking' if turnout or 'parking' in name.lower() else 'rest', 'n': name, 'd': '%s%s, %s' % (p['r'].replace('I-24', 'I-25'), ' ' + way if way else '', spot),
                                'p': p.get('p'), 't': 0 if turnout or 'parking' in name.lower() else 1, 'src': 'FHWA truck parking survey'}))
    return out + [point(x, y, {'k': 'rest', 'n': n, 'd': d, 't': 1, 'src': 'WYDOT'}) for x, y, n, d in REST]


if __name__ == '__main__':
    save('data/wy-clearances.geojson', heights())
    save('data/wy-truck.geojson', truck())
    save('data/official-stops/WY-weigh.geojson', [point(x, y, {'n': n, 'd': d, 'src': 'Wyoming Highway Patrol'}) for x, y, n, d in WEIGH])
    save('data/official-stops/WY-rest.geojson', rest())
