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
    # City of Philadelphia "No thru trucks" streets: the city's own public service (OpenDataPhilly), Sep 2026.
    # The older PASDA copy is gone.
    'philadelphia': 'https://services.arcgis.com/fLeGjb7u4uXqeF9q/arcgis/rest/services/No_thru_Trucks/FeatureServer',
    # PASDA's copies of the same layer, in case the city's own service refuses
    'philadelphia-b': 'https://mapservices.pasda.psu.edu/server/rest/services/pasda/CityPhillyStreets/MapServer/14',
    'philadelphia-c': 'https://maps.pasda.psu.edu/arcgis/rest/services/pasda/CityPhillyStreets/MapServer/14',
    # Memphis truck routes: the city's map server asks for a login ("Token Required"). Its public
    # "Truck Routes & Bridge Specifications" app may use public copies; traced below (APPS).
}

# Public ArcGIS map apps: follow app -> web map -> layers, and save any layer that opens without a login
APPS = {
    'memphis': '319a8201b3ce4c3ea967ff801efb14a5',   # engineering.memphistn.gov "Truck Routes & Bridge Specifications"
}
SHARING = 'https://www.arcgis.com/sharing/rest/content/items/%s/data'


def trace_app(city, app_id):
    app = get(SHARING % app_id, {'f': 'json'})
    text = json.dumps(app)
    import re
    ids = set(re.findall(r'"(?:itemId|webmap|map_id)"\s*:\s*"([0-9a-f]{32})"', text))
    print('  app %s: web map ids %s' % (app_id, sorted(ids)))
    for map_id in ids:
        try:
            webmap = get(SHARING % map_id, {'f': 'json'})
        except Exception as err:
            print('  web map %s failed: %s' % (map_id, err))
            continue
        for layer in webmap.get('operationalLayers', []):
            url = layer.get('url')
            print('  layer: %s  %s' % (layer.get('title'), url))
            if not url:
                continue
            try:
                info = get(url, {'f': 'json'})
                if 'error' in info:
                    print('    server said:', json.dumps(info['error'])[:200])
                    continue
                if 'layers' in info:
                    for sub in info['layers']:
                        try:
                            save_layer(city, '%s/%s' % (url, sub['id']), sub['id'])
                        except Exception as err:
                            print('    sublayer %s failed: %s' % (sub['id'], err))
                else:
                    save_layer(city, url, url.rstrip('/').rsplit('/', 1)[-1])
            except Exception as err:
                print('    failed: %s' % err)


def get(url, params):
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=300) as response:
        return json.load(response)


def save_layer(city, layer_url, lid):
    features = []
    try:
        ids = get(layer_url + '/query', {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
        ids.sort()
        for i in range(0, len(ids), 500):
            data = get(layer_url + '/query', {'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': '*',
                                              'outSR': '4326', 'geometryPrecision': '5', 'f': 'geojson'})
            features += [x for x in data.get('features', []) if x.get('geometry')]
    except Exception as err:
        # some servers refuse the id list (404); page through with resultOffset instead
        print('    id list failed (%s); paging instead' % err)
        features = []
        for page in range(300):
            data = get(layer_url + '/query', {'where': '1=1', 'outFields': '*', 'outSR': '4326',
                                              'geometryPrecision': '5', 'resultOffset': page * 1000,
                                              'resultRecordCount': 1000, 'f': 'geojson'})
            got = data.get('features', [])
            features += [x for x in got if x.get('geometry')]
            if len(got) < 1000 and not data.get('exceededTransferLimit'):
                break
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
    for city, app_id in APPS.items():
        print(city, '(public app)')
        try:
            trace_app(city, app_id)
        except Exception as err:
            print('  failed: %s' % err)


if __name__ == '__main__':
    main()
