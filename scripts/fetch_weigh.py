"""States' own weigh station layers, for the official-stops layer (run before build_stops.py).

Writes data/official-stops/<ST>-weigh.geojson (points: n name, d where, src source). build_stops.py then
uses ONLY these for that state's weigh stations and leaves OpenStreetMap out. A thin or failed download
keeps last month's file. Location only: whether a scale is open is not public data.

Sources (public state GIS layers; none states a license, given as is; credit the agency):
  IL  IDOT Weigh Stations (View Only), ArcGIS Online, 28 sites
  IN  INDOT Facilities, layer 12 "Weigh Station" (8 INDOT-owned sites; may not be every ISP scale)
  KY  KYTC "Truck Parking Facilities in Kentucky", rows with LocationType 'Weigh Station' (sites with 5+
      truck spaces, so a very small scale could be missing)
  MA  MassDOT Assets/WeighStations (19 sites; on MassDOT's staging GIS host, production host tried first)
  SC  SCDOT Hosted Weight_Stations (9 sites; same list as SC DPS's truck parking page)
California and Florida come from fetch_california.py and fetch_florida.py.
"""
import json
import os
import re
import time
import urllib.parse
import urllib.request

OUT = 'data/official-stops'
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (github.com/snowshoe5055/Digital-Trucker-Atlas)'}

SOURCES = [
    {'st': 'IL', 'src': 'IDOT', 'min': 15, 'where': '1=1',
     'urls': ['https://services2.arcgis.com/aIrBD8yn1TDTEXoz/arcgis/rest/services/IDOT_Weigh_Stations__View_Only/FeatureServer/0'],
     'name': lambda a: a.get('FACILITY_N'), 'where_text': lambda a: a.get('ADDRESS')},
    {'st': 'IN', 'src': 'INDOT', 'min': 5, 'where': '1=1',
     'urls': ['https://gis.indot.in.gov/ro/rest/services/DOT/INDOT_FacilitiesRO/MapServer/12'],
     'name': lambda a: a.get('NAME'), 'where_text': lambda a: a.get('ADDRESS')},
    {'st': 'KY', 'src': 'KYTC', 'min': 8, 'where': "LocationType = 'Weigh Station' OR UPPER(FacilityName) LIKE '%WEIGH%'",
     'urls': ['https://services2.arcgis.com/CcI36Pduqd0OR4W9/arcgis/rest/services/Truck_Parking_Facilities_in_Kentucky/FeatureServer/0'],
     'name': lambda a: a.get('FacilityName'),
     'where_text': lambda a: ' '.join(x for x in (a.get('ROUTE_LBL') or a.get('Route') or '',
                                                  ('mile ' + str(a['MP'])) if a.get('MP') not in (None, '') else '') if x),
     'spaces': lambda a: a.get('TotalSpaces')},
    {'st': 'MA', 'src': 'MassDOT', 'min': 10, 'where': '1=1',
     'urls': ['https://gis.massdot.state.ma.us/arcgis/rest/services/Assets/WeighStations/FeatureServer/0',
              'https://gisstg.massdot.state.ma.us/arcgis/rest/services/Assets/WeighStations/FeatureServer/0'],
     'name': lambda a: ' '.join(x for x in (a.get('City_Town'), 'weigh station') if x),
     'where_text': lambda a: ' '.join(str(x) for x in (a.get('Route'), a.get('Direction')) if x)},
    {'st': 'SC', 'src': 'SCDOT', 'min': 5, 'where': '1=1',
     # SC gives both I-77 stations the northbound one's spot; the southbound lot is from USGS aerial photos
     'spots': {'84-mile marker Southbound I-77': [-80.97, 35.01538]},
     'urls': ['https://gis.scdot.org/hosting/rest/services/Hosted/Weight_Stations/FeatureServer/0'],
     'name': lambda a: ' '.join(x for x in (a.get('location'), 'weigh station') if x),
     'where_text': lambda a: ' '.join(str(x) for x in (a.get('routetype'), a.get('routenumber'), a.get('routedirection'),
                                                      ('mile ' + str(a['milemarker'])) if a.get('milemarker') else '') if x)},
]


def get(url, params, tries=3):
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(req, timeout=120) as r:
                data = json.load(r)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, err))
            time.sleep(10)
    raise RuntimeError('no answer')


def tidy(text):
    text = re.sub(r'\s+', ' ', str(text or '')).strip()
    if text.isupper():
        text = text.title()
    text = re.sub(r'\b(Nb|Sb|Eb|Wb|Us|Sr|Ws)\b', lambda m: m.group(1).upper(), text)
    return re.sub(r'\b(I|US|SR|SC)\s+(\d)', r'\1-\2', text)


def one(source):
    for url in source['urls']:
        try:
            data = get(url + '/query', {'where': source['where'], 'outFields': '*', 'returnGeometry': 'true',
                                        'outSR': '4326', 'f': 'json'})
            break
        except Exception as err:
            print('%s: %s failed (%s)' % (source['st'], url.split('/')[2], err))
    else:
        raise RuntimeError('no host answered')
    feats = data.get('features', [])
    print('%s (%s): %d features' % (source['st'], source['src'], len(feats)))
    if feats:
        print('  fields:', sorted(feats[0].get('attributes', {}).keys())[:30])
    out, seen = [], set()
    for f in feats:
        a, g = f.get('attributes') or {}, f.get('geometry') or {}
        if g.get('x') is None or g.get('y') is None:
            continue
        c = [round(g['x'], 5), round(g['y'], 5)]
        c = next((xy for start, xy in source.get('spots', {}).items() if str(source['name'](a)).startswith(start)), c)
        if tuple(c) in seen:   # the same point twice in the list: keep one
            continue
        seen.add(tuple(c))
        props = {'n': tidy(source['name'](a)) or 'Weigh station', 'src': source['src']}
        where = tidy(source['where_text'](a))
        if where:
            props['d'] = where
        if source.get('spaces'):
            sp = source['spaces'](a)
            if isinstance(sp, (int, float)) and sp > 0:
                props['p'] = int(sp)
        out.append({'type': 'Feature', 'geometry': {'type': 'Point', 'coordinates': c}, 'properties': props})
    if len(out) < source['min']:
        print('  only %d points; keeping the old file' % len(out))
        return
    path = '%s/%s-weigh.geojson' % (OUT, source['st'])
    with open(path, 'w') as fh:
        json.dump({'type': 'FeatureCollection', 'features': out}, fh, separators=(',', ':'))
    print('  wrote %s: %d weigh stations' % (path, len(out)))


def main():
    os.makedirs(OUT, exist_ok=True)
    for source in SOURCES:
        try:
            one(source)
        except Exception as err:
            print('%s failed: %s' % (source['st'], err))


if __name__ == '__main__':
    main()
