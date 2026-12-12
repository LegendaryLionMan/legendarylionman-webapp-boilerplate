/* Service worker of the WebApp Starter site.
   It makes a deployed copy installable as an app and keeps the shell usable
   without a connection: the shell is precached, images are served from the
   cache first, everything else from the network first with the cache as fallback.
   Raise CACHE after a change to the shell, so that phones pick up the new files. */
const CACHE = 'webapp-starter-v1';
const SHELL = [
  './',
  'index.html',
  'manifest.webmanifest',
  'styles.css',
  'app.js',
  'icons/icon-192.png',
  'icons/icon-512.png',
  'icons/icon-maskable-512.png',
  'icons/apple-touch-icon.png'
];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

function keep(request, response) {
  if (response.ok) {
    const copy = response.clone();
    caches.open(CACHE).then((cache) => cache.put(request, copy));
  }
  return response;
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  if (request.destination === 'image') {
    /* Icons and pictures: from the cache if they are there, otherwise from the network. */
    event.respondWith(
      caches.match(request).then((hit) => hit || fetch(request).then((response) => keep(request, response)))
    );
  } else {
    /* Everything else: network first, so that a new version arrives at once;
       without a connection from the cache. */
    event.respondWith(
      fetch(request)
        .then((response) => keep(request, response))
        .catch(() => caches.match(request).then((hit) => hit || (request.mode === 'navigate' ? caches.match('index.html') : undefined)))
    );
  }
});
