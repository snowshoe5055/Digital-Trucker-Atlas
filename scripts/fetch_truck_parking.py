"""FHWA truck parking sites (Jason's Law Truck Parking Survey), public domain (CC0), via BTS NTAD.

Public rest areas and private truck stops with long-term truck parking on the National Highway System, with
route, mile post and number of truck spots. No business names (the survey didn't publish them). Compiled 2019,
last updated by BTS in 2022, so it changes rarely: run by hand (.github/workflows/truck-parking.yml).
Writes data/truck-parking.geojson (points: s state, r route, m mile post, p truck spots, c municipality,
k rest|stop from the survey's rest-stop flag).
"""
import json
import time
import urllib.parse
import urllib.request

URL = ('https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/'
       'NTAD_Truck_Stop_Parking/FeatureServer/0/query')
OUT = 'data/truck-parking.geojson'


def get(params):
    req = urllib.request.Request(URL + '?' + urllib.parse.urlencode(params),
                                 headers={'User-Agent': 'Digital-Trucker-Atlas data job (one-off)'})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def main():
    feats, last = [], 0
    while True:
        data = get({'where': 'OBJECTID > %d' % last, 'outFields': '*', 'orderByFields': 'OBJECTID',
                    'outSR': '4326', 'f': 'geojson', 'resultRecordCount': 2000})
        got = data.get('features', [])
        if not got:
            break
        for f in got:
            p = f.get('properties') or {}
            last = max(last, p.get('OBJECTID') or 0)
            g = f.get('geometry')
            if not g:
                continue
            flag = str(p.get('nhs_rest_stop') or '').strip().lower()
            props = {'s': (p.get('state') or '').strip()}
            for key, field in (('r', 'highway_route'), ('m', 'mile_post'), ('c', 'municipality')):
                v = p.get(field)
                if v not in (None, '', ' '):
                    props[key] = str(v).strip()
            if p.get('number_of_spots') not in (None, ''):
                props['p'] = p['number_of_spots']
            props['k'] = 'rest' if flag in ('1', 'y', 'yes', 'true', 'rest stop', 'rest area') else 'stop'
            props['raw_flag'] = flag   # kept for the first check of what the survey's flag holds
            feats.append({'type': 'Feature', 'properties': props,
                          'geometry': {'type': 'Point', 'coordinates': [round(c, 5) for c in g['coordinates'][:2]]}})
        print('up to id %d: %d sites' % (last, len(feats)))
        time.sleep(1)
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' +
                ',\n'.join(json.dumps(x, separators=(',', ':')) for x in feats) + '\n]}\n')
    flags = {}
    for x in feats:
        flags[x['properties']['raw_flag']] = flags.get(x['properties']['raw_flag'], 0) + 1
    print('wrote %s: %d sites; rest-stop flag values: %s' % (OUT, len(feats), flags))


if __name__ == '__main__':
    main()
