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
for s in ('agol/CCD_Routemaps/MapServer', 'transgis/catalog/MapServer', 'agol/CCD_Routemaps_Display/MapServer'):
    try:
        m = json.loads(get(A + s, {'f': 'json'})); print('==', s, m.get('copyrightText')); print([(l['id'], l['name']) for l in m['layers']])
        if 'CCD_Routemaps/' in s: ccd = [l for l in m['layers'] if not l.get('subLayerIds')]
    except Exception as e: print(s, e)
for l in ccd: grab('ccd_%d' % l['id'], A + 'agol/CCD_Routemaps/MapServer/%d' % l['id'])
for i, n in ((106, 'weightbr'), (107, 'posted'), (108, 'lowclr'), (111, 'tunnels')): grab(n, A + 'transgis/catalog/MapServer/%d' % i)
grab('multco', 'https://services5.arcgis.com/x7DNZL1YqNQVNykA/ArcGIS/rest/services/Bridge_Restrictions/FeatureServer/0')
P = {'c20': 'odot/Forms/Motcarr/4020.pdf', 'c26': 'odot/Forms/Motcarr/4026.pdf', 'rm8list': 'odot/Forms/Motcarr/8121List.pdf', 'rm7': 'odot/MCT/Documents/RouteMap07Legend.pdf', 'div71': 'odot/MCT/Documents/Div71tables.pdf', 'gm1': 'odot/Forms/Motcarr/8100.pdf'}
for i in range(4000, 4040): P['f%d' % i] = 'odot/Forms/Motcarr/%d.pdf' % i
for n, p in P.items():
    try:
        b = get('https://www.oregon.gov/' + p); open(D + n + '.pdf', 'wb').write(b) if b[:4] == b'%PDF' else None; print('pdf', n, len(b), b[:4])
    except Exception as e: print('pdf', n, str(e)[:60])
for u in ('https://www.oregon.gov/odot/MCT/Pages/Oregon-Route-Maps.aspx', 'https://www.oregon.gov/odot/MCT/Pages/Weigh-Stations.aspx', 'https://www.portland.gov/transportation/permitting/bridgeandtruckmap'):
    try: h = get(u).decode('utf8', 'replace'); print('page', u, len(h)); print(sorted(set(re.findall(r'(?:href|src)="([^"]*(?:pdf|arcgis|weigh|truck|freight)[^"]*)"', h, re.I)))[:90])
    except Exception as e: print('page', u, e)
for q in ('Portland truck restrictions', 'Portland freight truck streets', 'Oregon weigh stations ODOT', 'Oregon rest areas ODOT', 'Oregon chain up areas', 'Eugene truck routes', 'Salem Oregon truck routes', 'Bend Oregon truck routes', 'Medford truck routes', 'Portland height clearance bridge'):
    try:
        j = json.loads(get('https://www.arcgis.com/sharing/rest/search', {'f': 'json', 'num': 20, 'q': q + ' (type:"Feature Service" OR type:"Map Service")'})); print('--', q); [print('   ', r['title'], '|', r['owner'], '|', r.get('url')) for r in j['results']]
    except Exception as e: print(q, e)
H = ['https://overpass-api.de/api/interpreter', 'https://overpass.private.coffee/api/interpreter', 'https://maps.mail.ru/osm/tools/overpass/api/interpreter']
ar = 'area["ISO3166-2"="US-OR"]["admin_level"="4"]->.a;'
Q = {'osmsigns': ar + '(way(area.a)["maxheight"]["highway"];way(area.a)["highway"]["hgv"];way(area.a)["highway"]["maxlength"];way(area.a)["highway"="escape"];nwr(area.a)["amenity"="weighbridge"];);out tags geom;'}
for n, q in Q.items():
    for k in range(9):
        try:
            j = json.loads(get(H[k % 3], t=240, post={'data': '[out:json][timeout:220];' + q}))
            if j.get('remark') or not j['elements']: raise RuntimeError(j.get('remark'))
            json.dump(j['elements'], open(D + n + '.json', 'w'), separators=(',', ':')); print(n, len(j['elements'])); break
        except Exception as e: print(H[k % 3], str(e)[:90]); time.sleep(8)
