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
    # SCDOT hosted layer "LocalTrafficonly" (road lines, no description): saved to see what it covers
    'sc-local-traffic-only': 'https://gis.scdot.org/hosting/rest/services/Hosted/LocalTrafficonly/FeatureServer',
    # Memphis truck routes: the city's map server asks for a login ("Token Required"). Its public
    # "Truck Routes & Bridge Specifications" app may use public copies; traced below (APPS).
}

# Public ArcGIS map apps: follow app -> web map -> layers, and save any layer that opens without a login
APPS = {
    'memphis': '319a8201b3ce4c3ea967ff801efb14a5',   # engineering.memphistn.gov "Truck Routes & Bridge Specifications"
    # RIDOT apps linked from dot.ri.gov/travel/truckrestrictions.php
    'ri-clearances': '8e9646947287426cadd4ba3c476b2f05',   # Vehicle Height Clearance Maps
    'ri-semi-routes': '7235be919461476ea586c15b02c59116',  # Rush Hour & Semi-Trailer Approved Routes
}
SHARING = 'https://www.arcgis.com/sharing/rest/content/items/%s/data'


def trace_app(city, app_id):
    app = get(SHARING % app_id, {'f': 'json'})
    text = json.dumps(app)
    import re
    ids = set(re.findall(r'"(?:itemId|webmap|map_id)"\s*:\s*"([0-9a-f]{32})"', text))
    if not ids:   # other app kinds keep the map id under other names: check every item id in the app
        for item in set(re.findall(r'\b([0-9a-f]{32})\b', text)) - {app_id}:
            try:
                kind = get('https://www.arcgis.com/sharing/rest/content/items/' + item, {'f': 'json'}).get('type')
            except Exception:
                continue
            print('  item %s: %s' % (item, kind))
            if kind == 'Web Map':
                ids.add(item)
        if not ids:
            print('  app data starts: %s' % text[:600])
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


def nice(text):
    """BUIST AVE -> Buist Ave, 84TH ST -> 84th St"""
    import re
    return re.sub(r'(\d)(St|Nd|Rd|Th)\b', lambda m: m.group(1) + m.group(2).lower(), (text or '').title())


def build_philadelphia():
    """data/philadelphia-no-thru.geojson: streets posted "No thru trucks" (n street, f from, t to, y year)."""
    try:
        with open('data/raw/cities/philadelphia-0.geojson') as f:
            raw = json.load(f)['features']
    except (OSError, ValueError, KeyError):
        return
    if len(raw) < 500:   # a thin download: keep what the map has
        print('philadelphia: only %d streets, keeping the old file' % len(raw))
        return
    out = []
    for feat in raw:
        geom, p = feat['geometry'], feat['properties']
        lines = [geom['coordinates']] if geom['type'] == 'LineString' else geom['coordinates']
        for coords in lines:
            if len(coords) < 2:
                continue
            props = {'n': nice(p.get('stname') or p.get('on_')),
                     'f': nice(p.get('from_')), 't': nice(p.get('to_')),
                     'y': p.get('year') or ''}
            out.append(json.dumps({'type': 'Feature', 'properties': props, 'geometry': {
                'type': 'LineString', 'coordinates': [[round(c[0], 5), round(c[1], 5)] for c in coords]}},
                separators=(',', ':')))
    with open('data/philadelphia-no-thru.geojson', 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(out) + '\n]}\n')
    print('philadelphia: %d no-thru-truck street pieces' % len(out))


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
    build_philadelphia()
    for city, app_id in APPS.items():
        print(city, '(public app)')
        try:
            trace_app(city, app_id)
        except Exception as err:
            print('  failed: %s' % err)


if __name__ == '__main__':
    main()
