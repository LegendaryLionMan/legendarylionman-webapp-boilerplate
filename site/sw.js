/* Service worker of the WebApp Starter site.
   It makes a deployed copy installable as an app and keeps the shell usable
   without a connection: the shell is precached, images are served from the
   cache first, everything else from the network first with the cache as fallback.

   Several apps can share one origin (every GitHub Pages project site of a user
   lives on <user>.github.io). Each one therefore owns only the caches named
   after its own slug AND scope, reads only from them and deletes only its own
   older versions: installing or updating one app never empties another's
   offline copy.

   Raise VERSION after a change to the shell, so that phones pick up the new files. */
const APP = 'webapp-starter';
const VERSION = 2;
const SCOPE = self.registration.scope;
const PREFIX = `${APP}:${new URL(SCOPE).pathname}:`;
const CACHE = `${PREFIX}v${VERSION}`;
/* Name used before caches were scoped; only this app's own legacy cache is removed. */
const LEGACY = new RegExp(`^${APP.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}-v\\d+$`);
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
  /* addAll is all-or-nothing: a failed precache removes its half-made cache and
     leaves the previous version in charge. */
  event.waitUntil(
    caches.open(CACHE)
      .then((cache) => cache.addAll(SHELL))
      .catch((error) => caches.delete(CACHE).then(() => { throw error; }))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(
        keys
          .filter((key) => (key.startsWith(PREFIX) && key !== CACHE) || LEGACY.test(key))
          .map((key) => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

function inScope(request) {
  return request.url.startsWith(SCOPE);
}

/* Store a good same-scope response; the worker stays alive until the write is done. */
function keep(event, request, response) {
  // 200 only: cache.put() rejects partial (206) responses to Range requests.
  if (response.status === 200 && response.type === 'basic' && inScope(request)) {
    const copy = response.clone();
    // A failed write (quota, storage cleared) must not fail the event: the response is still served.
    event.waitUntil(caches.open(CACHE).then((cache) => cache.put(request, copy)).catch(() => {}));
  }
  return response;
}

function fromCache(request) {
  return caches.open(CACHE).then((cache) => cache.match(request));
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET' || new URL(request.url).origin !== self.location.origin) return;
  /* Another app's files on the same origin: leave them to the network and that app. */
  if (!inScope(request)) return;
  if (request.destination === 'image') {
    /* Icons and pictures: from the cache if they are there, otherwise from the network. */
    event.respondWith(
      fromCache(request).then((hit) => hit || fetch(request).then((response) => keep(event, request, response)))
    );
  } else {
    /* Everything else: network first, so that a new version arrives at once;
       without a connection from the cache. */
    event.respondWith(
      fetch(request)
        .then((response) => keep(event, request, response))
        .catch(() => fromCache(request).then((hit) => hit || (request.mode === 'navigate' ? fromCache(new URL('index.html', SCOPE).href) : undefined)))
    );
  }
});
