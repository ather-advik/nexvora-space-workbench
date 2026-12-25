const CACHE_PREFIX = 'nexvora-workbench-';
const CACHE_NAME = `${CACHE_PREFIX}v0.3`;

self.addEventListener('install', event => {
  event.waitUntil((async () => {
    const cache = await caches.open(CACHE_NAME);
    const root = new URL(self.registration.scope);
    const shell = [root.href, new URL('manifest.webmanifest', root).href,
      new URL('python/manifest.json', root).href, new URL('pyodide/asset-manifest.json', root).href];
    for (const url of shell) {
      try { const r = await fetch(url); if (r.ok) await cache.put(url, r); } catch {}
    }
    try {
      const py = await (await fetch(new URL('python/manifest.json', root))).json();
      for (const file of py.modules ?? []) {
        const url = new URL(`python/nexvora_space/${file}`, root);
        try { const r = await fetch(url); if (r.ok) await cache.put(url, r); } catch {}
      }
      const runtime = await (await fetch(new URL('pyodide/asset-manifest.json', root))).json();
      for (const file of Object.keys(runtime.files ?? {})) {
        const url = new URL(`pyodide/${file}`, root);
        try { const r = await fetch(url); if (r.ok) await cache.put(url, r); } catch {}
      }
    } catch {}
    // Cache Next's JS/CSS chunks referenced by the entry document.
    try {
      const html = await (await fetch(root)).text();
      const urls = [...html.matchAll(/(?:src|href)=["']([^"']+)["']/g)].map(m => new URL(m[1], root))
        .filter(u => u.origin === root.origin && u.pathname.startsWith(root.pathname + '_next/static/'));
      for (const url of urls) {
        try { const r = await fetch(url); if (r.ok) await cache.put(url, r); } catch {}
      }
    } catch {}
    await self.skipWaiting();
  })());
});

self.addEventListener('activate', event => {
  event.waitUntil((async () => {
    for (const key of await caches.keys()) if (key.startsWith(CACHE_PREFIX) && key !== CACHE_NAME) await caches.delete(key);
    await self.clients.claim();
  })());
});

self.addEventListener('fetch', event => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  const scope = new URL(self.registration.scope);
  if (url.origin !== scope.origin || !url.pathname.startsWith(scope.pathname)) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE_NAME);
    const isStatic = url.pathname.includes('/pyodide/') || url.pathname.includes('/python/') || url.pathname.includes('/_next/static/');
    if (isStatic) {
      const cached = await cache.match(request);
      if (cached) return cached;
      const response = await fetch(request);
      if (response.ok) await cache.put(request, response.clone());
      return response;
    }
    try {
      const response = await fetch(request);
      if (response.ok && request.mode === 'navigate') await cache.put(request, response.clone());
      return response;
    } catch {
      return (await cache.match(request)) ?? (await cache.match(scope.href)) ?? Response.error();
    }
  })());
});
