"""Texas: load limited roads, posted bridges, low clearances, city truck routes, truck lane rules, rest areas and weigh stations.

Writes data/tx-truck.geojson         k load = road with a low weight limit (g gross, a axle, t tandem, pounds), k bridge = posted bridge (g, a, t in tons; c 1 = closed),
                                     k route = city truck route (c = city), k lane = no trucks in the left lane,
                                     k low = under 14 ft on TxDOT's list, no exact height found
       data/tx-clearances.geojson    heights under 14 ft
       data/official-stops/TX-rest.geojson and TX-weigh.geojson

TxDOT publishes heights only as ranges (vertical clearance layer). HEIGHTS, typed by hand in December 2026, gives the exact number for
each bridge on its "less than 14 feet" list: the sign as OpenStreetMap's volunteers mapped it (sign), or as the atlas's owner read it in
Street View (read), or else FHWA's bridge inventory (fed).
WEIGH was placed on the lots in USGS aerial photos. Load limits: TxDOT's 2019 roadway inventory, the last one that lists them.
Run offline: python scripts/fetch_texas.py FOLDER (with the LAYERS as .geojson files in it).
"""
import collections
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

ORG = 'https://services.arcgis.com/KTcxiTD9dsQw4r7Z/arcgis/rest/services/'
NCT = 'https://geospatial.nctcog.org/map/rest/services/Transportation/DFWMaps_Freight/MapServer/'
DAL = 'https://services2.arcgis.com/rwnOSbfKSwyTBcwN/arcgis/rest/services/'
# file name offline: address, where, fields
LAYERS = {
    'clear': (ORG + 'TxDOT_Vertical_Clearances/FeatureServer/0', "STATUS LIKE '%less than 14%'", '*'),
    'loads19': (ORG + 'TxDOT_Roadway_Inventory_2019/FeatureServer/0', 'LOAD_GROSS>0 OR LOAD_AXLE>0 OR LOAD_TAND>0',
                'OBJECTID,HWY,FRM_DFO,TO_DFO,RDBD_ID,LOAD_GROSS,LOAD_AXLE,LOAD_TAND'),
    'TXDOT__0': (ORG + 'TXDOT_BRIDGES_LRBM/FeatureServer/0', '1=1',
                 'OBJECTID,ID01_BRDG_NBR,FACLTY_CARRD_BY_STRUC,FEAT_CROSSED,L11_BRDG_LOCN,TXDOT_CNTY_DESC,PS01_LD_POST_STAT_CURR_CD,POST_SUMR,PS02_POST_STAT_CHNG_DT'),
    'LRBM_0': ('https://maps.dot.state.tx.us/arcgis/rest/services/LRBM/MapServer/0', '1=1', 'OBJECTID,BRKEY,LD_RSTRCN,RSTRCN_CD'),   # the older list, to compare
    'rest': (ORG + 'TxDOT_Safety_Rest_Areas/FeatureServer/0', '1=1', '*'),
    'park': (ORG + 'Truck_Parking_Inventory/FeatureServer/0', "OWNERSHIP='PUBLIC'", '*'),
    'nct_7': (NCT + '7', '1=1', '*'),
    'dfwlane': (NCT + '5', '1=1', '*'),
    'TruckRoutesStreets_1': (DAL + 'TruckRoutesStreets/FeatureServer/1', '1=1', '*'),
    'TruckRoutesFrwys_0': (DAL + 'TruckRoutesFrwys/FeatureServer/0', '1=1', '*'),
    'odessa_172': ('https://services6.arcgis.com/96XBo0KviQ3nV6zg/arcgis/rest/services/Truck_Routes_(public_view)/FeatureServer/172', '1=1', '*'),
    'laporteH_0': ('https://services3.arcgis.com/K8W2oZWmBOVHwjhP/arcgis/rest/services/HIGH_FREQUENCY_TRUCK_ROUTE_Web_AppBuilder_Single_Services/FeatureServer/0', '1=1', '*'),
    'pasadena_0': ('https://services7.arcgis.com/Ah2brHjl6hrJODma/arcgis/rest/services/a_Truck_Route/FeatureServer/0', 'TRUCK_ROUT=1', '*'),
    'longviewB_31': ('https://cloud.longviewtexas.gov/arcgis/rest/services/WebMaps/WebMapServices/MapServer/31', 'TRUCK_ROUTE=1', 'OBJECTID,FULLNAME,TRUCK_ROUTE'),
}

