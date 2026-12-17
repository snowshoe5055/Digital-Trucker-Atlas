"""California: Caltrans truck network, San Francisco weight-restricted streets and clearances, Caltrans and CDFA stops.

Sources (public government data, given "as is"; credit the source):
  Caltrans Truck Network (STAA National Network, Terminal Access, California Legal, kingpin advisory routes,
  special restrictions), Caltrans GIS Data. Caltrans: "The maps and data are made available to the public
  solely for informational purposes" (as is, no warranty); dot.ca.gov/conditions-of-use: public domain.
    https://caltrans-gis.dot.ca.gov/arcgis/rest/services/CHhighway/Truck_Network/FeatureServer/0
  San Francisco "Streets with Vehicle Restrictions" (SFMTA, data.sf.gov 5mt3-4e49, PDDL): streets where
  trucks over 3 tons (or 9 tons) are prohibited. Interurban-bus-only rows are left out.
  San Francisco "Clearance Heights - Bridges and Underpasses" (SFMTA, data.sf.gov eb2x-6eay, PDDL).
  With `stops`: Caltrans Safety Roadside Rest Areas ("Public - no restrictions"), Caltrans Commercial Vehicle
  Enforcement Facilities (CHP scales), and Caltrans/CDFA Agricultural Inspection Stations (border protection
  stations, where vehicles stop for inspection).

Caltrans' Truck Network fields: RT route, CNY county, DESIG designation, KPRA advisory kingpin-to-rear-axle
length, SP_RESTR 'R' = special restriction, RESTR_TYPE, BEGIN_LOCA / END_LOCATI, COMMENT. Designation codes
(checked against Caltrans' map legend): NN National Network (STAA), TA Terminal Access (STAA), CL California
Legal, A kingpin advisory. The values found are printed in the report, so a change in coding shows up there.

Writes 1-degree map squares data/ca-truck/X_Y.json (index.json lists them), rows
[kind, name, coords, rule, source]: kind staa (blue), legal (California Legal only: dark gray), advisory
(kingpin advisory: orange dashes), no (special restriction: red dashes), hazmat (hazardous
materials restriction: brown dots), weight (no trucks over 3 tons:
brown dots); source caltrans or sf. Also data/sf-clearances.geojson (points: id, feet, type, where) and,
with `stops`, data/official-stops/CA-rest.geojson and CA-weigh.geojson.
Each source keeps its last good data when a download fails or comes back thin.
"""
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

CT_HOSTS = ['https://caltrans-gis.dot.ca.gov/arcgis/rest/services/CHhighway/',
            'https://gisdata.dot.ca.gov/arcgis/rest/services/CHhighway/']
TRUCK = 'Truck_Network/FeatureServer/0'
REST = 'Rest_Areas/FeatureServer/0'
SCALES = 'Vehicle_Enforcement_Facilities/FeatureServer/0'
AG = 'Agricultural_Inspection_Stations/FeatureServer/0'
SF_STREETS = 'https://data.sf.gov/resource/5mt3-4e49.geojson'
SF_CLEAR = 'https://data.sf.gov/resource/eb2x-6eay.geojson'
OUT_DIR = 'data/ca-truck'
CLEAR_OUT = 'data/sf-clearances.geojson'
STOPS = 'data/official-stops'
FEDERAL = 'data/truck-parking.geojson'
CA_CELL = 1            # must match CA_CELL in index.html
SIMPLIFY = 0.00003     # degrees (about 3 m)
MIN_ROWS = {'caltrans': 300, 'sf': 100}
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (github.com/snowshoe5055/Digital-Trucker-Atlas)'}


def fetch(url, params=None, tries=3):
    full = url + ('?' + urllib.parse.urlencode(params) if params else '')
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers=UA), timeout=180) as response:
                data = json.load(response)
            if isinstance(data, dict) and 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(15)
    raise RuntimeError('%s did not answer' % url)


