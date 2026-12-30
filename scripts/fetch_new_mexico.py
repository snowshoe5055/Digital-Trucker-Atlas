"""New Mexico: posted heights, no-truck, weight limit, truck route and truck lane signs, roads closed to long or heavy trucks, Santa Fe truck streets, weigh stations.

NMDOT drove its roads in 2023 and 2024 and lists every sign it photographed, with the words on it (Sign layer, about 431,000 signs).
Writes data/nm-truck.geojson         points: k no = no trucks, wt = weight limit, route = truck route, lane = truck lane, roll = truck rollover curve
                                       (t words on the sign, a b d tons for straight truck, tractor-trailer, longer, r road, m photographed)
                                     lines: k rule = a road rule from the signs (RULES), route / ban with c = Santa Fe
       data/nm-clearances.geojson    low bridges, 14 ft 0 in or less (HEIGHTS)
       data/official-stops/NM-weigh.geojson
HEIGHTS, RULES and WEIGH are typed by hand from the sign list in December 2026, and placed on USGS aerial photos. The script checks that
the height signs still read the same.
Run offline: python scripts/fetch_new_mexico.py FOLDER (signs.geojson, lines.json, sf_TruckRoutes_1.geojson, sf_TruckBannedRoads_1.geojson)
"""
import collections
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

ORG = 'https://services.arcgis.com/hOpd7wfnKm16p9D9/arcgis/rest/services/'
SFE = 'https://services7.arcgis.com/p0Gk2nDbPs7KEqSZ/arcgis/rest/services/'
LINES = 'https://gis.dot.nm.gov/epermit/rest/services/Network_Layers/Route_Measures/MapServer/'
FIELDS = 'OBJECTID,ROUTENAME,DIRECTION,MEASURE,MUTCDNAME,MUTCDCODE,SIGNTEXT,LATITUDE,LONGITUDE,COLLECTION_DATE'
WORDS = ('TRUCK', 'CLEARANCE', 'TONS', 'WEIGHT', 'LOAD LIMIT', 'SEMI', 'TRACTOR', 'COMMERCIAL VEH', 'LBS', 'OVER 65', '6 WHEELS')
CODES = ('W12-2', 'R12', 'R5-2', 'R14', 'W1-13', 'R4-5', 'NS101', 'NS169', 'NS481', 'NS690', 'NS792', 'NS631', 'NS959')
WHERE = ' OR '.join(["UPPER(SIGNTEXT) LIKE '%%%s%%'" % w for w in WORDS] + ["MUTCDCODE LIKE '%s%%'" % c for c in CODES])
LAYERS = {
    'signs': (ORG + 'Sign/FeatureServer/0', WHERE, FIELDS),
    'sf_TruckRoutes_1': (SFE + 'TruckRoutes_1/FeatureServer/0', '1=1', '*'),
    'sf_TruckBannedRoads_1': (SFE + 'TruckBannedRoads_1/FeatureServer/0', '1=1', '*'),
}

