"""Look only: Wyoming rest area map, Gillette truck routes, OpenStreetMap signs."""
import json, urllib.request, urllib.parse, re, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/wy/'
def get(u, q=None, t=90, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
h = open(D + 'maps.html').read() + open(D + 'rest.html').read()
for i, u in enumerate(sorted({u for u in re.findall(r'href="([^"]+\.pdf[^"]*)"', h) if re.search('rest', u, re.I)})):
    try: b = get('https://dot.state.wy.us' + u.replace(' ', '%20') if u.startswith('/') else u); open(D + 'rest%d.pdf' % i, 'wb').write(b); print(u, len(b))
    except Exception as e: print(u, e)
G = 'https://gisportal.gillettewy.gov/arcgisserver/rest/services/TRTransportationInformationMS/MapServer/5'
print(get(G + '/query', {'f': 'json', 'where': '1=1', 'outFields': 'TRUCK_RTE', 'returnDistinctValues': 'true', 'returnGeometry': 'false'})[:600])
print(json.dumps(json.loads(get(G, {'f': 'json'})).get('drawingInfo'))[:900])
out = []; 
while True:
    f = json.loads(get(G + '/query', {'f': 'geojson', 'where': "TRUCK_RTE NOT IN ('NO') AND TRUCK_RTE IS NOT NULL", 'outFields': 'FULLNAME,TRUCK_RTE,COMMENT,MAINT', 'outSR': 4326, 'resultOffset': len(out)}))['features']
    out += f
    if len(f) < 1000: break
json.dump(out, open(D + 'gil.json', 'w')); print('gillette', len(out), out[:1])
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
Q = {'osmsigns': 'area["ISO3166-2"="US-WY"]["admin_level"="4"]->.a;(way(area.a)["highway"]["maxheight"];way(area.a)["highway"]["maxweight"];way(area.a)["highway"]["hgv"];node(area.a)["amenity"="weighbridge"];nwr(area.a)["highway"~"^(rest_area|services)$"];nwr(area.a)["amenity"="weighbridge"];way(area.a)["man_made"="weighbridge"];way(area.a)["highway"="escape"];nwr(area.a)["name"~"Port of Entry|Weigh Station|Chain",i];);out tags geom;'}
for n, q in Q.items():
    for k in range(12):
        try:
            j = json.loads(get(H[k % 3], t=200, post={'data': '[out:json][timeout:180];' + q}))
            if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
            break
        except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
    json.dump(j['elements'], open(D + n + '.json', 'w'), separators=(',', ':')); print(n, len(j['elements']))
