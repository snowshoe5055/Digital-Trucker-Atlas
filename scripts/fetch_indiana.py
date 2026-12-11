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


def main():
    failed = 0
    for name, layer, fields, path in (
            ('Indiana clearances', CLEARANCES, ','.join(CLEARANCE_FIELDS), 'data/in-clearances.geojson'),
            ('Indiana extra heavy duty highways', HEAVY, '*', 'data/in-heavy-duty.geojson')):
        try:
            features = download(layer, fields)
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
