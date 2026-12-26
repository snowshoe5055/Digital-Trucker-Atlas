"""Louisiana: DOTD posted bridges (with the tons on the sign), New Orleans truck routes, Baton Rouge truck signs.

1. DOTD Posted Bridges (the map behind DOTD's "Posted Bridges / Designated Highway Map"):
     https://gis.dotd.la.gov/gdw/rest/services/PostedBridges/Posted_Bridges/FeatureServer  (layers 1-9)
   Each layer is one posting category from DOTD's EDSM I.1.1.8 (Table 1):
     Closed (R11-2); 3 Tons / 5 Tons (R12-1, every vehicle); "10-15 Tons" ... "35-44 Tons" (R12-5:
     first number = single unit truck, second = combination truck, e.g. tractor-semitrailer).
   Regulatory signs (black on white) are ticketed; advisory signs (black on yellow) are the driver's call
   (LAC 73:I.504). DOTD gives no license; it is public information from a state agency (La. R.S. 44:1).
2. New Orleans truck routes, City Code Sec. 154-1561 (Ordinance 33,107, Sept 17 2020), city GIS:
     https://maps.nola.gov/server/rest/services/Streets/Transportation/MapServer/1
   Trucks over 5 tons (body and load) must stay on these streets except the shortest way to or from a stop.
3. Baton Rouge / East Baton Rouge Parish traffic sign inventory (Open Data BR, public):
     https://data.brla.gov/resource/twhu-tihc.json
   No-truck signs (R5-2), weight limit signs (R12) and low clearance signs (W12); plaques such as
   "OVER 7.5 TONS GVWR" at the same post are merged into one spot.

Writes data/la-truck.geojson: points k=bridge (post, n, c carried, x crossing, l location, id),
points k=sign (t sign, x text, r road), lines k=route (n street name).
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

BRIDGES = 'https://gis.dotd.la.gov/gdw/rest/services/PostedBridges/Posted_Bridges/FeatureServer'
NOLA = 'https://maps.nola.gov/server/rest/services/Streets/Transportation/MapServer/1/query'
BR_SIGNS = 'https://data.brla.gov/resource/twhu-tihc.json'
OUT = 'data/la-truck.geojson'
MIN = {'bridge': 1000, 'route': 100, 'sign': 50}   # fewer means a broken download: keep the old file
TRUCKY = re.compile(r'\bTONS?\b|\bTRUCKS?\b|\bGVWR?\b', re.I)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if isinstance(data, dict) and 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '', '<Null>') else ''


def rnd(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 5), round(coords[1], 5)]
    return [rnd(c) for c in coords]


def bridges():
    feats = []
    info = get(BRIDGES, {'f': 'json'})
    for layer in info.get('layers', []):
        name = layer.get('name', '')
        if 'Ton' not in name and name != 'Closed':
            continue
        offset = 0
        while True:
            data = get('%s/%s/query' % (BRIDGES, layer['id']), {
                'where': '1=1', 'outSR': '4326', 'f': 'geojson', 'resultOffset': offset, 'resultRecordCount': 1000,
                'outFields': 'StructureNumber,RecallNumber,BridgeName,FacilityCarried,FeatureIntersected,Location,'
                             'PostedLoadLimit,ChiefEngineerOrderLimit,BridgePosting,OpenPostedClosed'})
            got = data.get('features', [])
            for f in got:
                g = f.get('geometry')
                if not g or g.get('type') != 'Point':
                    continue
                p = f.get('properties') or {}
                props = {'k': 'bridge', 'post': name, 'n': tidy(p.get('BridgeName')),
                         'c': tidy(p.get('FacilityCarried')), 'x': tidy(p.get('FeatureIntersected')),
                         'l': tidy(p.get('Location')), 'id': tidy(p.get('RecallNumber') or p.get('StructureNumber'))}
                feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': rnd(g['coordinates'])},
                              'properties': {k: v for k, v in props.items() if v}})
            if len(got) < 1000 and not data.get('exceededTransferLimit'):
                break
            offset += len(got)
            time.sleep(1)
        print('  %s: %d so far' % (name, len(feats)))
    return feats


def nola_routes():
    feats, offset = [], 0
    while True:
        data = get(NOLA, {'where': '1=1', 'outFields': 'FULLNAME', 'outSR': '4326', 'f': 'geojson',
                          'resultOffset': offset, 'resultRecordCount': 2000})
        got = data.get('features', [])
        for f in got:
            g = f.get('geometry')
            if not g or g.get('type') not in ('LineString', 'MultiLineString'):
                continue
            name = tidy((f.get('properties') or {}).get('FULLNAME')).title()
            feats.append({'type': 'Feature', 'geometry': {'type': g['type'], 'coordinates': rnd(g['coordinates'])},
                          'properties': {'k': 'route', 'n': name} if name else {'k': 'route'}})
        if len(got) < 2000 and not data.get('exceededTransferLimit'):
            break
        offset += len(got)
        time.sleep(1)
    return feats


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, (a[1] - b[1]) * 110540)


def br_signs():
    where = ("mutcdcode like 'R5-2%' OR mutcdcode like 'R12%' OR mutcdcode like 'W12%' OR "
             "upper(signtext) like '%TON%' OR upper(mutcdname) like '%TRUCK%'")
    rows = get(BR_SIGNS, {'$where': where, '$limit': 50000,
                          '$select': 'idmutcdsig,route,mutcdname,mutcdcode,signtext,latitude,longitude'})
    print('  Baton Rouge sign rows: %d' % len(rows))
    spots = []
    for r in rows:
        try:
            c = [round(float(r['longitude']), 5), round(float(r['latitude']), 5)]
        except (KeyError, TypeError, ValueError):
            continue
        if not (-92 < c[0] < -90.5 and 30 < c[1] < 31):
            continue
        code = tidy(r.get('mutcdcode')).upper()
        name = tidy(r.get('mutcdname'))
        text = tidy(r.get('signtext'))
        # the text filter also catches words like BUTTON or WASHINGTON: keep only real truck signs
        if not (code.startswith(('R5-2', 'R12', 'W12')) or TRUCKY.search(name + ' ' + text)):
            continue
        spot = next((s for s in spots if meters(s['c'], c) < 15), None)
        if spot is None:
            spot = {'c': c, 't': [], 'x': [], 'r': tidy(r.get('route')).title()}
            spots.append(spot)
        if name and name not in spot['t']:
            spot['t'].append(name)
        if text and text not in spot['x'] and text.upper() != name.upper():
            spot['x'].append(text)
        spot.setdefault('codes', set()).add(code)
    feats = []
    for s in spots:
        codes = s['codes']
        # a plaque alone (e.g. "OVER 7.5 TONS GVWR" with no no-truck sign) still marks a truck limit
        props = {'k': 'sign', 't': ' + '.join(s['t'])[:120], 'x': ' / '.join(s['x'])[:160], 'r': s['r'],
                 'kind': 'clear' if any(c.startswith('W12') for c in codes) else
                         'weight' if any(c.startswith('R12') for c in codes) else 'no'}
        feats.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': s['c']},
                      'properties': {k: v for k, v in props.items() if v}})
    return feats


def main():
    old = {}
    try:
        with open(OUT) as f:
            for feat in json.load(f).get('features', []):
                old.setdefault(feat['properties'].get('k'), []).append(feat)
    except (OSError, ValueError):
        pass
    parts = {}
    for kind, fn in (('bridge', bridges), ('route', nola_routes), ('sign', br_signs)):
        try:
            got = fn()
        except Exception as err:
            print('%s download failed: %s' % (kind, err))
            got = []
        print('%s: %d' % (kind, len(got)))
        if len(got) < MIN[kind]:
            print('  too few; keeping the old %d' % len(old.get(kind, [])))
            got = old.get(kind, [])
        parts[kind] = got
    counts = {}
    for f in parts['bridge']:
        counts[f['properties']['post']] = counts.get(f['properties']['post'], 0) + 1
    print('posted bridges by category:', json.dumps(counts, sort_keys=True))
    features = parts['route'] + parts['bridge'] + parts['sign']
    if not features:
        raise SystemExit('nothing downloaded')
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('wrote %s (%d features)' % (OUT, len(features)))


if __name__ == '__main__':
    main()
