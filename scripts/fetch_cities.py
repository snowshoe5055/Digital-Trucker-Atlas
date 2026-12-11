"""Big-city truck data (rule: when checking a state, also check its big cities).

Each entry is an ArcGIS map service or layer. Every layer is saved as-is into
data/raw/cities/<city>-<layer id>.geojson for checking; the app reads the
cleaned files once each city's fields are known.
"""
import json
import os
import urllib.parse
import urllib.request

CITIES = {
    # City of Philadelphia "No thru trucks" streets (hosted by PASDA), Mar 2025. The /server/ copy moved;
    # PASDA also serves it under /arcgis/ and on its other hosts
    'philadelphia': 'https://maps.pasda.psu.edu/arcgis/rest/services/pasda/CityPhillyStreets/MapServer/14',
    'philadelphia-b': 'https://mapservices.pasda.psu.edu/server/rest/services/pasda/CityPhillyStreets/MapServer/14',
    # Memphis truck routes: the city's server asks for a login ("Token Required"), so it's private. Left out.
}


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def save_layer(city, layer_url, lid):
    ids = get(layer_url + '/query', {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
    ids.sort()
    features = []
    for i in range(0, len(ids), 500):
        data = get(layer_url + '/query', {'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': '*',
                                          'outSR': '4326', 'geometryPrecision': '5', 'f': 'geojson'})
        features += [x for x in data.get('features', []) if x.get('geometry')]
    with open('data/raw/cities/%s-%s.geojson' % (city, lid), 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    sample = json.dumps(features[0]['properties'])[:400] if features else ''
    print('  layer %s: %d features. sample: %s' % (lid, len(features), sample))


def main():
    os.makedirs('data/raw/cities', exist_ok=True)
    for city, url in CITIES.items():
        print(city)
        try:
            info = get(url, {'f': 'json'})
            if 'error' in info or ('layers' not in info and 'fields' not in info):
                print('  server said:', json.dumps(info)[:400])
            if 'layers' in info:   # a whole service: save every feature layer
                for layer in info['layers']:
                    print(' ', layer['id'], layer.get('name'))
                    try:
                        save_layer(city, '%s/%s' % (url, layer['id']), layer['id'])
                    except Exception as err:
                        print('  layer %s failed: %s' % (layer['id'], err))
            else:
                print(' ', info.get('name'), [x['name'] for x in info.get('fields') or []])
                save_layer(city, url, url.rsplit('/', 1)[-1])
        except Exception as err:
            print('  failed: %s' % err)


if __name__ == '__main__':
    main()
