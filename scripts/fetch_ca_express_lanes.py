"""Bay Area express lanes from MTC (Metropolitan Transportation Commission, the region's transportation agency).

Source: MTC's Express Lanes (2025) layer, a public map service (MTC marks the layer as a draft):
  https://services3.arcgis.com/i2dkYWmb4wHvYPda/arcgis/rest/services/express_lanes_2025/FeatureServer/0
Only sections MTC lists as open are kept. Caltrans' statewide Express Lanes layer is no longer served
(checked Dec 28, 2026), and FHWA's HPMS has no California tolls, so this is the government source for them.

Writes data/toll-roads-state.geojson in the toll layer's form: st, n, ml=1, plus op (operator), dir, from,
to, hrs (hours), hov (HOV policy), src=mtc.
"""
import json
import time
import urllib.parse
import urllib.request

LAYER = 'https://services3.arcgis.com/i2dkYWmb4wHvYPda/arcgis/rest/services/express_lanes_2025/FeatureServer/0'
OUT = 'data/toll-roads-state.geojson'
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}


def get(params):
    url = LAYER + '/query?' + urllib.parse.urlencode(params)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                data = json.load(r)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(15)
    raise RuntimeError('no answer from MTC')


DIRS = {'NB': 'Northbound', 'SB': 'Southbound', 'EB': 'Eastbound', 'WB': 'Westbound'}


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '') else ''


def corridor_name(c):
    c = tidy(c)
    for a, b in (('I-', 'I-'), ('SR-', 'SR '), ('SR ', 'SR '), ('US-', 'US '), ('US ', 'US ')):
        if c.upper().startswith(a.upper()):
            return b + c[len(a):].strip()
    return c


def main():
    data = get({'where': '1=1', 'outFields': '*', 'outSR': '4326', 'f': 'geojson'})
    feats = data.get('features', [])
    statuses = {}
    for f in feats:
        s = tidy((f.get('properties') or {}).get('status'))
        statuses[s] = statuses.get(s, 0) + 1
    print('MTC express lane sections: %d; status values: %s' % (len(feats), statuses))
    out = []
    for f in feats:
        p = f.get('properties') or {}
        status = tidy(p.get('status')).lower()
        if not any(w in status for w in ('open', 'exist', 'operat')):
            continue
        g = f.get('geometry')
        if not g or g.get('type') not in ('LineString', 'MultiLineString'):
            continue

        def rnd(c):
            return [round(c[0], 5), round(c[1], 5)] if isinstance(c[0], (int, float)) else [rnd(x) for x in c]
        corridor = corridor_name(p.get('corridor'))
        direction = DIRS.get(tidy(p.get('direction')).upper(), tidy(p.get('direction')))
        hov = tidy(p.get('hov_policy'))
        if hov and hov[0].isdigit():
            hov = hov + ' people ride free or at a discount with a FasTrak Flex or CAV toll tag'
        props = {'st': 'CA', 'ml': 1, 'src': 'mtc', 'n': (corridor + ' Express Lanes').strip(),
                 'op': tidy(p.get('xln_oper')), 'dir': direction, 'from': tidy(p.get('start_desc')),
                 'to': tidy(p.get('end_desc')), 'hrs': tidy(p.get('oper_hours')), 'hov': hov}
        out.append({'type': 'Feature', 'geometry': {'type': g['type'], 'coordinates': rnd(g['coordinates'])},
                    'properties': {k: v for k, v in props.items() if v not in ('', None)}})
    print('Open express lane sections kept: %d' % len(out))
    if len(out) < 10:
        raise SystemExit('Too few open express lanes; keeping the old file')
    with open(OUT, 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': out}, f, separators=(',', ':'))
    print('Wrote', OUT)


if __name__ == '__main__':
    main()
