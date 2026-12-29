"""Washington: no-truck highways, posted and closed bridges, low clearances, Seattle truck streets and signs,
rest areas and weigh stations.

1. WSDOT map server, https://data.wsdot.wa.gov/arcgis/rest/services/Shared/
     BridgeData/MapServer/2: the state bridge inventory (WSBIS), every state, county, city and railroad bridge.
       LoadPostingStatus uses FHWA's SNBI item B.PS.01: first letter P permanent, T temporary, S supported; second
       letter O open, P posted for weight, R other restriction, A needs action (posting advised, not up yet),
       M/D sign missing or damaged; C closed; N not open. The list doesn't give the tons.
       Clearances are feet and inches as FFII (1305 = 13 ft 5 in); 0 and 9999 mean none.
       MinVertClrncOverDeck is on the bridge itself (old trusses). MinVertClrncUnderBridge is the lowest point under it,
       which may be a creek or a trail, so it is only used where a road is named underneath (road_under below).
     BridgeData/MapServer/1: the routes under state bridges, with the clearance on each (HwyMinVertClrnc, feet)
     RoadwayCharacteristicData/MapServer/4 (speed limits): used only for the shape of the two no-truck highways
     FacilitiesData/MapServer/8: open safety rest areas
2. WSDOT's 2024 truck parking list (services.arcgis.com/IYrj3otxNjPsrTRD): truck spaces at rest areas
3. Washington State Patrol scale houses, as mapped by the Puget Sound Regional Council (services6.arcgis.com/GWxg6t7KXELn1thE)
4. City of Seattle open data (services.arcgis.com/ZOyb2t4B0UYuYNYH): Major Truck Streets, and street signs that ban or
   limit trucks or warn of a low clearance

No-truck highways are WSDOT's permanent restrictions: SR 123 mileposts 7.5-16.34 and SR 410 mileposts 57.67-70
(Mount Rainier National Park: no commercial vehicles).

Writes data/wa-truck.geojson: lines k=no (n road, d detail), k=street (Seattle truck street);
  points k=bridge (n road, x name, s closed|posted|other|advised, id, o owner), k=sign (kind no|weight, text).
Writes data/wa-clearances.geojson: points id, inches, road, over, deck=1 (truss over the bridge's own deck), rr=1, sign=1.
Writes data/official-stops/WA-rest.geojson and WA-weigh.geojson.
"""
import collections
import json
import math
import re
import time
import urllib.parse
import urllib.request

WSDOT = 'https://data.wsdot.wa.gov/arcgis/rest/services/Shared/'
PARKING = 'https://services.arcgis.com/IYrj3otxNjPsrTRD/arcgis/rest/services/WA_TruckParkingLocations_2024/FeatureServer/0'
SCALES = 'https://services6.arcgis.com/GWxg6t7KXELn1thE/arcgis/rest/services/Weigh_Stations/FeatureServer/0'
SEATTLE = 'https://services.arcgis.com/ZOyb2t4B0UYuYNYH/arcgis/rest/services/'
MIN = {'bridge': 500, 'street': 500, 'sign': 60, 'clear': 100, 'rest': 40, 'weigh': 25}   # fewer = broken download
BOX = (-124.9, 45.5, -116.85, 49.05)
UA = {'User-Agent': 'Digital-Trucker-Atlas data job (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
SHOW = 180      # inches: 15 ft
# Limits WSDOT gives for posted state bridges on its truck restriction page (wsdot.com/travel/real-time/truck-restrictions,
# read December 29, 2026). The owner's Street View photo (June 2025) shows a lower sign during construction; WSDOT's entry is newer (April 2026), so he chose the state's numbers. Everything else on that page is for permit loads or is dated.
KNOWN = {'0000965A': {'n': 'SR 529 NB', 'd': 'Semi 36 tons. Truck and trailer 40 tons. Single truck 25 tons (2 to 5 axles), 29 tons (6 or more). WSDOT, April 2026. In June 2025 the sign said 29 tons for a semi, so go by the sign.', 'm': 36}}
NO_TRUCKS = (('123', 7.5, 16.34, 'SR 123'), ('410', 57.67, 70.0, 'SR 410'))


def get(url, params, tries=4):
    for attempt in range(tries):
        try:
            request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params), headers=UA)
            with urllib.request.urlopen(request, timeout=180) as response:
                data = json.load(response)
            if 'error' in data:
                raise RuntimeError(data['error'])
            return data
        except Exception as err:
            print('  try %d failed: %s' % (attempt + 1, str(err)[:200]))
            time.sleep(20)
    raise RuntimeError('no answer from ' + url)


