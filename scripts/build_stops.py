"""Weigh stations, rest areas, service plazas and truck parking: the state's own data first, OpenStreetMap
only where the state publishes none.

1. OFFICIAL STATE DATA (primary). A state's fetch script saves what the state itself publishes (rest areas,
   travel plazas, text stops, truck parking, weigh stations / ports of entry) to data/official-stops/<ST>-rest.geojson
   data/official-stops/<ST>-weigh.geojson and/or <ST>-ramp.geojson (runaway truck ramps): points with the short keys below plus src (the source's name).
   When a state has an official file for a layer, that layer uses ONLY the official file for that state, and
   OpenStreetMap is left out there.
2. FEDERAL (for states with no official file; its weigh stations go to the weigh station layer): FHWA's Jason's Law truck parking survey
   (data/truck-parking.geojson, public domain): public rest areas, welcome centers and turnpike plazas with
   truck space counts. OpenStreetMap rest areas within 400 m of one of these are left out as duplicates.
3. OPENSTREETMAP (fallback, only for what the state and federal data don't have). The monthly job already downloads one OpenStreetMap file per state (Geofabrik) for the no-truck streets. From the
same file it picks out these tags into /tmp/stops-<state>.geojsonseq (no extra downloads):
  service=weigh_station   the road through a highway weigh station (the most reliable US tag)
  highway=weigh_station   an older, rarer tag for the same thing
  amenity=weighbridge     a truck scale; also used for quarry, farm and landfill scales, so one is kept only if
                          it's named like a highway station or sits next to a weigh_station road
  highway=rest_area       a rest area
  highway=services        a service plaza / travel plaza on a highway (e.g. the PA Turnpike plazas)
  name "Text Stop" / "Texting Zone"   New York's text stops, which may be tagged as a rest area, a parking
                          lot or nothing else at all
There is no official national list of weigh stations (FMCSA and FHWA publish none; the federal Weigh-in-Motion
dataset is traffic-counting sensors, not scales). Location only: whether a scale is open is not public data.

Writes data/weigh-stations.geojson and data/rest-areas.geojson (points; s state, n name, d direction,
o operator, src source; data/truck-stops.geojson adds b brand and k stop|wash (truck washes); plus for rest areas k = rest|plaza|text|parking, p = truck spaces, t = 1 if toilets).
States with no results file this run keep their points from the last run, so a state is never dropped
because its file wasn't downloaded. OpenStreetMap data (c) OpenStreetMap contributors, ODbL.
"""
import glob
import json
import math
import os
import re

WEIGH_OUT = 'data/weigh-stations.geojson'
REST_OUT = 'data/rest-areas.geojson'
STOP_OUT = 'data/truck-stops.geojson'
RAMP_OUT = 'data/escape-ramps.geojson'   # runaway truck ramps (OpenStreetMap highway=escape)
NOT_RAMPS = [(-71.02047, 43.02983)]   # tagged as ramps in OpenStreetMap, but race track run-offs: Epping, NH dragway
# Private truck stops: no government source lists them, so OpenStreetMap only (truck diesel tagged, or a
# truck stop chain). CAT scale locations are NOT used: CAT Scale's terms forbid redistributing them.
TRUCK_WASH = re.compile(r'truck wash|blue beacon|truck-o-mat', re.I)
TRUCK_BRANDS = {"love's", 'pilot', 'flying j', 'petro', 'ta', 'ta express', 'travelcenters of america',
                'road ranger', 'sapp bros.', 'bosselman travel center', 'kenly 95', 'iowa 80', "roady's", 'ambest'}
IN_GLOB = '/tmp/stops-*.geojsonseq'
OFFICIAL_DIR = 'data/official-stops'
FEDERAL_PARKING = 'data/truck-parking.geojson'
STATION_NAME = re.compile(r'weigh|port of entry|inspection|truck scale|scale house|\bscales?\b', re.I)
# Private scales at truck stops (CAT Scale and the like) are not state weigh stations, and CAT Scale's
# terms forbid redistributing its locations: leave them out even when OpenStreetMap names them "... Scale"
COMMERCIAL_SCALE = re.compile(r"\bcat\b|certified automated|truck ?stop|travel (center|plaza)|love'?s|pilot|"
                              r"flying j|petro|\bta\b|speedco|public scale|scrap|recycl|landfill|quarry|grain|elevator",
                              re.I)
