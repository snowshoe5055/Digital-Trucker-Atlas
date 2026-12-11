"""Single restrictions found by hand (news releases, signs) that no dataset covers.

The road shape comes from OpenStreetMap through Overpass, so each entry only needs
the road, the area, and what the restriction says. Writes data/manual-restrictions.geojson.
"""
import json
import time
import urllib.parse
import urllib.request

OVERPASS = 'https://overpass-api.de/api/interpreter'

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
    # West Virginia 511 "Commercial Restrictions" notice (WVDOH)
    {
        'title': 'No through trucks over 55 feet',
        'name': 'WV 61, Oak Hill to Montgomery, Fayette and Kanawha Counties, WV',
        'desc': 'Through trucks over 55 feet total length are prohibited from Oak Hill (Fayette MP 8.18) '
                'to Montgomery (Kanawha MP 0.11).',
        'note': 'Source: WV511 Commercial Restrictions notice (WVDOH). Obey posted signs.',
        'query': ('area["ISO3166-2"="US-WV"]->.wv;'
                  'way["highway"]["ref"~"(^|;)WV 61($|;)"](area.wv)(37.97,-81.40,38.20,-81.10);'),
        'min_lat': 37.975,
    },
    {
        'title': 'No trucks over 50 feet',
        'name': 'WV 74, Ritchie County, WV',
        'desc': 'Trucks over 50 feet total length are prohibited between MP 23.65 and MP 0.6 in Ritchie County.',
        'note': 'Source: WV511 Commercial Restrictions notice (WVDOH). Obey posted signs.',
        'query': ('area["name"="Ritchie County"]["boundary"="administrative"]["admin_level"="6"]->.c;'
                  'way["highway"]["ref"~"(^|;)WV 74($|;)"](area.c);'),
    },
]


def overpass(query):
    body = urllib.parse.urlencode({'data': '[out:json][timeout:60];' + query}).encode()
    request = urllib.request.Request(OVERPASS, data=body, headers={'User-Agent': 'Digital-Trucker-Atlas data job'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return json.load(response)


def main():
    features = []
    for item in RESTRICTIONS:
        before = len(features)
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
                   if (end_lat is None or g['lat'] <= end_lat) and g['lat'] >= item.get('min_lat', -90)]
            if len(pts) >= 2:
                props = {k: item[k] for k in ('title', 'name', 'desc', 'note')}
                features.append({'type': 'Feature', 'geometry': {'type': 'LineString', 'coordinates': pts},
                                 'properties': props})
        print('%s: %d road pieces' % (item['name'], len(features) - before))
        time.sleep(2)
    if features:
        with open('data/manual-restrictions.geojson', 'w') as f:
            json.dump({'type': 'FeatureCollection', 'features': features}, f, separators=(',', ':'))


if __name__ == '__main__':
    main()
