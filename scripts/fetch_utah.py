"""Utah: highways with truck limits, truck and weight signs, low clearances, Salt Lake City truck routes.

Sources
  UDOT "Secondary Highways with Additional Restrictions" (September 22, 2025) and UDOT's signs: the HIGHWAYS table below. UDOT says
      the list covers all vehicles, not only permit loads. Check it by hand when UDOT puts out a new list:
      https://connect.udot.utah.gov/business/motor-carriers/size-weight-permitting/highway-restrictions-2/
  National Park Service: Zion limits since June 7, 2026, https://www.nps.gov/zion/planyourvisit/large-vehicles.htm
  UDOT Mile_Point_Tenth_Measures: a point every tenth of a mile, used to draw those stretches
  UDOT Signs: every sign along a state highway (seen 2023): no trucks R5-2, R5-4, weight R12, low clearance W12-2
  UDOTBridgesOpenData: every bridge. MIN_VERT_CLEARANCE_UNDER / _OVER in feet and tenths, 99.9 = no limit
  Salt Lake City Code 12.104.040 (truck routes), drawn on UGRC's road lines (state highways are truck routes too)

Writes data/ut-truck.geojson: lines k=ban | warn | pilot (n road, b badge, d text) and k=route (n street); points k=sign (as in Iowa)
Writes data/ut-clearances.geojson: points id, inches, road, over, deck, feet, sign, note
"""
import collections
import json
import math
import re
import time
import urllib.parse
import urllib.request

ARC = 'https://services.arcgis.com/pA2nEVnB6tquxgOW/arcgis/rest/services/'
SIGNS = ARC + 'Signs/FeatureServer/0'
BRIDGES = 'https://central.udot.utah.gov/central/rest/services/UDOT/UDOTBridgesOpenData/MapServer/0'
MILES = 'https://roads.udot.utah.gov/server/rest/services/Public/Mile_Point_Tenth_Measures_Open_Data/MapServer/0'
ROADS = 'https://services1.arcgis.com/99lidPhWCzftIe9K/arcgis/rest/services/UtahRoads/FeatureServer/0'
MIN = {'ban': 6, 'warn': 4, 'pilot': 3, 'route': 8, 'sign': 40, 'clear': 25}    # fewer = broken download
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
SHOW = 180      # inches: 15 ft

