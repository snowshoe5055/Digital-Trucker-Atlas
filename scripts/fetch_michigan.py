"""Michigan: MDOT's own rest areas and welcome centers, for data/official-stops/MI-rest.geojson.

Source: MDOT "MdotRestAreaPublic" map service (public, provided as is; MDOT open data terms
https://www.michigan.gov/mdot/business/open-data):
  https://gisagomdot.state.mi.us/arcgis/rest/services/MDOT/MdotRestAreaPublic/MapServer/0
MDOT's layer has no truck space counts, so each point takes the count from the FHWA Jason's Law truck
parking survey (data/truck-parking.geojson, public domain) when one of its Michigan sites is within 400 m.
Location only; the open/closed status changes with the seasons and is not saved.

Michigan's statewide truck map (MDOT Truck Operator Route Map) shows the SEASONAL spring weight
restriction network only, so it is not drawn as a permanent restriction (noted in the Limits panel).
Points keep the short keys of scripts/build_stops.py: k, n, d, p, t, src.
"""
import json
import math
import os
import time
import urllib.parse
import urllib.request

URL = 'https://gisagomdot.state.mi.us/arcgis/rest/services/MDOT/MdotRestAreaPublic/MapServer/0/query'
OUT = 'data/official-stops/MI-rest.geojson'
FEDERAL = 'data/truck-parking.geojson'


def get(params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(URL + '?' + urllib.parse.urlencode(params),
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('MDOT service did not answer')


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def main():
    data = get({'where': '1=1', 'outFields': 'FacilityName,RouteName,RouteDirection,MileMarker,FacilityFunction,Status',
                'returnGeometry': 'true', 'outSR': '4326', 'f': 'geojson'})
    feats = data.get('features', [])
    print('MDOT rest areas: %d' % len(feats))
    fed = [f for f in json.load(open(FEDERAL))['features'] if f['properties'].get('s') == 'MI']
    counts, out = {}, []
    for f in feats:
        p = f.get('properties') or {}
        g = f.get('geometry') or {}
        if g.get('type') != 'Point':
            continue
        c = [round(g['coordinates'][0], 5), round(g['coordinates'][1], 5)]
        func = (p.get('FacilityFunction') or '').strip()
        counts[func or '(blank)'] = counts.get(func or '(blank)', 0) + 1
        where = ' '.join(x for x in [(p.get('RouteName') or '').strip(), (p.get('RouteDirection') or '').strip()] if x)
        if (p.get('MileMarker') or '').strip():
            where += ', mile ' + p['MileMarker'].strip()
        props = {'k': 'rest', 'n': (p.get('FacilityName') or 'Rest area').strip(), 'd': where, 't': 1,
                 'src': 'MDOT'}
        near = [x for x in fed if meters(c, x['geometry']['coordinates']) < 400]
        if near and near[0]['properties'].get('p'):
            props['p'] = near[0]['properties']['p']
        out.append({'type': 'Feature', 'properties': props, 'geometry': {'type': 'Point', 'coordinates': c}})
    print('by type:', json.dumps(counts))
    print('with FHWA truck space counts: %d' % sum(1 for x in out if 'p' in x['properties']))
    if len(out) < 30:
        print('only %d points; keeping the old file' % len(out))
        return
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('wrote %s: %d points' % (OUT, len(out)))


if __name__ == '__main__':
    main()
