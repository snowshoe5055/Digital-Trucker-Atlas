"""Download all of VDOT's designated truck routes and restrictions into one file.

Runs on GitHub Actions. Writes data/virginia.geojson with only the fields the
atlas uses. If VDOT's server refuses (it sometimes asks for a login), the job
fails and the old file is left alone.

NOTE: VDOT's terms limit this data to official Commonwealth business. Kept here
for personal testing only while permission is requested. Delete the file and
this script if VDOT says no.
"""
import json
import sys
import urllib.parse
import urllib.request

URL = ('https://vdotgisportal.vdot.virginia.gov/env/rest/services/AGOL/'
       'Designated_Truck_Routes_and_Restrictions/FeatureServer/0/query')
FIELDS = ['RTE_COMMON_NM', 'TRUCKZONE_TYPE_NM', 'TRUCKZONE_TYPE_DSC', 'START_LABEL_TXT', 'END_LABEL_TXT']


def get_page(offset):
    params = urllib.parse.urlencode({
        'where': '1=1',
        'outFields': ','.join(FIELDS),
        'outSR': '4326',
        'geometryPrecision': '5',
        'maxAllowableOffset': '0.00005',
        'orderByFields': 'OBJECTID',
        'resultOffset': offset,
        'resultRecordCount': 2000,
        'f': 'json',   # VDOT's GeoJSON option is broken, so ask for ArcGIS JSON and convert
    })
    request = urllib.request.Request(URL + '?' + params, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def main():
    features = []
    for page in range(20):
        data = get_page(page * 2000)
        if 'error' in data:
            sys.exit('VDOT refused: %s' % json.dumps(data['error']))
        for f in data.get('features', []):
            geometry = f.get('geometry') or {}
            paths = geometry.get('paths')
            if not paths:
                continue
            props = {k: (f['attributes'].get(k) or '').strip() for k in FIELDS}
            props['group'] = 'staa' if props['TRUCKZONE_TYPE_NM'].startswith('STAA') else 'restrict'
            features.append({'type': 'Feature',
                             'geometry': {'type': 'MultiLineString', 'coordinates': paths},
                             'properties': props})
        if not data.get('exceededTransferLimit'):
            break
    if not features:
        sys.exit('VDOT sent no routes; keeping the old file')

    with open('data/virginia.geojson', 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
        f.write('\n]}\n')
    staa = sum(1 for x in features if x['properties']['group'] == 'staa')
    print('Virginia: %d routes, %d restrictions' % (staa, len(features) - staa))


if __name__ == '__main__':
    main()
