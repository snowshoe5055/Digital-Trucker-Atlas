"""Puts humped railroad crossings on the map: data/humped-crossings.geojson (FRA inventory) -> data/humped-signs.geojson.

The inventory asks each railroad and state whether a crossing has Low Ground Clearance signs (W10-5). Some small
railroads answered yes for most of their crossings (Portland & Western: 901 yes, 213 no; BNSF: 759 yes, 12,744 no),
which can't all be humps. So a crossing is only shown as sure when the number of signs is recorded, or when its
railroad said yes to fewer than one in three. The rest get a pale sign that says so.
DOUBTFUL was worked out on 2026-12-29 from FRA's counts of yes and no per railroad (data.transportation.gov m2f8-22s6);
railroads with 15 or more flagged crossings that were missing from the first 400 rows of "no" are in it too.
No downloads. Properties: n street, h highway, c city, s state, r railroad, i FRA crossing number, x signs recorded,
v 1 = private crossing, d 1 = less sure.
"""
import json
import re

DOUBTFUL = """
Dakota, Minnesota & Eastern Railroad; SOO Line Railroad Company; Kansas and Oklahoma Railroad, LLC
Portland & Western Railroad, Inc.; Chicago, Central & Pacific Railroad Company; Huron & Eastern Railway
GRAND TRUNK WESTERN RAILROAD INC.; San Joaquin Valley Railroad Company; FOX VALLEY & LAKE SUPERIOR RAIL SYSTEM, LLC
Kyle Railroad Company; Northern Plains Railroad, Inc.; Toledo, Peoria & Western Railway Corporation
Rapid City, Pierre & Eastern Railroad, Inc.; Eastern Idaho Railroad, LLC; Lake State Railway Company
Consolidated Rail Corporation; California Northern Railroad Company; Stillwater Central Railroad Company, LLC
Long Island Rail Road; INDIANA SOUTHERN RAILROAD COMPANY, INC.; Central Oregon & Pacific Railroad, Inc.
Texas Pacifico Transportation Limited; Providence & Worcester Railroad Company; Decatur and Eastern Illinois Railroad
Nashville & Eastern Railroad Corp; Grand Elk Railroad, LLC; Keokuk Junction Railway
R. J. Corman Railroad Co/Central Kentucky Lines; Knoxville & Cumberland Gap Railroad LLC
Delaware & Hudson Railway Company; Illinois & Midland Railroad Inc.; Cedar River Railroad Company
Cedar Rapids & Iowa City Railway Company; R. J. Corman Railroad Company/Memphis Line; Central Florida Rail Corridor
TENNESSEE SOUTHERN RAILROAD COMPANY, INC.; MICHIGAN SHORE RAILROAD; Georgia Northeastern Railroad Company
RINGNECK AND WESTERN RAILROAD; Maryland Midland Railway, Incorporated; GEORGIA SOUTHERN RAILWAY
Twin Cities & Western Railroad; ELKHART & WESTERN RAILROAD CO.; Alabama Southern Railroad; Arizona Eastern Railroad
Central Railroad Company Of Indianapolis; ROCHESTER SOUTHERN RAILROAD, INC.; Marquette Rail LLC
Boise Valley Railroad, LLC; Sonoma Marin Area Rail Transit; RIPLEY NEW ALBANY; THE CENTRAL RAILROAD COMPANY OF INDIANA
DeQueen & Eastern Railroad Company; Ann Arbor Railroad; Mississippi Central Railroad Company; MIDCOAST RAILSERVICE, INC.
Louisiana Southern; FORT SMITH RAILROAD CO.; Tazewell & Peoria Railroad, Inc.; PROGRESSIVE RAIL, INC.
Arkansas Southern Railroad; K.W.T. RAILWAY, INC.; YORK RAILWAY COMPANY; Autauga Northern Railroad LLC
Lubbock & Western Railway, LLC; OWEGO & HARFORD RAILWAY, INC.; Napa Valley Wine Train; GARDEN CITY WESTERN RAILROAD
Palouse River & Coulee City Railroad, LLC; RALEIGH AND FAYETTEVILLE RAILROAD, LLC; Bountiful Grain & Craig Mountain Railroad
Gettysburg and Northern Railroad; Ventura County Railroad Company; Aiken Railway Company, LLC; Saint Paul & Pacific Railroad
Louisiana & North West Railroad Company; Ithaca Central Railroad; BUFFALO SOUTHERN RAILROAD, INC.
R. J. CORMAN RAILROAD COMPANY/TENNESSEE TERMINAL LLC; GRAND RAPIDS EASTERN RAILROAD INC.; Birmingham Terminal Railway LLC
Decatur Junction Railway Company; CONNECTICUT SOUTHERN RAILROAD INC.; MICHIGAN SOUTHERN RAILROAD COMPANY, INC.
Greenville & Western Railway Company LLC; Arizona & California Railroad Company; Savannah & Old Fort Railroad, L.L.C.
Butte, Anaconda & Pacific Railroad Company; Timberrock Railroad Company, LLC; Chicago Junction Railway LLC
R. J. Corman Railroad Company/WV Line; R. J. Corman Railroad Corp./Bardstown Line; St. Maries River Railroad Company
Kaw River Railroad; Union City Terminal Railroad; Central Texas & Colorado River Rwy, LLC; Great Northwest Railroad, LLC
"""


def main():
    doubtful = {x.strip() for x in re.split(r'[;\n]', DOUBTFUL) if x.strip()}
    data = json.load(open('data/humped-crossings.geojson'))
    known = {f['properties'].get('r') for f in data['features']}
    if doubtful - known:
        raise SystemExit('Railroads not in the data (renamed?): %s' % sorted(doubtful - known))
    out, count = [], {'signs recorded': 0, 'sure': 0, 'less sure': 0}
    for f in data['features']:
        p = dict(f['properties'])
        if not re.search(r'[A-Za-z].*[1-9]|^[1-9]\d*$', p.get('h', '')):    # codes such as LS, CR, LS0000
            p.pop('h', None)
        if re.fullmatch(r'(private|pvt).{0,12}', p.get('n', ''), re.I):
            p.pop('n')
            p['v'] = 1
        if p.get('x'):
            count['signs recorded'] += 1
        elif p.get('r') in doubtful or not p.get('r'):
            p['d'] = 1
            count['less sure'] += 1
        else:
            count['sure'] += 1
        out.append({'type': 'Feature', 'properties': p, 'geometry': f['geometry']})
    with open('data/humped-signs.geojson', 'w') as fh:
        fh.write('{"type":"FeatureCollection","features":[\n' + ',\n'.join(json.dumps(x, separators=(',', ':')) for x in out) + '\n]}\n')
    print(len(out), count)


if __name__ == '__main__':
    main()
