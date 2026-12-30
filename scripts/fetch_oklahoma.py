"""Oklahoma: posted and closed bridges, low clearances, Enid truck routes, rest areas, turnpike plazas and weigh stations.

Writes data/ok-truck.geojson         k bridge = posted bridge (a straight truck, b tractor-trailer, d doubles, tons; c 1 = closed), k route = Enid truck route
       data/ok-clearances.geojson    posted or measured heights of 14 ft 0 in or less
       data/official-stops/OK-rest.geojson and OK-weigh.geojson

ODOT's bridge layers carry the height on the sign (EXISTING_P), the measured height (MIN_MEASUR), both as feet and inches run together
(1307 = 13 ft 7 in), and the weight sign (POSTED_WEI): six digits, tons for H (straight truck), HS (tractor-trailer) and 3-3 (doubles).
STATUS_FLA I = in service. ON_UNDER 1 = the record's road is on the bridge, 2 = the bridge is over the road.
SIGNS, typed in December 2026: the height sign as OpenStreetMap's volunteers mapped it at the same bridge, inches and street name. The
lower of the two signs is shown, unless READ has the sign itself. LIMITS: ODOT's list for permit loads, December 18, 2026.
Run offline: python scripts/fetch_oklahoma.py FOLDER (with the LAYERS as .geojson files in it).
"""
import collections
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request

ORG = 'https://services6.arcgis.com/RBtoEUQ2lmN0K3GY/arcgis/rest/services/'
FIELDS = 'NBI_NO,ON_UNDER,FACILITY_C,FEATURE_IN,LOCATION,COUNTY,EXISTING_P,MIN_MEASUR,VERT_CL_IN,POSTED_WEI,STATUS_FLA,BRIDGE_OPE,ROADWAY_NA'
LAYERS = {
    'OnSystem_Bridges_0': (ORG + 'OnSystem_Bridges/FeatureServer/0', "STATUS_FLA='I'", FIELDS),
    'OffSystem_Bridges_0': (ORG + 'OffSystem_Bridges/FeatureServer/0', "STATUS_FLA='I'", FIELDS),
    'Bridges_Turnpike_0': (ORG + 'Bridges_Turnpike/FeatureServer/0', "STATUS_FLA='I'", FIELDS),
    'RestAreaParking_0': (ORG + 'RestAreaParking/FeatureServer/0', '1=1', '*'),
    'enid_0': ('https://services6.arcgis.com/LIvKKeLD11lMmJuJ/arcgis/rest/services/Truck_Routes/FeatureServer/0', '1=1', '*'),
}
BRIDGES = ('OnSystem_Bridges_0', 'OffSystem_Bridges_0', 'Bridges_Turnpike_0')

