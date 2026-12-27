"""Download Pennsylvania's posted weight-limit roads (PennDOT via PASDA), its truck escape ramps (PennDOT) and
DC's truck restrictions (DDOT open data) into data/ for the atlas.

Runs on GitHub Actions. Each source is separate: if one fails, the other
still saves and the old file for the failed one is left alone.
"""
import json
import sys
import urllib.parse
import urllib.request

PA_LAYER = 'https://maps.pasda.psu.edu/server/rest/services/pasda/PennDOT/MapServer/20'
DC_GEOJSON = ('https://opendata.dc.gov/api/download/v1/items/'
              '9d19808365f545b1a527da47ac4b8084/geojson?layers=171')
# PennDOT gives every truck escape ramp its own state route number, 9300 to 9399, so its road segments are the official list
PA_SEGMENTS = 'https://gis.penndot.pa.gov/arcgis/rest/services/opendata/roadwaysegments/MapServer/0'
PA_RAMP_FILE = 'data/official-stops/PA-ramp.geojson'
# County code and SR number: highway and place, read off PennDOT's own names and the road each ramp leaves (Dec 27, 2026)
PA_RAMPS = {
    '02-9301': ('I-376', 'Pittsburgh, before the Fort Pitt Tunnel'), '03-9301': ('Old US 422 (Indiana Rd)', 'Manor Twp, Armstrong County'),
    '06-9300': ('I-176', 'Morgantown, Berks County'), '13-9301': ('PA 93', 'Nesquehoning, Carbon County'),
    '14-9301': ('US 322', 'Rush Twp, Centre County'), '14-9302': ('High St (old US 322)', 'Port Matilda, Centre County'),
    '14-9303': ('PA 144', 'Spring Twp, Centre County'), '14-9304': ('PA 144', 'Centre Hall, Centre County'),
    '14-9305': ('PA 26', 'Centre County'), '24-9301': ('US 219', 'Ridgway, Elk County (escape lane 3)'),
    '24-9302': ('US 219', 'Ridgway, Elk County (escape lane 2)'), '24-9303': ('US 219', 'Ridgway, Elk County (escape lane 1)'),
    '24-9305': ('US 219 Truck (Bootjack Truck Ln)', 'Ridgway, Elk County'), '24-9307': ('US 219 Truck (Bootjack Truck Ln)', 'Ridgway, Elk County'),
    '26-9301': ('US 40', 'South Union Twp, Fayette County'), '26-9302': ('PA 711', 'Fayette County'),
    '28-9302': ('US 30', 'Peters Twp, Franklin County'), '29-9302': ('US 30', 'Fulton County'), '29-9304': ('US 30', 'Fulton County'),
    '33-9301': ('US 119', 'Young Twp, Jefferson County'), '35-9301': ('PA 247', 'Jessup, Lackawanna County'),
    '40-9302': ('PA 115', 'Luzerne County'), '40-9304': ('PA 115', 'Luzerne County'), '44-9302': ('US 322', 'Armagh Twp, Mifflin County'),
    '60-9301': ('US 62 / PA 8', 'Franklin, Venango County'), '64-9301': ('US 30', 'Ligonier Twp, Westmoreland County'),
    '64-9303': ('PA 31', 'Laurelville, Westmoreland County'), '65-9302': ('US 6', 'Wyoming County')}
# Field names are cut short in the service, so match on how they start
PA_FIELDS = {'weight_tons': 'WEIGHT_LIM', 'seasonal': 'SEASONAL_I', 'month_from': 'MONTH_FROM',
             'month_to': 'MONTH_TO', 'juris': 'JURIS', 'route': 'T_RT_NO', 'effective': 'EFFECT_DAT'}
JURIS = {'1': 'State road', '2': 'Turnpike', '3': 'State agency road', '5': 'Non-state federal aid road',
         '6': 'Toll bridge', '8': 'Local road'}


