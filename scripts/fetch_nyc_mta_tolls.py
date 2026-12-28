"""New York City's MTA toll bridges and tunnels, drawn from the city's own street centerline map.

FHWA's HPMS toll list has the Port Authority crossings (George Washington Bridge, Lincoln and Holland tunnels,
Goethals, Bayonne, Outerbridge) but not the nine MTA Bridges and Tunnels crossings. Their lines come from NYC
Planning's Street Centerline (CSCL), NYC Open Data (https://data.cityofnewyork.us/d/inkn-q76z), public data:
the segments named for each bridge or tunnel (not the ramps, bike paths or footbridges).

Writes data/toll-roads-nyc.geojson in the toll layer's form: st, n, op, note, src=nyc.
"""
import json
import time
import urllib.parse
import urllib.request

from shapely.geometry import MultiLineString, LineString
from shapely.ops import linemerge

URL = 'https://data.cityofnewyork.us/resource/inkn-q76z.json'
OUT = 'data/toll-roads-nyc.geojson'
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
NO_TRUCKS = 'Part of a parkway: no trucks or commercial vehicles (NYC parkway rule).'
CROSSINGS = {   # CSCL street name -> (name shown, note)
    'VERRAZZANO BRG': ('Verrazzano-Narrows Bridge', ''),
    'ROBERT F KENNEDY BRG': ('Robert F. Kennedy Bridge', ''),
    'THROGS NECK BRG': ('Throgs Neck Bridge', ''),
    'WHITESTONE BRG': ('Bronx-Whitestone Bridge', ''),
    'HENRY HUDSON BRG': ('Henry Hudson Bridge', NO_TRUCKS),
    'CROSS BAY VETERANS MEMORIAL BRG': ('Cross Bay Veterans Memorial Bridge', ''),
    'MARINE PY-GIL HODGES MEMORIAL BRG': ('Marine Parkway-Gil Hodges Memorial Bridge', ''),
    'HUGH L CAREY TUNL': ('Hugh L. Carey Tunnel', ''),
    'QUEENS MIDTOWN TUNL': ('Queens-Midtown Tunnel', ''),
}


def get(params):
    url = URL + '?' + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(15)
    raise RuntimeError('no answer from NYC Open Data')


def main():
    names = ', '.join("'%s'" % n for n in CROSSINGS)
    rows = get({'$select': 'full_street_name,the_geom', '$where': 'full_street_name in (%s)' % names,
                '$limit': 5000})
    print('CSCL segments: %d' % len(rows))
    lines = {}
    for row in rows:
        g = row.get('the_geom') or {}
        coords = g.get('coordinates') or []
        parts = coords if g.get('type') == 'MultiLineString' else [coords] if g.get('type') == 'LineString' else []
        for part in parts:
            if len(part) >= 2:
                lines.setdefault(row['full_street_name'], []).append(LineString(part))
    features = []
    for key, (name, note) in CROSSINGS.items():
        if key not in lines:
            print('  %s: no segments found' % name)
            continue
        merged = linemerge(MultiLineString(lines[key])).simplify(0.00003, preserve_topology=False)
        parts = list(merged.geoms) if merged.geom_type == 'MultiLineString' else [merged]
        coords = [[[round(x, 5), round(y, 5)] for x, y in p.coords] for p in parts if p.length > 0]
        geom = {'type': 'LineString', 'coordinates': coords[0]} if len(coords) == 1 else \
               {'type': 'MultiLineString', 'coordinates': coords}
        props = {'st': 'NY', 'n': name, 'op': 'MTA Bridges and Tunnels', 'src': 'nyc'}
        if note:
            props['note'] = note
        features.append({'type': 'Feature', 'geometry': geom, 'properties': props})
        print('  %s: %d segments' % (name, len(lines[key])))
    if len(features) < 7:
        raise SystemExit('Too few crossings found; keeping the old file')
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('Wrote %s (%d crossings)' % (OUT, len(features)))


if __name__ == '__main__':
    main()