def rows(layer, where='1=1', fields='*', oid='OBJECTID', shape='true', page=1000):
    offset = 0
    while True:
        data = get(layer + '/query', {'where': where, 'outFields': fields, 'outSR': 4326, 'orderByFields': oid, 'f': 'json',
                                      'returnGeometry': shape, 'resultOffset': offset, 'resultRecordCount': page})
        got = data.get('features', [])
        for f in got:
            yield {k: (v.strip() if isinstance(v, str) else v) for k, v in f['attributes'].items()}, f.get('geometry') or {}
        if not got or not (data.get('exceededTransferLimit') or len(got) == page):
            return
        offset += len(got)


def point(lon, lat, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)},
            'geometry': {'type': 'Point', 'coordinates': [round(lon, 5), round(lat, 5)]}}


def lines(paths, props):
    out = [[[round(x[0], 5), round(x[1], 5)] for x in p] for p in paths or [] if len(p) > 1]
    if not out:
        return None
    return {'type': 'Feature', 'properties': props, 'geometry': {'type': 'MultiLineString', 'coordinates': out}}


def ffii(v):
    """1305 -> 161 inches"""
    v = int(v or 0)
    return 0 if v <= 0 or v >= 9900 or v % 100 > 11 else v // 100 * 12 + v % 100


def neat(s):
    s = re.sub(r'\s+', ' ', s or '').replace(' | ', ' / ').strip()
    if s.isupper():
        s = s.title()
    s = re.sub(r'\b(Us|Sr|Nb|Sb|Eb|Wb|Bnsf|Rr|Ne|Nw|Se|Sw|Bn|Bnrr|Uprr)\b', lambda m: m[1].upper(), s)
    s = re.sub(r"\b(\d+)(St|Nd|Rd|Th)\b", lambda m: m[1] + m[2].lower(), s)
    return re.sub(r'\b(US|SR|I)-?\s?0*(\d+)', lambda m: m[1] + ('-' if m[1] == 'I' else ' ') + m[2], s)


ROAD = re.compile(r"\b(PARKWAY|ST|STREET|AVE|AVENUE|RD|ROAD|WAY|WY|DR|DRIVE|BLVD|LANE|LN|HWY|HIGHWAY|PKWY|LOOP|PL|CT|RAMP|RAMPS|"
                  r"SR ?-?\d+|US ?-?\d+|I-?\d+|CITY STREETS|STREETS)\b", re.I)
NOT_ROAD = re.compile(r'\b(CREEK|CR|RIVER|RIV|SLOUGH|CANAL|LAKE|LK|WASH|TRAIL|PED|PEDESTRIAN|BIKE|CROSSING|GAME|CATTLE|PASS|BAY|'
                      r'TRIBUTARY|FISH|PASSAGE|CULVERT|DITCH|CHANNEL|TERRAIN|SWALE|GULCH|ACCESS|MAINT|MAINTENANCE|PRIVATE|FARM|'
                      r'PATH|WATERWAY|HARBOR|INLET|SLIP|CLOVERLEAF PARK)\b', re.I)
RAIL = re.compile(r'\b(RR|BNSF|BNRR|BN|UPRR|RAILROAD|RAILWAY|RY|RAIL|TMBL|TRACKS?)\b', re.I)


FREEWAY = re.compile(r'^(I-\d+|SR 16|SR 167|SR 520)\b')


def rough(lat, lon):
    """Old records are rounded to a whole minute, which can be a few hundred yards off"""
    return 1 if any(abs(v * 60 - round(v * 60)) < 0.0005 for v in (lat, lon)) else 0


