"""Download Indiana data from INDOT: its own bridge clearances (posted height,
measured minimum, lane-by-lane) and the Extra Heavy Duty Highways; INDOT's rest areas,
welcome centers, truck parking lots and Indiana Toll Road travel plazas (official stops);
and Indianapolis's weight-limited streets.

INDOT offers its data "AS-IS", for reference only. The City of Indianapolis & Marion County
open data is "for general informational purposes only" and is credited to the city.
Runs on GitHub Actions.
"""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

CLEARANCES = 'https://gis.indot.in.gov/ro/rest/services/DOT/INDOT_RH_BRIDGE_CLEARANCE/MapServer/0'
HEAVY = 'https://gisdata.in.gov/server/rest/services/Hosted/Extra_Heavy_Duty_Highways/FeatureServer/0'
CLEARANCE_FIELDS = ['NBI_NUMBER', 'FAC_CARRIE', 'FEAT_CROSS', 'DIR_TEXT', 'OVER_UNDER', 'POSTED_HT', 'MIN_VERT_C',
                    'VCLR_FTIN', 'LANE1_FTIN', 'LANE2_FTIN', 'LANE3_FTIN', 'LANE4_FTIN', 'LANE5_FTIN', 'LANE6_FTIN',
                    'LANE7_FTIN', 'LANE8_FTIN', 'LANE9_FTIN', 'LANE10FTIN', 'REP_FTIN', 'LEP_FTIN', 'STATUS',
                    'COMMENTS', 'DATE_COLL', 'RECORD_STATUS', 'TO_DATE']


