"""Northeast truck restrictions: Massachusetts, Connecticut and Baltimore, plus OpenStreetMap no-truck streets.

- Massachusetts: MassDOT road inventory (MassGIS "MassDOT Roads"), roads where trucks are excluded
  (T_EXC_TYPE other than "open to all vehicles"): DCR parkways, Storrow Drive, town truck exclusions, Boston.
- Connecticut: CTDOT OSTA "No Thru Trucks" streets and parkway restrictions (Merritt, Wilbur Cross, etc.).
- Baltimore: City freight network (MD iMAP): through truck routes and restricted streets.

Writes data/raw/northeast/*.json (raw downloads + layer info) and data/ne-restrictions.geojson,
one line per road piece with short keys:
  s source (ma, ct, ctpk, bal, osm-NH and other osm-<state>), k kind (no, time, local, route), n road name, w where (town, from/to),
  d what the rule says.
A thin download keeps the pieces saved last time for that source.
"""
import json
import re
import os
import urllib.parse
import urllib.request

MA_ROADS = 'https://services1.arcgis.com/hGdibHYSPO59RG1h/ArcGIS/rest/services/MassDOTRoads_gdb/FeatureServer/0'
# CTDOT OSTA moved its layers to ArcGIS Online (Dec 2026). Use is allowed with credit to CTDOT OSTA
# (email from CTDOT OSTA, Dec 15, 2026; docs/permissions). The old portal (now login only) is the fallback.
CT_OSTA = ('https://services1.arcgis.com/FCaUeJ5SOVtImake/arcgis/rest/services/'
           'CTDOT_Office_of_the_State_Traffic_Administration_OSTA/FeatureServer')
CT_OLD = 'https://gisportal.dot.ct.gov/server/rest/services/OpenData/CTDOT_Office_of_the_State_Traffic_Administration_OSTA/FeatureServer'
CT_SERVICES = [CT_OSTA, CT_OLD, CT_OLD.replace('/FeatureServer', '/MapServer')]
TIME_OF_DAY = re.compile(r'\d{1,2}(:\d\d)?\s*(AM|PM)', re.I)
BALTIMORE = 'https://mdgeodata.md.gov/imap/rest/services/Transportation/MD_FreightNetwork/MapServer/0'
OUT = 'data/ne-restrictions.geojson'
# OpenStreetMap ways tagged hgv=no/destination/delivery, cut from Geofabrik files by the data job
OSM_STATES = {'new-hampshire': 'NH', 'vermont': 'VT', 'maine': 'ME', 'delaware': 'DE', 'rhode-island': 'RI',
              'connecticut': 'CT',   # town bans OpenStreetMap has; CTDOT OSTA's own layers are used too (ct, ctpk)
              'virginia': 'VA',      # town bans; VDOT's own routes and restrictions are in data/va-truck
              'west-virginia': 'WV', 'north-carolina': 'NC',
              'south-carolina': 'SC',
              'ohio': 'OH', 'pennsylvania': 'PA',
              'kentucky': 'KY',      # KYTC truck network and weight classes are in data/ky-truck; this adds town bans
              'michigan': 'MI',      # MDOT publishes only seasonal (spring) weight maps; Detroit/Grand Rapids no GIS
              'georgia': 'GA',       # GDOT's GIS terms forbid altering the data; Atlanta/Savannah have no truck GIS
              'tennessee': 'TN',     # TDOT has no truck route layer; Memphis's layer has no license (asked); TDOT clearances in data/tn-clearances
              'florida': 'FL',       # town bans; FDOT lane rules and Tampa routes are in data/fl-truck
              'alabama': 'AL',       # ALDOT publishes no truck route or restriction data
              'california': 'CA',    # town bans; Caltrans truck network and SF limits are in data/ca-truck
              'indiana': 'IN',       # town bans; INDOT has no truck restriction layer; Indianapolis weight limits are in data/in-truck
              'alaska': 'AK',        # town bans; DOT&PF has no truck restriction or truck route layer
              'puerto-rico': 'PR',   # town bans; ACT publishes no truck route or restriction layer
              'arkansas': 'AR',      # town bans; ARDOT weight limits, posted bridges and signs are in data/ar-truck
              'missouri': 'MO',      # town bans; MoDOT posted bridges, clearances and commercial zones are in data/mo-truck
              'iowa': 'IA',          # town bans; Iowa DOT truck routes, bridges, clearances and signs are in data/ia-truck
              'minnesota': 'MN',     # town bans; MnDOT, Minneapolis and St. Paul data are in data/mn-truck
              'idaho': 'ID',         # town bans; ITD data are in data/id-truck
              'arizona': 'AZ',       # town bans; ADOT data are in data/az-truck
              'wyoming': 'WY',       # Yellowstone; WYDOT data are in data/wy-truck
              'nevada': 'NV',        # NDOT data are in data/nv-truck
              'oregon': 'OR',        # ODOT, county and Portland data are in data/or-truck
              'nebraska': 'NE',      # town bans; NDOT data are in data/neb-truck
              'colorado': 'CO',      # town bans; CDOT data are in data/co-truck
              'kansas': 'KS',      # town bans; KDOT and Topeka data are in data/ks-truck
              'oklahoma': 'OK',      # town bans; ODOT and Enid data are in data/ok-truck
              'new-mexico': 'NM',      # town bans; NMDOT signs and Santa Fe data are in data/nm-truck
              'texas': 'TX',         # town bans; TxDOT and city truck routes are in data/tx-truck
              'wisconsin': 'WI',     # town bans; WisDOT and Madison data are in data/wi-truck
              'utah': 'UT',          # town bans; UDOT and Salt Lake City data are in data/ut-truck
              'washington': 'WA',    # town bans; WSDOT and Seattle data are in data/wa-truck
              'mississippi': 'MS', 'louisiana': 'LA',   # town bans; MDOT's 57,650 lb highway list is a PDF map only
              'new-york': 'NY'}      # NY: posted limits only (its no-truck streets come from NYC data and the parkways)