SIGNS = {
    '2087': (167, 'West Sunset Drive'),
    '1842': (162, 'OK 164'),
    '1478': (160, 'US 75 Alternate'),
    '4422': (165, 'US 77;OK 11'),
    '5463': (165, 'Northeast 23rd Street'),
    '6447': (167, 'East Broadway Avenue'),
    '7301': (164, 'OK 66'),
    '9432': (155, 'Southeast 3rd Avenue'),
    '9818': (164, 'OK 10'),
    '13023': (152, 'Graham Road'),
    '14100': (157, 'Stafford Road'),
    '14103': (165, 'East Waterloo Road'),
    '14104': (165, 'East Waterloo Road'),
    '14369': (161, 'West 44th Street'),
    '14370': (161, 'West 44th Street'),
    '15314': (160, 'CR N2710'),
    '15315': (160, 'CR N2710'),
    '15065': (162, 'West 32nd Avenue'),
    '15066': (162, 'West 32nd Avenue'),
    '15067': (161, 'CR N2585'),
    '15068': (161, 'CR N2585'),
    '15069': (160, 'Tumbleweed Road'),
    '15070': (160, 'Tumbleweed Road'),
    '16466': (152, 'Locust Avenue'),
    '16467': (152, 'Locust Avenue'),
    '16473': (166, 'Pruitt Road'),
    '16474': (166, 'Pruitt Road'),
    '16475': (159, 'Lou King Road'),
    '16007': (160, 'Central Road'),
    '16008': (160, 'Central Road'),
    '16025': (161, 'Southwest Bishop Road'),
    '16026': (161, 'Southwest Bishop Road'),
    '16961': (163, 'North 73rd Avenue East'),
    '16962': (162, 'North 89th Avenue East'),
    '16963': (162, 'North 89th Avenue East'),
    '16623': (158, 'East 31st Street South'),
    '16636': (159, 'East 31st Street South'),
    '16553': (164, 'South Yale Avenue East'),
    '16563': (166, 'Okmulgee Expressway'),
    '18529': (165, 'Northwest 32nd Street'),
    '18530': (165, 'Northwest 32nd Street'),
    '18254': (166, 'West 46th Street South'),
    '18255': (166, 'West 46th Street South'),
    '18022': (158, 'North Main Street'),
    '18032': (164, 'North Elgin Avenue East'),
    '18034': (154, 'CR N4320'),
    '18035': (154, 'CR N4320'),
    '18037': (161, 'Muskogee County N4350 Road'),
    '18038': (161, 'Muskogee County N4350 Road'),
    '18139': (139, ''),
    '22411': (139, ''),
    '24931': (163, ''),
    '25523': (169, 'South Irvington Avenue East'),
    '27538': (166, 'East 4th Place South'),
    '27970': (167, 'East Broadway Avenue'),
    '27971': (167, 'East Broadway Avenue'),
    '650': (161, 'West Reno Avenue'),
    '1363': (0, 'Alabama Street'),
    '946': (147, 'East Watts Street'),
    '1753': (160, 'East 1st Street'),
    '2950': (156, 'South Owasso Avenue East'),
    '2781': (154, 'Foreman Road'),
    '2534': (150, 'East Elm Street'),
    '3391': (165, 'Southwest 7th Street'),
    '3392': (161, 'Southwest 15th Street'),
    '3019': (156, 'North Peoria Avenue East'),
    '4536': (166, 'Northeast 3rd Street'),
    '5451': (162, 'South May Avenue'),
    '7298': (178, 'North May Avenue'),
    '7302': (168, 'Sam Noble Parkway'),
    '9453': (136, 'East Maine Street'),
    '9394': (156, 'East Main Street'),
    '9354': (163, 'East Sheridan Avenue'),
    '9356': (143, 'Northeast 6th Street'),
    '9357': (166, 'Northeast 5th Street'),
    '9358': (156, 'Northeast 2nd Street'),
    '10068': (166, 'North Mingo Road East'),
    '12420': (144, 'West Benedict Street'),
    '19203': (110, 'Conifer Road'),
    '23747': (0, 'East Elm Avenue'),
    '23668': (162, 'CR E1060'),
    '23335': (156, 'Northeast 2nd Street'),
    '24008': (148, 'North Anderson Road'),
    '24768': (150, 'East Jenkins Street'),
    '24770': (148, 'East Cavanaugh Street'),
    '26683': (158, 'South Bell Street'),
    '27424': (160, 'East Market Street'),
    # on ODOT's list with no sign height, or measured higher: only the mapped sign is under 14 ft 1 in
    '14101': (167, 'Haggard Road'), '15735': (168, 'County road N3620'), '15312': (167, 'South McCloud Road'), '18024': (162, 'North Martin Luther King Jr Boulevard'),
    '15077': (166, 'Moore Avenue'), '4989': (167, ''), '16479': (168, 'Renick Road'), '15732': (166, 'County road N3800'), '15728': (154, 'County road N3760'), '6448': (163, 'West Cherokee Avenue'),
    '16030': (166, 'Old US Highway 64'), '17464': (166, 'South Custer Street'), '14372': (166, 'Corn Road'), '11080': (163, ''), '18036': (168, 'South 193rd West Avenue'),
    '16001': (168, 'Tiger Mountain Road'), '17199': (164, 'Liberty Road'), '17223': (160, ''), '4948': (166, ''), '16965': (168, 'Northwest 5th Street'), '18791': (167, 'North Choctaw Road'),
    '4447': (165, 'East Main Street'), '13529': (167, ''),
}
# The sign as the atlas's owner read it in Street View, December 2026: this one wins. Inches, year of the picture if he gave it
READ = {'9432': (157, ''), '1478': (162, '2025'), '2534': (150, ''), '6448': (163, '2024'), '11080': (164, '')}
# Heights ODOT gives permit loads that the bridge list doesn't have, or has higher: inches, spot, road, over, words
LIMITS = [
    (167, -96.88443, 35.71871, 'Turner Turnpike (I-44) eastbound, Chandler', 'SH 18', "ODOT's list for permit loads, since January 2026.\nThe rest of the turnpike: 14' 0\"."),
    (161, -96.00189, 36.15109, 'I-244, Tulsa', '2nd St', "ODOT's list for permit loads, since February 2026."),
]
WORDS = {
    '10068': (162, "ODOT's list for permit loads says 13' 6\". The sign was 13' 10\"."),
    '6447': (0, "ODOT tells permit loads: nothing over 13' 6\" here."),
    '9818': (0, ''),
}
SKIP = {'22093',    # the river channel under US 64, no road
        '12373',    # Sooner Rd over a creek: no steel over the road in the record
        '29135'}    # a railroad under the bridge
