"""Florida: FDOT truck lane restrictions, weigh stations and rest areas, and Tampa's truck routes.

Sources (public government data; FDOT and Tampa give it "as is", no warranty; credit the source):
  FDOT Truck Lane Restriction lines (signed "No trucks left lane" stretches on I-4, I-75, I-95, Turnpike):
    https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/Truck_Lane_Restriction_Line/FeatureServer/0
  FDOT Motor Carrier Size and Weight facilities (weigh stations, WIM sites):
    https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/MCSAW_Facilities/FeatureServer/0
  FDOT rest areas, welcome centers and service plazas:
    https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/FDOT_Facilities_Service/FeatureServer/0
  Florida's Turnpike service plazas:
    https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/Service_Plaza/FeatureServer/0
  City of Tampa truck routes ("Data on this system is public information and is generally available to copy
  or distribute", tampa.gov conditions of use):
    https://arcgis.tampagov.net/arcgis/rest/services/Transportation/TransportationViewer/MapServer/19

Writes data/fl-truck.geojson (lines: s fdot-lane|tampa, k lane|route|no|hazmat, n name, w where, d rule),
data/official-stops/FL-weigh.geojson and FL-rest.geojson (short keys of scripts/build_stops.py).
Each source keeps its last good file when a download fails or comes back thin.
"""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request

FDOT = 'https://services1.arcgis.com/O1JpcwDW8sjYuddV/ArcGIS/rest/services/'
LANES = FDOT + 'Truck_Lane_Restriction_Line/FeatureServer/0'
WEIGH = FDOT + 'MCSAW_Facilities/FeatureServer/0'
REST = FDOT + 'FDOT_Facilities_Service/FeatureServer/0'
PLAZAS = FDOT + 'Service_Plaza/FeatureServer/0'
TAMPA = 'https://arcgis.tampagov.net/arcgis/rest/services/Transportation/TransportationViewer/MapServer/19'
OUT = 'data/fl-truck.geojson'
STOPS = 'data/official-stops'
FEDERAL = 'data/truck-parking.geojson'
TAMPA_KINDS = {'truck route': ('route', 'City of Tampa truck route.'),
               'truck route - outside city': ('route', 'Truck route (outside Tampa city limits, as shown by the city).'),
               'no trucks allowed': ('no', 'No trucks allowed (City of Tampa).'),
               'no hazardous cargo': ('hazmat', 'No hazardous cargo (City of Tampa).')}


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                             headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('%s did not answer' % url)


def features(url, where='1=1'):
    """All features as (attributes, geometry in lon/lat), fetched by object id in chunks (works for
    MapServer and FeatureServer layers, with or without paging)."""
    ids = get(url + '/query', {'where': where, 'returnIdsOnly': 'true', 'f': 'json'}).get('objectIds') or []
    ids.sort()
    out = []
    for i in range(0, len(ids), 400):
        chunk = ids[i:i + 400]
        data = get(url + '/query', {'objectIds': ','.join(map(str, chunk)), 'outFields': '*', 'outSR': '4326',
                                    'returnGeometry': 'true', 'f': 'json'})
        for f in data.get('features', []):
            out.append((f.get('attributes') or {}, f.get('geometry') or {}))
        time.sleep(1)
    print('%s: %d features' % (url.split('/services/')[-1], len(out)))
    if out:
        print('  fields:', sorted(out[0][0]))
        print('  sample:', json.dumps(out[0][0], default=str)[:500])
    return out


def paths(geom):
    return [[[round(x, 5), round(y, 5)] for x, y, *_ in path] for path in geom.get('paths') or [] if len(path) >= 2]


def point(geom):
    if 'x' in geom and 'y' in geom and geom['x'] is not None:
        return [round(geom['x'], 5), round(geom['y'], 5)]
    return None


def pick(attrs, *names):
    low = {k.lower(): v for k, v in attrs.items()}
    for name in names:
        v = low.get(name.lower())
        if v not in (None, '', ' '):
            return str(v).strip()
    return ''


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def lane_rows():
    rows = []
    for a, g in features(LANES):
        rule = pick(a, 'Description') or 'Truck lane restriction'
        route = pick(a, 'RouteName')
        nb, sb = pick(a, 'NBBeginMM'), pick(a, 'SBBeginMM')
        where = ('mile %s to %s' % (nb, sb)) if nb and sb else ''
        for c in paths(g):
            rows.append({'s': 'fdot-lane', 'k': 'lane', 'n': route, 'w': where,
                         'd': rule + '. Signed by FDOT on this stretch; keep out of the restricted lane(s) except '
                                     'where signs allow.', 'c': c})
    return rows


def tampa_rows():
    rows, counts = [], {}
    for a, g in features(TAMPA):
        kind = (pick(a, 'ROUTETYPE') or '').lower()
        counts[kind] = counts.get(kind, 0) + 1
        if kind not in TAMPA_KINDS:
            continue
        k, rule = TAMPA_KINDS[kind]
        frm, to = pick(a, 'FROMSTREET'), pick(a, 'TOSTREET')
        where = 'Tampa' + ((', from %s to %s' % (frm, to)) if frm and to else '')
        for c in paths(g):
            rows.append({'s': 'tampa', 'k': k, 'n': pick(a, 'STREETNAME'), 'w': where, 'd': rule, 'c': c})
    print('  Tampa route types:', json.dumps(counts))
    return rows


