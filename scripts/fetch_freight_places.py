"""Humped railroad crossings and intermodal terminals, from federal open data (one small download each).

1. Humped crossings: FRA Highway-Rail Crossing Inventory (Form 71), data.transportation.gov m2f8-22s6, updated by
   FRA as railroads and states report. Only open, at-grade crossings with Low Ground Clearance signs (W10-5)
   posted, which is how humped crossings are marked. A hump with no sign is not in the data.
   Writes data/humped-crossings.geojson (points: s state, n street or highway, r railroad, c city,
   i FRA crossing id, x number of low clearance signs, v 1 if private).
2. Intermodal terminals: BTS NTAD Intermodal Freight Facilities, rail TOFC/COFC (truck-rail container ramps)
   and air-to-truck (named by airport code; the air list has no facility names). Writes data/intermodal.geojson (points: k rail|air, n name, a address, c city, s state,
   r railroad, e equipment, g access road).
Federal data, public domain. Run by hand (.github/workflows/freight-places.yml).
"""
import json
import time
import urllib.parse
import urllib.request

FRA = 'https://data.transportation.gov/resource/m2f8-22s6.json'
NTAD = 'https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/%s/FeatureServer/0/query'
FIPS = {'01': 'AL', '02': 'AK', '04': 'AZ', '05': 'AR', '06': 'CA', '08': 'CO', '09': 'CT', '10': 'DE', '11': 'DC', '12': 'FL', '13': 'GA', '15': 'HI', '16': 'ID', '17': 'IL', '18': 'IN', '19': 'IA', '20': 'KS', '21': 'KY', '22': 'LA', '23': 'ME', '24': 'MD', '25': 'MA', '26': 'MI', '27': 'MN', '28': 'MS', '29': 'MO', '30': 'MT', '31': 'NE', '32': 'NV', '33': 'NH', '34': 'NJ', '35': 'NM', '36': 'NY', '37': 'NC', '38': 'ND', '39': 'OH', '40': 'OK', '41': 'OR', '42': 'PA', '44': 'RI', '45': 'SC', '46': 'SD', '47': 'TN', '48': 'TX', '49': 'UT', '50': 'VT', '51': 'VA', '53': 'WA', '54': 'WV', '55': 'WI', '56': 'WY', '72': 'PR', '78': 'VI'}
NOT_A_NAME = {'CITY', 'COUNTY', 'STATE', 'PRIVATE', 'TOWNSHIP', 'TOWN', 'VILLAGE', 'FEDERAL', 'OTHER'}
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (one-off)'}


def get(url, params):
    req = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except Exception as err:
            if attempt == 2:
                raise
            print('  %s; trying again in a minute' % err)
            time.sleep(60)


def write(path, feats):
    with open(path, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' +
                ',\n'.join(json.dumps(x, separators=(',', ':')) for x in feats) + '\n]}\n')


def clean(v):
    v = (str(v) if v is not None else '').strip()
    return '' if v.upper() in ('', 'NONE', 'NULL', 'N/A', 'NA', 'UNKNOWN') else v


def humped():
    rows, offset = [], 0
    while True:
        page = get(FRA, {'$where': "numberlowgroundclearancesigns > 0 OR upper(lowgroundclearancesigns) in ('YES', 'Y', '1', 'TRUE')",
                         '$limit': 10000, '$offset': offset, '$order': 'crossingid'})
        rows += page
        print('FRA crossings with low ground clearance signs: %d so far' % len(rows))
        if len(page) < 10000:
            break
        offset += 10000
        time.sleep(2)
    seen = {}
    for key in ('crossingclosed', 'crossingposition', 'crossingtype', 'lowgroundclearancesigns'):
        seen[key] = sorted({str(r.get(key)) for r in rows})[:12]
    print('Values seen:', json.dumps(seen))
    feats, skipped = [], {'closed': 0, 'not at grade': 0, 'no location': 0}
    for r in rows:
        if str(r.get('crossingclosed', '')).strip().upper() in ('YES', 'Y', '1', 'TRUE'):
            skipped['closed'] += 1
            continue
        pos = str(r.get('crossingposition', '')).upper()
        if pos and 'GRADE' not in pos.replace('AT-GRADE', 'AT GRADE') or 'SEPARATED' in pos or 'UNDER' in pos or 'OVER' in pos:
            skipped['not at grade'] += 1
            continue
        try:
            lat, lon = float(r.get('latitude')), float(r.get('longitude'))
        except (TypeError, ValueError):
            skipped['no location'] += 1
            continue
        if not (17 < lat < 72 and -180 < lon < -60):
            skipped['no location'] += 1
            continue
        code = clean(r.get('statecode'))
        props = {'s': FIPS.get(code.zfill(2), code) if code.isdigit() else code}
        for key, field in (('n', 'street'), ('h', 'highwayname'), ('r', 'railroadname'), ('c', 'cityname'),
                           ('i', 'crossingid')):
            v = clean(r.get(field))
            if v and not (key == 'h' and v.upper() in NOT_A_NAME):
                props[key] = v
        try:
            signs = int(float(r.get('numberlowgroundclearancesigns') or 0))
            if signs:
                props['x'] = signs
        except ValueError:
            pass
        if 'PRIVATE' in str(r.get('crossingtype', '')).upper():
            props['v'] = 1
        feats.append({'type': 'Feature', 'properties': props,
                      'geometry': {'type': 'Point', 'coordinates': [round(lon, 5), round(lat, 5)]}})
    write('data/humped-crossings.geojson', feats)
    print('wrote data/humped-crossings.geojson: %d crossings (left out: %s)' % (len(feats), skipped))


def intermodal():
    feats = []
    for service, kind in (('NTAD_Intermodal_Freight_Facilities_Rail_TOFC_COFC', 'rail'),
                          ('NTAD_Intermodal_Freight_Facilities_Air_to_Truck', 'air')):
        data = get(NTAD % service, {'where': '1=1', 'outFields': '*', 'outSR': '4326', 'f': 'geojson',
                                    'resultRecordCount': 2000})
        n = 0
        for f in data.get('features', []):
            g = f.get('geometry')
            if not g:
                continue
            p = {k.upper(): v for k, v in (f.get('properties') or {}).items()}
            props = {'k': kind}
            if kind == 'air' and clean(p.get('LOCID')):
                props['n'] = 'Air cargo, airport ' + clean(p.get('LOCID'))
            for key, fields in (('n', ('TERMINAL', 'FACILITY', 'NAME', 'FAC_NAME')), ('a', ('TERM_ADDRESS', 'ADDRESS')),
                                ('c', ('CITY',)), ('s', ('STATE',)), ('r', ('RAIL_CO',)), ('e', ('EQUIPMENT',)),
                                ('g', ('ACCESS_RD',))):
                for field in fields:
                    v = clean(p.get(field))
                    if v:
                        props[key] = v
                        break
            feats.append({'type': 'Feature', 'properties': props,
                          'geometry': {'type': 'Point', 'coordinates': [round(c, 5) for c in g['coordinates'][:2]]}})
            n += 1
        print('%s: %d places (fields: %s)' % (service, n, sorted(p.keys()) if n else '-'))
        time.sleep(2)
    write('data/intermodal.geojson', feats)
    print('wrote data/intermodal.geojson: %d places' % len(feats))


if __name__ == '__main__':
    humped()
    intermodal()
