"""Idaho: trailer length routes, 129,000 lb permit routes, posted and closed bridges, low clearances, rest areas, ports of entry.

Idaho Transportation Department map server, https://gisp.itd.idaho.gov/server/rest/services
  GDWarehouse/PlanningFreightRail/MapServer/2  Extra Length Combination Routes. ITD's legend gives the trailer that is
      legal without a permit on each color: 53 ft on codes 1, 2, 6, 7, 8; 48 ft on codes 3 (white), 5 (blue), 10 (dark blue)
  GDWarehouse/PlanningFreightRail/MapServer/1  Designated Routes 129k: codes 1, 2, 5 and 6 may go up to 129,000 lb with a permit
      (3 is the Interstate, 4 is not designated)
  Operations/ITD_Bridge_PT/MapServer/0  every state and local bridge. StructureStatusCode P posted, K closed.
      IdahoTruck3 / 3S2 / 33 ActualFieldPosting = tons on the sign for a straight truck, a semi, a truck and trailer.
      AxleWgtLimitActualPosting = tons an axle. VertClearanceActualPosting = height sign, whole feet only.
      VerticalClearanceOverFeet = over the bridge's own deck, VerticalClearanceUnderFeet = the road under it (tenths).
  GDWarehouse/Assets/MapServer/4 ports of entry, /5 rest areas (truck spaces come from the federal truck parking survey)

Writes data/id-truck.geojson: lines k=len48 | k=heavy (n road); points k=bridge (n, x, s P|K, one, semi, trl, ax, id, h height note)
Writes data/id-clearances.geojson: points id, inches, road, over, deck, posted (whole feet), w (weight limit on the same bridge)
Writes data/official-stops/ID-rest.geojson and ID-weigh.geojson
"""
import collections
import json
import math
import re
import time
import urllib.parse
import urllib.request

ITD = 'https://gisp.itd.idaho.gov/server/rest/services/'
MIN = {'len48': 40, 'heavy': 100, 'bridge': 200, 'clear': 50, 'rest': 20, 'weigh': 12}    # fewer = broken download
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
SHOW = 180      # inches: 15 ft
# Heights read off the sign itself (inches), by bridge number. Atlas Road under I-90, Coeur d'Alene: 13 ft 10 in, owner's
# Street View picture from September 2024
SIGNS = {'16810': 166, '16805': 166}


def get(url, params, tries=4):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, str(err)[:200]))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(layer, where='1=1', fields='*', page=1000):
    offset = 0
    while True:
        data = get(ITD + layer + '/query', {'where': where, 'outFields': fields, 'outSR': 4326, 'orderByFields': 'OBJECTID', 'f': 'json',
                                            'resultOffset': offset, 'resultRecordCount': page})
        got = data.get('features', [])
        for f in got:
            yield {k: (v.strip() if isinstance(v, str) else v) for k, v in f['attributes'].items()}, f.get('geometry') or {}
        if not got or not (data.get('exceededTransferLimit') or len(got) == page):
            return
        offset += len(got)


def point(lon, lat, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)},
            'geometry': {'type': 'Point', 'coordinates': [round(lon, 5), round(lat, 5)]}}


def thin(path, tol=0.00004):
    """Drop points that sit on a straight line (about 4 m)"""
    keep, stack = {0, len(path) - 1}, [(0, len(path) - 1)]
    while stack:
        a, b = stack.pop()
        (x1, y1), (x2, y2) = path[a][:2], path[b][:2]
        far, at, length = 0, 0, math.hypot(x2 - x1, y2 - y1)
        for i in range(a + 1, b):
            x, y = path[i][:2]
            d = abs((x2 - x1) * (y1 - y) - (x1 - x) * (y2 - y1)) / length if length else math.hypot(x - x1, y - y1)
            if d > far:
                far, at = d, i
        if far > tol:
            keep.add(at)
            stack += [(a, at), (at, b)]
    return [[round(path[i][0], 5), round(path[i][1], 5)] for i in sorted(keep)]


def road(code, number):
    return {'IN': 'I-', 'US': 'US ', 'SH': 'ID '}[code] + str(number) if code in ('IN', 'US', 'SH') and number else ''


SMALL = {'Ic', 'Gs', 'Op', 'Up', 'Uprr', 'Bnsf', 'Sh', 'Us', 'Stc', 'Stp', 'Sma', 'Nb', 'Sb', 'Eb', 'Wb', 'Fs', 'Rr', 'Usfs', 'Blm'}


def neat(s):
    s = re.sub(r'\s+', ' ', s or '').strip(' ;')
    s = re.sub(r"[A-Za-z']+", lambda m: m[0].capitalize(), s)
    s = re.sub(r'(\d)(St|Nd|Rd|Th)\b', lambda m: m[1] + m[2].lower(), re.sub(r'\b([NSEW])\.(?=\d)', r'\1. ', s))
    s = re.sub(r'\b[A-Z][a-z]+\b', lambda m: m[0].upper() if m[0] in SMALL else m[0], s)
    return re.sub(r'\bSH (\d+)', r'ID \1', re.sub(r'\bI (\d+)', r'I-\1', s))


