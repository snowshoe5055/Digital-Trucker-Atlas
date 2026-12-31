"""Wisconsin: 65 ft length limits, posted bridges, low clearances, spring weight limits, Madison truck routes, rest areas, scales.

Sources
  data/raw/wi-65ft.geojson  65-foot restricted routes (Wis. Admin. Code Trans 276.065), built by hand; see the note in that file
  WisDOT map server, agohub: WEIGHT_RESTRICTED_BRIDGES ("Weight Limit Posted for All Vehicles"; the emergency vehicle ones are left out),
      SAFETY_REST_AREAS, SAFETY_WEIGHT_ENFORCEMENT_FACILITIES, STRUCTURES_INVENTORY (names for the bridges on the height lists)
  WisDOT PDFs: height-clearance.pdf (state highways, under 16 ft 3 in, feet and hundredths), bridges-ht.pdf (under the legal 13 ft 6 in)
  WisDOT WeightRestrictionsData/1  roads posted in spring: 6 tons an axle, 10 tons a tandem, 24 tons gross
  City of Madison truck routes: TruckRoute 1 city street, 2 county highway, 3 state or US highway

Writes data/wi-truck.geojson: lines k=len65 | spring | route; points k=bridge (as in Iowa: n, x, s P|K, one = tons for every truck)
Writes data/wi-clearances.geojson: points id, inches, road, over, deck, w (weight limit on the same bridge), z (inside the I-94 rebuild), local (city street: 1 Milwaukee area, 2 Kenosha), nosign (no sign seen in Street View), city (Kenosha's own measurement), sgn (the sign there)
Writes data/official-stops/WI-rest.geojson and WI-weigh.geojson
"""
import collections
import json
import math
import re
import subprocess
import tempfile
import time
import urllib.parse
import urllib.request

