#!/usr/bin/env python3
"""Turn NJDOT's large-truck shapefiles into data/nj-truck-network.geojson.

NJDOT's GIS Unit sent these files on 2026-12-14 with a letter saying they are
open source data and may be used in the Atlas (docs/permissions/).

Input (data/raw/njdot/): NationalNetwork, NJAccessNetwork, TrucksProhibited
(.shp/.dbf/.prj), polylines in NJ State Plane feet (NAD83, EPSG:3424).
Plain Python, no GIS libraries: reads the shapefile and DBF directly and
converts State Plane to latitude/longitude with the transverse Mercator
inverse formulas (Snyder, USGS Professional Paper 1395).

Run: python3 scripts/convert_njdot_shapefiles.py
"""
import json
import math
import os
import re
import struct

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, 'data', 'raw', 'njdot')
OUT = os.path.join(ROOT, 'data', 'nj-truck-network.geojson')

LAYERS = [('NationalNetwork', 'national'), ('NJAccessNetwork', 'access'), ('TrucksProhibited', 'restricted')]

# ---- NJ State Plane (FIPS 2900), NAD83, US survey feet ----
A = 6378137.0
F = 1 / 298.257222101
E2 = F * (2 - F)
EP2 = E2 / (1 - E2)
K0 = 0.9999
LON0 = math.radians(-74.5)
LAT0 = math.radians(38.0 + 50.0 / 60.0)
FE = 492125.0
FOOT = 1200.0 / 3937.0


def meridian(phi):
    e4, e6 = E2 * E2, E2 ** 3
    return A * ((1 - E2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi
                - (3 * E2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * phi)
                + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * phi)
                - (35 * e6 / 3072) * math.sin(6 * phi))


M0 = meridian(LAT0)
E1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))


def to_lonlat(x_ft, y_ft):
    x = (x_ft - FE) * FOOT
    y = y_ft * FOOT
    m = M0 + y / K0
    mu = m / (A * (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256))
    phi1 = (mu + (3 * E1 / 2 - 27 * E1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * E1 ** 2 / 16 - 55 * E1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * E1 ** 3 / 96) * math.sin(6 * mu)
            + (1097 * E1 ** 4 / 512) * math.sin(8 * mu))
    s, c, t = math.sin(phi1), math.cos(phi1), math.tan(phi1)
    c1 = EP2 * c * c
    t1 = t * t
    n1 = A / math.sqrt(1 - E2 * s * s)
    r1 = A * (1 - E2) / (1 - E2 * s * s) ** 1.5
    d = x / (n1 * K0)
    lat = phi1 - (n1 * t / r1) * (d * d / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * EP2) * d ** 4 / 24
                                  + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * EP2 - 3 * c1 * c1) * d ** 6 / 720)
    lon = LON0 + (d - (1 + 2 * t1 + c1) * d ** 3 / 6
                  + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * EP2 + 24 * t1 * t1) * d ** 5 / 120) / c
    return round(math.degrees(lon), 6), round(math.degrees(lat), 6)


# ---- shapefile and DBF readers ----
def read_dbf(path):
    b = open(path, 'rb').read()
    n, header_len, rec_len = struct.unpack('<IHH', b[4:12])
    fields, o = [], 32
    while b[o] != 0x0D:
        fields.append((b[o:o + 11].split(b'\0')[0].decode(), b[o + 16]))
        o += 32
    rows = []
    for i in range(n):
        r = b[header_len + i * rec_len: header_len + (i + 1) * rec_len]
        p, row = 1, {}
        for name, length in fields:
            row[name] = r[p:p + length].decode('cp1252', 'replace').strip()
            p += length
        rows.append(row)
    return rows


def read_shp(path):
    """Yield a list of parts (each a list of [x, y]) per record. Handles polyline, Z and M types."""
    b = open(path, 'rb').read()
    o = 100
    while o < len(b):
        _, length = struct.unpack('>ii', b[o:o + 8])
        rec = b[o + 8: o + 8 + length * 2]
        o += 8 + length * 2
        kind = struct.unpack('<i', rec[:4])[0]
        if kind == 0:
            yield []
            continue
        if kind not in (3, 13, 23):
            raise SystemExit(f'{path}: shape type {kind} is not a polyline')
        nparts, npts = struct.unpack('<ii', rec[36:44])
        starts = list(struct.unpack(f'<{nparts}i', rec[44:44 + 4 * nparts]))
        pts_at = 44 + 4 * nparts
        pts = [struct.unpack('<2d', rec[pts_at + 16 * i: pts_at + 16 * i + 16]) for i in range(npts)]
        starts.append(npts)
        yield [pts[starts[i]:starts[i + 1]] for i in range(nparts)]


# ---- route names from NJDOT's Standard Route Identifier (SRI) ----
INTERSTATE = {'76', '78', '80', '95', '195', '278', '280', '287', '295', '676'}
US = {'1', '9', '22', '30', '40', '46', '130', '202', '206', '322'}
SPECIAL = {'444': 'Garden State Parkway', '446': 'Atlantic City Expressway',
           '700': 'New Jersey Turnpike', '445': 'Palisades Interstate Parkway'}
