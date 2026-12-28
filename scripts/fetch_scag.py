"""Southern California city truck routes: SCAG's Regional Truck Route Shapefile (RTRS).

Source: Southern California Association of Governments (SCAG), open data layer TRN_TruckRoute_LN_SCAG
  https://maps.scag.ca.gov/scaggis/rest/services/OpenData/TRN_TruckRoute_LN_SCAG/MapServer/0
Truck routes that cities and counties name in their general plans and municipal codes, across Imperial,
Los Angeles, Orange, Riverside, San Bernardino and Ventura counties (Los Angeles, Long Beach and the rest).

Used with SCAG's permission (email of Dec 28 2026, docs/permissions/SCAG-regional-truck-routes-2026-12-28.pdf).
Their conditions, which the app follows:
  - name SCAG as the source and keep SCAG's data disclaimer reachable (saved in meta.json, shown in the app);
  - show the dataset version and the date it was last refreshed (meta.json);
  - never suggest SCAG endorses or sponsors the atlas or any service around it.
SCAG says the dataset is preliminary and under review by the cities; an updated draft is expected in
spring/summer 2027. The monthly job picks it up when it appears at the same address.

Writes 1/4-degree map squares data/scag-truck/X_Y.json (index.json lists them), rows
[street name, coords, rule, kind] (kind route = truck route, no = trucks not permitted), plus data/scag-truck/meta.json.
"""
import datetime
import json
import math
import os
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_california import simplify   # same line thinning as the Caltrans layer

SERVICE = 'https://maps.scag.ca.gov/scaggis/rest/services/OpenData/TRN_TruckRoute_LN_SCAG/MapServer'
LAYER = SERVICE + '/0'
OUT_DIR = 'data/scag-truck'
CELL = 0.25          # must match SCAG_CELL in index.html
MIN_ROWS = 2000      # fewer means a broken download: keep last month's files
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}


def get(url, params=None, tries=3):
    full = url + ('?' + urllib.parse.urlencode(params) if params else '')
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(full, headers=UA), timeout=180) as response:
                data = json.load(response)
            if isinstance(data, dict) and 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(20)
    raise RuntimeError('no answer from ' + full)


def tidy(v):
    return ' '.join(str(v).split()) if v not in (None, '', '<Null>', 'Null', 'N/A') else ''


def plain(html):
    """SCAG's disclaimer comes as HTML: keep the words."""
    text = re.sub(r'<[^>]+>', ' ', html or '')
    for a, b in (('&nbsp;', ' '), ('&amp;', '&'), ('&quot;', '"'), ('&#39;', "'"), ('&lt;', '<'), ('&gt;', '>')):
        text = text.replace(a, b)
    return ' '.join(text.split())


def day(ms):
    return datetime.datetime.fromtimestamp(ms / 1000, datetime.timezone.utc).strftime('%Y-%m-%d') if ms else ''


def clock(ms):
    """Esri stores a time of day as a date on Jan 1 1970 (or 1899); keep the hour and minute."""
    if ms in (None, ''):
        return ''
    t = datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(milliseconds=ms)
    return t.strftime('%H:%M')


def weight(v):
    """City codes give tons (3, 5, 10) or pounds (6,000 - 80,000); the field has no unit, so read it by size."""
    if v in (None, '') or v <= 0:
        return ''
    if v <= 100:
        return '%g tons' % v
    return '{:,.0f} lbs'.format(v)


TYPES = {'TR': 'route'}     # TR = designated truck route; PR... = prohibited route (e.g. "PR(Trucks over 3 tons not permitted)")
FALLBACK_DISCLAIMER = ('The information is provided with no warranty of any kind, expressed or implied, including but not '
                       'limited to the implied warranties of merchantability and fitness for a particular purpose. '
                       'SCAG terms of use: https://scag.ca.gov/terms-use')


def kind_of(p):
    t = tidy(p.get('TR_Type')).upper()
    return 'no' if t.startswith('PR') else 'route'


