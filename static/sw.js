/* Pension Sahayi offline helper (home-screen app).
   - Keeps a copy of the app's own files (styles, scripts, fonts, icons) so it opens fast; offline, opening it shows a clear
     "no internet" page (offline.html).
   - Always asks the network first, so a new version shows at once; the copy is used only when the network fails.
   - Never stores anything from /api/ (conversations, letters, sign-in), nor the practice portal */
const CACHE = "ps-shell-v1";
const SHELL = ["/static/style.css", "/static/app.js", "/static/stt.js", "/static/wispr.js", "/static/theme.js", "/static/help.json",
  "/static/offline.html", "/static/icons/icon-192.png", "/static/fonts/atkinson-400.woff2", "/static/fonts/atkinson-700.woff2"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
const keepable = (url) => url.origin === location.origin && url.pathname.startsWith("/static/");
self.addEventListener("fetch", (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== "GET" || url.pathname.startsWith("/api/") || url.pathname.startsWith("/mock/")) return;
  if (req.mode === "navigate") {                    // offline: a clear "no internet" page rather than an app whose every step would fail
    e.respondWith(fetch(req).catch(() => caches.match("/static/offline.html")));
    return;
  }
  if (!keepable(url)) return;
  e.respondWith(fetch(req).then(r => { if (r.ok) { const copy = r.clone(); caches.open(CACHE).then(c => c.put(req, copy)); } return r; })
    .catch(() => caches.match(req, { ignoreSearch: true })));
});
