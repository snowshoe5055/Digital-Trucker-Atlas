"""Washington, DC: truck routes, posted heights and bridge weight limits from DDOT's open map server (CC BY 4.0).

Writes data/dc-routes.geojson    k route  = street on DDOT's truck route network (n name)
                                 k weight = bridge with a posted weight (n name, t tons, x extra words)
       data/dc-clearances.geojson         posted heights of 14 ft or less: road below, over what is above, inches = lowest
                                          posted height, posted = DDOT's words, meas = measured feet
DC's no-truck streets are written by scripts/fetch_pa_dc.py. Tunnels are in data/tunnel-limits.json, so the 3rd Street
Tunnel's crossings are left out here. DDOT's height field is REC_POSTING; checked Dec 29, 2026 against OpenStreetMap's
sign heights (nearly all the same) and DDOT's June 2026 truck map.
Run offline: python scripts/fetch_dc.py FOLDER (with through, p3, p4, br0 and br2 .geojson in it).
"""
import html
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

SERVER = 'https://maps2.dcgis.dc.gov/dcgis/rest/services/'
LAYERS = {'through': 'DCGIS_DATA/Transportation_Rail_Bus_WebMercator/MapServer/104',   # Truck and Bus Through Route
          'p3': 'DDOT/Parking/MapServer/3', 'p4': 'DDOT/Parking/MapServer/4',           # older copies, for the street names
          'br0': 'DDOT/Bridges/MapServer/0',                                            # roads under bridges, with the posted height
          'br2': 'DDOT/Bridges/MapServer/2'}                                            # the bridges, with the posted weight