def caltrans(layer, fields='*'):
    """All features of a Caltrans layer as GeoJSON features, from the first host that answers."""
    for host in CT_HOSTS:
        url = host + layer + '/query'
        try:
            out, offset = [], 0
            while True:
                data = fetch(url, {'where': '1=1', 'outFields': fields, 'returnGeometry': 'true', 'outSR': '4326',
                                   'geometryPrecision': '5', 'orderByFields': 'OBJECTID', 'resultOffset': offset,
                                   'resultRecordCount': 1000, 'f': 'geojson'})
                feats = data.get('features', [])
                out += feats
                if len(feats) < 1000 and not data.get('exceededTransferLimit'):
                    break
                offset += len(feats)
                time.sleep(1)
            print('%s (%s): %d features' % (layer.split('/')[0], host.split('/')[2], len(out)))
            if out:
                print('  fields:', sorted((out[0].get('properties') or {}).keys()))
                print('  sample:', json.dumps(out[0].get('properties'), default=str)[:400])
            return out
        except Exception as err:
            print('%s on %s failed: %s' % (layer, host.split('/')[2], err))
    raise RuntimeError('no Caltrans host answered for ' + layer)


def simplify(pts, tol=SIMPLIFY):
    """Douglas-Peucker: drops only points that don't change the drawn line (same as fetch_kentucky.py)."""
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts)
    keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = pts[a], pts[b]
        dx, dy = x1 - x0, y1 - y0
        norm = (dx * dx + dy * dy) ** 0.5
        best, idx = 0, None
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * (x - x0) - dx * (y - y0)) / norm if norm else ((x - x0) ** 2 + (y - y0) ** 2) ** 0.5
            if d > best:
                best, idx = d, i
        if idx is not None and best > tol:
            keep[idx] = True
            stack += [(a, idx), (idx, b)]
    return [p for p, k in zip(pts, keep) if k]


def lines(geom):
    if not geom:
        return []
    if geom['type'] == 'LineString':
        parts = [geom['coordinates']]
    elif geom['type'] == 'MultiLineString':
        parts = geom['coordinates']
    else:
        return []
    out = []
    for coords in parts:
        pts = [[round(c[0], 5), round(c[1], 5)] for c in coords]
        pts = simplify([q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]])
        if len(pts) >= 2:
            out.append(pts)
    return out


def text(p, key):
    v = (p or {}).get(key)
    return '' if v is None else str(v).strip()


COUNTIES = {'ALA': 'Alameda', 'ALP': 'Alpine', 'AMA': 'Amador', 'BUT': 'Butte', 'CAL': 'Calaveras',
            'CC': 'Contra Costa', 'COL': 'Colusa', 'DN': 'Del Norte', 'ED': 'El Dorado', 'FRE': 'Fresno',
            'GLE': 'Glenn', 'HUM': 'Humboldt', 'IMP': 'Imperial', 'INY': 'Inyo', 'KER': 'Kern', 'KIN': 'Kings',
            'LA': 'Los Angeles', 'LAK': 'Lake', 'LAS': 'Lassen', 'MAD': 'Madera', 'MEN': 'Mendocino',
            'MER': 'Merced', 'MNO': 'Mono', 'MOD': 'Modoc', 'MON': 'Monterey', 'MPA': 'Mariposa', 'MRN': 'Marin',
            'NAP': 'Napa', 'NEV': 'Nevada', 'ORA': 'Orange', 'PLA': 'Placer', 'PLU': 'Plumas', 'RIV': 'Riverside',
            'SAC': 'Sacramento', 'SB': 'Santa Barbara', 'SBD': 'San Bernardino', 'SBT': 'San Benito',
            'SCL': 'Santa Clara', 'SCR': 'Santa Cruz', 'SD': 'San Diego', 'SF': 'San Francisco', 'SHA': 'Shasta',
            'SIE': 'Sierra', 'SIS': 'Siskiyou', 'SJ': 'San Joaquin', 'SLO': 'San Luis Obispo', 'SM': 'San Mateo',
            'SOL': 'Solano', 'SON': 'Sonoma', 'STA': 'Stanislaus', 'SUT': 'Sutter', 'TEH': 'Tehama',
            'TRI': 'Trinity', 'TUL': 'Tulare', 'TUO': 'Tuolumne', 'VEN': 'Ventura', 'YOL': 'Yolo', 'YUB': 'Yuba'}
HAZMAT_TYPE = '5'      # RESTR_TYPE 5: hazardous materials restriction (drawn as brown dots, not a truck ban)


