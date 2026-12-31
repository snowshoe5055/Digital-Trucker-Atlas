"""Nevada: low clearances (Clark County), the SR 342 truck ban, long-truck roads, city truck routes, truck inspection sites, rest areas.

Writes data/nv-clearances.geojson  id, inches the lower of the sign and NDOT's measurement, m measured, sign (inches), road, over, where, yr
       data/nv-truck.geojson       k: limit (line: h ban = red, long = violet; q badge, n, t words),
                                      city (line: c city, n street, r route | no)
       data/official-stops/NV-weigh.geojson and NV-rest.geojson
Run by hand: dot.nv.gov refuses connections from GitHub's computers, so what could be read was saved on December 31, 2026 in data/raw/nv-*.json.
Heights:    NDOT "Vertical Clearance" measurements for Clark County, 2017 to 2018 (NDOT has no public list for the rest of the state;
            the federal bridge data covers it). Charleston Boulevard's sign was read in Street View (January 2026).
SR 342:     the state's signs at both ends, read in Street View (2023 and 2024).
Long roads: NDOT Instruction 3-09 (January 5, 2009). SR 225 is left out: its mileposts have changed since then.
City lines: OpenStreetMap streets, cut where the city codes say: North Las Vegas 10.44.020, Henderson 10.60.100, Sparks 10.52.010,
            Clark County 14.46 (schedule 14-1). Left out because the ends could not be placed: Clark County's Landsford, Rome, Powerline
            and Washburn Roads, and Sparks' 11th and 12th Streets south of B Street (now a plaza).
            Las Vegas (11.48) and Reno (6.14.160) keep their route lists with the City Clerk, so they are not on the map.
Inspection sites: Nevada's size and weight enforcement plan (2021-2022), placed on aerial photos.
"""
import json
import math
import time

SIGNS = {'G-470-WEST': 168}      # inches, read in Street View
ROADS = {   # NDOT's name for the road under the bridge: words
    'FRCL14 / EAST MESA RD': 'East Mesa Road', 'FRCL12': 'a service road', 'FRCL18': 'a service road', 'FRCL17': 'a service road',
    'SR159 / CHARLESTON BLVD': 'Charleston Boulevard (SR 159)', 'IR15N TO SR168E INT90 SEG 2': 'SR 168 at the I-15 ramp', 'FRCL02 / PRIMM BLVD': 'Primm Boulevard',
    'SR170 / RIVERSIDE RD': 'Riverside Road (SR 170)', 'SR168 / GLENDALE BLVD': 'Glendale Boulevard (SR 168)', 'SR604 / LAS VEGAS BLVD': 'Las Vegas Boulevard (SR 604)',
}
LONG = {
    '28': 'SR 28, US 50 to the California line (Lake Tahoe)', '207': 'SR 207, Kingsbury Grade', '208': 'SR 208, Wilson Canyon',
    '226': 'SR 226, Deep Creek Highway', '229': 'SR 229, I-80 to US 93', '341': 'SR 341, Geiger Grade and Virginia City', '431': 'SR 431, Mt. Rose Highway',
}
WEIGH = [   # the * sites in the state's plan: a paved lot off the road
    (-119.9795, 39.5140, 'Verdi (Garson) truck inspection site', 'I-80 eastbound, mile 4'),
    (-119.3345, 39.6025, 'Wadsworth truck inspection site', 'I-80 eastbound, mile 42'),
    (-115.6455, 40.9418, 'Osino truck inspection site, eastbound', 'I-80 eastbound, Elko County mile 34'),
    (-115.6460, 40.9428, 'Osino truck inspection site, westbound', 'I-80 westbound, Elko County mile 34'),
    (-115.1945, 35.9275, 'Sloan truck inspection site', 'I-15 northbound, mile 25'),
    (-114.9187, 36.3361, 'Apex truck inspection site', 'I-15 southbound, mile 61'),
    (-119.98357, 39.65408, 'Bordertown truck inspection site, northbound', 'US 395 northbound, near mile 40'),
    (-119.98438, 39.6536, 'Bordertown truck inspection site, southbound', 'US 395 southbound, near mile 40'),
]
REST = [   # NDOT rest areas the federal list doesn't have
    (-114.06375, 36.81132, 'Mesquite Welcome Station', 'I-15, Mesquite'), (-114.05736, 40.73702, 'Wendover Welcome Station', 'I-80 and US 93A'),
    (-114.83045, 35.98713, 'Boulder City Welcome Station', 'Boulder City'), (-117.57361, 41.01658, 'Button Point Rest Area', 'I-80, exit 187'),
    (-118.62553, 38.53277, 'Hawthorne Rest Area', 'Hawthorne'), (-119.18189, 38.98963, 'Log Cabin Rest Area', 'Yerington, near SR 339'),
    (-119.23084, 38.80766, 'Wilson Canyon Rest Area', 'SR 208, mile 12'), (-116.20607, 40.0771, 'Garden Valley Rest Area', 'SR 278, mile 40'),
    (-114.68891, 41.9423, 'Salmon Falls Creek Rest Area', 'US 93, mile 138'), (-116.81406, 38.12452, 'Saulsbury Wash Rest Area', 'US 6, mile 25'),
    (-117.17629, 38.7829, 'Big Smoky Rest Area', 'SR 376, mile 53'), (-116.22836, 38.36928, 'Blue Jay Rest Area', 'US 6, mile 66'),
    (-119.56791, 38.74822, 'Mountain House Rest Area', 'US 395, near Holbrook Junction'),
]
FEDERAL = {   # words in the federal survey: a clean name
    'Southern Nv Rest Stop': 'Southern Nevada Visitor Center', 'Crystal Springs Rest Ares': 'Crystal Springs Rest Area', 'Sunny Side Rest Area': 'Sunnyside Rest Area',
    'WadsWorth Rest Stop or Truck Facility 8': 'Wadsworth Rest Area', 'Schellbourne Public Rest Stop': 'Schellbourne Rest Area', 'Valley of the Moon': 'Valley of the Moon Rest Area',
    'Beowawe West Rest Stop': 'Beowawe Rest Area, westbound', 'Beowawe East Rest Stop': 'Beowawe Rest Area, eastbound',
}