def road_under(a):
    """The public road under a bridge, or '' when only water, a trail, a track or a private lane is named there."""
    if a.get('OnUnderCode') == '2':          # the record itself is the route under the structure
        name = a.get('FeatureName') or a.get('CrossingDescription') or ''
        if name == 'HEWITT BN':              # Hewitt Ave in Everett, under BNSF
            return 'Hewitt Ave'
        if RAIL.search(name) or name == 'Terrain':
            return name if ROAD.search(RAIL.sub('', name)) else ''
        return name if ROAD.search(name) or not NOT_ROAD.search(name) else ''
    m = re.match(r'BURKE GILMAN TR/(.+)', a.get('CrossingDescription') or '')
    if m:                                    # the trail's old railroad bridges over Seattle streets
        return m[1]
    m = re.search(r'\bOVER\b(.+)$', a.get('CrossingDescription') or '', re.I)
    if not m:
        return ''
    # "RR, AIRPORT WAY": keep the parts that are roads. A river in the list means the low point may be over water.
    parts = [p.strip() for p in re.split(r'[/,&|]| AND ', m[1]) if p.strip()]
    if any(NOT_ROAD.search(p) for p in parts):
        return ''
    roads = [p for p in parts if ROAD.search(p) and not RAIL.search(p)]
    return ' / '.join(roads)


def bridges():
    fields = ('ObjectID,StructureId,StructureName,StructureLocation,CityName,CountyName,Owner,OnUnderCode,CrossingDescription,FeatureName,'
              'FeatureType,RouteNumber,MinVertClrncOverDeck,MinVertClrncUnderBridge,HwyMinVertClrnc,LoadPostingStatus,Latitude,Longitude')
    posted, clear, seen = [], [], collections.Counter()
    skipped = []
    for a, g in rows(WSDOT + 'BridgeData/MapServer/2', fields=fields, oid='ObjectID', shape='false'):
        lat, lon = a.get('Latitude') or 0, a.get('Longitude') or 0
        if lon > 0:
            lon = -lon
        if not (BOX[0] < lon < BOX[2] and BOX[1] < lat < BOX[3]):
            continue
        s = a.get('LoadPostingStatus') or ''
        seen[s] += 1
        ped = a.get('FeatureType') == 'P' or re.search(r'\b(PED|PEDESTRIAN|TRAIL|BIKE|FERRY|SLIP|DOLPHIN)\b',
                                                      ' '.join([a.get('StructureName') or '', a.get('FeatureName') or '']), re.I)
        kind = ('closed' if s == 'C' else 'posted' if s in ('PP', 'TP', 'SP') else 'other' if s in ('PR', 'TR', 'SR')
                else 'advised' if len(s) == 2 and s[1] in 'AMD' else '')
        if kind and a.get('OnUnderCode') != '2' and not ped:
            posted.append(point(lon, lat, {'k': 'bridge', 'n': neat(a.get('FeatureName')), 'x': neat(a.get('CrossingDescription') or a.get('StructureName')),
                                           's': kind, 'id': a.get('StructureId'), 'o': a.get('Owner'),
                                           **KNOWN.get(a.get('StructureId'), {})}))
        if re.search(r'HARRISON|SR 823|SR 504', ' '.join([a.get('StructureName') or '', a.get('FeatureName') or '']), re.I) and kind:
            print('   check:', a.get('StructureId'), a.get('StructureName'), a.get('FeatureName'), a.get('StructureLocation'), s, lat, lon)
        deck, under = ffii(a.get('MinVertClrncOverDeck')), ffii(a.get('MinVertClrncUnderBridge'))
        rr = 1 if a.get('Owner') == 'Railroad' or re.search(r'\bUNDER\b.*\b(RR|BNSF|BNRR|UPRR|RAIL)', a.get('CrossingDescription') or '', re.I) else 0
        if 84 <= deck < SHOW and not ped and a.get('OnUnderCode') != '2':
            clear.append(point(lon, lat, {'id': a['StructureId'] + 'd', 'inches': deck, 'road': neat(a.get('FeatureName')), 'deck': 1,
                                          'over': neat(a.get('StructureName'))}))
        if 84 <= under < SHOW:
            road = road_under(a)
            if road and FREEWAY.search(neat(road)) and under < 168 and not re.search('RAMP', road, re.I):
                skipped.append('FREEWAY %s | %s | %d' % (a.get('CrossingDescription'), a.get('HwyMinVertClrnc'), under))   # a slope or shoulder, not the lanes
            elif road:
                clear.append(point(lon, lat, {'id': a['StructureId'], 'inches': under, 'road': neat(road), 'rr': rr, 'rough': rough(lat, lon),
                                              'over': neat(a.get('CrossingDescription') or a.get('StructureName'))}))
            else:
                skipped.append('%s | %s | %d' % (a.get('CrossingDescription') or a.get('StructureName'), a.get('OnUnderCode'), under))
    print('Bridge posting codes:', dict(seen))
    print('Low spots left out, no public road named underneath: %d' % len(skipped))
    for x in skipped:
        print('   -', x)
    # State bridges: the routes under them have their own clearance, exact to the route
    have = {f['properties']['id']: f['properties'] for f in clear}
    n = 0
    for a, g in rows(WSDOT + 'BridgeData/MapServer/1', oid='ObjectID'):
        feet = a.get('HwyMinVertClrnc') or 0
        if not 7 <= feet < 15 or 'x' not in g:
            continue
        # tenths of a foot, rounded down so the sign is never too tall
        inches = math.floor(round(feet, 2) * 12 + 1e-6)
        n += 1
        print('   under:', feet, a.get('FeatureName'), '|', a.get('CrossingDescription'), '|', a.get('MinVertClrncUnderBridge'))
        if a['StructureId'] in have and neat(a.get('FeatureName'))[:5] == have[a['StructureId']]['road'][:5]:
            have[a['StructureId']]['inches'] = min(inches, have[a['StructureId']]['inches'])      # two numbers: show the lower
        if a['StructureId'] in have or (FREEWAY.search(neat(a.get('FeatureName'))) and inches < 168):
            continue
        clear.append(point(g['x'], g['y'], {'id': a['StructureId'] + 'u%d' % n, 'inches': inches, 'road': neat(a.get('FeatureName')),
                                            'over': neat(a.get('CrossingDescription') or a.get('StructureName'))}))
    print('Routes under state bridges, under 15 ft: %d' % n)
    return posted, clear


