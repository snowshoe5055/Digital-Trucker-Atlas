"""Look only: Wyoming pages, road lines, city truck routes."""
import json, urllib.request, urllib.parse, os, re, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/wy/'
def get(u, q=None, t=90, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
S = 'https://dot.state.wy.us'
for n, u in {'rest': S + '/restareas', 'rest2': S + '/home/travel/rest_areas.html', 'chain': S + '/home/travel/winter/chain_law.html', 'mount': S + '/home/travel/mountain-driving.html', 'maps': S + '/home/travel/travel_maps.html', 'winter': S + '/home/travel/winter.html', 'trans': S + '/home/trucking_commercial_vehicles/car_transporters.html', 'catch': S + '/home/news_info/district_news_info/district_4/runaway-catchnet-system.html', 'load': S + '/home/engineering_technical_programs/bridge/bridge-load-information.html'}.items():
    try: t = get(u).decode('utf-8', 'replace'); open(D + n + '.html', 'w').write(t); print('PAGE', n, len(t))
    except Exception as e: print('PAGE', n, e)
R = 'https://gisservices.wyoroad.info/arcgis/rest/services/HaulHub/'
for n, l in {'names': 'Roadway_Names/FeatureServer/0', 'mp': 'Mileposts/FeatureServer/0'}.items():
    try:
        d = json.loads(get(R + l, {'f': 'json'})); print(n, d.get('maxRecordCount'), [f['name'] for f in d['fields']], d.get('description'), d.get('copyrightText'))
        ids = json.loads(get(R + l + '/query', {'f': 'json', 'where': '1=1', 'returnIdsOnly': 'true'}))['objectIds']; print(len(ids)); out = []
        for i in range(0, len(ids), 500):
            out += json.loads(get(R + l + '/query', post={'f': 'geojson', 'objectIds': ','.join(map(str, ids[i:i + 500])), 'outFields': '*', 'outSR': 4326, 'geometryPrecision': 6, 'maxAllowableOffset': 0.00003}))['features']
        json.dump(out, open(D + n + '.json', 'w'), separators=(',', ':')); print(out[0]['properties'])
    except Exception as e: print(n, e)
G = 'https://gisportal.gillettewy.gov/arcgisserver/rest/services/TRTransportationInformationMS/MapServer'
try:
    print(json.loads(get(G, {'f': 'json'})).get('copyrightText'), json.loads(get(G + '/5', {'f': 'json'})).get('definitionExpression'))
    g = json.loads(get(G + '/5/query', {'f': 'geojson', 'where': "TRUCK_RTE='YES'", 'outFields': 'FULLNAME,TRUCK_RTE,COMMENT', 'outSR': 4326})); print('gillette', len(g['features'])); json.dump(g, open(D + 'gil.json', 'w'))
    r = json.loads(get('https://www.arcgis.com/sharing/rest/content/items/4cd584ca078b44c189aef71ef3d9c174', {'f': 'json'})); print(r.get('licenseInfo'), r.get('description'), r.get('accessInformation'))
except Exception as e: print('gil', e)
for u in ('https://maps.cheyennecity.org/arcgis/rest/services', 'https://gis.laramiecounty.com/arcgis/rest/services', 'https://maps.laramiecounty.com/arcgis/rest/services', 'https://gis.cityoflaramie.org/arcgis/rest/services'):
    try: j = json.loads(get(u, {'f': 'json'}, 25)); print(u, j.get('folders'), [s['name'] for s in j.get('services', [])][:80])
    except Exception as e: print(u, e)
seen = {}
for t in ('Cheyenne truck', 'Laramie truck route', 'Rock Springs truck', 'Sheridan Wyoming truck', 'Riverton truck', 'Evanston truck', 'Cheyenne MPO freight', 'Laramie County truck'):
    for r in json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 50, 'bbox': '-111.1,40.9,-104,45.05', 'q': t}))['results']: seen[r['id']] = r
for i, r in seen.items():
    if 'truck' in (r['title'] + str(r['snippet'])).lower() or 'freight' in r['title'].lower(): print(i, r['title'], r['type'], r['owner'], r['url'])