def named(s):
    """'STC 7787;PLYMOUTH' -> 'Plymouth'; 'I 15  SBL' -> 'I-15 southbound'"""
    parts = [p.strip() for p in (s or '').split(';') if p.strip()]
    good = [p for p in parts if not re.match(r'(STC|STP|SMA) ?\d+$', p)] or parts
    out = neat(' / '.join(good))
    out = re.sub(r'\b(STC|STP|SMA) ?\d+\s*\((.+)\)', r'\2', out)
    for a, b in (('Nbl & Sbl', ''), ('Ebl & Wbl', ''), ('Nbl', 'northbound'), ('Sbl', 'southbound'), ('Ebl', 'eastbound'), ('Wbl', 'westbound')):
        out = out.replace(a, b)
    return re.sub(r'\s+', ' ', out).strip()


WATER = re.compile(r'\b(RIVER|R|CR|CREEK|CANAL|DITCH|DRAIN|SLOUGH|LATERAL|LAKE|COULEE|GULCH|BR|WASTEWAY|UPRR|BNSF|RR|RAILROAD)\b', re.I)


def road_under(s):
    """'I 90 EB-WB;THIRD ST.GS' -> 'I-90', '15 WEST ROAD' -> '15 West Road'; '' when only water or rails are named"""
    parts = [re.sub(r'[ .;]*\b(GS|IC|OP|SEP)\b[ .]*(NO\.? ?)?\d*$', '', p.strip()).strip() for p in (s or '').split(';')]
    parts = [p for p in parts if p and (not WATER.search(p) or re.search(r'\b(RD|ROAD|ST|AVE|LANE|HWY)$', p, re.I))]
    return re.sub(r' (EB-WB|NB-SB|EB|WB|NB|SB)$', '', neat(' / '.join(parts[:1])), flags=re.I)


def routes():
    out = []
    kinds = collections.Counter()
    heavy = list(rows('GDWarehouse/PlanningFreightRail/MapServer/1'))
    # ITD's 129k legend says 53 ft is legal on purple routes. Where a 48 ft route is also purple, the popup says so (f=1)
    purple = [(a['RouteID'], a['FromMeasure'], a['ToMeasure']) for a, g in heavy if a['RouteCode'] == 1]
    for a, g in rows('GDWarehouse/PlanningFreightRail/MapServer/2'):
        kinds['length code %s' % a['ExtraLengthComboCode']] += 1
        if a['ExtraLengthComboCode'] in (3, 5, 10):
            n = road(a['RouteSystemCode'], a['RouteSystemNumber'])
            both = sum(max(0, min(a['ToMeasure'], e) - max(a['FromMeasure'], b)) for r, b, e in purple if r == a['RouteID'])
            print('   48 ft: %s %s %.2f-%.2f code %s, %.2f mi of it purple on the 129k map' % (n, a['RouteID'], a['FromMeasure'], a['ToMeasure'], a['ExtraLengthComboCode'], both))
            out.append(('len48', n + ' business loop' if n.startswith('I-') else n, g, both > 0.5 * (a['ToMeasure'] - a['FromMeasure'])))
    for a, g in heavy:
        kinds['129k code %s' % a['RouteCode']] += 1
        if a['RouteCode'] in (1, 2, 5, 6) and a.get('RoadType') != 'RAMP':
            out.append(('heavy', road(a['RouteSystemCode'], a['RouteSystemNumber']), g, False))
    print(dict(kinds))
    feats = []
    for k, n, g, f in out:
        paths = [thin(p) for p in g.get('paths', []) if len(p) > 1]
        if paths:
            feats.append({'type': 'Feature', 'properties': dict({'k': k}, **({'n': n} if n else {}), **({'f': 1} if f else {})), 'geometry': {'type': 'MultiLineString', 'coordinates': paths}})
    print('48 ft routes:', collections.Counter(f['properties'].get('n', 'local road') for f in feats if f['properties']['k'] == 'len48'))
    return feats