def no_trucks():
    out = []
    for route, a0, a1, name in NO_TRUCKS:
        paths = []
        for a, g in rows(WSDOT + 'RoadwayCharacteristicData/MapServer/4', where="RouteIdentifier LIKE '%s%%'" % route):
            if (a.get('RouteIdentifier') or '')[:4] not in (route, route + 'i', route + 'd'):
                continue
            b, e = a['BeginStateRouteMilepost'], a['EndStateRouteMilepost']
            if e <= a0 or b >= a1 or e <= b:
                continue
            for p in g.get('paths', []):       # cut the piece where the ban starts and ends
                size = [0]
                for u, v in zip(p, p[1:]):
                    size.append(size[-1] + math.hypot((u[0] - v[0]) * math.cos(math.radians(u[1])), u[1] - v[1]))
                total = size[-1] or 1
                keep = [q for q, d in zip(p, size) if a0 <= b + (e - b) * d / total <= a1]
                if len(keep) > 1:
                    paths.append(keep)
        f = lines(paths, {'k': 'no', 'n': name, 'd': 'No commercial vehicles, mileposts %g to %g (Mount Rainier National Park). Both directions.' % (a0, a1)})
        if not f:
            raise RuntimeError('no shape for ' + name)
        ends = [p[0] for p in paths] + [p[-1] for p in paths]
        print('%s: %d pieces, from %s to %s' % (name, len(paths), min(ends, key=lambda q: q[1]), max(ends, key=lambda q: q[1])))
        out.append(f)
    return out


def tidy(s):
    """Sign text in plain case: "WEIGHT LIMIT SINGLE UNIT VEHICLES 2-3 AXLES 19T" -> one limit after another"""
    s = re.sub(r'\s+', ' ', s.replace('/', '. ')).strip().lower()
    s = s.replace('10,000gvwr', '10,000 lb').replace('10000', '10,000').replace(' gvw', ' lb gross').replace('vehs ', 'vehicles ').replace('columbia st', 'Columbia St')
    s = re.sub(r'((?:\d+|\d-\d|\d\+) axles|truck|vehicles) (\d+) tons', r'\1: \2 tons', s)
    s = re.sub(r'(\d tons) (?=\d|truck|combination)', r'\1, ', s)
    return re.sub(r'(^|\. )(\w)', lambda m: m[1] + m[2].upper(), s)


