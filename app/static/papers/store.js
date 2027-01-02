// Papers kept on this device: tickets, a passport. In this browser's own
// storage and nowhere else, so they open with no network. Used by a trip's page
// (time-trips.js) and by the page that works offline (papers/index.html, with
// papers/sw.js). Whoever can unlock this device and this browser can see them.
// Browsers only offer this over https. Only PDFs, pictures and plain text are
// kept, since anything else could run when it's opened from here.
"use strict";

const PP_CACHE = "adleros-papers", PP_SHELL = "adleros-papers-page", PP_AT = "/static/papers/kept/", PP_MOST = 40 * 1024 * 1024;
const PP_TYPES = ["application/pdf", "image/png", "image/jpeg", "image/webp", "image/gif", "image/heic", "image/avif", "text/plain"];
const ppCan = () => globalThis.isSecureContext === true && "caches" in globalThis && "serviceWorker" in navigator;
const ppAddress = (trip, thing) => `${PP_AT}${encodeURIComponent(trip)}/${encodeURIComponent(`${thing.kind}|${thing.key}`)}`;

// What's kept here: [{url, title, trip, until, at, type, bytes}], by trip.
async function ppList() {
  if (!ppCan() || !await caches.has(PP_CACHE)) return [];
  const cache = await caches.open(PP_CACHE), out = [];
  for (const request of await cache.keys()) {
    const r = await cache.match(request);
    let about = {};
    try { about = JSON.parse(decodeURIComponent(r.headers.get("X-About") || "%7B%7D")); } catch { /* still there, and it can be deleted */ }
    out.push({ title: "A paper", trip: "", until: "", at: 0, ...about, url: new URL(request.url, location.href).pathname, type: r.headers.get("Content-Type") || "", bytes: Number(r.headers.get("Content-Length")) || 0 });
  }
  return out.sort((a, b) => a.until.localeCompare(b.until) || a.title.localeCompare(b.title));
}

// Fetched from adlerOS and kept. trip: {id, title, to}. Throws in words.
async function ppKeep(trip, thing, from) {
  if (!ppCan()) throw new Error("This only works over https, in a browser that can keep files.");
  const got = await fetch(from, { credentials: "same-origin" }).catch(() => null);
  if (!got?.ok) throw new Error("It couldn't be fetched, so it isn't kept here.");
  const type = (got.headers.get("Content-Type") || "").split(";")[0].trim().toLowerCase();
  if (!PP_TYPES.includes(type)) throw new Error("Only PDFs, pictures and plain text can be kept on a device.");
  const body = await got.blob();
  if (body.size > PP_MOST) throw new Error("It's over 40 MB, too big to keep here.");
  const about = { title: String(thing.title || "A paper").slice(0, 200), trip: String(trip.title || "").slice(0, 200), until: trip.to || "", at: Date.now() };
  await (await caches.open(PP_CACHE)).put(ppAddress(trip.id, thing), new Response(body, { headers: { "Content-Type": type === "text/plain" ? "text/plain; charset=utf-8" : type, "Content-Length": String(body.size), "X-About": encodeURIComponent(JSON.stringify(about)), "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store" } }));
  await navigator.serviceWorker.register("/static/papers/sw.js");
  navigator.storage?.persist?.().catch(() => {}); // asks the browser not to clear it by itself
}

// Deleted from this device. With the last one, what made the page work offline goes too.
async function ppDelete(url) {
  const cache = await caches.open(PP_CACHE);
  await cache.delete(url);
  if (!(await cache.keys()).length) await ppClear();
}
async function ppClear() {
  for (const name of [PP_CACHE, PP_SHELL]) await caches.delete(name);
  const worker = await navigator.serviceWorker.getRegistration("/static/papers/");
  if (worker) await worker.unregister();
}