# TxDOT's bridge number(s): road, what's above, inches (0 = no exact height found), sign|read|fed, extra words
TURN = 'U-turn lane at '
HEIGHTS = [
    ('120800002708092', 'the street', 'US 90A at the Brazos River, Richmond', 155, 'fed', ''),
    ('021120008004292 021120008004293', 'Old Granbury Rd, Hood County', 'US 377', 0, '', ''),
    ('021840160102008', 'East El Camino Real, Parker County', 'FM 2580 at the Brazos River', 146, 'fed', ''),
    ('022200000813122', 'Wilbarger St, Fort Worth', 'I-820', 163, 'sign', ''),
    ('022200017206067', 'Carey St, Fort Worth', 'US 287', 166, 'sign', ''),
    ('120200018806037 120200018806036', 'Old SH 36 (CR 217), near Freeport', 'SH 36', 147, 'sign', ''),
    ('110030019908024', 'Kurth Dr (Business 69), Lufkin', 'the railroad', 164, 'sign', "The other direction's sign: 14' 0\"."),
    ('111140011707055', 'SH 7 (Goliad Ave), Crockett', 'the railroad', 164, 'sign', ''),
    ('190190001013077', 'US 67 (7th St), Texarkana', 'the railroad', 160, 'sign', ''),
    ('140280002903029 140280002903030', 'CR 135, near Luling', 'US 90', 149, 'sign', ''),
    ('140160095402006', 'Lindeman Ln, Blanco', 'RM 165', 135, 'sign', ''),
    ('150150052104075', TURN + 'Callaghan Rd, San Antonio', 'I-410', 163, 'sign', "Callaghan Rd's own sign: 13' 11\"."),
    ('150460021502012', 'Landa St, New Braunfels', 'the railroad', 140, 'sign', ''),
    ('011170000913166 011170000913165', 'FM 1570, near Greenville', 'I-30', 166, 'fed', ''),
    ('011170000913159 011170000913160', 'FM 1565, near Greenville', 'I-30', 161, 'sign', ''),
    ('091610039802015', 'Patton Rd at Hog Creek, McLennan County', 'SH 317', 120, 'fed', ''),
    ('061950044109063', 'the service road, Reeves County', 'I-10', 157, 'fed', ''),
    ('070530014013291', 'the oilfield road, Crockett County', 'I-10', 0, '', ''),
    ('240720000104066', 'Corona Ave, El Paso', 'US 62', 159, 'sign', ''),
    ('072260007709044 072260007709133', 'Veterans Memorial Dr, San Angelo', 'Business 67', 159, 'fed', ''),
    ('240220002011042', 'US 67 and US 90, Alpine', 'the railroad', 163, 'read', ''),
    ('150150007212042', 'W Poplar St, San Antonio', 'I-10', 0, '', ''),
    ('170260095501002', 'FM 166, near Caldwell', 'the railroad', 0, '', ''),
    ('172390033808091', 'FM 390, near Burton', 'the railroad', 0, '', ''),
    ('231410027301012', 'the park road, Lampasas', 'US 183 at Sulphur Creek', 87, 'fed', ''),
    ('222330029901039 222330029901049', 'Ogden St and Converse St, Del Rio', 'Spur 297', 0, '', ''),
    ('201240002813086', 'Magnolia Ave, Beaumont', 'I-10', 0, '', ''),
    ('162050007405038 162050007405039', 'I-37 frontage road', 'SH 234', 166, 'fed', ''),
    ('162050010104040', TURN + 'Wildcat Dr, Portland', 'US 181', 162, 'sign', ''),
    ('201760021404005', 'SH 63, Sabine River bridge', '', 147, 'sign', 'Louisiana line. Steel over the road.\nBridge weight limit since May 2026: 3 tons on an axle, 4 on a tandem. Not for big trucks.'),
    ('221360201202001', 'FM 1572, Spofford', 'the railroad', 160, 'sign', ''),
    ('222400001806092', TURN + 'Jefferson St, Laredo', 'I-35', 169, 'sign', ''),
    ('222400001806094', TURN + 'Park St, Laredo', 'I-35', 162, 'sign', ''),
    ('170260071301015', 'FM 60, Burleson County', 'the railroad', 159, 'sign', ''),
    ('161780061701085', TURN + 'Ayers St, Corpus Christi', 'the freeway', 164, 'sign', ''),
    ('150150052106172', 'Sinclair Rd, San Antonio', 'I-410', 166, 'sign', ''),
    ('150150052105122 150150052105123', 'FM 2790 (Somerset Rd), San Antonio', 'I-410', 166, 'sign', ''),
    ('142460001516047', 'E Bagdad Ave, Round Rock', 'I-35', 0, '', ''),
    ('150150002502113', 'the frontage road, Bexar County', 'the highway bridge', 0, '', ''),
    ('150150001709121', TURN + 'Theo Ave and Malone Ave, San Antonio', 'I-35', 0, '', ''),
    ('041910016809069 041910016809027', TURN + 'Parker St, Amarillo', 'I-27', 0, '', ''),
    ('180570000911203', 'Hunnicut Rd, Dallas', 'I-30', 166, 'fed', ''),
    ('191030191902005', 'FM 1997, near Marshall', 'the railroad', 128, 'read', ''),
    ('010920004502008', 'SH 56, Whitesboro', 'the railroad', 0, '', 'No height sign seen in Street View, December 2026.'),
    ('051520013108008 051520013108009', 'Park Road 18, Lubbock', 'the highway bridge', 0, '', ''),
    ('191550006205035', 'Clay St, Jefferson', 'US 59', 150, 'fed', ''),
    ('191550022301007', 'SH 49, Jefferson', 'the railroad', 163, 'sign', ''),
    ('102010059201001', 'SH 323, Overton', 'the railroad', 165, 'read', ''),
    ('021120333501001', 'W Wedgefield Rd, Hood County', 'FM 3210', 116, 'fed', ''),
    ('180570237402093', 'Elam Rd, Dallas', 'I-635', 166, 'fed', ''),
    ('180570009201327', TURN + 'US 175, Dallas', 'the highway', 0, '', ''),
    ('041880016810071', TURN + '15th Ave, Amarillo', 'US 60 and US 87', 165, 'sign', ''),
    ('081680000507063', 'CR 280 (Iatan Rd), Mitchell County', 'I-20', 158, 'sign', ''),
    ('022200009405033', 'the Spur 341 ramp', 'SH 183', 166, 'fed', ''),
    ('230420005405066', 'Neches St (SH 206), Coleman', 'the railroad', 158, 'sign', ''),
    ('081770000602099 081770000602100', 'CR 104 (Cemetery Rd), Roscoe', 'I-20', 154, 'sign', ''),
    ('090140001514340', 'the road at Nolan Creek, Belton', 'I-35', 146, 'sign', "FHWA's list says 13' 8\"."),
    ('022200106801136', 'Old University Dr, Fort Worth', 'the Chisholm Trail Pkwy ramp', 150, 'sign', ''),
    ('061950044105136', 'the service road at Toyah Creek', 'I-10 westbound', 111, 'fed', ''),
    ('061950044105137', 'the service road at Toyah Creek', 'I-10 eastbound', 127, 'fed', ''),
    ('082210003306074 082210003306075', TURN + 'S 7th St, Abilene', 'US 83', 155, 'sign', ''),
    ('072260007708062', 'Ben Ficklin Rd, San Angelo', 'Loop 306', 165, 'sign', ''),
    ('081770000615009', 'Walnut St, Sweetwater', 'Business 20', 0, '', ''),
    ('061950044109131', 'CR 327, Reeves County', 'I-10', 142, 'fed', ''),
    ('071340014201094', 'the frontage road, Kimble County', 'I-10', 155, 'fed', ''),
    ('082210000618243', 'S Pine St, Abilene', 'Business 20 and the railroad', 154, 'sign', "One side's sign: 13' 3\"."),
    ('022200017201039', 'S Main St, Fort Worth', 'the railroad', 155, 'sign', ''),
    ('241160000219041', 'Business 10 (El Paso St), Sierra Blanca', 'the railroad', 161, 'sign', ''),
    ('090180178701001', 'FM 56, Bosque County', 'the railroad', 163, 'sign', ''),
    ('232060028904043', 'SH 16 (High St), San Saba', 'the railroad', 162, 'sign', ''),
    ('142270313601011', 'Enfield Rd, Austin', 'Loop 1 (MoPac)', 161, 'sign', ''),
    ('121020050003068', 'the I-45 ramp, Houston', 'the Jefferson St exit', 166, 'fed', ''),
    ('121020017706134 121020017706081 121020017706230', 'Hamblen Rd and the U-turn lanes, Kingwood', 'I-69', 155, 'sign', ''),
    ('142270011312065', 'W Cesar Chavez St, Austin', 'Lamar Blvd', 158, 'sign', ''),
    ('121020050003210', 'the ramp by Allen Pkwy, Houston', 'I-45', 167, 'sign', ''),
    ('140110011404067', 'Central Ave, Elgin', 'US 290', 0, '', ''),
    ('121020027114148', TURN + 'N Durham Dr, Houston', 'I-610', 160, 'sign', ''),
    ('130900002905016', 'US 90, near Harwood', 'the railroad', 163, 'sign', ''),
    ('121020050003087', 'Victoria Dr (by Airline Dr), Houston', 'I-45', 158, 'sign', ''),
    ('121020027114385', TURN + 'Hardy St, Houston', 'I-610', 161, 'sign', ''),
    ('130450002604037', 'US 90, near Weimar', 'the railroad', 167, 'sign', ''),
    ('130450026608023', 'Business 71 (Fannin St), Columbus', 'the railroad', 164, 'sign', ''),
    ('180570009201053 180570009201324', TURN + 'Pine St, Dallas', 'US 175', 0, '', ''),
    ('121020050003115', TURN + 'Link Rd, Houston', 'I-45', 164, 'sign', ''),
    ('121020027116152 121020027116478', 'Greenwillow Dr, Houston', 'I-610', 167, 'sign', ''),
    ('121020002713244', 'the Hillcroft transit center drive, Houston', 'I-69', 119, 'sign', ''),
]
# On TxDOT's list, but the mapped signs there say 14' 4" or more: rebuilt or raised since, so left off
RAISED = {'121020325602223', '010920004702076', '091610016201121', '091610001501376', '090140001504145', '022200001416180', '121020325601403',
          '121020002713181', '121020027107600', '180570009403042', '180610019602134', '180430013504055'}