TEXT_STOP = re.compile(r'text(ing)? (stop|zone)', re.I)
MERGE_M = 400
# The federal truck parking survey also lists weigh stations with parking: those are weigh stations, not rest areas
FEDERAL_WEIGH = re.compile(r'weigh|\bscale|weight (station|enf)|^WS ', re.I)   # Illinois writes "WS I-57 NB Marion"
# Toll road service plazas and Illinois "oases" (not California's Desert Oasis rest area: that's Caltrans data)
FEDERAL_PLAZA = re.compile(r'service (plaza|area)|turnpike .*plaza|travel plaza|\boasis\b', re.I)
# OpenStreetMap's highway=services is mostly gas stations and even a few shops in the US, so an OpenStreetMap
# place counts as a service plaza only when its name says so. Connecticut's Route 15 plazas are left out:
# trucks are banned on the Merritt and Wilbur Cross Parkways.
OSM_PLAZA = re.compile(r'service (plaza|area)|turnpike', re.I)
NO_TRUCK_ROAD = re.compile(r'\b(CT-|RT\. ?)15\b', re.I)
CHECKS = 'data/stop-checks.json'   # places checked by hand on USGS aerial photos: added ones, and ones that aren't weigh stations
TRUCK_STOP_M = 250   # OpenStreetMap "weigh stations" this close to a truck stop are its pay scale (CAT scale)
NOTES = 'data/rest-area-notes.json'   # extra lines for rest areas, by state and name
FIXES = 'data/federal-stop-fixes.json'   # names, kinds and closings for FHWA's survey, by state and survey name
WEIGH_FIXES = 'data/weigh-fixes.json'   # weigh stations on the wrong side of the road in their source
WEIGH_PARKING = 'data/weigh-parking.json'   # whether trucks may park at a state's weigh stations
MOVES = 'data/stop-moves.json'   # rest areas put on their own lot


def osm_rest_ok(f):
    p = f['properties']
    name = p.get('n') or ''
    if p.get('src') != 'osm':
        return True
    if NO_TRUCK_ROAD.search(name) or STATION_NAME.search(name):
        return False
    return p.get('k') != 'plaza' or bool(OSM_PLAZA.search(name))


def state_codes():
    codes = {}
    for f in json.load(open('data/states.geojson'))['features']:
        p = f['properties']
        codes[p['NAME'].lower().replace(' ', '-')] = p['STUSPS']
    return codes


def centre(geom):
    t, c = geom['type'], geom['coordinates']
    if t == 'Point':
        return c[:2]
    if t == 'LineString':
        pts = c
    elif t == 'Polygon':
        pts = c[0]
    elif t == 'MultiPolygon':
        pts = [p for poly in c for p in poly[0]]
    elif t == 'MultiLineString':
        pts = [p for line in c for p in line]
    else:
        return None
    return [sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)]


def meters(a, b):
    dx = (a[0] - b[0]) * 111320 * math.cos(math.radians((a[1] + b[1]) / 2))
    return math.hypot(dx, (a[1] - b[1]) * 110540)


