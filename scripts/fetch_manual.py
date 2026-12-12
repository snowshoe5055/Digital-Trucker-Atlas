"""Single restrictions found by hand (news releases, signs) that no dataset covers.

The road shape comes from OpenStreetMap through Overpass, so each entry only needs
the road, the area, and what the restriction says. Writes data/manual-restrictions.geojson.
"""
import json
import time
import urllib.parse
import urllib.request

# Tried in turn: one server's bad gateway (502) or busy reply shouldn't fail the whole step
OVERPASS_SERVERS = ['https://overpass-api.de/api/interpreter', 'https://overpass.kumi.systems/api/interpreter',
                    'https://maps.mail.ru/osm/tools/overpass/api/interpreter',
                    'https://overpass.private.coffee/api/interpreter']

RESTRICTIONS = [
    {
        'title': 'No trucks over 30 feet',
        'name': 'US 129 "Tail of the Dragon", Blount County, TN',
        'desc': 'From the Tennessee/North Carolina line (Deals Gap) to Tabcat Bridge (log mile 11.19). '
                'Applies to vehicles over 30 feet long.',
        'note': 'Source: TDOT news release, Dec 2, 2014. Obey posted signs.',
        # US 129 inside Tennessee, near the Dragon; cut off at Tabcat Bridge
        'query': ('area["ISO3166-2"="US-TN"]->.tn;'
                  'way["highway"]["ref"~"(^|;)US 129($|;)"](area.tn)(35.45,-84.05,35.60,-83.88);'),
        'end_name': 'Tabcat',
        'fallback_end_lat': 35.545,
    },
]


def overpass(query):
    body = urllib.parse.urlencode({'data': '[out:json][timeout:60];' + query}).encode()
    last_error = None
    for attempt in range(2):
        for server in OVERPASS_SERVERS:
            try:
                request = urllib.request.Request(server, data=body,
                                                 headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
                with urllib.request.urlopen(request, timeout=120) as response:
                    return json.load(response)
            except Exception as err:
                last_error = err
                print('  %s: %s' % (server, err))
        time.sleep(30)
    raise RuntimeError('all Overpass servers failed: %s' % last_error)


def main():
    features = []
    for item in RESTRICTIONS:
        ways = overpass(item['query'] + 'out geom;')['elements']
        end_lat = item.get('fallback_end_lat')
        if item.get('end_name'):
            ends = overpass('way["name"~"%s",i](35.40,-84.10,35.70,-83.80);out center;' % item['end_name'])['elements']
            lats = [e['center']['lat'] for e in ends if 'center' in e]
            if lats:
                end_lat = min(lats)
            print('%s end point: %s (found %d matches)' % (item['name'], end_lat, len(lats)))
        for way in ways:
            pts = [[round(g['lon'], 6), round(g['lat'], 6)] for g in way.get('geometry', [])
                   if end_lat is None or g['lat'] <= end_lat]
            if len(pts) >= 2:
                props = {k: item[k] for k in ('title', 'name', 'desc', 'note')}
                features.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': pts},
                                 'properties': props})
        print('%s: %d road pieces' % (item['name'], len(features)))
        time.sleep(2)
    if features:
        with open('data/manual-restrictions.geojson', 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
