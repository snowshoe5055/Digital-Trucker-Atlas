"""New York: NYC's truck route network (NYC Open Data) and the parkway truck ban.

- NYC truck routes: data.cityofnewyork.us dataset jjja-shxy (Through, Local and
  Limited Local truck routes). Trucks in NYC must stay on these routes.
  NYC DOT changed the network on October 4, 2026, but this dataset is still from March 2, 2026 (checked Dec 30, 2026).
  data/raw/nyc-changes-2026.geojson has the changes: stretches from NYC DOT's published list
  (nyc.gov/html/dot/downloads/pdf/truck-route-network-redesign-changes-2026.pdf), placed with NYC DOT's map layer, shapes from
  the city's street centerline (NYC Open Data inkn-q76z). They are used until the dataset itself has the new routes.
- Parkways: New York bans trucks, buses, tractor-trailers and anything towing a
  trailer from its parkways (NYSDOT, dot.ny.gov/node/1601; NYC DOT parkway list).
  There's no parkway map data, so the road shapes come from OpenStreetMap by name.

- Posted clearances: NYSDOT's Commercial Vehicle Data Feed, layer 1 "Posted Height Bridges" (1,100+ bridges
  statewide, including railroad bridges over local streets in NYC and on Long Island that the federal
  bridge inventory often leaves out). Heights are the POSTED (legal) clearance in decimal feet (11.75 = 11'9").

- Parkway rules: NYSDOT's Commercial Vehicle Data Feed, layer 2 "Parkways" (49 parkways, both directions,
  with NYSDOT's own commercial vehicle restriction text in CV_RESTRICTIONS). Where it has a parkway, its
  shape and wording replace the OpenStreetMap shapes; OpenStreetMap stays for parkways it doesn't list.
- Posted load bridges: the same feed, layer 0 (load-posted, R-posted and closed bridges, posted tons,
  updated daily by NYSDOT). They replace the federal NBI dots at the same bridge in the app.
The feed's terms: "Data Feed of Commercial Vehicle Restrictions", (c) NYS Department of Transportation;
the State gives it as is, with no warranty or liability. Credit NYSDOT.

Writes data/nyc-truck-routes.geojson, data/ny-parkways.geojson, data/ny-clearances.geojson and
data/ny-posted-bridges.geojson.
Runs on GitHub Actions.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

NYC_URLS = [
    'https://data.cityofnewyork.us/resource/jjja-shxy.geojson?$limit=100000',
    'https://data.cityofnewyork.us/api/v3/views/jjja-shxy/query.geojson?accessType=DOWNLOAD',
]
OVERPASS_SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
                    'https://overpass.private.coffee/api/interpreter']
TYPE_CODES = {'Through': 'T', 'Local': 'L', 'Limited Local': 'X'}   # short codes keep the file small

# Parkway names as OpenStreetMap spells them. Each must match a whole name, so
# service roads ("... Service Road") and same-named city streets elsewhere are left out.
PARKWAYS = [
    'Bear Mountain State Parkway', 'Belt Parkway', 'Bethpage State Parkway', 'Bronx and Pelham Parkway',
    'Bronx River Parkway', 'Cross County Parkway', 'Cross Island Parkway', 'FDR Drive',
    'Franklin D. Roosevelt East River Drive', 'Grand Central Parkway', 'Harlem River Drive',
    'Henry Hudson Parkway', 'Hutchinson River Parkway', 'Jackie Robinson Parkway', 'Korean War Veterans Parkway',
    'Lake Ontario State Parkway', 'Lake Welch Parkway', 'Laurelton Parkway', 'Loop Parkway',
    'Meadowbrook State Parkway', 'Montauk Point State Parkway', 'Mosholu Parkway', 'Niagara Scenic Parkway',
    'Northern State Parkway', 'Palisades Interstate Parkway', 'Robert Moses Causeway', 'Sagtikos State Parkway',
    'Saw Mill River Parkway', 'Seven Lakes Drive', 'Shore Parkway', 'Southern Parkway', 'Southern State Parkway',
    'Sprain Brook Parkway', 'Sunken Meadow State Parkway', 'Taconic State Parkway', 'Wantagh State Parkway',
    # other spellings found in OpenStreetMap
    'Bear Mountain Parkway', 'Lake Welch Drive',
]
# Ocean Parkway is a parkway on Long Island and in Brooklyn (both banned); added separately below
ROAD_TYPES = 'motorway|motorway_link|trunk|trunk_link|primary|primary_link|secondary|secondary_link|tertiary|tertiary_link|unclassified'


def get_json(url, data=None, timeout=300):
    request = urllib.request.Request(url, data=data, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def write(path, features):
    with open(path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
        f.write('\n]}\n')


def round_coords(geometry, places=6):
    def r(c):
        return [round(c[0], places), round(c[1], places)] if isinstance(c[0], (int, float)) else [r(x) for x in c]
    return {'type': geometry['type'], 'coordinates': r(geometry['coordinates'])}


def nyc_changes(features):
    """The October 4, 2026 changes, while NYC's dataset doesn't have them: drop the removed stretches, add the new ones (n = 1)."""
    # Lewis Avenue and Marcus Garvey Boulevard became truck routes in October 2026, so they show whether the dataset is new
    streets = {f['properties'].get('s') for f in features}
    if {'Lewis Avenue', 'Marcus Garvey Boulevard'} <= streets:
        print('NYC: the dataset has the October 2026 changes, so ours are not needed any more')
        return features
    with open('data/raw/nyc-changes-2026.geojson') as f:
        changes = json.load(f)['features']
    middle = lambda g: str(g['coordinates'])
    gone = {(c['properties']['s'], middle(c['geometry'])) for c in changes if c['properties']['k'] == 'rem'}
    keep = [f for f in features if (f['properties'].get('s'), middle(f['geometry'])) not in gone]
    print('NYC October 2026 changes: %d of %d removed stretches taken off' % (len(features) - len(keep), len(gone)))
    if len(features) - len(keep) < len(gone) * 0.8:
        raise RuntimeError('NYC changed its street pieces: match data/raw/nyc-changes-2026.geojson again')
    return keep + [{'type': 'Feature', 'geometry': c['geometry'], 'properties': {
        's': c['properties']['s'], 't': 'N', 'b': c['properties']['b'], **({'c': 1} if c['properties']['k'] == 'class' else {})}}
        for c in changes if c['properties']['k'] != 'rem']


def nyc_truck_routes():
    data, last_error = None, None
    for url in NYC_URLS:
        try:
            data = get_json(url)
            break
        except Exception as err:
            last_error = err
    if not data:
        raise RuntimeError('NYC download failed: %s' % last_error)
    features = []
    for f in data.get('features', []):
        if not f.get('geometry'):
            continue
        p = {k.lower(): v for k, v in (f.get('properties') or {}).items()}
        # s = street, t = T (through) / L (local) / X (limited local), b = borough, r = posted restriction
        props = {k: v for k, v in {
            's': (p.get('street') or '').title(), 't': TYPE_CODES.get(p.get('routetype'), 'L'),
            'b': p.get('boroname'), 'r': p.get('restrictio')}.items() if v not in (None, '', ' ')}
        features.append({'type': 'Feature', 'geometry': round_coords(f['geometry'], 5), 'properties': props})
    if not features:
        raise RuntimeError('NYC sent no routes')
    features = nyc_changes(features)
    write('data/nyc-truck-routes.geojson', features)
    types = {}
    for f in features:
        types[f['properties'].get('t')] = types.get(f['properties'].get('t'), 0) + 1
    print('NYC truck routes: %d pieces %s' % (len(features), types))
    print('  sample:', json.dumps(features[0]['properties']))


SERVER_FAILURES = {}
PARKWAY_TIME_LIMIT = 20 * 60   # seconds; names not reached keep last run's pieces


def overpass(query):
    """Ask the Overpass servers in turn. A server that fails twice is skipped for the rest of the run."""
    last_error = None
    for server in OVERPASS_SERVERS:
        if SERVER_FAILURES.get(server, 0) >= 2:
            continue
        try:
            return get_json(server, urllib.parse.urlencode({'data': query}).encode(), timeout=60)
        except Exception as err:
            SERVER_FAILURES[server] = SERVER_FAILURES.get(server, 0) + 1
            last_error = err
            time.sleep(3)
    raise RuntimeError('all Overpass servers failed or are skipped: %s' % last_error)


# OpenStreetMap spellings that mean the same parkway
SAME_PARKWAY = {
    'Bear Mountain Parkway': 'Bear Mountain State Parkway',
    'Pelham Parkway': 'Bronx and Pelham Parkway',
    'Franklin D. Roosevelt East River Drive': 'FDR Drive', 'Franklin D. Roosevelt Drive': 'FDR Drive',
    'Richmond Parkway': 'Korean War Veterans Parkway',
    'Lake Welch Drive': 'Lake Welch Parkway',
}
OSM_EXTRACT = '/tmp/ny-parkways.geojsonseq'   # made by the job from Geofabrik's New York file


def parkways_from_extract():
    """Parkway shapes from the downloaded OpenStreetMap file: no lookup servers involved."""
    types = set(ROAD_TYPES.split('|'))
    features, counts = [], {}
    with open(OSM_EXTRACT) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            props = feat.get('properties') or {}
            if props.get('highway') not in types:
                continue
            name = SAME_PARKWAY.get(props.get('name', ''), props.get('name', ''))
            coords = feat['geometry']['coordinates']
            if len(coords) < 2:
                continue
            if name == 'Ocean Parkway' and coords[0][0] < -73.6:
                continue   # Brooklyn's Ocean Parkway is a city street, not Long Island's state parkway
            counts[name] = counts.get(name, 0) + 1
            features.append({'type': 'Feature', 'geometry': {'type': 'LineString',
                             'coordinates': [[round(c[0], 6), round(c[1], 6)] for c in coords]},
                             'properties': {'name': name}})
    if len(counts) < 20:   # a thin result means something went wrong: keep what the map has
        raise RuntimeError('only %d parkways found in the extract' % len(counts))
    write('data/ny-parkways.geojson', features)
    print('NY parkways (from the OpenStreetMap file): %d road pieces' % len(features))
    for name in sorted(counts):
        print('  %s: %d' % (name, counts[name]))
    missing = sorted(set(SAME_PARKWAY.get(n, n) for n in PARKWAYS + ['Ocean Parkway']) - set(counts))
    print('  not found:', missing)


def parkways():
    if os.path.exists(OSM_EXTRACT):
        try:
            return parkways_from_extract()
        except Exception as err:
            print('  extract failed (%s); falling back to lookups' % err)
    # One small question per parkway name (exact-name lookups are quick); a box around New York State.
    # Names that fail (busy servers) are tried again once; if they still fail, the pieces saved last
    # time are kept, so a bad server day never erases a parkway from the map.
    box = '(40.45,-79.80,45.05,-71.80)'
    names = PARKWAYS + ['Ocean Parkway']
    found, failed = {}, []
    started = time.time()
    for attempt in range(2):
        todo = names if attempt == 0 else failed
        failed = []
        if attempt == 1:
            SERVER_FAILURES.clear()   # give the servers a fresh chance on the retry
        for name in todo:
            if time.time() - started > PARKWAY_TIME_LIMIT:
                failed.append(name)
                continue
            query = '[out:json][timeout:60];way["highway"~"^(%s)$"]["name"="%s"]%s;out geom;' % (ROAD_TYPES, name, box)
            try:
                data = overpass(query)
            except Exception as err:
                failed.append(name)
                continue
            found[name] = []
            for way in data.get('elements', []):
                pts = [[round(g['lon'], 6), round(g['lat'], 6)] for g in way.get('geometry', [])]
                if len(pts) >= 2:
                    found[name].append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': pts},
                                        'properties': {'name': name}})
            time.sleep(1)
        if not failed:
            break
        time.sleep(30)

    kept = {}
    if failed and os.path.exists('data/ny-parkways.geojson'):
        for f in json.load(open('data/ny-parkways.geojson')).get('features', []):
            if f['properties'].get('name') in failed:
                kept.setdefault(f['properties']['name'], []).append(f)
    features = [f for name in names for f in found.get(name, []) + kept.get(name, [])]
    if not features:
        raise RuntimeError('no parkways found')
    write('data/ny-parkways.geojson', features)
    print('NY parkways: %d road pieces' % len(features))
    for name in names:
        status = 'kept from last time' if name in kept else ('FAILED' if name in failed else '')
        print('  %s: %d %s' % (name, len(found.get(name, [])) or len(kept.get(name, [])), status))


NYSDOT_HEIGHTS = 'https://gisportalny.dot.ny.gov/hostingny/rest/services/CommVehicleDataFeed/MapServer/1/query'


def ny_clearances():
    """NYSDOT posted heights. Keeps last time's file if the download fails or comes back short."""
    fields = ('BIN,CARRIED_1,CROSSED_1,LOCATION,COUNTY_NAME,PRIMARY_OWNER,POSTED_VRT_CLRNC_ON,'
              'POSTED_VRT_CLRNC_UNDER,LATITUDE,LONGITUDE')
    rows, offset = [], 0
    while True:
        data = get_json(NYSDOT_HEIGHTS + '?' + urllib.parse.urlencode({
            'where': 'POSTED_VRT_CLRNC_UNDER > 0 OR POSTED_VRT_CLRNC_ON > 0', 'outFields': fields,
            'returnGeometry': 'false', 'orderByFields': 'OBJECTID', 'resultOffset': offset,
            'resultRecordCount': 2000, 'f': 'json'}))
        got = [f['attributes'] for f in data.get('features', [])]
        rows += got
        if len(got) < 2000:
            break
        offset += 2000
    features = []
    for r in rows:
        heights = [h for h in (r.get('POSTED_VRT_CLRNC_UNDER'), r.get('POSTED_VRT_CLRNC_ON')) if h and 0 < h < 30]
        lat, lon = r.get('LATITUDE'), r.get('LONGITUDE')
        if not heights or not lat or not lon:
            continue
        under = (r.get('POSTED_VRT_CLRNC_UNDER') or 0) > 0 and r['POSTED_VRT_CLRNC_UNDER'] == min(heights)
        owner = (r.get('PRIMARY_OWNER') or '').split(' - ', 1)[-1]
        features.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                         'properties': {'id': r.get('BIN'), 'feet': min(heights), 'under': under,
                                        'carried': (r.get('CARRIED_1') or '').strip(), 'crossed': (r.get('CROSSED_1') or '').strip(),
                                        'place': (r.get('LOCATION') or '').strip(), 'county': (r.get('COUNTY_NAME') or '').strip(),
                                        'owner': owner}})
    if len(features) < 500:
        print('NY posted clearances: only %d, keeping last time\'s file' % len(features))
        return
    write('data/ny-clearances.geojson', features)
    rail = sum(1 for f in features if 'railroad' in f['properties']['owner'].lower())
    nyc = sum(1 for f in features if f['properties']['county'] in ('NEW YORK', 'KINGS', 'QUEENS', 'BRONX', 'RICHMOND'))
    li = sum(1 for f in features if f['properties']['county'] in ('NASSAU', 'SUFFOLK'))
    print('NY posted clearances: %d bridges (%d railroad-owned; NYC %d, Long Island %d)' % (len(features), rail, nyc, li))