def kpra_words(kpra):
    k = (kpra or '30').strip()
    return 'under %s ft' % k[1:] if k.startswith('<') else '%s ft or less' % k


def route_name(rt):
    rt = rt.lstrip('0') or rt
    if not rt:
        return 'State route'
    interstates = {'5', '8', '10', '15', '40', '80', '105', '110', '205', '210', '215', '238', '280', '380',
                   '405', '505', '580', '605', '680', '710', '780', '805', '880', '980'}
    us = {'6', '50', '95', '97', '101', '199', '395'}
    num = re.sub(r'[^0-9]', '', rt)
    if num in interstates:
        return 'I-' + rt
    if num in us:
        return 'US ' + rt
    return 'SR ' + rt


def truck_rows():
    rows, desigs, restr, kpras = [], {}, {}, {}
    for f in caltrans(TRUCK):
        p = f.get('properties') or {}
        desig = text(p, 'DESIG').upper()
        kpra = text(p, 'KPRA')
        sp = text(p, 'SP_RESTR').upper()
        rtype = text(p, 'RESTR_TYPE')
        comment = text(p, 'COMMENT')
        desigs[desig or '(blank)'] = desigs.get(desig or '(blank)', 0) + 1
        kpras[kpra or '(blank)'] = kpras.get(kpra or '(blank)', 0) + 1
        if sp or rtype:
            restr['%s/%s' % (sp or '-', rtype or '-')] = restr.get('%s/%s' % (sp or '-', rtype or '-'), 0) + 1
        frm, to = text(p, 'BEGIN_LOCA'), text(p, 'END_LOCATI')
        where = ('From %s to %s' % (frm, to)) if frm and to else ''
        county = text(p, 'CNY')
        county = COUNTIES.get(county.upper(), county.title())
        name = route_name(text(p, 'RT')) + (' (%s County)' % county if county else '')
        if rtype == HAZMAT_TYPE:
            kind = 'hazmat'
            rule = 'Hazardous materials restriction (Caltrans): ' + (comment or 'see the Caltrans restriction list') + '.'
        elif sp == 'R' or (rtype and desig not in ('NN', 'TA', 'CL', 'A')) or (not desig and comment):
            kind = 'no'
            rule = 'Special truck restriction (Caltrans): ' + (comment or 'see the Caltrans restriction list') + '.'
        elif desig in ('NN', 'TA'):
            kind = 'staa'
            rule = ('STAA route, National Network' if desig == 'NN' else 'STAA route, Terminal Access') + \
                   ': 53 ft trailers (kingpin to rear axle 40 ft max) and doubles with no overall length limit. ' \
                   'Leave it only on signed Terminal or Service Access routes (services within 1 mile).'
        elif desig == 'CL':
            kind = 'legal'
            rule = 'California Legal route: no STAA trucks. 65 ft overall max for a tractor-semitrailer, ' \
                   'kingpin to rear axle 40 ft (38 ft single axle).'
            if kpra and kpra != '40':
                rule += ' Caltrans advises kingpin to rear axle %s here.' % kpra_words(kpra)
        elif desig == 'A':
            kind = 'advisory'
            rule = 'Kingpin advisory route: no STAA trucks. Caltrans advises tractor-semitrailers to use it only ' \
                   'with kingpin to rear axle %s.' % kpra_words(kpra)
        else:
            continue
        if comment and kind not in ('no', 'hazmat'):
            rule += ' Note: ' + comment + '.'
        if where:
            rule += ' ' + where + '.'
        for pts in lines(f.get('geometry')):
            rows.append([kind, name, pts, re.sub(r'\s+', ' ', rule).replace('..', '.'), 'caltrans'])
    print('  designations:', json.dumps(desigs))
    print('  kingpin advisories:', json.dumps(kpras))
    print('  restrictions (SP_RESTR/RESTR_TYPE):', json.dumps(restr))
    print('  lines by kind:', json.dumps({k: sum(1 for r in rows if r[0] == k) for k in
                                         ('staa', 'legal', 'advisory', 'no', 'hazmat')}))
    return rows


