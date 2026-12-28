"""Toll roads from OpenStreetMap, only for states where FHWA's HPMS lists none (fallback, as everywhere else).

HPMS 2024 (scripts/fetch_tolls.py -> data/toll-roads.geojson) has no toll sections for some states that do
have toll roads (California, Alabama, Georgia and South Carolina when this was written). The data job cuts
roads tagged toll=yes or toll:hgv=yes out of each state's OpenStreetMap file (osm-results/tolls-<state>.geojsonseq,
copied to /tmp); this script keeps the states HPMS doesn't cover and writes data/toll-roads-osm.geojson
in the same form (st, n, r) plus src=osm. © OpenStreetMap contributors, ODbL.
"""
import glob
import json
import os
import re

from shapely.geometry import LineString, MultiLineString
from shapely.ops import linemerge

HPMS = 'data/toll-roads.geojson'
OUT = 'data/toll-roads-osm.geojson'
TOLERANCE = 0.0001
SLUGS = {'new-york': 'NY', 'new-hampshire': 'NH', 'vermont': 'VT', 'maine': 'ME', 'delaware': 'DE',
         'rhode-island': 'RI', 'connecticut': 'CT', 'virginia': 'VA', 'west-virginia': 'WV',
         'north-carolina': 'NC', 'south-carolina': 'SC', 'ohio': 'OH', 'pennsylvania': 'PA', 'kentucky': 'KY',
         'michigan': 'MI', 'georgia': 'GA', 'tennessee': 'TN', 'florida': 'FL', 'alabama': 'AL',
         'california': 'CA', 'indiana': 'IN', 'alaska': 'AK', 'puerto-rico': 'PR', 'mississippi': 'MS',
         'louisiana': 'LA', 'arkansas': 'AR', 'missouri': 'MO', 'iowa': 'IA', 'minnesota': 'MN'}
ROADS = {'motorway', 'trunk', 'primary', 'secondary', 'motorway_link', 'trunk_link', 'primary_link'}
# Keep numbered routes and named toll facilities. Drops what OpenStreetMap also tags toll=yes but a truck
# atlas shouldn't show as a toll road: park entrance roads (Tioga Road, Lassen Park Road), private scenic
# drives (17-Mile Drive's Spanish Bay Road), and Mexican highways at the edge of the state download.
FACILITY = re.compile(r'Bridge|Tunnel|Toll|Turnpike|Express ?way|Express ?Lanes|Corridor|Causeway|Parkway', re.I)
LANES = re.compile(r'\bExpress ?Lanes\b|\bEXPR\b|\bHOV\b|\bHOT\b', re.I)


def keep(name, ref):
    if re.match(r'MEX\b', ref) or re.match(r'MEX\b', name):
        return False
    return bool(ref) or bool(FACILITY.search(name))


def main():
    covered = set()
    try:
        with open(HPMS) as f:
            covered = {x['properties'].get('st') for x in json.load(f).get('features', [])}
    except (OSError, ValueError):
        pass
    groups = {}
    for path in sorted(glob.glob('/tmp/tolls-*.geojsonseq')):
        slug = os.path.basename(path)[len('tolls-'):-len('.geojsonseq')]
        st = SLUGS.get(slug)
        if not st or st in covered:
            continue
        n = 0
        with open(path) as f:
            for line in f:
                line = line.strip().lstrip('\x1e')
                if not line:
                    continue
                feat = json.loads(line)
                g, p = feat.get('geometry') or {}, feat.get('properties') or {}
                if g.get('type') != 'LineString' or p.get('highway') not in ROADS:
                    continue
                if p.get('toll') != 'yes' and p.get('toll:hgv') != 'yes':
                    continue
                name = ' '.join(str(p.get('name') or '').split())
                ref = ' '.join(str(p.get('ref') or '').split())
                if not keep(name, ref):
                    continue
                groups.setdefault((st, name, ref), []).append(LineString(g['coordinates']))
                n += 1
        print('%s: %d toll ways from OpenStreetMap' % (st, n))
    features = []
    for (st, name, ref), lines in groups.items():
        merged = linemerge(MultiLineString(lines)).simplify(TOLERANCE, preserve_topology=False)
        parts = list(merged.geoms) if merged.geom_type == 'MultiLineString' else [merged]
        coords = [[[round(x, 5), round(y, 5)] for x, y in p.coords] for p in parts if p.length > 0]
        coords = [c for c in coords if len(c) >= 2]
        if not coords:
            continue
        geom = {'type': 'LineString', 'coordinates': coords[0]} if len(coords) == 1 else \
               {'type': 'MultiLineString', 'coordinates': coords}
        props = {'st': st, 'src': 'osm'}
        if LANES.search(name) or LANES.search(ref):
            props['ml'] = 1
        if name:
            props['n'] = name[:80]
        if ref:
            props['r'] = ref.replace(';', ' / ')[:40]
        features.append({'type': 'Feature', 'geometry': geom, 'properties': props})
    if not features and os.path.exists(OUT):
        print('No OpenStreetMap toll roads this run; keeping', OUT)
        return
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('Wrote %s: %d toll roads for states HPMS leaves out' % (OUT, len(features)))


if __name__ == '__main__':
    main()