# OpenStreetMap streets go into 1-degree map squares (data/osm-truck/X_Y.json, plus index.json listing the
# squares), so the phone loads only what's on screen. Rows: [kind, name, coords, state, rule].
# CTPK = the Merritt and Wilbur Cross Parkways. Massachusetts, Baltimore and WV511 stay in ne-restrictions.
SQUARED = set(OSM_STATES.values()) | {'CTPK'}
SQ_DIR = 'data/osm-truck'
SQ_CELL = 1   # degrees; must match OSM_SQ_CELL in index.html
# WV511 "Commercial Restrictions" notice (WVDOH): truck length bans on whole stretches of state routes.
# Shapes come from the West Virginia OpenStreetMap file; boxes keep each to the stretch the notice names.
WV_BANS = [
    {'ref': 'WV 61', 'box': (-81.40, 37.975, -81.10, 38.20), 'name': 'WV 61',
     'where': 'Oak Hill (Fayette MP 8.18) to Montgomery (Kanawha MP 0.11)',
     'rule': 'No through trucks over 55 feet total length.'},
    {'ref': 'WV 74', 'box': (-81.30, 39.02, -80.85, 39.33), 'name': 'WV 74',
     'where': 'Ritchie County, MP 0.6 to MP 23.65',
     'rule': 'No trucks over 50 feet total length.'},
]
CT_PARKWAY_NAMES = {'Merritt Parkway', 'Wilbur Cross Parkway'}
OSM_FILE = '/tmp/ne-osm-%s.geojsonseq'
# Posted limits mapped from signs (weight, axle, length, width, hazmat, time-of-day bans), same state files
LIMITS_FILE = '/tmp/limits-%s.geojsonseq'
ROAD_TYPES = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary', 'unclassified', 'residential', 'road',
              'living_street', 'motorway_link', 'trunk_link', 'primary_link', 'secondary_link', 'tertiary_link'}
RAW = 'data/raw/northeast'
MA_NOT_A_BAN = {'1', '12'}   # 1 open to all vehicles, 12 a hazardous-cargo truck route (not an exclusion)
MIN_PIECES = {'ma': 200, 'ct': 50, 'ctpk': 10, 'bal': 200,
              'osm-NH': 5, 'osm-VT': 5, 'osm-ME': 5, 'osm-DE': 5, 'osm-RI': 5, 'osm-CT': 5, 'osm-CTPK': 20, 'osm-VA': 5, 'osm-WV': 5, 'osm-NC': 5, 'osm-SC': 5,
              'osm-OH': 5, 'osm-PA': 5, 'osm-KY': 5, 'osm-MI': 5, 'osm-GA': 5, 'osm-TN': 5, 'osm-FL': 5, 'osm-AL': 5, 'osm-CA': 5, 'osm-IN': 5, 'osm-AK': 1, 'osm-PR': 1, 'osm-MS': 5, 'osm-LA': 5, 'osm-AR': 5, 'osm-MO': 5, 'osm-IA': 5, 'osm-MN': 5, 'osm-WA': 5, 'osm-ID': 2, 'osm-UT': 2, 'osm-WI': 5, 'osm-AZ': 2, 'osm-TX': 5, 'osm-KS': 5, 'osm-CO': 5, 'osm-NE': 5, 'osm-OK': 2, 'osm-NM': 2, 'osm-NY': 5, 'wv511': 5}


