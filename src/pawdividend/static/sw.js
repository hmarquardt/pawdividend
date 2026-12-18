const CACHE_NAME = "pawdividend-sandbox-v3";
const SHELL_ASSETS = ["/", "/static/styles.css", "/static/app.js", "/manifest.json"];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then((cache) => cache.addAll(SHELL_ASSETS).catch(() => {}))
      .then(() => self.skipWaiting()),
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys
        .filter((key) => key.startsWith("pawdividend-sandbox-") && key !== CACHE_NAME)
        .map((key) => caches.delete(key))))
      .then(() => self.clients.claim()),
  );
});

self.addEventListener("fetch", (event) => {
  const request = event.request;
  if (request.method !== "GET") return;
  const url = new URL(request.url);
  if (url.origin !== self.location.origin) return;
  if (url.pathname.startsWith("/api/")) return;
  // Phase 4.1: navigation and app-shell requests are always network-first with
  // cache bypass so a corrected deployment reaches returning visitors immediately.
  const isNavigation = request.mode === "navigate";
  const isShell = isNavigation || url.pathname === "/" || url.pathname === "/index.html"
    || url.pathname === "/sw.js";
  if (!isShell) return;
  event.respondWith(
    fetch(new Request(request.url, { cache: "no-store" }))
      .then((response) => {
        if (response && response.ok) {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(request, copy)).catch(() => {});
        }
        return response;
      })
      .catch(() => caches.match(request).then((hit) => hit || caches.match("/"))),
  );
});