def read_state(path):
    weigh, rest, stops, ramps = [], [], [], []
    for line in open(path):
        line = line.strip().lstrip('\x1e')
        if not line:
            continue
        f = json.loads(line)
        tags = f.get('properties') or {}
        xy = centre(f['geometry'])
        if not xy:
            continue
        name = tags.get('name', '')
        item = {'xy': xy, 'n': name, 'd': tags.get('direction') or tags.get('destination:direction') or '',
                'o': tags.get('operator', '')}
        hw = tags.get('highway')
        brand = tags.get('brand', '')
        if hw == 'escape':
            ramps.append(dict(item, k='ramp', n=name or tags.get('ref', '')))
        elif TRUCK_WASH.search(name) or TRUCK_WASH.search(brand):
            stops.append(dict(item, k='wash', b=brand, n=name or brand))
        elif (tags.get('fuel:HGV_diesel') == 'yes' or tags.get('amenity') == 'truck_stop'
                or brand.lower() in TRUCK_BRANDS) and hw not in ('rest_area',):
            spaces = tags.get('capacity:hgv') or ''
            stops.append(dict(item, k='stop', b=brand, p=spaces if spaces.isdigit() else '',
                              n=name or brand))
        elif tags.get('service') == 'weigh_station' or hw == 'weigh_station':
            weigh.append(dict(item, sure=True))
        elif tags.get('amenity') == 'weighbridge':
            if COMMERCIAL_SCALE.search(' '.join((name, brand, tags.get('operator', '')))):
                continue
            weigh.append(dict(item, sure=bool(STATION_NAME.search(name))))
        elif hw in ('rest_area', 'services') or TEXT_STOP.search(name):
            spaces = tags.get('capacity:hgv') or ''
            item.update(k='text' if TEXT_STOP.search(name) else 'rest' if hw == 'rest_area' else 'plaza',
                        p=spaces if spaces.isdigit() else '',
                        t=1 if tags.get('toilets') in ('yes', 'designated') or tags.get('amenity') == 'toilets' else 0)
            rest.append(item)
    return merge(weigh, keep_unsure=False), merge(rest), merge(stops), merge(ramps)


def merge(items, keep_unsure=True):
    """Pieces of one place (ramp, scale, building, parking lot) closer than MERGE_M become one point."""
    items.sort(key=lambda i: (not i.get('sure', True), not i['n']))   # 'k' keeps washes and truck stops apart
    places = []
    for it in items:
        near = next((p for p in places if p.get('k') == it.get('k') and meters(p['xy'], it['xy']) < MERGE_M), None)
        if near:
            for key in ('n', 'd', 'o', 'p', 'b'):
                if not near.get(key) and it.get(key):
                    near[key] = it[key]
            near['sure'] = near.get('sure', True) or it.get('sure', True)
            near['t'] = max(near.get('t', 0), it.get('t', 0))
        else:
            places.append(dict(it))
    # A lone truck scale with no highway-style name is most likely a quarry, farm or landfill scale
    return [p for p in places if keep_unsure or p.get('sure', True)]


def feature(p, st):
    props = {'s': st, 'src': 'osm'}
    for key in ('k', 'n', 'b', 'd', 'o', 'p', 't'):
        if p.get(key):
            props[key] = p[key]
    return {'type': 'Feature', 'properties': props,
            'geometry': {'type': 'Point', 'coordinates': [round(p['xy'][0], 5), round(p['xy'][1], 5)]}}


def old_features(path, skip_states):
    if not os.path.exists(path):
        return []
    return [f for f in json.load(open(path))['features'] if f['properties']['s'] not in skip_states]


def write(path, feats):
    feats.sort(key=lambda f: (f['properties']['s'], f['geometry']['coordinates'][1]))
    with open(path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' +
                ',\n'.join(json.dumps(x, separators=(',', ':')) for x in feats) + '\n]}\n')


