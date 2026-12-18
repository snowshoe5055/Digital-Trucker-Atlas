"""Download source documents (PDF maps) that need hand work, into data/raw/.

These are not used by the app directly; they're kept so the map data can be
extracted from them and checked.
"""
import json
import urllib.parse
import urllib.request

# Real coordinates to line PDF maps up against: the federal National Network in New Jersey
NN_URL = 'https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Network/FeatureServer/0/query'
NN_AREAS = {'data/raw/nj-national-network.geojson': '-75.6,38.9,-73.88,41.36',
            'data/raw/vt-national-network.geojson': '-73.5,42.7,-71.4,45.1'}
# Vermont state highways from the monthly OpenStreetMap file (cut by the data job), to match the VTrans map to
VT_ROADS_IN = '/tmp/vt-roads.geojsonseq'
VT_ROADS_OUT = 'data/raw/vt-state-roads.geojson'

DOCS = {
    'data/raw/nj-large-truck-map.pdf': 'https://www.nj.gov/transportation/freight/trucking/pdf/largetruckmap.pdf',
    # VTrans Truck Routes map, Nov 2022: National Network, Vermont Truck Routes, permit-only state highways
    'data/raw/vt-truck-routes-2022.pdf': 'https://maps.vtrans.vermont.gov/Maps/Publications/Maps/Truck_Routes_2022.pdf',
    # OPEN-NY Terms of Use (data.ny.gov), to check before using New York's text stops and rest area lists
    'data/raw/open-ny-terms-of-use.pdf': 'https://data.ny.gov/download/77gx-ii52/application/pdf',
}


def vt_roads():
    import os
    import re
    if not os.path.exists(VT_ROADS_IN):
        print('no Vermont road file')
        return
    out = []
    with open(VT_ROADS_IN) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            p = feat.get('properties') or {}
            ref = p.get('ref') or ''
            if not re.search(r'\b(VT|US|I)\b', ref):
                continue
            out.append(json.dumps({'type': 'Feature', 'properties': {'ref': ref, 'name': p.get('name', ''),
                                   'highway': p.get('highway')}, 'geometry': {'type': 'LineString',
                                   'coordinates': [[round(c[0], 5), round(c[1], 5)] for c in feat['geometry']['coordinates']]}},
                                  separators=(',', ':')))
    with open(VT_ROADS_OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(out) + '\n]}\n')
    print('%s: %d state highway pieces' % (VT_ROADS_OUT, len(out)))


def main():
    try:
        vt_roads()
    except Exception as err:
        print('Vermont roads failed:', err)
    for path, url in DOCS.items():
        request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Digital-Trucker-Atlas data job)'})
        with urllib.request.urlopen(request, timeout=180) as response:
            data = response.read()
        with open(path, 'wb') as f:
            f.write(data)
        print('%s: %d bytes' % (path, len(data)))
    for path, box in NN_AREAS.items():
        features = []
        for page in range(20):
            params = urllib.parse.urlencode({
                'where': 'NN > 0', 'geometry': box, 'geometryType': 'esriGeometryEnvelope', 'inSR': '4326',
                'spatialRel': 'esriSpatialRelIntersects', 'outFields': 'OBJECTID,SIGN1,LNAME', 'outSR': '4326',
                'orderByFields': 'OBJECTID', 'resultOffset': page * 2000, 'resultRecordCount': 2000, 'f': 'geojson'})
            with urllib.request.urlopen(NN_URL + '?' + params, timeout=180) as response:
                data = json.load(response)
            features += data.get('features', [])
            if not data.get('properties', {}).get('exceededTransferLimit'):
                break
        with open(path, 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': features}, f)
        print('%s: %d road pieces' % (path, len(features)))


if __name__ == '__main__':
    main()