NYSDOT_FEED = 'https://gisportalny.dot.ny.gov/hostingny/rest/services/CommVehicleDataFeed/MapServer/'


def norm_parkway(name):
    n = (name or '').lower().replace('pkwy', 'parkway').replace('pky', 'parkway')
    n = re.sub(r'\bmtn\b', 'mountain', re.sub(r'\bpt\b', 'point', re.sub(r'\bst\b', 'state', n)))
    n = re.sub(r'\b(state|parkway|pkwy|drive|dr|the|of|and|&)\b', ' ', n)
    return re.sub(r'[^a-z0-9]+', ' ', n).strip()


def nysdot_parkways():
    """NYSDOT's own parkway layer with its restriction wording; OpenStreetMap shapes kept only for the rest."""
    data = get_json(NYSDOT_FEED + '2/query?' + urllib.parse.urlencode({
        'where': '1=1', 'outFields': 'PARKWAYNAME,DIRECTION,CV_RESTRICTIONS', 'returnGeometry': 'true',
        'outSR': '4326', 'geometryPrecision': '6', 'f': 'json'}))
    # A MapServer answers in Esri JSON (its GeoJSON answer came back without shapes): paths -> lines
    feats = [{'properties': f.get('attributes') or {},
              'geometry': {'type': 'MultiLineString', 'coordinates': (f.get('geometry') or {}).get('paths') or []}
              if (f.get('geometry') or {}).get('paths') else None} for f in data.get('features', [])]
    print('NYSDOT parkways layer: %d features' % len(feats))
    raw = data.get('features') or [{}]
    print('  first feature geometry keys:', sorted((raw[0].get('geometry') or {}).keys()), str(raw[0])[:300])
    rules, out, by_name = {}, [], {}
    for f in feats:
        p = f.get('properties') or {}
        name = (p.get('PARKWAYNAME') or '').strip()
        rule = re.sub(r'\s+', ' ', (p.get('CV_RESTRICTIONS') or '').strip())
        rules[rule] = rules.get(rule, 0) + 1
        if not name or not rule or rule.lower().startswith('no restriction'):
            continue
        # Orange: banned some hours, or some trucks allowed on part of it (Grand Central, RFK to BQE)
        timed = bool(re.search(r'\d\s*(am|pm)\b', rule, re.I)) or rule.startswith('(') or 'up to' in rule.lower()
        # Wording by parkway name, for laying on the OpenStreetMap shapes when the layer sends no shapes.
        # A parkway with a partial rule on one stretch keeps its full ban for the rest: the ban wins here.
        key = norm_parkway(name)
        if key not in by_name or by_name[key][1]:
            by_name[key] = (rule, timed)
        if not f.get('geometry'):
            continue
        g = round_coords(f['geometry'], 6)
        parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for coords in parts:
            if len(coords) >= 2:
                out.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': coords},
                            'properties': {'name': name.title().replace("'S", "'s"), 'rule': rule, 'src': 'nysdot',
                                           **({'k': 'time'} if timed else {})}})
    print('  restriction wording:', json.dumps(rules)[:1500])
    names = {norm_parkway(f['properties']['name']) for f in out}
    old = json.load(open('data/ny-parkways.geojson')).get('features', []) if os.path.exists('data/ny-parkways.geojson') else []
    if len(names) < 20:
        # No shapes in the answer: put NYSDOT's wording on the OpenStreetMap shapes with the same name
        if len(by_name) < 20:
            raise RuntimeError('only %d NYSDOT parkways; keeping the OpenStreetMap shapes' % len(by_name))
        matched = set()
        for f in old:
            key = norm_parkway(f['properties'].get('name'))
            if key in by_name:
                rule, timed = by_name[key]
                f['properties'].update({'rule': rule, 'src': 'nysdot'})
                f['properties'].pop('k', None)
                if timed:
                    f['properties']['k'] = 'time'
                matched.add(key)
        write('data/ny-parkways.geojson', old)
        print('NY parkways: NYSDOT layer sent no shapes; its wording put on %d OpenStreetMap parkways (%s); '
              'NYSDOT parkways with no OpenStreetMap shape: %s' % (len(matched), ', '.join(sorted(matched)),
                                                                  ', '.join(sorted(set(by_name) - matched)) or 'none'))
        return
    osm = [f for f in old if f['properties'].get('src') != 'nysdot' and norm_parkway(f['properties'].get('name')) not in names]
    write('data/ny-parkways.geojson', out + osm)
    print('NY parkways: %d NYSDOT pieces (%d parkways) + %d OpenStreetMap pieces for parkways NYSDOT doesn\'t list (%s)'
          % (len(out), len(names), len(osm), ', '.join(sorted({f['properties']['name'] for f in osm}))))


