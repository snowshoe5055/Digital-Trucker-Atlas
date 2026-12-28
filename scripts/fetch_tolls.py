"""US toll roads from FHWA's Highway Performance Monitoring System (HPMS), every state at once.

Source: HPMS 2024 (National Transportation Atlas Database, BTS/FHWA), a file geodatabase on BTS's geodata hub:
  https://geodata.bts.gov/datasets/5e6a977c2d7c4ec1bdc82e684d3384f2/about  (item 5e6a977c2d7c4ec1bdc82e684d3384f2)
  U.S. government work, public domain. About 2.6 GB zipped, so it is only downloaded when BTS posts a new copy
  (the item's "modified" time is kept in data/raw/hpms-toll-source.json).
Toll names: FHWA "Toll ID Elements" (https://data.transportation.gov/d/8fiq-4cn6), usa.gov government works.

HPMS fields used (HPMS Field Manual, https://doi.org/10.21949/1519108). HPMS 2024 has no Toll_Charged or
Toll_Type: a section with a Toll_ID is part of a toll facility.
  toll_id             FHWA's id for the toll facility (joins to the name list)
  managed_lanes_type  2 = HOT lanes, 3 = exclusive or special-use toll lanes -> the toll is on express lanes
  routesigning        2 = Interstate, 3 = US, 4 = state; with routenumber gives "I-45", "US 59", "SR 99"

Writes data/toll-roads.geojson: lines with n (facility name), st (state), r (route), ml (1 = express or HOT
toll lanes on this section).
"""
import glob
import re
import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
import zipfile

from shapely.geometry import LineString, MultiLineString, mapping, shape
from shapely.ops import linemerge

ITEM = '5e6a977c2d7c4ec1bdc82e684d3384f2'
ITEM_URL = 'https://www.arcgis.com/sharing/rest/content/items/%s' % ITEM
NAMES_URL = 'https://data.transportation.gov/resource/8fiq-4cn6.json'
OUT = 'data/toll-roads.geojson'
STAMP = 'data/raw/hpms-toll-source.json'
WORK = '/tmp/hpms'
MIN_FEATURES = 300          # fewer means a broken read: keep the old file
TOLERANCE = 0.0001          # about 10 m: simplify lines this much
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
STATES = {1: 'AL', 2: 'AK', 4: 'AZ', 5: 'AR', 6: 'CA', 8: 'CO', 9: 'CT', 10: 'DE', 11: 'DC', 12: 'FL', 13: 'GA',
          15: 'HI', 16: 'ID', 17: 'IL', 18: 'IN', 19: 'IA', 20: 'KS', 21: 'KY', 22: 'LA', 23: 'ME', 24: 'MD',
          25: 'MA', 26: 'MI', 27: 'MN', 28: 'MS', 29: 'MO', 30: 'MT', 31: 'NE', 32: 'NV', 33: 'NH', 34: 'NJ',
          35: 'NM', 36: 'NY', 37: 'NC', 38: 'ND', 39: 'OH', 40: 'OK', 41: 'OR', 42: 'PA', 44: 'RI', 45: 'SC',
          46: 'SD', 47: 'TN', 48: 'TX', 49: 'UT', 50: 'VT', 51: 'VA', 53: 'WA', 54: 'WV', 55: 'WI', 56: 'WY',
          72: 'PR'}


def get_json(url, params=None):
    if params:
        url += '?' + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return json.load(r)
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def download(url, path):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=600) as r, open(path, 'wb') as f:
        got = 0
        while True:
            block = r.read(8 << 20)
            if not block:
                break
            f.write(block)
            got += len(block)
            if got % (256 << 20) < (8 << 20):
                print('  %d MB' % (got >> 20), flush=True)
    print('  downloaded %d MB' % (os.path.getsize(path) >> 20))


def ogr_json(*args):
    return json.loads(subprocess.run(['ogrinfo', '-json', '-ro', '-so'] + list(args),
                                     check=True, capture_output=True, text=True).stdout)


