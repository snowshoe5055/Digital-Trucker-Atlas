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
    # North Carolina and New Jersey have no FMCSA map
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
        report.append('%s: %d shapes' % (state, count))

    with open('data/hazmat.geojson', 'w') as f:
        f.write('{"type":"FeatureCollection","features":[\n')
        f.write(',\n'.join(json.dumps(feat, separators=(',', ':')) for feat in features))
        f.write('\n]}\n')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