def ny_posted_bridges():
    """NYSDOT posted load bridges (load-posted, R-posted, closed) with posted tons."""
    fields = ('BIN,CARRIED_1,CROSSED_1,LOCATION,COUNTY_NAME,PRIMARY_OWNER,POSTED_LEGEND,POSTED_LOAD_TONS,'
              'R_POSTED,OTHER_POSTING,LATITUDE,LONGITUDE')
    rows, offset = [], 0
    while True:
        data = get_json(NYSDOT_FEED + '0/query?' + urllib.parse.urlencode({
            'where': '1=1', 'outFields': fields, 'returnGeometry': 'true', 'outSR': '4326',
            'orderByFields': 'OBJECTID', 'resultOffset': offset, 'resultRecordCount': 2000, 'f': 'json'}))
        got = data.get('features', [])
        rows += got
        if len(got) < 2000:
            break
        offset += 2000
    out, kinds = [], {}
    for f in rows:
        a, g = f.get('attributes') or {}, f.get('geometry') or {}
        lon, lat = g.get('x') or a.get('LONGITUDE'), g.get('y') or a.get('LATITUDE')
        if not lon or not lat:
            continue
        other = (a.get('OTHER_POSTING') or '').strip()
        tons = a.get('POSTED_LOAD_TONS')
        if other.lower().startswith('bridge closed') and 'accommodated' not in other.lower():
            status = 'K'
        elif (a.get('R_POSTED') or '').upper() == 'YES':
            status = 'R'
        elif tons:
            status = 'P'
        else:
            status = 'O'
        kinds[status] = kinds.get(status, 0) + 1
        if status == 'O' and not other:
            continue
        owner = (a.get('PRIMARY_OWNER') or '').split(' - ', 1)[-1]
        props = {'id': a.get('BIN'), 'status': 'P' if status == 'O' else status,
                 'carries': (a.get('CARRIED_1') or '').strip(), 'over': (a.get('CROSSED_1') or '').strip(),
                 'location': ', '.join(x for x in ((a.get('LOCATION') or '').strip(),
                                                   ((a.get('COUNTY_NAME') or '').strip().title() + ' County')
                                                   if a.get('COUNTY_NAME') else '') if x),
                 'owner': owner, 'src': 'nysdot'}
        if tons and status != 'K':
            props['tons'] = tons
        if other:
            props['other'] = re.sub(r'\s+', ' ', other)
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(lon, 6), round(lat, 6)]},
                    'properties': props})
    print('NYSDOT posted load bridges: %d read, by status %s' % (len(rows), json.dumps(kinds)))
    if len(out) < 500:
        print('  only %d usable; keeping last time\'s file' % len(out))
        return
    write('data/ny-posted-bridges.geojson', out)
    print('wrote data/ny-posted-bridges.geojson: %d bridges (%d with posted tons, %d closed)'
          % (len(out), sum(1 for x in out if 'tons' in x['properties']),
             sum(1 for x in out if x['properties']['status'] == 'K')))