# (kind, UDOT route, from mile, to mile, name, badge, text)
HIGHWAYS = [
    ('ban', '0009P', 32.6, 44.7, 'UT 9, Zion National Park', 'NO TRUCKS',
     'No semis and no hazmat between Canyon Junction and the east entrance. No vehicle over 11\' 4" high, 7\' 10" wide or 50,000 lb. '
     'Longest: 35\' 9" for one vehicle, 50 ft with a trailer. Go around on UT 59.'),
    ('ban', '0128P', 0, 41.5, 'UT 128, Moab to Cisco', '55,000 LB', 'No trucks over 55,000 lb gross, except local trucks and deliveries.'),
    ('ban', '0148P', 0, 2.5, 'UT 148, Cedar Breaks', '26,000 LB', 'No vehicles over 26,000 lb gross through Cedar Breaks National Monument.'),
    ('ban', '0039P', 9, '0158P', 'UT 39, Ogden Canyon', '50 FT', 'No vehicles over 50 ft long or 10 ft wide, from Harrison Blvd to Pineview Reservoir.'),
    ('ban', '0224P', 0, 1.2, 'UT 224, Empire Pass', '45 FT', 'No vehicles over 45 ft long.'),
    ('ban', '0224P', 1.2, 4.3, 'UT 224, Deer Valley', '65 FT', 'No vehicles over 65 ft long, up to Sandridge Road.'),
    ('ban', '0261P', 6.5, 10.5, 'UT 261, Moki Dugway', '10,000 LB', 'No oversize or overweight loads. The sign says not recommended for trucks over 10,000 lb. Steep gravel switchbacks.'),
    ('warn', '0014P', 0, 41, 'UT 14, Cedar City to US 89', 'NO SEMIS', 'The sign says not recommended for semis.'),
    ('warn', '0092P', 12.7, 27.3, 'UT 92, Alpine Loop', '30 FT', 'Narrow switchbacks. The sign says not recommended for vehicles over 30 ft.'),
    ('warn', '0143P', 3.6, 14.3, 'UT 143, Parowan to Brian Head', '13% GRADE', '13% grade. The signs say not recommended for trailers.'),
    ('warn', '0153P', 21.1, 40.5, 'UT 153, east of Elk Meadows', 'NO TRAILERS', 'The sign says not recommended for trailers.'),
    ('pilot', '0190P', 0, 19.8, 'UT 190, Big Cottonwood Canyon', '65 FT', 'Over 65 ft long or 9 ft wide: 1 pilot car. Over 80 ft long or 10 ft wide: 2 pilot cars.'),
    ('pilot', '0210P', 0, 13.5, 'UT 210, Little Cottonwood Canyon', '65 FT',
     'Over 65 ft long or 9 ft wide: 1 pilot car, and the sign says you need a permit. Over 80 ft long or 10 ft wide: 2 pilot cars.'),
    ('pilot', '0031P', 0, 8.5, 'UT 31, Fairview Canyon', '75 FT', 'Over 75 ft long or 10 ft wide: 1 pilot car.'),
]
# Salt Lake City's list, streets that aren't state highways: (name in UGRC's roads, west, south, east, north)
W3, W4, W7, W9, RED = -111.9000, -111.9030, -111.9108, -111.9172, -111.9395
STATE_ST, E7, E13 = -111.8880, -111.8712, -111.8545
NT, N6, N10 = 40.7715, 40.7832, 40.7920
CITY = [
    ('200 S', RED, 40.7640, W3, 40.7660), ('400 W', W4 - .001, NT, W4 + .001, N10), ('600 N', W9, N6 - .0015, W3, N6 + .0015),
    ('700 E', E7 - .001, 40.7605, E7 + .001, 40.7695), ('700 W', W7 - .001, 40.7335, W7 + .001, 40.7500), ('900 S', W7, 40.7485, STATE_ST, 40.7515),
    ('900 W', W9 - .0015, NT, W9 + .0015, N10), ('900 W', W9 - .0015, 40.7253, W9 + .0015, 40.7337), ('1300 E', E13 - .001, 40.7585, E13 + .001, 40.7695),
    ('1300 S', W7, 40.7400, W3, 40.7425), ('2100 S', STATE_ST, 40.7235, -111.8200, 40.7270), ('PARLEYS WAY', -111.8350, 40.7100, -111.7950, 40.7270),
    ('MAIN ST', -111.8925, NT, -111.8900, 40.7755), ('NORTH TEMPLE', -112.0500, 40.7700, W3, 40.7730), ('STATE ST', STATE_ST - .001, 40.7253, STATE_ST + .001, 40.7500),
]


def get(url, params, tries=4):
    for attempt in range(tries):
        try:
            body = urllib.parse.urlencode(dict(params, f='json'))
            with urllib.request.urlopen(urllib.request.Request(url + '/query?' + body, headers=UA), timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, str(err)[:200]))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(url, where='1=1', fields='*', shapes='false', **more):
    offset = 0
    while True:
        data = get(url, dict({'where': where, 'outFields': fields, 'returnGeometry': shapes, 'outSR': 4326, 'orderByFields': 'OBJECTID',
                              'resultOffset': offset, 'resultRecordCount': 1000}, **more))
        got = data.get('features', [])
        for f in got:
            yield {k: (v.strip() if isinstance(v, str) else v) for k, v in f['attributes'].items()}, f.get('geometry') or {}
        if not got or not (data.get('exceededTransferLimit') or len(got) == 1000):
            return
        offset += len(got)


def point(lon, lat, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)},
            'geometry': {'type': 'Point', 'coordinates': [round(lon, 5), round(lat, 5)]}}


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def zion():
    paths = []
    for a, g in rows(ROADS, "FULLNAME = 'ZION PARK BLVD'", 'OBJECTID,FULLNAME,DOT_RTNAME', 'true', geometry='-112.9780,37.2080,-112.8740,37.2370',
                     geometryType='esriGeometryEnvelope', inSR=4326, spatialRel='esriSpatialRelIntersects'):
        paths += [[[round(x, 5), round(y, 5)] for x, y in p] for p in g.get('paths', []) if p[0][0] > -112.9745]
    return paths


