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
STATE_SIDE = {'virginia': 'north', 'tennessee': 'west', 'georgia': 'south', 'south carolina': 'south'}


def merge(lines):
    """Join road pieces that share end points into longer lines."""
    lines = [[tuple(c) for c in l] for l in lines if len(l) >= 2]
    changed = True
    while changed:
        changed = False
        ends = {}
        for i, l in enumerate(lines):
            ends.setdefault(l[0], []).append(i)
            ends.setdefault(l[-1], []).append(i)
        used = set()
        joined = []
        for i, l in enumerate(lines):
            if i in used:
                continue
            used.add(i)
            cur = l
            grew = True
            while grew:
                grew = False
                for j in ends.get(cur[-1], []):
                    if j not in used:
                        nxt = lines[j] if lines[j][0] == cur[-1] else lines[j][::-1]
                        cur = cur + nxt[1:]
                        used.add(j)
                        grew = changed = True
                        break
                for j in ends.get(cur[0], []):
                    if j not in used:
                        prv = lines[j] if lines[j][-1] == cur[0] else lines[j][::-1]
                        cur = prv + cur[1:]
                        used.add(j)
                        grew = changed = True
                        break
            joined.append(cur)
        lines = joined
    return [[list(c) for c in l] for l in lines]


def simplify(pts, tol=0.00003):
    """Douglas-Peucker (about 3 m)."""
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


