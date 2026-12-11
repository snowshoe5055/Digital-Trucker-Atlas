"""Download Indiana data from INDOT: its own bridge clearances (posted height,
measured minimum, lane-by-lane) and the Extra Heavy Duty Highways.

INDOT offers its data "AS-IS", for reference only. Runs on GitHub Actions.
"""
import json
import sys
import urllib.parse
import urllib.request

CLEARANCES = 'https://gis.indot.in.gov/ro/rest/services/DOT/INDOT_RH_BRIDGE_CLEARANCE/MapServer/0'
HEAVY = 'https://gisdata.in.gov/server/rest/services/Hosted/Extra_Heavy_Duty_Highways/FeatureServer/0'
CLEARANCE_FIELDS = ['NBI_NUMBER', 'FAC_CARRIE', 'FEAT_CROSS', 'DIR_TEXT', 'OVER_UNDER', 'POSTED_HT', 'MIN_VERT_C',
                    'VCLR_FTIN', 'LANE1_FTIN', 'LANE2_FTIN', 'LANE3_FTIN', 'LANE4_FTIN', 'LANE5_FTIN', 'LANE6_FTIN',
                    'LANE7_FTIN', 'LANE8_FTIN', 'LANE9_FTIN', 'LANE10FTIN', 'REP_FTIN', 'LEP_FTIN', 'STATUS',
                    'COMMENTS', 'DATE_COLL', 'RECORD_STATUS', 'TO_DATE']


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
        if not 0 < feet < 15.5:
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


def main():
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