def rule_text(p):
    city = tidy(p.get('CITY')).title() or 'the city'
    t = tidy(p.get('TR_Type'))
    if kind_of(p) == 'no':
        inside = re.search(r'\((.*)\)', t)
        parts = ['%s on this street (%s).' % (inside.group(1).rstrip('.') if inside else 'Trucks not permitted', city)]
    else:
        parts = ['Designated truck route in %s.' % city]
    limits = []
    for key, words in (('Gross_Wt', 'gross'), ('Net_Wt', 'net'), ('Unladen_Wt', 'unladen'),
                       ('Gross_Empty_Wt', 'gross empty')):
        w = weight(p.get(key))
        if w:
            limits.append('over %s %s' % (w, words))
    if limits and kind_of(p) == 'route':
        parts.append("City's weight threshold for truck routes: trucks %s." % ' / '.join(limits))
    axles = p.get('Axles')
    if axles:
        parts.append('Applies to trucks with %s or more axles.' % axles)
    start, end = clock(p.get('Start_time')), clock(p.get('End_time'))
    if start and end and start != end:
        parts.append('Hours: %s to %s.' % (start, end))
    note = tidy(p.get('NOTES'))
    if note:
        parts.append(note.rstrip('.') + '.')
    year = p.get('YEAR')
    if year:
        parts.append("From the city's general plan or code (SCAG %s)." % year)
    return ' '.join(parts)


def chain(segs):
    """Joins segments that share an end point into longer lines (same street, same rule)."""
    out = []
    ends = {}
    for s in segs:
        s = list(s)
        joined = True
        while joined:
            joined = False
            for key, at_start in ((tuple(s[0]), True), (tuple(s[-1]), False)):
                other = ends.pop(key, None)
                if other is None:
                    continue
                ends.pop(tuple(other[0]), None)
                ends.pop(tuple(other[-1]), None)
                if at_start:
                    s = (other if tuple(other[-1]) == key else other[::-1]) + s[1:]
                else:
                    s = s + (other if tuple(other[0]) == key else other[::-1])[1:]
                joined = True
                break
        ends[tuple(s[0])] = s
        ends[tuple(s[-1])] = s
    seen = set()
    for s in ends.values():
        if id(s) not in seen:
            seen.add(id(s))
            out.append(s)
    return out


def download():
    feats, offset = [], 0
    while True:
        data = get(LAYER + '/query', {'where': '1=1', 'outFields': '*', 'returnGeometry': 'true', 'outSR': '4326',
                                      'geometryPrecision': '5', 'orderByFields': 'OBJECTID',
                                      'resultOffset': offset, 'resultRecordCount': 1000, 'f': 'geojson'})
        page = data.get('features', [])
        feats += page
        if len(page) < 1000 and not data.get('exceededTransferLimit'):
            break
        offset += len(page)
        time.sleep(1.5)   # gentle on SCAG's server
    return feats


def report(feats):
    counts = {}
    for f in feats:
        p = f.get('properties') or {}
        for key in ('TR_Type', 'Gross_Wt', 'Net_Wt', 'Unladen_Wt', 'Gross_Empty_Wt', 'Axles', 'YEAR', 'COUNTY'):
            counts.setdefault(key, {})
            v = str(p.get(key))
            counts[key][v] = counts[key].get(v, 0) + 1
    for key, c in counts.items():
        print('  %s: %s' % (key, json.dumps(dict(sorted(c.items(), key=lambda kv: -kv[1])[:25]))))
    times = {}
    for f in feats:
        p = f.get('properties') or {}
        t = '%s-%s' % (clock(p.get('Start_time')), clock(p.get('End_time')))
        times[t] = times.get(t, 0) + 1
    print('  hours:', json.dumps(dict(sorted(times.items(), key=lambda kv: -kv[1])[:15])))
    notes = {}
    for f in feats:
        n = tidy((f.get('properties') or {}).get('NOTES'))
        if n:
            notes[n] = notes.get(n, 0) + 1
    print('  notes (%d different):' % len(notes))
    for n, c in sorted(notes.items(), key=lambda kv: -kv[1])[:20]:
        print('    %5d  %s' % (c, n[:200]))
    if feats:
        print('  sample:', json.dumps(feats[0].get('properties'), default=str)[:500])


