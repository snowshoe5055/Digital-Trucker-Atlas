"""Massachusetts: measured bridge heights, posted and closed bridges.

Writes data/ma-clearances.geojson    f height in feet and inches as measured (inches, rounded down), road, over (the bridge on top), town;
                                       deck 1 = the height is on the bridge itself (truss, covered or double-deck bridge); sgn = lower sign read in Street View;
                                       w = the bridge's weight limit in words, closed, or check (no tons on the list)
       data/ma-truck.geojson         posted bridges: n road, o over, y town, a 2 axles, t 3 axles, b 5 axles (tons); g = one number for every truck;
                                       x 1 = weight limit with no tons on the list; c 1 = closed; s 1 = on a numbered route

Source: MassDOT Bridges layer (public domain, no promise that it is complete or right), refreshed from the state's bridge inspection system.
Heights are measured, in meters. On 265 of them with a mapped sign, the sign was usually 3 to 4 inches lower.
Railroad bridges over roads are not in the layer.
MassDOT shortens road names ("HWY BRDWL FER RD"); data/raw/ma-names.json has them written out (checked against OpenStreetMap road names).
Run offline: python scripts/fetch_massachusetts.py FOLDER (with bridges.geojson in it).
"""
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

URL = 'https://gis.massdot.state.ma.us/arcgis/rest/services/Roads/Bridges/FeatureServer/0'
FIELDS = ('OBJECTID,bridgeIdentificationNumber,bridgeDepartmentNumber,town,structureType,facilityCarried,featureIntersected,underClearanceM,referenceFeatureMinimum,'
          'minimumVerticalClearance,posted,postingSingle,posting2Axle,posting3Axle,posting5Axle,longitude,latitude')
LOW = 4.4197        # 14' 6"
POSTED = ('Posted For Load', 'Posted(Load/Capacity Restriction)')
# On the closed list only because of work next to them, open again, or replaced by a new bridge (checked December 2026)
NOT_CLOSED = {
    ('Boxborough', 'ST111 MASS AVE'), ('Boston', 'HWY W ROXBRY PKY'), ('Boston', 'HWY BERKELEY ST'), ('Taunton', 'HWY COUNTY ST'),
}
SIGNS = {('Salem', 'HWY PARALLEL ST'): 103}      # read in Street View: 8' 7", July 2025
SHORT = {'RD': 'Road', 'ST': 'Street', 'AVE': 'Avenue', 'AV': 'Avenue', 'DR': 'Drive', 'PKWY': 'Parkway', 'LN': 'Lane', 'BRK': 'Brook', 'RIV': 'River', 'BLVD': 'Boulevard',
         'HWY': 'Highway', 'TNPK': 'Turnpike', 'N': 'North', 'S': 'South', 'E': 'East', 'W': 'West'}
WAY = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}
NAMES = json.load(open('data/raw/ma-names.json'))
ROAD = re.compile(r'(HWY|COMB|ST ?\d|US ?\d|I ?\d)')


def ask(q):
    for turn in range(4):
        try:
            page = json.load(urllib.request.urlopen(urllib.request.Request(URL + '/query', urllib.parse.urlencode(q).encode(), {'User-Agent': 'Digital Trucker Atlas'}), timeout=180))
            if 'error' in page:
                raise RuntimeError(str(page)[:200])
            return page
        except Exception:
            if turn == 3:
                raise
            time.sleep(15)


