"""Mississippi state highways held to 57,650 lb, from MDOT's "Legal Truck Weight Limits" map (PDF, July 2020).

The PDF (data/raw/ms-legal-truck-weights-2020.pdf, MDOT Planning Division) is a vector map of the state
highway system. Each highway is a drawn line colored by its legal gross load:
  red (1, .105, .105) 3.48 pt   U.S. highways, 80,000 lb ("red line", Table III)
  red (1, .105, .105) 2.4 pt    state highways, 80,000 lb
  black 1.68 pt                 state highways, 57,650 lb ("black line", Table I, Miss. Code 63-5-29)
  (Interstates are drawn black/white and are always 80,000 lb.)

Like scripts/extract_vt_pdf.py, this does not trace the drawn lines. It lines the PDF up with real
coordinates (Mississippi State Plane, a transverse Mercator; one affine fit against real numbered highways)
and then labels each real numbered-highway piece from OpenStreetMap (data/raw/ms-state-roads.geojson)
by the map color under it, so the app gets real road shapes with MDOT's weight class.

Writes data/ms-truck-weights.geojson: only the 57,650 lb state highways (everything else on the state
system is 80,000 lb), each with its route name (n); the rule text is in index.html (msInfo). Run by hand: python3 scripts/extract_ms_pdf.py   (needs pdfplumber, numpy, scipy)
"""
import json
import math
import os
import re
import sys

import numpy as np
import pdfplumber

sys.path.insert(0, os.path.dirname(__file__))
import extract_nj_pdf as tm   # transverse Mercator math; re-centered for Mississippi below

PDF = 'data/raw/ms-legal-truck-weights-2020.pdf'
ROADS = 'data/raw/ms-state-roads.geojson'
OUT = 'data/ms-truck-weights.geojson'
RED = '(1.0, 0.105, 0.105)'
CLASSES = {
    'heavy': [(RED, (2.4, 3.48))],
    'light': [('(0.0, 0.0, 0.0)', (1.68,))],
}
SKIP_BOXES = [(80, 40, 420, 270)]   # PDF points (x0, top, x1, bottom): the legend's sample lines
ZONES = {  # Mississippi State Plane (NAD83): east and west zones; the better fit is used
    'east': (-88.833333, 29.5, 0.99995),
    'west': (-90.333333, 29.5, 0.99995),
}

def simplify(coords, tol_m):
    """Douglas-Peucker in meters, to keep the file small (the app loads it whole)."""
    if len(coords) < 3:
        return coords
    xy = [tm.to_tm(lon, lat) for lon, lat in coords]
    keep = [False] * len(xy)
    keep[0] = keep[-1] = True
    stack = [(0, len(xy) - 1)]
    while stack:
        a, b = stack.pop()
        (x0, y0), (x1, y1) = xy[a], xy[b]
        dx, dy = x1 - x0, y1 - y0
        seg = math.hypot(dx, dy) or 1e-9
        best, at = 0, None
        for i in range(a + 1, b):
            d = abs(dy * (xy[i][0] - x0) - dx * (xy[i][1] - y0)) / seg
            if d > best:
                best, at = d, i
        if at is not None and best > tol_m:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [c for c, k in zip(coords, keep) if k]


def zone(name):
    lon0, lat0, k0 = ZONES[name]
    tm.LON0, tm.LAT0, tm.K0 = math.radians(lon0), math.radians(lat0), k0
    tm.M0 = tm.meridian(tm.LAT0)


def skipped(x, y):
    return any(x0 <= x <= x1 and t <= y <= b for x0, t, x1, b in SKIP_BOXES)


def pdf_lines():
    page = pdfplumber.open(PDF).pages[0]
    out = {k: [] for k in CLASSES}
    for obj in page.curves + page.lines:
        color, width = str(obj.get('stroking_color')), round(obj.get('linewidth') or 0, 2)
        for name, styles in CLASSES.items():
            if any(color == c and width in w for c, w in styles):
                pts = [(float(x), float(y)) for x, y in obj['pts'] if not skipped(float(x), float(y))]
                if len(pts) >= 2:
                    out[name].append(pts)
    return out