def bridges():
    limits, clear = [], []
    for a, g in rows('Operations/ITD_Bridge_PT/MapServer/0'):
        lon, lat = (g['x'], g['y']) if 'x' in g else (a.get('Longitude_DD') or 0, a.get('Latitude_DD') or 0)
        if not (-117.3 < lon < -110.9 and 41.9 < lat < 49.1):
            continue
        name, over, bid = named(a.get('CommonRoadName')), neat((a.get('Features') or '').replace(';', ', ')), a['BRKEY']
        tons = {'one': a.get('IdahoTruck3ActualFieldPosting'), 'semi': a.get('IdahoTruck3S2ActualFieldPosting'),
                'trl': a.get('IdahoTruck33ActualFieldPosting'), 'ax': a.get('AxleWgtLimitActualPosting')}
        if tons['ax'] and tons['ax'] > 20:       # one record says 55 tons an axle
            tons['ax'] = None
        status = a.get('StructureStatusCode')
        lane = a.get('SingleLanePostingAllVehicles') or a.get('SingleLanePostingTrucksBuses')
        weight = ''
        if status in ('P', 'K') or any(tons.values()) or lane:
            s = 'K' if status == 'K' else 'P' if any(tons.values()) or status == 'P' else 'R'
            limits.append(point(lon, lat, dict({'k': 'bridge', 'n': name, 'x': over, 's': s, 'id': bid, 'c': a.get('CountyName'), 'l': 1 if lane else 0}, **tons)))
            weight = 'closed' if s == 'K' else ', '.join(t for t in ('straight truck %d tons' % tons['one'] if tons['one'] else '',
                     'semi %d tons' % tons['semi'] if tons['semi'] else '', 'truck and trailer %d tons' % tons['trl'] if tons['trl'] else '') if t) or ('posted' if s == 'P' else '')
        posted = a.get('VertClearanceActualPosting') or 0
        deck, under = a.get('VerticalClearanceOverFeet') or 0, a.get('VerticalClearanceUnderFeet') or 0
        beneath = a.get('VertReferenceUnderCodeDesc') == 'Highway beneath structure'
        deck_low = 0 < deck < 90
        for feet, on_deck in ((deck if deck_low else 0, 1), (under if beneath else 0, 0)):
            if not feet:
                continue
            sign = posted if (on_deck == 1) == deck_low else 0
            # A sign that reads lower than the measured height wins; it is stored in whole feet, so it can say a few inches more
            inches = math.floor(round(feet, 2) * 12 + 1e-6)
            if sign and sign * 12 + 11 < inches:
                inches = sign * 12
            seen = SIGNS.get(bid)
            if seen:
                inches = seen
            if not 84 <= inches < SHOW:
                continue
            under_road = '' if on_deck else road_under(a.get('Features'))
            if not on_deck and not under_road:
                print('   left out, no road named under it: %s | %s | %s' % (a.get('Features'), a.get('CommonRoadName'), feet))
                continue
            clear.append(point(lon, lat, {'id': '%s%s' % (bid, 'd' if on_deck else ''), 'inches': inches, 'road': name if on_deck else under_road,
                                          'over': over if on_deck else name, 'deck': on_deck, 'posted': sign, 'sign': seen, 'feet': round(feet, 2),
                                          'where': neat((a.get('Location') or '').split(';')[0]), 'w': weight if on_deck else ''}))
    return limits, clear


def stops():
    with open('data/truck-parking.geojson') as f:
        federal = [x for x in json.load(f)['features'] if x['properties'].get('s') == 'ID' and x['properties'].get('p')]
    rest = []
    for a, g in rows('GDWarehouse/Assets/MapServer/5'):
        m = re.match(r'(.*?)\s*-\s*(\w+bound)$', a['FacilityName'])
        name, side = (m[1], ' ' + m[2]) if m else (a['FacilityName'], '')
        near = min((math.hypot((x['geometry']['coordinates'][0] - g['x']) * 81000, (x['geometry']['coordinates'][1] - g['y']) * 111320),
                    x['properties']['p']) for x in federal)
        rest.append(point(g['x'], g['y'], {'p': near[1] if near[0] < 500 else None, 'k': 'rest', 'n': name.replace('Cotterel', 'Cotterell') + ' Rest Area', 'd': a['CommonRoadName'].replace('SH ', 'ID ') + side, 'src': 'ITD'}))
    weigh = []
    for a, g in rows('GDWarehouse/Assets/MapServer/4'):
        side = re.search(r' \((..)\)$', a['Name'])
        place = re.sub(r'\bSH-', 'ID ', re.sub(r'\bUS-', 'US ', re.sub(r'\s+', ' ', a['Location'])))
        full = {'EB': 'eastbound', 'WB': 'westbound', 'NB': 'northbound', 'SB': 'southbound'}
        place = re.sub(r'\b(EB|WB|NB|SB)\b', lambda m: full[m[1]], place)
        if side and full[side[1]] not in place:
            place += ', ' + full[side[1]]
        weigh.append(point(g['x'], g['y'], {'n': re.sub(r' \(..\)$| Port$', '', a['Name']) + ' Port of Entry', 'd': place + ('. Staffed only at times' if a['Type'].startswith('Unmanned') else ''), 'src': 'ITD'}))
    return rest, weigh


def save(path, feats):
    feats.sort(key=lambda f: json.dumps([f['properties'], f['geometry']['coordinates'][:1]], sort_keys=True))
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in feats) + '\n]}\n')
    print('wrote %s: %d' % (path, len(feats)))


def main():
    lines = routes()
    limits, clear = bridges()
    rest, weigh = stops()
    counts = collections.Counter(f['properties']['k'] for f in lines)
    counts.update({'bridge': len(limits), 'clear': len(clear), 'rest': len(rest), 'weigh': len(weigh)})
    print(dict(counts), collections.Counter(f['properties']['s'] for f in limits))
    short = {k: counts[k] for k in MIN if counts[k] < MIN[k]}
    if short:
        raise SystemExit('Too few, keeping the saved files: %s' % short)
    save('data/id-truck.geojson', lines + limits)
    save('data/id-clearances.geojson', clear)
    save('data/official-stops/ID-rest.geojson', rest)
    save('data/official-stops/ID-weigh.geojson', weigh)


if __name__ == '__main__':
    main()