# New York's own rest areas, Thruway plazas and text stops (data.ny.gov, OPEN-NY Terms of Use: "use it as
# you wish", no attribution or pre-approval required; terms saved in data/raw/open-ny-terms-of-use.pdf)
NY_REST = 'https://data.ny.gov/resource/qebf-4fd8.json'     # Rest Areas Across NY (NYSDOT): truck spaces, open/closed
NY_PLAZAS = 'https://data.ny.gov/resource/mj5h-8ei4.json'   # Thruway Travel Plazas and Parking/Rest Areas (2019)
NY_TEXT = 'https://data.ny.gov/resource/c3dv-qqzw.json'     # Texting Zone Locations (NYSDOT and Thruway)
FEDERAL = 'data/truck-parking.geojson'


def meters(a, b):
    import math
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def lonlat(r):
    try:
        lon, lat = float(r.get('longitude')), float(r.get('latitude'))
    except (TypeError, ValueError):
        return None
    return [round(lon, 5), round(lat, 5)] if -80 < lon < -71 and 40 < lat < 46 else None


def ny_stops():
    fed = [f for f in json.load(open(FEDERAL))['features'] if f['properties'].get('s') == 'NY'] \
        if os.path.exists(FEDERAL) else []
    out, closed = [], 0

    def near(c):
        return next((x for x in out if meters(c, x['geometry']['coordinates']) < 400), None)

    def add(c, props):
        if 'p' not in props:
            f = next((x for x in fed if meters(c, x['geometry']['coordinates']) < 400), None)
            if f and f['properties'].get('p'):
                props['p'] = f['properties']['p']
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c}, 'properties': props})

    for r in get_json(NY_REST + '?$limit=500'):
        c = lonlat(r)
        if not c:
            continue
        if (r.get('status') or '').strip().lower().startswith('closed'):
            closed += 1
            continue
        d = ' '.join(x for x in ((r.get('route') or '').strip(), (r.get('travel_direction') or '').strip()) if x)
        props = {'k': 'rest', 'n': (r.get('name') or 'Rest area').strip() + ' Rest Area', 'd': d, 't': 1, 'src': 'NYSDOT'}
        try:
            if int(float(r.get('truck_spaces') or 0)) > 0:
                props['p'] = int(float(r['truck_spaces']))
        except ValueError:
            pass
        add(c, props)
    rest = len(out)
    for r in get_json(NY_PLAZAS + '?$limit=500'):
        c = lonlat(r)
        if not c or near(c):
            continue
        title = (r.get('title') or 'Thruway travel plaza').strip()
        kind = 'plaza' if 'plaza' in title.lower() or (r.get('tp_id') or '') else 'rest'
        if 'parking' in title.lower():
            kind = 'parking'
        d = 'NYS Thruway' + (', mile ' + r['milepost'].strip() if (r.get('milepost') or '').strip() else '')
        if (r.get('direction') or '').strip():
            d += ' ' + r['direction'].strip()
        add(c, {'k': kind, 'n': title, 'd': d, **({'t': 1} if kind != 'parking' else {}), 'src': 'NYS Thruway'})
    plazas = len(out) - rest
    texts = 0
    for r in get_json(NY_TEXT + '?$limit=500'):
        c = lonlat(r)
        if not c:
            continue
        hit = near(c)
        if hit:
            if 'Texting Zone' not in hit['properties']['n']:
                hit['properties']['n'] += ' (Texting Zone)'
            continue
        name = (r.get('facility_name') or '').strip()
        ftype = (r.get('facility_type') or '').strip()
        if not name or name.lower().startswith('located'):
            name = ftype or 'Text Stop'
        d = ' '.join(x for x in ((r.get('highway_name') or '').strip(),
                                 ('mile ' + r['rm_milepost'].strip()) if (r.get('rm_milepost') or '').strip() else '') if x)
        if (r.get('facility_name') or '').lower().startswith('located'):
            d += (', ' if d else '') + r['facility_name'].strip()
        add(c, {'k': 'text', 'n': name + ' (Texting Zone)', 'd': d,
                'src': 'NYS Thruway' if 'thruway' in (r.get('maintained_by') or '').lower() else 'NYSDOT'})
        texts += 1
    print('NY official stops: %d NYSDOT rest areas (%d closed left out), %d Thruway plazas and parking areas, '
          '%d more texting zones; %d with truck space counts' % (rest, closed, plazas, texts,
                                                                sum(1 for x in out if 'p' in x['properties'])))
    if len(out) < 60:
        print('  only %d points; keeping the old file' % len(out))
        return
    os.makedirs('data/official-stops', exist_ok=True)
    with open('data/official-stops/NY-rest.geojson', 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('wrote data/official-stops/NY-rest.geojson: %d points' % len(out))


def main():
    if sys.argv[1:] == ['stops']:   # run before build_stops.py
        ny_stops()
        return
    failed = 0
    for job in (nyc_truck_routes, parkways, nysdot_parkways, ny_clearances, ny_posted_bridges):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (job.__name__, err))
            failed += 1
        time.sleep(2)
    if failed == 5:
        sys.exit(1)


if __name__ == '__main__':
    main()
