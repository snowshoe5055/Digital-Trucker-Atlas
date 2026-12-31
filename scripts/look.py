"""Look only: Nevada road lines, mileposts, city limits."""
import json, urllib.request, urllib.parse, re, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/nv/'
def get(u, q=None, t=120, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
def grab(name, u, where='1=1', box=None, fields='*'):
    try:
        m = json.loads(get(u, {'f': 'json'})); print('##', name, m.get('name'), m.get('maxRecordCount'), m.get('copyrightText'), re.sub('<[^>]+>', ' ', str(m.get('description')))[:300]); print('   ', [f['name'] for f in m.get('fields') or []])
        out = []
        while True:
            q = {'f': 'geojson', 'where': where, 'outFields': fields, 'outSR': 4326, 'resultOffset': len(out), 'geometryPrecision': 6}
            if box: q.update({'geometry': box, 'geometryType': 'esriGeometryEnvelope', 'inSR': 4326, 'spatialRel': 'esriSpatialRelIntersects'})
            j = json.loads(get(u + '/query', q)); f = j['features']; out += f
            if not f or not (j.get('exceededTransferLimit') or (j.get('properties') or {}).get('exceededTransferLimit') or len(f) >= (m.get('maxRecordCount') or 1000)): break
        json.dump([{'p': x['properties'], 'g': x['geometry']} for x in out], open(D + name + '.json', 'w'), separators=(',', ':')); print('   ', len(out), json.dumps(out[0]['properties'])[:900] if out else '')
    except Exception as e: print('##', name, e)
R = 'https://gis.dot.nv.gov/rhgis/rest/services/GeoHub/'
for s in ('StatewideRoutes/MapServer/0', 'MileMarker/MapServer/0'):
    m = json.loads(get(R + s, {'f': 'json'})); print(s, m.get('name'), [f['name'] for f in m.get('fields') or []])
    print('   ', get(R + s + '/query', {'f': 'json', 'where': '1=1', 'returnCountOnly': 'true'}))
grab('mm', R + 'MileMarker/MapServer/0')
grab('limits', 'https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer/4', "STATE='32' AND NAME IN ('Las Vegas city','North Las Vegas city','Henderson city','Reno city','Sparks city')", fields='NAME')
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
ST = '["highway"~"^(motorway|trunk|primary|secondary|tertiary|residential|unclassified)$"]["name"]'
SR = '["highway"]["ref"~"(NV|SR|State Route) ?(28|207|208|225|226|229|341|342|431)([^0-9]|$)"]'
Q = {'osmvegas': 'way(35.90,-115.42,36.36,-114.88)' + ST + ';out tags geom;', 'osmreno': 'way(39.40,-119.95,39.66,-119.62)' + ST + ';out tags geom;', 'osmsr': 'area["ISO3166-2"="US-NV"]["admin_level"="4"]->.a;way(area.a)' + SR + ';out tags geom;', 'osmjean': 'way(35.75,-115.50,35.86,-115.30)["highway"]["name"];out tags geom;'}
for n, q in Q.items():
    for k in range(12):
        try:
            j = json.loads(get(H[k % 3], t=200, post={'data': '[out:json][timeout:180];' + q}))
            if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
            json.dump([[e['id'], {a: b for a, b in e['tags'].items() if a in ('name', 'ref', 'highway', 'oneway', 'hgv', 'alt_name', 'old_name')}, [[round(g['lon'], 5), round(g['lat'], 5)] for g in e['geometry']]] for e in j['elements'] if e.get('geometry')], open(D + n + '.json', 'w'), separators=(',', ':')); print(n, len(j['elements'])); break
        except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