# inches, spot, road, what's above, extra words. Every height is the one on the sign.
HEIGHTS = [
    (164, -108.70965, 32.35096, 'US 70, Lordsburg', 'the railroad', ''),
    (165, -107.01038, 32.67131, 'The county road near Rincon', 'I-25', ''),
    (163, -108.42231, 32.20177, 'The road at I-10 exit 42 (Separ)', 'I-10', "The north side's sign: 13' 8\"."),
    (162, -108.98863, 32.22748, 'The road at I-10 exit 3 (Steins)', 'I-10', "The south side's sign: 13' 7\"."),
    (164, -107.31485, 32.96568, 'The county road near Hillsboro exit 63', 'I-25', ''),
    (163, -106.87684, 34.34950, 'The road at I-25 exit 169', 'I-25', ''),
    (152, -105.24360, 33.36690, 'NM 395 bridge, Hondo', '', 'The steel is over the road.'),
    (167, -106.64696, 35.08396, 'Central Ave, Albuquerque', 'the railroad', ''),
    (167, -106.66645, 35.14308, 'Montano Rd NW, Albuquerque', 'the street bridge', ''),
    (167, -106.62650, 35.00800, 'Los Picaros Rd SE, Albuquerque', 'the highway', ''),
    (167, -106.64329, 35.18278, 'NM 423 (Paseo del Norte), Albuquerque', 'Rio Grande Blvd', "Westbound 13' 11\", eastbound 14' 1\". No trucks over 5 tons here."),
    (167, -106.63574, 35.18112, 'NM 423 (Paseo del Norte), Albuquerque', 'the street bridge', "No trucks over 5 tons here."),
    (167, -106.49014, 35.37485, 'NM 313, Algodones', 'the railroad', "A warning sign on the west side says 12' 6\"."),
    (167, -104.99141, 35.78020, 'NM 161, near Watrous', 'I-25', ''),
    (166, -103.96801, 35.12156, 'Old US 66, near Montoya', 'I-40', ''),
    (120, -105.27954, 35.45078, 'I-25 frontage road, south of Las Vegas', '', 'This is the warning sign. The low spot is farther on: we could not find it on the aerial photo.'),
    (168, -105.10032, 35.69980, 'The county road northeast of Las Vegas', 'I-25', ''),
    (163, -105.79340, 35.57938, 'The road near Glorieta', 'I-25', ''),
    (162, -107.75541, 35.07415, 'NM 124 (old US 66), McCartys', 'I-40', ''),
    (158, -108.77962, 35.52278, 'Acoma St, Gallup', 'I-40', ''),
    (162, -108.95133, 35.45183, 'NM 118 (old US 66), west of Gallup', 'I-40', ''),
]

# Low on the sign list, but not low: spot, why
NOT_LOW = [(-106.63764, 35.07870, 'Coal Ave SE under I-25: the list says 13 ft 11 in, the sign reads 15 ft 7 in (owner in Street View, December 2026, and OpenStreetMap)'),
           (-107.68746, 35.06524, 'NM 124: warning sign for the I-40 bridge at McCartys'), (-107.65881, 35.0729, 'NM 124: warning sign for the I-40 bridge at McCartys')]
READ = {'NM 313, Algodones', 'I-25 frontage road, south of Las Vegas'}     # read again in Street View, December 2026

# route, from, to (NMDOT route measure, miles), h = hard rule or a = advice, badge, name, words
RULES = [
    ('US82P', 0.4, 16.34, 'h', '65 FT', 'US 82, Alamogordo to Cloudcroft', 'No trucks over 65 ft.\nOver 11 tons: no trucks without a retarder brake.\nSteep: 6% grade for 16 miles. Going down, the signs say trucks 35 mph.'),
    ('US82P', 16.34, 106.5, 'h', '65 FT', 'US 82, Cloudcroft to Artesia', 'No trucks over 65 ft between Artesia and Alamogordo.\nWest of Cloudcroft: over 11 tons, no trucks without a retarder brake.'),
    ('US380P', 65.2, 107.5, 'h', '65 FT', 'US 380, Carrizozo to Hondo', 'No trucks over 65 ft.'),
    ('NM14P', 5.2, 45.9, 'h', '55 FT', 'NM 14, Tijeras to Santa Fe', 'Vehicle length limit 55 ft. Longer needs a permit.'),
    ('NM112P', 0, 44.63, 'h', 'NO', 'NM 112, Gallina to Tierra Amarilla', 'No through trucks.\nMost: 10 ft wide, 5 tons, 30 ft long.'),
    ('NM126P', 2.8, 30.0, 'h', 'NO', 'NM 126, east of Cuba', 'Heavy trucks and semi trailers prohibited.\nMountain road, not improved.'),
    ('NM165P', 8.9, 16.43, 'h', 'NO', 'NM 165, above Placitas', 'Heavy trucks and semi trailers prohibited.\nMountain road, not improved.'),
    ('NM503P', 7.7, 14.54, 'h', 'NO', 'NM 503, Nambe to Cundiyo', 'Mountain road. No through trucks.'),
    ('NM556P', 1.92, 15.04, 'h', '3 T', 'NM 556 (Tramway), Albuquerque', 'No trucks over 3 tons between I-25 and I-40.'),
    ('NM423P', 0.83, 4.1, 'h', '5 T', 'NM 423 (Paseo del Norte), Albuquerque', 'No trucks over 5 tons between Coors Blvd and 2nd St.'),
    ('NM4P', 0, 63.1, 'a', '!', 'NM 4, San Ysidro to White Rock', 'Mountain road. The signs tell through trucks to take another road.'),
    ('NM15P', 6.5, 25.0, 'a', '!', 'NM 15, Pinos Altos to NM 35', 'Mountain road. The signs tell through trucks and trailers to take another road.'),
    ('NM152P', 15.0, 48.0, 'a', '!', 'NM 152 over Emory Pass', 'Mountain road. The signs tell through trucks and trailers to take another road, and say trailers are not recommended.'),
    ('NM78P', 0, 15.23, 'a', '!', 'NM 78, US 180 to Arizona', 'Curves and mountain grades. The sign says truckers not recommended.'),
    ('NM159P', 0, 26.16, 'a', '!', 'NM 159, Mogollon', 'Sharp turns and steep grades. The sign says trailers over 17 ft are unsafe.'),
]

