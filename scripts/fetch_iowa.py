"""Iowa: truck routes, posted bridges, low clearances, weight and no-truck signs, rest areas and weigh stations.

All from Iowa DOT's public map servers:
1. RAMS road database, https://gis.iowadot.gov/rams/rest/services/lrs/FeatureServer
     layer 82 Truck Route: 1 federal, 2 state truck routes on the state highway system
     layer 111 Structure On and Under: every road that runs under a bridge, on state, county and city roads.
       VERTICAL_CLEARANCE is measured, POSTED_CLEARANCE is the sign; both are feet and inches as FFII (1108 = 11 ft 8 in)
2. Bridges, https://gis.iowadot.gov/agshost/rest/services/Bridges_Structures/Bridges_Structures/FeatureServer/0
     (all owners; field names are the federal bridge inventory's item numbers)
     NBI41: P posted, K closed, R other limit (speed, one truck at a time), B posting advised but not in place,
     D/E temporary. ACTUAL_TONS_4 = straight truck, _3S3 = semi, _3_3 = truck and trailer, each by a state and a
     county method: the lower one is used. NBI53 = clearance above the bridge's own deck (old steel trusses).
3. Signs, Sign_View (signs along state highways): no-truck and weight limit signs
4. Rest_Areas_All: parking areas, rest areas, welcome centers, weigh scales

Iowa DOT's copyright line only; no license stated.

Writes data/ia-truck.geojson: lines k=route (n road, t fed|state), points k=bridge (n road, x crossing, one/semi/trl tons,
s = NBI41 letter, id), k=sign (kind no|weight, tons, text).
Writes data/ia-clearances.geojson: points id, inches (the lower of sign and measured), posted, measured (inches),
route, over, where, deck = 1 for a truss over the bridge's own deck.
Writes data/official-stops/IA-rest.geojson and IA-weigh.geojson.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

RAMS = 'https://gis.iowadot.gov/rams/rest/services/lrs/FeatureServer/'
BRIDGES = 'https://gis.iowadot.gov/agshost/rest/services/Bridges_Structures/Bridges_Structures/FeatureServer/0'
AGOL = 'https://services.arcgis.com/8lRhdTsQyJpO52F1/ArcGIS/rest/services/'
OUT = 'data/ia-truck.geojson'
CLEAR = 'data/ia-clearances.geojson'
REST = 'data/official-stops/IA-rest.geojson'
WEIGH = 'data/official-stops/IA-weigh.geojson'
MIN = {'route': 500, 'bridge': 3000, 'sign': 20, 'clear': 250, 'rest': 40, 'weigh': 8}   # fewer = broken download
BOX = (-96.75, 40.3, -90.05, 43.6)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
SYSTEM = {'1': 'I-', '2': 'US ', '3': 'IA '}
UNDER = "EFFECTIVE_END_DATE IS NULL AND STRUCTURE_CODE IN ('2','A','B','C','D','E')"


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


def rows(layer, where='1=1', fields='*', extra=None, page=1000):
    offset = 0
    while True:
        params = {'where': where, 'outFields': fields, 'outSR': '4326', 'orderByFields': 'OBJECTID', 'f': 'geojson',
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


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '') else ''


def words(v):
    """Iowa DOT writes in capitals: "UP RR OVER 205TH AVE" -> "UP RR over 205th Ave"."""
    out = []
    for w in tidy(v).split():
        bare = re.sub(r'\W', '', w).upper()
        if bare in ('OVER', 'UNDER', 'OF', 'IN', 'AT', 'TO', 'AND', 'NEAR', 'ON', 'THE'):
            out.append(w.lower())
        elif re.match(r'\d+(ST|ND|RD|TH)$', bare):
            out.append(w.lower())
        elif bare in ('RR', 'UP', 'BNSF', 'IAIS', 'DME', 'CC', 'KCS', 'CN', 'US', 'IA', 'I', 'NB', 'SB', 'EB', 'WB', 'NE',
                      'NW', 'SE', 'SW', 'N', 'S', 'E', 'W', 'APNC', 'ISRY', 'IMRL', 'CP', 'FM', 'CBEC', 'IANR', 'BJRY', 'CNW') or re.search(r'\d', bare):
            out.append(w)
        else:
            out.append(w.lower().title() if '-' in w or '/' in w else w.capitalize())
    text = ' '.join(out)
    text = re.sub(r'\bI[ -](\d+)', r'I-\1', text)
    text = re.sub(r'^[NSEW]B under ', '', text.replace('Aband RR', 'abandoned RR'))
    return re.sub(r'\bRR\b', 'railroad', text)


def road(route_id):
    """State highway name from a route id: S001910080E -> I-80. County and city ids carry no name."""
    m = re.match(r'S0019([123])(\d{4})[NSEW]', tidy(route_id))
    return SYSTEM[m[1]] + str(int(m[2])) if m else ''


def inside(c):
    return BOX[0] < c[0] < BOX[2] and BOX[1] < c[1] < BOX[3]


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def point(c, props):
    return {'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(c[0], 5), round(c[1], 5)]},
            'properties': {k: v for k, v in props.items() if v not in (None, '')}}


def routes():
    feats = []
    for p, g in rows(RAMS + '82', 'EFFECTIVE_END_DATE IS NULL AND TRUCK_ROUTE IN (1,2)', 'OBJECTID,ROUTE_ID,TRUCK_ROUTE',
                     {'maxAllowableOffset': '0.0001', 'geometryPrecision': 5}):
        if not g:
            continue
        feats.append({'type': 'Feature', 'geometry': g, 'properties': {
            'k': 'route', 'n': road(p['ROUTE_ID']), 't': 'fed' if p['TRUCK_ROUTE'] == 1 else 'state'}})
    return feats


def tons(p, truck):
    got = [p.get('ACTUAL_TONS_%s_%s' % (truck, how)) for how in ('STATE', 'COUNTY')]
    got = [float(v) for v in got if v and float(v) > 0]
    return min(got) if got else None


def number(v):
    return None if v is None else int(v) if v == int(v) else v


def deck_inches(p):
    ft, inch = p.get('NBI53_FEET'), p.get('NBI53_INCHES')
    return None if ft in (None, 99) else int(ft) * 12 + int(inch or 0)


def bridges():
    """Posted, closed and otherwise limited bridges, plus the trusses under 15 ft for the clearance file."""
    feats, trusses = [], []
    fields = ('OBJECTID,NBI6,NBI7,NBI8,NBI41,NBI53_FEET,NBI53_INCHES,ACTUAL_TONS_4_STATE,ACTUAL_TONS_4_COUNTY,'
              'ACTUAL_TONS_3S3_STATE,ACTUAL_TONS_3S3_COUNTY,ACTUAL_TONS_3_3_STATE,ACTUAL_TONS_3_3_COUNTY')
    for p, g in rows(BRIDGES, "NBI41 <> 'A' OR NBI53_FEET < 15", fields):
        if not g or not inside(g['coordinates']):
            continue
        c, state, name = g['coordinates'], tidy(p.get('NBI41')), words(p.get('NBI7'))
        name = {'Local': 'Local road', 'FM': 'County road (farm to market)', 'Local Rd': 'Local road'}.get(name, name)
        tall = deck_inches(p)
        if tall and 84 < tall < 180 and state != 'K':
            trusses.append(point(c, {'id': 'd%d' % p['NBI8'], 'inches': tall, 'measured': tall, 'route': name,
                                     'over': words(p.get('NBI6')), 'deck': 1}))
        if state in ('P', 'K', 'R', 'B', 'D', 'E'):
            props = {'k': 'bridge', 's': state, 'n': name, 'x': words(p.get('NBI6')), 'id': int(p['NBI8'] or 0)}
            if state != 'K':
                props.update(one=number(tons(p, '4')), semi=number(tons(p, '3S3')), trl=number(tons(p, '3_3')))
            feats.append(point(c, props))
    bridges.trusses = trusses
    return feats


def inches(v):
    """FFII to inches: 1108 -> 140. 0 and 9999 mean nothing was measured."""
    v = int(v or 0)
    return v // 100 * 12 + v % 100 if 700 <= v < 3000 and v % 100 < 12 else None


def clearances():
    spots = []
    for p, g in rows(RAMS + '111', UNDER, 'OBJECTID,ROUTE_ID,FHWA_NUMBER,VERTICAL_CLEARANCE,POSTED_CLEARANCE,KIND_CROSS,'
                     'DESCRIPTION_FEATURE_CROSS,FEATURE_NAME,STRUCTURE_DESCRIPTION,ONANDUNDER_STATUS', {'geometryPrecision': 6}):
        measured, posted = inches(p.get('VERTICAL_CLEARANCE')), inches(p.get('POSTED_CLEARANCE'))
        low = min([v for v in (measured, posted) if v] or [999])
        if low >= 180 or not g or p.get('ONANDUNDER_STATUS') == 2:
            continue
        line = g['coordinates'] if g['type'] == 'LineString' else max(g['coordinates'], key=len)
        a, b = line[0], line[-1]
        c = line[len(line) // 2] if len(line) > 2 else [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2]
        if not inside(c):
            continue
        named = ' / '.join(words(part) for part in tidy(p.get('FEATURE_NAME')).split('|')[:2])
        spots.append({'c': c, 'no': p.get('FHWA_NUMBER') or 0, 'low': low, 'posted': posted, 'measured': measured,
                      'route': named or road(p['ROUTE_ID']) or '', 'over': words(p.get('DESCRIPTION_FEATURE_CROSS')),
                      'where': words(p.get('STRUCTURE_DESCRIPTION')) if p.get('STRUCTURE_DESCRIPTION') else ''})
    spots.sort(key=lambda s: (s['low'], s['no'], s['c']))
    kept = []
    for s in spots:   # both directions and every road name are listed; one dot per bridge, the lowest
        if not any(k['no'] == s['no'] and meters(k['c'], s['c']) < 60 for k in kept):
            kept.append(s)
    feats = [point(s['c'], {'id': '%d-%d' % (s['no'], i), 'inches': s['low'], 'posted': s['posted'],
                            'measured': s['measured'], 'route': s['route'], 'over': s['over'], 'where': s['where']})
             for i, s in enumerate(kept)]
    return feats + getattr(bridges, 'trusses', [])


def signs():
    where = ("MUTCD_FED IN ('R5-2','R12-1','R12-5') OR UPPER(MESSAGE) LIKE '%NO TRUCKS%' OR UPPER(MESSAGE) LIKE '%WEIGHT LIMIT%'"
             " OR UPPER(MESSAGE) LIKE '%LOAD LIMIT%' OR UPPER(MESSAGE) LIKE '%TONS%'")
    feats = []
    for p, g in rows(AGOL + 'Sign_View/FeatureServer/0', where, 'OBJECTID,MUTCD_FED,MESSAGE,DESCRIPTION,STATUS'):
        if not g or not inside(g['coordinates']) or p.get('STATUS') == 2:
            continue
        code, text = tidy(p.get('MUTCD_FED')), tidy(re.sub(r'[|¶\n/]+', ' ', p.get('MESSAGE') or ''))
        said = (text + ' ' + tidy(p.get('DESCRIPTION'))).upper()
        if re.search(r'YIELD|PARKING|TRUCK ROUTE|HISTORIC', text.upper()):   # "BENTONSPORT" has TONS in it
            continue
        heavy = [int(n) for n in re.findall(r'(\d+) ?T(?:ONS?)?\b', said) + re.findall(r'TON (\d+)$', text.upper())]
        heavy = heavy or ([int(text)] if text.isdigit() else [])
        kind = 'no' if code == 'R5-2' or 'NO TRUCKS' in said else 'weight'
        if any(f['properties']['kind'] == kind and meters(f['geometry']['coordinates'], g['coordinates']) < 30 for f in feats):
            continue
        feats.append(point(g['coordinates'], {'k': 'sign', 'kind': kind, 'tons': min(heavy) if heavy else None,
                                              'text': text if 'SYMBOL' not in text.upper() else ''}))
    return feats


WAY = {'NB': 'Northbound', 'SB': 'Southbound', 'EB': 'Eastbound', 'WB': 'Westbound', 'NB/SB': 'both directions'}
NAMES = {'Work': 'Worth County', 'Dallas/Van Meter': 'Dallas County', 'Osceola': 'Clarke County', 'Fremont': 'Fremont County',
         'Jasper': 'Jasper County'}


def highway(route, mile):
    route = tidy(route)
    if route == 'I 680' and mile and mile < 25:   # the east part has been I-880 since 2019
        return 'I-880'
    route = {'IA 71': 'US 71', 'I 218': 'US 218'}.get(route, route)
    return re.sub(r'^I ', 'I-', route)


def stops():
    """(rest and parking areas, weigh stations)"""
    rest, weigh = [], []
    for layer in range(4):
        for p, g in rows(AGOL + 'Rest_Areas_All/FeatureServer/%d' % layer):
            if not g:
                continue
            name = tidy(re.split(r' ?- ', tidy(p.get('REST_AREAS')))[0])
            mile, way = p.get('MILEPOST'), WAY.get(tidy(p.get('TRAVEL_DIRECTION')), '')
            where = highway(p.get('ROUTE'), mile) + (' ' + way if way else '') + (', mile %d' % mile if mile else '')
            if layer == 3:
                name = re.sub(r' I ?\d*$', '', name)
                weigh.append(point(g['coordinates'], {'n': NAMES.get(name, name) + ' weigh station', 'd': where, 'src': 'Iowa DOT'}))
                continue
            name = {'WiltonPrkg': 'Wilton', 'OsceolaAlt': 'Osceola'}.get(name, name)
            trucks = int(p.get('NUM_TRUCK_PARKING') or 0)
            rest.append(point(g['coordinates'], {
                'k': 'parking' if layer == 0 else 'rest', 't': 1 if tidy(p.get('RESTROOMS')) == 'Yes' else None,
                'n': name + (' parking area' if layer == 0 else ' welcome center' if layer == 2 else ' rest area'),
                'd': where, 'p': trucks or None, 'src': 'Iowa DOT'}))
    return rest, weigh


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
    old = {'clear': load(CLEAR), 'rest': load(REST), 'weigh': load(WEIGH)}
    for f in load(OUT):
        old.setdefault(f['properties'].get('k'), []).append(f)
    parts, broken = {}, False

    def keep(kind, got):
        nonlocal broken
        print('%s: %d' % (kind, len(got)))
        if len(got) < MIN[kind]:
            print('  too few; keeping the old %d' % len(old.get(kind, [])))
            got, broken = old.get(kind, []), True
        parts[kind] = got

    for kind, fn in (('route', routes), ('bridge', bridges), ('sign', signs), ('clear', clearances), ('stops', stops)):
        try:
            got = fn()
        except Exception as err:
            print('%s download failed: %s' % (kind, err))
            got = ([], []) if kind == 'stops' else []
        if kind == 'stops':
            keep('rest', got[0])
            keep('weigh', got[1])
        elif kind == 'clear' and not getattr(bridges, 'trusses', None):
            keep(kind, [])   # no trusses means the bridge download broke: keep the whole old file
        else:
            keep(kind, got)
    save(OUT, parts['route'] + parts['bridge'] + parts['sign'])
    save(CLEAR, parts['clear'])
    save(REST, parts['rest'])
    save(WEIGH, parts['weigh'])
    if broken:
        raise SystemExit('some Iowa downloads failed; the old data was kept')


if __name__ == '__main__':
    main()