TALLEST = 14 * 12
# The 3rd Street Tunnel (tunnel signs show it), footpaths under C Street and Independence Avenue
SKIP = {'1138', '1139', '1141-RAMP-B', '1142', '1143-1', '1102-1', '0041-1', '0041-2'}
# Lower number on DDOT's June 2026 truck map than in its bridge list: show the lower one
MAP_LOWER = {'1102': (153, "DDOT's 2026 truck map shows 12' 9\" here.")}
# The road below, where the bridge's name doesn't say it well (OpenStreetMap and DDOT names)
ROADS = {
    '0007': 'K St / Water St NW', '0010': 'Virginia Ave NW', '0011': 'South Capitol St', '0026-1': 'Beach Dr NW', '0026-2': 'Klingle Rd NW',
    '0032': 'K St / Water St NW', '0032-3': 'a ramp at K St and Rock Creek Pkwy NW', '0034': 'Rock Creek Pkwy NW', '0036-P': 'Rock Creek Pkwy NW',
    '0040': 'East Capitol St', '0042': 'North Capitol St', '0044': 'South Capitol St', '0046': 'Park Pl NW', '0050': 'North Capitol St',
    '0054': 'Anacostia Dr SE', '0054#2': 'M St SE', '0538-RR': 'Galloway St NE', '0067': 'DC 295 (Kenilworth Ave)', '0068': 'DC 295 (Kenilworth Ave)', '0074': 'Suitland Pkwy SE',
    '0075': 'Suitland Pkwy SE', '0101-Q-ST': 'Connecticut Ave NW', '0102-22NDST': 'K St NW', '0102-24THST': 'K St NW',
    '0104': 'a ramp at Kenilworth Ave and Benning Rd NE', '0104-1': 'a ramp at Kenilworth Ave and Benning Rd NE', '0117': 'Rock Creek Pkwy NW',
    '0118': 'Rock Creek Pkwy NW', '0140': 'Arizona Ave NW', '0169-1': 'Ohio Dr SW', '0170-1': 'Ohio Dr SW', '0171-1': 'Maine Ave SW',
    '0171-3': 'Ohio Dr SW', '0172-1': '12th St Expressway', '0173-C-ST': '9th St Expressway', '0209': 'Military Rd NW',
    '0233': 'a park road by the Anacostia River', '0238': 'Joyce Rd NW', '0503-EB': 'Kenilworth Ave NE', '0504': 'East Capitol St',
    '0506': 'Kenilworth Ave NE', '0512': 'Ohio Dr SW', '0514A-RR': 'Maine Ave SW', '0514B-RR': 'Maine Ave SW', '0518-RR': '9th St Expressway',
    '0519-RR': '7th St SW', '0520-RR': '6th St SW', '0521A-RR': '4th St SW', '0522B-RR': '3rd St SW', '0523-RR': '2nd St SW',
    '0525-RR': 'South Capitol St', '0528-RR': 'Washington Ave / South Capitol St SW', '0530-RR': 'K St NE', '0531-RR': 'L St NE',
    '0533-RR': 'Florida Ave NE', '0535-RR': 'New York Ave NE (US 50)', '0542-RR': 'Cedar St NW', '0554-RR': 'Nannie Helen Burroughs Ave NE',
    '0562-RR': 'Kansas Ave NE', '0563': '36th Pl NE', '0595A-RR': 'Eastern Ave NE', '0595B-RR': 'Eastern Ave NE',
    '0614-NPS': 'Ohio Dr NW', '0614-NPS#2': 'George Washington Memorial Pkwy', '0615-NPS': 'Ohio Dr / Rock Creek Pkwy', '0616-NPS': 'Beach Dr NW', '0636-NPS': 'Maine Ave SW',
    '0650': 'Rock Creek Pkwy NW', '1001-RAMP-4': 'Nicholson St SE', '1001-RAMP-6': 'Nicholson St SE', '1007': 'Good Hope Rd / Marion Barry Ave SE',
    '1015': 'South Capitol St', '1018-NB': 'Chesapeake St SW', '1018-SB': 'Chesapeake St SW', '1100': '4th St SW',
    '1102': 'an I-395 ramp by C St SW', '1102-RAMP-C': 'an I-395 ramp by C St SW', '1103': 'South Capitol St', '1103-RAMP-C': 'a parking lot road by South Capitol St',
    '1104': 'South Capitol St', '1109': 'Virginia Ave SE', '1110': '3rd St SE', '1110-1': '3rd St SE', '1111': '4th St SE',
    '1113': 'Ohio Dr SW', '1113#2': 'Maine Ave SW', '1113#3': 'Maine Ave SW', '1113#4': 'Maine Ave SW', '1114': 'D St SW', '1134': 'I-395', '1134-A': 'I-395 (express lanes)', '1135': 'I-395 (southbound)', '1142-RAMP-1': 'an I-395 ramp at the 3rd Street Tunnel',
    '1200-LITTLE-R': 'George Washington Memorial Pkwy', '1201': 'the Potomac Freeway / Rock Creek Pkwy', '1203': 'the Potomac Freeway / Rock Creek Pkwy',
    '1204': 'the Potomac Freeway / Rock Creek Pkwy', '1205': 'the Potomac Freeway / Rock Creek Pkwy', '1206': 'the Potomac Freeway / Rock Creek Pkwy',
    '1303-RAMP-1': 'Rock Creek Pkwy NW', '1303-RAMP-1#2': '29th St NW', '1401': '8th St SE', '1417': 'Anacostia Dr SE', '1425': 'Good Hope Rd / Marion Barry Ave SE',
    '3300-018': 'George Washington Memorial Pkwy'}
RAIL = {'0506', '0512', '1109', '1102', '1135'}      # railroads whose number doesn't end in RR
FOOT = {'0514B-RR', '0067', '0068', '0140'}
ABOVE = {'0650': 'a bridge', '0616-NPS': 'a bridge', '3300-018': 'a bridge', '0171-3': '14th Street SW', '0614-NPS': 'Arlington Memorial Bridge',
         '0615-NPS': 'the Watergate Plaza bridge', '0636-NPS': 'the Maine Avenue Bridge', '1103-RAMP-C': 'a ramp to I-695', '1303-RAMP-1': 'a ramp from I-66',
         '1201': 'a ramp to the Roosevelt Bridge', '1203': 'a ramp to the E Street Expressway', '0032-3': 'a ramp to the Whitehurst Freeway',
         '0104': 'a ramp', '0104-1': 'a ramp', '1142-RAMP-1': 'another ramp', '1102-RAMP-C': 'another ramp', '1015': 'a ramp from the Anacostia Freeway',
         '1001-RAMP-4': 'an Anacostia Freeway ramp', '1001-RAMP-6': 'an Anacostia Freeway ramp', '1114': "L'Enfant Plaza", '1200-LITTLE-R': 'the Theodore Roosevelt Bridge (I-66)',
         '1204': 'the Roosevelt Bridge', '1205': 'a Roosevelt Bridge ramp', '1206': 'a Roosevelt Bridge ramp', '1110-1': 'an I-695 ramp', '0044': 'Malcolm X Avenue'}