COUNTIES = ['Adair', 'Alfalfa', 'Atoka', 'Beaver', 'Beckham', 'Blaine', 'Bryan', 'Caddo', 'Canadian', 'Carter', 'Cherokee', 'Choctaw', 'Cimarron', 'Cleveland',
            'Coal', 'Comanche', 'Cotton', 'Craig', 'Creek', 'Custer', 'Delaware', 'Dewey', 'Ellis', 'Garfield', 'Garvin', 'Grady', 'Grant', 'Greer', 'Harmon',
            'Harper', 'Haskell', 'Hughes', 'Jackson', 'Jefferson', 'Johnston', 'Kay', 'Kingfisher', 'Kiowa', 'Latimer', 'Le Flore', 'Lincoln', 'Logan', 'Love',
            'McClain', 'McCurtain', 'McIntosh', 'Major', 'Marshall', 'Mayes', 'Murray', 'Muskogee', 'Noble', 'Nowata', 'Okfuskee', 'Oklahoma', 'Okmulgee',
            'Osage', 'Ottawa', 'Pawnee', 'Payne', 'Pittsburg', 'Pontotoc', 'Pottawatomie', 'Pushmataha', 'Roger Mills', 'Rogers', 'Seminole', 'Sequoyah',
            'Stephens', 'Texas', 'Tillman', 'Tulsa', 'Wagoner', 'Washington', 'Washita', 'Woods', 'Woodward']

