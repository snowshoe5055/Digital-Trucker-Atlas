"""Download every bridge in the National Bridge Inventory that is posted for load,
restricted, or closed, for all states, into data/bridges-posted.geojson.

Federal data (FHWA), free for any use. Runs on GitHub Actions.
NBI item 41 (open_close): P = posted for load, R = posted for other load-capacity
restriction (speed, number of vehicles, lanes), K = closed.
"""
import json
import sys
import urllib.parse
import urllib.request

# BTS's NTAD copy on ArcGIS Online is the newer one (2025 NBI); geo.dot.gov (2023) is the backup.
# geo.dot.gov started answering with no fields on Dec 26, 2026.
LAYERS = ['https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/NTAD_National_Bridge_Inventory/FeatureServer/0',
          'https://geo.dot.gov/server/rest/services/Hosted/National_Bridge_Inventory/FeatureServer/0']
STATUS = ('P', 'R', 'K')
CELL = 2   # degrees; must match BRIDGE_CELL in index.html


def get(url, params=None):
    if params:
        url += '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=180) as response:
        return json.load(response)


def find(fields, *starts):
    for start in starts:
        for name in fields:
            if name.lower().startswith(start):
                return name
    return None


def main():
    LAYER = info = status = None
    for url in LAYERS:
        try:
            info = get(url, {'f': 'json'})
        except Exception as err:
            print('%s did not answer: %s' % (url, err))
            continue
        fields = [f['name'] for f in info.get('fields', [])]
        status = find(fields, 'open_close')
        if status:
            LAYER = url
            break
        print('%s: no open/closed field (fields: %s)' % (url, fields[:20]))
    if not LAYER:
        sys.exit('No NBI layer with an open/closed field')
    print('Using', LAYER)
    wanted = {
        'status': status,
        'carries': find(fields, 'facility_c', 'facility'),
        'over': find(fields, 'features_d', 'features'),
        'location': find(fields, 'location'),
        'state': find(fields, 'state_code', 'state'),
        'built': find(fields, 'year_built', 'year_b'),
        'id': find(fields, 'structure_', 'structure'),
    }
    print('Using fields:', wanted)
    out_fields = ','.join(v for v in wanted.values() if v)
    where = "%s IN (%s)" % (status, ','.join("'%s'" % s for s in STATUS))

    features = []
    for page in range(200):
        data = get(LAYER + '/query', {
            'where': where, 'outFields': out_fields, 'outSR': '4326', 'geometryPrecision': '5',
            'orderByFields': info.get('objectIdField') or 'objectid',
            'resultOffset': page * 2000, 'resultRecordCount': 2000, 'f': 'geojson'})
        if 'error' in data:
            sys.exit('NBI refused: %s' % json.dumps(data['error']))
        for f in data.get('features', []):
            geometry = f.get('geometry')
            if not geometry or geometry.get('type') != 'Point':
                continue
            p = f.get('properties') or {}
            props = {}
            for key, name in wanted.items():
                value = p.get(name) if name else None
                if isinstance(value, str):
                    value = ' '.join(value.replace("'", '').split())
                if value not in (None, ''):
                    props[key] = value
            features.append({'type': 'Feature', 'geometry': geometry, 'properties': props})
        if not data.get('properties', {}).get('exceededTransferLimit') and len(data.get('features', [])) < 2000:
            break
    if not features:
        sys.exit('NBI sent no bridges')

    # Split into 2-degree map squares so the phone only loads what's on screen.
    # Each square is a small list: [lon, lat, status, carries, over, location, built]
    import math
    import os
    import shutil
    shutil.rmtree('data/bridges', ignore_errors=True)
    os.makedirs('data/bridges')
    if os.path.exists('data/bridges-posted.geojson'):
        os.remove('data/bridges-posted.geojson')
    cells = {}
    for x in features:
        lon, lat = x['geometry']['coordinates'][:2]
        p = x['properties']
        key = '%d_%d' % (math.floor(lon / CELL), math.floor(lat / CELL))
        cells.setdefault(key, []).append([round(lon, 5), round(lat, 5), p.get('status', ''), p.get('carries', ''),
                                          p.get('over', ''), p.get('location', ''), p.get('built', '')])
    for key, rows in cells.items():
        with open('data/bridges/%s.json' % key, 'w') as f:
            json.dump(rows, f, separators=(',', ':'))
    print('Wrote %d map squares' % len(cells))
    counts = {s: sum(1 for x in features if x['properties'].get('status') == s) for s in STATUS}
    print('Bridges: %d total, %s' % (len(features), counts))
    print('Sample:', json.dumps(features[0]['properties']))


if __name__ == '__main__':
    main()
