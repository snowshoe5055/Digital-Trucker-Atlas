"""Oregon: low clearances, posted bridges with tons, length-limited roads, OR 242, Portland truck streets and signs, truck scales, rest areas.

Writes data/or-clearances.geojson  id, inches, road, over, where, dir, t (lane notes), src
       data/or-truck.geojson       k: length (line: c Red | Blue | Black | Purple = ODOT Route Map 7 color, Short = Group 2 or 3, q badge),
                                      ban (line: OR 242), bridge (n road, b under it, src; tons: g all vehicles, T truck 3 axles, TS tractor-semitrailer,
                                      TT truck and trailer, S4 to S7 single truck with 4 to 7 axles),
                                      city (line: r RT | PT | MT, Portland's freight classes), sign (t what it says, n nearest streets)
       data/official-stops/OR-weigh.geojson and OR-rest.geojson
Run by hand. The agencies' files were read on December 31, 2026 and saved, trimmed, in data/raw/or-*.json:
Heights:  ODOT low clearance list (2016) and Route Map 3 legend (November 2025); the counties' own lists on ODOT's county restriction page; Portland's bridge inventory.
Bridges:  ODOT Route Map 8 (November 2026), the county lists, Portland's bridge inventory. Bridges posted only for emergency vehicles or permit loads are
          left out. Other posted county bridges have no tons in a list we could read, so they stay as the federal bridge dots.
Lengths:  ODOT Route Map 7 (December 2025) and Group Map 1 (April 2026).
Portland: the city's freight classification map and sign inventory (R5-2 no-truck signs and truck length signs).
Scales:   ODOT truck scale map (January 2024). Some are placed by milepost, so they can be a little off. Six county scales could not be placed.
Rest:     the federal truck parking survey, then ODOT's rest area layer. Siskiyou (I-5) is left out: no trucks over 20,000 lb.
"""
import json
import re

FEET = {'Red': '60 FT', 'Blue': '60 FT', 'Black': '65 FT', 'Purple': '65 FT', 'Short': '40 FT'}
WORDS = [(r'\bRd\b', 'Road'), (r'\bSt\b(?! Helens|\. Paul)', 'Street'), (r'\bAve\b', 'Avenue'), (r'\bDr\b', 'Drive'), (r'\bBlvd\b', 'Boulevard'), (r'\bHwy\b', 'Highway'), (r'\bLn\b', 'Lane'), (r'\bPl\b', 'Place'), (r'\bPkwy\b', 'Parkway'),
         (r'\b(OR|US) ?(\d)', r'\1 \2'), (r'\bUPRR Trestle\b', 'the Union Pacific railroad'), (r'\bRR Trestle\b', 'railroad trestle'), (r'^(NB|SB|EB|WB) (.*)', r'\2')]
FIX = {'NB OR213/82nd Dr': 'OR 213 (82nd Avenue)', 'connection to Bonneville Dam': 'the road to Bonneville Dam', 'WB I-105 Exit 2 to SB Coburg Rd': 'the I-105 exit 2 ramp to Coburg Road',
       'Service Road at Rest Area': 'the service road at the rest area', 'boat moorage access': 'the boat moorage road', 'Westfir Rd crossing Willamette River': 'the Westfir Road bridge',
       'OR 105': 'US 101 Business', 'Swedetown Rd': 'Swedetown Road', 'OR221': 'OR 221', 'EB US26': 'US 26 eastbound'}