def get(name):
    if len(sys.argv) > 1:
        return json.load(open('%s/%s.geojson' % (sys.argv[1], name)))['features']
    out = []
    while True:
        url = SERVER + LAYERS[name] + '/query?' + urllib.parse.urlencode(
            {'where': '1=1', 'outFields': '*', 'outSR': 4326, 'f': 'geojson', 'resultOffset': len(out), 'resultRecordCount': 1000})
        for turn in range(4):
            try:
                req = urllib.request.Request(url, headers={'User-Agent': 'Digital Trucker Atlas'})
                page = json.load(urllib.request.urlopen(req, timeout=120))
                break
            except Exception:
                if turn == 3:
                    raise
                time.sleep(10)
        if 'features' not in page:
            raise RuntimeError('%s: %s' % (name, str(page)[:200]))
        out += page['features']
        if len(page['features']) < 1000:
            return out


def lines(g):
    if not g or not g.get('coordinates'):
        return []
    return [g['coordinates']] if g['type'] == 'LineString' else [c for c in g['coordinates'] if c]


def feet(a, b):
    return math.hypot((a[0] - b[0]) * 284000, (a[1] - b[1]) * 364000)


def middle(g):
    parts = lines(g)
    if not parts:
        return None
    c = max(parts, key=len)
    half = sum(feet(a, b) for a, b in zip(c, c[1:])) / 2
    for a, b in zip(c, c[1:]):
        d = feet(a, b)
        if d and half <= d:
            return [round(a[k] + half / d * (b[k] - a[k]), 5) for k in (0, 1)]
        half -= d
    return [round(c[0][0], 5), round(c[0][1], 5)]


def tidy(name):
    name = re.sub(r'\s+', ' ', html.unescape(name or '')).strip()
    return '' if name in ('-1', 'None') else name


def inches(words):
    found = [int(a) * 12 + int(b) for a, b in re.findall(r"(\d{1,2})\s*['’]?\s*-\s*(\d{1,2})", words)]
    return min(found) if found else None


def streets():
    names = {}
    for layer in ('p3', 'p4'):
        for f in get(layer):
            p = f['properties']
            words = ' '.join(str(x) for x in (p.get('REGISTEREDNAME'), p.get('STREETTYPE'), p.get('QUADRANT')) if x and x != 'None')
            names[str(p.get('STREETROUTEID'))] = re.sub(r'\b(\d+)(St|Nd|Rd|Th)\b', lambda m: m[1] + m[2].lower(), words.title()) \
                .replace(' Nw', ' NW').replace(' Ne', ' NE').replace(' Sw', ' SW').replace(' Se', ' SE').replace(' Bn', '').replace('Mcc', 'McC').replace('Macarthur', 'MacArthur') \
                .replace('Interstate ', 'I-').strip()
    return names


def routes():
    names, by_name = streets(), {}
    now = time.time() * 1000
    for f in get('through'):
        p = f['properties']
        if p.get('NAME') != 'Primary Route' or (p.get('TODATE') and p['TODATE'] < now):
            continue
        for c in lines(f['geometry']):
            c = [[round(x[0], 5), round(x[1], 5)] for x in c]
            by_name.setdefault(names.get(str(p.get('ROUTEID'))[1:], ''), []).append(c)
    if sum(map(len, by_name.values())) < 1200:
        raise RuntimeError('only %d truck route pieces; keeping the old files' % sum(map(len, by_name.values())))
    out = []
    for name in sorted(by_name):
        seen, parts = set(), []
        for c in by_name[name]:
            key = min(str(c), str(c[::-1]))
            if key not in seen:
                seen.add(key)
                parts.append(c)
        out.append({'type': 'Feature', 'properties': {'k': 'route', 'n': name}, 'geometry': {'type': 'MultiLineString', 'coordinates': parts}})
    return out