WEIGH = [   # placed on the scale house or lot in USGS aerial photos
    (-95.04263, 33.15897, 'Mount Pleasant weigh station', 'I-30 westbound, mile 158'),
    (-95.05004, 33.15831, 'Mount Pleasant weigh station', 'I-30 eastbound, mile 158'),
    (-95.49130, 30.52400, 'New Waverly weigh station', 'I-45 northbound, mile 101'),
    (-95.99055, 31.27866, 'Centerville weigh station', 'I-45 southbound, mile 165'),
    (-102.55419, 31.75501, 'Penwell weigh station', 'I-20 eastbound, mile 104'),
    (-100.24201, 34.43915, 'Childress weigh station', 'US 287, northwest of Childress'),
    (-98.95337, 29.09274, 'Devine weigh station', 'I-35 southbound, mile 119'),
    (-98.95332, 29.09192, 'Devine weigh station', 'I-35 northbound, mile 119'),
    (-98.14730, 27.18374, 'Falfurrias weigh station', 'US 281 southbound'),
    (-98.14655, 27.18270, 'Falfurrias weigh station', 'US 281 northbound'),
    (-94.15100, 33.18642, 'Queen City weigh station', 'US 59 northbound'),
    (-97.29538, 28.28188, 'Refugio weigh station', 'US 77 northbound'),
    (-97.80963, 27.28980, 'Riviera weigh station', 'US 77 northbound'),
    (-98.19176, 28.54662, 'Three Rivers weigh station', 'I-37 northbound, mile 74'),
    (-98.19556, 28.55782, 'Three Rivers weigh station', 'I-37 southbound, mile 75'),
]
CITY = {'Ft. Worth': 'Fort Worth', 'Ft Worth': 'Fort Worth', 'White Setttlement': 'White Settlement', 'Grand Prarie': 'Grand Prairie', 'Grabd Prairie': 'Grand Prairie',
        'Hurts': 'Hurst', 'Lakeworth': 'Lake Worth', 'Mansfiled': 'Mansfield', 'Gransbury': 'Granbury', 'Desoto': 'DeSoto'}