def block(desc):
    """17TH NB AVE NE 0560 BLOCK E SIDE ( 20) ... -> 17th Ave NE, 5600 block"""
    m = re.match(r'(.*?) (\d{4}) BLOCK', re.sub(r' [NSEW]B (?=(AVE|ST|WAY|RD|BLVD|DR)\b)', ' ', (desc or '').split(' (')[0].strip().upper()))
    if not m:
        return neat((desc or '').split(' (')[0].upper())
    return '%s, %d block' % (neat(m[1]), int(m[2]) * 10)


def seattle():
    streets, signs, clear = [], [], []
    for a, g in rows(SEATTLE + 'Freight/FeatureServer/0', where="MJTRK_STR_FLAG='Y'"):
        f = lines(g.get('paths'), {'k': 'street'})
        if f:
            streets.append(f)
    where = ("CURRENT_STATUS='INSVC' AND (UPPER(TEXT) LIKE '%TRUCK%' OR UPPER(TEXT) LIKE '%GVW%' OR UPPER(TEXT) LIKE '%CLEARANCE%'"
             " OR UPPER(TEXT) LIKE '%WEIGHT LIMIT%')")
    kinds = collections.Counter()
    service = SEATTLE + 'SDOT_Street_Signs/FeatureServer'      # its layer number changes when the city reloads it
    for a, g in rows('%s/%d' % (service, get(service, {'f': 'json'})['layers'][0]['id']), where=where, fields='OBJECTID,UNITID,SIGNTYPE,TEXT,UNITDESC,SHAPE_LNG,SHAPE_LAT'):
        raw, lon, lat = a.get('TEXT') or '', a.get('SHAPE_LNG'), a.get('SHAPE_LAT')
        if not lon or not lat:
            continue
        text = re.sub(r'\*(HGT|WTH|CLR|RFL|SH):.*', '', raw)
        text = re.sub(r'DGST:.*?TXT:|\*(CHG|BFR) LN \d+:', ' ', text)
        text = re.sub(r'(?<=\D),|,(?=\D)', ' ', text)
        text = re.sub(r'\s+', ' ', text).strip(' "')
        up = text.upper()
        low = re.search(r"CLEARANCE\s*(\d{1,2})'\s*-?\s*(\d{1,2})?", up)
        if low:
            inches = int(low[1]) * 12 + int(low[2] or 0)
            if 84 <= inches < SHOW:
                clear.append(point(lon, lat, {'id': a['UNITID'], 'inches': inches, 'sign': 1, 'road': block(a.get('UNITDESC')), 'over': ''}))
                kinds['clearance'] += 1
            continue
        turn = re.search(r'NO (RIGHT|LEFT|135-DEGREE RIGHT) TURN|CIRCLE OVER (LEFT|LT|RT|135 RT) ARROW|NO TURNS ONTO (\w+)', up)
        if turn and re.search(r'TRUCK|10,?000', up):
            way = 'onto ' + turn[3].title() if turn[3] else 'left' if (turn[1] or turn[2]) in ('LEFT', 'LT') else 'right'
            who = ('trucks over 40 ft' if '40 FT' in up else 'combination trucks' if 'COMBINATION' in up
                   else 'vehicles over 10,000 lb' if re.search('10,?000', up) else 'trucks')
            kinds['turn'] += 1
            signs.append(point(lon, lat, {'k': 'sign', 'kind': 'turn', 'n': block(a.get('UNITDESC')),
                                          'text': 'No turn %s for %s' % (way, who) if turn[3] else 'No %s turn for %s' % (way, who)}))
            continue
        if re.search(r'PARK|EMERGENCY VEH|LOAD ONLY|LOAD/UNLOAD|LOAD AND|\bCLZ\b|TRUCK ROUTE|TURN ?AROUND|LANE|STOPS|TAZ|OVERLEGAL|CURB', up):
            kinds['left out'] += 1
            continue
        if 'VIADUCT' in up or 'COLUMBIA ST RAMP' in up:        # the Alaskan Way Viaduct was torn down in 2019
            continue
        no = re.search(r'NO VEHICLES OVER|\[NO TRUCKS\]|SLASHED (?:RED )?CIRCLE OVER TRUCK|LOCAL ACCESS ONLY|NO TRUCKS|VEHS? OVER 10,?000.*EXCEPT', up)
        weight = re.search(r'WEIGHT LIMIT|OVER \d+ ?T\b', up)
        if not no and not weight:
            kinds['other'] += 1
            print('   sign not used:', text[:110])
            continue
        kinds['no' if no else 'weight'] += 1
        text = re.sub(r'\d+"X\d+"|BLACK ON WHITE|"|\bLINE\b', ' ', text)
        text = re.sub(r'OVER (\d+) ?T\b', r'over \1 tons', text.replace('RED SLASHED CIRCLE OVER TRUCK', 'NO TRUCKS').replace('OVER3T', 'OVER 3T'))
        text = re.sub(r'(\d+) ?T\b', r'\1 tons', text)
        text = text.replace('[NO TRUCKS]', 'No trucks').replace('[SLASHED RED CIRCLE OVER TRUCK]', 'No trucks').replace('[TRUCK]', 'truck').replace('[COMBINATION TRUCK]', 'combination truck')
        signs.append(point(lon, lat, {'k': 'sign', 'kind': 'no' if no else 'weight', 'text': tidy(re.sub(r'\[|\]', '', text)),
                                      'n': block(a.get('UNITDESC'))}))
    print('Seattle signs:', dict(kinds))
    # The same sign faces both ways and repeats along a block: one dot per 60 m and text
    out = []
    for f in signs:
        c = f['geometry']['coordinates']
        if any(o['properties']['text'] == f['properties']['text'] and
               math.hypot((o['geometry']['coordinates'][0] - c[0]) * 74800, (o['geometry']['coordinates'][1] - c[1]) * 111320) < 60 for o in out):
            continue
        out.append(f)
    return streets, out, clear


