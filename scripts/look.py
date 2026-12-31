"""Look only: Oregon services and lists."""
import json, urllib.request, urllib.parse, re, os, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/or/'; os.makedirs(D, exist_ok=True)
def get(u, q=None, t=90, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
def grab(name, u, where='1=1'):
    try:
        m = json.loads(get(u, {'f': 'json'})); print('##', name, '|', m.get('name'), '|', m.get('copyrightText'), '|', re.sub('<[^>]+>', ' ', str(m.get('description')))[:200]); print('   ', [f['name'] for f in m.get('fields') or []])
        ids = json.loads(get(u + '/query', {'f': 'json', 'where': where, 'returnIdsOnly': 'true'})).get('objectIds') or []; out = []
        for i in range(0, len(ids), 100):
            j = json.loads(get(u + '/query', post={'f': 'json', 'objectIds': ','.join(map(str, ids[i:i + 100])), 'outFields': '*', 'outSR': 4326, 'geometryPrecision': 6})); out += [{'p': x['attributes'], 'g': x.get('geometry')} for x in j.get('features', [])]
        json.dump(out, open(D + name + '.json', 'w'), separators=(',', ':')); print('   ', len(ids), len(out), json.dumps(out[0]['p'])[:700] if out else '')
    except Exception as e: print('##', name, u, e)
A = 'https://gis.odot.state.or.us/arcgis1006/rest/services/'
P = 'https://www.portlandmaps.com/arcgis/rest/services/Public/'
for i in (100, 104, 208, 210): grab('pbot_%d' % i, P + 'PBOT_Assets/MapServer/%d' % i)
grab('pbot_31', P + 'PBOT_Planning/MapServer/31')
M = 'https://www3.multco.us/gisagspublic/rest/services/RoadServices/TruckRoutes/MapServer'
try: print([(l['id'], l['name']) for l in json.loads(get(M, {'f': 'json'}))['layers']])
except Exception as e: print(e)
grab('multco_14', M + '/14')
for s in ('PBOT_Assets', 'PBOT_Planning', 'Transportation_System_Plan'):
    try: print(s, [(l['id'], l['name']) for l in json.loads(get(P + s + '/MapServer', {'f': 'json'}))['layers'] if re.search('freight|truck|weight|height|clear|bridge|restrict', l['name'], re.I)])
    except Exception as e: print(s, e)
try:
    d = json.loads(get('https://www.arcgis.com/sharing/rest/content/items/47d7710be1a94862b795bb598a6f39dc/data', {'f': 'json'}))
    def w(L, k=0):
        for l in L: print('  ' * k, l.get('title'), l.get('url'), (l.get('layerDefinition') or {}).get('definitionExpression')); w(l.get('layers') or [], k + 1)
    w(d['operationalLayers'])
except Exception as e: print(e)
C = json.loads(get(A + 'agol/covered_bridges/MapServer', {'f': 'json'})); print([(l['id'], l['name']) for l in C['layers']]); grab('covered', A + 'agol/covered_bridges/MapServer/%d' % C['layers'][0]['id'])
grab('tenths', A + 'transgis/catalog/MapServer/161')
grab('odotfac', A + 'transgis/catalog/MapServer/209')
j = json.loads(get('https://services.arcgis.com/uUvqNMGPm7axC2dD/arcgis/rest/services/Rest_Areas/FeatureServer/0/query', {'f': 'json', 'where': '1=1', 'outFields': '*', 'outSR': 4326}))
for f in j['features']: print(f['attributes'], f.get('geometry'))
# roads by name for the county height list, and where railroads or highways cross over them
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
N = 'Anderson|Briarwood|Grahams Ferry|Lark St|Laurie|Mulino|Stamphe?re?|Telford|Dike R|Swedetown|Brownsboro|Jackson R|Upper River|Austa|Deadwood|Goodpasture|King R|Layng|Love Lake|Nelson Mountain|Parvin|Paschelke|Penn R|Riverview|Thompson Creek|Wendling|Wheeler|Chitwood|Trapp Creek|Elk City|Jacobson|Clem R|Yachats River|Crab Creek|Riverdale|River R|Riverside|Arndt|Hells Canyon|Helvetia|Neal L|Cavitt'
ar = 'area["ISO3166-2"="US-OR"]["admin_level"="4"]->.a;'
Q = {'osmcty': ar + 'way(area.a)["highway"]["name"~"^((North|South|East|West|Northwest|Northeast|Southwest|Southeast) )?(' + N + ')"];out tags geom;',
     'osmrail': ar + 'way(area.a)["railway"~"rail|abandoned|disused|narrow_gauge"]["bridge"];out tags geom;'}
for n, q in Q.items():
    for k in range(9):
        try:
            j = json.loads(get(H[k % 3], t=240, post={'data': '[out:json][timeout:220];' + q}))
            if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
            json.dump(j['elements'], open(D + n + '.json', 'w'), separators=(',', ':')); print(n, len(j['elements'])); break
        except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