HUB = 'https://dotmaps.wi.gov/arcgis/rest/services/agohub/%s/MapServer/0'
SPRING = 'https://services5.arcgis.com/0pgGLzT0Nh7FVjon/arcgis/rest/services/WeightRestrictionsData/FeatureServer/1'
MADISON = 'https://maps.cityofmadison.com/arcgis/rest/services/Public/OPEN_DATA_TE/MapServer/27'
PDF = 'https://wisconsindot.gov/Documents/dmv/shared/%s.pdf'
MIN = {'len65': 90, 'bridge': 350, 'spring': 12, 'route': 5, 'clear': 60, 'rest': 24, 'weigh': 11}    # fewer = broken download
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
SHOW = 180      # inches: 15 ft
# Heights read off the sign itself (inches), from the owner's Street View pictures of March 2025:
# Marquette Ave, South Milwaukee 12 FT; Kinnickinnic Ave at Stewart St, Milwaukee 12'-9"
# Read by the owner, December 2026: the two Kinnickinnic Ave railroad bridges by 43.0094 12'-10", Milwaukee St 13'-3"
SIGNS = {'B400942': 144, 'B400946': 153, 'B400949': 154, 'B400948': 154, 'B400950': 159}
# Milwaukee area city streets, which are not on WisDOT's lists: the height signs volunteers mapped in OpenStreetMap, December 2026 (inches, spot, street).
# E National Avenue's sign was also read in Street View (picture from 2014).
LOCAL = [
    (138, -88.05264, 43.08939, 'N Menomonee River Parkway'),
    (138, -88.02774, 43.05538, 'N Swan Boulevard'),
    (144, -87.90857, 43.02014, 'E Washington Street'),
    (144, -87.86401, 42.92342, 'Oak Creek Parkway'),
    (145, -87.90995, 43.02733, 'E Florida Street'),
    (146, -87.97873, 43.03112, 'N General Mitchell Boulevard'),
    (148, -87.91149, 43.02939, 'W Pittsburgh Avenue'),
    (148, -87.90838, 43.02322, 'E National Avenue'),
    (153, -87.91124, 43.02836, 'W Oregon Street'),
    (153, -87.90350, 43.05364, 'N Water Street'),
    (153, -87.85602, 42.87727, 'E American Avenue'),
    (156, -88.04953, 43.06743, 'W Center Street'),
    (156, -87.95324, 43.08113, 'W Townsend Street'),
    (161, -87.90873, 43.01703, 'E Greenfield Avenue'),
    (162, -87.99279, 43.00880, 'W Becher Place'),
    (162, -87.96772, 43.00034, 'S 43rd Street'),
    (162, -87.91899, 42.99271, 'S 6th Street'),
    (165, -87.95290, 43.10579, 'N 32nd Street'),
    (166, -87.95461, 43.10465, 'W Hampton Avenue'),
    (167, -88.06745, 43.01015, 'S 124th Street'),
    (167, -87.91261, 43.02790, 'S 2nd Street'),
    (168, -87.98325, 43.04364, 'W State Street'),
    (168, -87.89939, 42.98303, 'S Pine Avenue'),
    (170, -88.03827, 42.99878, 'W National Avenue'),
    (170, -87.95291, 43.07521, 'W Burleigh Street'),
    (170, -87.91293, 43.13252, 'N Port Washington Road'),
    (171, -87.91366, 43.13231, 'N Jean Nicolet Road'),
    (172, -88.04960, 43.05956, 'W North Avenue'),
]
NO_SIGN = {'S 43rd Street'}       # the owner looked in Street View, December 2026, and saw no height sign
# Kenosha: the railroad bridges over city streets: sign, city's own measurement, spot, street. Every sign was mapped in OpenStreetMap and read again
# in Street View, December 2026. The measurements (July 2017, approximate because trucks have hit the bridges) are from the city's
# "Heavy Vehicle Routes & Viaduct Locations" map of 08.23.2017, which also has the truck routes (data/raw/wi-kenosha.geojson, matched to OpenStreetMap's streets).
KENOSHA = [
    (149, 147, -87.82582, 42.59893, 'Washington Road'),
    (152, 149, -87.82606, 42.58079, '60th Street'),
    (153, 150, -87.82587, 42.59707, '43rd Street'),
    (154, 149, -87.82603, 42.59083, '50th Street'),
    (158, 158, -87.82612, 42.58321, '57th Street'),
    (162, 159, -87.82628, 42.58413, '56th Street'),
    (164, 164, -87.82376, 42.56583, '75th Street'),
    (164, 162, -87.82581, 42.57540, '65th Street'),
    (166, 162, -87.82534, 42.57149, '68th Street'),
]
# The same map's measurements on state highways, with the sign read in Street View where we saw one: WIS 50, WIS 32, WIS 158
KENOSHA_STATE = {'P300708-50': (160, 162), 'B300442-32': (162, 163), 'B300664-158': (170, None)}
# I-94 is being rebuilt between 16th and 70th Street in Milwaukee, Stadium Interchange included, until about 2033 (94eastwest.wisconsindot.gov)
REBUILD = (-87.9995, 43.0290, -87.9330, 43.0352)
# On the height list but not on the structure list, and the row's columns run together: (road on top, road below)
NAMES = {'B400360': ('CTH EE-W HAMPTON AVE', 'IH 41 NB/USH 45 NB'), 'B050149': ('STH 172', 'STH 57-RIVERSIDE DR')}


def fetch(url, tries=6):
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as response:
                return response.read()
        except Exception as err:       # WisDOT's servers drop the line now and then
            print('  try %d failed: %s' % (attempt + 1, str(err)[:150]))
            time.sleep(25)
    raise RuntimeError('no answer from ' + url)


def rows(layer, where='1=1', shapes='false'):
    offset = 0
    while True:
        data = json.loads(fetch(layer + '/query?' + urllib.parse.urlencode({
            'where': where, 'outFields': '*', 'returnGeometry': shapes, 'outSR': 4326, 'orderByFields': 'OBJECTID', 'f': 'json',
            'resultOffset': offset, 'resultRecordCount': 2000})))
        if 'error' in data:
            raise RuntimeError(data['error'])
        got = data.get('features', [])
        for f in got:
            yield {k: (v.strip() if isinstance(v, str) else v) for k, v in f['attributes'].items()}, f.get('geometry') or {}
        if not got or not (data.get('exceededTransferLimit') or len(got) == 2000):
            return
        offset += len(got)


def point(lon, lat, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)},
            'geometry': {'type': 'Point', 'coordinates': [round(lon, 5), round(lat, 5)]}}


def line(paths, props):
    return {'type': 'Feature', 'properties': props, 'geometry': {'type': 'MultiLineString', 'coordinates': [
        [[round(x, 5), round(y, 5)] for x, y in p] for p in paths if len(p) > 1]}}