WEIGH = [   # ports of entry: on the lot in USGS aerial photos, hours from NMDOT's port page (December 2026)
    (-106.6062, 32.0653, 'Anthony port of entry', 'I-10 westbound, mile 159. Open 24/7'),
    (-104.2760, 32.2985, 'Carlsbad port of entry', 'US 62 and US 180, southwest of Carlsbad. Mon-Fri 7 am-3 pm'),
    (-103.1744, 36.4360, 'Clayton port of entry', 'US 87, Clayton. Tue-Fri 7 am-3 pm'),
    (-108.9017, 35.4852, 'Gallup port of entry', 'I-40 eastbound, mile 12. Open 24/7'),
    (-103.0897, 32.7266, 'Hobbs port of entry', 'US 62 and US 180, east of Hobbs. Mon-Fri 6 am-4 pm. Signs: closed to eastbound trucks'),
    (-108.6972, 32.3404, 'Lordsburg port of entry', 'I-10 eastbound, mile 23. Open 24/7'),
    (-108.6976, 32.3425, 'Lordsburg weigh station', 'I-10 westbound, mile 24'),
    (-106.0283, 32.5283, 'Orogrande port of entry', 'US 54 northbound, mile 41. Mon-Fri 6 am-9 pm'),
    (-103.1062, 35.6041, 'Nara Visa port of entry', 'US 54 westbound. Mon-Fri 7 am-6 pm, Sat-Sun 8 am-6 pm'),
    (-104.4834, 36.9901, 'Raton port of entry', 'I-25 southbound, mile 460. Mon-Fri 6 am-10 pm, Sat-Sun 6 am-6 pm'),
    (-103.3016, 35.1133, 'San Jon port of entry', 'I-40 westbound, mile 357. Open 24/7'),
    (-106.6803, 31.7911, 'Santa Teresa port of entry', 'NM 136 at the border. Mon-Fri 6 am-8 pm'),
    (-103.0614, 34.3895, 'Texico port of entry', 'US 60, US 70 and US 84 westbound. Every day 7 am-10 pm'),
    # weigh stations the state's signs mark: seen in the aerial photos
    (-107.3175, 33.0016, 'Weigh station near Hillsboro exit 63', 'I-25 northbound, mile 68'),
    (-107.8786, 36.9803, 'Cedar Hill weigh station', 'US 550 southbound, near the Colorado line'),
    (-103.5920, 34.4221, 'Roadside weigh station', 'US 60 and US 84, west of Melrose, both directions'),
    (-103.2969, 33.2573, 'Tatum weigh station', 'US 380, east of Tatum'),
    (-105.1895, 34.5925, 'Vaughn weigh station', 'US 54 and US 285, Vaughn'),
    (-103.7858, 36.6818, 'Sierra Grande weigh station', 'US 64 and US 87 westbound, at the rest area'),
    (-107.8460, 34.1443, 'Datil weigh station', 'US 60 and NM 12, Datil'),
    # only a sign and a wide shoulder: the dot is on the sign
    (-108.1980, 32.7819, 'Roadside weigh station', 'US 180, Santa Clara, both directions'),
    (-104.4746, 33.5041, 'Roadside weigh station', 'US 70 westbound, northeast of Roswell'),
    (-103.7429, 33.4043, 'Roadside weigh station', 'US 380 eastbound, near Caprock'),
    (-106.0785, 33.3233, 'Roadside weigh station', 'US 54 northbound, north of Three Rivers'),
    (-103.6432, 33.9559, 'Roadside weigh station', 'US 70, near Elida, both directions'),
    (-108.6531, 35.9341, 'Roadside weigh station', 'US 491 northbound, north of Tohatchi'),
    (-108.7255, 36.4855, 'Roadside weigh station', 'US 491 southbound, south of Shiprock'),
    (-106.7857, 35.5384, 'Roadside weigh station', 'US 550 southbound, San Ysidro'),
    (-106.8026, 35.5552, 'Roadside weigh station', 'US 550 northbound, west of San Ysidro'),
    (-104.1283, 32.3173, 'Roadside weigh station', 'US 285, near Loving'),
    (-106.6844, 31.8654, 'Roadside weigh station', 'NM 136, Santa Teresa'),
]