WAY = {'N': 'northbound', 'S': 'southbound', 'E': 'eastbound', 'W': 'westbound', 'N&S': 'both directions', 'E&W': 'both directions'}
PORTS = {'Ashland POE': 'Ashland', 'Cascade Locks POE': 'Cascade Locks', 'Klamath Falls POE': 'Klamath Falls', 'Farewell Bend POE': 'Farewell Bend', 'Umatilla POE': 'Umatilla', 'Woodburn POE': 'Woodburn'}
REST = [   # on ODOT's layer, not in the federal survey
    (-123.28405, 42.93427, 'Jordan Creek Rest Area', 'I-5, mile 99'), (-123.80984, 45.03823, 'Van Duzer Corridor Rest Area', 'OR 18, mile 9.7'),
    (-120.778, 42.97274, 'Summer Lake Rest Area', 'OR 31, mile 69.1'), (-122.45648, 43.73855, 'Greenwater Rest Area', 'OR 58, mile 36.2, Oakridge'),
    (-123.80521, 45.39777, 'Tillamook River Rest Area', 'US 101, mile 70.6'), (-123.63242, 44.61442, 'Ellmaker Wayside', 'US 20, mile 31.9'),
    (-120.39678, 44.48654, 'Bandit Springs Rest Area', 'US 26, mile 48.7'), (-121.74618, 45.30209, 'Government Camp Rest Area', 'US 26, mile 54'),
    (-119.09846, 44.68351, 'Carter Rest Area', 'US 395, mile 93.3'), (-121.19021, 44.39104, 'Peter Skene Ogden Viewpoint', 'US 97, mile 112.6'),
]


TALL = 'Loads over 14 ft 0 in high and over 10 ft wide must stop traffic and use the middle of the road.'
MAP3 = {   # Route Map 3 legend, November 2025: (road, over) in the raw list: height in inches or None to keep it, note
    ('US 26', 'Edwards Tunnel'): (None, TALL), ('OR 99E', 'Willamette River Bridge'): (None, TALL), ('OR 126', 'Knowles Creek Tunnel'): (None, TALL), ('OR 38', 'Elk Creek Tunnel'): (None, TALL),
    ('OR 58', 'Salt Creek Tunnel'): (None, TALL), ('US 101', 'Coquille River Bridge'): (None, TALL),
    ('US 101', 'Umpqua River Bridge'): (None, TALL + ' Over 14 ft 2 in: the same at any width.'),
    ('US 101', 'eastbound OR 42'): (None, 'Over 14 ft 2 in: leave at mile 244.93 to OR 42 and get back on US 101 past the bridge.'),
    ('NB OR213/82nd Dr', 'US 30 Bypass'): (None, 'Northbound: over 14 ft 0 in use the right lane, nothing over 14 ft 5 in. Southbound: over 14 ft 5 in use the right lane.'),
    ('OR 99E', 'OR 43'): (None, 'Over 14 ft 0 in: use the left lane.'), ('OR 99E', 'UPRR Trestle'): (170, 'Both directions, over 14 ft 2 in: use the left lane.'),
    ('OR 99E', 'I-5 Exit 234'): (168, 'This is the ramp to I-5 north. Over 14 ft 0 in: take US 20 east to I-5 instead.'),
    ('OR 99 southbound', 'Caveman Bridge (6th Street)'): (None, 'Over 14 ft 1 in: use the left lane. Over 14 ft 2 in: go around by I-5 exit 55.'),
}


def read(name):
    return json.load(open('data/raw/or-%s.json' % name))


def feature(kind, coords, p):
    return {'type': 'Feature', 'properties': {k: v for k, v in p.items() if v not in ('', None, 0)}, 'geometry': {'type': kind, 'coordinates': coords}}


def save(path, feats):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':'), ensure_ascii=False) for f in feats) + '\n]}\n')
    print(path, len(feats))


def words(s):
    s = FIX.get(s, s)
    for a, b in WORDS:
        s = re.sub(a, b, s)
    return s


def note(s):
    s = re.sub(r"(\d+)'(\d+)\"?", r'\1 ft \2 in', s).replace("12' wide", '12 ft wide').replace("10' wide", '10 ft wide').replace(', and/or', ', or')
    s = re.sub(r'Also: (NB|SB|EB|WB) ', 'Also: ', s).replace('SB OR 213/82nd Dr', 'the other side')
    return '. '.join(x[:1].upper() + x[1:] for x in words(s).split('. ')).replace('traffic cross under to merge', 'traffic crosses under to merge').replace('Straddle centerline', 'Straddle the centerline')


