const CACHE_NAME = 'vayu-shell-v1';
const MANIFEST_URL = '/precache-manifest.json';

function isAllowedShellPath(pathname) {
  return pathname === '/' || pathname === '/index.html'
    || pathname === '/favicon.svg' || pathname === '/manifest.webmanifest'
    || pathname.startsWith('/assets/');
}

self.addEventListener('install', (event) => {
  event.waitUntil((async () => {
    const manifestResponse = await fetch(MANIFEST_URL, { cache: 'no-store' });
    if (!manifestResponse.ok) throw new Error('Application shell manifest is unavailable.');
    const manifest = await manifestResponse.json();
    if (manifest.schema_version !== 1 || !Array.isArray(manifest.assets)) {
      throw new Error('Application shell manifest is invalid.');
    }
    const assets = [...new Set(manifest.assets)].filter((path) => {
      if (typeof path !== 'string' || !path.startsWith('/') || path.startsWith('//')) return false;
      const url = new URL(path, self.location.origin);
      return url.origin === self.location.origin && isAllowedShellPath(url.pathname) && !url.search;
    });
    if (!assets.includes('/') || !assets.includes('/index.html')) {
      throw new Error('Application shell manifest is incomplete.');
    }
    const cache = await caches.open(CACHE_NAME);
    await cache.addAll(assets);
    const allowed = new Set(assets.map((path) => new URL(path, self.location.origin).href));
    const existing = await cache.keys();
    await Promise.all(existing.filter((request) => !allowed.has(request.url)).map((request) => cache.delete(request)));
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', (event) => {
  event.waitUntil((async () => {
    const names = await caches.keys();
    await Promise.all(names.filter((name) => name.startsWith('vayu-shell-') && name !== CACHE_NAME)
      .map((name) => caches.delete(name)));
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin || url.pathname === '/api' || url.pathname.startsWith('/api/')) return;
  if (request.mode !== 'navigate' && !isAllowedShellPath(url.pathname)) return;

  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    // Static hosts may set Vary: Origin while the install-time precache fetch has no
    // Origin header. Shell assets are public same-origin files, so vary matching is
    // not needed and would otherwise break offline module/style requests.
    const cached = await cache.match(request, { ignoreVary: true });
    if (cached) return cached;
    if (request.mode === 'navigate') {
      const shell = await cache.match('/index.html', { ignoreVary: true });
      if (shell) return shell;
    }
    return fetch(request);
  })());
});