def get(name):
    url, where, fields = LAYERS[name]
    if len(sys.argv) > 1:
        return json.load(open('%s/%s.geojson' % (sys.argv[1], name)))['features']
    out = []
    while True:
        q = url + '/query?' + urllib.parse.urlencode({'where': where, 'outFields': fields, 'outSR': 4326, 'f': 'geojson', 'geometryPrecision': 5,
                                                      'resultOffset': len(out), 'resultRecordCount': 1000})
        for turn in range(4):
            try:
                page = json.load(urllib.request.urlopen(urllib.request.Request(q, headers={'User-Agent': 'Digital Trucker Atlas'}), timeout=180))
                if 'features' not in page:
                    raise RuntimeError(str(page)[:200])
                break
            except Exception:
                if turn == 3:
                    raise
                time.sleep(10)
        got = page['features']
        out += got
        if not got or not ((page.get('properties') or {}).get('exceededTransferLimit') or page.get('exceededTransferLimit') or len(got) == 1000):
            return out


def paths(f):
    g = f.get('geometry')
    if not g or not g.get('coordinates'):
        return []
    lines = [g['coordinates']] if g['type'] == 'LineString' else g['coordinates']
    return [[[round(x, 5) for x in p[:2]] for p in c] for c in lines if len(c) > 1]


