"""Road tunnels from FHWA's National Tunnel Inventory (BTS NTAD), public domain (CC0). One small download.

Every public road tunnel (500+) with its minimum vertical clearance, height and hazmat restrictions and load
postings. Writes data/tunnels.geojson (points: n name, s state, r route, f facility carried, h clearance in
inches, hr height restriction, hz hazmat restriction, o other restrictions, pg/pa posted gross/axle tons,
p load posting status, l length ft, y year built). The raw values of the coded fields are kept as they come;
data/raw/tunnels-report.txt lists what values they take, so the app can explain them.
Run by hand (.github/workflows/tunnels.yml).
"""
import collections
import json
import urllib.parse
import urllib.request

URL = ('https://services.arcgis.com/xOi1kZaI0eWDREZv/ArcGIS/rest/services/'
       'NTAD_National_Tunnel_Inventory/FeatureServer/0/query')
FIPS = {'01':'AL','02':'AK','04':'AZ','05':'AR','06':'CA','08':'CO','09':'CT','10':'DE','11':'DC','12':'FL','13':'GA',
        '15':'HI','16':'ID','17':'IL','18':'IN','19':'IA','20':'KS','21':'KY','22':'LA','23':'ME','24':'MD','25':'MA',
        '26':'MI','27':'MN','28':'MS','29':'MO','30':'MT','31':'NE','32':'NV','33':'NH','34':'NJ','35':'NM','36':'NY',
        '37':'NC','38':'ND','39':'OH','40':'OK','41':'OR','42':'PA','44':'RI','45':'SC','46':'SD','47':'TN','48':'TX',
        '49':'UT','50':'VT','51':'VA','53':'WA','54':'WV','55':'WI','56':'WY','72':'PR'}
FIELDS = {'n': 'tunnel_name_i2', 'r': 'route_number_i7', 'f': 'facility_carried_i10',
          'hr': 'height_restriction_l10', 'hz': 'hazardous_material_restriction_', 'o': 'other_restrictions_l12',
          'p': 'tunnel_load_posting_status_l4', 'pg': 'posting_load_gross_l5', 'pa': 'posting_load_axle_l6',
          'l': 'tunnel_length_g1', 'y': 'year_built_a1', 'clr': 'min_vert_clearance_over_tunnel_'}


def main():
    params = {'where': '1=1', 'outFields': '*', 'outSR': '4326', 'f': 'geojson', 'resultRecordCount': 2000}
    req = urllib.request.Request(URL + '?' + urllib.parse.urlencode(params),
                                 headers={'User-Agent': 'Digital-Trucker-Atlas data job (one-off)'})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = json.load(r)
    rows = data.get('features', [])
    print('%d tunnels' % len(rows))
    seen = collections.defaultdict(collections.Counter)
    feats = []
    for f in rows:
        p = f.get('properties') or {}
        g = f.get('geometry')
        if not g:
            continue
        code = str(p.get('state_code_i3') or '').strip()
        props = {'s': FIPS.get(code.zfill(2), code) if code.isdigit() else code}
        for key, field in FIELDS.items():
            v = p.get(field)
            if v in (None, '', ' '):
                continue
            if isinstance(v, str):
                v = v.strip()
            if key == 'clr':
                seen['clearance (raw)'][str(v)[:6]] += 1
                try:
                    feet = float(v)
                    if 8 <= feet <= 40:
                        props['h'] = round(feet * 12)    # NTI G2 is in feet
                except ValueError:
                    pass
                continue
            if key in ('hr', 'hz', 'o', 'p'):
                seen[field][str(v)] += 1
            props[key] = v
        feats.append({'type': 'Feature', 'properties': props,
                      'geometry': {'type': 'Point', 'coordinates': [round(c, 5) for c in g['coordinates'][:2]]}})
    with open('data/tunnels.geojson', 'w') as out:
        out.write('{"type":"FeatureCollection","features":[\n' +
                  ',\n'.join(json.dumps(x, separators=(',', ':')) for x in feats) + '\n]}\n')
    lines = ['National Tunnel Inventory: %d tunnels written to data/tunnels.geojson' % len(feats), '']
    for field, counts in seen.items():
        lines.append('%s: %s' % (field, ', '.join('%s x%d' % kv for kv in counts.most_common(25))))
    lines.append('')
    lines.append('By state: ' + ', '.join('%s %d' % kv for kv in collections.Counter(x['properties']['s'] for x in feats).most_common()))
    open('data/raw/tunnels-report.txt', 'w').write('\n'.join(lines) + '\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