def get(url, params=None, tries=3):
    """JSON from a server, trying again after a server error (5xx) or a dropped connection."""
    import time
    import urllib.error
    if params:
        url += '?' + urllib.parse.urlencode(params)
    request = urllib.request.Request(url, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    for attempt in range(1, tries + 1):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            if err.code < 500 or attempt == tries:
                raise
            print('  server error %s, trying again (%d of %d)' % (err.code, attempt + 1, tries))
        except (urllib.error.URLError, ConnectionError, TimeoutError) as err:
            if attempt == tries:
                raise
            print('  connection problem (%s), trying again (%d of %d)' % (err, attempt + 1, tries))
        time.sleep(30 * attempt)


def write(path, features):
    with open(path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
        f.write('\n]}\n')


def pick(props, start):
    for key, value in props.items():
        if key.upper().startswith(start) or key.upper().startswith('S' + start):
            return value
    return None


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def pa_pages():
    """Each page of PASDA's posted roads, as GeoJSON. Asks for the list of ids first; if PASDA
    won't give it (it has sent an empty list since Dec 2026), pages through with resultOffset."""
    common = {'outFields': '*', 'outSR': '4326', 'geometryPrecision': '5',
              'maxAllowableOffset': '0.00005', 'f': 'geojson'}
    answer = get(PA_LAYER + '/query', {'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'})
    ids = answer.get('objectIds') or []
    if ids:
        ids.sort()
        for i in range(0, len(ids), 500):
            yield get(PA_LAYER + '/query', dict(common, objectIds=','.join(str(x) for x in ids[i:i + 500])))
        return
    print('Pennsylvania: no id list from PASDA (answer: %s), paging instead' % json.dumps(answer)[:300])
    info = get(PA_LAYER, {'f': 'json'})
    size = min(int(info.get('maxRecordCount') or 1000), 2000)
    print('Pennsylvania layer: %s, %s records per page' % (info.get('name'), size))
    for page in range(500):
        data = get(PA_LAYER + '/query', dict(common, where='1=1', orderByFields=info.get('objectIdField') or 'OBJECTID',
                                             resultOffset=page * size, resultRecordCount=size))
        yield data
        if len(data.get('features', [])) < size and not (data.get('properties') or {}).get('exceededTransferLimit'):
            return


def pennsylvania():
    features = []
    for data in pa_pages():
        if 'error' in data:
            raise RuntimeError(json.dumps(data['error']))
        for f in data.get('features', []):
            if not f.get('geometry'):
                continue
            p = f.get('properties') or {}
            juris = str(pick(p, 'JURIS') or '').strip()
            props = {
                'weight_tons': number(pick(p, PA_FIELDS['weight_tons'])),
                'seasonal': str(pick(p, PA_FIELDS['seasonal']) or '').strip(),
                'month_from': number(pick(p, PA_FIELDS['month_from'])),
                'month_to': number(pick(p, PA_FIELDS['month_to'])),
                'road_type': JURIS.get(juris, juris),
                'route': str(pick(p, PA_FIELDS['route']) or '').strip(),
                'effective': str(pick(p, PA_FIELDS['effective']) or '').strip(),
            }
            features.append({'type': 'Feature', 'geometry': f['geometry'], 'properties': props})
    if len(features) < 100:   # a thin or empty answer: keep the map's current file
        raise RuntimeError('PASDA sent only %d posted roads; keeping the old file' % len(features))
    write('data/pa-posted.geojson', features)
    print('Pennsylvania: %d posted road pieces' % len(features))
    print('PA sample fields:', sorted((data.get('features') or [{}])[0].get('properties', {}).keys()))


def pa_ramps(data=None):
    """Truck escape ramps, each placed at its entrance, with the way it points."""
    import math
    data = data or get(PA_SEGMENTS + '/query', {'where': "ST_RT_NO LIKE '93%'", 'outFields': '*', 'outSR': '4326', 'f': 'geojson'})
    ramps, unnamed = [], []
    for f in data.get('features', []):
        p, g = f.get('properties') or {}, f.get('geometry') or {}
        if 'ESCAPE' not in (p.get('STREET_NAME') or '') and 'RUNOFF' not in (p.get('STREET_NAME') or ''):
            continue
        c = g['coordinates'] if g.get('type') == 'LineString' else (g.get('coordinates') or [[]])[0]
        if len(c) < 2 or p.get('SEG_STATUS') not in (None, 'A'):
            continue
        a, b = c[0], c[-1]
        way = math.degrees(math.atan2((b[0] - a[0]) * math.cos(math.radians(a[1])), b[1] - a[1])) % 360
        way = ('north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest')[int((way + 22.5) // 45) % 8]
        key = '%s-%s' % (p.get('CTY_CODE'), p.get('ST_RT_NO'))
        road, place = PA_RAMPS.get(key, ('', ''))
        if not road:
            unnamed.append(key)
        ramps.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': [round(a[0], 5), round(a[1], 5)]},
                      'properties': {k: v for k, v in {'k': 'ramp', 'r': road, 'c': place, 'to': way, 'id': key, 'src': 'PennDOT'}.items() if v}})
    if len(ramps) < 20:
        raise RuntimeError('only %d escape ramps; keeping the old file' % len(ramps))
    ramps.sort(key=lambda f: f['properties']['id'])
    write(PA_RAMP_FILE, ramps)
    print('Pennsylvania: %d truck escape ramps' % len(ramps) + ('; new, name them in PA_RAMPS: ' + ', '.join(unnamed) if unnamed else ''))


def dc():
    data = get(DC_GEOJSON)
    features = [f for f in data.get('features', []) if f.get('geometry')]
    if not features:
        raise RuntimeError('DC sent no features')
    for f in features:
        # keep text and number fields, drop internal ids and shape sizes
        f['properties'] = {k: v for k, v in (f.get('properties') or {}).items()
                           if v not in (None, '') and not k.upper().startswith(('OBJECTID', 'SHAPE', 'GLOBALID', 'GIS_ID'))}
    write('data/dc-truck.geojson', features)
    print('DC: %d truck restriction pieces' % len(features))
    print('DC sample:', json.dumps(features[0]['properties'])[:400])


def main():
    failed = []
    for name, job in (('Pennsylvania', pennsylvania), ('Pennsylvania ramps', pa_ramps), ('DC', dc)):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
            failed.append(name)
    if len(failed) == 3:
        sys.exit(1)


if __name__ == '__main__':
    main()
