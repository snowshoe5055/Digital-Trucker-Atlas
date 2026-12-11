"""North Carolina truck restrictions from NCDOT's Truck Restriction Table (PDF).

NCDOT's road file has truck routes but no truck bans; the bans are only in this table
(route, county, type, description, ordinance, effective date). Two steps:

  python scripts/nc_restrictions.py export   (run by .github/workflows/nc-restrictions.yml)
      Reads data/raw/nc-truck-restriction-table.pdf, saves its rows to data/raw/nc-restriction-table.json,
      and cuts every road the table names (I-, US-, NC-, SR- routes) out of NCDOT's Road Characteristics
      file into data/raw/nc-restriction-roads.geojson.
  python scripts/nc_restrictions.py build    (run by hand)
      Places each restriction on its road (route + county, cut between the roads its description
      names where it can) and writes data/nc-restrictions.geojson.
"""
import json
import os
import re
import subprocess
import sys

PDF = 'data/raw/nc-truck-restriction-table.pdf'
TABLE = 'data/raw/nc-restriction-table.json'
ROADS = 'data/raw/nc-restriction-roads.geojson'
OUT = 'data/nc-restrictions.geojson'
GDB = '/vsizip/nc-cache/NCRouteCharacteristics.gdb.zip'
ROUTE_RE = re.compile(r'\b(I|US|NC|SR)[\s-]?(\d{1,4})\b')

# NCDOT county codes: the 100 counties in alphabetical order, 1 = Alamance (Harnett = 043)
COUNTIES = ('Alamance Alexander Alleghany Anson Ashe Avery Beaufort Bertie Bladen Brunswick Buncombe Burke '
            'Cabarrus Caldwell Camden Carteret Caswell Catawba Chatham Cherokee Chowan Clay Cleveland Columbus '
            'Craven Cumberland Currituck Dare Davidson Davie Duplin Durham Edgecombe Forsyth Franklin Gaston '
            'Gates Graham Granville Greene Guilford Halifax Harnett Haywood Henderson Hertford Hoke Hyde Iredell '
            'Jackson Johnston Jones Lee Lenoir Lincoln Macon Madison Martin McDowell Mecklenburg Mitchell '
            'Montgomery Moore Nash New_Hanover Northampton Onslow Orange Pamlico Pasquotank Pender Perquimans '
            'Person Pitt Polk Randolph Richmond Robeson Rockingham Rowan Rutherford Sampson Scotland Stanly '
            'Stokes Surry Swain Transylvania Tyrrell Union Vance Wake Warren Washington Watauga Wayne Wilkes '
            'Wilson Yadkin Yancey').split()
COUNTIES = [c.replace('_', ' ') for c in COUNTIES]   # New_Hanover is one county
COUNTY_CODE = {name.lower(): '%03d' % (i + 1) for i, name in enumerate(COUNTIES)}


def route_name(kind, number):
    return '%s-%d' % (kind, int(number))


def read_table():
    import pdfplumber
    rows = []
    with pdfplumber.open(PDF) as pdf:
        for page in pdf.pages:
            for table in page.extract_tables():
                for row in table:
                    cells = [' '.join((c or '').split()) for c in row]
                    if not any(cells) or cells[0].lower() == 'route':
                        continue
                    rows.append(cells)
    print('table rows:', len(rows))
    for r in rows[:5]:
        print('  ', r)
    return rows


def export():
    rows = read_table()
    with open(TABLE, 'w') as f:
        json.dump(rows, f, indent=0)
    # (route, county) pairs: the restricted road and the roads its description names, in that county.
    # Secondary road numbers (SR-1001...) repeat in every county, so the county must match too.
    pairs = set()
    for r in rows:
        if len(r) < 4:
            continue
        county = COUNTY_CODE.get(r[1].strip().lower())
        if not county:
            continue
        for kind, number in ROUTE_RE.findall(r[0] + ' ' + r[3]):
            pairs.add((route_name(kind, number), county))
    print('road and county pairs named in the table:', len(pairs))
    by_county = {}
    for name, county in pairs:
        by_county.setdefault(county, []).append(name)
    where = ' OR '.join("(MaintCntyCode = '%s' AND RouteName IN (%s))" % (c, ','.join("'%s'" % n for n in sorted(ns)))
                        for c, ns in sorted(by_county.items()))
    layer = 'NCRouteCharacteristics'
    subprocess.run(['ogr2ogr', '-f', 'GeoJSON', '-t_srs', 'EPSG:4326', '-dim', 'XY',
                    '-lco', 'COORDINATE_PRECISION=5', '-select',
                    'RouteName,StreetName,MaintCntyCode,BeginMp1,EndMp1,RouteID',
                    '-where', where, ROADS, GDB, layer], check=True)
    with open(ROADS) as f:
        print('road pieces exported:', len(json.load(f)['features']))


