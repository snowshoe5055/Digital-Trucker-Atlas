#!/usr/bin/env python3
"""Download PHMSA's Emergency Response Guidebook (ERG) PDF and save each ID number's guide number(s)
into data/erg.json, so the UN/NA lookup on the Rules page can show "ERG Guide 128".

The ERG is published by the US DOT (PHMSA), a federal work. Run by hand when a new ERG comes out (every
3-4 years): PHMSA's site refuses GitHub's servers, so download the English PDF from
https://www.phmsa.dot.gov/training/hazmat/erg/emergency-response-guidebook-erg and run
    python3 scripts/fetch_erg.py path/to/ERG2024.pdf
Needs pdftotext (poppler-utils). Keeps the old file if the result looks wrong.

data/erg.json: {"updated", "edition", "guides": {"1203": ["128"], ...}, "tih": ["1005", ...]}
tih = ID numbers listed in the green pages (Table 1: initial isolation and protective action distances).
Explosives (0xxx) are not listed by number in the ERG: they use Guides 112 and 114 (shown on the Rules page).
"""
import html
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fetch_hmt import get  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'erg.json')
PAGE = 'https://www.phmsa.dot.gov/training/hazmat/erg/erg2024-pdf-accessible-english'
PAIR = re.compile(r'(?<![\d.])(\d{4})\s+(1[1-7]\dP?)(?![\d.])')


def find_pdf():
    """The ERG page links to the PDF; the address changes with each upload."""
    body = get(PAGE).decode('utf-8', 'replace')
    links = [html.unescape(h) for h in re.findall(r'href="([^"]+\.pdf[^"]*)"', body, re.I)]
    links = [urllib.parse.urljoin(PAGE, h) for h in links if re.search(r'erg', h, re.I)]
    print('PDF links on the page:', links[:5])
    return links[0] if links else None


def main():
    if len(sys.argv) > 1:          # a PDF downloaded by hand
        url = re.sub(r'^[0-9a-f]{8}-', '', os.path.basename(sys.argv[1]))   # drop an upload prefix
        txt = subprocess.run(['pdftotext', '-layout', sys.argv[1], '-'], capture_output=True, text=True, check=True).stdout
    else:
        url = find_pdf()
        if not url:
            sys.exit('no ERG PDF link found; keeping the old file')
        with tempfile.TemporaryDirectory() as tmp:
            pdf = os.path.join(tmp, 'erg.pdf')
            with open(pdf, 'wb') as f:
                f.write(get(url))
            txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True, check=True).stdout
    edition = (re.search(r'ERG\s?(20\d\d)', txt) or re.search(r'(20\d\d)', txt)).group(1)
    guides, tih = {}, set()
    pages = txt.split('\f')
    # Green pages (Table 1): from the first page with the table's column heads to the start of Table 2.
    # Every ID on them is toxic by inhalation or gives off toxic gas in water.
    t1 = 'TABLE 1 - INITIAL ISOLATION AND PROTECTIVE ACTION DISTANCES'
    heads = [i for i, pg in enumerate(pages) if t1 in pg and 'SMALL SPILLS' in pg]
    end = next((i for i in range(heads[0], len(pages)) if 'TABLE 2 - WATER-REACTIVE' in pages[i] and t1 not in pages[i]), heads[-1] + 2) if heads else 0
    green = set(range(heads[0], end)) if heads else set()
    for n, page in enumerate(pages):
        for line in page.splitlines():
            pairs = PAIR.findall(line)
            if n in green:
                tih.update(i for i, _ in pairs)
                continue
            for ident, guide in pairs:
                if ident != '0000' and int(ident) < 9300:
                    guides.setdefault(ident, [])
                    if guide not in guides[ident]:
                        guides[ident].append(guide)
    print('ERG', edition, '| ids with a guide:', len(guides), '| green-page ids:', len(tih))
    for k in ('1203', '1017', '1075', '1005', '1993', '3480', '1942'):
        print('  ', k, guides.get(k), 'TIH' if k in tih else '')
    ok = len(guides) > 1800 and len(tih) > 200 and guides.get('1203') == ['128'] and '1017' in tih
    if not ok:
        sys.exit('ERG result looks wrong; keeping the old file')
    with open(OUT, 'w') as f:
        json.dump({'updated': url.rsplit('/', 1)[-1], 'edition': edition, 'source': url,
                   'guides': dict(sorted(guides.items())), 'tih': sorted(tih)}, f, separators=(',', ':'))
    print('saved', OUT)


if __name__ == '__main__':
    main()
