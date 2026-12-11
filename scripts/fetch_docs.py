"""Download source documents (PDF maps) that need hand work, into data/raw/.

These are not used by the app directly; they're kept so the map data can be
extracted from them and checked.
"""
import urllib.request

DOCS = {
    'data/raw/nj-large-truck-map.pdf': 'https://www.nj.gov/transportation/freight/trucking/pdf/largetruckmap.pdf',
}


def main():
    for path, url in DOCS.items():
        request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Digital-Trucker-Atlas data job)'})
        with urllib.request.urlopen(request, timeout=180) as response:
            data = response.read()
        with open(path, 'wb') as f:
            f.write(data)
        print('%s: %d bytes' % (path, len(data)))


if __name__ == '__main__':
    main()