def get(url, params, tries=3):
    import time
    request = urllib.request.Request(url + '?' + urllib.parse.urlencode(params),
                                     headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return json.load(response)
        except Exception as err:
            if attempt == tries - 1:
                raise
            print('    %s; trying again in a minute' % err)
            time.sleep(60)


def download(name, layer, where, fields='*'):
    """All features of a layer matching where, paged; saves layer info and data to data/raw/northeast/.
    If the server fails, the last saved download is used instead."""
    try:
        return fresh_download(name, layer, where, fields)
    except Exception as err:
        try:
            with open('%s/%s-layer.json' % (RAW, name)) as f:
                info = json.load(f)
            with open('%s/%s.geojson' % (RAW, name)) as f:
                features = json.load(f)['features']
        except (OSError, ValueError, KeyError):
            raise err
        print('%s: download failed (%s); using the last saved copy (%d features)' % (name, err, len(features)))
        return info, features


def fresh_download(name, layer, where, fields):
    info = get(layer, {'f': 'json'})
    if 'error' in info:
        raise RuntimeError('server said %s' % json.dumps(info['error'])[:300])
    page_size = min(int(info.get('maxRecordCount') or 1000), 2000)
    features = []
    for page in range(500):
        data = get(layer + '/query', {'where': where, 'outFields': fields, 'outSR': '4326',
                                      'geometryPrecision': '5', 'resultOffset': page * page_size,
                                      'resultRecordCount': page_size, 'f': 'geojson'})
        if 'error' in data:
            raise RuntimeError('query said %s' % json.dumps(data['error'])[:300])
        got = data.get('features', [])
        features += [x for x in got if x.get('geometry')]
        if not got or (len(got) < page_size and not data.get('exceededTransferLimit')
                       and not (data.get('properties') or {}).get('exceededTransferLimit')):
            break
    with open('%s/%s.geojson' % (RAW, name), 'w') as f:
        json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))
    with open('%s/%s-layer.json' % (RAW, name), 'w') as f:
        json.dump(info, f, indent=1)
    print('%s: %d features' % (name, len(features)))
    if features:
        print('  fields:', sorted(features[0]['properties']))
        print('  sample:', json.dumps(features[0]['properties'])[:600])
    return info, features


def domain(info, field):
    for f in info.get('fields', []):
        if f['name'].upper() == field.upper() and f.get('domain') and f['domain'].get('codedValues'):
            return {str(c['code']): c['name'] for c in f['domain']['codedValues']}
    return {}


def field_type(info, field):
    for f in info.get('fields', []):
        if f['name'].upper() == field.upper():
            return f['type']
    return ''


def lines(geom):
    if not geom:
        return []
    if geom['type'] == 'LineString':
        return [geom['coordinates']]
    if geom['type'] == 'MultiLineString':
        return geom['coordinates']
    return []


def nice(text):
    import re
    text = ' '.join(str(text or '').split())
    if text.isupper():
        text = text.title()
        text = re.sub(r'(\d)(St|Nd|Rd|Th)\b', lambda m: m.group(1) + m.group(2).lower(), text)
    return text


def pick(props, *names):
    for name in names:
        for key, value in props.items():
            if key.lower() == name.lower() and value not in (None, '', ' '):
                return value
    return ''