WEIGH = [   # ODOT's ports of entry and weigh stations "in operation", on the scale house or lot in USGS aerial photos
    (-97.87648, 35.50062, 'El Reno weigh station', 'I-40 eastbound, near mile 130'),
    (-97.87348, 35.50146, 'El Reno weigh station', 'I-40 westbound, near mile 130'),
    (-97.15748, 34.47738, 'Davis weigh station', 'I-35 southbound'),
    (-97.15560, 34.47552, 'Davis weigh station', 'I-35 northbound'),
    (-102.4960, 36.72820, 'Boise City weigh station', 'US 412 and US 287, both directions'),
    (-97.34537, 36.71810, 'Tonkawa weigh station', 'I-35 northbound, mile 218'),
    (-95.51008, 33.91633, 'Hugo weigh station', 'US 271 northbound'),
    (-95.51194, 33.91638, 'Hugo weigh station', 'US 271 southbound'),
    (-94.47630, 35.43759, 'Sequoyah County port of entry', 'I-40 westbound, mile 329'),
    (-97.34683, 36.98376, 'Kay County port of entry', 'I-35 southbound, near Braman'),
    (-99.96928, 35.23016, 'Beckham County port of entry', 'I-40 eastbound, mile 1'),
    (-96.50993, 33.86601, 'Bryan County port of entry', 'US 69 and US 75 northbound, near Colbert'),
    (-97.13383, 33.90487, 'Love County port of entry', 'I-35 northbound, near Marietta'),
]
TOWN = {   # street, town
    '144': ('', 'Caney'), '9356': ('', 'Oklahoma City'), '12420': ('', 'Shawnee'), '26683': ('', 'Shawnee'), '1363': ('', 'Durant'), '9432': ('', 'Durant'),
    '17797': ('The street between Main St and A St', 'McAlester'), '946': ('', 'El Reno'), '24770': ('', 'El Reno'), '24768': ('', 'El Reno'), '2534': ('', 'El Reno'),
    '2781': ('', 'El Reno'), '2087': ('', 'El Reno'), '29852': ('', 'Ponca City'), '24008': ('', 'Oklahoma City'), '8278': ('', 'Muskogee'), '2950': ('', 'Tulsa'),
    '23335': ('', 'Oklahoma City'), '9358': ('', 'Oklahoma City'), '3019': ('', 'Tulsa'), '9394': ('', 'Oklahoma City'), '16623': ('', 'Tulsa'), '16636': ('', 'Tulsa'), '18022': ('', 'Tulsa'),
    '27424': ('', 'Enid'), '9453': ('', 'Enid'), '23747': ('', 'Enid'), '3392': ('', 'Oklahoma City'), '650': ('', 'Oklahoma City'), '10068': ('', 'Tulsa'), '16962': ('', 'Tulsa'),
    '16963': ('', 'Tulsa'), '5451': ('', 'Oklahoma City'), '9354': ('', 'Oklahoma City'), '16961': ('', 'Tulsa'), '16553': ('', 'Tulsa'), '18032': ('', 'Tulsa'),
    '18031': ('North Elgin Avenue East', 'Tulsa'), '18529': ('', 'Oklahoma City'), '18530': ('', 'Oklahoma City'), '3391': ('', 'Oklahoma City'), '4536': ('', 'Oklahoma City'),
    '9357': ('', 'Oklahoma City'), '16563': ('', 'Tulsa'), '18254': ('', 'Tulsa'), '18255': ('', 'Tulsa'), '25523': ('', 'Tulsa'), '25524': ('South Irvington Avenue East', 'Tulsa'),
    '27538': ('', 'Tulsa'), '7298': ('', 'Oklahoma City'), '27970': ('', 'Kingfisher'), '27971': ('', 'Kingfisher'), '6447': ('', 'Kingfisher'), '16822': ('B St and E St', 'Ardmore'),
    '7302': ('', 'Ardmore'), '5463': ('NE 23rd St (US 62)', 'Oklahoma City'), '16025': ('', 'Lawton'), '16026': ('', 'Lawton'), '9458': ('', 'Henryetta'), '6448': ('US 59 and US 64 (Cherokee Ave)', 'Sallisaw'), '16965': ('', 'Moore'), '18791': ('', 'Choctaw'), '15312': ('', 'McLoud'),
    '18024': ('', 'Tulsa'), '4447': ('', 'Oklahoma City'), '11080': ('US 270 and SH 9', ''), '4989': ('US 270 and SH 1', ''), '17223': ('County road 4438C', ''),
}
STOPS = [   # not in ODOT's 2019 parking layer: from FHWA's truck parking survey and OpenStreetMap, each lot seen in USGS aerial photos
    (-97.13412, 33.77144, 'rest', 'Love County Welcome Center', 'I-35 northbound, mile 4', 18, 1),
    (-99.82840, 35.22703, 'rest', 'Beckham County Welcome Center', 'I-40 eastbound, mile 10', 24, 1),
    (-94.71662, 35.43131, 'rest', 'Sequoyah County Welcome Center', 'I-40 westbound', 0, 1),
    (-94.68000, 35.40680, 'rest', 'Sequoyah County Rest Area', 'I-40 eastbound, mile 316', 0, 1),
    (-97.34394, 36.84990, 'rest', 'Kay County Rest Area', 'I-35 northbound, mile 225', 10, 0),
    (-97.34616, 36.84990, 'rest', 'Kay County Welcome Center', 'I-35 southbound, mile 225', 24, 1),
    (-94.84618, 36.87492, 'plaza', 'Miami Welcome Center', 'Will Rogers Turnpike (I-44) westbound', 15, 1),
    (-95.14774, 36.62409, 'plaza', 'Vinita Service Plaza (Will Rogers Archway)', 'Will Rogers Turnpike (I-44) westbound', 15, 1),
    (-95.14726, 36.62271, 'plaza', 'Vinita Service Plaza (Will Rogers Archway)', 'Will Rogers Turnpike (I-44) eastbound', 15, 1),
    (-96.68900, 35.75230, 'plaza', 'Stroud Service Plaza', 'Turner Turnpike (I-44) westbound, mile 179. New in late 2025', 159, 1),
    (-96.83418, 35.72687, 'plaza', 'Chandler Service Plaza', 'Turner Turnpike (I-44) eastbound', 0, 1),
    (-97.88932, 35.08204, 'plaza', 'Chickasha Service Plaza', 'H.E. Bailey Turnpike (I-44), both directions', 30, 1),
    (-98.40960, 34.37000, 'plaza', 'Walters Service Plaza (Elmer Graham Plaza)', 'H.E. Bailey Turnpike (I-44), both directions', 8, 1),
    (-95.42123, 35.85287, 'plaza', 'Muskogee Turnpike Service Plaza', 'Muskogee Turnpike, both directions', 0, 1),
    (-96.79638, 36.22481, 'plaza', 'Lone Chimney Service Plaza', 'Cimarron Turnpike (US 412), both directions', 0, 1),
    (-95.82548, 34.90700, 'plaza', 'McAlester Service Plaza', 'Indian Nation Turnpike, both directions', 0, 1),
]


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