def meters(a, b):
    return math.hypot((a[0] - b[0]) * 111320 * math.cos(math.radians(a[1])), (a[1] - b[1]) * 110540)


def simple(line, off):
    """Leave out points that move the line less than off meters."""
    if len(line) < 3:
        return line
    keep, todo = {0, len(line) - 1}, [(0, len(line) - 1)]
    kx = 111320 * math.cos(math.radians(line[0][1]))
    while todo:
        a, b = todo.pop()
        ax, ay, bx, by = line[a][0] * kx, line[a][1] * 110540, line[b][0] * kx, line[b][1] * 110540
        dx, dy, far, at = bx - ax, by - ay, off, None
        size = dx * dx + dy * dy
        for i in range(a + 1, b):
            px, py = line[i][0] * kx, line[i][1] * 110540
            t = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / size)) if size else 0
            d = math.hypot(px - ax - t * dx, py - ay - t * dy)
            if d > far:
                far, at = d, i
        if at:
            keep.add(at)
            todo += [(a, at), (at, b)]
    return [line[i] for i in sorted(keep)]


def join(lines, gap):
    """Chain lines that follow each other."""
    out = []
    for c in lines:
        if out and meters(out[-1][-1], c[0]) < gap:
            out[-1] = out[-1] + c[1:]
        else:
            out.append(list(c))
    return out


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def tidy(words):
    words = re.sub(r'\s+', ' ', words or '').strip(' .')
    words = re.sub(r'\bC/L\b', 'county line', re.sub(r'\bS/L\b', 'state line', words))
    words = re.sub(r"[A-Za-z0-9'-]+", lambda m: w if re.search(r'\d', (w := m[0])) or w in ('US', 'FM', 'SH', 'IH', 'CR', 'RM', 'BU', 'WB', 'EB', 'NB', 'SB', 'NE', 'NW', 'SE', 'SW', 'N', 'S', 'E', 'W') or not w.isupper() else w.capitalize(), words)
    return re.sub(r'\bIH[ -]?(\d)', r'I-\1', words)


def road(name):
    if name in ('SHOSR', 'LS0000'):
        return 'SH OSR (Old San Antonio Rd)' if name == 'SHOSR' else 'State loop'
    m = re.match(r'([A-Z]{2})0*(\d+)([A-Z]?)', name or '')
    if not m:
        return tidy(name)
    kind = {'IH': 'I-', 'SL': 'Loop ', 'SS': 'Spur ', 'BU': 'Business US ', 'BF': 'Business FM ', 'BS': 'Business SH ', 'BI': 'Business I-', 'FS': 'FM Spur ', 'LS': 'Loop ', 'PR': 'Park Road '}
    return kind.get(m[1], m[1] + ' ') + m[2] + (m[3] if m[1] not in ('IH',) else '')