def fit(lines, roads):
    """Affine fit of PDF points onto real numbered highways (meters in the current zone)."""
    from scipy.spatial import cKDTree
    real = [[tm.to_tm(lon, lat) for lon, lat in f['geometry']['coordinates']] for f in roads]
    real_pts = tm.densify(real, 100)
    tree = cKDTree(real_pts)
    pdf_pts = tm.densify(lines['heavy'] + lines['light'], 2)
    sub = pdf_pts[np.random.default_rng(0).choice(len(pdf_pts), min(4000, len(pdf_pts)), replace=False)]
    lo, hi = tm.to_tm(-91.65, 30.17), tm.to_tm(-88.10, 34.996)
    cx, cy = (sub[:, 0].min() + sub[:, 0].max()) / 2, (sub[:, 1].min() + sub[:, 1].max()) / 2
    real_c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    guess = (hi[1] - lo[1]) / np.ptp(sub[:, 1])
    best = (-1, None)
    for scale in np.linspace(guess * 0.9, guess * 1.1, 21):
        for dx in range(-40000, 40001, 4000):
            for dy in range(-40000, 40001, 4000):
                c = np.array([[scale, 0], [0, -scale], [real_c[0] + dx - scale * cx, real_c[1] + dy + scale * cy]])
                d, _ = tree.query(tm.apply(c, sub))
                score = (d < 500).mean()
                if score > best[0]:
                    best = (score, c)
    coef = best[1]
    for rnd in range(60):
        dist, idx = tree.query(tm.apply(coef, pdf_pts))
        cut = np.percentile(dist, 80) if rnd < 15 else min(np.percentile(dist, 90), 400)
        keep = dist <= cut
        coef = tm.fit_affine(pdf_pts[keep], real_pts[idx[keep]])
    dist, _ = tree.query(tm.apply(coef, pdf_pts))
    return coef, float(np.median(dist)), float(np.percentile(dist, 90)), best[0]


def main():
    from scipy.spatial import cKDTree
    lines = pdf_lines()
    for k, v in lines.items():
        print('%s: %d pieces in the PDF' % (k, len(v)))
    roads = json.load(open(ROADS))['features']
    results = {}
    for name in ZONES:
        zone(name)
        results[name] = fit(lines, roads)
        print('%s zone: coarse %.0f%%, median %.0f m, 90%% within %.0f m' % (name, results[name][3] * 100, *results[name][1:3]))
    name = min(results, key=lambda n: results[n][1])
    zone(name)
    coef = results[name][0]
    print('using the %s zone' % name)

    # Class lines in real meters, then each real road piece takes the color most of it runs along
    names = list(CLASSES)
    class_pts, class_ids = [], []
    for i, k in enumerate(names):
        pts = tm.densify(lines[k], 1.0)
        class_pts.append(tm.apply(coef, pts))
        class_ids += [i] * len(pts)
    class_pts = np.vstack(class_pts)
    class_ids = np.array(class_ids)
    tree = cKDTree(class_pts)
    near_m = max(250, 2.5 * results[name][1])
    out, counts = [], {}
    for f in roads:
        ref = f['properties'].get('ref', '')
        if re.search(r'\b(US|I)\b', ref) or not re.search(r'\bMS\b', ref):
            continue   # U.S. highways and Interstates are all 80,000 lb
        coords = f['geometry']['coordinates']
        xy = tm.densify([[tm.to_tm(lon, lat) for lon, lat in coords]], 100)
        if not len(xy):
            xy = np.array([tm.to_tm(*coords[0])])
        dist, idx = tree.query(xy)
        near = dist <= near_m
        if near.mean() < 0.5:
            counts['not on the map'] = counts.get('not on the map', 0) + 1
            continue
        votes = np.bincount(class_ids[idx[near]], minlength=len(names))
        kind = names[int(votes.argmax())]
        counts[kind] = counts.get(kind, 0) + 1
        if kind != 'light':
            continue
        p = f['properties']
        out.append({'type': 'Feature', 'properties': {'n': ' '.join(x for x in (ref, p.get('name', '')) if x)},
                    'geometry': {'type': 'LineString', 'coordinates': simplify(coords, 8)}})
    print('road pieces labeled:', json.dumps(counts))
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in out))
        f.write('\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(out)))


if __name__ == '__main__':
    main()
