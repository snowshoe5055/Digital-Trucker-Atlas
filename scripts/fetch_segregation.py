#!/usr/bin/env python3
"""Download the hazmat Segregation Table (49 CFR 177.848(d)) from the eCFR and save it as
data/segregation.json for the "Can these ride together?" checker on the Rules page.

Federal regulation, public domain. Runs with the Hazardous Materials Table job (.github/workflows/hmt.yml).
Saves every table in the section as rows of cell text; rules.html reads the one whose header row
lists the hazard classes. Keeps the old file if the table looks wrong.
"""
import json
import os
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_hmt import get, text, TITLES  # noqa: E402  same download rules (gzip, retries)

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'segregation.json')
URL = 'https://www.ecfr.gov/api/versioner/v1/full/{date}/title-49.xml?part=177&section=177.848'


def main():
    date = next(t['up_to_date_as_of'] for t in json.loads(get(TITLES))['titles'] if t['number'] == 49)
    root = ET.fromstring(get(URL.format(date=date)))
    tables = []
    for table in (t for t in root.iter() if t.tag in ('GPOTABLE', 'TABLE')):
        rows = []
        for row in (r for r in table.iter() if r.tag in ('ROW', 'TR', 'BOXHD')):
            cells = [text(c) for c in row if c.tag in ('ENT', 'TD', 'TH', 'CHED')]
            if cells:
                rows.append(cells)
        tables.append(rows)
    print('eCFR', date, '| tables:', len(tables), [len(t) for t in tables])
    for t in tables:
        for r in t[:22]:
            print('  ', r)
        print('  ---')
    seg = next((t for t in tables if any('8' in r for r in t) and len(t) >= 15), None)
    if not seg:
        sys.exit('no segregation table found; keeping the old file')
    with open(OUT, 'w') as f:
        json.dump({'updated': date, 'source': 'eCFR 49 CFR 177.848', 'tables': tables}, f, separators=(',', ':'))
    print('saved', OUT)


if __name__ == '__main__':
    main()