def loads():
    groups = collections.defaultdict(list)
    for f in get('loads19'):
        p = f['properties']
        # The inventory spreads limits of ramps, boat ramps and frontage roads (TxDOT's load zone list says so) over the freeway itself
        if p['HWY'][:2] == 'CR' or p['LOAD_AXLE'] == 4000 or p['HWY'] in ('SH0288', 'US0059', 'SL0375') or (p['HWY'][:2] == 'IH' and p['RDBD_ID'] not in ('AG', 'XG')):
            continue
        side = p['RDBD_ID'] if p['RDBD_ID'] in ('AG', 'XG') else ''      # frontage roads apart
        groups[(p['HWY'], side, p['LOAD_GROSS'] or 0, p['LOAD_AXLE'] or 0, p['LOAD_TAND'] or 0)].append((p['RDBD_ID'], p['FRM_DFO'], paths(f)))
    out = []
    for (name, side, gross, axle, tandem), parts in sorted(groups.items()):
        lines = [c for x in sorted(parts, key=lambda x: x[:2]) for c in x[2]]
        lines = [simple(c, 14) for c in join(lines, 30)]
        lines = [c for c in lines if sum(meters(a, b) for a, b in zip(c, c[1:])) > 60]
        if lines:
            label = road(name)
            if label.startswith('I-') or side:
                label += ' frontage road'
            out.append(feature('MultiLineString', lines, {'k': 'load', 'n': label, 'g': gross, 'a': axle, 't': tandem}))
    return out


def bridges():
    out = []
    try:
        other = {f['properties']['BRKEY'].strip(): f['properties'] for f in get('LRBM_0')}
    except Exception as e:      # an old server: the map can do without it
        print('   older bridge list not available:', e)
        other = {}
    for f in get('TXDOT__0'):
        p, g = f['properties'], f.get('geometry')
        if not g or not g.get('coordinates'):
            continue
        text = p.get('POST_SUMR') or ''
        tons = {k: float(m[1]) for k, m in ((k, re.search(w + r': *([\d.]+)T', text)) for k, w in (('g', 'Gross'), ('a', 'Single Axle'), ('t', 'Tandem Axle'))) if m}
        if len(tons) == 3 and tons['a'] > tons['g']:      # typed in the wrong order
            tons = dict(zip('atg', sorted(tons.values())))
        # Texas signs can give two whole truck limits (TxDOT, Understanding Bridge Weight Restrictions): single vehicle, and a higher one
        # for combinations. This list keeps the lower, the older one often the higher: show both. 34, 10 and 17 tons are the ordinary legal
        # weights (69,000 lb single vehicle, 80,000 lb combination): l = 1
        old, clash = other.get(p['ID01_BRDG_NBR'].strip()), 0
        if old and tons.get('g') and (old['RSTRCN_CD'] or ' ')[0] in '39' and re.fullmatch(r'\d+', old['LD_RSTRCN'] or ''):
            pounds = int(old['LD_RSTRCN']) * 1000
            clash = pounds if abs(pounds - tons['g'] * 2000) > 2500 else 0
        changed = time.strftime('%B %Y', time.gmtime(p['PS02_POST_STAT_CHNG_DT'] / 1000)) if (p.get('PS02_POST_STAT_CHNG_DT') or 0) > 1.76e12 else ''   # since October 2025
        closed = p.get('PS01_LD_POST_STAT_CURR_CD') == 'C'
        # 40, 10 and 17 tons are the ordinary legal weights: only lower limits matter
        if not closed and not (0 < tons.get('g', 99) < 40 or 0 < tons.get('a', 99) < 10 or 0 < tons.get('t', 99) < 17):
            continue
        where = re.sub(r'\b(Mi|Of|From|And|To)\b', lambda m: m[0].lower(), tidy(p.get('L11_BRDG_LOCN')))
        out.append(feature('Point', [round(x, 5) for x in g['coordinates'][:2]],
                           dict({k: (int(v) if v == int(v) else v) for k, v in tons.items() if not closed}, k='bridge', n=tidy(p.get('FACLTY_CARRD_BY_STRUC')), o=tidy(p.get('FEAT_CROSSED')),
                                w=where, y=(p.get('TXDOT_CNTY_DESC') or '').title(), c=1 if closed else 0, b=0 if closed else clash, s=changed, l=1 if not closed and tons.get('g') == 34 and tons.get('a', 0) >= 10 and tons.get('t', 0) >= 17 else 0)))
    return out