KEEP = {'NB', 'SB', 'EB', 'WB', 'US', 'WIS', 'RR', 'DNR', 'UP', 'II', 'III'}


def neat(s, county=''):
    """'CTH M/MAIN ST' -> 'County M / Main St', 'USH 53 SB' -> 'US 53 southbound', 'CMSTPP RR' -> 'railroad'"""
    s = re.sub(r'\s+', ' ', (s or '').replace('|', '/')).strip(' .,')
    if re.fullmatch(r'[A-Z]{1,3}', s):       # a bare letter is a county highway
        return 'County ' + s
    s = re.sub(r'\bIH?[- ]?(\d+)', r'I-\1', s)
    s = re.sub(r'\bUSH[- ]?(\d+)', r'US \1', s)
    s = re.sub(r'\bSTH[- ]?(\d+)', r'WIS \1', s)
    s = re.sub(r'\bCTH[- ]?([A-Z]{1,3})\b', r'County \1', s)
    s = re.sub(r'\b(CNW|CMSTPP|WCL?|SOO|UP|W&S|WSOR|UNION PACIFIC|WIS(CONSIN)? CENTRAL|SOO LINE|BNSF|CP) ?(RR|RAILROAD|LINE)?$', 'railroad', s) if not re.search(r'\d', s) else s
    s = re.sub(r"[A-Za-z']+", lambda m: m[0] if m[0] in KEEP or m[0] == 'I' or re.search(r'County $', s[:m.start()]) else m[0].capitalize(), s)
    s = re.sub(r'(\d)(St|Nd|Rd|Th)\b', lambda m: m[1] + m[2].lower(), s)
    for a, b in ((' NB', ' northbound'), (' SB', ' southbound'), (' EB', ' eastbound'), (' WB', ' westbound')):
        s = re.sub(a + r'\b', b, s)
    s = re.sub(r'[- ]+(N-S|E-W) Freeway( X)?|[- ]+Stadium (Freewa?y?|In\w+)', '', s).replace('Cmstp&P RR', 'Railroad').replace('Hast', 'Hank Aaron State Trail')
    s = re.sub(r'^((?:I-|US |WIS )[\d/ ]*\d) ?- ?([NSEW] |)(?=[A-Z0-9])(?!(?:I-|US |WIS ))(.+)$', r'\1 (\2\3)', s)
    return re.sub(r'\bWis (?=\d)', 'WIS ', re.sub(r' ?/ ?(?!\d)|(?<=[a-z]) ?/ ?', ' / ', s))


def bridges():
    out, limits = [], {}
    for a, g in rows(HUB % 'WEIGHT_RESTRICTED_BRIDGES', "BRIDGECATEGORY='Weight Limit Posted for All Vehicles'"):
        posting = a['CURRENTLOADPOSTING'] or ''
        tons = [int(n) for n in re.findall(r'\d+', posting)]
        shut = 'CLOSED' in posting
        p = {'k': 'bridge', 'n': neat(a['SERVICEFEATUREON']), 'x': neat(a['SERVICEFEATUREUNDER']), 's': 'K' if shut else 'P', 'id': a['STRUCTUREID'],
             'c': (a['COUNTYNAME'] or '').title(), 'l': 1 if 'ONE LANE' in posting else 0}
        if len(tons) == 3:
            p.update(one=tons[0], semi=tons[1], trl=tons[2])
        elif tons:
            p['all'] = tons[0]
        else:
            if not shut:
                print('   no tons: %s %s' % (a['STRUCTUREID'], posting))
        limits[a['STRUCTUREID']] = 'closed' if shut else posting.split(' LOAD')[0].split(' NRBR')[0].lower().replace(' ton', ' tons')
        out.append(point(float(a['LONGITUDE']), float(a['LATITUDE']), p))
    return out, limits


def pdf_text(name):
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(fetch(PDF % name))
        f.flush()
        return subprocess.run(['pdftotext', '-layout', f.name, '-'], capture_output=True, text=True, check=True).stdout