def get(name):
    url, where, fields = LAYERS[name]
    if len(sys.argv) > 1:
        return json.load(open('%s/%s.geojson' % (sys.argv[1], name)))['features']
    out = []
    while True:
        q = url + '/query?' + urllib.parse.urlencode({'where': where, 'outFields': fields, 'outSR': 4326, 'f': 'geojson', 'geometryPrecision': 5,
                                                      'resultOffset': len(out), 'resultRecordCount': 1000})
        for turn in range(4):
            try:
                page = json.load(urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'Digital Trucker Atlas'}), timeout=180))
                if 'features' not in page:
                    raise RuntimeError(str(page)[:200])
                break
            except Exception:
                if turn == 3:
                    raise
                time.sleep(10)
        got = page['features']
        out += got
        if not got or not ((page.get('properties') or {}).get('exceededTransferLimit') or page.get('exceededTransferLimit') or len(got) == 1000):
            return out


def paths(f):
    g = f.get('geometry')
    if not g or not g.get('coordinates'):
        return []
    lines = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    return [[[round(x, 5) for x in p[:2]] for p in c] for c in lines if len(c) > 1]


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def simple(line, off):
    """Leave out points that move the line less than off meters."""
    if len(line) < 3:
        return line
    keep, todo = {0, len(line) - 1}, [(0, len(line) - 1)]
    kx = 111320 * math.cos(math.radians(line[0][1]))
    while todo:
        a, b = todo.pop()
        ax, ay, bx, by = line[a][0] * kx, line[a][1] * 110540, line[b][0] * kx, line[b][1] * 110540
        dx, dy, far, at = bx - ax, by - ay, off, None
        size = dx * dx + dy * dy
        for i in range(a + 1, b):
            px, py = line[i][0] * kx, line[i][1] * 110540
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / size)) if size else 0
            d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > far:
                far, at = d, i
        if at:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [line[i] for i in sorted(keep)]


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def text(p):
    t = re.sub(r'\s+', ' ', (p.get('SIGNTEXT') or '').upper()).strip()
    for a, b in ((r'PROH?I?H?[AI]?B+H?I?B?I?TED|PROBH?IBITED', 'PROHIBITED'), ('WIEIGHT', 'WEIGHT'), ('TONES', 'TONS'), (r'OVER S TONS', 'OVER 5 TONS'), (r'AXEL', 'AXLE'), (r'(\d)-TONS', r'\1 TONS'), (r'(\d)TONS', r'\1 TONS'),
                 (r'\b10000\b|\b10 000\b', '10,000'), ('RESTRICTONS', 'RESTRICTIONS'), ('THRO TRUCK', 'THRU TRUCK'), ('PROHOBITED|PROHABITED', 'PROHIBITED'), ('LBS IN LO$', 'LBS IN LOVING'), ('6WHEELS', '6 WHEELS'),
                 ('MANTANO', 'MONTANO'), ('PASEO DEL NOSTE', 'PASEO DEL NORTE'), ('OVER TO TONS', 'OVER 10 TONS'), ('COMMERCIA; TRUCKS USE ALTIMATE AROUTE', 'COMMERCIAL TRUCKS USE ALTERNATE ROUTE'), ('AVE 5 LIMIT', '5 LIMIT'),
                 ('WEIGHT 5 LIMIT', 'WEIGHT LIMIT 5 TONS'), ('TRUCKC', 'TRUCKS'), ('BETSWEEN', 'BETWEEN'), ("M-GAFFEY|M GAFFAY|MC GAFFEY", 'MCGAFFEY'), ('BT STATE ORDINANC$', 'BY STATE ORDINANCE'), ('DRDINANCE', 'ORDINANCE'), ('BREAKES', 'BRAKES'), ('OVER 1000LBS', 'OVER 10,000 LBS'), ('NO TICE22 TON WEIGHT LIMIT 3KIZ', '22 TON WEIGHT LIMIT AHEAD ON'), ('TRACTOT', 'TRACTOR'), ('ON ON ', 'ON '),
                 ('ESCEPT SCHOOL BUSSES', 'EXCEPT SCHOOL BUSES'), ('TONDS', 'TONS'), ('THRUE', 'THRU'), ('CROSS HIEGHT', 'GROSS WEIGHT'), ('ALAMOGOROD', 'ALAMOGORDO'), ('CARRIZOZ AND', 'CARRIZOZO AND'), ('1000FI', '1000 FT'), ('TRAWAY', 'TRAMWAY'),
                 ('TRAMWAYS$', 'TRAMWAY'), ('JUNCATION', 'JUNCTION'), ('UNMPROVED|UNIMPROVER', 'UNIMPROVED'), ('EAST OF 1-25', 'EAST OF I-25'), ('LIMIT15 T', 'LIMIT 15 T'), ('OVER 65(?: FEET IN LENGTH|`|\')?', 'OVER 65 FT'), ('CLOUDCRO?F?$', 'CLOUDCROFT'),
                 ('TURNFOR', 'TURN FOR'), ('NO LANE TRUCKS', 'NO TRUCKS'), ('MAX. LE( 30)?$', 'MAX. LENGTH 30 FT')):
        t = re.sub(a, b, t)
    return t


