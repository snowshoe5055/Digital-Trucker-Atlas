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


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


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
    try:
        main()
    except Exception as err:
        sys.exit('Illinois failed: %s' % err)
