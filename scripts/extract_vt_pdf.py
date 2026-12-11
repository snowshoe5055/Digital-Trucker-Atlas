"""Vermont truck routes from VTrans's "State of Vermont - Truck Routes" map (PDF, November 2022).

The PDF (data/raw/vt-truck-routes-2022.pdf) is a vector map. Each road is a drawn line, colored by its legend:
  blue (0, .44, 1)        National Network, limited access (no overall length limit)
  purple (.66, 0, .52)    National Network (no overall length limit)
  light blue (.75,.82,1)  Urban by-pass, part of VT Truck Route, limited access (no length limit)
  red (1, 0, 0) 8.16 pt   Vermont Truck Route: no permit, 75 ft limit
  orange (1, .67, 0)      Urban avoidance route, part of VT Truck Route (75 ft, no permit)
  gray (.51) 2.64 pt      Remaining state highways: permit required (75 ft limit)
  red/yellow symbol       VT-108 restricted route (Smugglers' Notch); also the VT-9 chain-up area

Instead of tracing the drawn lines (they're simplified), this lines the PDF up with real coordinates
(Vermont State Plane, a transverse Mercator; one affine fit against the federal National Network),
then labels each real Vermont numbered-highway piece from OpenStreetMap (data/raw/vt-state-roads.geojson)
by the map color under it. So the app gets real road shapes with VTrans's classes.

Writes data/vt-truck-routes.geojson (k: route = Vermont Truck Route, permit = permit needed,
restricted = VT-108 notch). Run by hand: python3 scripts/extract_vt_pdf.py   (needs pdfplumber, numpy, scipy)
"""
import json
import math
import os
import sys

import numpy as np
import pdfplumber

sys.path.insert(0, os.path.dirname(__file__))
import extract_nj_pdf as tm   # transverse Mercator math; re-centered for Vermont below

tm.LON0 = math.radians(-72.5)
tm.LAT0 = math.radians(42.5)
tm.K0 = 0.999964286
tm.M0 = tm.meridian(tm.LAT0)

PDF = 'data/raw/vt-truck-routes-2022.pdf'
NN = 'data/raw/vt-national-network.geojson'
ROADS = 'data/raw/vt-state-roads.geojson'
OUT = 'data/vt-truck-routes.geojson'

BLUE = '(0.0, 0.43922, 1.0)'
CLASSES = {   # (color, widths or None for any)
    'nn': [(BLUE, None), ('(0.65882, 0.0, 0.51765)', None)],
    'bypass': [('(0.7451, 0.82353, 1.0)', None)],
    'route': [('(1.0, 0.0, 0.0)', (8.16,))],
    'urban': [('(1.0, 0.66667, 0.0)', (8.16,))],
    'permit': [('(0.5098, 0.5098, 0.5098)', (2.64,))],
    'restricted': [('(1.0, 1.0, 0.05098)', (10.08,))],
}
# PDF points (x0, top, x1, bottom) to skip: the insets (not to scale) and the legend
SKIP_BOXES = [(1780, 0, 2448, 3168), (1150, 1960, 1760, 2610), (1090, 2640, 1770, 3100)]
RULES = {
    'route': 'Vermont Truck Route: no permit needed, 75 ft overall length limit.',
    'urban': 'Vermont Truck Route (urban avoidance route): no permit needed, 75 ft overall length limit.',
    'bypass': 'Vermont Truck Route (urban by-pass, limited access): no overall length limit.',
    'permit': 'Not a Vermont Truck Route: a permit is required, 75 ft overall length limit.',
    'restricted': 'Restricted route: VT-108 through Smugglers\' Notch is closed to tractor-trailers and long vehicles.',
    'chain': 'Chain-up area (VT-9, Woodford): trucks may need chains in winter.',
}


def skipped(x, y):
    return any(x0 <= x <= x1 and t <= y <= b for x0, t, x1, b in SKIP_BOXES)


def frame(pts):
    """A drawn rectangle (inset outline): only straight horizontal and vertical sides."""
    if len(pts) < 2 or len(pts) > 6:
        return False
    sides = list(zip(pts, pts[1:]))
    return all(abs(a[0] - b[0]) < 0.5 or abs(a[1] - b[1]) < 0.5 for a, b in sides) and \
        sum(math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in sides) > 100


def pdf_lines():
    page = pdfplumber.open(PDF).pages[0]
    out = {k: [] for k in CLASSES}
    for obj in page.curves + page.lines:
        color, width = str(obj.get('stroking_color')), round(obj.get('linewidth') or 0, 2)
        for name, styles in CLASSES.items():
            if any(color == c and (w is None or width in w) for c, w in styles):
                pts = [(float(x), float(y)) for x, y in obj['pts']]
                pts = [p for p in pts if not skipped(*p)]
                if frame(pts):
                    continue   # the blue inset boxes
                if len(pts) >= 2:
                    out[name].append(pts)
    return out


