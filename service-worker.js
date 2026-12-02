// NGIS Service Worker — v2.0.0 (status-bar fix release)
// Strategy:
//   - HTML navigations: network-first (fallback to cache offline).
//     Guarantees installed PWAs always run the latest markup (fixes the
//     "outdated assets" class of status-bar regressions on iOS standalone).
//   - Static assets (css/js/img/fonts): stale-while-revalidate.
//   - /api/* and cross-origin: NEVER cached — preserves sessions and live data.
// Cache invalidation: every release bumps NGIS_CACHE_VERSION; old caches are
// deleted in activate. Data (sessions, localStorage, IndexedDB) is untouched.
const NGIS_CACHE_VERSION = 'ngis-static-v2.0.0';
const SHELL_ASSETS = [
  'manifest.webmanifest',
  'assets/icons/icon-192.png',
  'assets/icons/icon-512.png',
  'assets/icons/apple-touch-icon.png'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(NGIS_CACHE_VERSION)
      .then(function (cache) { return cache.addAll(SHELL_ASSETS).catch(function () {}); })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(keys.map(function (key) {
          if (key !== NGIS_CACHE_VERSION) return caches.delete(key);
        }));
      })
      .then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (event) {
  var req = event.request;
  var url = new URL(req.url);

  // Only handle same-origin GET requests.
  if (req.method !== 'GET' || url.origin !== self.location.origin) return;

  // Never cache API traffic — sessions, auth and live data stay network-only.
  if (url.pathname.startsWith('/api/')) return;

  // HTML navigations: network-first with fallback (always fresh markup).
  if (req.mode === 'navigate' || (req.headers.get('accept') || '').includes('text/html')) {
    event.respondWith(
      fetch(req).then(function (res) {
        var copy = res.clone();
        caches.open(NGIS_CACHE_VERSION).then(function (c) { c.put(req, copy); });
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || caches.match('index.html');
        });
      })
    );
    return;
  }

  // Static assets: stale-while-revalidate (instant + self-updating).
  event.respondWith(
    caches.match(req).then(function (hit) {
      var fetching = fetch(req).then(function (res) {
        if (res && res.status === 200) {
          var copy = res.clone();
          caches.open(NGIS_CACHE_VERSION).then(function (c) { c.put(req, copy); });
        }
        return res;
      }).catch(function () { return hit; });
      return hit || fetching;
    })
  );
});