REST = 'https://gis.indot.in.gov/ro/rest/services/DOT/INDOT_Rest_Areas/MapServer/0'
REST_OUT = 'data/official-stops/IN-rest.geojson'
# Indianapolis street centerlines: WEIGHT_LIM (lb gross) and WEIGHT_LIM_ORD (the general ordinance)
INDY_STREETS = 'https://gis.indy.gov/server/rest/services/OpenData/OpenData_Transportation/MapServer/13'
TRUCK_OUT = 'data/in-truck.geojson'
DIRS = {'EB': 'Eastbound', 'WB': 'Westbound', 'NB': 'Northbound', 'SB': 'Southbound'}


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def download(layer, fields):
    ids = get(layer + '/query', {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
    if not ids:
        raise RuntimeError('no ids from ' + layer)
    ids.sort()
    features = []
    for i in range(0, len(ids), 500):
        data = get(layer + '/query', {'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': fields,
                                      'outSR': '4326', 'geometryPrecision': '6', 'f': 'geojson'})
        if 'error' in data:
            raise RuntimeError(json.dumps(data['error']))
        for f in data.get('features', []):
            if f.get('geometry'):
                p = {k: v for k, v in (f.get('properties') or {}).items() if v not in (None, '', ' ')}
                features.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': p})
    return features


def write(path, features):
    with open(path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
        f.write('\n]}\n')


def slim_clearances(features):
    """Keep only clearances under 15 ft 6 in (the app shows under 15 ft) with the fields the app uses."""
    import datetime
    out = []
    for f in features:
        p = f['properties']
        try:
            feet = float(p.get('MIN_VERT_C') or 0)
        except ValueError:
            continue
        try:
            sign = float(p.get('POSTED_HT') or 99)
        except ValueError:
            sign = 99
        if not (0 < feet < 15.5 or (feet > 0 and 6 <= sign < 15)):
            continue
        lanes = [p[k] for k in ('LANE1_FTIN', 'LANE2_FTIN', 'LANE3_FTIN', 'LANE4_FTIN', 'LANE5_FTIN', 'LANE6_FTIN',
                                'LANE7_FTIN', 'LANE8_FTIN', 'LANE9_FTIN', 'LANE10FTIN') if p.get(k)]
        posted = p.get('POSTED_HT')
        year = ''
        if p.get('DATE_COLL'):
            year = datetime.datetime.utcfromtimestamp(p['DATE_COLL'] / 1000).year
        lon, lat = f['geometry']['coordinates'][:2]
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                    'properties': {k: v for k, v in {
                        'id': '%s-%s' % (p.get('NBI_NUMBER', ''), p.get('DIR_TEXT', '')),
                        'feet': feet, 'route': p.get('FAC_CARRIE'), 'dir': p.get('DIR_TEXT'),
                        'under': p.get('FEAT_CROSS'), 'lanes': lanes,
                        'right': p.get('REP_FTIN'), 'left': p.get('LEP_FTIN'),
                        'posted': posted if posted else None, 'year': year}.items() if v not in (None, '', [])}})
    return out


def rest():
    """INDOT rest areas, welcome centers, truck parking lots and Toll Road travel plazas, open ones only."""
    data = get(REST + '/query', {'where': '1=1', 'outFields': 'SITE_NAME,LOCATION,STATUS,PARKING,REST_ROOM',
                                 'outSR': '4326', 'f': 'geojson'})
    if 'error' in data:
        raise RuntimeError(json.dumps(data['error']))
    out, closed = [], []
    for f in data.get('features', []):
        p = f.get('properties') or {}
        g = f.get('geometry') or {}
        name = (p.get('SITE_NAME') or '').strip()
        if g.get('type') != 'Point' or not name:
            continue
        if 'travel plaza 8,' in name.lower():   # Fremont, mile 146: INDOT still says open, but the Toll Road shut it for good in 2015
            closed.append(name + ' (closed since 2015)')
            continue
        if 'open' != (p.get('STATUS') or '').strip().lower():
            closed.append('%s (%s)' % (name, p.get('STATUS')))
            continue
        kind = 'plaza' if 'travel plaza' in name.lower() else 'parking' if 'truck parking' in name.lower() else 'rest'
        props = {'k': kind, 'n': name, 'src': 'INDOT'}
        parts = [x.strip() for x in (p.get('LOCATION') or '').split(',')]   # "I-74, MM 1, EB"
        if len(parts) == 3:
            props['d'] = '%s %s, mile %s' % (parts[0], DIRS.get(parts[2], parts[2]), parts[1].replace('MM', '').strip())
        trucks = re.search(r'trucks?\s*[-\u2013:]\s*(\d+)|(\d+)\s*truck', p.get('PARKING') or '', re.I)
        if trucks:
            props['p'] = int(trucks.group(1) or trucks.group(2))
        if (p.get('REST_ROOM') or '').strip().lower().startswith(('yes', 'no, all ada')):
            props['t'] = 1
        c = g['coordinates']
        out.append({'type': 'Feature', 'properties': props,
                    'geometry': {'type': 'Point', 'coordinates': [round(c[0], 5), round(c[1], 5)]}})
    print('INDOT rest areas: %d open (%d rest, %d plazas, %d truck parking), %d with truck space counts' % (
        len(out), sum(1 for x in out if x['properties']['k'] == 'rest'),
        sum(1 for x in out if x['properties']['k'] == 'plaza'),
        sum(1 for x in out if x['properties']['k'] == 'parking'), sum(1 for x in out if 'p' in x['properties'])))
    if closed:
        print('  left out (not open): ' + '; '.join(closed))
    if len(out) < 15:
        raise RuntimeError('only %d open rest areas; keeping the old file' % len(out))
    os.makedirs(os.path.dirname(REST_OUT), exist_ok=True)
    with open(REST_OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('wrote %s' % REST_OUT)


def ordinance(text):
    """'G. O. 021, 2012' -> 'General Ordinance 21, 2012'."""
    m = re.match(r'\s*G\.?\s*O\.?\s*0*(\d+)\s*,\s*(\d{4})', text or '')
    return 'General Ordinance %s, %s' % (m.group(1), m.group(2)) if m else (text or '').strip()


def indy():
    """Indianapolis streets with a gross weight limit (City of Indianapolis & Marion County street centerlines)."""
    feats = download_where(INDY_STREETS, 'WEIGHT_LIM > 0', 'FULL_STNAME,WEIGHT_LIM,WEIGHT_LIM_ORD')
    out = []
    for f in feats:
        p = f['properties']
        try:
            lb = int(p.get('WEIGHT_LIM') or 0)
        except (TypeError, ValueError):
            continue
        if lb <= 0:
            continue
        g = f['geometry']
        if g['type'] == 'LineString':
            g = {'type': 'LineString', 'coordinates': [[round(x, 5), round(y, 5)] for x, y in g['coordinates']]}
        elif g['type'] == 'MultiLineString':
            g = {'type': 'MultiLineString',
                 'coordinates': [[[round(x, 5), round(y, 5)] for x, y in line] for line in g['coordinates']]}
        else:
            continue
        props = {'k': 'weight', 'n': (p.get('FULL_STNAME') or '').title(), 'lb': lb, 'c': 'Indianapolis'}
        if p.get('WEIGHT_LIM_ORD'):
            props['o'] = ordinance(p['WEIGHT_LIM_ORD'])
        out.append({'type': 'Feature', 'geometry': g, 'properties': props})
    counts = {}
    for x in out:
        counts[x['properties']['lb']] = counts.get(x['properties']['lb'], 0) + 1
    print('Indianapolis weight-limited street pieces: %d %s' % (len(out), json.dumps(counts)))
    if len(out) < 500:
        raise RuntimeError('only %d pieces; keeping the old file' % len(out))
    write(TRUCK_OUT, out)
    print('wrote %s (%.1f MB)' % (TRUCK_OUT, os.path.getsize(TRUCK_OUT) / 1e6))


def download_where(layer, where, fields):
    ids = get(layer + '/query', {'where': where, 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
    if not ids:
        raise RuntimeError('no ids from ' + layer)
    ids.sort()
    features = []
    for i in range(0, len(ids), 500):
        data = get(layer + '/query', {'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': fields,
                                      'outSR': '4326', 'f': 'geojson'})
        if 'error' in data:
            raise RuntimeError(json.dumps(data['error']))
        features += [f for f in data.get('features', []) if f.get('geometry')]
    return features


def main():
    for name, job in (('Indiana rest areas', rest), ('Indianapolis weight limits', indy)):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
    failed = 0
    for name, layer, fields, path in (
            ('Indiana clearances', CLEARANCES, ','.join(CLEARANCE_FIELDS), 'data/in-clearances.geojson'),
            ('Indiana extra heavy duty highways', HEAVY, '*', 'data/in-heavy-duty.geojson')):
        try:
            features = download(layer, fields)
            if path.endswith('in-clearances.geojson'):
                total = len(features)
                features = slim_clearances(features)
                print('%s: kept %d of %d under 15 ft 6 in' % (name, len(features), total))
            write(path, features)
            print('%s: %d' % (name, len(features)))
            print('  sample:', json.dumps(features[0]['properties'])[:600])
        except Exception as err:
            print('%s failed: %s' % (name, err))
            failed += 1
    if failed == 2:
        sys.exit(1)


if __name__ == '__main__':
    main()
