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
            'data/raw/vt-national-network.geojson': '-73.5,42.7,-71.4,45.1',
            'data/raw/ms-national-network.geojson': '-91.7,30.1,-88.05,35.05'}
# Numbered highways from the monthly OpenStreetMap files (cut by the data job), to match PDF maps to:
# the VTrans truck route map (Vermont) and MDOT's legal truck weight map (Mississippi)
ROADS = {  # short name: (route prefixes kept, output)
    'vt': (r'\b(VT|US|I)\b', 'data/raw/vt-state-roads.geojson'),
    'ms': (r'\b(MS|US|I)\b', 'data/raw/ms-state-roads.geojson'),
}

DOCS = {
    'data/raw/nj-large-truck-map.pdf': 'https://www.nj.gov/transportation/freight/trucking/pdf/largetruckmap.pdf',
    # VTrans Truck Routes map, Nov 2022: National Network, Vermont Truck Routes, permit-only state highways
    'data/raw/vt-truck-routes-2022.pdf': 'https://maps.vtrans.vermont.gov/Maps/Publications/Maps/Truck_Routes_2022.pdf',
    # OPEN-NY Terms of Use (data.ny.gov), to check before using New York's text stops and rest area lists
    'data/raw/open-ny-terms-of-use.pdf': 'https://data.ny.gov/download/77gx-ii52/application/pdf',
    # MDOT Legal Truck Weights map, July 2020: state highways at 80,000 lb (red) and 57,650 lb (black)
    'data/raw/ms-legal-truck-weights-2020.pdf': 'https://mdot.ms.gov/documents/Planning/Maps/Truck%20Weights/2020_LEGAL_TRUCK_WT.pdf',
}


def state_roads(short, keep, out_path):
    import os
    import re
    src = next((p for p in ('osm-results/%s-roads.geojsonseq' % short, '/tmp/%s-roads.geojsonseq' % short)
                if os.path.exists(p)), None)
    if not src:
        print('no %s road file' % short)
        return
    out = []
    with open(src) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            p = feat.get('properties') or {}
            ref = p.get('ref') or ''
            if not re.search(keep, ref):
                continue
            out.append(json.dumps({'type': 'Feature', 'properties': {'ref': ref, 'name': p.get('name', ''),
                                   'highway': p.get('highway')}, 'geometry': {'type': 'LineString',
                                   'coordinates': [[round(c[0], 5), round(c[1], 5)] for c in feat['geometry']['coordinates']]}},
                                  separators=(',', ':')))
    with open(out_path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(out) + '\n]}\n')
    print('%s: %d numbered highway pieces' % (out_path, len(out)))


def main():
    for short, (keep, out_path) in ROADS.items():
        try:
            state_roads(short, keep, out_path)
        except Exception as err:
            print('%s roads failed: %s' % (short, err))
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
