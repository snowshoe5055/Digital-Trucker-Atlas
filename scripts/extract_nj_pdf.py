"""Pull New Jersey's large-truck networks out of NJDOT's Large Truck Map PDF.

The PDF (data/raw/nj-large-truck-map.pdf, NJDOT, dated 01/03/2024) is a vector
map: each road is a drawn line, colored by its legend:
  black, 1.68 pt  -> NJ Access Network
  orange, 5.04 pt -> National Network
  blue, 3.12 pt   -> Trucks Restricted (for 102-inch trucks and doubles)

The map is in a flat map projection (New Jersey State Plane, a transverse
Mercator), so PDF positions relate to projected coordinates by one straight
(affine) transform. We find it by lining the PDF's orange National Network up
with the real federal National Network (data/raw/nj-national-network.geojson),
then convert everything to longitude/latitude.

Writes data/nj-truck-network.geojson. Run by hand: python3 scripts/extract_nj_pdf.py
Needs pdfplumber and numpy.
"""
import json
import math

import numpy as np
import pdfplumber

PDF = 'data/raw/nj-large-truck-map.pdf'
NN = 'data/raw/nj-national-network.geojson'
OUT = 'data/nj-truck-network.geojson'

CLASSES = {
    'access': ('(0.0, 0.0, 0.0)', 1.68),
    'national': ('(1.0, 0.66667, 0.0)', 5.04),
    'restricted': ('(0.0, 0.36078, 0.90196)', 3.12),
}
LEGEND_BOX = (480, 1220, 1320, 1580)   # PDF points (x0, top, x1, bottom): skip the legend's sample lines

# ---- Transverse Mercator (GRS80), New Jersey State Plane center line ----
A = 6378137.0
F = 1 / 298.257222101
E2 = F * (2 - F)
EP2 = E2 / (1 - E2)
LON0 = math.radians(-74.5)
LAT0 = math.radians(38 + 50 / 60)
K0 = 0.9999