def weights():
    out = {}
    for f in get('br2'):
        p = f['properties']
        words, at = tidy(p.get('PW_LIMIT') or p.get('POSTED_WEIGHT_LIMIT') or ''), middle(f['geometry'])
        if not words or not at:
            continue
        q = {'k': 'weight', 'n': tidy(p.get('STRUCNAME')), 'id': p['BRKEY']}
        m = re.match(r'(\d+) Tons', words)
        e = re.search(r'Emergency Vehicles Single Axle (\d+) T, Tandem (\d+) T, Gross (\d+) T', words)
        if m:
            q['t'] = int(m[1])
        if e:
            q['t'] = q.get('t') or int(e[3])
            q['x'] = 'Emergency vehicles: %s T single axle, %s T tandem, %s T gross.' % e.groups()
            if not m:
                q['ev'] = 1          # the bridge list has this limit only for emergency vehicles
        if not q.get('t'):
            print('CHECK weight words:', p['BRKEY'], words)
            continue
        out.setdefault(p['BRKEY'], {'type': 'Feature', 'properties': q, 'geometry': {'type': 'Point', 'coordinates': at}})
    if len(out) < 3:
        raise RuntimeError('only %d posted bridges; keeping the old files' % len(out))
    return [out[k] for k in sorted(out)]


def heights():
    out = []
    for f in get('br0'):
        p = f['properties']
        words, at, key = tidy(p.get('REC_POSTING')), middle(f['geometry']), str(p.get('BRKEY'))
        low = inches(words)
        if not low or not at or key in SKIP:
            continue
        name = tidy(p.get('STRUCNAME'))
        q = {'id': key, 'inches': low, 'posted': re.sub(r'\s*\((Both|All) [Dd]irections\)+|\s*Note:.*', '', words).replace('’', "'").replace('”', '"')}
        q['posted'] = re.sub(r'"\(', '" (', q['posted']).replace('pending field verification', '(not checked in the field yet)')
        q['posted'] = re.sub(r"(-\d+)$", r'\1"', q['posted'])
        if key in MAP_LOWER and MAP_LOWER[key][0] < low:
            q['inches'], q['note'] = MAP_LOWER[key]
        if q['inches'] > TALLEST:
            continue
        # one dot for the two directions of a street
        mine = [o for o in out if o['properties']['id'].split('#')[0] == key]
        if any(feet(o['geometry']['coordinates'], at) < 200 for o in mine):
            continue
        q['id'] = key + ('#%d' % (len(mine) + 1) if mine else '')
        over, _, road = name.partition(' over ')
        q['road'] = ROADS.get(q['id']) or ROADS.get(key) or road or name
        q['over'] = (ABOVE[key] if key in ABOVE else 'a foot bridge' if key in FOOT else 'the railroad' if key in RAIL or key.endswith('-RR') else
                     over if road else 'Francis Case Bridge (I-395)' if key == '1113' else name)
        if key not in ROADS:
            print('NEW, name its road in ROADS:', key, name, at)
        if p.get('VClearance') and 5 < p['VClearance'] < 30:
            q['meas'] = math.floor(p['VClearance'] * 12 + 0.001)
        out.append({'type': 'Feature', 'properties': q, 'geometry': {'type': 'Point', 'coordinates': at}})
    if len(out) < 70:
        raise RuntimeError('only %d posted heights; keeping the old files' % len(out))
    return sorted(out, key=lambda f: f['properties']['id'])


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    road, tons, low = routes(), weights(), heights()
    write('data/dc-routes.geojson', road + tons)
    write('data/dc-clearances.geojson', low)
    print('DC: truck routes on %d streets, %d bridges with posted weights, %d posted heights of 14 ft or less' % (len(road), len(tons), len(low)))


if __name__ == '__main__':
    main()