def point(x, y, p):
    return {'type': 'Feature', 'properties': {k: v for k, v in p.items() if v not in ('', None, 0)}, 'geometry': {'type': 'Point', 'coordinates': [round(x, 6), round(y, 6)]}}


def line(paths, p):
    return {'type': 'Feature', 'properties': p, 'geometry': {'type': 'MultiLineString', 'coordinates': paths}}


def save(path, feats):
    with open(path, 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(f, separators=(',', ':'), ensure_ascii=False) for f in feats) + '\n]}\n')
    print(path, len(feats))


def heights():
    out = []
    for r in json.load(open('data/raw/nv-clearances.json')):
        m, sign = math.floor(r['ft'] * 12 + 1e-6), SIGNS.get(r['id'])      # rounded down to the inch
        road, over = ROADS.get(r['under'], ''), 'I-15'
        if r['under'] == 'IR15':       # two bridges are listed the other way around
            road = 'a service road'
        if r['over'] == 'RAILROAD':
            over = 'the railroad'
        out.append(point(r['lon'], r['lat'], {'id': r['id'], 'inches': min(m, sign or 999), 'm': m, 'sign': sign, 'road': road, 'over': over, 'where': r['near'], 'low': 1 if r['low'] else 0,
                                              'yr': time.strftime('%Y', time.gmtime(r['date'] / 1000)), 'dir': {'EAST': 'eastbound', 'WEST': 'westbound'}.get(r['id'].split('-')[-1], '')}))
    return out


def truck():
    data = json.load(open('data/raw/nv-lines.json'))
    out = [line(data['state']['342'], {'k': 'limit', 'h': 'ban', 'q': 'NO TRUCKS', 'n': 'SR 342, Silver City, Gold Hill and Virginia City',
                                       't': 'The signs say: steep grades, trucks, buses and RVs prohibited. Use SR 341, the signed truck route.'})]
    out += [line(data['state'][k], {'k': 'limit', 'h': 'long', 'q': '70 FT', 'n': n}) for k, n in LONG.items()]
    return out + [line(paths, {'k': 'city', 'c': city, 'n': name, 'r': 'no' if kind == 'n' else 'route'}) for city, kind, name, paths in data['city']]


def rest():
    out = []
    for f in json.load(open('data/truck-parking.geojson'))['features']:
        p, (x, y) = f['properties'], f['geometry']['coordinates']
        if p['s'] != 'NV':
            continue
        lot = 'truck parking' in p['n'].lower() or 'turn' in p['n'].lower() or 'Emigrant' in p['n']
        way = {'N': ' northbound', 'S': ' southbound', 'E': ' eastbound', 'W': ' westbound'}.get(p['r'][-1], '') if p['r'][-1].isalpha() and p['r'].startswith('I') else ''
        road = p['r'].rstrip('NSEW').replace('I80', 'I-80').replace('US/', '').replace('US95/US6', 'US 95 and US 6')
        road = road if road[:2] in ('I-',) else road.replace('US', 'US ').replace('SR', 'SR ').replace('  ', ' ')
        m = p['m'].replace('MP', '').strip()
        name = 'Truck turnout' if lot else FEDERAL.get(p['n'], p['n'].replace('Rest Stop', 'Rest Area'))
        out.append(point(x, y, {'k': 'parking' if lot else 'rest', 'n': name, 'd': road + way + (', mile ' + m if m not in ('NA', '') else ''), 'p': p.get('p'), 't': 0 if lot else 1,
                                'src': 'FHWA truck parking survey'}))
    return out + [point(x, y, {'k': 'rest', 'n': n, 'd': d, 't': 1, 'src': 'NDOT'}) for x, y, n, d in REST]


if __name__ == '__main__':
    save('data/nv-clearances.geojson', heights())
    save('data/nv-truck.geojson', truck())
    save('data/official-stops/NV-weigh.geojson', [point(x, y, {'n': n, 'd': d + '. Open only when officers are there', 'src': 'Nevada size and weight enforcement plan'}) for x, y, n, d in WEIGH])
    save('data/official-stops/NV-rest.geojson', rest())