def routes():
    groups = collections.OrderedDict()

    def add(city, street, f, more=''):
        groups.setdefault((city, street, more), []).extend(paths(f))
    for f in get('nct_7'):
        p = f['properties']
        city = re.sub(r'\s+', ' ', p['City'] or '').strip()
        city = CITY.get(city, city)
        if city != 'Dallas':
            add(city, tidy(p['Street']), f, 'Commercial vehicle route' if (p['Route_Type'] or '').startswith('Comm') else '')
    for name in ('TruckRoutesStreets_1', 'TruckRoutesFrwys_0'):
        for f in get(name):
            add('Dallas', tidy(f['properties']['STREET']), f)
    for f in get('odessa_172'):
        add('Odessa', tidy(f['properties']['FULLNAME'].replace('I H ', 'IH ')), f, 'Through truck route')
    for f in get('laporteH_0'):
        add('La Porte', 'High frequency truck route', f)
    for f in get('pasadena_0'):
        if f['properties']['TRUCK_ROUT'] == 1:
            add('Pasadena', 'Truck route', f)
    for f in get('longviewB_31'):
        add('Longview', tidy(f['properties']['FULLNAME']), f)
    return [feature('MultiLineString', [simple(c, 5) for c in lines], {'k': 'route', 'n': street, 'c': city, 'd': more})
            for (city, street, more), lines in groups.items() if lines]


def lanes():
    return [feature('MultiLineString', [simple(c, 8) for c in paths(f)], {'k': 'lane', 'n': tidy(f['properties']['Facility']).replace('TX ', 'SH ')})
            for f in get('dfwlane') if f['properties']['RestrStatus'] == 'Existing' and paths(f)]


def heights():
    at = collections.defaultdict(list)
    for f in get('clear'):
        if 'less than 14' in f['properties']['STATUS']:
            at[f['properties']['BRKEY'].strip()].append([round(x, 5) for x in f['geometry']['coordinates'][:2]])
    low, unknown, known = [], [], set(RAISED)
    for keys, on, over, inches, source, words in HEIGHTS:
        known.update(keys.split())
        spot = next((at[k][0] for k in keys.split() if k in at), None)
        if not spot:
            print('   gone from the list of low bridges: %s' % on)
        elif inches:
            low.append(feature('Point', spot, {'id': keys.split()[0], 'inches': inches, 'road': on, 'over': over, 'sign': {'sign': 1, 'read': 2}.get(source, 0), 'd': words}))
        else:
            unknown.append(feature('Point', spot, {'k': 'low', 'n': on[0].upper() + on[1:] + ', under ' + over, 'd': words}))
    new = sorted(set(at) - known)
    for k in new:
        unknown.append(feature('Point', at[k][0], {'k': 'low', 'n': 'Low bridge'}))
    print('   low clearances: %d with a height, %d without, %d new on the list %s' % (len(low), len(unknown), len(new), new[:10]))
    return low, unknown


WAYS = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}


def side(a, b, p):
    """Above 0: p is right of the line from a to b."""
    kx = math.cos(math.radians(a[1]))
    return (b[1] - a[1]) * (p[0] - a[0]) * kx - (b[0] - a[0]) * kx * (p[1] - a[1])


def lots_for(rests, lots):
    """TxDOT's points sit where the entrance ramp starts, up to half a mile before the parking. Match each rest area to its lot."""
    match = {}
    spot = lambda f: f['geometry']['coordinates'][:2]
    pairs = [(i, k) for i in range(len(rests)) for k in range(i) if meters(spot(rests[i]), spot(rests[k])) < 3000 and rests[i]['way'] and rests[k]['way'] and rests[i]['way'] != rests[k]['way']]
    done = set()
    for i, k in pairs:
        a, b = rests[i], rests[k]
        near = [n for n, q in enumerate(lots) if min(meters(spot(a), spot(q)), meters(spot(b), spot(q))) < 1000]
        if len(near) == 2:          # a's lot is the one on the right hand side going a's way
            here, there = spot(a), spot(b)
            ahead = {'EB': there[0] - here[0], 'WB': here[0] - there[0], 'NB': there[1] - here[1], 'SB': here[1] - there[1]}[a['way']]
            if ahead < 0:
                here, there = there, here
            right = max(near, key=lambda n: side(here, there, spot(lots[n])))
            match[i], match[k] = right, next(n for n in near if n != right)
            done |= {i, k}
    for i, a in enumerate(rests):
        if i in done:
            continue
        free = sorted((meters(spot(a), spot(q)), n) for n, q in enumerate(lots) if n not in match.values())
        if free and free[0][0] < 1000:
            match[i] = free[0][1]
    return match