def meridian(phi):
    e4, e6 = E2 * E2, E2 ** 3
    return A * ((1 - E2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi
                - (3 * E2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * math.sin(2 * phi)
                + (15 * e4 / 256 + 45 * e6 / 1024) * math.sin(4 * phi)
                - (35 * e6 / 3072) * math.sin(6 * phi))


M0 = meridian(LAT0)


def to_tm(lon, lat):
    phi, lam = math.radians(lat), math.radians(lon)
    n = A / math.sqrt(1 - E2 * math.sin(phi) ** 2)
    t = math.tan(phi) ** 2
    c = EP2 * math.cos(phi) ** 2
    a = (lam - LON0) * math.cos(phi)
    x = K0 * n * (a + (1 - t + c) * a ** 3 / 6 + (5 - 18 * t + t * t + 72 * c - 58 * EP2) * a ** 5 / 120)
    y = K0 * (meridian(phi) - M0 + n * math.tan(phi) * (a * a / 2 + (5 - t + 9 * c + 4 * c * c) * a ** 4 / 24
                                                       + (61 - 58 * t + t * t + 600 * c - 330 * EP2) * a ** 6 / 720))
    return x, y


def from_tm(x, y):
    m = M0 + y / K0
    mu = m / (A * (1 - E2 / 4 - 3 * E2 ** 2 / 64 - 5 * E2 ** 3 / 256))
    e1 = (1 - math.sqrt(1 - E2)) / (1 + math.sqrt(1 - E2))
    phi1 = (mu + (3 * e1 / 2 - 27 * e1 ** 3 / 32) * math.sin(2 * mu)
            + (21 * e1 ** 2 / 16 - 55 * e1 ** 4 / 32) * math.sin(4 * mu)
            + (151 * e1 ** 3 / 96) * math.sin(6 * mu) + (1097 * e1 ** 4 / 512) * math.sin(8 * mu))
    n1 = A / math.sqrt(1 - E2 * math.sin(phi1) ** 2)
    t1 = math.tan(phi1) ** 2
    c1 = EP2 * math.cos(phi1) ** 2
    r1 = A * (1 - E2) / (1 - E2 * math.sin(phi1) ** 2) ** 1.5
    d = x / (n1 * K0)
    lat = phi1 - (n1 * math.tan(phi1) / r1) * (d * d / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1 * c1 - 9 * EP2) * d ** 4 / 24
                                               + (61 + 90 * t1 + 298 * c1 + 45 * t1 * t1 - 252 * EP2 - 3 * c1 * c1) * d ** 6 / 720)
    lon = LON0 + (d - (1 + 2 * t1 + c1) * d ** 3 / 6
                  + (5 - 2 * c1 + 28 * t1 - 3 * c1 * c1 + 8 * EP2 + 24 * t1 * t1) * d ** 5 / 120) / math.cos(phi1)
    return math.degrees(lon), math.degrees(lat)


# ---- Reading the PDF ----
def in_legend(pts):
    x0, t0, x1, b1 = LEGEND_BOX
    return all(x0 <= x <= x1 and t0 <= y <= b1 for x, y in pts)


def pdf_lines():
    page = pdfplumber.open(PDF).pages[0]
    out = {k: [] for k in CLASSES}
    for obj in page.curves + page.lines:
        color, width = str(obj.get('stroking_color')), round(obj.get('linewidth') or 0, 2)
        for name, (c, w) in CLASSES.items():
            if color == c and width == w and len(obj['pts']) >= 2 and not in_legend(obj['pts']):
                out[name].append([(float(x), float(y)) for x, y in obj['pts']])
    return out


def densify(lines, step):
    """Points every `step` units along the lines."""
    pts = []
    for line in lines:
        for (x0, y0), (x1, y1) in zip(line, line[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / step))
            for i in range(n):
                pts.append((x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n))
    return np.array(pts)


def nearest(src, dst):
    """For each src point, the nearest dst point and distance (chunked brute force)."""
    idx = np.empty(len(src), dtype=int)
    dist = np.empty(len(src))
    for i in range(0, len(src), 2000):
        d2 = ((src[i:i + 2000, None, :] - dst[None, :, :]) ** 2).sum(-1)
        idx[i:i + 2000] = d2.argmin(1)
        dist[i:i + 2000] = np.sqrt(d2.min(1))
    return dst[idx], dist


def fit_affine(src, dst):
    m = np.hstack([src, np.ones((len(src), 1))])
    coef, *_ = np.linalg.lstsq(m, dst, rcond=None)
    return coef   # 3x2


def apply(coef, pts):
    return np.hstack([pts, np.ones((len(pts), 1))]) @ coef


def main():
    lines = pdf_lines()
    for k, v in lines.items():
        print('%s: %d pieces in the PDF' % (k, len(v)))

    nn = json.load(open(NN))['features']
    real = []
    for f in nn:
        g = f['geometry']
        parts = g['coordinates'] if g['type'] == 'MultiLineString' else [g['coordinates']]
        real += [[to_tm(lon, lat) for lon, lat in part] for part in parts]
    real_pts = densify(real, 150)                       # every 150 m
    pdf_pts = densify(lines['national'], 1.5)           # every 1.5 pt (~150 m)
    print('alignment points: %d from the PDF, %d real' % (len(pdf_pts), len(real_pts)))

    # Start by matching the box around the PDF's Access Network (it reaches nearly every corner of
    # the state) to New Jersey's own box, then refine against the real National Network (ICP)
    nj_lo = to_tm(-75.56, 38.93)
    nj_hi = to_tm(-73.89, 41.36)
    acc = densify(lines['access'], 5)
    sx = (nj_hi[0] - nj_lo[0]) / np.ptp(acc[:, 0])
    sy = (nj_hi[1] - nj_lo[1]) / np.ptp(acc[:, 1])
    coef = np.array([[sx, 0], [0, -sy], [0, 0]], dtype=float)
    coef[2] = [nj_lo[0] - sx * acc[:, 0].min(), nj_lo[1] + sy * acc[:, 1].max()]
    _, dist = nearest(apply(coef, pdf_pts), real_pts)
    print('first guess: median %.0f m off' % np.median(dist))
    for rnd in range(40):
        moved = apply(coef, pdf_pts)
        match, dist = nearest(moved, real_pts)
        cut = np.percentile(dist, 80) if rnd < 10 else min(np.percentile(dist, 90), 400)
        keep = dist <= cut
        coef = fit_affine(pdf_pts[keep], match[keep])
    moved = apply(coef, pdf_pts)
    _, dist = nearest(moved, real_pts)
    print('fit: median %.0f m, 90%% within %.0f m of the real National Network' % (np.median(dist), np.percentile(dist, 90)))

    features = []
    for kind, pieces in lines.items():
        for line in pieces:
            xy = apply(coef, np.array(line))
            coords = [[round(c, 5) for c in from_tm(x, y)] for x, y in xy]
            features.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': coords},
                             'properties': {'network': kind}})
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(x, separators=(',', ':')) for x in features))
        f.write('\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(features)))


if __name__ == '__main__':
    main()