def feature(kind, coordinates, props):
    return {'type': 'Feature', 'properties': {k: v for k, v in props.items() if v not in (None, '', 0)}, 'geometry': {'type': kind, 'coordinates': coordinates}}


def tidy(words):
    words = re.sub(r'\s+', ' ', words or '').strip(' .')
    words = re.sub(r'\bC/L\b', 'county line', re.sub(r'\bS/L\b', 'state line', words))
    words = re.sub(r'\bU\.? ?S\.? ?(?=\d)', 'US ', re.sub(r'/ ?S\.?H\.? ?(?=\d)', '/ SH ', re.sub(r'\bS\.?H\.? ?-?(?=\d)', 'SH ', words)))
    words = re.sub(r"[A-Za-z0-9'/]+", lambda m: w if re.search(r'\d', (w := m[0])) or w in ('US', 'SH', 'CR', 'WB', 'EB', 'NB', 'SB', 'NE', 'NW', 'SE', 'SW', 'N', 'S', 'E', 'W', 'MLK') or not w.isupper() else w.capitalize(), words)
    words = re.sub(r' [NS]B$', lambda m: {' NB': ' northbound', ' SB': ' southbound'}[m[0]], words) if words.startswith('US') else words
    words = re.sub(r'(\d)(ST|ND|RD|TH)\b', lambda m: m[1] + m[2].lower(), words.replace('Up R.R', 'UP railroad'))
    return re.sub(r'\bUS 69 Alt\b\.?', 'US 69A', words)


WAYS = {'NB': 'northbound', 'SB': 'southbound', 'EB': 'eastbound', 'WB': 'westbound'}
PIKES = [(r'^TURNER TP.*', 'Turner Turnpike'), (r'^IND\. NATION TP', 'Indian Nation Turnpike'), (r'^CIMARRON TP', 'Cimarron Turnpike')]


def road(words):
    """ODOT's words for a road, readable: 'S.H. 164 UNDER' -> 'SH 164', 'CO. RD. E0650 UNDER' -> 'County road E0650'."""
    w = re.sub(r'\s+', ' ', words or '').strip()
    m = re.search(r'\(([A-Z .0-9]+?)\)?(?: UND(?:ER)?)?$', w) if re.match(r'(FAU|E\d{4}|N\d{4})', w) else None
    if m and not re.fullmatch(r'\d+C', m[1]):
        w = m[1]
    w = re.sub(r"( UND(ER)?\b.*| O'?FLO?W?\b.*)$", '', w)
    w = {'U.S. 69BS(CITY OWN': 'US 69 Business', 'I-444 RA.S-W& 7ST': 'I-444 ramp to 7th St, Tulsa'}.get(w, w)
    for a, b in PIKES:
        w = re.sub(a, b, w)
    if re.fullmatch(r'I-40 BUS\.?', w):
        return 'I-40 Business'
    w = re.sub(r'^(CO\.? ?RD\.?|IRR)\s*', 'County road ', w).strip()
    w = re.sub(r'^((?:County road )?[NED]\d{4}) RD$', r'\1', w)
    if w == 'County road' or re.match(r'(FAU )?\d{4}C|FA[US] \d+|[NED]\d{4}', w):
        w = ('County road ' + w if re.match(r'[NED]\d{4}', w) else 'County road')
    return tidy(w)