def massachusetts():
    try:
        info = get(MA_ROADS, {'f': 'json'})
    except Exception:
        info = {}
    numeric = field_type(info, 'T_EXC_TYPE') != 'esriFieldTypeString'   # a number field (unknown counts as one)
    where = 'T_EXC_TYPE > 1' if numeric else "T_EXC_TYPE IS NOT NULL AND T_EXC_TYPE NOT IN ('0','1')"
    fields = 'STREET_NAME,STREETNAME,FM_ST_NAME,TO_ST_NAME,CITY,MGIS_TOWN,T_EXC_TYPE,T_EXC_TIME,TRUCK_RTE,JURISDICTN'
    info, features = download('ma-roads', MA_ROADS, where, fields)
    types, times = domain(info, 'T_EXC_TYPE'), domain(info, 'T_EXC_TIME')
    print('  exclusion types:', json.dumps(types))
    print('  exclusion times:', json.dumps(times))
    counts = {}
    out = []
    for feat in features:
        p = feat['properties']
        code, time = str(p.get('T_EXC_TYPE')), str(p.get('T_EXC_TIME') or '')
        counts[code] = counts.get(code, 0) + 1
        if code in MA_NOT_A_BAN:
            continue
        rule = types.get(code, 'Trucks excluded (type %s)' % code)
        when = times.get(time, '') if time not in ('', '0', 'None') else ''
        if when.lower() in ('none',) or when.lower().startswith('24 hours'):
            when = ''
        if when:
            rule += ', ' + when
        town = nice(pick(p, 'MGIS_TOWN', 'CITY'))
        span = ''
        if pick(p, 'FM_ST_NAME') and pick(p, 'TO_ST_NAME'):
            span = 'from %s to %s' % (nice(p['FM_ST_NAME']), nice(p['TO_ST_NAME']))
        for coords in lines(feat['geometry']):
            out.append({'s': 'ma', 'k': 'time' if when or code == '13' else 'no',
                        'n': nice(pick(p, 'STREET_NAME', 'STREETNAME')), 'w': ', '.join(x for x in (town, span) if x),
                        'd': rule, 'c': coords})
    print('  pieces by exclusion type:', json.dumps(counts))
    return out


def ct_layer(words):
    """The OSTA layer whose name has these words (layer numbers have moved before)."""
    for service in CT_SERVICES:
        try:
            listing = get(service, {'f': 'json'})
        except Exception as err:
            print('  %s: %s' % (service, err))
            continue
        layers = listing.get('layers') or []
        print('  %s layers: %s' % (service.rsplit('/', 1)[-1], [(x['id'], x['name']) for x in layers]))
        for layer in layers:
            if all(w in layer['name'].lower() for w in words):
                return '%s/%s' % (service, layer['id'])
    raise RuntimeError('no CT layer named %s' % words)


def connecticut():
    out = []
    info, features = download('ct-no-thru', ct_layer(['thru']), '1=1')
    for feat in features:
        p = feat['properties']
        name = nice(pick(p, 'RoadName', 'StreetName', 'Street', 'Road', 'Name', 'RouteName', 'LocalName'))
        town = nice(pick(p, 'Town', 'TownName', 'Municipality', 'City'))
        span = ''
        frm = pick(p, 'FromLocation', 'FromStreet', 'From', 'FromRoad', 'Limits_From')
        to = pick(p, 'ToLocation', 'ToStreet', 'To', 'ToRoad', 'Limits_To')
        if frm and to:
            span = 'from %s to %s' % (nice(frm), nice(to))
        rule = 'No thru trucks (CGS 14-298). Local deliveries allowed.'
        extra = pick(p, 'Restriction', 'Regulation', 'Comments', 'Description')
        if extra:
            text = ' '.join(str(extra).split())
            if text.isupper():   # "THROUGH TRUCK PROHIBITION FROM 9 PM-6 AM" -> "Through truck prohibition from 9 PM-6 AM"
                text = re.sub(r'\b(am|pm)\b', lambda m: m.group(1).upper(), text[0] + text[1:].lower())
            rule += ' ' + text + ('' if text.endswith('.') else '.')
        if p.get('OSTANumber'):
            rule += ' OSTA approval ' + str(p['OSTANumber']).strip() + '.'
        kind = 'time' if extra and TIME_OF_DAY.search(str(extra)) else 'no'
        for coords in lines(feat['geometry']):
            out.append({'s': 'ct', 'k': kind, 'n': name, 'w': ', '.join(x for x in (town, span) if x),
                        'd': rule, 'c': coords})
    info, features = download('ct-parkways', ct_layer(['parkway']), '1=1')
    for feat in features:
        p = feat['properties']
        limits = []
        for key, label, unit in (('VehicleHeightRestriction', 'height', 'ft'), ('VehicleLengthRestriction', 'length', 'ft'),
                                 ('VehicleWidthRestriction', 'width', 'ft'),
                                 ('GrossVehicleWeightRestriction', 'weight', 'lbs')):
            if p.get(key) not in (None, '', ' '):
                limits.append('%s %s %s' % (label, p[key], unit))
        rule = 'Parkway: no commercial vehicles.'
        if limits:
            rule += ' Limits: ' + ', '.join(limits) + '.'
        if p.get('ParkwayRegulation'):
            rule += ' (' + nice(p['ParkwayRegulation']) + ')'
        for coords in lines(feat['geometry']):
            out.append({'s': 'ctpk', 'k': 'no', 'n': nice(p.get('ParkwayName')) or 'Parkway', 'w': '',
                        'd': rule, 'c': coords})
    return out