def bridge(b):
    n, over = b['n'].strip(), b['b']
    if not n:       # the two toll bridges on the Columbia
        n, over = ('Bridge of the Gods, Cascade Locks (toll)' if 'Gods' in over else 'Hood River Bridge (toll)'), 'Columbia River'
    if 'PUBLIC ACCESS' in n:
        n, over = 'Broken Bridge Drive, Clackamas County', 'Hackett Creek'
    if 'FIVE POINT' in n:
        n = 'I-84 frontage road near La Grande'
    n = re.sub(r'\b(US|OR)-', r'\1 ', n).replace('US 101B', 'US 101 Business').replace('Patterson Creek. Waconda', 'Waconda')
    over = re.sub(r',? Hwy \d+[A-Z]*( Conn| Frtg Rd Lt)?\b', '', over).replace('Hwy 68 (NE 82nd Ave) over ', '').replace(' WB to over  EB', '')
    over = {'Willamette River & Hwy 1E (Oregon City)': 'Willamette River (Oregon City arch bridge)', ' over CORP (Dollarhide)': 'the railroad (Dollarhide)', 'Hwy 1W over SW Arthur St': 'SW Arthur Street, Portland',
            'Hwy 26 WB to Hwy 1W over Hwy 26 EB & SW Grover St': 'SW Grover Street, Portland', 'Hwy 273 over CORP (Dollarhide)': 'the railroad (Dollarhide)', 'Hwy 9 over Conn Rd at MP 326.47': 'a connection road, mile 326.47',
            'UPRR & WB MAX LRT': 'the railroad and MAX, Portland', 'Depoe Bay': 'Depoe Bay, southbound'}.get(over if not b['b'].startswith('Hwy') or 'UPRR' in over else b['b'], over)
    def tidy(t):        # Portland writes S.E. and Se
        if b['s'] != 'City of Portland':
            return t
        t = re.sub(r'\b(N|S)\.? ?(E|W)\b\.? ?', lambda m: (m[1] + m[2]).upper() + ' ', t, flags=re.I)
        return re.sub(r'\bN\. ', 'N ', re.sub(r'\b(St|Ave|Blvd|Rd|Dr)\. ', r'\1 ', t)).replace('. ', ' ')
    n, over = tidy(n), tidy(over)
    for a, c in (('River & (Oregon City)', 'River (Oregon City arch bridge)'), ('St Paul Hwy', 'St. Paul Highway'), ('Burnside St (Burnside)', 'Burnside Bridge'), ('Morrison St (Morrison)', 'Morrison Bridge'),
                 ('Sb Interstate To', 'southbound Interstate to'), ('Br Ramps', 'Bridge ramps'), ('-M.P.1.00', ', mile 1.00'), ('Ramp - M.P 1.06', 'ramp, mile 1.06'), ('Next To S.B Lane', 'next to the southbound lane'),
                 ('N Of Everett St, W Of Lrt Ramp', 'north of Everett Street'), ('Lost River. East', 'East'), (' @ MP ', ', mile '), ('AVE,', 'Avenue,'), ('SPRR Overpass', 'the railroad'), ('Uprr', 'Union Pacific'), ('U.P.R.R.', 'Union Pacific'), ('Lrt', 'MAX'), ('Th ', 'th '), ('1St', '1st'), (' At ', ' at '), (' R,', ' River,'), (' at MP ', ', mile '), ('E.fk.champoeg', 'East Fork Champoeg'),
                 ('Willamette R ', 'Willamette River '), ('Clackamas R,', 'Clackamas River,'), ('Clackamas R ', 'Clackamas River ')):
        n, over = n.replace(a, c), over.replace(a, c)
    over = '' if over.split('.')[0] == n.split(',')[0] else over.split('. ')[0]
    n = re.sub(r' Over (Johnson Cr|Union Pacific|Jefferson St)$', '', n)
    return feature('Point', b['xy'], dict(b['w'], k='bridge', n=words(n).replace('.,', ',').replace('Highway 100,', 'Historic Columbia River Highway,').replace('Gordan', 'Gordon').rstrip('.'), b=words(over).strip().rstrip('.').replace('U.P.R.R', 'Union Pacific').replace('Gordan', 'Gordon'), src=b['s']))