def main():
    codes = state_codes()
    files = sorted(glob.glob(IN_GLOB))
    if not files:
        print('No OpenStreetMap stops results this run: keeping the saved OpenStreetMap points')
    weigh, rest, stops, ramps, done = [], [], [], [], set()
    print('State  weigh stations  rest areas  plazas  text stops  truck stops  escape ramps')
    for path in files:
        slug = os.path.basename(path)[len('stops-'):-len('.geojsonseq')]
        st = codes.get(slug)
        if not st:
            print('  unknown state file %s, skipped' % path)
            continue
        w, r, t, e = read_state(path)
        done.add(st)
        ramps += [feature(p, st) for p in e]
        stops += [feature(p, st) for p in t]
        weigh += [feature(p, st) for p in w]
        rest += [feature(p, st) for p in r]
        print('%-5s  %14d  %10d  %6d  %10d' % (st, len(w), sum(1 for p in r if p['k'] == 'rest'),
                                               sum(1 for p in r if p['k'] == 'plaza'),
                                               sum(1 for p in r if p['k'] == 'text')) + '  %11d  %12d' % (len(t), len(e)))
    kept_w = old_features(WEIGH_OUT, done)
    kept_r = old_features(REST_OUT, done)
    kept_t = old_features(STOP_OUT, done)
    kept_e = old_features(RAMP_OUT, done)
    if kept_w or kept_r:
        print('Kept from the last run (no file this run): %s' %
              ', '.join(sorted({f['properties']['s'] for f in kept_w + kept_r})))
    fed_weigh, fed_rest = federal_sites()
    checks = json.load(open(CHECKS)) if os.path.exists(CHECKS) else {}
    weigh = real_scales(weigh + kept_w, stops + kept_t, checks.get('not_weigh_stations', []))
    weigh = official(checked(federal(weigh, fed_weigh, 'weigh stations'), checks.get('weigh', [])), 'weigh')
    rest = federal([f for f in rest + kept_r if osm_rest_ok(f)], fed_rest, 'rest areas')
    for f in rest:   # a mapper's description is no name ("short term/... parking bathroom during ... hours")
        name = f['properties'].get('n') or ''
        if f['properties'].get('src') == 'osm' and len(name) > 50 and name[0].islower():
            f['properties'].pop('n')
    rest = official(checked(rest, checks.get('rest', [])), 'rest')
    rest = moved(one_state(rest))
    add_notes(rest)
    weigh_fixes(weigh)
    weigh_parking(weigh)
    write(WEIGH_OUT, weigh)
    write(REST_OUT, rest)
    stops = official(stops + kept_t, 'stop')
    write(STOP_OUT, stops)
    ramps = [f for f in ramps + kept_e if all(meters(f['geometry']['coordinates'], q) > 400 for q in NOT_RAMPS)]
    ramps = official(ramps, 'ramp')
    write(RAMP_OUT, ramps)
    print('Total: %d weigh stations, %d rest areas, plazas and parking, %d truck stops, %d escape ramps'
          % (len(weigh), len(rest), len(stops), len(ramps)))


def real_scales(feats, truck_stops, wrong):
    """Leave out OpenStreetMap 'weigh stations' that are pay scales at truck stops or private yards."""
    pay = [f['geometry']['coordinates'] for f in truck_stops]
    kept = []
    for f in feats:
        xy = f['geometry']['coordinates']
        if f['properties'].get('src') == 'osm' and (
                any(abs(c[1] - xy[1]) < 0.01 and meters(xy, c) < TRUCK_STOP_M for c in pay) or
                any(meters(xy, c[:2]) < 100 for c in wrong)):
            continue
        kept.append(f)
    print('Weigh stations: %d OpenStreetMap ones left out (truck stop pay scales, private yards)' % (len(feats) - len(kept)))
    return kept


def checked(feats, adds):
    """Put in the places checked by hand; they replace OpenStreetMap's point for the same place."""
    spots = [a['at'] for a in adds]
    feats = [f for f in feats if f['properties'].get('src') == 'fhwa' or
             not any(meters(f['geometry']['coordinates'], c) < MERGE_M for c in spots)]
    return feats + [{'type': 'Feature', 'properties': {k: v for k, v in a.items() if k != 'at'},
                     'geometry': {'type': 'Point', 'coordinates': a['at']}} for a in adds]


