/*
 * Mise en Code — service worker
 * Makes the app installable and lets it open offline.
 *   • The page: network first (always the latest build when online),
 *     cached copy when offline.
 *   • React from cdnjs and the Google Fonts: cache first (versioned URLs).
 *   • Cloud sync (Apps Script), Import Pro (Railway) and anything else:
 *     never cached — always straight to the network.
 * Bump VERSION to drop old caches after changing this file.
 */
const VERSION = "mec-v2";
const SHELL = ["./", "./index.html", "./manifest.webmanifest", "./icons/icon-192.png", "./icons/icon-512.png"];
const CACHEABLE_CDN = /^https:\/\/(cdnjs\.cloudflare\.com|fonts\.googleapis\.com|fonts\.gstatic\.com)\//;

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(VERSION)
      .then((cache) => cache.addAll(SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k !== VERSION).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  /* The page itself: network first, offline fallback */
  if (req.mode === "navigate") {
    event.respondWith(
      fetch(req)
        .then((res) => {
          if (res && res.ok) {
            const copy = res.clone();
            caches.open(VERSION).then((cache) => cache.put("./index.html", copy));
          }
          return res;
        })
        .catch(() => caches.match("./index.html").then((hit) => hit || caches.match("./")))
    );
    return;
  }

  /* Static files: our own (manifest, icons) and the versioned CDN files */
  const sameOrigin = url.origin === self.location.origin;
  if (CACHEABLE_CDN.test(req.url) || (sameOrigin && !url.pathname.endsWith("/sw.js"))) {
    event.respondWith(
      caches.match(req).then((hit) => hit || fetch(req).then((res) => {
        if (res && (res.ok || res.type === "opaque")) {
          const copy = res.clone();
          caches.open(VERSION).then((cache) => cache.put(req, copy));
        }
        return res;
      }))
    );
  }
  /* Everything else (Apps Script, Railway, Anthropic): default network handling */
});