def field(names, *wanted):
    low = {n.lower().replace('_', ''): n for n in names}
    for w in wanted:
        w = w.replace('_', '')
        if w in low:
            return low[w]
    for w in wanted:                       # a cut-off name, e.g. toll_charg
        w = w.replace('_', '')
        hits = [n for k, n in low.items() if len(k) >= 7 and w.startswith(k)]
        if len(hits) == 1:
            return hits[0]
    return None


NOTE_START = re.compile(r'^(Expected|Opened|Opens|Located|Built|Under|Scheduled|Will)\b')


def clean_name(name):
    """FHWA's list sometimes adds notes to a name: '35Express. Expected to open summer 2017...',
    'SH 183 TEXpress Lanes 13.7 miles from ...', '360 Tollway (SH 360) 9.7-mile'. Keep the name only.
    Initials and short abbreviations ('F. E. Everett Turnpike', 'Gov. Thomas E. Dewey', 'U.S. Route 58',
    'Sault Ste. Marie') stay as they are."""
    for m in re.finditer(r'(\S*)\s*\.\s+(?=\S)', name):
        before, rest = m.group(1), name[m.end():]
        words = rest.split()[:4]
        sentence = NOTE_START.match(rest) or any(w.islower() and len(w) >= 2 for w in words)
        if sentence and (len(before) >= 4 or name[m.start(1) + len(before):m.end()].startswith(' ')):
            name = name[:m.start(1) + len(before)]
            break
    name = re.sub(r'\s+\d+(\.\d+)?[- ]miles?\b.*$', '', name, flags=re.I)
    name = re.sub(r'\s*-\s*Tol+ing started.*$', '', name, flags=re.I)
    name = re.sub(r'(TEXpress Lanes)\s+\S.*$', r'\1', name)
    return name.strip(' .,;-')


def simplify_parts(geom):
    merged = linemerge(geom) if geom.geom_type == 'MultiLineString' else geom
    merged = merged.simplify(TOLERANCE, preserve_topology=False)
    parts = list(merged.geoms) if merged.geom_type == 'MultiLineString' else [merged]
    out = []
    for p in parts:
        coords, last = [], None
        for x, y in p.coords:
            c = (round(x, 5), round(y, 5))
            if c != last:
                coords.append(c)
                last = c
        if len(coords) >= 2:
            out.append(coords)
    if not out:
        return None
    return {'type': 'LineString', 'coordinates': out[0]} if len(out) == 1 else \
           {'type': 'MultiLineString', 'coordinates': out}


