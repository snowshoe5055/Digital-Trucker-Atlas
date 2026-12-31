"""Look only: Nevada, what map data exists."""
import json, urllib.request, urllib.parse, re, time, os
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/nv/'; os.makedirs(D, exist_ok=True)
def get(u, q=None, t=60, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
seen = {}
for q in ('Nevada truck route', 'NDOT vertical clearance', 'NDOT bridge', 'Nevada bridge clearance', 'Las Vegas truck routes', 'Henderson Nevada truck routes', 'North Las Vegas truck routes', 'Clark County truck routes', 'Reno truck routes', 'Sparks truck routes', 'Washoe truck routes', 'NDOT truck parking', 'NDOT rest areas', 'NDOT freight', 'NDOT load rating', 'NDOT truck restriction', 'Nevada check station', 'Nevada chain law', 'NDOT mileposts', 'NDOT routes LRS', 'Carson City truck routes', 'Elko truck route', 'RTC Southern Nevada truck', 'NDOT weigh in motion', 'NDOT low clearance'):
    try:
        for r in json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 40, 'q': q + ' (type:"Feature Service" OR type:"Map Service")', 'bbox': '-120.1,35,-114,42.1'}))['results']:
            if r['id'] not in seen and r.get('url'):
                seen[r['id']] = r; print(r['title'][:70], '|', r['owner'], '|', r['url'][:140], '|', r['modified'] // 1000)
    except Exception as e: print(q, e)
json.dump(list(seen.values()), open(D + 'agol.json', 'w'))
for root in ('https://gis.dot.nv.gov/agsphs/rest/services', 'https://gis.dot.nv.gov/rhgis/rest/services', 'https://gis.dot.nv.gov/arcgis/rest/services', 'https://mapdata.lasvegasnevada.gov/clvgis/rest/services', 'https://maps.clarkcountynv.gov/arcgis/rest/services', 'https://gisgate.co.clark.nv.us/arcgis/rest/services', 'https://maps.cityofhenderson.com/arcgis/rest/services', 'https://wcgisweb.washoecounty.us/arcgis/rest/services', 'https://gis.reno.gov/arcgis/rest/services'):
    try:
        j = json.loads(get(root, {'f': 'json'}, 30)); S = j.get('services', [])
        for f in j.get('folders', []):
            try: S += json.loads(get(root + '/' + f, {'f': 'json'}, 30)).get('services', [])
            except Exception as e: print(f, e)
        print('##', root, len(S))
        for s in S:
            if s['type'] not in ('MapServer', 'FeatureServer'): continue
            hot = re.search('truck|freight|bridge|clear|restrict|rest|park|route|street|centerline|structure|weigh', s['name'], re.I)
            print('  ', s['name'], s['type'])
            if hot:
                try:
                    for l in json.loads(get(root + '/' + s['name'] + '/' + s['type'], {'f': 'json'}, 30)).get('layers', []): print('       ', l['id'], l['name'])
                except Exception as e: print('       ', e)
    except Exception as e: print('##', root, e)
for n, u in {'permits': 'https://www.dot.nv.gov/doing-business/commercial-vehicles/commercial-vehicle-permits', 'maps': 'https://www.dot.nv.gov/doing-business/commercial-vehicles', 'freight': 'https://www.dot.nv.gov/mobility/freight', 'chain': 'https://www.dot.nv.gov/safety/chain-requirements'}.items():
    try:
        b = get(u); open(D + n + '.html', 'wb').write(b); h = b.decode('utf8', 'ignore'); print('##', n, len(b))
        for a, t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', h, re.S):
            t = re.sub('<[^>]+>|\s+', ' ', t).strip()
            if re.search('clear|restrict|map|bridge|rest|truck|thaw|route|weight|freight|chain|length', t + a, re.I): print('  ', t[:70], '|', a[:170])
    except Exception as e: print(n, e)
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
Q = {'osmsigns': 'area["ISO3166-2"="US-NV"]["admin_level"="4"]->.a;(way(area.a)["highway"]["maxheight"];way(area.a)["highway"]["maxweight"];way(area.a)["highway"]["maxlength"];way(area.a)["highway"]["hgv"];nwr(area.a)["highway"~"^(rest_area|services)$"];nwr(area.a)["amenity"="weighbridge"];way(area.a)["highway"="escape"];nwr(area.a)["name"~"Check Station|Weigh Station|Chain|Inspection Station",i];);out tags geom;'}
for n, q in Q.items():
    for k in range(9):
        try:
            j = json.loads(get(H[k % 3], t=200, post={'data': '[out:json][timeout:180];' + q}))
            if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
            json.dump(j['elements'], open(D + n + '.json', 'w'), separators=(',', ':')); print(n, len(j['elements'])); break
        except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