def federal_sites():
    """FHWA truck parking sites, split into (weigh stations, rest areas and parking)."""
    weigh, rest, seen = [], [], set()
    fixes = json.load(open(FIXES))['fixes'] if os.path.exists(FIXES) else {}
    if not os.path.exists(FEDERAL_PARKING):
        return weigh, rest
    for f in json.load(open(FEDERAL_PARKING))['features']:
        p = dict(f['properties'])
        key = (p.get('n'), p.get('r'), tuple(f['geometry']['coordinates']))
        if key in seen:   # the survey lists a few places twice
            continue
        seen.add(key)
        for k in ('m', 'c'):      # mile and town: the survey writes NA when it has none
            if str(p.get(k, '')).strip().upper() in ('NA', 'N/A', 'NONE', ''):
                p.pop(k, None)
        p['src'] = 'fhwa'
        name = p.get('n') or ''
        kind = 'weigh' if FEDERAL_WEIGH.search(name) else 'plaza' if FEDERAL_PLAZA.search(name) else 'rest'
        # Fixes: by name, or by name and position when the survey uses one name for several places
        xy = f['geometry']['coordinates']
        # (or by name and road, when both directions share one spot); 'at' moves the point onto the plaza's own lot
        fix = (fixes.get('%s|%s|%s|%s,%s' % (p['s'], name, p.get('r'), xy[0], xy[1])) or
               fixes.get('%s|%s|%s,%s' % (p['s'], name, xy[0], xy[1])) or
               fixes.get('%s|%s|%s' % (p['s'], name, p.get('r'))) or
               fixes.get('%s|%s' % (p['s'], name)) or {})
        kind = fix.get('k', kind)
        if kind == 'closed':
            continue
        p.update({k: v for k, v in fix.items() if k in ('n', 'r', 'm', 'p')})
        name = re.sub(r'^NHS (Rest Stop \d+: |[^\n]*\n)', '', p.get('n') or '').strip()   # Mississippi: "NHS Welcome Center\nPike County ..."
        if re.match(r'NHS Rest Stop or Truck Facility \d+$|UNKNOWN$', name):
            name = ''   # a survey number is no name
        if p['s'] == 'AR':   # ARDOT's site codes: "Van Buren (WC) (4-8-A)" is the Van Buren Welcome Center
            name = re.sub(r'\s*\(\d+-\d+-[A-Z]\)$', ' Rest Area', name).replace(' (WC) Rest Area', ' Welcome Center')
        if p['s'] == 'MO':   # MoDOT's codes: TPF = truck parking only, RA = rest area, WC = welcome center
            what = re.search(r'\((TPF|RA|WC)\)$', name)
            name = re.sub(r'\s*(Truck Parking Facility|Rest Area|Welcome Center)?\s*\((TPF|RA|WC)\)$', '', name)
            name = re.sub(r' [NSEW]B$', '', name).replace('Joesph', 'Joseph').replace('Booneville', 'Boonville')
            if what and what.group(1) == 'TPF':
                kind = 'parking'
            if what:
                name += {'TPF': ' truck parking', 'RA': ' Rest Area', 'WC': ' Welcome Center'}[what.group(1)]
        p['n'] = name
        if not name:
            p.pop('n')
        if kind != 'weigh':
            p['k'] = kind
        (weigh if kind == 'weigh' else rest).append({'type': 'Feature', 'properties': p,
                                                   'geometry': {'type': 'Point', 'coordinates': fix.get('at', xy)}})
    return weigh, rest


def federal(feats, fed, what):
    """Federal sites first; OpenStreetMap only where the survey has nothing within 400 m."""
    by_state = {}
    for f in fed:
        by_state.setdefault(f['properties']['s'], []).append(f['geometry']['coordinates'])
    feats = [f for f in feats if f['properties'].get('src') != 'fhwa']   # the old run's copies
    kept = [f for f in feats if f['properties'].get('src') != 'osm' or
            not any(meters(f['geometry']['coordinates'], c) < MERGE_M for c in by_state.get(f['properties']['s'], []))]
    print('Federal %s: %d sites; %d OpenStreetMap ones left out as duplicates' % (what, len(fed), len(feats) - len(kept)))
    return kept + fed


def add_notes(rest):
    """Extra lines for rest areas, like New York's police stations and portable scales (x = the line shown)."""
    if not os.path.exists(NOTES):
        return
    notes, used = json.load(open(NOTES)), set()
    for f in rest:
        p = f['properties']
        p.pop('x', None)
        state = notes.get(p['s'])
        if not isinstance(state, dict) or p.get('k') != 'rest':
            continue
        name = (p.get('n') or '').replace(' (Texting Zone)', '')
        line = state.get('places', {}).get(name) or state.get('every')
        used.add((p['s'], name))
        if line:
            p['x'] = line
    for st, state in notes.items():
        for name in state.get('places', {}) if isinstance(state, dict) else ():
            if (st, name) not in used:
                print('WARNING: %s rest area note matches nothing: %s' % (st, name))


def weigh_fixes(weigh):
    """Put right the stations whose source has the wrong side, road or spot (data/weigh-fixes.json)."""
    fixes = json.load(open(WEIGH_FIXES))['fixes'] if os.path.exists(WEIGH_FIXES) else []
    todo = []
    for x in fixes:   # find them all first, so a swapped pair isn't swapped back
        hit = next((f for f in weigh if f['properties']['s'] == x['s'] and f['properties'].get('n') == x['n']
                    and meters(f['geometry']['coordinates'], x['from']) < 30
                    and x.get('was') in (None, f['properties'].get('d'))), None)
        if hit:
            todo.append((hit, x))
        else:
            print('Weigh station fix not needed any more? %s %s' % (x['s'], x['n']))
    for f, x in todo:
        f['properties'].update(x.get('set', {}))
        if 'to' in x:
            f['geometry']['coordinates'] = x['to']
    print('Weigh stations put right: %d' % len(todo))


