"""Puts the road tunnels on the map: data/tunnels.geojson (FHWA inventory) -> data/tunnel-signs.geojson.

Adds the posted limits checked by hand (data/tunnel-limits.json) and the hazmat rules from FMCSA's registry
(data/hazmat.geojson), because the inventory alone is not safe to show:
  * its heights are MEASURED, often above the posted limit
  * it marks some tunnels "no hazmat restriction" that have one (Allegheny, Tuscarora, Fort Pitt)
Heights are rounded down. Tunnels with no truck use (busways, parking connectors) and the New York City crossings,
which have their own dots with full rules, are left out. No downloads.

Properties: n name, s state, f road, l length ft, h measured inches (g = 1: New York's legal height, 1 ft under measured),
ph posted inches, t extra rules, hz hazmat text, rg 1 = that text is from FMCSA's registry,
z 1 = hazmat limits (pink ring on the sign), c 1 = listed as closed,
w posted tons, src and url of the posted limit, i sign height in inches (posted, or the state's own measured height, mh in the limits file) (only when safe to show).
"""
import collections
import json
import math
import re

DANGER = 13 * 12 + 6
SHOW = 15 * 12
SKIP = re.compile(r'busway|silver line|harvard square|transit tunnel|wabash hov|parking|connector between|'
                  r'bus terminal|center parking|LRT|light rail', re.I)
CLASSES = {'0': 'all placarded hazmat', '1': 'explosives (1)', '2': 'gases (2)', '3': 'flammable liquids (3)',
           '4': 'flammable solids (4)', '5': 'oxidizers (5)', '6': 'poison (6)', '7': 'high-level radioactive (7)',
           '8': 'corrosive (8)', '9': 'class 9', 'i': 'poison inhalation hazard'}


def miles(a, b):
    return math.hypot((a[0] - b[0]) * math.cos(math.radians(a[1])) * 69.17, (a[1] - b[1]) * 69)


def to_line(p, a, b):
    k = math.cos(math.radians(p[1])) * 69.17
    ax, ay, bx, by = (a[0] - p[0]) * k, (a[1] - p[1]) * 69, (b[0] - p[0]) * k, (b[1] - p[1]) * 69
    dx, dy = bx - ax, by - ay
    t = max(0, min(1, -(ax * dx + ay * dy) / ((dx * dx + dy * dy) or 1)))
    return math.hypot(ax + t * dx, ay + t * dy)


def parts(g):
    if g['type'] == 'LineString':
        return [g['coordinates']]
    return g['coordinates'] if g['type'] == 'MultiLineString' else []


def registry_text(desc):
    """FMCSA's text without its code line, and the class codes in words"""
    text = re.sub(r'[\xa0 ]+', ' ', desc or '')
    m = re.search(r'Restrictions?:\s*([0-9i](?:\s*,\s*[0-9i])*)', text)
    codes = re.split(r'\s*,\s*', m[1]) if m else []
    details = ' '.join(x.strip() for x in re.findall(r'\[([^\]]{25,})\]?', text))
    if not details:
        rest = [x.strip() for x in text.split('\n') if x.strip() and 'Restriction' not in x]
        details = ' '.join(x for x in rest if re.search(r'not allowed|only in|cannot|prohibited|Classes|apply to', x))
    details = re.sub(r'\s*Hazmat shipper MUST.*', '', details, flags=re.S)
    if not re.search(r'allow|prohibit|cannot|permitted|restrict|required|requir|route|only|detour', details, re.I):
        details = ''                      # just says where the tunnel is
    if '(1)' in details:
        codes = []                        # this entry numbers its own list, so the class numbers would be wrong
    if len(details) > 520:                # whole sentences only
        details = details[:520].rsplit('. ', 1)[0] + '.'
    return codes, details.strip(' "')