def heights():
    out = []
    for i, h in enumerate(read('heights')):
        if 'Killingsworth' in h['over'] or (h['on'], h['n']) == ('OR 221', 175):      # listed twice
            continue
        t = h['t']
        if (h['on'], h['over']) in MAP3:
            low, t = MAP3[h['on'], h['over']]
            h.update(n=low or h['n'], src='ODOT Route Map 3, November 2025')
        elif h['on'] == 'US 20' and 'UPRR' in h['over']:
            t = 'Both directions: use the right lane up to 14 ft 6 in.'
        elif h['on'] in ('NE Oregon St', 'OR 37'):
            t = ''
        elif h['on'] == 'Grahams Ferry Road':
            t += ' The sign on the north side says 12 ft 6 in (Street View, June 2025).'
        elif h['on'] == 'Wheeler Road':
            t = 'The sign says 13 ft 6 in (Street View, about 2024), but Lane County lists 12 ft 3 in. The bridge is an arch, so the edges are lower than the middle.'
        elif h['on'] == 'Love Lake Road':
            t = 'The sign says 7 ft 3 in (Street View), but Lane County lists 6 ft 9 in.'
        both = 'UPRR' in h['over'] and h['on'] in ('US 20', 'OR 99E')
        out.append(feature('Point', h['xy'], {'id': i + 1, 'inches': h['n'], 'road': words(h['on']), 'over': words(h['over']), 'where': h['w'], 'dir': '' if both else h['dr'], 't': note(t), 'src': h['src']}))
    return out


def truck():
    out = [feature('MultiLineString', paths, {'k': 'ban', 'n': name}) for name, paths in read('242')]
    order = {'Short': 0}      # the shortest limit first
    for c, road, name, paths in sorted(read('length'), key=lambda r: order.get(r[0], 1)):
        out.append(feature('MultiLineString', paths, {'k': 'length', 'c': c, 'q': FEET[c], 'n': road + (', ' + name + ' Highway' if name else '')}))
    for b in read('bridges'):
        out.append(bridge(b))
    out += [feature('MultiLineString', paths, {'k': 'city', 'r': r, 'n': name}) for r, name, paths in read('portland-routes')]
    return out + [feature('Point', xy, {'k': 'sign', 't': t, 'n': near}) for t, near, xy in read('portland-signs')]


def weigh():
    out, seen = [], set()
    for name, way, road, mile, xy in read('scales'):
        port, road = PORTS.get(name), re.sub(r'\b(US|OR)(\d)', r'\1 \2', road)
        if name.startswith('Eagle Point'):
            name, way = 'Eagle Point', 'N&S'
        if name in seen:
            continue
        seen.add(name)
        spot = 'US 730 at I-82' if port == 'Umatilla' else '%s %s%s' % (road, WAY[way], '' if port == 'Klamath Falls' else ', mile ' + mile)
        name = port + ' Port of Entry' if port else re.sub(r' (NB|SB|EB|WB|NB99)$', '', name) + ' weigh station'
        out.append(feature('Point', xy, {'n': name, 'd': spot, 'src': 'ODOT truck scale map (2024)'}))
    return out


def rest():
    out, sites = [], {}
    for f in json.load(open('data/truck-parking.geojson'))['features']:
        if f['properties']['s'] == 'OR':
            sites.setdefault(f['properties']['n'], []).append(f)
    for name, fs in sites.items():
        main = next(f['properties'] for f in fs if f['properties']['r'] != 'NA')
        road = re.sub(r'\b(US|OR) 0*', r'\1 ', main['r']) + ', mile ' + str(round(float(main['m']), 1))
        spots = {tuple(f['geometry']['coordinates']): f for f in fs}
        for xy, f in spots.items():
            two = len(fs) > 1 and len(spots) == 1
            out.append(feature('Point', list(xy), {'k': 'rest', 'n': name + ' Rest Area', 'd': road + (', one on each side' if len(fs) > 1 else ''), 'p': f['properties'].get('p', 0) * (2 if two else 1), 't': 1,
                                                   'src': 'FHWA truck parking survey'}))
    return out + [feature('Point', [x, y], {'k': 'rest', 'n': n, 'd': d, 't': 1, 'src': 'ODOT rest areas'}) for x, y, n, d in REST]


if __name__ == '__main__':
    save('data/or-clearances.geojson', heights())
    save('data/or-truck.geojson', truck())
    save('data/official-stops/OR-weigh.geojson', weigh())
    save('data/official-stops/OR-rest.geojson', rest())