SKIP = re.compile(r'TURNING|CROSSING|ENTER|ENTRANCE|EXITING|EXISTING|TURN ?AROUND|PARKING|PORT OF|WEIGHT? ?ST|WRONG WAY|DELIVER|PLEASE|PRIVATE|TRASH|CHASER|RETARDER BRAKES IS|ENGINE BRAKE|WEIGHTSTAT|SEMIN?OLE|SEMILONE|'
                  r'FIRE TRUCK|AUTOS|MEDCO|HOOKUP|REDUCE SPEED|TERMINAL|WEIGHT WATCH|PULL OFF|GATE A18|PREPASS|IN.CAB|OPEN|DIESEL|MUST PRO|COMPACT CARS|TOW ?BARS|LIBERTY OIL|LA CUEVA|CEMENT DRIVE|WITHOUT PERM|END TRUCK RES|DEVERIES')


def kind(p, t):
    c, n = p.get('MUTCDCODE') or '', p.get('MUTCDNAME') or ''
    if re.search(r'NO (BIG )?TRUCKS? TURNING|TRUCKS? NO (LEFT|RIGHT)|^RES[. ].*OVER \d+ TONS', t):
        return 'no'
    if re.match(r'\d+ TONS EXCEPT', t):
        return 'wt'
    if SKIP.search(t):
        return None
    if c.startswith('W1-13'):
        return 'roll'
    if c.startswith('R4-5') or re.search(r'TRUCKS USE (THE )?(RIGHT|2 RIGHT)|NO TRUCKS LEFT LANE', t):
        return 'lane'
    if re.search(r'TRUCK ?S? ?(ROUTE|BY.?PASS)', t) and not re.search(r'^NO |RESTRICT', t) or c.startswith('R14-1'):
        return 'route'
    if re.search(r'NO (THRU|THROUGH) TRA|(NO|NOT?) .*(TRUCK|SEMI|TRACTOR|COMMERCIAL VEH|TRAILERS)|(TRUCK|COMMERCIAL VEH|SEMI).*(PROHIBIT|EXCLUDED|CLOSED|RESTRICTION)|CLOSED TO ALL TRUCKS|ALL TRUCKS OVER|TRUCKS OVER|6 WHEELS|^OVER .*(TON|LBS)|TONS AND OVER', t):
        return 'no'
    if c.startswith(('R12', 'NS101')) or re.search(r'(WEIGHT|LOAD) LIMIT', t):
        return 'wt'
    if c.startswith(('R5-2', 'NS169', 'NS481', 'NS690', 'NS792', 'NS631', 'NS959')):
        return 'no'
    return None