def main():
    lines = pdf_lines()
    for k, v in lines.items():
        print('%s: %d pieces in the PDF' % (k, len(v)))

    # 1. Line the PDF up with real roads: every numbered highway the PDF draws is a real state highway
    from scipy.spatial import cKDTree
    real = []
    for f in json.load(open(ROADS))['features']:
        real.append([tm.to_tm(lon, lat) for lon, lat in f['geometry']['coordinates']])
    real_pts = tm.densify(real, 100)
    real_tree = cKDTree(real_pts)
    pdf_pts = tm.densify(lines['nn'] + lines['bypass'] + lines['route'] + lines['urban'] + lines['permit'], 2)
    print('alignment points: %d from the PDF, %d real' % (len(pdf_pts), len(real_pts)))
    pdf_pts = pdf_pts[pdf_pts[:, 0] < 1700]   # stray route stubs by the insets
    # Coarse search for a starting point (scale and shift), scored by how many PDF points land within
    # 300 m of a real highway; then fine-tune (ICP). The map turns out to be Vermont State Plane at
    # about 98.8 m per PDF point, with no rotation.
    sub = pdf_pts[np.random.default_rng(0).choice(len(pdf_pts), min(4000, len(pdf_pts)), replace=False)]
    lo, hi = tm.to_tm(-73.43, 42.73), tm.to_tm(-71.47, 45.01)
    cx, cy = sub.mean(0)
    real_c = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
    best = (-1, None)
    for scale in np.linspace(90, 110, 21):
        for dx in range(-30000, 30001, 3000):
            for dy in range(-30000, 30001, 3000):
                c = np.array([[scale, 0], [0, -scale], [real_c[0] + dx - scale * cx, real_c[1] + dy + scale * cy]])
                d, _ = real_tree.query(tm.apply(c, sub))
                score = (d < 300).mean()
                if score > best[0]:
                    best = (score, c)
    coef = best[1]
    print('coarse start: %.0f%% of points near a highway' % (best[0] * 100))
    for rnd in range(60):
        dist, idx = real_tree.query(tm.apply(coef, pdf_pts))
        cut = np.percentile(dist, 80) if rnd < 15 else min(np.percentile(dist, 90), 250)
        keep = dist <= cut
        coef = tm.fit_affine(pdf_pts[keep], real_pts[idx[keep]])
    dist, _ = real_tree.query(tm.apply(coef, pdf_pts))
    print('fit: median %.0f m, 90%% within %.0f m of real highways' % (np.median(dist), np.percentile(dist, 90)))

    # 2. PDF class lines in real meters
    class_pts, class_ids = [], []
    names = list(CLASSES)
    for i, name in enumerate(names):
        pts = tm.densify(lines[name], 1.0)
        if len(pts):
            class_pts.append(tm.apply(coef, pts))
            class_ids += [i] * len(pts)
    class_pts = np.vstack(class_pts)
    class_ids = np.array(class_ids)
    # The gray "remaining state highways" line is also drawn under every colored road, so a colored
    # class wins whenever most of the road runs along one; gray only when nothing else is there.
    permit_id = names.index('permit')
    colored = class_ids != permit_id
    tree_colored = cKDTree(class_pts[colored])
    ids_colored = class_ids[colored]
    tree_gray = cKDTree(class_pts[~colored])

    # 3. Label each real road piece by the PDF color under it (vote over points within 120 m)
    out, counts = [], {}
    for f in json.load(open(ROADS))['features']:
        coords = f['geometry']['coordinates']
        xy = tm.densify([[tm.to_tm(lon, lat) for lon, lat in coords]], 100)
        if not len(xy):
            xy = np.array([tm.to_tm(*coords[0])])
        dist, idx = tree_colored.query(xy)
        near = dist <= 120
        if near.mean() >= 0.5:
            votes = np.bincount(ids_colored[idx[near]], minlength=len(names))
            kind = names[int(votes.argmax())]
        else:
            gdist, _ = tree_gray.query(xy)
            if (gdist <= 120).mean() < 0.6:
                continue
            kind = 'permit'
        if kind == 'restricted' and coords[0][1] < 43.5:
            kind = 'chain'   # the same symbol marks the VT-9 chain-up area near Woodford
        counts[kind] = counts.get(kind, 0) + 1
        if kind == 'nn' or str(f['properties'].get('ref', '')).startswith('I '):
            continue   # interstates and the National Network: the federal layer already shows these
        p = f['properties']
        out.append({'type': 'Feature', 'properties': {
            'k': {'route': 'route', 'urban': 'route', 'bypass': 'route'}.get(kind, kind),
            'n': ' '.join(x for x in (p.get('ref', ''), p.get('name', '')) if x), 'd': RULES[kind]},
            'geometry': {'type': 'LineString', 'coordinates': coords}})
    print('road pieces labeled:', json.dumps(counts))
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in out))
        f.write('\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(out)))


if __name__ == '__main__':
    main()