COUNTY = ['Atlantic', 'Bergen', 'Burlington', 'Camden', 'Cape May', 'Cumberland', 'Essex', 'Gloucester',
          'Hudson', 'Hunterdon', 'Mercer', 'Middlesex', 'Monmouth', 'Morris', 'Ocean', 'Passaic', 'Salem',
          'Somerset', 'Sussex', 'Union', 'Warren']
SUFFIX = {'B': ' Business', 'T': ' Truck', 'S': ' Spur', 'W': 'W', 'M': ' (Mainline)', 'Z': ''}


def route_name(sri):
    sri = sri.strip()
    m = re.match(r'^(\d{4})(\d{4})(.?)', sri)
    if not m:
        return sri
    county, num, suf = m.group(1), str(int(m.group(2))), m.group(3).strip('_')
    suffix = SUFFIX.get(suf, '')
    if county != '0000':
        idx = int(county[:2]) - 1
        where = f' ({COUNTY[idx]} County)' if 0 <= idx < len(COUNTY) else ''
        return f'County Route {num}{suffix}{where}'
    if num in SPECIAL:
        return SPECIAL[num]
    if num == '9' and suf == 'W':
        return 'US 9W'
    if num in INTERSTATE:
        return f'I-{num}{suffix}'
    if num in US:
        return f'US {num}{suffix}'
    if 500 <= int(num) < 600:
        return f'County Route {num}{suffix}'
    return f'NJ {num}{suffix}'


def clean_desc(text):
    text = re.sub(r'^(NJTP|ACE)\s+', '', text)
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r',(?=\S)', ', ', text)                       # "Twp.,Ocean" -> "Twp., Ocean"
    text = re.sub(r'(?<=[a-z])(?=(?:Twp|Boro|City|Co)\.)', ' ', text)  # "MonmouthCo." -> "Monmouth Co."
    text = re.sub(r'(?<=[a-z.])(?=[A-Z][a-z])', ' ', text)      # "WashingtonTwp." -> "Washington Twp."
    text = re.sub(r'\bto(?=(end|beginning|Rte|Rt|US|NJ|I-|Co)\b)', 'to ', text)
    text = re.sub(r'(?<=\.)to\b', ' to', text)                  # "Co.to" -> "Co. to"
    text = re.sub(r'(?<=\d)in\b', ' in', text)                   # "US 1in" -> "US 1 in"
    text = re.sub(r'\bCumber- land\b', 'Cumberland', text)
    return text.strip()


REASONS = {'geometric restraint': 'Geometric restraint (road too tight for big trucks)',
           'geometric restratint': 'Geometric restraint (road too tight for big trucks)',
           'geometric access': 'Geometric restraint (road too tight for big trucks)',
           'executive order': 'Executive Order', 'resolution': 'Local resolution'}


def miles(v):
    try:
        return round(float(v), 2)
    except ValueError:
        return None


def main():
    features, counts = [], {}
    for base, network in LAYERS:
        rows = read_dbf(os.path.join(RAW, base + '.dbf'))
        shapes = list(read_shp(os.path.join(RAW, base + '.shp')))
        if len(rows) != len(shapes):
            raise SystemExit(f'{base}: {len(rows)} rows but {len(shapes)} shapes')
        for row, parts in zip(rows, shapes):
            lines = []
            for part in parts:
                line = []
                for x, y in part:
                    pt = list(to_lonlat(x, y))
                    if not line or line[-1] != pt:
                        line.append(pt)
                if len(line) > 1:
                    lines.append(line)
            if not lines:
                continue
            props = {'network': network, 'route': route_name(row['sri'])}
            desc = clean_desc(row.get('limit_desc', ''))
            if desc and desc.lower() != 'whole route':
                props['where'] = desc
            a, b = miles(row.get('mp_start', '')), miles(row.get('mp_end', ''))
            if a is not None and b is not None and b > a:
                props['mp'] = f'{a:g}–{b:g}'
            reason = REASONS.get(row.get('comment', '').strip().lower())
            if reason and network == 'restricted':
                props['why'] = reason
            geom = ({'type': 'LineString', 'coordinates': lines[0]} if len(lines) == 1
                    else {'type': 'MultiLineString', 'coordinates': lines})
            features.append({'type': 'Feature', 'properties': props, 'geometry': geom})
            counts[network] = counts.get(network, 0) + 1
    out = {'type': 'FeatureCollection',
           'source': 'NJDOT GIS Unit shapefiles (NJ Access Network, National Network, Trucks Prohibited), '
                     'received 2026-12-14; open source per NJDOT letter in docs/permissions',
           'features': features}
    with open(OUT, 'w') as fh:
        json.dump(out, fh, separators=(',', ':'))
    print(counts, f'{os.path.getsize(OUT) / 1e6:.1f} MB')


if __name__ == '__main__':
    main()