# ---------- build (by hand) ----------
def build():
    import math
    rows = json.load(open(TABLE))
    roads = json.load(open(ROADS))['features']
    by_route = {}
    for f in roads:
        p = f['properties']
        g = f['geometry']
        parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        for part in parts:
            by_route.setdefault((p['RouteName'], p['MaintCntyCode']), []).append(
                {'c': part, 'mp': (p.get('BeginMp1') or 0, p.get('EndMp1') or 0), 'street': p.get('StreetName') or ''})
    print('table rows:', len(rows), ' road groups:', len(by_route))
    out, stats = [], {}

    def note(key):
        stats[key] = stats.get(key, 0) + 1

    def touch_points(pieces, other_pieces):
        """Points where two roads meet (shared or very close vertices)."""
        idx = {}
        for piece in other_pieces:
            for x, y in piece['c']:
                idx.setdefault((round(x, 3), round(y, 3)), []).append((x, y))
        hits = []
        for piece in pieces:
            for x, y in piece['c']:
                for cand in idx.get((round(x, 3), round(y, 3)), []):
                    if abs(cand[0] - x) < 0.0003 and abs(cand[1] - y) < 0.0003:
                        hits.append((x, y))
        return hits

    for r in rows:
        if len(r) < 4:
            note('short row')
            continue
        route_cell, county_cell, kind_cell, desc = r[0], r[1], r[2], r[3]
        ordinance = r[4] if len(r) > 4 else ''
        effective = r[5] if len(r) > 5 else ''
        k = kind_cell.lower()
        if 'lane' in k or 'information' in k or 'station' in k:
            note('skipped: ' + kind_cell)
            continue
        m = ROUTE_RE.search(route_cell)
        county = COUNTY_CODE.get(county_cell.strip().lower())
        if not m or not county:
            note('no route/county')
            continue
        name = route_name(*m.groups())
        pieces = by_route.get((name, county), [])
        if not pieces:
            note('road not found')
            continue
        # Cut between the two roads the description names, when both meet this road
        others = [route_name(a, b) for a, b in ROUTE_RE.findall(desc) if route_name(a, b) != name]
        anchors = []
        for o in others[:2]:
            hits = touch_points(pieces, by_route.get((o, county), []))
            if hits:
                anchors.append(hits[0])
        chosen, exact = pieces, False
        if len(anchors) == 2:
            # keep pieces whose middle lies inside the box spanned by the two anchors (with a little room)
            (x0, y0), (x1, y1) = anchors
            lo_x, hi_x = min(x0, x1) - 0.002, max(x0, x1) + 0.002
            lo_y, hi_y = min(y0, y1) - 0.002, max(y0, y1) + 0.002
            inside = [p for p in pieces if lo_x <= p['c'][len(p['c']) // 2][0] <= hi_x
                      and lo_y <= p['c'][len(p['c']) // 2][1] <= hi_y]
            if inside:
                chosen, exact = inside, True
        note('placed between two roads' if exact else 'placed on whole route in county')
        kind = ('weight' if 'weight' in k or re.search(r'\d+,?\d*\s*(lb|pound)', desc, re.I)
                else 'length' if re.search(r'\d+\s*(ft|feet|\')', desc, re.I) else 'no')
        street = next((p['street'] for p in chosen if p['street']), '')
        for p in chosen:
            out.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': p['c']},
                        'properties': {'k': kind, 'n': name.replace('-', ' ') + (' (' + street + ')' if street else ''),
                                       'c': county_cell.title(), 't': kind_cell, 'd': desc, 'o': ordinance,
                                       'e': effective, 'x': 1 if exact else 0}})
    print(json.dumps(stats, indent=1))
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in out))
        f.write('\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(out)))


if __name__ == '__main__':
    {'export': export, 'build': build}[sys.argv[1] if len(sys.argv) > 1 else 'build']()