def county(p):
    try:
        return COUNTIES[(int(p['COUNTY']) - 1) // 2]
    except (TypeError, ValueError, IndexError):
        return ''


def height(v):
    m = re.fullmatch(r"(\d{1,2})(\d\d)", str(v or '').strip())
    return int(m[1]) * 12 + int(m[2]) if m and 5 <= int(m[1]) <= 30 and int(m[2]) < 12 else 0


def service(names):
    seen = set()
    for name in names:
        for f in get(name):
            p, g = f['properties'], f.get('geometry')
            if p.get('STATUS_FLA') == 'I' and g and g.get('coordinates') and p['NBI_NO'] not in seen:
                seen.add(p['NBI_NO'])
                yield p, [round(x, 5) for x in g['coordinates'][:2]]


def place(p):
    words = tidy(p.get('LOCATION'))
    words = re.sub(r'\b(Mi|Of|From|And|To|Jct|At)\b', lambda m: m[0].lower(), words)
    return re.sub(r'\.?\bmi\b\.?(?=[ .]|$)', 'mi', words)


def heights(all_bridges):
    out = []
    for p, spot in all_bridges:
        key = str(p['NBI_NO']).strip()
        posted, least = height(p.get('EXISTING_P')), height(p.get('MIN_MEASUR'))
        sign, street = SIGNS.get(key, (0, ''))
        now = min([x for x in (posted, least, sign) if x], default=0)
        if not now or now > 168 or key in SKIP or p.get('BRIDGE_OPE') == 'K':
            continue
        limit, words = WORDS.get(key, (0, ''))
        read, year = READ.get(key, (0, ''))
        inches = read or min(x for x in (now, sign, limit) if x)
        bridge = p['FACILITY_C'].strip()
        crossed = p['FEATURE_IN'].strip()
        portal = p.get('ON_UNDER') == '1' and not re.search(r'UND|& RD|DEEP FORK CR &|R\.R', crossed)
        if portal:       # the steel over a truss bridge
            on, over = road(bridge if bridge[0] not in '0123456789' else p.get('ROADWAY_NA') or bridge), ''
            words = 'Bridge over ' + tidy(crossed) + '. The steel is over the road.'
        else:
            on = road(crossed)
            if on.startswith('County road') and street:
                on = street
            elif street and not on.startswith(('US', 'SH', 'I-')):
                on = street
            if "O'FL" in crossed or '& RD' in crossed or 'RIV' in crossed or 'CR &' in crossed:
                on = street or 'The road by ' + tidy(re.sub(r' CR$', ' CREEK', re.sub(r' RIV\.?$', ' RIVER', re.split(r" ?&| O'", crossed)[0])))
            over = 'the railroad' if re.search(r'\bR\.? ?R\b', bridge) else road(bridge)
        name, town = TOWN.get(key, ('', ''))
        on = re.sub(r'^CR (?=[NE])', 'County road ', name or on) + (', ' + town if town else '')
        way = re.search(r' ?([NS]\.?B|[EW]\.?B)$', over)
        over = re.sub(r' (north|south)bound$', '', over[:way.start()] if way else over)
        out.append({'id': key, 'inches': inches, 'road': on, 'over': over, 'y': county(p), 'sign': sign, 'post': posted, 'min': least, 'read': read, 'yr': year, 'd': words, 'xy': spot})
    for n, (inches, x, y, on, over, words) in enumerate(LIMITS):
        out.append({'id': 'L%d' % n, 'inches': inches, 'road': on, 'over': over, 'y': '', 'sign': 0, 'post': 0, 'min': 0, 'd': words, 'xy': [x, y]})
    out.sort(key=lambda b: (b['inches'], b['id']))
    keep = []
    for b in out:           # one dot for the two sides of a freeway, the lower one
        if not any(meters(b['xy'], k['xy']) < 170 and (b['road'] == k['road'] and b['over'] == k['over'] or meters(b['xy'], k['xy']) < 15) for k in keep):
            keep.append(b)
    print('   low clearances: %d, one dot for both sides of a freeway: %d' % (len(out), len(keep)))
    return [feature('Point', b.pop('xy'), b) for b in keep]


def bridges(all_bridges):
    out = []
    for p, spot in all_bridges:
        text, state = str(p.get('POSTED_WEI') or '').strip(), p.get('BRIDGE_OPE')
        closed = state == 'K' or text == 'CLOSED'
        m = re.fullmatch(r'(\d\d)(\d\d|NA)(\d\d|NA)', text)
        if p.get('ON_UNDER') != '1' or not (closed or m):
            continue
        tons = [int(x) if x != 'NA' else 0 for x in m.groups()] if m and not closed else [0, 0, 0]
        if not closed and not 0 < min(t for t in tons + [99] if t) < 45:
            continue
        name = road(p['FACILITY_C'])
        if name == 'County road' and re.match(r'[NED]\d{4}', p.get('ROADWAY_NA') or ''):
            name = road(p['ROADWAY_NA'].strip(' _'))
        out.append(feature('Point', spot, {'k': 'bridge', 'n': name, 'o': tidy(re.sub(r' UND(ER)?$', '', p['FEATURE_IN'].strip())), 'a': tons[0], 'b': tons[1], 'd': tons[2],
                                           'w': place(p), 'y': county(p), 'c': 1 if closed else 0}))
    return out


def routes():
    groups = collections.OrderedDict()
    for f in get('enid_0'):
        p = f['properties']
        name = re.sub(r'^[NSEW] ', '', (p.get('FENAME') or p.get('FULL_NAME') or '').strip())
        groups.setdefault(name, []).extend(paths(f))
    return [feature('MultiLineString', [simple(c, 5) for c in lines], {'k': 'route', 'n': name}) for name, lines in groups.items() if lines]


def rest():
    out = [feature('Point', [x, y], {'k': k, 'n': n, 'd': d, 'p': p, 't': t, 'src': 'FHWA truck parking survey, OpenStreetMap, USGS aerial photos'}) for x, y, k, n, d, p, t in STOPS]
    for f in get('RestAreaParking_0'):
        p = f['properties']
        if not f.get('geometry') or 'Closed' in (p['COMMENTS'] or '') or not p['TRUCK_SPACES'] or 'Weigh' in p['FACILITY_TYPE']:
            continue
        way = WAYS.get((p['DIRECTION'] or '').strip(), '')
        d = re.sub(r'(I-\d+)[NSEW]$', r'\1', p['ROUTE'].strip()).replace('US-', 'US ').replace('SH-', 'SH ') + ' ' + way
        mile = (p.get('MILE_MARKER') or '').strip()
        kind = {'Rest Area': 'Rest Area', 'Scenic Turnout': 'scenic turnout'}.get(p['FACILITY_TYPE'], 'truck turnout')
        out.append(feature('Point', [round(x, 5) for x in f['geometry']['coordinates'][:2]],
                           {'k': 'rest', 'n': p['COUNTY'].strip() + ' County ' + kind, 'd': d + (', mile ' + mile if mile else ''), 'p': p['TRUCK_SPACES'],
                            't': 1 if p['FACILITIES'] == 'Y' and 'Canadian' in p['COUNTY'] else 0, 'src': 'ODOT (2019)'}))
    return out


def write(path, features):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':')) for f in features) + '\n]}\n')


def main():
    all_bridges = list(service(BRIDGES))
    low, posted, streets, stops = heights(all_bridges), bridges(all_bridges), routes(), rest()
    if len(low) < 80 or len(posted) < 2500 or len(streets) < 8 or len(stops) < 30:
        raise RuntimeError('only %d low clearances, %d posted bridges, %d routes, %d rest areas; keeping the old files' % (len(low), len(posted), len(streets), len(stops)))
    write('data/ok-truck.geojson', streets + posted)
    write('data/ok-clearances.geojson', low)
    write('data/official-stops/OK-rest.geojson', stops)
    write('data/official-stops/OK-weigh.geojson', [feature('Point', [x, y], {'n': n, 'd': d, 'src': 'ODOT, USGS aerial photos'}) for x, y, n, d in WEIGH])
    print('Oklahoma: %d low clearances, %d posted or closed bridges (%d closed), %d Enid truck route streets, %d rest areas and plazas, %d weigh stations'
          % (len(low), len(posted), sum('c' in f['properties'] for f in posted), len(streets), len(stops), len(WEIGH)))


if __name__ == '__main__':
    main()