def weigh_parking(weigh):
    """Add the state's truck parking rule ('w') to its weigh stations: the first rule that fits the name."""
    rules = json.load(open(WEIGH_PARKING))['rules'] if os.path.exists(WEIGH_PARKING) else []
    count = 0
    for f in weigh:
        p = f['properties']
        p.pop('w', None)
        rule = next((r for r in rules if r['s'] == p['s'] and re.search(r['match'], p.get('n') or '')), None)
        if rule:
            p['w'] = rule['t']
            count += 1
    print('Weigh stations with a truck parking rule: %d' % count)


def one_state(rest):
    """OpenStreetMap's files for two states overlap at the line, so a welcome center there comes twice.
    Keeps the one filed under the state in its name, or the first one."""
    names = {'NC': 'north carolina', 'SC': 'south carolina', 'TN': 'tennessee', 'VA': 'virginia', 'WV': 'west virginia'}
    if os.path.exists('data/states.geojson'):
        names = {f['properties']['STUSPS']: f['properties']['NAME'].lower()
                 for f in json.load(open('data/states.geojson'))['features']}
    spots, out = {}, []
    for f in rest:
        p, xy = f['properties'], tuple(f['geometry']['coordinates'])
        if p.get('src') != 'osm':
            out.append(f)
            continue
        twin = spots.get((xy, p.get('n')))
        if twin is None:
            spots[(xy, p.get('n'))] = f
            out.append(f)
        elif (p.get('n') or '').lower().startswith(names.get(p['s'], '?')):
            out[out.index(twin)] = f
            spots[(xy, p.get('n'))] = f
    if len(out) < len(rest):
        print('Listed under two states, kept once: %d' % (len(rest) - len(out)))
    return out


def moved(rest):
    """Put rest areas on their own lot where the source's point is on the highway or the wrong side (data/stop-moves.json)."""
    if not os.path.exists(MOVES):
        return rest
    left = json.load(open(MOVES))['moves']
    total, spots, gone, missed = len(left), [], set(), []
    for m in left:
        for i, f in enumerate(rest):
            p = f['properties']
            if (i not in gone and p['s'] == m['s'] and (p.get('n') or '') == m['n'] and (p.get('r') or p.get('d') or '') == m['road']
                    and p.get('src') != 'osm' and f['geometry']['coordinates'] == m['from']):
                gone.add(i)
                if m['to']:
                    spots.append({'type': 'Feature', 'properties': p, 'geometry': {'type': 'Point', 'coordinates': m['to']}})
                break
        else:
            missed.append('%s %s %s' % (m['s'], m['n'], m['road']))
    print('Rest areas moved onto their lot: %d of %d' % (total - len(missed), total))
    if missed:   # the source changed or fixed its point: check these again
        print('  no longer at the old spot: ' + '; '.join(missed))
    # OpenStreetMap's point for the same place was kept while the source's was too far away to match
    return [f for i, f in enumerate(rest) if i not in gone and not (
        f['properties'].get('src') == 'osm' and
        any(meters(f['geometry']['coordinates'], s['geometry']['coordinates']) < 250 for s in spots))] + spots


def official(feats, layer):
    """Swap in each state's own data where it exists: that state's points for this layer come only from it."""
    for path in sorted(glob.glob(os.path.join(OFFICIAL_DIR, '*-%s.geojson' % layer))):
        st = os.path.basename(path).split('-')[0].upper()
        own = json.load(open(path))['features']
        if not own:
            print('%s %s: official file is empty, keeping OpenStreetMap' % (st, layer))
            continue
        for f in own:
            f['properties']['s'] = st
            f['properties'].setdefault('src', 'state')
        feats = [f for f in feats if f['properties']['s'] != st] + own
        print("%s %s: %d from the state's own data (OpenStreetMap left out)" % (st, layer, len(own)))
    return feats


if __name__ == '__main__':
    main()
