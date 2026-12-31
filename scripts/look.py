"""Look only: Wyoming map servers."""
import json, urllib.request, urllib.parse, os, re, time
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
D = 'data/raw/wy/'
def get(u, q=None, t=90):
    return urllib.request.urlopen(urllib.request.Request(u + ('?' + urllib.parse.urlencode(q) if q else ''), headers=UA), timeout=t).read()
R = 'https://gisservices.wyoroad.info/arcgis/rest/services'
def walk(u, d=0):
    try: j = json.loads(get(u, {'f': 'json'}))
    except Exception as e: print(u, e); return
    for s in j.get('services', []):
        su = '%s/%s/%s' % (R, s['name'], s['type'])
        try:
            k = json.loads(get(su, {'f': 'json'})); print(su, '|', (k.get('copyrightText') or '')[:80], '|', [(l['id'], l['name']) for l in k.get('layers', [])][:70])
        except Exception as e: print(su, e)
    for f in j.get('folders', []): walk(R + '/' + f if d == 0 else u + '/' + f, d + 1)
walk(R)
for n, u in {'vc': 'https://services8.arcgis.com/Ov7Z3QudJMJ4Qfq6/arcgis/rest/services/WYDOT_VerticalClearances/FeatureServer', 'casper': 'https://services.arcgis.com/sF6mYFdZFl3Y1kjj/arcgis/rest/services/Casper_Truck_Routes/FeatureServer', 'gil': 'https://gisportal.gillettewy.gov/arcgisserver/rest/services/TRTransportationInformationMS/MapServer', 'sites': 'https://services3.arcgis.com/vldsFscHxBjhK9SI/arcgis/rest/services/WYDOT_Sites/FeatureServer'}.items():
    try:
        k = json.loads(get(u, {'f': 'json'})); print(n, [(l['id'], l['name']) for l in k['layers']])
        for l in k['layers'][:12]:
            if n == 'gil' and 'ruck' not in l['name']: continue
            g = get('%s/%s/query' % (u, l['id']), {'f': 'geojson', 'where': '1=1', 'outFields': '*', 'outSR': 4326}); open(D + '%s_%s.geojson' % (n, l['id']), 'wb').write(g); f = json.loads(g)['features']; print('  ', l['name'], len(f), f[:1] and f[0]['properties'])
    except Exception as e: print(n, e)
for i in ('87f7a43ed73f4e9f9e5dcfeca220ad91', 'cc7184f0960c417396223e2f8823cb94'):
    r = json.loads(get('https://www.arcgis.com/sharing/rest/content/items/' + i, {'f': 'json'})); print(r['title'], r['snippet'], r['description'], r['licenseInfo'], r['accessInformation'], time.ctime(r['modified'] / 1000))
for n, u in {'disc': 'https://dot.state.wy.us/home/administration/disclaimer.html', 'tcv': 'https://dot.state.wy.us/home/trucking_commercial_vehicles.html', 'travel': 'https://dot.state.wy.us/home/travel.html', 'faq': 'https://www.wyoroad.info/highway/faq.html', 'wy': 'https://www.wyoroad.info/', 'site': 'https://dot.state.wy.us/home/sitemap.html'}.items():
    try: t = get(u).decode('utf-8', 'replace'); open(D + n + '.html', 'w').write(t); print('PAGE', n, len(t))
    except Exception as e: print('PAGE', n, e)
for n, u in {'vc2021.pdf': 'https://www.dot.state.wy.us/files/live/sites/wydot/files/shared/Planning/Vertical%20Clearance/Limited-Vertical-Clearance2021.pdf'}.items():
    try: t = get(u); open(D + n, 'wb').write(t); print(n, len(t))
    except Exception as e: print(n, e)
for n in ('vc/v1/clearances', 'lpb/v1/load_posted_structures', 'sizeandweight/v1/restrictions'):
    try: t = get('https://webapp.dot.state.wy.us/ao/vertical_clearances/' + n); open(D + n.split('/')[-1] + '.json', 'wb').write(t); print(n, len(t))
    except Exception as e: print(n, e)