def heights(limits):
    names = {}
    for a, g in rows(HUB % 'STRUCTURES_INVENTORY', "STRUCTURETYPECODE IS NOT NULL"):
        names[a['STRUCTUREID']] = (a['SERVICEFEATUREON'] or '', a['SERVICEFEATUREUNDER'] or '')
    print('structures:', len(names))
    spots, dates = {}, []
    for name in ('height-clearance', 'bridges-ht'):
        text = pdf_text(name)
        dates += re.findall(r'\d+/\d+/20\d\d', text)[:1]
        for row in text.splitlines():
            m = re.match(r'\s*0*(\d+)\s+(?:.*?)([BP]\d{6}(?:\d{4})?)\s+([\d.]+)N\s+([\d.]+)W\s+(.*)', row)
            if not m:
                continue
            feet = [float(x) for x in re.findall(r'(?<![\d.])(\d{1,2}\.\d{0,2})(?![\dM])', re.split(r'\s{2,}', m[5], maxsplit=2)[-1]) if 8 <= float(x) < 40]
            tail = re.search(r'((?:\s+\d{1,2}\.\d{0,2}){1,2})\s*$', row)
            feet = [float(x) for x in tail[1].split()] if tail else feet
            if not feet or min(feet) * 12 >= SHOW:
                continue
            key = (m[2], m[1])
            if key in spots and spots[key]['feet'] <= min(feet):
                continue
            on, under = NAMES.get(m[2]) or names.get(m[2]) or names.get(m[2][:7]) or ('', '')
            if not on and not under:      # not on the structure list: read the names off the row
                cells = re.split(r'\s{2,}', m[5].strip())
                on, under = (cells + ['', '', ''])[1:3]
                on, under = (on, re.sub(r'(?<=[A-Z ])\s*\d+\.\dM .*', '', under)) if '-' in cells[0] else ('', '')
            spots[key] = {'feet': min(feet), 'on': on, 'under': under, 'route': m[1], 'at': (-float(m[4]), float(m[3])), 'row': re.sub(r'\s{2,}', '  ', row.strip())}
    print('height lists dated', dates)
    out = []
    for (bid, route), s in sorted(spots.items()):
        n = r'\b(IH?|USH?|STH)[- /]*(\d+[-/])*0*%s\b' % route
        if not s['on'] and not s['under']:
            print('   no name on the state list: ' + s['row'])
        deck = 1 if re.search(n, s['on']) and not re.search(n, s['under']) else 0
        sort = 'I-' if route in ('39', '41', '43', '90', '94', '535', '794', '894') else 'US ' if route in ('2', '8', '10', '12', '14', '18', '45', '51', '53', '61', '63', '141', '151') else 'WIS '
        under = neat(s['under'])
        road = neat(s['on']) if deck else under if re.search(r'\d', under) else sort + route + (' (%s)' % under if under else '')
        out.append(point(*s['at'], {'id': '%s-%s' % (bid, route), 'inches': min(math.floor(s['feet'] * 12 + 1e-6), SIGNS.get(bid, 999)), 'feet': s['feet'], 'sign': SIGNS.get(bid), 'road': road,
                                    'over': under if deck else neat(s['on']), 'deck': deck, 'w': limits.get(bid) if deck else '', 'date': dates[0] if dates else ''}))
    return out


def streets(spots):
    """Mark the spots inside the I-94 work (z), and add the city streets (local)."""
    west, south, east, north = REBUILD
    for f in spots:
        x, y = f['geometry']['coordinates']
        if west < x < east and south < y < north:
            f['properties']['z'] = 1
        if f['properties']['id'] in KENOSHA_STATE:
            city, sign = KENOSHA_STATE[f['properties']['id']]
            f['properties'].update({'inches': min(city, f['properties']['inches']), 'city': city}, **({'sgn': sign} if sign else {}))
    out = [point(x, y, {'id': 'mke%d' % (i + 1), 'inches': h, 'road': n, 'local': 1, **({'nosign': 1} if n in NO_SIGN else {})}) for i, (h, x, y, n) in enumerate(LOCAL)]
    return spots + out + [point(x, y, {'id': 'ken%d' % (i + 1), 'inches': min(h, c), 'road': n, 'local': 2, 'city': c, 'sgn': h}) for i, (h, c, x, y, n) in enumerate(KENOSHA)]