def get():
    if len(sys.argv) > 1:
        return json.load(open(sys.argv[1] + '/bridges.geojson'))['features']
    ids = sorted(ask({'where': '1=1', 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or [])
    out = []
    for i in range(0, len(ids), 500):
        out += ask({'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': FIELDS, 'outSR': 4326, 'geometryPrecision': 6, 'f': 'geojson'})['features']
    if len(out) != len(ids):
        raise RuntimeError('%d of %d bridges' % (len(out), len(ids)))
    return out


def tidy(text):
    return ' '.join((text or '').split())


def plain(town, text, new):
    """The road's name: from the checked list, or MassDOT's own words written out as well as we can"""
    if town + '|' + text in NAMES:
        return NAMES[town + '|' + text]
    new.add(town + '|' + text)
    if text.startswith('RR'):
        return 'the railroad'
    refs = [{'I': 'I-', 'US': 'US ', 'ST': 'MA '}[a] + b + (c or '') for a, b, c in re.findall(r'\b(I|US|ST) ?(\d+)(?: (A)\b)?', text)]
    rest = re.sub(r'\b(I|US|ST) ?\d+( A\b)?|^(HWY|COMB|OTHER|TR|WATER)\b', ' ', text).replace('/', ' ')
    way = [WAY[w] for w in rest.split() if w in WAY]
    rest = ' '.join(SHORT.get(w, w.capitalize()) for w in rest.split() if w not in WAY)
    name = ' and '.join(refs) + (' (' + rest + ')' if refs and rest else rest)
    return ' '.join([name or 'a road'] + way[:1])


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0


def main():
    rows, heights, bridges, new = get(), [], [], set()
    if len(rows) < 7500:
        raise RuntimeError('only %d bridges' % len(rows))
    for f in rows:
        p = f['properties']
        at = (f.get('geometry') or {}).get('coordinates') or [number(p['longitude']), number(p['latitude'])]
        if not (-73.6 < at[0] < -69.8 and 41.2 < at[1] < 42.95):
            continue
        at = [round(at[0], 6), round(at[1], 6)]
        town, top, below = tidy(p['town']), tidy(p['facilityCarried']), tidy(p['featureIntersected'])
        status, code = p['posted'] or '', p['bridgeDepartmentNumber'] + '-' + p['bridgeIdentificationNumber']
        if status.startswith('New Structure'):
            continue
        under, deck = number(p['underClearanceM']), number(p['minimumVerticalClearance'])
        base = {'id': code, 'town': town}
        if p['referenceFeatureMinimum'] == 'H' and 1.8 < under <= LOW and ROAD.match(below) and 'PARKING LOT' not in below:
            inches = math.floor(under * 39.3701 + 0.02)
            sign = SIGNS.get((town, below), 0)
            heights.append((at, dict(base, inches=inches, road=plain(town, below, new), over=plain(town, top, new), **({'sgn': sign} if 0 < sign < inches else {}))))
        # a slab or culvert has nothing overhead, so a height there is a slip in the list
        if 2.4 < deck <= LOW and ROAD.match(top) and not re.match(r'Slab|Culvert', p['structureType'] or ''):
            heights.append((at, dict(base, id=code + '-deck', inches=math.floor(deck * 39.3701 + 0.02), road=plain(town, top, new), over=plain(town, below, new), deck=1)))
        if not ROAD.match(top) or status not in POSTED + ('Closed',):
            continue
        # the interstates on the closed list are bridges being replaced with traffic moved over, not closed roads
        if status == 'Closed' and (re.match(r'I ?\d', top) or (town, top) in NOT_CLOSED):
            continue
        q = {'n': plain(town, top, new), 'o': plain(town, below, new), 'y': town, 's': 1 if re.match(r'(ST|US|I) ?\d', top) else 0}
        if status == 'Closed':
            q['c'] = 1
        else:
            one, a, t, b = [int(number(p[k])) for k in ('postingSingle', 'posting2Axle', 'posting3Axle', 'posting5Axle')]
            if a or t or b:
                q.update(a=a, t=t, b=b)
            elif one:
                q['g'] = one
            else:
                q['x'] = 1
        bridges.append((at, q))
    # the height sign on the map covers the bridge's dot, so its popup says the weight limit too
    limits = {tuple(at): q for at, q in bridges}
    for at, q in heights:
        b = limits.get(tuple(at))
        if b:
            q['w'] = 'closed' if 'c' in b else 'check' if 'x' in b else '%d tons for every truck' % b['g'] if 'g' in b else ', '.join(
                '%d axles %d tons' % (n, b[k]) for n, k in ((2, 'a'), (3, 't'), (5, 'b')) if b[k])
    signs, posted, closed = len(heights), sum('c' not in q for _, q in bridges), sum('c' in q for _, q in bridges)
    print('%d low heights (%d on the bridge itself), %d posted, %d closed, %d new names' % (signs, sum('deck' in q for _, q in heights), posted, closed, len(new)), sorted(new)[:20])
    if signs < 450 or posted < 350 or closed < 30 or len(new) > 250:
        raise RuntimeError('too few or too many: the layer may have changed')
    for name, items in (('ma-clearances', heights), ('ma-truck', bridges)):
        items.sort(key=lambda x: (x[0], json.dumps(x[1], sort_keys=True)))
        with open('data/%s.geojson' % name, 'w') as out:
            json.dump({'type': 'FeatureCollection', 'features': [
                {'type': 'Feature', 'properties': {k: v for k, v in q.items() if v not in ('', 0, None)}, 'geometry': {'type': 'Point', 'coordinates': at}} for at, q in items]},
                out, ensure_ascii=False, separators=(',', ':'))


if __name__ == '__main__':
    main()