def tons(t):
    """Up to three limits on one sign: straight truck, tractor-trailer, longer combination."""
    m = re.search(r'([\d,]{4,6}) ?(LB|POUND|GVW)', t)
    if m:
        return [int(m[1].replace(',', '')) / 2000]
    if re.search(r'\b26K', t):
        return [13]
    many = re.findall(r'(\d+) ?T\b', t)
    if len(many) > 1:
        return [int(x) for x in many[:3]]
    m = re.search(r'(\d+) ?TONS GROSS', t) or re.search(r'(\d+)( 1/2)? ?-?TON', t)
    if m:
        return [int(m[1]) + (.5 if m.lastindex > 1 and m[2] else 0)]
    return []


def roadname(name):
    m = re.match(r'(I|US|NM|BL|SL)0*(\d+)[PM]$', name or '')
    if m:
        return {'I': 'I-', 'BL': 'I-%s Business' }.get(m[1], m[1] + ' ') + m[2] if m[1] != 'BL' else 'Business loop, I-' + m[2]
    return 'frontage road' if (name or '').startswith('FR') else ''


def points(signs):
    items = []
    for f in signs:
        p = f['properties']
        t = text(p)
        k = kind(p, t)
        if k:
            items.append({'k': k, 't': t, 'xy': [round(p['LONGITUDE'], 5), round(p['LATITUDE'], 5)], 'r': roadname(p['ROUTENAME']), 'm': (p.get('COLLECTION_DATE') or '')[-4:], 'c': p.get('MUTCDCODE') or ''})
    items.sort(key=lambda i: (i['xy'][1], i['xy'][0]))
    out = []
    for i in items:         # plates on one post, or the same words on both sides of the street
        near = next((o for o in reversed(out[-60:]) if abs(o['xy'][1] - i['xy'][1]) < .0004 and meters(o['xy'], i['xy']) < 18 and {o['k'], i['k']} in ({'no'}, {'wt'}, {'no', 'wt'}, {'route'}, {'lane'}, {'roll'})), None)
        if not near:
            out.append(i)
            continue
        if i['t'] and i['t'] not in near['t']:
            near['t'] = i['t'] if not near['t'] or near['t'] in i['t'] else near['t'] + ' / ' + i['t']
        if i['k'] == 'no':
            near['k'] = 'no'
    done = []
    for i in out:
        t, many = i['t'], tons(i['t']) if i['k'] in ('no', 'wt') else []
        if not many and i['k'] == 'wt':
            m = re.match(r'(\d{1,2})( ON NM \d+)?$', t)      # "5", "10": the number alone on a weight sign
            many = [int(m[1])] if m else [5] if t == '10,000' else []
            if not many:
                continue
        if i['k'] == 'wt' and min(many) >= 40:
            continue
        a = [int(x) if x == int(x) else x for x in many] + [0, 0, 0]
        done.append(feature('Point', i['xy'], {'k': i['k'], 't': t, 'a': a[0], 'b': a[1], 'd': a[2], 'r': i['r'], 'm': i['m']}))
    return done