def write_lines(rows, old):
    """Keep each source's old lines when its new download is thin."""
    mins = {'fdot-lane': 5, 'tampa': 500}
    out = []
    for s, minimum in mins.items():
        new = [r for r in rows if r['s'] == s]
        if len(new) >= minimum:
            out += [{'type': 'Feature', 'properties': {k: v for k, v in r.items() if k != 'c' and v},
                     'geometry': {'type': 'LineString', 'coordinates': r['c']}} for r in new]
            print('%s: %d lines' % (s, len(new)))
        else:
            kept = [f for f in old if f['properties'].get('s') == s]
            out += kept
            print('%s: only %d new lines, keeping %d from last time' % (s, len(new), len(kept)))
    if out:
        with open(OUT, 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
        print('wrote %s: %d lines, %.1f MB' % (OUT, len(out), os.path.getsize(OUT) / 1e6))


def stops():
    fed = [f for f in json.load(open(FEDERAL))['features'] if f['properties'].get('s') == 'FL'] \
        if os.path.exists(FEDERAL) else []

    def spaces(c, value):
        if value and value.isdigit() and int(value) > 0:
            return int(value)
        near = [x for x in fed if meters(c, x['geometry']['coordinates']) < 400]
        return near[0]['properties'].get('p') if near else None

    weigh, wtypes = [], {}
    for a, g in features(WEIGH):
        c = point(g)
        wtype = pick(a, 'Facility_Type')
        wtypes[wtype] = wtypes.get(wtype, 0) + 1
        # Virtual WIM sites are sensors in the road with no scale house or pull-off: not a station
        if not c or 'virtual' in wtype.lower():
            continue
        where = ' '.join(x for x in (pick(a, 'Roadway_Number'), pick(a, 'Direction')) if x)
        if pick(a, 'Mile_Marker'):
            where += ', mile ' + pick(a, 'Mile_Marker')
        if pick(a, 'Facility_Type'):
            where += ' (' + pick(a, 'Facility_Type') + ')'
        weigh.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c},
                      'properties': {'n': pick(a, 'Facility_Name') or 'Weigh station', 'd': where, 'src': 'FDOT'}})
    print('  FDOT weigh facility types:', json.dumps(wtypes))
    rest = []
    types = {}
    for a, g in features(REST):
        c = point(g)
        if not c:
            continue
        ftype = pick(a, 'Facility_Type') or 'Rest Area'
        types[ftype] = types.get(ftype, 0) + 1
        kind = 'plaza' if 'plaza' in ftype.lower() else 'rest'
        road = re.sub(r'^I\s*-?\s*(\d)', r'I-\1', pick(a, 'Interstate_Number'))
        where = ' '.join(x for x in (road, pick(a, 'Direction')) if x)
        if pick(a, 'Mile_Marker'):
            where += ', mile ' + pick(a, 'Mile_Marker')
        name = ' '.join(x for x in (road, ftype) if x)
        if pick(a, 'County', 'County_Name'):
            name += ' (%s County)' % pick(a, 'County', 'County_Name').title()
        props = {'k': kind, 'n': name, 'd': where, 't': 1, 'src': 'FDOT'}
        p = spaces(c, pick(a, 'Truck_RV_Parking_Spaces'))
        if p:
            props['p'] = p
        if kind == 'plaza' and 'Broward' in name and meters(c, [-80.18, 26.23]) < 100:
            c = [-80.1825, 26.227]   # FDOT's point is on the ramps 500 yards north of Pompano Service Plaza (checked on photos)
        rest.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c}, 'properties': props})
    print('  FDOT facility types:', json.dumps(types))
    for a, g in features(PLAZAS):
        c = point(g)
        if not c or any(meters(c, r['geometry']['coordinates']) < 400 for r in rest):
            continue
        where = "Florida's Turnpike" + (', mile ' + pick(a, 'MileMrk') if pick(a, 'MileMrk') else '')
        props = {'k': 'plaza', 'n': pick(a, 'FacilityNu') or 'Turnpike service plaza', 'd': where, 't': 1,
                 'src': "Florida's Turnpike"}
        p = spaces(c, '')
        if p:
            props['p'] = p
        rest.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c}, 'properties': props})
    os.makedirs(STOPS, exist_ok=True)
    for name, feats, minimum in (('FL-weigh', weigh, 20), ('FL-rest', rest, 40)):
        if len(feats) < minimum:
            print('%s: only %d points; keeping the old file' % (name, len(feats)))
            continue
        with open('%s/%s.geojson' % (STOPS, name), 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': feats}, f, separators=(',', ':'))
        print('wrote %s/%s.geojson: %d points (%d with truck spaces)'
              % (STOPS, name, len(feats), sum(1 for x in feats if x['properties'].get('p'))))


def main():
    import sys
    if sys.argv[1:] == ['stops']:   # run before build_stops.py
        stops()
        return
    old = json.load(open(OUT))['features'] if os.path.exists(OUT) else []
    rows = []
    for name, job in (('FDOT truck lane restrictions', lane_rows), ('Tampa truck routes', tampa_rows)):
        try:
            rows += job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
    write_lines(rows, old)


if __name__ == '__main__':
    main()
