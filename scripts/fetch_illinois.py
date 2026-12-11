"""Illinois: IDOT's Designated Truck Route map (Getting Around Illinois).

Service found through IDOT's public "Designated Truck Routes" map app:
https://gis1.dot.illinois.gov/arcgis/rest/services/GAI/DesignatedTruckRoute/MapServer
First pass: saves the layer list and every layer's data in data/raw/ so the
fields can be checked before the app uses them.
"""
import json
import os
import sys
import urllib.error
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


def build_chicago():
    """Turn the saved Chicago data into the files the app reads.

    data/chicago-clearances.geojson: CDOT height limits under 15 ft (points, feet).
    data/chicago-truck.geojson: CDOT weight limits (points) and roads OpenStreetMap
    tags as no trucks or local delivery only, plus all of Lake Shore Drive
    (Chicago bans freight vehicles on boulevards, Lake Shore Drive included).
    """
    rows = json.load(open('data/raw/illinois/chicago-limits.json'))
    clearances, truck = [], []

    def num(value):
        try:
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def where(r):
        road = (r.get('start_road_name') or '').strip()
        a, b = (r.get('start_cross_street') or '').strip(), (r.get('end_cross_street') or '').strip()
        if a and b and a != b:
            return '%s from %s to %s' % (road, a, b)
        return (r.get('restriction_location_description') or '').strip() or (road + (' at ' + a if a else ''))

    for r in rows:
        lat, lon = num(r.get('start_latitude')), num(r.get('start_longitude'))
        if not lat or not lon:
            continue
        category = r.get('restriction_category')
        multi = 'Multi-Trailer' in (r.get('applicable_truck_class') or '')
        if category == 'HEIGHT' and 0 < num(r.get('clearance_value')) < 15:
            clearances.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                               'properties': {'id': r.get('route_id'), 'feet': round(num(r['clearance_value']), 3),
                                              'where': where(r), 'multi': multi}})
        elif category == 'WEIGHT':
            truck.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                          'properties': {'kind': 'weight', 'limit': (r.get('load_posting') or '').strip(),
                                         'where': where(r), 'what': (r.get('facility_name') or r.get('restriction_description') or '').strip()}})

    osm = json.load(open('data/raw/illinois/chicago-osm-trucks.json'))
    for e in osm.get('elements', []):
        tags = e.get('tags', {})
        hgv, name = tags.get('hgv', ''), tags.get('name', '')
        if hgv == 'designated' or hgv in ('', 'yes') and 'Lake Shore Drive' not in name:
            continue
        pts = [[round(g['lon'], 6), round(g['lat'], 6)] for g in e.get('geometry', [])]
        if len(pts) < 2:
            continue
        truck.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': pts},
                      'properties': {'kind': 'local' if hgv in ('destination', 'delivery') else 'no', 'name': name}})

    for path, features in (('data/chicago-clearances.geojson', clearances), ('data/chicago-truck.geojson', truck)):
        with open(path, 'w') as f:
            f.write('{"type":"FeatureCollection","features":[\n')
            f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
            f.write('\n]}\n')
    print('Chicago: %d low clearances, %d truck restrictions' % (len(clearances), len(truck)))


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
            # Page through with a plain where-query (this server refuses "ids only" questions)
            features = []
            for page in range(50):
                data = get('%s/%s/query' % (SERVICE, lid), {
                    'where': '1=1', 'outFields': '*', 'outSR': '4326', 'geometryPrecision': '5',
                    'maxAllowableOffset': '0.00005', 'resultOffset': page * 1000, 'resultRecordCount': 1000,
                    'f': 'geojson'})
                if 'error' in data:
                    raise RuntimeError(json.dumps(data['error'])[:300])
                batch = [x for x in data.get('features', []) if x.get('geometry')]
                features += batch
                if len(data.get('features', [])) < 1000:
                    break
            with open('data/raw/illinois/layer-%s.geojson' % lid, 'w') as f:
                json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
            print('  saved %d features' % len(features))
        except urllib.error.HTTPError as err:
            print('  failed: %s %s' % (err, err.read()[:300]))
        except Exception as err:
            print('  failed: %s' % err)


if __name__ == '__main__':
    failed = 0
    for job in (main, chicago, build_chicago):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (job.__name__, err))
            failed += 1
    if failed == 2:
        sys.exit(1)