BAL_KIND = {'Rstrct-Lcl': ('local', 'Restricted route: local trucks only'),
            '7am to 7pm': ('time', 'Restricted route: no trucks 7 AM to 7 PM'),
            'Local': ('route', 'Local truck route'),
            'Thru': ('route', 'Through truck route'), 'Thru Ex': ('route', 'Through truck route (expressway)'),
            'Thru Ramp': ('route', 'Through truck route (ramp)')}


def baltimore():
    out = []
    info, features = download('baltimore', BALTIMORE, '1=1', 'FULLNAME,ROADNAME,BLOCKTEXT,CLASS_MAP')
    counts = {}
    for feat in features:
        p = feat['properties']
        cls = p.get('CLASS_MAP') or ''
        counts[cls] = counts.get(cls, 0) + 1
        if cls not in BAL_KIND:
            continue
        kind, rule = BAL_KIND[cls]
        for coords in lines(feat['geometry']):
            out.append({'s': 'bal', 'k': kind, 'n': nice(pick(p, 'FULLNAME', 'ROADNAME')),
                        'w': nice(p.get('BLOCKTEXT')), 'd': rule, 'c': coords})
    print('  Baltimore classes:', json.dumps(counts))
    return out


def num_unit(v):
    m = re.match(r'^\s*([\d.]+)\s*([a-zA-Z\'"]*)', str(v))
    return (float(m.group(1)), m.group(2).lower()) if m else (None, '')


def weight_text(v):
    n, unit = num_unit(v)
    if n is None:
        return str(v)
    if unit in ('st',):
        return '%g tons' % n
    if unit in ('lbs', 'lb'):
        return '{:,.0f} lb'.format(n)
    if unit in ('kg',):
        return '{:,.0f} lb'.format(n * 2.20462)
    return '%g t (about %g tons)' % (n, round(n * 1.10231, 1))   # OpenStreetMap's default unit is metric tonnes


def size_text(v):
    s = str(v).strip()
    if "'" in s or 'ft' in s:
        return s.replace('ft', "'").replace(' ', '')
    n, unit = num_unit(s)
    if n is None:
        return s
    feet = n * 3.28084
    return "%d'%d\"" % (int(feet), round((feet - int(feet)) * 12)) if round((feet - int(feet)) * 12) < 12 else "%d'" % (int(feet) + 1)


def limit_rule(p):
    """Plain-words text for the posted limits on one road piece; '' if none."""
    parts = []
    w = p.get('maxweight:hgv') or p.get('maxweight')
    if w and w not in ('none', 'default'):
        parts.append('Weight limit %s.' % weight_text(w))
    if p.get('maxaxleload'):
        parts.append('Axle limit %s.' % weight_text(p['maxaxleload']))
    ln = p.get('maxlength:hgv') or p.get('maxlength')
    if ln and ln not in ('none', 'default'):
        parts.append('Length limit %s.' % size_text(ln))
    if p.get('maxwidth') and p['maxwidth'] not in ('none', 'default'):
        parts.append('Width limit %s.' % size_text(p['maxwidth']))
    if p.get('hazmat') == 'no':
        parts.append('No hazardous materials.')
    return ' '.join(parts)


DAYS = {'Mo': 'Mon', 'Tu': 'Tue', 'We': 'Wed', 'Th': 'Thu', 'Fr': 'Fri', 'Sa': 'Sat', 'Su': 'Sun', 'PH': 'holidays'}


def when_text(w):
    """OpenStreetMap opening-hours style to plain words: 'Mo-Fr 07:00-19:00' -> 'Mon-Fri 7 AM-7 PM'."""
    def clock(m):
        h, mi = int(m.group(1)), m.group(2)
        ampm = 'AM' if h % 24 < 12 else 'PM'
        h12 = h % 12 or 12
        return '%d%s %s' % (h12, '' if mi == '00' else ':' + mi, ampm)
    w = re.sub(r'\b(Mo|Tu|We|Th|Fr|Sa|Su|PH)\b', lambda m: DAYS[m.group(1)], w)
    w = re.sub(r'\b(\d{1,2}):(\d{2})\b', clock, w)
    return w.replace('-', '\u2013')