def main():
    info = get(LAYER, {'f': 'json'})
    item = {}
    try:
        item = get(SERVICE + '/info/iteminfo', {'f': 'json'})
    except Exception as err:
        print('item info failed: %s' % err)
    years = {}
    edited = day((info.get('editingInfo') or {}).get('lastEditDate') or (info.get('editingInfo') or {}).get('dataLastEditDate'))
    disclaimer = plain(item.get('licenseInfo'))
    if not disclaimer or len(disclaimer) < 60:
        words = plain(item.get('description') or info.get('description'))
        found = [x.strip() for x in re.split(r'(?<=\.)\s+', words) if 'warrant' in x.lower() or 'liab' in x.lower()]
        disclaimer = ' '.join(found) + (' SCAG terms of use: https://scag.ca.gov/terms-use' if found else '') if found else FALLBACK_DISCLAIMER
    print('layer: %s, last edited %s' % (info.get('name'), edited or 'unknown'))
    print('disclaimer: %s' % disclaimer[:600])

    feats = download()
    print('SCAG regional truck routes: %d segments' % len(feats))
    report(feats)
    for f in feats:
        y = (f.get('properties') or {}).get('YEAR')
        if y:
            years[y] = years.get(y, 0) + 1

    groups = {}
    for f in feats:
        p = f.get('properties') or {}
        g = f.get('geometry') or {}
        parts = [g['coordinates']] if g.get('type') == 'LineString' else g.get('coordinates', []) if g.get('type') == 'MultiLineString' else []
        street = tidy(p.get('Street_Nam')).title()
        city = tidy(p.get('CITY')).title()
        name = ', '.join(x for x in (street, city) if x)
        key = (name or city or 'City street', rule_text(p), kind_of(p))
        for coords in parts:
            pts = [[round(c[0], 5), round(c[1], 5)] for c in coords]
            pts = [q for i, q in enumerate(pts) if i == 0 or q != pts[i - 1]]
            if len(pts) >= 2:
                groups.setdefault(key, []).append(pts)

    rows = []
    for (name, rule, kind), segs in groups.items():
        for pts in chain(segs):
            pts = simplify(pts)
            if len(pts) >= 2:
                rows.append([name, pts, rule, kind])
    print('after joining: %d lines (%d streets)' % (len(rows), len(groups)))
    if len(rows) < MIN_ROWS:
        print('only %d lines: keeping the old files' % len(rows))
        return

    cells = {}
    for row in rows:
        lon, lat = row[1][len(row[1]) // 2]
        cells.setdefault('%d_%d' % (math.floor(lon / CELL), math.floor(lat / CELL)), []).append(row)
    shutil.rmtree(OUT_DIR, ignore_errors=True)
    os.makedirs(OUT_DIR)
    total = 0
    for key, cell_rows in cells.items():
        path = '%s/%s.json' % (OUT_DIR, key)
        with open(path, 'w') as f:
            json.dump(cell_rows, f, separators=(',', ':'))
        total += os.path.getsize(path)
    with open(OUT_DIR + '/index.json', 'w') as f:
        json.dump(sorted(cells), f)
    meta = {
        'source': 'Southern California Association of Governments (SCAG), Regional Truck Route Shapefile (RTRS)',
        'url': LAYER,
        'version': 'RTRS %s' % max(years, key=years.get) + (' (edited %s)' % edited if edited else '') if years else (edited or 'not given by SCAG'),
        'refreshed': datetime.date.today().isoformat(),
        'status': 'Preliminary: under review by local cities and counties. SCAG expects an updated draft in '
                  'spring/summer 2027.',
        'disclaimer': disclaimer,
        'permission': 'Used with SCAG\'s permission (Dec 28 2026). SCAG does not endorse or sponsor this atlas.',
        'segments': len(feats),
    }
    with open(OUT_DIR + '/meta.json', 'w') as f:
        json.dump(meta, f, indent=1, ensure_ascii=False)
    sizes = sorted(((os.path.getsize('%s/%s.json' % (OUT_DIR, k)), k) for k in cells), reverse=True)[:5]
    print('wrote %s: %d lines in %d squares, %.1f MB; biggest: %s' % (
        OUT_DIR, len(rows), len(cells), total / 1e6, ', '.join('%s %.0f KB' % (k, s / 1e3) for s, k in sizes)))


if __name__ == '__main__':
    main()