# Rest areas whose place WSDOT writes in its own way
PLACE = {'PROSSER': 'I-82, exit 80', 'SCHRAG SRA WB': 'I-90 Westbound, mile 199', 'SCHRAG SRA EB': 'I-90 Eastbound, mile 199',
         'BEVIN LAKE': 'US 12, mile 126', 'ELBE': 'SR 7, mile 17', 'TRAVELERS REST': 'I-90, exit 53'}


def stops():
    spaces = [a for a, g in rows(PARKING, oid='FID', shape='false')]
    print('WSDOT truck parking list:', collections.Counter((a.get('Public___P'), a.get('Type')) for a in spaces))
    rest = []
    for a, g in rows(WSDOT + 'FacilitiesData/MapServer/8'):
        if 'x' not in g:
            continue
        m = re.match(r'(.*?)\s+SRA\b\s*(NB|SB|EB|WB)?', a['SiteName'])
        if re.search('SEWAGE|DODGE JCT', a['SiteName']):     # not stops
            continue
        name = {'MADER/DUSTY': 'Dusty', 'TRAVELERS REST': "Traveler's Rest (Snoqualmie Summit)", 'CHAMBERLAIN LK': 'Chamberlain Lake'}.get(
            m[1] if m else '', neat(m[1] if m else a['SiteName'].replace(' SMF/SRA', '')))
        side = (m[2] or '') if m else ''
        loc = re.match(r'(I|US|SR)[ -]*(\d+)\D+MP ([\d.]+)', a.get('SiteLocation') or '')
        road = ('I-%s' if loc and loc[1] == 'I' else (loc[1] if loc else '') + ' %s') % loc[2] if loc else ''
        road = re.sub(r'^SR (2|12|97|101|195|197|395|730)$', r'US \1', road)
        road = 'I-82' if road == 'SR 82' else 'US 195' if a['SiteName'].startswith('HORN SCHOOL') else road
        near = min(spaces, key=lambda s: math.hypot((s['Longitude'] - g['x']) * 0.68, s['Latitude'] - g['y']))
        far = math.hypot((near['Longitude'] - g['x']) * 0.68, near['Latitude'] - g['y']) * 69
        rest.append(point(g['x'], g['y'], {'k': 'rest', 'n': name.replace('Seatac', 'SeaTac') + ' Rest Area', 'd':
                                           next((v for k, v in PLACE.items() if a['SiteName'].startswith(k)), '') or ' '.join(x for x in (road, {'NB': 'Northbound', 'SB': 'Southbound', 'EB': 'Eastbound', 'WB': 'Westbound'}.get(side, '')) if x) +
                                           (', mile %d' % round(float(loc[3])) if loc else ''),
                                           'p': near.get('FINAL_SPAC') if far < 0.4 and near.get('Public___P') == 'Public' and 'eigh' not in (near.get('Type') or '') else None,
                                           'src': 'WSDOT'}))
        print('   rest:', a['SiteName'], '|', a.get('SiteLocation'), '|', near.get('Facility_N'), round(far, 2), near.get('FINAL_SPAC'))
    weigh = []
    for a, g in rows(SCALES):
        road = re.sub(r'^SR (2|12|97|101|195|197|395|730)$', r'US \1', (a.get('corridor') or '').replace('US-', 'US '))
        side = re.search(r'\b([NSEW])/?B\b', ' '.join([a.get('mp_display') or '', a.get('name') or '', a.get('city') or '']))
        name = {'Northbend': 'North Bend', 'Rearden': 'Reardan', '': 'State line'}.get((a.get('name') or '').strip(), (a.get('name') or '').strip())
        name = re.sub(r' [NSEW]/B$', '', name)
        name = '%s (portable scales)' % a['city'] if name.startswith('Portable') else name + ' Weigh Station'
        weigh.append(point(g['x'], g['y'], {'n': name,
                                            'd': ' '.join(x for x in (road, {'N': 'Northbound', 'S': 'Southbound', 'E': 'Eastbound', 'W': 'Westbound'}[side[1]] if side else '') if x) + (', mile %s' % a['mile_post'] if a.get('mile_post') else ''),
                                            'p': a.get('parking_stall'), 'src': 'Washington State Patrol scale houses'}))
        print('   scale:', a.get('scale_house'), a.get('name'), '|', road, a.get('mp_display'), '|', a.get('city'), round(g['y'], 5), round(g['x'], 5), a.get('parking_stall'))
    return rest, weigh


