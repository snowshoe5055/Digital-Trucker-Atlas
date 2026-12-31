// Saves the app and everything you look at, so the atlas still works with no signal.
// Change VERSION when the app's own files change in a way that needs a fresh copy.
const VERSION = 'v40';
const SHELL = 'atlas-shell-' + VERSION;
const TILES = 'atlas-map-tiles';
const DATA = 'atlas-route-data';
const MAX_TILES = 8000;   // roughly a few hundred MB at most
const MAX_DATA = 3000;

const SHELL_FILES = [
  './',
  './index.html',
  './report.js',
  './night.js',
  './themes/themes.js',
  './rules.html',
  './manifest.webmanifest',
  './icon-192.png',
  './icon-512.png',
  'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js',
  'https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.css'
];

// Route and clearance servers: always try for fresh data, fall back to the saved copy
const DATA_HOSTS = [
  'services.arcgis.com',
  'overpass-api.de',
  'overpass.kumi.systems',
  'maps.mail.ru',
  'overpass.private.coffee'
];
const OVERPASS_HOSTS = ['overpass-api.de', 'overpass.kumi.systems', 'maps.mail.ru', 'overpass.private.coffee'];

self.addEventListener('install', event => {
  event.waitUntil(caches.open(SHELL).then(cache => cache.addAll(SHELL_FILES)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(names => Promise.all(names
        .filter(name => name.startsWith('atlas-shell-') && name !== SHELL)
        .map(name => caches.delete(name))))
      // Old copies of VDOT's layer from early versions (live pulls and data/virginia.geojson); Virginia now
      // comes from data/va-truck
      .then(() => caches.open(DATA))
      .then(cache => cache.keys().then(keys => Promise.all(keys
        .filter(r => r.url.includes('vdot.virginia.gov'))
        .map(r => cache.delete(r)))))
      .then(() => caches.open(SHELL))
      .then(cache => cache.keys().then(keys => Promise.all(keys
        .filter(r => r.url.includes('data/virginia.geojson'))
        .map(r => cache.delete(r)))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);

  if (url.origin === self.location.origin) {
    // The app itself: fresh copy when there's signal, saved copy when not
    event.respondWith(networkFirst(request, SHELL, request, 4000, { ignoreSearch: true }));
  } else if (url.hostname === 'unpkg.com') {
    event.respondWith(cacheFirst(request, SHELL, 0));
  } else if (url.hostname === 'tiles.openfreemap.org') {
    // Style descriptions can change; map pieces (tiles, fonts, icons) don't
    if (url.pathname.endsWith('.json') || url.pathname.startsWith('/styles/')) {
      event.respondWith(networkFirst(request, TILES, request, 4000));
    } else {
      event.respondWith(cacheFirst(request, TILES, MAX_TILES));
    }
  } else if (url.hostname === 'basemap.nationalmap.gov') {
    // Satellite photos (USGS): they don't change, so keep them with the map pieces
    event.respondWith(cacheFirst(request, TILES, MAX_TILES));
  } else if (DATA_HOSTS.includes(url.hostname)) {
    // All Overpass servers give the same answer, so save it under one name
    const key = OVERPASS_HOSTS.includes(url.hostname)
      ? new Request('https://overpass.saved/' + url.search)
      : request;
    event.respondWith(networkFirst(request, DATA, key, 8000, {}, MAX_DATA));
  }
});

async function cacheFirst(request, cacheName, max) {
  const cache = await caches.open(cacheName);
  const saved = await cache.match(request);
  if (saved) return saved;
  const response = await fetch(request);
  if (response.ok) {
    await cache.put(request, response.clone());
    if (max) trimSometimes(cache, max);
  }
  return response;
}

// Tries the network first. If it's slow (weak signal) and we have a saved copy, shows that
// instead while the network keeps going in the background and refreshes the copy.
async function networkFirst(request, cacheName, key, waitMs, matchOptions = {}, max = 0) {
  const cache = await caches.open(cacheName);
  const network = fetch(request).then(async response => {
    if (await worthSaving(response)) {
      await cache.put(key, response.clone());
      if (max) trimSometimes(cache, max);
    }
    return response;
  });
  const saved = await cache.match(key, matchOptions);
  if (!saved) return network;
  return Promise.race([
    network.then(response => (response.ok ? response : saved), () => saved),
    new Promise(resolve => setTimeout(() => resolve(saved), waitMs))
  ]);
}

// Don't let an error page or a server error replace good saved data
async function worthSaving(response) {
  if (!response.ok) return false;
  const type = response.headers.get('content-type') || '';
  if (!type.includes('json')) return !type.includes('html') || response.url.startsWith(self.location.origin);
  const text = await response.clone().text();
  if (/^\s*\{\s*"error"/.test(text.slice(0, 200))) return false;
  return !(text.length < 5000 && /"remark"\s*:\s*"runtime error/.test(text));
}

let savesSinceTrim = 0;
async function trimSometimes(cache, max) {
  if (++savesSinceTrim < 50) return;
  savesSinceTrim = 0;
  const keys = await cache.keys();
  for (let i = 0; i < keys.length - max; i++) await cache.delete(keys[i]);
}