def build():
    rows = json.load(open(TABLE))
    roads = json.load(open(ROADS))['features']
    by_route = {}
    for f in roads:
        p = f['properties']
        g = f['geometry']
        if not g or not g.get('coordinates'):
            continue
        parts = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
        b, e = p.get('BeginMp1') or 0, p.get('EndMp1') or 0
        for part in parts:
            if len(part) < 2:
                continue
            by_route.setdefault((p['RouteName'], p['MaintCntyCode']), []).append(
                {'c': part, 'mp': (b + e) / 2, 'street': p.get('StreetName') or ''})
    print('table rows:', len(rows), ' road groups:', len(by_route))
    out, entries, stats = [], [], {}

    def note(key):
        stats[key] = stats.get(key, 0) + 1

    def anchor_mp(pieces, other_pieces):
        """Milepost on this road where another road meets it (shared or very close points), or None."""
        idx = {}
        for piece in other_pieces:
            for x, y in piece['c']:
                idx.setdefault((round(x, 3), round(y, 3)), []).append((x, y))
        for piece in pieces:
            for x, y in piece['c']:
                for cand in idx.get((round(x, 3), round(y, 3)), []):
                    if abs(cand[0] - x) < 0.0003 and abs(cand[1] - y) < 0.0003:
                        return piece['mp']
        return None

    def road_miles(ps):
        total = 0
        for p in ps:
            for (x0, y0), (x1, y1) in zip(p['c'], p['c'][1:]):
                total += (((x1 - x0) * 0.81 * 69.17) ** 2 + ((y1 - y0) * 69.17) ** 2) ** 0.5   # miles (cos 36 deg = 0.81)
        return total

    def mid(piece):
        return piece['c'][len(piece['c']) // 2]

    def line_end(pieces, desc, name):
        """Which end of the road (lowest or highest milepost) a 'county line' or 'state line' is at."""
        lo = min(pieces, key=lambda p: p['mp'])
        hi = max(pieces, key=lambda p: p['mp'])
        text = desc.lower()
        for state, side in STATE_SIDE.items():
            if state + ' state line' in text or state + ' line' in text:
                pick = {'north': lambda p: mid(p)[1], 'south': lambda p: -mid(p)[1], 'west': lambda p: -mid(p)[0]}[side]
                return 'hi' if pick(hi) > pick(lo) else 'lo'
        m = re.search(r'([a-z]+(?: [a-z]+)?) county line', text)
        if m:
            other = COUNTY_CODE.get(m.group(1).strip()) or COUNTY_CODE.get(m.group(1).split()[-1])
            # the same road on the other side of the line, or else any road the table names there
            neighbor = by_route.get((name, other)) or [p for (n, c), ps in by_route.items() if c == other for p in ps]
            if neighbor:
                pts = [pt for p in neighbor for pt in p['c'][::4]]

                def gap(piece):
                    return min((x - px) ** 2 + (y - py) ** 2 for x, y in (piece['c'][0], piece['c'][-1]) for px, py in pts)
                return 'hi' if gap(hi) < gap(lo) else 'lo'
        return None

    for r in rows:
        if len(r) < 4:
            note('short row')
            continue
        route_cell, county_cell, kind_cell, desc = r[0], r[1], r[2], r[3]
        ordinance = r[4] if len(r) > 4 else ''
        effective = r[5] if len(r) > 5 else ''
        k = kind_cell.lower()
        if 'lane' in k or 'information' in k or 'station' in k or 'temporary' in k or 'right lane' in desc.lower():
            note('left out: lane rules, truck stop stations, temporary')
            continue
        m = re.match(r'\s*(I|US|NC|SR)\s*-?\s*(\d{1,4})\s*$', route_cell)
        county = COUNTY_CODE.get(county_cell.strip().lower())
        if not m or not county:
            note('left out: business/alternate route or no county')
            continue
        name = route_name(*m.groups())
        pieces = by_route.get((name, county), [])
        if not pieces:
            note('left out: road not found')
            continue
        others = [route_name(a, b) for a, b in ROUTE_RE.findall(desc) if route_name(a, b) != name]
        mps = [mp for mp in (anchor_mp(pieces, by_route.get((o, county), [])) for o in others[:2]) if mp is not None]
        end = line_end(pieces, desc, name) if len(mps) == 1 and ' line' in desc.lower() else None
        if len(mps) == 2:
            lo, hi = sorted(mps)
            chosen, how = [p for p in pieces if lo <= p['mp'] <= hi], 'between two roads'
        elif len(mps) == 1 and end:
            up = [p for p in pieces if p['mp'] >= mps[0]]
            down = [p for p in pieces if p['mp'] <= mps[0]]
            chosen, other_side = (up, down) if end == 'hi' else (down, up)
            # The named road sits at one end: if the side picked is next to nothing, the line is the other way
            if road_miles(chosen) < 0.3 <= road_miles(other_side):
                chosen = other_side
            how = 'from a road to a county or state line'
        else:
            chosen, how = pieces, 'whole route in the county (approximate)'
        if not chosen:
            chosen, how = pieces, 'whole route in the county (approximate)'
        note('placed: ' + how)
        kind = ('weight' if 'weight' in k or re.search(r'\d[\d,]*\s*(lb|pound)', desc, re.I)
                else 'length' if re.search(r'\d+\s*(ft|feet)', desc, re.I) else 'no')
        street = next((p['street'] for p in chosen if p['street']), '')
        entries.append({'n': name.replace('-', ' ') + (' (' + street.title() + ')' if street else ''),
                        'c': county_cell.title(), 't': kind_cell, 'd': desc, 'o': ordinance, 'e': effective,
                        'a': 0 if how.startswith('whole') else 1})
        i = len(entries) - 1
        for line in merge([p['c'] for p in chosen]):
            out.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': simplify(line)},
                        'properties': {'k': kind, 'i': i}})
    print(json.dumps(stats, indent=1))
    # The rule text is stored once per restriction ("entries"); each road piece points to it with i
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","entries":' + json.dumps(entries, separators=(',', ':')) +
                ',"features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in out))
        f.write('\n]}\n')
    print('wrote %s: %d restrictions, %d road pieces, %.1f MB' % (OUT, len(entries), len(out),
                                                                  os.path.getsize(OUT) / 1e6))


if __name__ == '__main__':
    {'export': export, 'build': build}[sys.argv[1] if len(sys.argv) > 1 else 'build']()
