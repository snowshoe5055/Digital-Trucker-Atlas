#!/usr/bin/env python3
"""Download the US Hazardous Materials Table (49 CFR 172.101) from the eCFR and save the parts a
driver looks up into data/hmt.json, for the UN/NA number search on the Rules page (rules.html).

The table is a federal regulation, so it is public domain. Source: the eCFR's versioner API
(the current, continuously updated text of 49 CFR). Runs on GitHub Actions (.github/workflows/hmt.yml).

Each row of data/hmt.json: [id, proper shipping name, hazard class, packing groups, label codes, placard flag,
words in italics that describe the entry]
placard flag: 1 = placards at any amount (172.504 Table 1 class: 1.1-1.3, 2.3, 4.3, or 6.1 inhalation hazard
zone A or B), 2 = may need placards at any amount (5.2 temperature-controlled or 7 Yellow III, depends on the
package), 0 = placards at 1,001 lb or more (Table 2), or none for combustible liquids in non-bulk packages.
"""
import gzip
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'hmt.json')
TITLES = 'https://www.ecfr.gov/api/versioner/v1/titles.json'
# The section alone first; if the eCFR will not serve it that way, the whole subpart (B) or part 172.
FULL = ['https://www.ecfr.gov/api/versioner/v1/full/{date}/title-49.xml?part=172&section=172.101',
        'https://www.ecfr.gov/api/versioner/v1/full/{date}/title-49.xml?part=172&subpart=B',
        'https://www.ecfr.gov/api/versioner/v1/full/{date}/title-49.xml?part=172']
UA = {'User-Agent': 'Digital-Trucker-Atlas/1.0 (https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
ID_RE = re.compile(r'^(UN|NA|ID)\s?(\d{4})$')
TABLE1 = {'1.1', '1.2', '1.3', '2.3', '4.3'}


def get(url):
    # The eCFR answers 406 unless the request accepts gzip and the type it serves (XML or JSON).
    accept = 'application/json' if url.endswith('.json') else 'application/xml, text/xml, */*'
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=dict(UA, Accept=accept, **{'Accept-Encoding': 'gzip'})), timeout=120) as r:
                body = r.read()
                return gzip.decompress(body) if r.headers.get('Content-Encoding') == 'gzip' else body
        except urllib.error.HTTPError as err:
            print('  %s: %s' % (url, err))
            if 400 <= err.code < 500 and err.code != 429:
                break   # a request error will not change on retry
            time.sleep(20 * (attempt + 1))
            continue
        except Exception as err:   # noqa: BLE001 - retry then give up
            print('  %s: %s, trying again' % (url, err))
            time.sleep(20 * (attempt + 1))
    raise RuntimeError('could not download ' + url)


def text(el):
    return re.sub(r'\s+', ' ', ''.join(el.itertext())).strip()


def name_parts(el):
    """Proper shipping names are in roman type; words in italics only describe the entry."""
    roman, italic = [el.text or ''], []
    for child in el:
        part = re.sub(r'\s+', ' ', ''.join(child.itertext()))
        if child.tag == 'E' and child.get('T') in ('03', '04') and part.strip().lower() != 'or':
            italic.append(part)
        else:   # an italic "or" joins two shipping names, like "Petroleum gases, liquefied or Liquefied petroleum gas"
            roman.append(part if part.strip().lower() != 'or' else ' or ')
        roman.append(child.tail or '')
    clean = lambda parts: re.sub(r'\s+', ' ', ''.join(parts)).strip(' ,')
    note = clean(italic)
    if note.startswith('(') and note.endswith(')'):
        note = note[1:-1].strip()
    return clean(roman), note


def main():
    titles = json.loads(get(TITLES))
    date = next(t['up_to_date_as_of'] for t in titles['titles'] if t['number'] == 49)
    print('eCFR title 49 is up to date as of', date)
    body = None
    for url in FULL:
        try:
            body = get(url.format(date=date))
            break
        except RuntimeError as err:
            print(err)
    if body is None:
        sys.exit('the eCFR would not serve the table; keeping the old file')
    root = ET.fromstring(body)

    rows, last = {}, None
    # The eCFR sends the table as HTML-style TABLE/TR/TD; GPO's bulk files use GPOTABLE/ROW/ENT.
    tables = [t for t in root.iter() if t.tag in ('GPOTABLE', 'TABLE')]
    for table in tables:
        for row in (r for r in table.iter() if r.tag in ('ROW', 'TR')):
            cells = [c for c in row if c.tag in ('ENT', 'TD')]
            if len(cells) < 7:
                continue
            ents = [text(e) for e in cells]
            sym, _, cls, ident, pg, labels, sp = ents[:7]
            name, note = name_parts(cells[1])
            if 'I' in sym.split():      # international-only entries
                last = None
                continue
            m = ID_RE.match(ident.replace(' ', ''))
            if not m and not name and last:   # a continuation row: another packing group of the entry above
                key = last
            elif m and cls and cls.lower() != 'forbidden':
                ident = m.group(1) + m.group(2)
                key = (ident, name, cls)
                if key not in rows:
                    rows[key] = {'pg': [], 'labels': [], 'sp': set(), 'note': note}
                last = key
            else:
                last = None
                continue
            entry = rows[key]
            if pg and pg not in entry['pg']:
                entry['pg'].append(pg)
            if labels and labels not in entry['labels']:
                entry['labels'].append(labels)
            entry['sp'].update(s.strip() for s in sp.split(',') if s.strip())

    out = []
    for (ident, name, cls), e in rows.items():
        division = cls.split()[0]
        if division in TABLE1 or (division == '6.1' and e['sp'] & {'1', '2', '3', '4'}):
            flag = 1
        elif division == '5.2' or (division == '7' and 'excepted package' not in name.lower()):
            # 5.2 Type B temperature-controlled and Radioactive Yellow III labels need placards at any amount
            flag = 2
        else:
            flag = 0
        out.append([ident, name, cls, ', '.join(e['pg']), '; '.join(e['labels']), flag, e['note']])
    out.sort(key=lambda r: (r[0], r[1]))
    print('entries:', len(out), '| any-amount placard:', sum(1 for r in out if r[5] == 1))
    for sample in ('UN1203', 'UN1017', 'NA1993', 'UN3480', 'UN1075', 'UN1263'):
        print(' ', [r for r in out if r[0] == sample][:2])
    if len(out) < 2000:
        # Show what the eCFR sent, so the parser can be fixed
        from collections import Counter
        print('size:', len(body), 'tags:', Counter(el.tag for el in root.iter()).most_common(25))
        i = body.find(b'1203')
        print(body[max(0, i - 2500):i + 800].decode('utf-8', 'replace') if i >= 0 else body[:3000].decode('utf-8', 'replace'))
        sys.exit('only %d entries: the table layout may have changed; keeping the old file' % len(out))
    with open(OUT, 'w') as f:
        json.dump({'updated': date, 'source': 'eCFR 49 CFR 172.101 Hazardous Materials Table',
                   'rows': out}, f, separators=(',', ':'), ensure_ascii=False)
    print('wrote %s (%.0f KB)' % (OUT, os.path.getsize(OUT) / 1024))


if __name__ == '__main__':
    main()