def main():
    tunnels = json.load(open('data/tunnels.geojson'))['features']
    limits = json.load(open('data/tunnel-limits.json'))
    registry = [f for f in json.load(open('data/hazmat.geojson'))['features']
                if f['properties'].get('folder') == 'Restricted Routes'
                and not re.search(r'Any other highway|City Streets', f['properties'].get('description') or '')]
    nyc = [c['c'] for c in json.load(open('data/nyc-crossings.json'))['crossings']
           if 'Tunnel' in c['n'] or 'George' in c['n']]
    out, used, skipped, seen = [], collections.Counter(), [], set()
    for f in tunnels:
        p, at = f['properties'], f['geometry']['coordinates']
        name, road = re.sub(r'\s+', ' ', str(p.get('n') or '')).strip(), re.sub(r'\s+', ' ', str(p.get('f') or '')).strip()
        if name in ('None', ''):
            name = 'Tunnel'
        if SKIP.search(name + ' ' + road) or (p['s'] in ('NY', 'NJ') and any(miles(at, c) < 0.9 for c in nyc)):
            skipped.append('%s %s (%s)' % (p['s'], name, road))
            continue
        key = (name, tuple(at))
        if key in seen:
            continue
        seen.add(key)
        q = {'n': name, 's': p['s'], 'f': road, 'l': int(p.get('l') or 0)}
        if p.get('h'):
            # The download rounded tenths of a foot to the nearest inch; these are the ones it rounded up
            q['h'] = p['h'] - (1 if p['h'] % 12 in (4, 5, 10, 11) else 0)
            if p['s'] == 'NY' and q['h'] < 168:      # New York posts 1 ft under the measured height (VTL 1621(c))
                q['h'] -= 12
                q['g'] = 1
        if p.get('p') == 'K':
            q['c'] = 1
        if p.get('pg') and p['pg'] < 90:
            q['w'] = p['pg']
        for i, x in enumerate(limits['limits']):
            if x['s'] == p['s'] and x['m'].lower() in name.lower():
                used[i] += 1
                if x.get('h'):
                    q['ph'] = x['h'][0] * 12 + x['h'][1]
                if x.get('mh'):
                    q['h'] = q['i'] = x['mh'][0] * 12 + x['mh'][1]
                for k in ('t', 'hz', 'src', 'url'):
                    if x.get(k):
                        q[k] = x[k]
                if x.get('hz'):
                    q['z'] = 1
                break
        # Hazmat: the registry's own words for the restricted road through this tunnel
        best = None
        for r in registry:
            desc = r['properties']['description']
            reach = 0.35 if 'unnel' in desc else 0.06
            for line in parts(r['geometry']):
                for a, b in zip(line, line[1:]):
                    if abs(a[1] - at[1]) > 0.3 and abs(b[1] - at[1]) > 0.3 and (a[1] - at[1]) * (b[1] - at[1]) > 0:
                        continue
                    d = to_line(at, a, b)
                    if d < reach and (best is None or ('unnel' in desc, -d) > best[0]):
                        best = (('unnel' in desc, -d), r)
        if best and not q.get('hz'):
            codes, details = registry_text(best[1]['properties']['description'])
            if codes or details:
                turnpike = p['s'] == 'PA' and re.search(r'Turnpike|I-476', road + best[1]['properties']['description'], re.I)
                words = 'Not allowed or limited: ' + ', '.join(CLASSES[c] for c in codes) + '.' if codes else ''
                q['rg'] = 1
                q['hz'] = (words + (' ' + details if details else '')).strip()
                if turnpike:
                    q['pt'] = 1       # the app shows the Turnpike's own rules
                if codes != ['7']:    # high-level radioactive loads only: not a limit for ordinary hazmat
                    q['z'] = 1
        if p.get('hz') and not q.get('hz'):
            q['hz'], q['z'] = '?', 1
        # A height on the sign: the posted limit, or a measured height low enough to be a warning by itself
        if q.get('ph'):
            if q['ph'] < SHOW:
                q['i'] = q['ph']
        elif q.get('h') and q['h'] < DANGER:
            q['i'] = q['h']
        # Two bores side by side with the same height need one sign
        if 'i' in q and any(o['properties'].get('i') == q['i'] and miles(at, o['geometry']['coordinates']) < 0.12 for o in out):
            del q['i']
        out.append({'type': 'Feature', 'properties': q, 'geometry': f['geometry']})
    for i, x in enumerate(limits['limits']):
        if not used[i]:
            raise SystemExit('No tunnel matches the posted limit for %s %s' % (x['s'], x['m']))
    for f in out:
        q = f['properties']
        if q.get('ph') and q.get('h') and q['ph'] > q['h']:
            print('CHECK: posted above measured:', q['s'], q['n'], q['ph'], q['h'])
    with open('data/tunnel-signs.geojson', 'w') as fh:
        fh.write('{"type":"FeatureCollection","checked":"%s","features":[\n' % limits['checked'] +
                 ',\n'.join(json.dumps(x, separators=(',', ':')) for x in out) + '\n]}\n')
    P = [f['properties'] for f in out]
    print('%d tunnels on the map: %d with a posted limit, %d with a height sign, %d with hazmat limits (%d without details)'
          % (len(P), sum('ph' in q for q in P), sum('i' in q for q in P), sum('z' in q for q in P), sum(q.get('hz') == '?' for q in P)))
    print('Left out: ' + '; '.join(skipped))


if __name__ == '__main__':
    main()