def highways():
    miles = {}

    def tenths(route):
        if route not in miles:
            miles[route] = sorted({(a['Measure'], a['XCOORD'], a['YCOORD']) for a, g in rows(MILES, "RTwithDIR='%s'" % route, 'OBJECTID,Measure,XCOORD,YCOORD')})
        return miles[route]
    out = []
    for kind, route, start, end, name, badge, text in HIGHWAYS:
        line = tenths(route)
        if isinstance(end, str):     # up to the junction with another route
            first = tenths(end)[0][1:]
            end = min(line, key=lambda m: meters(m[1:], first))[0]
            print('   %s ends at its junction, mile %s' % (name, end))
        path = [[round(x, 5), round(y, 5)] for m, x, y in line if start - .01 <= m <= end + .01]
        if 'Zion' in name:      # the park's own road isn't in UDOT's mile points: take it from UGRC's roads
            out.append({'type': 'Feature', 'properties': {'k': kind, 'n': name, 'b': badge, 'd': text}, 'geometry': {'type': 'MultiLineString', 'coordinates': zion()}})
            continue
        print('   %s: %d points, miles %s to %s of %s' % (name, len(path), start, end, line[-1][0] if line else '-'))
        if len(path) > 5:
            out.append({'type': 'Feature', 'properties': {'k': kind, 'n': name, 'b': badge, 'd': text}, 'geometry': {'type': 'LineString', 'coordinates': path}})
    return out


