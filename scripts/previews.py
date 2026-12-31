"""Screenshots of the atlas at given spots, for checking a layer by eye (run by .github/workflows/previews.yml).

Serves this repo on localhost, opens index.html in headless Chromium with the Terms accepted and the chosen
buttons turned on, moves the map to each spot and saves a PNG to previews/<name>.png.
Spots come from the SPOTS env var: one per line, "name|lat|lon|zoom".
Buttons to turn on come from the ON env var: localStorage keys such as tollsOn, hazmatOn (comma-separated).
"""
import os
import subprocess
import sys
import time

from playwright.sync_api import sync_playwright

PORT = 8123


def main():
    spots = []
    for line in os.environ.get('SPOTS', '').splitlines():
        parts = [p.strip() for p in line.split('|')]
        if len(parts) == 4:
            spots.append((parts[0], float(parts[1]), float(parts[2]), float(parts[3])))
    if not spots:
        sys.exit('No spots given')
    keys = [k.strip() for k in os.environ.get('ON', '').split(',') if k.strip()]
    os.makedirs('previews', exist_ok=True)
    server = subprocess.Popen([sys.executable, '-m', 'http.server', str(PORT)], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
    time.sleep(2)
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'])
            page = browser.new_page(viewport={'width': 900, 'height': 700}, bypass_csp=True)   # the waits below need eval, which the page's own rules block
            page.goto('http://localhost:%d/index.html' % PORT)
            page.evaluate("""keys => {
                const v = document.querySelector('script') && (window.TERMS_VERSION || null);
                try { localStorage.setItem('termsAccepted', typeof TERMS_VERSION !== 'undefined' ? TERMS_VERSION : '2026-12-16'); } catch (e) {}
                keys.forEach(k => localStorage.setItem(k, '1'));
            }""", keys)
            page.reload()
            page.wait_for_function('typeof map !== "undefined" && map.loaded && map.loaded()', timeout=90000)
            time.sleep(8)
            for name, lat, lon, zoom in spots:
                page.evaluate('([lat, lon, zoom]) => map.jumpTo({ center: [lon, lat], zoom: zoom })', [lat, lon, zoom])
                try:
                    page.wait_for_function('map.loaded() && map.areTilesLoaded()', timeout=60000)
                except Exception:
                    pass
                time.sleep(6)
                page.screenshot(path='previews/%s.png' % name)
                print('saved', name)
            browser.close()
    finally:
        server.terminate()


if __name__ == '__main__':
    main()
