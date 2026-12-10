// Versioned public shell only. Never persist session-specific pages, APIs or uploads.
const NGIS_CACHE_VERSION = 'ngis-static-v2.4.1';
const SHELL_ASSETS = ['/manifest.webmanifest', '/pages/shared/offline.html', '/assets/icons/icon-192.png', '/assets/icons/icon-512.png', '/assets/icons/apple-touch-icon.png'];
self.addEventListener('install', event => {
  event.waitUntil(caches.open(NGIS_CACHE_VERSION).then(cache => cache.addAll(SHELL_ASSETS)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', event => {
  event.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(key => key.startsWith('ngis-static-') && key !== NGIS_CACHE_VERSION).map(key => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', event => {
  const req = event.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== self.location.origin || url.pathname.startsWith('/api/') || url.pathname.startsWith('/assets/uploads/')) return;
  // Fresh documents/scripts/styles prevent mixing old behavior with new markup.
  const navigation = req.mode === 'navigate' || (req.headers.get('accept') || '').includes('text/html');
  const executable = /\.(css|js|webmanifest)$/.test(url.pathname);
  const publicAsset = url.pathname.startsWith('/assets/') && /\.(css|js|png|jpe?g|svg|webp|ico|woff2?)$/.test(url.pathname);
  if (!navigation && !executable && !publicAsset) return;
  event.respondWith((async () => {
    const cache = await caches.open(NGIS_CACHE_VERSION).catch(() => null);
    try {
      const response = await fetch(req, {cache: 'no-cache'});
      if (cache && !navigation && response.ok && response.type !== 'opaque') await cache.put(req, response.clone()).catch(() => {});
      return response;
    } catch (error) {
      if (cache && !navigation) {
        const cached = await cache.match(req);
        if (cached) return cached;
      }
      if (cache && navigation) {
        const offlinePage = await cache.match('/pages/shared/offline.html');
        if (offlinePage) return offlinePage;
      }
      return new Response(navigation ? '<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#FFFFFF"><meta name="apple-mobile-web-app-status-bar-style" content="default"><title>NGIS Offline</title><body style="background:#FFFFFF;color:#29352E;font-family:system-ui"><h1>Connection unavailable</h1><p>Reconnect, then refresh to open NGIS.</p></body>' : '', {status:503, headers:{'Content-Type': navigation ? 'text/html; charset=utf-8' : 'text/plain', 'Cache-Control':'no-store'}});
    }
  })());
});
