#!/usr/bin/env python3
"""Find the newest official annual-edition PDFs of the FMCSA and hazmat rules on GovInfo and save
their links to data/rule-pdfs.json for the Rules page ("Full rules as PDFs").

GovInfo (US Government Publishing Office) posts one PDF per CFR part each year, as of October 1.
The links are checked so the page never points at a PDF that isn't there yet; when the next annual
edition comes out, the next monthly run moves the links to it. Runs in .github/workflows/hmt.yml.
"""
import datetime
import json
import os
import sys
import urllib.error
import urllib.request

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'rule-pdfs.json')
UA = {'User-Agent': 'DigitalTruckerAtlas/1.0 (+https://github.com/snowshoe5055/Digital-Trucker-Atlas)'}
# part: (title-49 volume, short name)
PARTS = {
    107: (2, 'Hazmat registration and procedures'), 171: (2, 'Hazmat general rules and incident reports'),
    172: (2, 'Hazmat table, papers, marks, labels, placards, training, security'), 173: (2, 'Shippers and packaging'),
    177: (2, 'Hazmat by highway'),
    382: (5, 'Drug and alcohol testing'), 383: (5, 'CDL standards'), 385: (5, 'Safety fitness and hazmat permits'),
    387: (5, 'Insurance'), 390: (5, 'General FMCSA rules'), 391: (5, 'Driver qualification and medical'),
    392: (5, 'Driving rules'), 393: (5, 'Parts and accessories, cargo securement'), 395: (5, 'Hours of service and ELDs'),
    396: (5, 'Inspection, repair and maintenance'), 397: (5, 'Hazmat driving and parking'), 399: (5, 'Steps, handholds, deck plates'),
}
URL = 'https://www.govinfo.gov/content/pkg/CFR-{y}-title49-vol{v}/pdf/CFR-{y}-title49-vol{v}-part{p}.pdf'


def exists(url):
    req = urllib.request.Request(url, headers=UA, method='HEAD')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status == 200 and 'pdf' in r.headers.get('Content-Type', '').lower()
    except urllib.error.HTTPError as err:
        if err.code == 405:   # HEAD not allowed: try a tiny GET
            req = urllib.request.Request(url, headers=dict(UA, Range='bytes=0-1023'))
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    return r.status in (200, 206)
            except Exception:  # noqa: BLE001
                return False
        return False
    except Exception as err:  # noqa: BLE001
        print('  ', url, err)
        return False


def main():
    this_year = datetime.date.today().year
    for year in range(this_year, this_year - 3, -1):
        links = {}
        for part, (vol, name) in PARTS.items():
            url = URL.format(y=year, v=vol, p=part)
            ok = exists(url)
            print(year, part, 'ok' if ok else 'missing')
            if ok:
                links[str(part)] = {'url': url, 'name': name}
        if len(links) >= len(PARTS) - 1:
            with open(OUT, 'w') as f:
                json.dump({'edition': year, 'as_of': '%d-10-01' % year, 'source': 'GovInfo annual CFR', 'parts': links},
                          f, indent=1)
            print('saved', OUT, 'edition', year, len(links), 'parts')
            return
        if not links and year == this_year:
            continue
    sys.exit('no complete annual edition found; keeping the old file')


if __name__ == '__main__':
    main()
