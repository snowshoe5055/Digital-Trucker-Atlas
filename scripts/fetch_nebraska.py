"""Nebraska: posted and closed bridges, low clearances in Lincoln, rest areas, weigh stations.

Writes data/neb-truck.geojson         k bridge = posted bridge (g the only number on the list; or a single truck, b tractor-trailer, d truck and trailer, tons;
                                       c 1 = closed; x 1 = on the state's list as "Other", x 2 = weight limit with no number; s 1 = state bridge; w where, y county, r what the sign says)
       data/neb-clearances.geojson    typed below: the City of Lincoln's bridge list and signs read in Street View
       data/official-stops/NE-rest.geojson and NE-weigh.geojson

NDOT refreshes its posted and closed bridge layers every day. SignType...: the tons on the sign, "24T" for that kind of truck. "24G" = the list has one number. In Street View
that was two kinds of sign: "WEIGHT LIMIT 5 TONS" for everybody (Stanton, 14th Street), and on state roads the sign with three trucks and tons only beside
the single truck (NE 16, NE 40, US 20). So the map says to read the sign.
Road and creek names come from NDOT's list of all bridges (same structure number).
The layers may be used with credit to NDOT; no promise that they are complete or right.
Run offline: python scripts/fetch_nebraska.py FOLDER (with the LAYERS as .geojson files in it).
"""
import collections
import json
import re
import sys
import time
import urllib.parse
import urllib.request