def sf_rows():
    data = fetch(SF_STREETS, {'$where': 'rstr_weight IS NOT NULL', '$limit': 5000})
    feats = data.get('features', [])
    print('SF streets with weight restrictions: %d' % len(feats))
    rows, weights = [], {}
    for f in feats:
        p = f.get('properties') or {}
        w = text(p, 'rstr_weight')
        weights[w] = weights.get(w, 0) + 1
        street = ' '.join(x for x in (text(p, 'street').title(), text(p, 'st_type').title()) if x)
        frm, to = text(p, 'from_st').title(), text(p, 'to_st').title()
        rule = 'No trucks %s (San Francisco, SFMTA).' % (w.lower() if w else 'over 3 tons')
        if frm and to:
            rule += ' From %s to %s.' % (frm, to)
        rule += ' Deliveries on the block are usually allowed: check the posted sign.'
        for pts in lines(f.get('geometry')):
            rows.append(['weight', street or 'San Francisco street', pts, rule, 'sf'])
    print('  weight values:', json.dumps(weights))
    return rows


def old_rows():
    rows = []
    if os.path.isdir(OUT_DIR):
        for name in sorted(os.listdir(OUT_DIR)):
            if name.endswith('.json') and name != 'index.json':
                rows += json.load(open(os.path.join(OUT_DIR, name)))
    return rows


