"""Look only: which big cities publish truck route, restriction or low clearance map layers (ArcGIS Online, Socrata)."""
import json, urllib.request, urllib.parse, os, time, re
from concurrent.futures import ThreadPoolExecutor
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)', 'Accept': '*/*'}
C = {  # lon, lat
'Birmingham AL':(-86.80,33.52),'Montgomery AL':(-86.30,32.37),'Mobile AL':(-88.04,30.69),'Huntsville AL':(-86.59,34.73),'Anchorage AK':(-149.9,61.2),'Tucson AZ':(-110.97,32.22),'Mesa AZ':(-111.83,33.41),
'Little Rock AR':(-92.29,34.75),'San Diego CA':(-117.16,32.72),'San Jose CA':(-121.89,37.34),'Sacramento CA':(-121.49,38.58),'Fresno CA':(-119.79,36.74),'Bakersfield CA':(-119.02,35.37),'Stockton CA':(-121.29,37.96),'Aurora CO':(-104.83,39.73),
'Hartford CT':(-72.68,41.76),'Bridgeport CT':(-73.2,41.18),'New Haven CT':(-72.93,41.31),'Wilmington DE':(-75.55,39.74),'Miami FL':(-80.19,25.77),'Orlando FL':(-81.38,28.54),'Fort Lauderdale FL':(-80.14,26.12),'St Petersburg FL':(-82.64,27.77),
'Atlanta GA':(-84.39,33.75),'Savannah GA':(-81.1,32.08),'Augusta GA':(-81.97,33.47),'Boise ID':(-116.2,43.62),'Rockford IL':(-89.09,42.27),'Peoria IL':(-89.59,40.69),'Joliet IL':(-88.08,41.53),'Fort Wayne IN':(-85.14,41.08),'Evansville IN':(-87.57,37.97),'South Bend IN':(-86.25,41.68),'Gary IN':(-87.34,41.59),
'Des Moines IA':(-93.62,41.59),'Cedar Rapids IA':(-91.67,41.98),'Davenport IA':(-90.58,41.52),'Louisville KY':(-85.76,38.25),'Lexington KY':(-84.5,38.04),'Shreveport LA':(-93.75,32.52),'Portland ME':(-70.26,43.66),'Worcester MA':(-71.8,42.26),'Springfield MA':(-72.59,42.1),
'Detroit MI':(-83.05,42.33),'Grand Rapids MI':(-85.67,42.96),'Lansing MI':(-84.55,42.73),'Duluth MN':(-92.1,46.79),'Rochester MN':(-92.47,44.02),'Jackson MS':(-90.18,32.3),'St Louis MO':(-90.2,38.63),'Kansas City MO':(-94.58,39.1),'Springfield MO':(-93.29,37.21),'Manchester NH':(-71.45,42.99),
'Newark NJ':(-74.17,40.73),'Albuquerque NM':(-106.65,35.08),'Buffalo NY':(-78.88,42.89),'Rochester NY':(-77.61,43.16),'Syracuse NY':(-76.15,43.05),'Albany NY':(-73.76,42.65),'Charlotte NC':(-80.84,35.23),'Raleigh NC':(-78.64,35.78),'Greensboro NC':(-79.79,36.07),'Winston-Salem NC':(-80.24,36.1),'Durham NC':(-78.9,35.99),
'Columbus OH':(-83.0,39.96),'Cleveland OH':(-81.69,41.5),'Cincinnati OH':(-84.51,39.1),'Toledo OH':(-83.56,41.65),'Akron OH':(-81.52,41.08),'Dayton OH':(-84.19,39.76),'Pittsburgh PA':(-79.99,40.44),'Allentown PA':(-75.47,40.6),'Erie PA':(-80.09,42.13),'Harrisburg PA':(-76.88,40.27),'Providence RI':(-71.41,41.82),
'Columbia SC':(-81.03,34.0),'Charleston SC':(-79.93,32.78),'Greenville SC':(-82.39,34.85),'Sioux Falls SD':(-96.73,43.54),'Nashville TN':(-86.78,36.16),'Knoxville TN':(-83.92,35.96),'Chattanooga TN':(-85.31,35.05),'Corpus Christi TX':(-97.4,27.8),'Lubbock TX':(-101.86,33.58),'Amarillo TX':(-101.83,35.2),
'Burlington VT':(-73.21,44.48),'Richmond VA':(-77.44,37.54),'Norfolk VA':(-76.29,36.85),'Spokane WA':(-117.43,47.66),'Tacoma WA':(-122.44,47.25),'Charleston WV':(-81.63,38.35),'Green Bay WI':(-88.02,44.51),'Racine WI':(-87.78,42.73)}
C.pop('Sioux Falls SD')
Q = '(title:("truck route" OR "truck routes" OR "truck restriction" OR "truck restrictions" OR "no truck" OR "no trucks" OR "truck prohibited" OR "heavy vehicle" OR "low clearance" OR "low clearances" OR "vertical clearance" OR "bridge clearance" OR "weight limit" OR "weight restriction" OR "freight network" OR "viaduct") OR tags:("truck route" OR "truck routes" OR "low clearance")) AND (type:"Feature Service" OR type:"Map Service" OR type:"Web Map" OR type:"PDF" OR type:"Web Mapping Application")'
def get(u, t=25):
    for i in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t) as r: return json.loads(r.read())
        except Exception as e: err = str(e)[:90]; time.sleep(2)
    return {'err': err}
def city(k):
    x, y = C[k]; d = .22; out = []; start = 1
    while start > 0 and start < 400:
        j = get('https://www.arcgis.com/sharing/rest/search?' + urllib.parse.urlencode({'q': Q, 'bbox': '%f,%f,%f,%f' % (x-d, y-d, x+d, y+d), 'num': 100, 'start': start, 'f': 'json'}))
        if 'err' in j: return k, [j]
        out += j.get('results', []); start = j.get('nextStart', -1)
    keep = []
    for r in out:
        e = r.get('extent') or []
        if len(e) != 2: continue
        w, h = e[1][0]-e[0][0], e[1][1]-e[0][1]
        name = k.rsplit(' ', 1)[0].lower(); text = ' '.join([r.get('title') or '', r.get('snippet') or '', r.get('owner') or '', ' '.join(r.get('tags') or [])]).lower()
        if w > 3 or h > 3:
            if name not in text: continue
        keep.append({q: r.get(q) for q in ('id', 'title', 'type', 'owner', 'url', 'snippet', 'licenseInfo', 'accessInformation', 'modified')} | {'w': round(w, 2)})
    return k, keep
os.makedirs('data/raw/keno', exist_ok=True)
with ThreadPoolExecutor(6) as ex: R = dict(ex.map(city, C))
soc = []
for q in ('truck route', 'truck routes', 'truck restriction', 'low clearance bridge', 'weight limit street', 'no truck'):
    j = get('https://api.us.socrata.com/api/catalog/v1?' + urllib.parse.urlencode({'q': q, 'limit': 60, 'domains': '', 'search_context': ''}).replace('&domains=&search_context=', ''))
    for r in j.get('results', []): soc.append((r['metadata']['domain'], r['resource']['name'], r['resource']['id'], r['resource']['type'], (r.get('metadata') or {}).get('license')))
json.dump({'agol': R, 'socrata': sorted(set(map(tuple, soc)), key=str)}, open('data/raw/keno/cities.json', 'w'), indent=0)
print(len(R), sum(len(v) for v in R.values()), len(soc), [k for k, v in R.items() if v and 'err' in v[0]])