LAYERS = {
    'posted': ('https://gis.ne.gov/dot/rest/services/PostedBridgesDOT/MapServer/0', '1=1', '*'),
    'closed': ('https://gis.ne.gov/dot/rest/services/ClosedBridgesDOT/MapServer/0', '1=1', '*'),
    'names': ('https://gis.ne.gov/Enterprise/rest/services/Bridges/FeatureServer/0', "Posting<>'A'", 'StructNumber,County,Location,FeatureIntersected,Facility_Carried'),
    'rest': ('https://gis.ne.gov/Enterprise/rest/services/Rest_Areas/FeatureServer/0', '1=1', '*'),
}
CLEARANCES = [   # inches, spot, road, over, source (l = City of Lincoln bridge list, s = sign read in Street View), words
    (162, -96.65363, 40.85113, 'N 48th Street, Lincoln', 'the BNSF railroad', 's', "The sign says 13' 6\" (picture from April 2025). The city's own list says 13' 9\"."),
    (166, -96.80848, 40.81367, 'US 6 (W O Street), west of Lincoln', 'the railroad', 's', "The sign on the bridge says 13' 10\" (picture from March 2025)."),
    (148, -96.71274, 40.81366, 'the streets between Canopy Street and 8th Street, Lincoln', 'the Harris Overpass (O Street)', 'l', ''),
    (165, -96.64196, 40.85724, 'Havelock Avenue westbound, Lincoln', 'the BNSF railroad', 'l', ''),
    (177, -96.70130, 40.83916, 'US 6 (Cornhusker Highway), Lincoln', 'N 14th Street', 'l', ''),
    (116, -96.67707, 40.79621, 'Garfield Street, Lincoln', 'the Rock Island trail bridge', 'l', ''),
]
# Truck spaces: NDOT's rest area report of 2024. 0 = being rebuilt or new, no count confirmed
SPACES = {
    'Blue River Rest Area EB': 7, 'Goehner Rest Area WB': 48, 'Platte River Rest Area EB': 10, 'Melia Hill Rest Area WB': 24, 'Grand Island Rest Area EB': 7, 'Grand Island Rest Area WB': 7,
    'Kearney Rest Area EB': 7, 'Kearney Rest Area WB': 7, 'York Rest Area EB': 7, 'York Rest Area WB': 7, 'Sidney Rest Area EB': 0, 'Sidney Rest Area WB': 0, 'Brady Rest Area EB': 18,
    'Brady Rest Area WB': 22, 'Cozad Rest Area EB': 7, 'Cozad Rest Area WB': 7, 'Ogallala Rest Area WB': 0, 'Ogallala Rest Area EB': 61, 'Sutherland Rest Area EB': 7, 'Sutherland Rest Area WB': 7,
    'McCook Rest Area': 0,
}
REST_WORDS = {
    'Sidney Rest Area EB': 'Closed for rebuilding in 2024: check 511.nebraska.gov that it is open again',
    'Sidney Rest Area WB': 'Closed for rebuilding in 2024, planned for 60 trucks: check 511.nebraska.gov that it is open again',
    'Ogallala Rest Area WB': 'New building and more truck parking, open since November 2026',
}
WEIGH = [   # the State Patrol's list of scales, each found on USGS aerial photos
    (-96.46082, 40.92351, 'Waverly West weigh station', 'I-80 westbound, mile 416'),
    (-96.46036, 40.92238, 'Waverly East weigh station', 'I-80 eastbound, mile 416'),
    (-100.69657, 41.09989, 'North Platte weigh station', 'I-80 eastbound, mile 181'),
    (-100.68966, 41.09968, 'North Platte weigh station', 'I-80 westbound, mile 181'),
    (-100.70450, 41.13360, 'North Platte weigh station', 'US 30, mile 181, east of North Platte, both directions'),
    (-96.50215, 41.57322, 'Fremont weigh station', 'US 77, mile 123.7, in the middle of the road, both directions'),
    (-95.94480, 40.67483, 'Nebraska City weigh station', 'NE 2, mile 501, in the middle of the road, both directions'),
    (-97.61412, 40.09644, 'Hebron Expressway weigh station', 'US 81, mile 6.5, in the middle of the road, both directions'),
    (-97.58320, 40.14693, 'Hebron weigh station', 'US 136, mile 129, both directions'),
    (-98.45500, 42.33483, "O'Neill weigh station", 'US 20 and US 275 junction, southeast of Inman'),
    (-96.50850, 40.92655, 'Waverly weigh station', 'US 6, mile 327, northeast of Waverly'),
]
NAMES = {   # rows whose own words don't read well: road, over
    'S010 04736R': ('Bassway Strip access road', None), 'S014 00053': (None, 'the Republican River overflow'), 'S026 15009L': ('US 26 and NE 61 northbound (Ogallala)', 'Railroad Street and the railroad'),
    'S026 15009R': ('US 26 and NE 61 southbound (Ogallala)', 'Railroad Street and the railroad'), 'S051 03644': ('NE 51 (Decatur toll bridge)', 'the Missouri River'), 'S075 18205L': ('US 75 and US 77 (Dakota City)', 'the railroad and a county road'),
    'S075 18205R': ('US 75 and US 77 (Dakota City)', 'the railroad and a county road'), 'S275 18910': ('US 275 (L Street, Omaha)', 'US 75 (Kennedy Freeway)'), 'S080 14567': ('NE Link 51C (Paxton exit)', None),
    'S080 30569': ('NE Link 40C (Alda exit)', None), 'S077 06207L': ('S Coddington Avenue (Lincoln)', None), 'S180 00164': ('Adams Street (Lincoln)', None),
}
SIGNS = {   # read in Street View, December 2026; w words
    'S012 15268': 'The sign in August 2024: 11 tons for a single truck, 16 for a tractor-trailer, 29 for a truck and trailer.',
    'S016 01890': 'The sign (picture from May 2024) has 23 tons beside the single truck and no number for a tractor-trailer.',
    'S020 36120': 'The sign (picture from July 2026) has a number beside the single truck only, none for a tractor-trailer.',
    'S040 06642': 'The sign (picture from September 2026) has 23 tons beside the single truck and no number for a tractor-trailer.',
}
SMALL = {'Of', 'And', 'At', 'The', 'In', 'To'}


def ask(url, q):
    for turn in range(4):
        try:
            page = json.load(urllib.request.urlopen(urllib.request.Request(url + '/query', urllib.parse.urlencode(q).encode(), {'User-Agent': 'Digital Trucker Atlas'}), timeout=180))
            if 'error' in page:
                raise RuntimeError(str(page)[:200])
            return page
        except Exception:
            if turn == 3:
                raise
            time.sleep(15)