def write_squares(rows):
    cells = {}
    for row in rows:
        lon, lat = row[2][len(row[2]) // 2]
        cells.setdefault('%d_%d' % (math.floor(lon / CA_CELL), math.floor(lat / CA_CELL)), []).append(row)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    os.makedirs(OUT_DIR)
    total = 0
    for key, cell_rows in cells.items():
        path = '%s/%s.json' % (OUT_DIR, key)
        with open(path, 'w') as f:
            json.dump(cell_rows, f, separators=(',', ':'))
        total += os.path.getsize(path)
    with open(OUT_DIR + '/index.json', 'w') as f:
        json.dump(sorted(cells), f)
    print('wrote %s: %d lines in %d squares, %.1f MB' % (OUT_DIR, len(rows), len(cells), total / 1e6))


def feet(height):
    """'14'6\"' -> 14.5; '17'' -> 17; None if unreadable."""
    m = re.match(r"\s*(\d+)\s*['\u2019]\s*(?:(\d+(?:\.\d+)?)\s*(?:\"|''|\u201d)?)?", height or '')
    if not m:
        m2 = re.match(r'\s*(\d+(?:\.\d+)?)\s*(?:ft|feet)?\s*$', height or '')
        return float(m2.group(1)) if m2 else None
    return int(m.group(1)) + (float(m.group(2)) / 12 if m.group(2) else 0)


def sf_clearances():
    data = fetch(SF_CLEAR, {'$limit': 1000})
    feats = data.get('features', [])
    print('SF clearance heights: %d' % len(feats))
    out, bad = [], 0
    for f in feats:
        p = f.get('properties') or {}
        g = f.get('geometry') or {}
        ft = feet(text(p, 'height'))
        if g.get('type') != 'Point' or ft is None:
            bad += 1
            continue
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates':
                                                    [round(g['coordinates'][0], 6), round(g['coordinates'][1], 6)]},
                    'properties': {'id': text(p, 'objectid') or str(len(out)), 'feet': round(ft, 4),
                                   'type': text(p, 'type'), 'where': text(p, 'location'),
                                   'sign': text(p, 'height')}})
    print('  usable: %d, unreadable height or no location: %d' % (len(out), bad))
    if len(out) < 50:
        print('  only %d; keeping the old file' % len(out))
        return
    with open(CLEAR_OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('wrote %s: %d clearances (%d under 14 ft)' % (CLEAR_OUT, len(out), sum(1 for x in out if x['properties']['feet'] < 14)))


def main():
    old = old_rows()
    rows = []
    for name, job, src in (('Caltrans truck network', truck_rows, 'caltrans'), ('San Francisco', sf_rows, 'sf')):
        try:
            new = job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
            new = []
        if len(new) >= MIN_ROWS[src]:
            rows += new
            print('%s: %d lines' % (src, len(new)))
        else:
            kept = [r for r in old if len(r) > 4 and r[4] == src]
            rows += kept
            print('%s: only %d new lines, keeping %d from last time' % (src, len(new), len(kept)))
    if rows:
        write_squares(rows)
    try:
        sf_clearances()
    except Exception as err:
        print('SF clearances failed: %s' % err)


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    dy = (a[1] - b[1]) * 110540
    return math.hypot(dx, dy)


def point(f):
    g = f.get('geometry') or {}
    if g.get('type') == 'Point' and g.get('coordinates'):
        return [round(g['coordinates'][0], 5), round(g['coordinates'][1], 5)]
    return None


def write_points(name, feats, minimum):
    if len(feats) < minimum:
        print('%s: only %d points; keeping the old file' % (name, len(feats)))
        return
    os.makedirs(STOPS, exist_ok=True)
    with open('%s/%s.geojson' % (STOPS, name), 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': feats}, f, separators=(',', ':'))
    print('wrote %s/%s.geojson: %d points' % (STOPS, name, len(feats)))


def stops():
    fed = [f for f in json.load(open(FEDERAL))['features'] if f['properties'].get('s') == 'CA'] \
        if os.path.exists(FEDERAL) else []
    rest = []
    try:
        for f in caltrans(REST):
            p, c = f.get('properties') or {}, point(f)
            if not c:
                continue
            road = route_name(text(p, 'ROUTE'))
            props = {'k': 'rest', 'n': (text(p, 'REST_AREA_NAME') or text(p, 'MAP_LABEL_NAME') or 'Rest area').title()
                     + ' Safety Roadside Rest Area', 'd': ' '.join(x for x in (road, text(p, 'TRAFFIC_DIRECTION')) if x),
                     'src': 'Caltrans'}
            if text(p, 'RESTROOM').upper().startswith('Y'):
                props['t'] = 1
            near = [x for x in fed if meters(c, x['geometry']['coordinates']) < 400]
            if near and near[0]['properties'].get('p'):
                props['p'] = near[0]['properties']['p']
            rest.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c}, 'properties': props})
        print('  rest areas with FHWA truck space counts: %d' % sum(1 for x in rest if 'p' in x['properties']))
    except Exception as err:
        print('Caltrans rest areas failed: %s' % err)
    write_points('CA-rest', rest, 40)
    weigh = []
    try:
        for f in caltrans(SCALES):
            p, c = f.get('properties') or {}, point(f)
            if not c:
                continue
            where = ' '.join(x for x in (route_name(text(p, 'ROUTE')), text(p, 'DIRECTION')) if x)
            if text(p, 'LOCATION'):
                where += ', ' + text(p, 'LOCATION')
            weigh.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c},
                          'properties': {'n': (text(p, 'FACILITY_NAME') or 'CHP scale').title() + ' (CHP commercial '
                                              'vehicle enforcement facility)', 'd': where, 'src': 'Caltrans'}})
    except Exception as err:
        print('Caltrans enforcement facilities failed: %s' % err)
    scales = len(weigh)
    try:
        for f in caltrans(AG):
            p, c = f.get('properties') or {}, point(f)
            if not c:
                lat, lon = text(p, 'LATITUDE'), text(p, 'LONGITUDE')
                try:
                    c = [round(float(lon), 5), round(float(lat), 5)]
                except ValueError:
                    continue
            where = text(p, 'STATIONLOC') or text(p, 'STATIONADD')
            weigh.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c},
                          'properties': {'n': re.sub(r'\s*(agricultural\s+)?inspection\s+station\s*$', '',
                                                     text(p, 'STATIONNAM') or 'Border', flags=re.I).title() +
                                              ' Agricultural Inspection Station (CDFA)', 'd': (where + '. ' if where else '') +
                                              'All vehicles stop for plant and pest inspection.',
                                         'src': 'Caltrans / CDFA'}})
    except Exception as err:
        print('Agricultural inspection stations failed: %s' % err)
    print('  CHP scales: %d, agricultural inspection stations: %d' % (scales, len(weigh) - scales))
    if scales < 20:
        print('  too few scales; keeping the old weigh file')
        return
    write_points('CA-weigh', weigh, 20)


if __name__ == '__main__':
    if sys.argv[1:] == ['stops']:
        stops()
    else:
        main()
