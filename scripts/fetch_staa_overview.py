"""A light, simplified copy of the federal STAA National Network for the zoomed-out view.

The app normally loads full-detail routes in 1-degree squares once you zoom in. This file lets the map
show the whole network when zoomed out. The server simplifies the lines (about 1 km tolerance), and
only the route sign is kept. Writes data/staa-overview.geojson. Run by .github/workflows/staa-overview.yml.
"""
import json
import time
import urllib.parse
import urllib.request

NN_URL = ('https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/'
          'NTAD_National_Network/FeatureServer/0/query')
OUT = 'data/staa-overview.geojson'
PAGE = 2000


def get(params):
    url = NN_URL + '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.load(response)
        except Exception as err:
            if attempt == 2:
                raise
            print('  %s; trying again in a minute' % err)
            time.sleep(60)


def main():
    out = []
    for page in range(200):
        data = get({'where': '1=1', 'outFields': 'SIGN1', 'outSR': '4326', 'f': 'geojson',
                    'maxAllowableOffset': '0.01', 'geometryPrecision': '3',
                    'resultOffset': page * PAGE, 'resultRecordCount': PAGE})
        got = data.get('features', [])
        for f in got:
            g = f.get('geometry')
            if not g:
                continue
            parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
            for part in parts:
                if len(part) >= 2:
                    out.append(json.dumps({'type': 'Feature', 'properties': {'SIGN1': (f['properties'] or {}).get('SIGN1') or ''},
                                           'geometry': {'type': 'LineString', 'coordinates': part}},
                                          separators=(',', ':')))
        print('page %d: %d features' % (page, len(got)))
        if len(got) < PAGE and not data.get('exceededTransferLimit') and \
                not (data.get('properties') or {}).get('exceededTransferLimit'):
            break
        time.sleep(1)
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(out) + '\n]}\n')
    print('wrote %s: %d lines' % (OUT, len(out)))


if __name__ == '__main__':
    main()
