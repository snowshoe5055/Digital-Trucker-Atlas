"""Tennessee: posted low-clearance signs from TDOT's statewide sign inventory.

Source: TDOT Division of Asset Management, "Flat Sheet Sign" inventory (signs on Interstates, state routes
and ramps, collected by LiDAR van), on TDOT's ArcGIS Online (geodata.tn.gov):
  https://services2.arcgis.com/nf3p7v7Zy4fTOh6M/arcgis/rest/services/Flat_Sheet_Sign/FeatureServer/0
Item license: "Classified for Public use, Open Data"; informational purposes only, no warranty. Credit TDOT.

Only signs AT a structure are kept, so a sign stands where the low bridge is, not a mile before it:
  W12-2   low clearance with arrows (mounted at the structure)
  W12-2A  low clearance text sign, only when mounted overhead (on the structure itself); roadside W12-2A signs
          are mostly advance warnings and are left out
The height is in COMMENTS as free text ("13_FT-6_IN", "10_FT 10_IN", "10 FT 5 IN"); "(CROSSROAD)" means the
sign faces the side road. Signs of the same height within 150 m are merged into one spot.
Writes data/tn-clearances.geojson (points: id, feet, route, county, cross). These are the POSTED heights.
No-truck (R5-2) and weight-limit (R12) signs are in the same inventory but mostly face side roads, so they
are counted in the report only.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

URL = 'https://services2.arcgis.com/nf3p7v7Zy4fTOh6M/arcgis/rest/services/Flat_Sheet_Sign/FeatureServer/0/query'
OUT = 'data/tn-clearances.geojson'
PAGE = 2000
MIN_SPOTS = 50          # fewer means a broken download: keep the old file
HEIGHT = re.compile(r'(\d{1,2})\s*[_ ]*\s*(?:FT|F|\')[\s_\-]*(?:(\d{1,2})\s*[_ ]*\s*(?:IN|"))?', re.I)
BARE = re.compile(r'^\s*(\d{1,2})\s*[-_ ]\s*(\d{1,2})\b')   # "13-8", "14 3": feet and inches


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
    raise RuntimeError('TDOT sign service did not answer')


def rows(where, fields):
    offset = 0
    while True:
        data = get({'where': where, 'outFields': fields, 'returnGeometry': 'false', 'orderByFields': 'OBJECTID',
                    'resultOffset': offset, 'resultRecordCount': PAGE, 'f': 'json'})
        feats = data.get('features', [])
        for f in feats:
            yield f.get('attributes') or {}
        if len(feats) < PAGE and not data.get('exceededTransferLimit'):
            return
        offset += len(feats)
        time.sleep(1)


def feet(text):
    m = HEIGHT.search(text or '') or BARE.search(text or '')
    if not m:
        return None
    ft, inch = int(m.group(1)), int(m.group(2) or 0)
    if not 7 <= ft <= 17 or inch > 11:
        return None
    return round(ft + inch / 12, 4)


def route_name(route):
    route = (route or '').strip()
    return re.sub(r'^([A-Z]+)0*(\d+)', r'\1 \2', route) if route else ''


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def main():
    counts = {}
    for code in ("MUTCD LIKE 'R5-2%'", "MUTCD LIKE 'R12%'"):
        data = get({'where': code, 'returnCountOnly': 'true', 'f': 'json'})
        counts[code] = data.get('count')
    print('other truck signs in the inventory (not drawn):', json.dumps(counts))
    fields = 'OBJECTID,MUTCD,COMMENTS,ROUTE,COUNTY_NAME,LOC_DESC,LATITUDE,LONGITUDE'
    kept, skipped, unread = [], {}, []
    for a in rows("MUTCD LIKE 'W12-2%'", fields):
        code = (a.get('MUTCD') or '').upper().strip()
        loc = (a.get('LOC_DESC') or '').strip()
        if code == 'W12-2A' and not loc.lower().startswith('overhead'):
            skipped['W12-2A roadside (advance)'] = skipped.get('W12-2A roadside (advance)', 0) + 1
            continue
        if code not in ('W12-2', 'W12-2A'):
            skipped[code] = skipped.get(code, 0) + 1
            continue
        h = feet(a.get('COMMENTS'))
        lat, lon = a.get('LATITUDE'), a.get('LONGITUDE')
        if h is None or not lat or not lon:
            unread.append(a.get('COMMENTS'))
            continue
        kept.append({'id': a.get('OBJECTID'), 'feet': h, 'c': [round(lon, 6), round(lat, 6)],
                     'route': route_name(a.get('ROUTE')), 'county': (a.get('COUNTY_NAME') or '').strip(),
                     'cross': 'CROSSROAD' in (a.get('COMMENTS') or '').upper()})
    print('low clearance signs at structures: %d; left out: %s' % (len(kept), json.dumps(skipped)))
    print('heights not readable: %d, e.g. %s' % (len(unread), json.dumps(unread[:10])))
    spots = []
    for s in kept:
        if any(o['feet'] == s['feet'] and meters(o['c'], s['c']) < 150 for o in spots):
            continue
        spots.append(s)
    print('after merging signs at the same structure: %d spots; under 13\' 6": %d'
          % (len(spots), sum(1 for s in spots if s['feet'] < 13.5)))
    if len(spots) < MIN_SPOTS:
        print('only %d spots; keeping the old file' % len(spots))
        return
    features = [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': s['c']},
                 'properties': {k: s[k] for k in ('id', 'feet', 'route', 'county', 'cross')}} for s in spots]
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('wrote %s' % OUT)


if __name__ == '__main__':
    main()
