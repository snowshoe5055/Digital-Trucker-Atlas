"""Arkansas: ARDOT weight-restricted highways, posted bridges, truck signs and posted low clearances.

All from ARDOT's public map server, https://gis.ardot.gov/referenced/rest/services :
1. Maintenance_PAV/Weight_Restriction/MapServer/11   highways posted below 80,000 lb (0 = no trucks allowed)
2. BridgeOperations/Bridges_WeightRestrictions/FeatureServer/0   weight-restricted and closed bridges, state,
   county and city, with the tons on the sign: a25 = truck with 2-5 axles, a6 = truck with 6 or more axles,
   TruckTrailer = truck and trailer (tractor-trailer), Dual = truck with two trailers. "Actual" is the sign
   as found; BEG and END are the signs at each end of the bridge. The lowest one is used. Where those are
   empty (mostly county and city bridges) ARDOT's posting trucks are used: Code4 = 3 axles, Code9 = 4 axles,
   Code5 = 5 axles (ardot.gov/news/22-281). Bridges posted only for emergency vehicles (EV) are left out.
   BridgeOperations/PublicBridgeDashboard/FeatureServer/0   the road and creek names for those bridges
3. TPP_GISMapping/Signs_Public/FeatureServer/3   state highway sign inventory (2019 on): no-truck (R5-2),
   truck route (R14-1) and no-hazmat (R14-3) signs; low clearance signs (W12-2, W12-2A): overhead ones
   hang on the low bridge. Roadside ones are warnings, shown where
   the sign stands (halfway between two signs was tried and was wrong). at = over|sign|seen. Weight signs (R12) are skipped:
   they repeat 1 and 2.

ARDOT gives no license on the server. Its metadata for the same highway data (gis.arkansas.gov) lets others
use it with credit to the Arkansas Department of Transportation and U.S. DOT, as is, for information only.

Writes data/ar-truck.geojson: lines k=hwy (w pounds, r route, e effective date), points k=bridge
(n road, x crossing, l location, c county, s1/s6/tt/dd or c3/c4/c5 tons, shut), points k=sign (kind no|route|haz, x text, r road).
Writes data/ar-clearances.geojson: points id, feet, route, at.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

BASE = 'https://gis.ardot.gov/referenced/rest/services/'
HIGHWAYS = BASE + 'Maintenance_PAV/Weight_Restriction/MapServer/11/query'
BRIDGES = BASE + 'BridgeOperations/Bridges_WeightRestrictions/FeatureServer/0/query'
NAMES = BASE + 'BridgeOperations/PublicBridgeDashboard/FeatureServer/0/query'
SIGNS = BASE + 'TPP_GISMapping/Signs_Public/FeatureServer/3/query'
OUT = 'data/ar-truck.geojson'
CLEAR = 'data/ar-clearances.geojson'
MIN = {'hwy': 80, 'bridge': 700, 'sign': 300, 'clear': 15}   # fewer means a broken download: keep the old ones
BOX = (-94.8, 32.9, -89.5, 36.7)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
TYPES = {'1': 'I-', '2': 'US ', '3': 'AR '}
HEIGHT = re.compile(r"(\d{1,2})\s*(?:FT|FEET|F|'|-)?[\s\-]*(?:(\d{1,2})\s*(?:IN|\"|''|$))?", re.I)


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(url, where, fields, order, geometry=True, page=1000, extra=None):
    offset = 0
    while True:
        params = {'where': where, 'outFields': fields, 'outSR': '4326', 'orderByFields': order, 'f': 'geojson',
                  'returnGeometry': 'true' if geometry else 'false',
                  'resultOffset': offset, 'resultRecordCount': page}
        params.update(extra or {})
        data = get(url, params)
        got = data.get('features', [])
        for f in got:
            yield f.get('properties') or {}, f.get('geometry')
        more = data.get('exceededTransferLimit') or (data.get('properties') or {}).get('exceededTransferLimit')
        if not got or (len(got) < page and not more):
            return
        offset += len(got)
        time.sleep(1)


def tidy(v):
    text = ' '.join(str(v).split()) if v not in (None, '', '<Null>') else ''
    return '' if text.upper() in ('N/A', 'NONE', 'NULL', 'UNKNOWN', 'DEPRECATED', 'UNABLE TO READ') else text


def rnd(coords):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0], 5), round(coords[1], 5)]
    return [rnd(c) for c in coords]


def inside(c):
    return BOX[0] < c[0] < BOX[2] and BOX[1] < c[1] < BOX[3]


def feature(kind, geometry, coords, props):
    clean = {'k': kind}
    clean.update({k: v for k, v in props.items() if v not in (None, '')})
    return {'type': 'Feature', 'geometry': {'type': geometry, 'coordinates': coords}, 'properties': clean}


def highways():
    feats = []
    fields = 'OBJECTID,Current_Weight_Limit,Effective_Date,Route,Type_Route'
    for p, g in rows(HIGHWAYS, '1=1', fields, 'OBJECTID', extra={'maxAllowableOffset': '0.00005'}):
        limit = p.get('Current_Weight_Limit')
        if not g or limit is None or limit >= 80000 or not g.get('coordinates'):
            continue
        route = tidy(p.get('Route'))
        name = TYPES.get(tidy(p.get('Type_Route')), 'Highway ') + route if route else ''
        feats.append(feature('hwy', g['type'], rnd(g['coordinates']),
                             {'w': int(limit), 'r': name, 'e': tidy(p.get('Effective_Date'))}))
    return feats


INTERSTATES = {'30', '40', '55', '430', '440', '530', '540', '555', '630'}
US = {'61', '62', '63', '64', '65', '67', '70', '71', '79', '82', '165', '167', '270', '271', '278', '371', '412', '425'}


def road(number, c):
    """The sign inventory gives only the number. 49 is I-49 in the west and US 49 in the east; 59 is both US and AR."""
    number = tidy(number)
    if number in INTERSTATES or (number == '49' and c[0] < -93):
        return 'I-' + number
    if number in US or number == '49':
        return 'US ' + number
    if number.isdigit():
        return ('Highway ' if number == '59' or int(number) >= 600 else 'AR ') + number
    return ''


def tons(p, base):
    found = []
    for name in ('%sActual' % base, '%sBEG' % base, '%sBeg' % base, '%sEND' % base, base):
        try:
            value = float(p.get(name))
        except (TypeError, ValueError):
            continue
        if 0 < value <= 60:
            found.append(value)
    return int(math.floor(min(found))) if found else None


def road_from_id(road_id):
    parts = str(road_id or '').split('x')
    return 'Highway ' + parts[1] if len(parts) > 2 and parts[1].isdigit() else ''


def bridges():
    where = ("DeletedStatus='Not Deleted' AND Status='Active Bridge' AND "
             "SNBIPostingStatus IN ('Weight Restricted','Closed to Traffic')")
    names = {}
    for p, _ in rows(NAMES, '1=1', 'ID,StructureNumber,Route,FeaturesIntersected,FeatureName,Location', 'ID',
                     geometry=False, page=2000):
        names.setdefault(tidy(p.get('StructureNumber')), p)
    print('  bridge names: %d' % len(names))
    fields = ('ID,StructureNumber,SNBIPostingStatus,RecordType,ARNOLD,County,PlaceCode,a25Actual,a25BEG,a25END,'
              'a6Actual,a6Beg,a6END,TruckTrailerActual,TruckTrailerBEG,TruckTrailerEND,DualActual,DualBEG,DualEND,'
              'Code4,Code9,Code5,EV2,EV3,EVGrossActual,EVSingleAxleActual,EVTandemActual')
    feats, seen, ev_only = [], set(), 0
    for p, g in rows(BRIDGES, where, fields, 'ID'):
        number = tidy(p.get('StructureNumber'))
        # a bridge can have a second record for the road under it: one dot is enough
        if not g or number in seen or 'under' in tidy(p.get('RecordType')).lower():
            continue
        c = rnd(g['coordinates'])
        if not inside(c):
            continue
        seen.add(number)
        shut = p.get('SNBIPostingStatus') == 'Closed to Traffic'
        limits = {'s1': tons(p, 'a25'), 's6': tons(p, 'a6'), 'tt': tons(p, 'TruckTrailer'), 'dd': tons(p, 'Dual')}
        if not any(limits.values()):
            # ARDOT's legal weights for these trucks are 45,000, 62,000 and 80,000 lb: a number that high is no limit
            limits = {k: t if t and t < legal else None for k, t, legal in (
                ('c3', tons(p, 'Code4'), 22.5), ('c4', tons(p, 'Code9'), 31), ('c5', tons(p, 'Code5'), 40))}
        if not shut and not any(limits.values()) and any(
                tidy(p.get(k)) for k in ('EV2', 'EV3', 'EVGrossActual', 'EVSingleAxleActual', 'EVTandemActual')):
            ev_only += 1
            continue
        more = names.get(number, {})
        feats.append(feature('bridge', 'Point', c, {
            'n': tidy(more.get('FeatureName')) or tidy(more.get('Route')) or road_from_id(p.get('ARNOLD')),
            'x': tidy(more.get('FeaturesIntersected')), 'l': tidy(more.get('Location')),
            'c': tidy(p.get('County')), 'id': number,
            **limits, 'shut': 1 if shut else None}))
    print('  posted only for emergency vehicles, left out: %d' % ev_only)
    return feats


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, (a[1] - b[1]) * 110540)


def signs():
    fields = 'OBJECTID,MUTCDCode,SignText,AH_Route'
    kinds = {'R5-2': 'no', 'R14-1': 'route', 'R14-3': 'haz'}
    spots = []
    where = "MUTCDCode LIKE 'R5-2%' OR MUTCDCode IN ('R14-1','R14-3')"
    for p, g in rows(SIGNS, where, fields, 'OBJECTID'):
        if not g:
            continue
        c = rnd(g['coordinates'])
        kind = next((v for k, v in kinds.items() if tidy(p.get('MUTCDCode')).startswith(k)), None)
        if not kind or not inside(c):
            continue
        if kind == 'no' and re.search(r'PARK|U.?TURN', tidy(p.get('SignText')).upper()):
            continue   # no truck parking, no U turns
        # the symbol sign and its plaque share a post; signs for both directions stand across the road
        spot = next((s for s in spots if s['kind'] == kind and abs(s['c'][1] - c[1]) < 0.0004 and
                     meters(s['c'], c) < 30), None)
        if spot is None:
            spot = {'kind': kind, 'c': c, 'x': [], 'r': tidy(p.get('AH_Route'))}
            spots.append(spot)
        text = tidy(p.get('SignText'))
        if text and text not in spot['x']:
            spot['x'].append(text)
    return [feature('sign', 'Point', s['c'], {'kind': s['kind'], 'x': ' / '.join(s['x'])[:160],
                                              'r': road(s['r'], s['c'])}) for s in spots]


def feet(text):
    m = HEIGHT.search(text or '')
    if not m:
        return None
    ft, inch = int(m.group(1)), int(m.group(2) or 0)
    if not 7 <= ft <= 17 or inch > 11:
        return None
    return round(ft + inch / 12, 4)


# Low bridges found near ARDOT's roadside warning signs (Dec 27, 2026) with OpenStreetMap, USGS photos and the
# federal bridge list. The height is the one on the signs, which these replace (id, place, (feet, inches), road, what is overhead).
# Camden and Trumann were confirmed by the atlas owner.
BRIDGES_SEEN = [
    ('camden', (-92.82018, 33.60663), (12, 8), 'AR 7', 'Railroad bridge'),
    ('trumann', (-90.5101, 35.67836), (9, 6), 'AR 69', 'Railroad bridge'),
    ('morrilton-cherokee', (-92.75041, 35.1537), (9, 5), 'South Cherokee Street', 'Railroad bridge'),
    ('turrell', (-90.2543, 35.36531), (11, 1), 'AR 42', 'Railroad bridge'),
    ('rison', (-92.19593, 33.9555), (12, 6), '2nd Street', 'AR 35 bridge'),
    ('blytheville-arch', (-89.89823, 35.99958), (12, 8), 'US 61', 'Concrete arch'),
    ('morrilton-cedar', (-92.75383, 35.15479), (13, 0), 'South Cedar Street', 'Railroad bridge'),
    ('garland', (-93.71775, 33.36933), (13, 5), 'AR 134', 'Railroad bridge'),
    ('fort-smith-y', (-94.42834, 35.35974), (13, 6), 'South Y Street', 'Railroad bridge'),
    ('camden-79b', (-92.82704, 33.58787), (13, 8), 'US 79B', 'Railroad bridge'),
    ('forrest-city', (-90.79957, 35.00339), (14, 1), 'US 70', 'Railroad bridge'),
    ('wynne', (-90.78658, 35.22488), (14, 2), 'AR 1', 'Railroad bridge'),
    ('west-memphis', (-90.11003, 35.142), (14, 2), 'Bridgeport Road', 'I-55 bridge'),
    ('old-cove', (-93.06949, 35.2678), (14, 3), 'Old Cove Road', 'I-40 bridge'),
    ('buckner', (-93.40029, 33.3542), (14, 6), 'US 82', 'Railroad bridge'),
    ('pine-bluff-5th', (-92.00278, 34.22485), (14, 7), 'AR 190', 'Walkway between buildings'),
    ('knoxville', (-93.31509, 35.34279), (14, 7), 'AR 359', 'I-40 bridge'),
    ('cr-512', (-90.52031, 35.12816), (14, 7), 'County Road 512', 'I-40 bridge'),
    ('old-warren', (-92.04109, 34.18129), (14, 7), 'Old Warren Road', 'I-530 bridge'),
    ('ar-50', (-90.72131, 35.03519), (14, 8), 'AR 50', 'I-40 bridge'),
    ('ar-162', (-94.32002, 35.43616), (14, 10), 'AR 162', 'I-540 bridge'),
    ('alma', (-94.22598, 35.48918), (14, 10), 'US 71', 'I-40 bridge'),
    ('camden-lincoln', (-92.8294, 33.56893), (14, 10), 'US 79', 'Lincoln Drive bridge'),
    ('camden-79-7', (-92.82776, 33.56886), (14, 10), 'US 79', 'AR 7 bridge'),
    ('fordyce', (-92.46766, 33.79117), (15, 3), 'US 79', 'US 167 bridge'),
    ('hope', (-93.59697, 33.668), (15, 3), 'US 278B', 'Railroad bridge'),
    ('cotter', (-92.52018, 36.27055), (15, 5), 'AR 345', 'Railroad bridge'),
    ('pine-bluff-7th', (-92.07517, 34.22306), (15, 5), 'West 7th Avenue', 'I-530 bridge'),
    ('ar-32', (-93.91872, 33.70945), (15, 6), 'AR 32', 'Railroad bridge'),
    ('marked-tree', (-90.40903, 35.52473), (15, 7), 'AR 308', 'Railroad bridge'),
    ('pine-bluff-79b', (-92.0601, 34.19332), (16, 0), 'US 79B', 'I-530 bridge'),
]
# Signs for a bridge that is gone: the AR 289 steel truss over English Creek was replaced in 2020 (place, meters)
BRIDGES_GONE = [((-91.5670, 36.4457), 400)]


def clearances():
    over, side, unread = [], [], []
    for p, g in rows(SIGNS, "MUTCDCode LIKE 'W12-2%'", 'OBJECTID,MUTCDCode,SignText,AH_Route,SideOfRoad', 'OBJECTID'):
        height = feet(tidy(p.get('SignText')))
        if height is None or not g or not inside(g['coordinates']):
            unread.append(tidy(p.get('SignText')))
            continue
        c = rnd(g['coordinates'])
        number = tidy(p.get('AH_Route'))
        s = {'c': c, 'feet': height, 'number': number, 'route': road(number, c), 'id': p.get('OBJECTID')}
        overhead = tidy(p.get('SideOfRoad')).lower() == 'overhead'
        # 7' 6" and the like on an Interstate is a sign for a side lot, not the highway
        if height < (13 if s['route'].startswith('I-') else 9):
            continue
        near = over if overhead else side
        if any(o['feet'] == height and meters(o['c'], c) < 40 for o in near):
            continue
        near.append(s)
    # a roadside warning for a low spot that has its own overhead sign adds nothing
    side = [s for s in side if not any(abs(o['feet'] - s['feet']) < 0.26 and meters(o['c'], s['c']) < 1200 for o in over)]
    seen = [{'c': list(c), 'feet': round(ft + inch / 12, 4), 'route': road_name, 'id': i, 'at': 'seen', 'what': what}
            for i, c, (ft, inch), road_name, what in BRIDGES_SEEN]
    side = [s for s in side if not any(abs(s['feet'] - b['feet']) < 0.35 and meters(s['c'], b['c']) < 1100 for b in seen)]
    over, side = ([s for s in part if not any(meters(s['c'], c) < far for c, far in BRIDGES_GONE)] for part in (over, side))
    out = [dict(s, at='over') for s in over] + [dict(s, at='sign') for s in side]
    out += seen
    print('  overhead %d, roadside warning signs %d; no readable height: %s' % (len(over), len(side), unread))
    return [{'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': s['c']},
             'properties': {k: s[k] for k in ('id', 'feet', 'route', 'at', 'what') if k in s}} for s in out]


def load(path):
    try:
        with open(path) as f:
            return json.load(f).get('features', [])
    except (OSError, ValueError):
        return []


def save(path, feats):
    with open(path, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': feats}, f, separators=(',', ':'))
    print('wrote %s (%d features)' % (path, len(feats)))


def main():
    old = {'clear': load(CLEAR)}
    for f in load(OUT):
        old.setdefault(f['properties'].get('k'), []).append(f)
    parts, broken = {}, False
    for kind, fn in (('hwy', highways), ('bridge', bridges), ('sign', signs), ('clear', clearances)):
        try:
            got = fn()
        except Exception as err:
            print('%s download failed: %s' % (kind, err))
            got = []
        print('%s: %d' % (kind, len(got)))
        if len(got) < MIN[kind]:
            print('  too few; keeping the old %d' % len(old.get(kind, [])))
            got, broken = old.get(kind, []), True
        parts[kind] = got
    limits = {}
    for f in parts['hwy']:
        limits[f['properties']['w']] = limits.get(f['properties']['w'], 0) + 1
    print('highways by limit:', json.dumps(limits, sort_keys=True))
    known = [f for f in parts['bridge'] if any(k in f['properties'] for k in ('s1', 's6', 'tt', 'dd', 'c3', 'c4', 'c5'))]
    print('bridges: %d closed, %d with tons, %d without' % (
        sum(1 for f in parts['bridge'] if f['properties'].get('shut')), len(known), len(parts['bridge']) - len(known)))
    if parts['hwy'] or parts['bridge'] or parts['sign']:
        save(OUT, parts['hwy'] + parts['bridge'] + parts['sign'])
    if parts['clear']:
        save(CLEAR, parts['clear'])
    if broken:
        raise SystemExit('some Arkansas downloads failed; the old data was kept')


if __name__ == '__main__':
    main()
