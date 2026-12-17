"""Download Pennsylvania's posted weight-limit roads (PennDOT via PASDA) and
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
    for name, job in (('Pennsylvania', pennsylvania), ('DC', dc)):
        try:
            job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
            failed.append(name)
    if len(failed) == 2:
        sys.exit(1)


if __name__ == '__main__':
    main()