def get(name):
    url, where, fields = LAYERS[name]
    if len(sys.argv) > 1:
        d = json.load(open('%s/%s.geojson' % (sys.argv[1], name)))
        return d if isinstance(d, list) else d['features']
    ids = sorted(ask(url, {'where': where, 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or [])
    out = []
    for i in range(0, len(ids), 200):
        out += ask(url, {'objectIds': ','.join(map(str, ids[i:i + 200])), 'outFields': fields, 'outSR': 4326, 'geometryPrecision': 6, 'f': 'geojson'})['features']
    if len(out) != len(ids):
        raise RuntimeError('%s: %d of %d' % (name, len(out), len(ids)))
    return out


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in ('', None, 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def title(text):
    out = []
    for i, w in enumerate(text.split()):
        if re.fullmatch(r"\d+(ST|ND|RD|TH)", w, re.I):
            w = w.lower()
        elif re.fullmatch(r"[NSEW]|[NS][EW]|US\d*|UPRR|BNSF|RR|I-?\d+|N\d+\w?|[A-Z]?\d+[A-Z]?|[A-Z]-?\d+\w?|II+|IV", w, re.I):
            w = w.upper()
        elif i and w.title() in SMALL:
            w = w.lower()
        else:
            w = re.sub(r"'S\b", "'s", w.title()) if w.isupper() or w.islower() else w
        out.append(w)
    return ' '.join(out)


def road(text):
    t = re.sub(r'^IRR/', '', ' '.join((text or '').upper().split()))
    m = re.fullmatch(r'(US\d+\w?|N\d+\w?)((?:/(?:US|N)\d+\w?)*)', t)
    if m:
        return ' and '.join(re.sub(r'^(US|N)', lambda k: {'US': 'US ', 'N': 'NE '}[k[1]], p) for p in t.split('/'))
    if re.fullmatch(r'(COUNTY (HIGHWAY|HWY|ROAD|GRAVEL)|CO\.? RD|FAS \d+\w?|COLL \d+\w?|\d+ ?\d* (COLLECTOR|CNTY RD)|I80|FAU \d+)', t):
        return 'I-80' if t == 'I80' else 'County road'
    if t in ('TOWNSHIP ROAD', 'TOWNSHIP RD'):
        return 'Township road'
    m = re.fullmatch(r'(\d+) ?(RD|AV|AVE|TR|BLV|BL)-.*', t)      # Richardson County: "708 RD-654 / 655 A" = 708 Road between 654 and 655 Avenue
    if m:
        return m[1] + ' ' + {'RD': 'Road', 'AV': 'Avenue', 'AVE': 'Avenue', 'TR': 'Trail', 'BLV': 'Boulevard', 'BL': 'Boulevard'}[m[2]]
    t = re.sub(r'/?\bFAS #?\d+\w?/?|/?\bCOLL \d+\w?/?|/?\bFAU \d+\w?/?', ' ', t)
    m = re.match(r'([LS]\d+[A-Z])\b(.*)', t.strip())
    if m:
        return {'L': 'NE Link ', 'S': 'NE Spur '}[m[1][0]] + m[1][1:]
    for a, b in ((r'\bCO\.? ?(RD|ROAD)\b', 'COUNTY ROAD'), (r'\bCOUNTY RD\b', 'COUNTY ROAD'), (r'\bRD\b\.?', 'ROAD'), (r'\bAVE?\b\.?', 'AVENUE'), (r'\bST\b\.?$', 'STREET'), (r'\bBLVD?\b\.?', 'BOULEVARD'), (r'\bCOUNTY HIGHWAY\b', 'COUNTY ROAD')):
        t = re.sub(a, b, t)
    return title(t.strip(' /-')) or 'County road'


def creek(text):
    t = ' '.join((text or '').upper().split())
    if t in ('STREAM', 'CREEK', 'DRAW', 'DITCH', 'CANAL', 'RIVER', 'UNNAMED STREAM', 'IRRIGATION CANAL'):
        return {'CREEK': 'a creek', 'IRRIGATION CANAL': 'an irrigation canal', 'UNNAMED STREAM': 'a stream'}.get(t, 'a ' + t.lower())
    if re.fullmatch(r'I-?80', t):
        return 'I-80'
    if re.fullmatch(r'(US|N)\d+(/(US|N)\d+)*', t):
        return road(t)
    if t.startswith('STREAM'):
        return 'a stream'
    t = re.sub(r'\b(\d{3}-\d{3}-\w|[\w-]*\d{3}-\w)$', '', t).strip()      # railroad crossing numbers
    if re.match(r'(UPRR|BNSF)\b', t):
        return 'the railroad'
    for a, b in ((r'^([NSEW]|M|MID) (FK|FORK|BR|BRANCH|CH|CHANNEL)\b', lambda m: {'N': 'NORTH', 'S': 'SOUTH', 'E': 'EAST', 'W': 'WEST', 'M': 'MIDDLE', 'MID': 'MIDDLE'}[m[1]] + ' ' + {'F': 'FORK', 'B': 'BRANCH', 'C': 'CHANNEL'}[m[2][0]]),
                 (r'\bCR\b\.?', 'CREEK'), (r'\bTRIB\b\.?', 'TRIBUTARY'), (r'\bIRRIG\b\.?', 'IRRIGATION')):
        t = re.sub(a, b, t)
    return title(t)


def place(text):
    """'2S 1.5E OF SEWARD' = 2 mi south and 1.5 mi east of Seward. Other wording stays out: it is shorthand for the county's own files."""
    t = re.sub(r'\s*[#(].*$', '', ' '.join((text or '').upper().split()))
    t = re.sub(r'^([NSEW]?JCT) (US\d+|N\d+)/(US\d+|N\d+) ((?:\d*\.?\d+[NSEW]{1,2} ?)+)$', lambda m: '%s OF THE %s AND %s JUNCTION' % (m[4].strip(), m[2], m[3]), t)
    m = re.fullmatch(r'((?:\d*\.?\d+(?:NE|NW|SE|SW|N|S|E|W) )+)(?:MI )?(?:OF )?([A-Z][A-Z .\']+|THE \w+ AND \w+ JUNCTION)', t)
    if not m or re.search(r'\b(CL|CO|LINE|BET|JCT)\b|INTRC', m[2]):
        return ''
    ways = {'N': 'north', 'S': 'south', 'E': 'east', 'W': 'west', 'NE': 'northeast', 'NW': 'northwest', 'SE': 'southeast', 'SW': 'southwest'}
    steps = ['%g mi %s' % (float(a), ways[b]) for a, b in re.findall(r'(\d*\.?\d+)(NE|NW|SE|SW|N|S|E|W) ', m[1]) if float(a)]
    named = 'FALLS CITY' if m[2] == 'FC' else m[2]
    town = named if named.startswith('THE ') else title(named)
    town = re.sub(r'\bN(\d+)', r'NE \1', re.sub(r'\bUS(\d+)', r'US \1', town)).replace('THE ', 'the ').replace(' AND ', ' and ').replace('JUNCTION', 'junction')
    return (', '.join(steps) + ' of ' + town) if steps else 'at ' + town


def tons(text):
    m = re.fullmatch(r'(\d+(?:\.\d+)?)([TG])', (text or '').strip())
    if not m or not float(m[1]):
        return 0, ''
    return (int(float(m[1])) if float(m[1]) == int(float(m[1])) else float(m[1])), m[2]


def bridges():
    names = {f['properties']['StructNumber'].strip(): f['properties'] for f in get('names')}
    posted, closed = get('posted'), get('closed')
    missing = sorted({f['properties']['StructureNumber'].strip() for f in posted + closed} - set(names))
    if missing and len(sys.argv) < 2:
        url, _, fields = LAYERS['names']
        for i in range(0, len(missing), 50):
            where = 'StructNumber IN (%s)' % ','.join("'%s'" % re.sub(r'[^\w ]', '', n) for n in missing[i:i + 50])
            for f in ask(url, {'where': where, 'outFields': fields, 'returnGeometry': 'false', 'f': 'json'}).get('features', []):
                names[f['attributes']['StructNumber'].strip()] = f['attributes']
    out, shut = [], {f['properties']['StructureNumber'].strip() for f in closed}
    for f in closed + posted:
        p = f['properties']
        key, is_closed = p['StructureNumber'].strip(), p['Posting'] == 'Closed'
        if not is_closed and key in shut:
            continue
        b = names.get(key, {})
        lat, lon = (p['Lat'], p['Lon']) if is_closed else (p['PreciseLat'], p['PreciseLon'])
        if not lat or not lon or not (39.9 < lat < 43.1 and -104.1 < lon < -95.2):
            print('   no spot: ' + key)
            continue
        q = {'k': 'bridge', 'n': road(b.get('Facility_Carried')) if b else 'Local road', 'o': creek(b.get('FeatureIntersected')), 'w': place(b.get('Location')),
             'y': (b.get('County') or '').strip() or re.sub(r' County$', '', p['Owner']) * p['Owner'].endswith(' County'), 's': int(p['MapLayer'] != 'LocalSystem')}
        fix = NAMES.get(key, (None, None))
        q['n'], q['o'] = fix[0] or q['n'], fix[1] or q['o']
        q['r'] = SIGNS.get(key)
        if is_closed:
            q['c'] = 1
        else:
            (a, ka), (t, kt), (d, kd) = tons(p['SignTypeSUT']), tons(p['SignType3S2']), tons(p['SignType3_3'])
            gross = [n for n, k in ((a, ka), (t, kt), (d, kd)) if k == 'G']
            if gross:
                q['g'] = min(gross)
            elif a or t or d:
                q.update(a=a, b=t, d=d)
            else:
                q['x'] = 1 if p['Posting'].startswith('Other') else 2
        out.append(feature('Point', [round(lon, 5), round(lat, 5)], q))
    return out


def rest():
    out = []
    for f in get('rest'):
        p, xy = f['properties'], f['geometry']['coordinates']
        name = ' '.join(p['Display_Name'].split())
        m = re.search(r'(?:MM|RP) ?([\d.]+)', p['Ph_Address'] or '')
        way = {'EB': 'eastbound', 'WB': 'westbound'}.get(name[-2:])
        if name not in SPACES:
            print('   new rest area, no truck spaces typed: ' + name)
        d = 'I-80 %s, mile %g' % (way, round(float(m[1]))) if m and way else 'US 6 and US 34, east of McCook' if name.startswith('McCook') else ''
        if name in REST_WORDS:
            d += '. ' + REST_WORDS[name]
        out.append(feature('Point', [round(xy[0], 5), round(xy[1], 5)], {'k': 'rest', 'n': re.sub(r' (EB|WB)$', '', name), 'd': d, 'p': SPACES.get(name, 0), 't': 1, 'src': 'NDOT'}))
    out.append(feature('Point', [-102.1846, 41.0303], {'k': 'parking', 'n': 'US 138 truck parking (no services)', 'd': 'I-80 exit 101, both directions', 'p': 60, 'src': 'NDOT'}))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    spots, stops = bridges(), rest()
    n = collections.Counter('closed' if 'c' in f['properties'] else 'posted' for f in spots)
    if n['posted'] < 2500 or n['closed'] < 60 or len(stops) < 18:
        raise RuntimeError('only %d posted and %d closed bridges, %d rest areas; keeping the old files' % (n['posted'], n['closed'], len(stops)))
    write('data/neb-truck.geojson', spots)
    write('data/neb-clearances.geojson', [feature('Point', [x, y], {'id': i + 1, 'inches': h, 'road': r, 'over': o, 'sign': int(s == 's'), 'd': d}) for i, (h, x, y, r, o, s, d) in enumerate(CLEARANCES)])
    write('data/official-stops/NE-rest.geojson', stops)
    write('data/official-stops/NE-weigh.geojson', [feature('Point', [x, y], {'n': n_, 'd': d, 'src': 'Nebraska State Patrol, USGS aerial photos'}) for x, y, n_, d in WEIGH])
    print('Nebraska: %d posted bridges (%d on state roads, %d with no tons), %d closed, %d low clearances, %d rest areas, %d weigh stations'
          % (n['posted'], sum('s' in f['properties'] for f in spots), sum('x' in f['properties'] for f in spots), n['closed'], len(CLEARANCES), len(stops), len(WEIGH)))


if __name__ == '__main__':
    main()
