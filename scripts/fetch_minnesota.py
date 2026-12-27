"""Minnesota: state truck routes, seasonal road limits, posted bridges, low clearances, rest areas, Twin Cities truck routes.

MnDOT, https://webgis.dot.state.mn.us/65agsf1/rest/services :
1. sdw_infra/BRIDGES: every bridge and every road under one. ON_UNDER_CODE 1 = the road on the bridge, others = a road
   under it. STATUS_CODE P posted, K closed, R other limit, D temporary shoring. VEHICLE / SEMI / DOUBLE_POSTED_CAPACITY
   in tons (single truck, semi, truck and trailer). VERTICAL_CLR_RD1 / RD2_FEET = height over each roadway, in feet.
2. sdw_incdt/NATL_TRUCK_NETWORK: code 2 = state-designated truck route (over 75 ft allowed); code 1 is the federal network
3. sdw_infra/REST_AREAS: classes I and II and the travel information centers (the rest are overlooks and markers).
   No truck spaces in it: they come from the federal truck parking survey at the same spot.
MnDOT load limits (services.arcgis.com/qWbGMYB49y8mLbRt): Current Load Limits = highways cut to 7 or 5 tons an axle in
   spring; Exceptions = highways cut outside the spring dates
Minneapolis (services.arcgis.com/afSMGVsC7QlRK1kZ): Truck_Routes, 2025_Bridge_Clearance_List_Updated (city measurements)
St. Paul (services1.arcgis.com/9meaaHE3uiba0zr8): TruckRoutes, by class; "Parkway 9000" = no trucks over 9,000 lb,
   the I-35E parkway included

None of the services states a license; credit MnDOT and the cities.

Writes data/mn-truck.geojson: lines k=route (by mndot|mpls|stp, n, tons axle limit, twin = 1), k=no (lb), k=season
(tons, d text, on/off dates of the last spring), k=limit (tons, d); points k=bridge (n, x, s, one/semi/trl, id).
Writes data/mn-clearances.geojson: points id, inches, feet (MnDOT), city (inches, Minneapolis), route, over, deck.
Writes data/official-stops/MN-rest.geojson. MN-weigh.geojson is made by hand (see data/official-stops/README.md).
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

MNDOT = 'https://webgis.dot.state.mn.us/65agsf1/rest/services/'
LOADS = 'https://services.arcgis.com/qWbGMYB49y8mLbRt/arcgis/rest/services/'
MPLS = 'https://services.arcgis.com/afSMGVsC7QlRK1kZ/arcgis/rest/services/'
STP = 'https://services1.arcgis.com/9meaaHE3uiba0zr8/arcgis/rest/services/'
OUT = 'data/mn-truck.geojson'
CLEAR = 'data/mn-clearances.geojson'
REST = 'data/official-stops/MN-rest.geojson'
MIN = {'route': 200, 'no': 10, 'season': 5, 'limit': 0, 'bridge': 800, 'clear': 250, 'rest': 40}   # fewer = broken download
BOX = (-97.4, 43.4, -89.3, 49.5)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(layer, where='1=1', order='OBJECTID', extra=None, page=1000):
    offset = 0
    while True:
        params = {'where': where, 'outFields': '*', 'outSR': '4326', 'orderByFields': order, 'f': 'geojson',
                  'returnGeometry': 'true', 'resultOffset': offset, 'resultRecordCount': page}
        params.update(extra or {})
        data = get(layer + '/query', params)
        got = data.get('features', [])
        for f in got:
            yield f.get('properties') or {}, f.get('geometry')
        more = data.get('exceededTransferLimit') or (data.get('properties') or {}).get('exceededTransferLimit')
        if not got or (len(got) < page and not more):
            return
        offset += len(got)
        time.sleep(1)


LINES = {'maxAllowableOffset': '0.0001', 'geometryPrecision': 5}
KEEP = {'US', 'MN', 'RR', 'BNSF', 'UP', 'CP', 'NB', 'SB', 'EB', 'WB', 'NE', 'NW', 'SE', 'SW', 'N', 'S', 'E', 'W', 'LRT', 'MSAS', 'CSAH',
        'CR', 'BR', 'FK', 'TH', 'UTIL', 'ND', 'WI', 'SD', 'IA', 'UMD'}
SMALL = {'OVER', 'UNDER', 'OF', 'AND', 'TO', 'FROM', 'THE', 'AT', 'ON'}


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '') else ''


def words(v):
    out = []
    for w in tidy(v).split():
        bare = re.sub(r'\W', '', w).upper()
        if bare in SMALL and out:
            out.append(w.lower())
        elif re.match(r'\d+(ST|ND|RD|TH)$', bare):
            out.append(w.lower())
        elif bare in KEEP or (re.search(r'\d', bare) and len(bare) < 5) or bare == 'I':
            out.append(w.upper())
        else:
            out.append(re.sub(r"[A-Za-z']+", lambda m: m[0].capitalize(), w))
    text = ' '.join(out)
    text = re.sub(r'\bI (\d+)', r'I-\1', re.sub(r'\bTH (\d+)', r'Hwy \1', text))
    text = re.sub(r'\bCSAH (\d+)', r'County Road \1', text)
    text = re.sub(r'\bCO\.? RD\.? ', 'County Road ', text, flags=re.I)
    return re.sub(r'\bMSAS \d+\b', 'city street', re.sub(r'\b(TWNS|TNSP|Twns|Tnsp) \d+\b', 'township road', text))


def street(v):
    """"CSAH 66(BROADWAY)" -> "Broadway (County Road 66)"; "MUN 327" -> "city street"."""
    text = tidy(v)
    plain = {'RAILROAD': 'railroad', 'PEDESTRIAN': 'footbridge', 'SKYWAY': 'skyway', 'BUILDING': 'building', 'LRT': 'light rail',
             'ALLEY': 'alley', 'UTILITIES': 'utility bridge'}
    if text.upper() in plain:
        return plain[text.upper()]
    text = re.sub(r'^ALY (\d+)$', r'ALLEY \1', re.sub(r'^TR (\d+)$', r'TWNS \1', text))
    m = re.match(r'(.*?)\s*\((.+)\)\s*$', text)
    if m:
        a, b = m[1], m[2]
        code = re.compile(r'(CSAH|MSAS|MUN|MUNI|CR|CO\.? RD\.?|TWNS|TNSP)\b', re.I)
        if code.match(b):
            a, b = b, a
        if re.match(r'(MSAS|MUN|MUNI|TWNS|TNSP)\b', a, re.I):
            return words(b)
        if code.match(a):
            return words(b) + ' (' + words(a) + ')'
    if re.match(r'(MUN|MUNI|MSAS) \d+$', text, re.I):
        return 'city street'
    return words(text)


def inside(c):
    return BOX[0] < c[0] < BOX[2] and BOX[1] < c[1] < BOX[3]


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def feature(g, props):
    return {'type': 'Feature', 'geometry': g, 'properties': {k: v for k, v in props.items() if v not in (None, '')}}


def point(c, props):
    return feature({'type': 'Point', 'coordinates': [round(c[0], 5), round(c[1], 5)]}, props)


def number(v):
    v = float(v or 0)
    return None if v <= 0 else int(v) if v == int(v) else v


def routes():
    feats = []
    for p, g in rows(MNDOT + 'sdw_incdt/NATL_TRUCK_NETWORK/FeatureServer/0', 'NATIONAL_TRUCK_NETWORK=2', extra=LINES):
        m = re.match(r'0([123])0*(\d+)-', tidy(p.get('ROUTE_ID')))
        if g:
            feats.append(feature(g, {'k': 'route', 'by': 'mndot',
                                     'n': {'1': 'I-', '2': 'US ', '3': 'MN '}[m[1]] + m[2] if m else ''}))
    for p, g in rows(MPLS + 'Truck_Routes/FeatureServer/0', order='FID', extra=LINES):
        if g and tidy(p.get('TPSTruckRo')).lower() != 'no':
            feats.append(feature(g, {'k': 'route', 'by': 'mpls', 'n': tidy(p.get('RouteName'))}))
    bans.found = []
    for p, g in rows(STP + 'TruckRoutes/FeatureServer/0', extra=LINES):
        kind = tidy(p.get('Layer')).upper()
        if not g:
            continue
        if 'PARKWAY' in kind:
            bans.found.append(feature(g, {'k': 'no', 'lb': int(re.search(r'\d{4,5}', kind)[0]), 'by': 'stp'}))
        else:
            tons = re.search(r'\b(9|10)\b', kind)
            feats.append(feature(g, {'k': 'route', 'by': 'stp', 'tons': int(tons[0]) if tons else None,
                                     'twin': 1 if 'TWIN' in kind else None}))
    return feats


def bans():
    return getattr(bans, 'found', [])


def day(ms):
    return time.strftime('%b %-d, %Y', time.gmtime(ms / 1000)) if ms else ''


def limits(layer, kind):
    """Load-limited highways. One without an end date is in force all year: k=limit."""
    feats = []
    for p, g in rows(LOADS + layer, extra=LINES):
        start, end = p.get('SPRING_START_DATE') or p.get('START_DATE'), p.get('SPRING_END_DATE') or p.get('END_DATE')
        if not g:
            continue
        feats.append(feature(g, {'k': kind if end else 'limit', 'n': tidy(p.get('ROUTE_LABEL')), 'tons': number(p.get('POSTING_TONS')),
                                 'd': tidy(p.get('RESTRICTED_ROUTE_DESCRIPTION')), 'on': day(start), 'off': day(end)}))
    return feats


def loads():
    """Spring limits; the ones without an end date go to loads.all_year with the Exceptions the first list leaves out."""
    now = limits('Current_Load_Limits_(hosted)_view/FeatureServer/13', 'season')
    listed = {f['properties'].get('d') for f in now}
    more = [f for f in limits('Exceptions_view/FeatureServer/1', 'limit') if f['properties'].get('d') not in listed]
    loads.all_year, loads.ends = [], []
    for f in now + more:   # the two lists word the same stretch differently
        lines = f['geometry']['coordinates']
        ends = [lines[0], lines[-1]] if f['geometry']['type'] == 'LineString' else [lines[0][0], lines[-1][-1]]
        if f['properties']['k'] == 'limit' and not any(meters(a, b) < 50 and meters(c, d) < 50 for (a, c), (b, d) in
                                                       [(ends, other) for other in loads.ends]):
            loads.ends.append(ends)
            loads.all_year.append(f)
    return [f for f in now + more if f['properties']['k'] == 'season']


def bridges():
    """Posted and closed bridges; the rows with a height under 15 ft are kept for clearances()."""
    feats, bridges.low = [], []
    where = ("STATUS_CODE IN ('P','K','R','D') OR VERTICAL_CLR_RD1_FEET < 15 OR VERTICAL_CLR_RD2_FEET < 15")
    for p, g in rows(MNDOT + 'sdw_infra/BRIDGES/FeatureServer/0', where):
        if not g or not inside(g['coordinates']):
            continue
        c, state, on = g['coordinates'], tidy(p.get('STATUS_CODE')), tidy(p.get('ON_UNDER_CODE')) == '1'
        name = street(re.sub(r'^ROUTE (ON|UNDER) BRIDGE: ?', '', tidy(p.get('ON_UNDER_DESC'))))
        parts = re.split(r' (?:over|under) ', tidy(p.get('RECORD_DESC')), maxsplit=1)
        other = street(parts[1]) if len(parts) > 1 else ''
        num = tidy(p.get('BRIDGE_NUMBER'))
        tall = min([v for v in (p.get('VERTICAL_CLR_RD1_FEET'), p.get('VERTICAL_CLR_RD2_FEET')) if v and v > 7] or [99])
        if tall < 15 and not (on and state == 'K') and name != 'footbridge':
            bridges.low.append({'c': c, 'no': num, 'feet': round(tall, 1), 'route': name, 'over': other, 'deck': 1 if on else None})
        if on and state in ('P', 'K', 'R', 'D') and name != 'footbridge':
            props = {'k': 'bridge', 's': state, 'n': name, 'x': other, 'id': num}
            if state != 'K':
                props.update(one=number(p.get('VEHICLE_POSTED_CAPACITY')), semi=number(p.get('SEMI_POSTED_CAPACITY')),
                             trl=number(p.get('DOUBLE_POSTED_CAPACITY')))
            feats.append(point(c, props))
    return feats


def city_heights():
    """Minneapolis's own measured list: {state bridge number: (inches, place, what)}. Text like N.15'-8",S.14'-9"."""
    found = {}
    for p, g in rows(MPLS + '2025_Bridge_Clearance_List_Updated/FeatureServer/0', order='FID'):
        text = tidy(p.get('Measured_Clearance')).replace('\u2019', "'").replace('\u201d', '"')
        got = [int(a) * 12 + int(b or 0) for a, b in re.findall(r"(\d{1,2})\s*['\-]+\s*-?\s*(\d{1,2})?", text)]
        got = [v for v in got if 84 < v]
        if got and g:
            found[tidy(p.get('State_Bridge_No_'))] = (min(got), g['coordinates'], tidy(p.get('Bridge_Location')))
    return found


def clearances():
    city = city_heights()
    spots = {}
    for s in bridges.low:
        inches = math.floor(s['feet'] * 12 + 1e-6)
        key = (s['no'], s['deck'])
        if key in spots:   # several roads under one bridge
            spots[key]['inches'] = min(inches, spots[key]['inches'])
            spots[key]['feet'] = min(s['feet'], spots[key]['feet'])
            if s['route'] not in spots[key]['route'] and spots[key]['route'].count(',') < 2:
                spots[key]['route'] += ', ' + s['route']
            continue
        spots[key] = dict(s, inches=inches, city=None)
    for num, (inches, c, where) in city.items():
        mine = [s for (n, deck), s in spots.items() if n == num and not deck]
        if mine:
            mine[0]['city'] = inches
            mine[0]['inches'] = min(inches, mine[0]['inches'])
        elif inches < 180:
            spots[(num, None)] = {'c': c, 'no': num, 'inches': inches, 'city': inches, 'route': where, 'feet': None,
                                  'over': '', 'deck': None}
    return [point(s['c'], {'id': s['no'] + ('d' if s['deck'] else ''), 'inches': s['inches'], 'feet': s['feet'],
                           'city': s['city'], 'route': s['route'], 'over': s['over'], 'deck': s['deck']})
            for s in spots.values()]


def rest():
    try:
        with open('data/truck-parking.geojson') as f:
            federal = [x for x in json.load(f)['features'] if x['properties'].get('s') == 'MN' and x['properties'].get('p')]
    except (OSError, ValueError):
        federal = []
    feats = []
    where = "REST_AREA_CLASS IN ('Class I','Class II','TIC')"
    for p, g in rows(MNDOT + 'sdw_infra/REST_AREAS/FeatureServer/0', where):
        if not g:
            continue
        name = re.sub(r'\s*\(.*?\)', '', tidy(p.get('REST_AREA_NAME')))
        name = re.sub(r' (TIC|T\.I\.C\.)$', ' travel information center', name)
        if not re.search(r'center|wayside|rest area', name, re.I):
            name += ' rest area'
        way, mile = tidy(p.get('REST_AREA_DIRECTION_SERVED')), p.get('CARTO_MILE')
        way = {'Both traffic directions': 'both directions'}.get(way, way)
        near = sorted((meters(g['coordinates'], f['geometry']['coordinates']), f['properties']['p']) for f in federal)
        feats.append(point(g['coordinates'], {
            'k': 'rest', 't': 1, 'n': name, 'p': near[0][1] if near and near[0][0] < 700 else None,
            'd': re.sub(r'^I ', 'I-', tidy(p.get('ROUTE_NAME'))) + (' ' + way if way else '') + (', mile %d' % mile if mile else ''),
            'src': 'MnDOT'}))
    return feats


def load(path):
    try:
        with open(path) as f:
            return json.load(f).get('features', [])
    except (OSError, ValueError):
        return []


def save(path, feats):
    with open(path, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': feats}, f, separators=(',', ':'))
    print('wrote %s (%d features)' % (path, len(feats)))


def main():
    old = {'clear': load(CLEAR), 'rest': load(REST)}
    for f in load(OUT):
        old.setdefault(f['properties'].get('k'), []).append(f)
    parts, broken = {}, False
    bridges.low, loads.all_year = [], []
    for kind, fn in (('route', routes), ('no', bans),
                     ('season', loads), ('limit', lambda: loads.all_year),
                     ('bridge', bridges), ('clear', clearances), ('rest', rest)):
        try:
            got, failed = fn(), False
        except Exception as err:
            print('%s download failed: %s' % (kind, err))
            got, failed = [], True
        print('%s: %d' % (kind, len(got)))
        if failed or len(got) < MIN[kind]:
            print('  too few; keeping the old %d' % len(old.get(kind, [])))
            got, broken = old.get(kind, []), True
        parts[kind] = got
    save(OUT, [f for k in ('route', 'no', 'season', 'limit', 'bridge') for f in parts[k]])
    save(CLEAR, parts['clear'])
    save(REST, parts['rest'])
    if broken:
        raise SystemExit('some Minnesota downloads failed; the old data was kept')


if __name__ == '__main__':
    main()
