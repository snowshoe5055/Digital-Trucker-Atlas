"""Download FMCSA hazmat route maps (Google My Maps KML) and save them as GeoJSON.

Runs on GitHub Actions, which can reach Google. Writes data/hazmat.geojson
plus the raw KML files in data/raw/ so we can see exactly what came down.
"""
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET

# Map ids from FMCSA's National Hazardous Materials Route Registry page
STATES = {
    'OH': '13WSPl5nIA9T_qPKu0V5sapW6b94',
    'PA': '1_RUhc2GpX2RMSu480F8FHDktV6A',
    'VA': '1XqZUkoRLPhiy2lhF9_dNQWJSrvE',
    'GA': '1QXskNyti0pWh_aLr9G8EWW1rdaA',
    'TN': '1V_vlVuhS7bUjWen0QpJAKqTyC-4',
    'WV': '1fn90I9geyvmjBYS1mxg0bD4RtGA',
    'KY': '1bXrUbjd8l0vRC3IvSgeWWScZ6mA',
    'MD': '1UsrrSrbhZLJx3SDkwTzNtjrmeTs',
    'NY': '1vVQr8q7KEa71yJ4nBbXiu84KxY0',
    'IN': '1wDNGzlanYakNj27eF115yQQsKLk',
    'MI': '1BrcNy9TEDcMNJTCJ7KiGRmrrbzc',
    'DE': '1Druqa3zzMw-87c_EPt0DTxWbHug',
    'DC': '198oapkM__z015eAJo-P9RKUiXps',
    'AL': '1sAowQ5PzYfbsPS1PHS36hhF3KT4',
    'AZ': '1RAHFydFd6EnhPu5aFx0jfR8V5_g',
    'AR': '1_sJ9yJAVp9cuV3WOmApcrUZYFKI',
    'CA': '1Yyz6yA9I9I5DQ5Gb2U1X7f_8enM',
    'CO': '1vTC-Be8bphCv6ErTgp3ZumsDNyg',
    'FL': '1Z9JgnXNgrfKrXL7Kw6ejJtNge9M',
    'ID': '1nFaZn-Mj2xFLagrZ-3tu4mHBcs0',
    'IL': '1Y03c0GJVSKu07cdogzv5dqvWhe8',
    'IA': '1dAQuaP2XZ9nF2g14sQeoGuwkqKI',
    'LA': '1nShuuNeoJgkhyUYgeDEwSymkt6c',
    'MA': '1d8ycHm3fk8FHyWxxUOEehGqULFc',
    'MN': '1OwyDdf9L89igp0NJMIrBmMnj5zM',
    'NE': '1CGsPBghojNN1vNrG9SZ3mUT8Q2U',
    'NM': '1ll6AeIwOl1IKlo4FtP_o_oJ0xl8',
    'OK': '1Mgpw7FMzKs0h9Jd3QrsuGZtQPpk',
    'OR': '1wxICIiKvH3645CF7Yj9URcqFI1A',
    'RI': '1CP3C1ZD37cjFtAHPYx6pnj27S70',
    'TX': '1xb1EJc_1LLaJtepg1D8SCZ-llBA',
    'UT': '1nDqs9zjmuy7t2A0IWEMfnJ-8D7Y',
    'WA': '1uIZWVgciITYzmmmCOpIeGYclf24',
    'WY': '18n8mso4dL_cwmpylaQmKuAUCypA',
    # No FMCSA map: NC, NJ, CT, KS, ME, MS, MO, MT, NV, NH, ND, SC, SD, VT, WI
}
KML = '{http://www.opengis.net/kml/2.2}'


def download(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def coords(text):
    points = []
    for part in (text or '').split():
        bits = part.split(',')
        if len(bits) >= 2:
            points.append([round(float(bits[0]), 6), round(float(bits[1]), 6)])
    return points


def geometries(element):
    found = []
    for line in element.iter(KML + 'LineString'):
        pts = coords(line.findtext(KML + 'coordinates'))
        if len(pts) >= 2:
            found.append(('line', pts))
    for point in element.iter(KML + 'Point'):
        pts = coords(point.findtext(KML + 'coordinates'))
        if pts:
            found.append(('point', pts[0]))
    for polygon in element.iter(KML + 'Polygon'):
        ring = polygon.find('.//' + KML + 'coordinates')
        pts = coords(ring.text if ring is not None else '')
        if len(pts) >= 2:
            found.append(('line', pts))
    return found


def clean(text):
    text = re.sub(r'<br\s*/?>', '\n', text or '', flags=re.I)
    text = re.sub(r'<[^>]+>', '', text)
    return re.sub(r'[ \t]+', ' ', text).strip()


def main():
    os.makedirs('data/raw', exist_ok=True)
    features = []
    report = []
    for state, mid in STATES.items():
        try:
            raw = download('https://www.google.com/maps/d/kml?forcekml=1&mid=' + mid)
        except Exception as err:
            report.append('%s: download failed (%s)' % (state, err))
            continue
        with open('data/raw/hazmat-%s.kml' % state, 'wb') as f:
            f.write(raw)
        root = ET.fromstring(raw)
        count = 0
        parents = {child: parent for parent in root.iter() for child in parent}
        for placemark in root.iter(KML + 'Placemark'):
                parent = parents.get(placemark)
                folder_name = clean(parent.findtext(KML + 'name')) if parent is not None else ''
                props = {
                    'state': state,
                    'folder': folder_name,
                    'name': clean(placemark.findtext(KML + 'name')),
                    'description': clean(placemark.findtext(KML + 'description')),
                }
                for data in placemark.iter(KML + 'Data'):
                    key = data.get('name')
                    if key:
                        props['x_' + key] = clean(data.findtext(KML + 'value'))
                for kind, pts in geometries(placemark):
                    geometry = ({'type': 'LineString', 'coordinates': pts} if kind == 'line'
                                else {'type': 'Point', 'coordinates': pts})
                    features.append({'type': 'Feature', 'geometry': geometry, 'properties': props})
                    count += 1
        lons = [c[0] for f in features if f['properties']['state'] == state
                for c in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Point' else f['geometry']['coordinates'])]
        lats = [c[1] for f in features if f['properties']['state'] == state
                for c in ([f['geometry']['coordinates']] if f['geometry']['type'] == 'Point' else f['geometry']['coordinates'])]
        where = ' around %.1f, %.1f' % (sum(lats) / len(lats), sum(lons) / len(lons)) if lats else ''
        report.append('%s: %d shapes%s' % (state, count, where))

    with open('data/hazmat.geojson', 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(feat, separators=(',', ':')) for feat in features))
        f.write('\n]}\n')
    print('\n'.join(report))
    with open('data/raw/hazmat-report.txt', 'w') as f:
        f.write('\n'.join(report) + '\n')


if __name__ == '__main__':
    main()
