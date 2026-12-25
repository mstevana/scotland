/* Service worker for the Namibia map: makes the app usable with no connection.
   - The app shell (page, base map, Leaflet, fonts, icons) is precached on install and then
     served cache-first, refreshing in the background so the next launch picks up updates.
   - Detailed map tiles are cached as they are viewed (or bulk-downloaded from the page) and
     served cache-first; when one isn't cached and there's no network, the request simply
     fails and the built-in offline base map shows through. */
const SHELL_CACHE = 'namibia-shell-v1';
const TILE_CACHE = 'namibia-tiles-v1'; // must match TILE_CACHE in index.html
const SHELL = [
  './', 'index.html', 'basemap.js', 'manifest.webmanifest',
  'vendor/leaflet.js', 'vendor/leaflet.css', 'vendor/fonts.css',
  'vendor/images/marker-icon.png', 'vendor/images/marker-icon-2x.png', 'vendor/images/marker-shadow.png',
  'vendor/images/layers.png', 'vendor/images/layers-2x.png',
  'vendor/fonts/fraunces-latin-opsz-normal.woff2',
  'vendor/fonts/ibm-plex-sans-latin-400-normal.woff2',
  'vendor/fonts/ibm-plex-sans-latin-500-normal.woff2',
  'vendor/fonts/ibm-plex-sans-latin-600-normal.woff2',
  'vendor/fonts/ibm-plex-mono-latin-400-normal.woff2',
  'vendor/fonts/ibm-plex-mono-latin-500-normal.woff2',
  'icons/icon-192.png', 'icons/icon-512.png', 'icons/apple-touch-icon.png'
];
const TILE_HOST = /^[a-d]\.basemaps\.cartocdn\.com$/;

self.addEventListener('install', event => {
  event.waitUntil(
    caches.open(SHELL_CACHE)
      .then(cache => cache.addAll(SHELL.map(u => new Request(u, { cache:'reload' }))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(keys
        .filter(k => k.startsWith('namibia-shell-') && k !== SHELL_CACHE)
        .map(k => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

// Tiles are requested from four interchangeable subdomains; store them under one key.
function tileKey(url){
  const u = new URL(url);
  u.hostname = 'a.basemaps.cartocdn.com';
  return u.toString();
}

async function tileResponse(request){
  const cache = await caches.open(TILE_CACHE);
  const key = tileKey(request.url);
  const hit = await cache.match(key);
  if (hit) return hit;
  const res = await fetch(request);
  // Only readable (CORS) successes are worth keeping; opaque ones can't be checked and eat quota.
  if (res.ok && res.type !== 'opaque') cache.put(key, res.clone()).catch(() => {});
  return res;
}

async function shellResponse(request){
  const cache = await caches.open(SHELL_CACHE);
  // ignoreSearch: the page is opened with ?path=… links, which must still hit the cached shell.
  const hit = await cache.match(request, { ignoreSearch:true });
  const refresh = fetch(request).then(res => {
    if (res.ok) {
      const url = new URL(request.url); url.search = '';
      cache.put(url.toString(), res.clone()).catch(() => {});
    }
    return res;
  });
  if (hit) { refresh.catch(() => {}); return hit; }
  return refresh;
}

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (TILE_HOST.test(url.hostname)) { event.respondWith(tileResponse(request)); return; }
  if (url.origin === self.location.origin) event.respondWith(shellResponse(request));
});