def city():
    out = []
    for name, w, s, e, n in CITY:
        paths, other = [], set()
        for a, g in rows(ROADS, "FULLNAME LIKE '%%%s%%'" % name, 'OBJECTID,FULLNAME', 'true', geometry='%s,%s,%s,%s' % (w, s, e, n),
                         geometryType='esriGeometryEnvelope', inSR=4326, spatialRel='esriSpatialRelIntersects'):
            if not re.fullmatch(r'([NSEW] )?%s( [NSEW]| ST| WAY)?' % re.escape(name), a['FULLNAME']):     # ramps, other streets
                other.add(a['FULLNAME'])
                continue
            paths += [[[round(x, 5), round(y, 5)] for x, y in p] for p in g.get('paths', [])
                      if w <= p[len(p) // 2][0] <= e and s <= p[len(p) // 2][1] <= n or (len(p) == 2 and w <= (p[0][0] + p[1][0]) / 2 <= e and s <= (p[0][1] + p[1][1]) / 2 <= n)]
        print('   Salt Lake City %s: %d pieces, not used: %s' % (name, len(paths), sorted(other)))
        if paths:
            out.append({'type': 'Feature', 'properties': {'k': 'route', 'n': name.title()},
                        'geometry': {'type': 'MultiLineString', 'coordinates': paths}})
    return out


def road(route):
    n = int(route[:4])
    return ('I-%d' if n in (15, 70, 80, 84, 215) else 'US %d' if n in (6, 40, 50, 89, 91, 163, 189, 191, 491) else 'UT %d') % n if n < 1000 else ''


NOT_TRUCKS = re.compile(r'LEFT LANE|LEFT 2|NO VEHICLES$|TURNING|LIMITED TURN|NO TURN|RAMP|SPEED|PARKING|LEFT LANES', re.I)
MORE = ("UPPER(LEGEND) LIKE '%GVW%PROHIBITED%' OR UPPER(LEGEND) LIKE '%OVER 28000 GVW%' OR UPPER(LEGEND) LIKE '%RESTRICTED USE%'"
        " OR UPPER(LEGEND) LIKE '%TRUCK LIMITS%' OR UPPER(LEGEND) LIKE '%NO SEMI%TRUCKS%'")
FIELDS = 'OBJECTID,ROUTE,UDOT_BMP,UTPOSITION,MUTCD,LEGEND,BEG_LAT,BEG_LONG'


def signs():
    out = []
    for a, g in rows(SIGNS, "MUTCD LIKE 'R5-2%' OR MUTCD LIKE 'R5-4%' OR MUTCD LIKE 'R12-%' OR " + MORE, FIELDS):
        text = re.sub(r'\s+', ' ', a['LEGEND'] or '').strip()
        if NOT_TRUCKS.search(text) or (a['MUTCD'] or '').startswith('W12') or 'ACCESS' in text and 'BUSINESS' in text:
            continue
        code = (a['MUTCD'] or '').upper()
        if re.search('[NP]X', a['ROUTE'][4:]):      # inside a port of entry
            continue
        text = '' if re.fullmatch(r'0|GRAPHIC.*|NO TRUCKS|PROHIBITED', text) else text.replace('(NO TRUCKS)', 'NO TRUCKS').replace('(SYMBOL)', '').replace('(unreadable)', '')
        text = re.sub(r'\bG\.V\.W\.|\bG\.V\.W\b', 'GVW', re.sub(r'\s+', ' ', text).strip())
        kind, tons = ('weight' if code.startswith('R12') else 'no'), None
        m = re.search(r'(\d+)T (\d+)T (\d+)T', text)
        if m:
            text, tons = 'straight truck %s tons, semi %s tons, truck and trailer %s tons' % m.groups(), int(m[1])
        elif code.startswith('R12') and re.fullmatch(r'\d+', text):
            n = int(text)
            text = 'weight limit %s' % ('%d tons' % n if n < 100 else '{:,} lb'.format(n))
        elif re.search(r'(\d+) TONS', text):
            tons = int(re.search(r'(\d+) TONS', text)[1])
        out.append(point(a['BEG_LONG'], a['BEG_LAT'], {'k': 'sign', 'kind': kind, 'text': text, 'tons': tons, 'n': road(a['ROUTE'])}))
    seen, keep = [], []
    for f in sorted(out, key=lambda f: not f['properties'].get('text')):     # the same sign on both sides of the road
        here = (f['geometry']['coordinates'], f['properties']['kind'], f['properties'].get('text'))
        if not any(meters(here[0], o[0]) < 60 and here[1] == o[1] and here[2] in (o[2], None) for o in seen):
            seen.append(here)
            keep.append(f)
    return keep


def height(text):
    """'14FT-3IN', '14 ft 11 in', '14 10', '14IN-9FT', '14' -> inches"""
    n = [int(x) for x in re.findall(r'\d+', text or '')]
    if 'AHEAD' in (text or '') or not n or not 8 <= n[0] <= 20 or (len(n) > 1 and n[1] > 11):
        return None
    return n[0] * 12 + (n[1] if len(n) > 1 else 0), len(n) > 1


# Not for trucks: paths, parking garages, water, animals. Kept: farm and access roads, streets, railroads over streets
SKIP = re.compile(r'\bPED|TRAIL|PARKING|GARAGE|WALKING|SUP\b|WILDLIFE|DEER CROSS|CANAL|OVER CLEAR CREEK|DEEP CREEK|DEER CREEK|(PROVO|PRICE) RIVER|DRAIN|DITCH|'
                  r'MULTI-USE|LODGE|PARKWAY BRIDGE|HEBER RR|HIGHLAND DR|CENTER STREET BRIDGE', re.I)


def nice(s):
    s = re.sub(r'\s+', ' ', s or '').strip(' .,')
    s = re.sub(r'\b(I|US|SR)[- ](\d+)[A-Z]*\s*\(SR-\2\)', r'\1-\2', re.sub(r'\s+\(', ' (', s))
    s = s.replace('Sr-', 'SR-').replace(',west', ', west').replace(', so.of', ', south of')
    s = re.sub(r'\bSR-?(6|40|50|89|91|163|189|191|491)\b', r'US \1', re.sub(r'\b(SR-?|SR )(\d+)', r'SR-\2', s))
    return re.sub(r'\bUS-', 'US ', re.sub(r'\bSR-(\d+)', r'UT \1', s))


def low_road_name(s):
    s = re.sub(r'^County R(oa)?d\b.*', 'a county road', nice(s), flags=re.I)
    return {'Private Access Rd': 'a private access road', 'Frontage Rd': 'the frontage road', 'Bureau of Land Management 191': 'BLM road 191',
            'UT 140, 14600 South Street': 'UT 140 (14600 South)'}.get(s, s)


def carried(s):
    """'I-15 (SR-15) NBL' -> 'I-15 northbound', 'UNION PACIFIC RR' -> 'Union Pacific railroad'"""
    s = re.sub(r'\s+', ' ', (s or '').replace('&amp', '')).strip()
    n = road('%04d' % int(route_in(s) or 9999))
    if n and not re.search('RAMP|RP\\.|BYPASS', s, re.I):
        sides = {x for x in ('NB', 'SB', 'EB', 'WB') if x in s}
        return n + {'NB': ' northbound', 'SB': ' southbound', 'EB': ' eastbound', 'WB': ' westbound'}[sides.pop()] if len(sides) == 1 else n
    if re.search(r'RAMP|RP\.', s, re.I):
        return 'a ramp'
    s = re.sub(r"[A-Z]{3,}", lambda m: m[0].capitalize(), s.replace('UTA,LIGHT RAIL LN', 'Trax light rail'))
    return nice(re.sub(r'\bRR\b', 'railroad', s))


def route_in(s):
    m = re.search(r'\b(?:I|US|SR|UT)[- ]*(\d+)', s or '')
    return m[1] if m else ''


def low():
    fields = ('OBJECTID,STRUCTURE_NUMBER,STRUCT_NAME,ROADWAY_NAME,LOCATION,FACILITY,OWNER_NAME,MIN_VERT_CLEARANCE_OVER,MIN_VERT_CLEARANCE_UNDER,'
              'UNDER_ROADWAY_NAME,LATITUDE,LONGITUDE')
    bridges, out = [], []
    for a, g in rows(BRIDGES, "LATITUDE > 30 AND (OWNER_NAME IS NULL OR OWNER_NAME NOT LIKE 'NLIS%')", fields):
        a['at'] = [-abs(a['LONGITUDE']), a['LATITUDE']]
        bridges.append(a)
    print('bridges:', len(bridges))
    for a in bridges:
        name = a['STRUCT_NAME'] or a['LOCATION'] or ''
        over, under = a['MIN_VERT_CLEARANCE_OVER'] or 0, a['MIN_VERT_CLEARANCE_UNDER'] or 0
        for feet, deck in ((over, 1), (under, 0)):
            if not 7 < feet < SHOW / 12:
                continue
            if SKIP.search(' '.join((name, a['FACILITY'] or ''))) or (deck and SKIP.search(name)):
                print('   not a truck road: %.2f | %s | %s | under %s' % (feet, name, a['ROADWAY_NAME'], a['UNDER_ROADWAY_NAME']))
                continue
            if not deck and re.search('PARKING|GARAGE|GRAGE', a['UNDER_ROADWAY_NAME'] or '', re.I):
                continue
            tunnel = a['STRUCTURE_NUMBER'] in ('0V  55', '0V  56')      # Red Canyon: 13 ft 6 in on the signs at both ends
            if tunnel and not deck and a['STRUCTURE_NUMBER'] == '0V  55':
                continue
            top, below = route_in(a['FACILITY'] or a['ROADWAY_NAME']), low_road_name(a['UNDER_ROADWAY_NAME'])
            if not deck and top and route_in(below) == top:     # the list repeats the road on top
                below = ''
            if 'Flagstaff Skier' in name:
                below = 'UT 224'
            if tunnel:
                feet, deck, below = min(feet, 13.5), 1, 'UT 12'
            out.append(point(*a['at'], {'id': re.sub(r'\W+', '', a['STRUCTURE_NUMBER']) + ('d' if deck else ''), 'inches': math.floor(feet * 12 + 1e-6), 'feet': round(feet, 2),
                                        'over': nice(name), 'road': below if tunnel or not deck else low_road_name(a['ROADWAY_NAME']), 'deck': deck,
                                        'top': carried(a['FACILITY'] or a['ROADWAY_NAME']) if not deck else '', 'sign': 162 if tunnel else None, 'list': 1 if tunnel else None,
                                        'part': 12 if a['STRUCTURE_NUMBER'] == '0C 779' else None,     # Draper: the owner saw the sign (Dec 2026); UDOT's list reads only '12'
                                        'note': 'UDOT: over 13 ft high, use the bypass road at mile 4.6. Call 435-893-4799 first.' if tunnel else ''}))
    groups = []
    for a, g in rows(SIGNS, "MUTCD LIKE 'W12-2%'", FIELDS):
        h = height(re.sub(r'\s+', ' ', a['LEGEND'] or ''))
        if not h or not h[1] or h[0] >= SHOW:
            continue
        s = {'at': [a['BEG_LONG'], a['BEG_LAT']], 'in': h[0], 'full': h[1], 'over': (a['MUTCD'] or '').upper() == 'W12-2A' or a['UTPOSITION'] in ('OVERHEAD', 'OTHER'), 'n': road(a['ROUTE']), 'r': a['ROUTE'], 'm': a['UDOT_BMP']}
        home = next((q for q in groups if any(meters(s['at'], o['at']) < 900 and o['n'] == s['n'] for o in q)), None)
        home.append(s) if home else groups.append([s])
    for q in groups:
        best = [s for s in q if s['over']] or q
        inches = min(s['in'] for s in best)
        at = [sum(s['at'][i] for s in best) / len(best) for i in (0, 1)]
        hit = min((f for f in out), key=lambda f: meters(f['geometry']['coordinates'], at), default=None)
        far = meters(hit['geometry']['coordinates'], at) if hit else 9e9
        near = min(bridges, key=lambda b: meters(b['at'], at))
        print('   sign %s %d in x%d (overhead %d) at %.5f,%.5f; listed low bridge %d m %s; nearest bridge %d m %s under %s' % (
            q[0]['n'], inches, len(q), sum(1 for s in q if s['over']), at[1], at[0], far, hit['properties'] if far < 400 else '',
            meters(near['at'], at), near['STRUCT_NAME'], near['MIN_VERT_CLEARANCE_UNDER']))
        hung = any(s['over'] for s in q)
        if 'Red Canyon' in (hit['properties'].get('over') or '') and far < 900:
            continue
        # The sign hangs on the bridge: when the bridge carries the sign's own road, the low road is the one under it
        d = meters(near['at'], at)
        spot = near if d < 250 else {}
        own = route_in(spot.get('FACILITY')) == route_in(q[0]['n']) and (spot.get('MIN_VERT_CLEARANCE_UNDER') or 99) < 90
        below = low_road_name(spot.get('UNDER_ROADWAY_NAME'))
        low_road = q[0]['n'] if not own else '' if route_in(below) == route_in(q[0]['n']) else below
        if far < (250 if hung else 900):
            h = hit['properties']
            h.update(sign=inches, inches=min(inches, h['inches']))
            if not own and not h.get('road'):
                h['road'] = q[0]['n']
        elif hung and d < 60 and 90 > (near['MIN_VERT_CLEARANCE_UNDER'] or 99) > inches / 12 + 1:
            print('      left out: measured more than a foot higher than the sign')
        elif hung and d < 60:
            deck = 1 if (near['MIN_VERT_CLEARANCE_UNDER'] or 99) > 90 else 0
            out.append(point(*near['at'], {'id': 's%s-%s' % (q[0]['r'], q[0]['m']), 'inches': inches, 'sign': inches, 'road': low_road, 'over': nice(near['STRUCT_NAME']),
                                           'top': '' if deck else carried(near['FACILITY']), 'deck': deck, 'feet': None if deck else near['MIN_VERT_CLEARANCE_UNDER']}))
        elif hung and spot.get('MIN_VERT_CLEARANCE_UNDER', 0) > 90:     # signs on the way to a truss or arch bridge
            out.append(point(*near['at'], {'id': 's%s-%s' % (q[0]['r'], q[0]['m']), 'inches': inches, 'sign': inches, 'road': q[0]['n'], 'over': nice(near['STRUCT_NAME']), 'deck': 1}))
        else:
            print('      left out: no low bridge at this sign')
    return out


def save(path, feats):
    feats.sort(key=lambda f: json.dumps([f['properties'], f['geometry']['coordinates'][:1]], sort_keys=True))
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in feats) + '\n]}\n')
    print('wrote %s: %d' % (path, len(feats)))


def main():
    truck = highways() + city() + signs()
    clear = low()
    counts = collections.Counter(f['properties']['k'] for f in truck)
    counts['clear'] = len(clear)
    print(dict(counts))
    short = {k: counts[k] for k in MIN if counts[k] < MIN[k]}
    if short:
        raise SystemExit('Too few, keeping the saved files: %s' % short)
    save('data/ut-truck.geojson', truck)
    save('data/ut-clearances.geojson', clear)


if __name__ == '__main__':
    main()
