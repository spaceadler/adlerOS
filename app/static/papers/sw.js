// Makes /static/papers/ work with no network, and nothing else of adlerOS: that
// folder is all this worker may answer for. Papers come only from this
// device's storage, never from the network.
"use strict";

const PAPERS = "adleros-papers", PAGE = "adleros-papers-page", FILES = ["index.html", "papers.css", "papers.js", "store.js"].map((f) => `/static/papers/${f}`);

self.addEventListener("install", (e) => e.waitUntil(caches.open(PAGE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting())));
self.addEventListener("activate", (e) => e.waitUntil(self.clients.claim()));
self.addEventListener("fetch", (e) => {
  const at = new URL(e.request.url);
  if (e.request.method !== "GET" || at.origin !== self.location.origin) return;
  if (at.pathname.startsWith("/static/papers/kept/")) return e.respondWith(caches.open(PAPERS).then((c) => c.match(at.pathname)).then((r) => r || new Response("This paper isn't on this device any more.", { status: 404, headers: { "Content-Type": "text/plain; charset=utf-8" } })));
  if (!FILES.includes(at.pathname)) return;
  // The page itself: the newest there is, or the one from before when there's no network.
  e.respondWith(fetch(e.request).then(async (r) => { if (r.ok) await (await caches.open(PAGE)).put(at.pathname, r.clone()); return r; }).catch(() => caches.open(PAGE).then((c) => c.match(at.pathname)).then((r) => r || Response.error())));
});