def osm_limits(state, code, out, counts):
    """Posted limits (not already a no-truck street): kind 'time' for hour bans, 'limit' for the rest."""
    path = LIMITS_FILE % state
    if not os.path.exists(path):
        return
    with open(path) as f:
        for line in f:
            line = line.strip().lstrip('\x1e')
            if not line:
                continue
            feat = json.loads(line)
            p = feat.get('properties') or {}
            if p.get('highway') not in ROAD_TYPES or p.get('hgv') in ('no', 'destination', 'delivery'):
                continue   # no-truck streets come from the main file, with their limits added there
            rule = limit_rule(p)
            cond = p.get('hgv:conditional', '')
            if cond.startswith('no') and '@' in cond:
                when = cond.split('@', 1)[1].strip().strip('()')
                kind = 'time'
                rule = ('No trucks %s (signed).' % when_text(when) + (' ' + rule if rule else '')).strip()
            elif rule:
                kind = 'limit'
            else:
                continue
            counts[kind] = counts.get(kind, 0) + 1
            out.append({'s': 'osm-' + code, 'k': kind, 'n': p.get('name') or p.get('ref') or '',
                        'w': code, 'd': rule, 'c': feat['geometry']['coordinates']})


def osm_states():
    out = []
    for state, code in OSM_STATES.items():
        path = OSM_FILE % state
        counts = {}
        osm_limits(state, code, out, counts)
        if not os.path.exists(path):
            print('  %s: no OpenStreetMap no-truck file; posted limits: %s' % (code, json.dumps(counts)))
            continue
        with open(path) as f:
            for line in f:
                line = line.strip().lstrip('\x1e')
                if not line:
                    continue
                feat = json.loads(line)
                p = feat.get('properties') or {}
                if p.get('highway') not in ROAD_TYPES:
                    continue
                if code == 'WV':
                    refs = (p.get('ref') or '').split(';')
                    c0 = feat['geometry']['coordinates']
                    mid = c0[len(c0) // 2]
                    for ban in WV_BANS:
                        x0, y0, x1, y1 = ban['box']
                        if ban['ref'] in refs and x0 <= mid[0] <= x1 and y0 <= mid[1] <= y1:
                            counts[ban['ref']] = counts.get(ban['ref'], 0) + 1
                            out.append({'s': 'wv511', 'k': 'no', 'n': ban['name'], 'w': ban['where'],
                                        'd': ban['rule'], 'c': c0})
                if code == 'CT' and p.get('name') in CT_PARKWAY_NAMES and p.get('highway') in ('motorway', 'trunk'):
                    counts['parkway'] = counts.get('parkway', 0) + 1
                    out.append({'s': 'osm-CTPK', 'k': 'no', 'n': p['name'], 'w': 'CT',
                                'd': 'Connecticut parkway: no trucks or commercial vehicles. Low, narrow bridges.',
                                'c': feat['geometry']['coordinates']})
                    continue
                hgv = p.get('hgv')
                if hgv not in ('no', 'destination', 'delivery'):
                    continue
                kind = 'no' if hgv == 'no' else 'local'
                counts[hgv] = counts.get(hgv, 0) + 1
                rule = 'No trucks (signed).' if kind == 'no' else 'Trucks only for local delivery (signed).'
                extra = limit_rule(p)
                if extra:
                    rule += ' ' + extra
                out.append({'s': 'osm-' + code, 'k': kind, 'n': p.get('name') or p.get('ref') or '',
                            'w': code, 'd': rule, 'c': feat['geometry']['coordinates']})
        print('  %s OpenStreetMap truck-tagged roads: %s' % (code, json.dumps(counts)))
    return out


def old_pieces():
    try:
        with open(OUT) as f:
            return json.load(f)['features']
    except (OSError, ValueError, KeyError):
        return []


def old_squared():
    """Rows saved last time in the map squares, by state."""
    rows = {}
    if os.path.isdir(SQ_DIR):
        for name in sorted(os.listdir(SQ_DIR)):
            if name.endswith('.json') and name != 'index.json':
                with open(os.path.join(SQ_DIR, name)) as f:
                    for r in json.load(f):
                        rows.setdefault(r[3], []).append(r)
    return rows


def write_squares(rows_by_state):
    """One file per 1-degree square, by the middle point of each road piece."""
    import math
    cells = {}
    for rows in rows_by_state.values():
        for r in rows:
            mid = r[2][len(r[2]) // 2]
            key = '%d_%d' % (math.floor(mid[0] / SQ_CELL), math.floor(mid[1] / SQ_CELL))
            cells.setdefault(key, []).append(r)
    os.makedirs(SQ_DIR, exist_ok=True)
    for name in os.listdir(SQ_DIR):
        if name.endswith('.json') and name != 'index.json' and name[:-5] not in cells:
            os.remove(os.path.join(SQ_DIR, name))
    total = 0
    for key, rows in sorted(cells.items()):
        with open('%s/%s.json' % (SQ_DIR, key), 'w') as f:
            f.write('[\n' + ',\n'.join(json.dumps(r, separators=(',', ':')) for r in rows) + '\n]\n')
        total += os.path.getsize('%s/%s.json' % (SQ_DIR, key))
    with open('%s/index.json' % SQ_DIR, 'w') as f:
        json.dump(sorted(cells), f)
    print('wrote %s: %d squares, %.1f MB' % (SQ_DIR, len(cells), total / 1e6))


def main():
    os.makedirs(RAW, exist_ok=True)
    old = old_pieces()
    old_sq = old_squared()
    squared = {}
    pieces = []
    official_ctpk = False
    for name, job in (('Massachusetts', massachusetts), ('Connecticut', connecticut), ('Baltimore', baltimore),
                      ('OpenStreetMap', osm_states)):
        try:
            got = job()
        except Exception as err:
            print('%s failed: %s' % (name, err))
            got = []
        by_source = {}
        for x in got:
            by_source.setdefault(x['s'], []).append(x)
        if name == 'Connecticut':
            official_ctpk = len(by_source.get('ctpk', [])) >= MIN_PIECES['ctpk']
        sources = {'Massachusetts': ['ma'], 'Connecticut': ['ct', 'ctpk'], 'Baltimore': ['bal'],
                   'OpenStreetMap': ['osm-' + c for c in OSM_STATES.values()] + ['osm-CTPK', 'wv511']}[name]
        for s in sources:
            new = by_source.get(s, [])
            # CTDOT's own parkway layer replaces the OpenStreetMap parkway shapes when it downloads
            if s == 'osm-CTPK' and official_ctpk:
                squared['CTPK'] = []
                print('  osm-CTPK: left out (CTDOT parkway layer used instead)')
                continue
            code = s[4:] if s.startswith('osm-') else ''
            if code in SQUARED:
                if len(new) >= MIN_PIECES[s]:
                    squared[code] = [[x['k'], x['n'], [[round(c[0], 5), round(c[1], 5)] for c in x['c']], code, x['d']]
                                     for x in new if len(x['c']) >= 2]
                    print('  %s: %d pieces (map squares)' % (s, len(new)))
                else:
                    squared[code] = old_sq.get(code) or [
                        [x['properties'].get('k', 'no'), x['properties'].get('n', ''), x['geometry']['coordinates'],
                         code, x['properties'].get('d', '')]
                        for x in old if x['properties'].get('s') == s]
                    print('  %s: only %d new pieces, keeping %d from last time (map squares)'
                          % (s, len(new), len(squared[code])))
                continue
            if len(new) >= MIN_PIECES[s]:
                pieces += [{'type': 'Feature', 'properties': {k: v for k, v in x.items() if k != 'c' and v},
                            'geometry': {'type': 'LineString',
                                         'coordinates': [[round(c[0], 5), round(c[1], 5)] for c in x['c']]}}
                           for x in new if len(x['c']) >= 2]
                print('  %s: %d pieces' % (s, len(new)))
            else:
                kept = [x for x in old if x['properties'].get('s') == s]
                pieces += kept
                print('  %s: only %d new pieces, keeping %d from last time' % (s, len(new), len(kept)))
    if any(squared.values()):
        write_squares(squared)
    if not pieces:
        print('nothing to write')
        return
    with open(OUT, 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n' +
                ',\n'.join(json.dumps(x, separators=(',', ':')) for x in pieces) + '\n]}\n')
    print('wrote %s: %d pieces' % (OUT, len(pieces)))


if __name__ == '__main__':
    main()