def both(posted, clear):
    """An old truss can be low and weight-posted: its two dots sit on one spot, so the height popup also names the limit (w)"""
    at = {f['properties']['id']: f['properties'] for f in posted}
    n = 0
    for f in clear:
        p = f['properties']
        b = at.get(p['id'][:8])
        if p.get('deck') and b:
            p['w'] = b.get('d') or b['s']
            n += 1
    print('Low bridges that also have a weight limit:', n)


def save(path, feats):
    feats.sort(key=lambda f: json.dumps([f['properties'], f['geometry']['coordinates'][:1]], sort_keys=True))
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in feats) + '\n]}\n')
    print('wrote %s: %d' % (path, len(feats)))


def main():
    posted, clear = bridges()
    bans = no_trucks()
    streets, signs, low = seattle()
    # A Seattle clearance sign next to an inventory bridge: the sign is the posted height, so it wins
    for f in low:
        c = f['geometry']['coordinates']
        clear = [o for o in clear if math.hypot((o['geometry']['coordinates'][0] - c[0]) * 74800, (o['geometry']['coordinates'][1] - c[1]) * 111320) > 60]
    clear += low
    rest, weigh = stops()
    counts = {'bridge': len(posted), 'street': len(streets), 'sign': len(signs), 'clear': len(clear), 'rest': len(rest), 'weigh': len(weigh)}
    print(counts, collections.Counter(f['properties']['s'] for f in posted))
    short = {k: v for k, v in counts.items() if v < MIN[k]}
    if short:
        raise SystemExit('Too few, keeping the saved files: %s' % short)
    both(posted, clear)
    save('data/wa-truck.geojson', bans + streets + posted + signs)
    save('data/wa-clearances.geojson', clear)
    save('data/official-stops/WA-rest.geojson', rest)
    save('data/official-stops/WA-weigh.geojson', weigh)


if __name__ == '__main__':
    main()