def main():
    force = '--force' in sys.argv
    meta = get_json(ITEM_URL, {'f': 'json'})
    print('BTS item: %s, modified %s, %d MB' % (meta.get('title'), meta.get('modified'), (meta.get('size') or 0) >> 20))
    old = {}
    try:
        with open(STAMP) as f:
            old = json.load(f)
    except (OSError, ValueError):
        pass
    if not force and old.get('modified') == meta.get('modified') and os.path.exists(OUT):
        print('No new HPMS copy since the last run; keeping', OUT)
        return

    names = {}
    try:
        for row in get_json(NAMES_URL, {'$limit': 5000}):
            names[str(row.get('hpms_toll_id', '')).strip()] = clean_name(' '.join(str(row.get('name_of_toll_facility', '')).split()))
        print('Toll facility names: %d' % len(names))
    except Exception as err:
        print('Toll names not loaded (%s); lines will show no names' % err)

    os.makedirs(WORK, exist_ok=True)
    zpath = os.path.join(WORK, 'hpms.zip')
    print('Downloading HPMS (big file, once per new BTS copy)')
    download(ITEM_URL + '/data', zpath)
    with zipfile.ZipFile(zpath) as z:
        z.extractall(WORK)
    os.remove(zpath)
    gdbs = glob.glob(os.path.join(WORK, '**', '*.gdb'), recursive=True)
    if not gdbs:
        sys.exit('No file geodatabase in the download')
    gdb = gdbs[0]
    layers = [l['name'] for l in ogr_json(gdb).get('layers', [])]
    print('Layers: %d (%s ...)' % (len(layers), ', '.join(layers[:5])))

    groups = {}
    types_seen = {}
    for layer in layers:
        info = ogr_json(gdb, layer)['layers'][0]
        fields = [f['name'] for f in info.get('fields', [])]
        tid = field(fields, 'toll_id')
        if not tid:
            print('  %s: no toll_id field, skipped. Fields: %s' % (layer, ', '.join(fields)))
            continue
        ml = field(fields, 'managed_lanes_type')
        state = field(fields, 'state_id', 'state_code')
        number = field(fields, 'routenumber', 'route_number')
        rname = field(fields, 'routename', 'route_name')
        signing = field(fields, 'routesigning', 'route_signing')
        keep = [x for x in (tid, ml, state, number, rname, signing) if x]
        cmd = ['ogr2ogr', '-f', 'GeoJSONSeq', '/vsistdout/', gdb, layer, '-t_srs', 'EPSG:4326',
               '-where', '%s IS NOT NULL' % tid, '-select', ','.join(keep), '-dim', 'XY', '-nlt', 'MULTILINESTRING']
        proc = subprocess.run(cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            print('  %s: ogr2ogr failed: %s' % (layer, proc.stderr[:300]))
            continue
        n = 0
        for line in proc.stdout.splitlines():
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            g = feat.get('geometry')
            if not g:
                continue
            p = feat.get('properties') or {}
            idv = str(p.get(tid) if p.get(tid) is not None else '').strip()
            if idv.endswith('.0'):
                idv = idv[:-2]
            if idv in ('', '0', 'None'):
                continue
            st = p.get(state) if state else None
            try:
                st = STATES.get(int(st), str(st))
            except (TypeError, ValueError):
                st = str(st or '')
            if not st or st == 'None':
                st = layer.split('_')[2] if layer.count('_') >= 3 else ''
            lanes = p.get(ml) if ml else None
            try:
                lanes = 1 if int(lanes) in (2, 3) else 0
            except (TypeError, ValueError):
                lanes = 0
            types_seen[lanes] = types_seen.get(lanes, 0) + 1
            num = ' '.join(str(p.get(number) or '').split()) if number else ''
            if num.endswith('.0'):
                num = num[:-2]
            try:
                sign = int(p.get(signing)) if signing else 0
            except (TypeError, ValueError):
                sign = 0
            if num and num != '0' and sign in (2, 3, 4):
                r = {2: 'I-', 3: 'US ', 4: 'State Route '}[sign] + num
            else:
                r = ' '.join(str(p.get(rname) or '').split()) if rname else ''
            key = (st, idv, lanes, r)
            groups.setdefault(key, []).append(shape(g))
            n += 1
        print('  %s: %d toll pieces' % (layer, n))

    print('Pieces without / with express or HOT toll lanes:', types_seen)
    features = []
    for (st, idv, lanes, r), geoms in groups.items():
        lines = []
        for g in geoms:
            lines.extend(list(g.geoms) if g.geom_type == 'MultiLineString' else [g])
        geom = simplify_parts(MultiLineString(lines))
        if not geom:
            continue
        props = {'st': st}
        if names.get(idv):
            props['n'] = names[idv]
        if r:
            props['r'] = r[:60]
        if lanes:
            props['ml'] = 1
        features.append({'type': 'Feature', 'geometry': geom, 'properties': props})
    print('Toll road features: %d' % len(features))
    if len(features) < MIN_FEATURES:
        sys.exit('Too few toll roads (%d); keeping the old file' % len(features))
    features.sort(key=lambda f: (f['properties']['st'], f['properties'].get('n', '')))
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    print('Wrote %s (%d KB)' % (OUT, os.path.getsize(OUT) >> 10))
    os.makedirs(os.path.dirname(STAMP), exist_ok=True)
    with open(STAMP, 'w') as f:
        json.dump({'item': ITEM, 'title': meta.get('title'), 'modified': meta.get('modified')}, f)


if __name__ == '__main__':
    main()