def rules():
    names = sorted({r[0] for r in RULES})
    if len(sys.argv) > 1:
        found = json.load(open(sys.argv[1] + '/lines.json'))
    else:
        found = {}
        for layer in (0, 1):
            q = LINES + '%d/query?' % layer + urllib.parse.urlencode({'where': 'RouteId IN (%s)' % ','.join("'%s'" % n for n in names), 'outFields': 'RouteId', 'returnM': 'true', 'outSR': 4326,
                                                                      'geometryPrecision': 6, 'f': 'json'})
            for f in json.load(urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'Digital Trucker Atlas'}), timeout=180)).get('features', []):
                found.setdefault(f['attributes']['RouteId'], []).append(f)
    out = []
    for n, (route, a, b, hard, badge, name, words) in enumerate(RULES):
        lines = []
        for f in found.get(route, []):
            for path in f['geometry']['paths']:
                part = [[round(x[0], 5), round(x[1], 5)] for x in path if a <= x[2] <= b]
                if len(part) > 1:
                    lines.append(simple(part, 10))
        if not lines:
            raise RuntimeError('no line for ' + route)
        out.append(feature('MultiLineString', lines, {'k': 'rule', 'h': hard, 'q': badge, 'n': name, 't': words}))
    return out


def santa_fe():
    out = []
    for name, k in (('sf_TruckRoutes_1', 'route'), ('sf_TruckBannedRoads_1', 'ban')):
        groups = collections.OrderedDict()
        for f in get(name):
            p = f['properties']
            if k == 'ban':
                street = (p.get('ROADNAME') or p.get('STREET') or '').strip()
            else:
                street = ' '.join(x for x in ((p.get(c) or '').strip() for c in ('STDIR', 'STNAM', 'STSUF')) if x)
            groups.setdefault(' '.join(w.capitalize() if len(w) > 2 or w in ('RD', 'ST', 'DR', 'LN') else w for w in street.split()), []).extend(paths(f))
        out += [feature('MultiLineString', [simple(c, 4) for c in lines], {'k': k, 'n': street, 'c': 'Santa Fe'}) for street, lines in groups.items() if lines]
    return out


def inches(t):
    m = re.search(r"(?<!\d)(\d{1,2}) ?(?:FT\.?|'|-| )[ -]*(\d{1,2})", t)
    return int(m[1]) * 12 + int(m[2]) if m and 7 <= int(m[1]) <= 22 and int(m[2]) < 12 else 0


def heights(signs):
    low = [(inches(text(f['properties'])), [f['properties']['LONGITUDE'], f['properties']['LATITUDE']]) for f in signs if 'W12-2' in (f['properties'].get('MUTCDCODE') or '')]
    low = [s for s in low if 0 < s[0] <= 168]
    out = []
    for n, (h, x, y, on, over, words) in enumerate(HEIGHTS):
        if not any(s[0] == h and meters(s[1], [x, y]) < 400 for s in low):
            print('   height sign changed or gone: %s' % on)
        out.append(feature('Point', [x, y], {'id': str(n + 1), 'inches': h, 'road': on, 'over': over, 'd': words, 'read': 1 if on in READ else 0}))
    left = [s for s in low if not any(meters(s[1], [x[1], x[2]]) < 1300 for x in HEIGHTS) and not any(meters(s[1], [x[0], x[1]]) < 60 for x in NOT_LOW)]
    print('   low clearances: %d; low signs not near one: %s' % (len(out), [(s[0], [round(c, 5) for c in s[1]]) for s in left]))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    signs = get('signs')
    low, dots, roads, city = heights(signs), points(signs), rules(), santa_fe()
    count = collections.Counter(f['properties']['k'] for f in dots)
    if count['no'] < 350 or count['wt'] < 60 or len(city) < 20:
        raise RuntimeError('only %s and %d Santa Fe streets; keeping the old files' % (dict(count), len(city)))
    write('data/nm-truck.geojson', roads + city + dots)
    write('data/nm-clearances.geojson', low)
    write('data/official-stops/NM-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'NMDOT signs (2024) and port list, USGS aerial photos'}) for x, y, n, d in WEIGH])
    print('New Mexico: %d low bridges, %d road rules, %s, %d Santa Fe streets, %d weigh stations' % (len(low), len(roads), dict(count), len(city), len(WEIGH)))


if __name__ == '__main__':
    main()
