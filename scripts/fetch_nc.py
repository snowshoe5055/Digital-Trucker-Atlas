"""North Carolina: truck route and restriction codes from NCDOT's Road Characteristics file.

NCDOT publishes NCRouteCharacteristics (statewide road arcs, updated quarterly) at
https://xfer.services.ncdot.gov/gisdot/DistDOTData/NCRouteCharacteristics.gdb.zip
The data job downloads it at most once a month and cuts out the truck rows with GDAL into
/tmp/nc-truck.geojsonseq. This script turns that into data/nc-truck.geojson.

Fields used (NCDOT field descriptions):
  TrkRoute  2 = parkway, trucks/commercial vehicles prohibited
            3 = trucks/commercial vehicles prohibited during specific periods
            4 = trucks/commercial vehicles prohibited
            5 = designated truck route (federally approved)
  PostedRoute  ordinance number: secondary road where trucks over 13,000 lb axle weight are prohibited

Output keys: k (parkway, no, time, route, posted), n road name, o ordinance, d the rule.
A thin result keeps the file from last time.
"""
import json
import os

IN = '/tmp/nc-truck.geojsonseq'
OUT = 'data/nc-truck.geojson'
KINDS = {
    '2': ('parkway', 'Parkway: trucks and commercial vehicles prohibited.'),
    '3': ('time', 'Trucks and commercial vehicles prohibited during certain hours. Not a designated truck route.'),
    '4': ('no', 'Trucks and commercial vehicles prohibited.'),
    '5': ('route', 'NCDOT designated truck route (federally approved).'),
}
POSTED = 'Posted route: trucks over 13,000 lb axle weight prohibited by ordinance.'


def pick(props, *names):
    low = {k.lower(): v for k, v in props.items()}
    for name in names:
        v = low.get(name.lower())
        if v not in (None, '', ' '):
            return v
    return ''


def code(value):
    if value in (None, ''):
        return ''
    try:
        return str(int(float(value)))
    except (TypeError, ValueError):
        return str(value).strip()


def lines(geom):
    if not geom:
        return []
    if geom['type'] == 'LineString':
        return [geom['coordinates']]
    if geom['type'] == 'MultiLineString':
        return geom['coordinates']
    return []


def main():
    if not os.path.exists(IN):
        print('no NCDOT truck file; keeping the old data')
        return
    out, counts, fields = [], {}, None
    with open(IN) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            p = feat.get('properties') or {}
            if fields is None:
                fields = sorted(p)
                print('fields:', fields)
                print('sample:', json.dumps(p)[:800])
            trk = code(pick(p, 'TrkRoute'))
            posted = pick(p, 'PostedRoute')
            name = pick(p, 'StreetName', 'RouteName', 'RoadName', 'Name', 'RouteNumber', 'RouteId')
            kinds = []
            if trk in KINDS:
                kinds.append(KINDS[trk])
            elif trk:
                counts['other TrkRoute ' + trk] = counts.get('other TrkRoute ' + trk, 0) + 1
            if posted:
                kinds.append(('posted', POSTED))
            for kind, rule in kinds[:1]:   # one line per road piece: the truck route code wins over posting
                counts[kind] = counts.get(kind, 0) + 1
                for coords in lines(feat.get('geometry')):
                    if len(coords) < 2:
                        continue
                    props = {'k': kind, 'n': str(name), 'd': rule}
                    if kind == 'posted':
                        props['o'] = str(posted)
                    out.append(json.dumps({'type': 'Feature', 'properties': props, 'geometry': {
                        'type': 'LineString', 'coordinates': [[round(c[0], 5), round(c[1], 5)] for c in coords]}},
                        separators=(',', ':')))
    print('pieces by kind:', json.dumps(counts))
    if len(out) < 500:
        print('only %d pieces; keeping the old file' % len(out))
        return
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(out) + '\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(out)))


if __name__ == '__main__':
    main()
