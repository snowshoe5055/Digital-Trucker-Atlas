"""Illinois: IDOT's Designated Truck Route map (Getting Around Illinois).

Service found through IDOT's public "Designated Truck Routes" map app:
https://gis1.dot.illinois.gov/arcgis/rest/services/GAI/DesignatedTruckRoute/MapServer
First pass: saves the layer list and every layer's data in data/raw/ so the
fields can be checked before the app uses them.
"""
import json
import os
import sys
import urllib.parse
import urllib.request

SERVICE = 'https://gis1.dot.illinois.gov/arcgis/rest/services/GAI/DesignatedTruckRoute/MapServer'
# Chicago: CDOT's "Height and Weight Limits for Trucks and Large Vehicles" (viaducts, bridges, CTA tracks,
# 5-ton boulevards), City of Chicago open data, updated Oct 2026
CHICAGO_LIMITS = 'https://data.cityofchicago.org/resource/nc38-56x2.json'
CHICAGO_BOX = '(41.64,-87.95,42.03,-87.52)'
OVERPASS_SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
                    'https://overpass.private.coffee/api/interpreter']


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def overpass(query):
    last_error = None
    for server in OVERPASS_SERVERS:
        try:
            request = urllib.request.Request(server, data=urllib.parse.urlencode({'data': query}).encode(),
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except Exception as err:
            last_error = err
    raise RuntimeError('all Overpass servers failed: %s' % last_error)


def chicago():
    os.makedirs('data/raw/illinois', exist_ok=True)
    # 1. CDOT height and weight limits
    request = urllib.request.Request(CHICAGO_LIMITS + '?$limit=50000', headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=300) as response:
        rows = json.load(response)
    with open('data/raw/illinois/chicago-limits.json', 'w') as f:
        json.dump(rows, f, indent=0)
    print('Chicago limits: %d rows' % len(rows))
    if rows:
        print('  columns:', sorted({k for r in rows for k in r}))
        print('  sample:', json.dumps(rows[0])[:700])
    # 2. Roads OpenStreetMap marks as no trucks in Chicago (Lake Shore Drive, boulevards, signed streets)
    query = ('[out:json][timeout:120];(way["highway"]["hgv"~"^(no|destination|delivery)$"]%s;'
             'way["highway"]["name"~"Lake Shore Drive"]%s;);out geom tags;' % (CHICAGO_BOX, CHICAGO_BOX))
    data = overpass(query)
    with open('data/raw/illinois/chicago-osm-trucks.json', 'w') as f:
        json.dump(data, f, separators=(',', ':'))
    tags = {}
    for e in data.get('elements', []):
        key = (e.get('tags', {}).get('hgv', '-'), e.get('tags', {}).get('name', '')[:40])
        tags[key] = tags.get(key, 0) + 1
    print('Chicago OSM truck-tagged ways: %d' % len(data.get('elements', [])))
    for (hgv, name), n in sorted(tags.items(), key=lambda x: -x[1])[:60]:
        print('  hgv=%s  %s: %d' % (hgv, name, n))


def main():
    os.makedirs('data/raw/illinois', exist_ok=True)
    layers = get(SERVICE + '/layers', {'f': 'json'})
    with open('data/raw/illinois/layers.json', 'w') as f:
        json.dump(layers, f, indent=1)
    for layer in layers.get('layers', []):
        lid, name, kind = layer['id'], layer.get('name'), layer.get('type')
        fields = [x['name'] for x in layer.get('fields') or []]
        print('layer %s: %s (%s, %s) fields: %s' % (lid, name, kind, layer.get('geometryType'), fields))
        if kind != 'Feature Layer':
            continue
        try:
            ids = get('%s/%s/query' % (SERVICE, lid), {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
            ids.sort()
            features = []
            for i in range(0, len(ids), 500):
                data = get('%s/%s/query' % (SERVICE, lid), {
                    'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': '*', 'outSR': '4326',
                    'geometryPrecision': '5', 'maxAllowableOffset': '0.00005', 'f': 'geojson'})
                features += [x for x in data.get('features', []) if x.get('geometry')]
            with open('data/raw/illinois/layer-%s.geojson' % lid, 'w') as f:
                json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
            print('  saved %d features' % len(features))
        except Exception as err:
            print('  failed: %s' % err)


if __name__ == '__main__':
    failed = 0
    for job in (main, chicago):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (job.__name__, err))
            failed += 1
    if failed == 2:
        sys.exit(1)