def rest():
    lots = [f for f in get('park') if f['properties']['OWNERSHIP'] == 'PUBLIC' and f.get('geometry')]
    rests = [f for f in get('rest') if f.get('geometry') and not re.search(r'Capitol|Judge Roy Bean', f['properties']['Rest_Area_Name'])]   # an office downtown; a second dot for Langtry
    for f in rests:
        m = re.search(r'(NB|SB|EB|WB)$', (f['properties']['RTE_NM'] or '').strip())
        f['way'] = m[1] if m and 'both directions' not in (f['properties']['Location'] or '') else ''
    match = lots_for(rests, lots)
    out = []
    for i, f in enumerate(rests):
        p, spot, spaces = f['properties'], [round(x, 5) for x in f['geometry']['coordinates'][:2]], 0
        if i in match:
            q = lots[match[i]]
            spot, spaces = [round(x, 5) for x in q['geometry']['coordinates'][:2]], q['properties']['Parking_Inventory']
        name = p['Rest_Area_Name'].strip()
        d = re.sub(r'\s*(NB|SB|EB|WB)$', '', (p['RTE_NM'] or '').strip()).replace('IH', 'I')
        d = d if d.startswith('I-') else d.replace('-', ' ')
        way = WAYS.get(f['way'], '')
        if 'Van Zandt' in name:
            d = 'I-20'              # TxDOT's list says I-10 for one side
        if 'Denison' in name:
            d, way = 'US 69 and US 75', 'southbound'    # from the aerial photo: on the southbound side, just over the Red River
        d += ' ' + way if way else ', both directions' if 'both directions' in (p['Location'] or '') else ''
        mile = (p.get('Mile_Post') or '').strip().rstrip('ABC')
        if mile and 'Denison' not in name:
            d += ', mile ' + mile
        kind = ' Travel Information Center' if 'Information' in (p['Rest_Area_Description'] or '') else ' Rest Area'
        name = re.sub(r' (North|South|East|West)bound( - IH 35)?$', '', name)
        if re.search(r'Information|Rest Area|Center', name):
            kind = ''
        out.append(feature('Point', spot, {'k': 'rest', 'n': name + kind, 'd': d, 'p': spaces, 'src': 'TxDOT'}))
    left = [q for n, q in enumerate(lots) if n not in match.values()]
    for q in left:
        spot, p = [round(x, 5) for x in q['geometry']['coordinates'][:2]], q['properties']
        if p['Parking_Inventory'] and not any(meters(spot, f['geometry']['coordinates']) < 500 for f in out):
            out.append(feature('Point', spot, {'k': 'parking', 'n': 'Truck parking near ' + (p['CITY_NM'] or p['CNTY_NM'] + ' County'), 'd': p['CNTY_NM'] + ' County', 'p': p['Parking_Inventory'], 'src': 'TxDOT truck parking list'}))
    print('   rest areas: %d, %d on their parking lot; %d other public lots' % (len(rests), len(match), len(left)))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    parts = {'loads': loads(), 'bridges': bridges(), 'routes': routes(), 'lanes': lanes()}
    low, unknown = heights()
    stops = rest()
    for what, least in (('loads', 900), ('bridges', 1000), ('routes', 400), ('lanes', 10)):
        if len(parts[what]) < least:
            raise RuntimeError('only %d %s; keeping the old files' % (len(parts[what]), what))
    if len(low) < 40 or len(stops) < 70:
        raise RuntimeError('only %d low clearances and %d rest areas; keeping the old files' % (len(low), len(stops)))
    write('data/tx-truck.geojson', parts['loads'] + parts['routes'] + parts['lanes'] + parts['bridges'] + unknown)
    write('data/tx-clearances.geojson', low)
    write('data/official-stops/TX-rest.geojson', stops)
    write('data/official-stops/TX-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'USGS aerial photos'}) for x, y, n, d in WEIGH])
    print('Texas: ' + ', '.join('%d %s' % (len(v), k) for k, v in parts.items()) + ', %d low clearances, %d without a number' % (len(low), len(unknown)))


if __name__ == '__main__':
    main()