def lines():
    out = json.load(open('data/raw/wi-65ft.geojson'))['features'] + json.load(open('data/raw/wi-kenosha.geojson'))['features']
    for a, g in rows(SPRING, shapes='true'):
        if g.get('paths'):
            out.append(line(g['paths'], {'k': 'spring', 'n': 'WIS %s' % a['Highway'], 'd': '%s to %s' % (neat(a['From_']), neat(a['To_']))}))
    kinds = collections.defaultdict(list)
    for a, g in rows(MADISON, "TruckRoute IN ('1','2','3')", 'true'):
        kinds[a['TruckRoute']] += g.get('paths', [])
    for t, paths in kinds.items():
        paths = [p for p in paths if -89.62 < p[0][0] < -89.18 and 42.95 < p[0][1] < 43.23]
        for i in range(0, len(paths), 150):
            out.append(line(paths[i:i + 150], {'k': 'route', 't': t}))
    return out


def stops():
    rest, weigh = [], []
    for a, g in rows(HUB % 'SAFETY_REST_AREAS'):
        m = re.match(r'SAFETY REST AREA 0*(\d+) (.*)', a['PROPERTY_NAME'])
        num, name = m[1], re.sub(r' (EB|WB)$', '', m[2]).title().replace('Milston', 'Millston')
        lon, lat = a['LONGITUDE'], a['LATITUDE']
        if num in ('61', '62') and (lat > 44.908) == (num == '61'):     # the state's list has the two Menomonie lots swapped (aerial photo, Dec 2026)
            lon, lat = (-91.90675, 44.907) if num == '61' else (-91.90881, 44.90857)
        if (a['STATUS'] or 'Open') != 'Open':
            print('   rest area %s: %s' % (num, a['STATUS']))
        road = re.sub(r', Mile Marker', ', mile', a['HIGHWAY'])
        for short, full in (('NB', 'northbound'), ('SB', 'southbound'), ('EB', 'eastbound'), ('WB', 'westbound')):
            road = re.sub(r',? %s\b' % short, ' ' + full, road)
        road = road.replace(' eastbound/WB', ', both directions').replace(' eastbound/ westbound', ', both directions')
        rest.append(point(lon, lat, {'p': int(a['TRUCK_PARKING_SPACES'] or 0), 'k': 'rest', 'n': 'Rest Area %s, %s' % (num, name), 'd': road, 't': 1, 'src': 'WisDOT'}))
    for a, g in rows(HUB % 'SAFETY_WEIGHT_ENFORCEMENT_FACILITIES'):
        m = re.match(r'SWEF (\d+) (.*)', a['PROPERTY_NAME'])
        side = (a['SERVICE_DIRECTION'] or '').lower().replace('bi-directional', 'both directions')
        where = re.sub(r' at MP | MP ', ', mile ', re.sub(r' (NB|SB|EB|WB)\b', '', a['HIGHWAY'])).replace('US Hwy ', 'US ').replace('479 BADGER ROAD', 'US 61/151')
        print('   scale %s: %s' % (m[1], a['STATUS']))
        weigh.append(point(a['LONGITUDE'], a['LATITUDE'], {'p': int(a['TRUCK_PARKING_SPACES'] or 0), 'n': '%s weigh station (no. %s)' % (m[2].title(), m[1]),
                                                          'd': '%s, %s' % (where, side), 'src': 'WisDOT'}))
    return rest, weigh


def save(path, feats):
    feats.sort(key=lambda f: json.dumps([f['properties'], f['geometry']['coordinates'][:1]], sort_keys=True))
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in feats) + '\n]}\n')
    print('wrote %s: %d' % (path, len(feats)))


def main():
    limits, tons = bridges()
    truck = lines() + limits
    clear = streets(heights(tons))
    rest, weigh = stops()
    counts = collections.Counter(f['properties']['k'] for f in truck)
    counts.update({'clear': len(clear), 'rest': len(rest), 'weigh': len(weigh)})
    print(dict(counts))
    short = {k: counts[k] for k in MIN if counts[k] < MIN[k]}
    if short:
        raise SystemExit('Too few, keeping the saved files: %s' % short)
    save('data/wi-truck.geojson', truck)
    save('data/wi-clearances.geojson', clear)
    save('data/official-stops/WI-rest.geojson', rest)
    save('data/official-stops/WI-weigh.geojson', weigh)


if __name__ == '__main__':
    main()
