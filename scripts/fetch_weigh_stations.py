"""Weigh stations (truck scales, ports of entry, inspection stations) across the US, from OpenStreetMap.

There is no official national list: FMCSA and FHWA publish none, and the federal "Weigh-in-Motion" dataset is
traffic-counting sensors in the pavement, not the scales trucks pull into. OpenStreetMap marks weigh stations
with these tags, so this asks for them in ONE light Overpass request for the whole country:
  - service=weigh_station   the ramp/road through a highway weigh station (the most reliable US tag)
  - amenity=weighbridge     a truck scale (also used for quarry, farm and landfill scales, so these are
                            kept only if named like a highway station or close to a weigh_station road)
  - highway=weigh_station   an older, rarer tag for the same thing
(A search by name would catch a few more but is heavy on the shared server, so it's left out.)
Pieces closer than about 400 m are merged into one station. Location only: open/closed status is not public data.

Writes data/weigh-stations.geojson (points: n name, s state, d direction if tagged, o operator, k kind)
and data/raw/weigh-stations-report.txt (counts per state). Run by .github/workflows/weigh-stations.yml.
OpenStreetMap data is (c) OpenStreetMap contributors, ODbL.
"""
import json
import math
import re
import time
import urllib.parse
import urllib.request

OUT = 'data/weigh-stations.geojson'
REPORT = 'data/raw/weigh-stations-report.txt'
SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
           'https://overpass.private.coffee/api/interpreter']
QUERY = """[out:json][timeout:900][maxsize:1073741824];
area["ISO3166-1"="US"][admin_level=2]->.us;
(
  nwr["service"="weigh_station"](area.us);
  nwr["amenity"="weighbridge"](area.us);
  nwr["highway"="weigh_station"](area.us);
);
out tags center;"""
HIGHWAY_NAME = re.compile(r'weigh|port of entry|inspection|truck scale|scale house|scales?\b', re.I)
MERGE_M = 400


def overpass():
    last = None
    for attempt, server in enumerate(SERVERS):
        try:
            data = urllib.parse.urlencode({'data': QUERY}).encode()
            request = urllib.request.Request(server, data=data, headers={'User-Agent': 'Digital-Trucker-Atlas data job (one-off)'})
            with urllib.request.urlopen(request, timeout=1000) as response:
                return json.load(response), server
        except Exception as err:
            last = err
            print('  %s failed: %s' % (server, err))
            time.sleep(30)
    raise RuntimeError('all Overpass servers failed: %s' % last)


def point_in_ring(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i][:2]
        xj, yj = ring[j][:2]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def load_states():
    states = []
    for f in json.load(open('data/states.geojson'))['features']:
        g = f['geometry']
        polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        p = f['properties']
        states.append((p.get('STUSPS') or p.get('NAME'), polys))
    return states


def state_at(lon, lat, states):
    for code, polys in states:
        for poly in polys:
            if point_in_ring(lon, lat, poly[0]) and not any(point_in_ring(lon, lat, h) for h in poly[1:]):
                return code
    return ''


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def main():
    data, server = overpass()
    elements = data.get('elements', [])
    print('Overpass (%s): %d elements' % (server, len(elements)))
    pieces = []
    for e in elements:
        tags = e.get('tags') or {}
        if 'lat' in e:
            lon, lat = e['lon'], e['lat']
        elif 'center' in e:
            lon, lat = e['center']['lon'], e['center']['lat']
        else:
            continue
        name = tags.get('name', '')
        if tags.get('service') == 'weigh_station' or tags.get('highway') == 'weigh_station':
            kind = 'station'
        elif HIGHWAY_NAME.search(name) and tags.get('amenity') != 'weighbridge':
            kind = 'station'
        else:
            kind = 'scale'   # amenity=weighbridge: highway station only if named like one or next to a station road
        pieces.append({'lon': lon, 'lat': lat, 'kind': kind, 'name': name,
                       'named': bool(HIGHWAY_NAME.search(name)),
                       'dir': tags.get('direction') or tags.get('destination:direction') or '',
                       'op': tags.get('operator', '')})
    # Merge pieces of the same station (ramp + scale + building)
    pieces.sort(key=lambda p: (p['kind'] != 'station', not p['named']))
    stations = []
    for p in pieces:
        near = next((s for s in stations if meters((s['lon'], s['lat']), (p['lon'], p['lat'])) < MERGE_M), None)
        if near:
            near['kinds'].add(p['kind'])
            if not near['name'] and p['name']:
                near['name'] = p['name']
            if not near['dir'] and p['dir']:
                near['dir'] = p['dir']
            if not near['op'] and p['op']:
                near['op'] = p['op']
            near['named'] = near['named'] or p['named']
        else:
            stations.append(dict(p, kinds={p['kind']}))
    # A lone scale with no highway-style name is most likely a quarry, farm or landfill scale: leave it out
    kept = [s for s in stations if 'station' in s['kinds'] or s['named']]
    dropped = len(stations) - len(kept)
    states = load_states()
    feats, per_state = [], {}
    for s in kept:
        st = state_at(s['lon'], s['lat'], states)
        if not st:
            continue   # Alaska, Hawaii and territories aren't in the outlines file yet
        per_state[st] = per_state.get(st, 0) + 1
        props = {'s': st}
        if s['name']:
            props['n'] = s['name']
        if s['dir']:
            props['d'] = s['dir']
        if s['op']:
            props['o'] = s['op']
        feats.append({'type': 'Feature', 'properties': props,
                      'geometry': {'type': 'Point', 'coordinates': [round(s['lon'], 5), round(s['lat'], 5)]}})
    feats.sort(key=lambda f: (f['properties']['s'], f['geometry']['coordinates'][1]))
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' +
                ',\n'.join(json.dumps(x, separators=(',', ':')) for x in feats) + '\n]}\n')
    lines = ['Weigh stations from OpenStreetMap (%s), %s' % (server, time.strftime('%Y-%m-%d')),
             '%d OSM pieces -> %d places -> %d kept as highway weigh stations (%d unnamed lone scales left out)'
             % (len(pieces), len(stations), len(feats), dropped), '']
    lines += ['%s %d' % (k, per_state[k]) for k in sorted(per_state)]
    missing = sorted({f['properties']['STUSPS'] for f in json.load(open('data/states.geojson'))['features']} - set(per_state))
    lines += ['', 'States with none mapped: ' + (', '.join(missing) or 'none')]
    open(REPORT, 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
