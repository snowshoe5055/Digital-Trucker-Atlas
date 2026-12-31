"""Look only: Nevada layers and lists."""
import json, urllib.request, urllib.parse, re, time, os
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/nv/'
def get(u, q=None, t=90, post=None):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), urllib.parse.urlencode(post).encode() if post else None, UA), timeout=t).read()
def grab(name, u, where='1=1', cap=12000):
    try:
        m = json.loads(get(u, {'f': 'json'})); print('##', name, m.get('name'), m.get('geometryType'), m.get('copyrightText'), '|', re.sub('<[^>]+>', ' ', str(m.get('description')))[:300]); print('   ', [f['name'] + (':' + f['alias'] if f['alias'] != f['name'] else '') for f in m.get('fields') or []])
        out = []
        while len(out) < cap:
            f = json.loads(get(u + '/query', {'f': 'geojson', 'where': where, 'outFields': '*', 'outSR': 4326, 'resultOffset': len(out)}))['features']
            out += f
            if len(f) < 500: break
        json.dump(out, open(D + name + '.json', 'w'), separators=(',', ':')); print('   ', len(out), json.dumps(out[0]['properties'])[:1500] if out else '')
    except Exception as e: print('##', name, u, e)
A = 'https://services1.arcgis.com/F1v0ufATbBQScMtY/arcgis/rest/services/'
for n, u in {'vc_clark': A + 'NDOT_VerticalClearanceMeasureClarkCounty/FeatureServer', 'st_clark': A + 'NDOT_StructuresClarkCounty/FeatureServer', 'tpas': 'https://services1.arcgis.com/9Y4hSlLf13E9S0Eo/arcgis/rest/services/TPAS/FeatureServer', 'restworks': 'https://services1.arcgis.com/9Y4hSlLf13E9S0Eo/arcgis/rest/services/NDOTRestAreasworks/FeatureServer', 'maint': 'https://services1.arcgis.com/9Y4hSlLf13E9S0Eo/arcgis/rest/services/MaintenanceFacilities/FeatureServer'}.items():
    try:
        for l in json.loads(get(u, {'f': 'json'})).get('layers', [])[:6]: grab('%s_%s' % (n, l['id']), '%s/%s' % (u, l['id']))
    except Exception as e: print(n, e)
grab('struct', 'https://gis.dot.nv.gov/arcgis/rest/services/view_StructureAssets/MapServer/0')
grab('struct2', 'https://gis.dot.nv.gov/arcgis/rest/services/Authoritative/STRUCTURES/MapServer/0')
grab('bridgeloc', 'https://gis.dot.nv.gov/rhgis/rest/services/MasterWorks/Bridge_Locations/MapServer/0')
grab('fy25', 'https://services9.arcgis.com/eNX73FDxjlKFtCtH/arcgis/rest/services/NDOT_FY2025_Bridges/FeatureServer/0')
for f in ('permits', 'maps', 'freight', 'chain'):
    if not os.path.exists(D + f + '.html'): continue
    h = open(D + f + '.html', errors='ignore').read()
    for a in sorted({a for a in re.findall(r'href="([^"]+)"', h) if re.search('showpublisheddocument|\.pdf|showdocument', a, re.I)}):
        u = urllib.parse.urljoin('https://www.dot.nv.gov/', a.replace('&amp;', '&'))
        try:
            b = get(u); k = f + '_' + re.sub(r'\W+', '_', a)[-24:] + '.pdf'; open(D + k, 'wb').write(b); print(k, len(b), u, b[:5])
        except Exception as e: print(u, e)
