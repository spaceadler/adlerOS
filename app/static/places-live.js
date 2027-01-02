// Live, in Places: where the people and devices on your list are now, from
// Home Assistant, as rows and on the map. Looking shows what Home Assistant
// last heard. Only "Follow live" makes adlerOS ask their phones, and only
// while this is open. Who's on the list is places-share.js.
// Uses el, svg, api, toast, isOpen, showLock, openHass, confirmDialog, lkGet,
// tdLine, wr, wrHead, wrFar, wrButton, wrMap, wrAsk, wlShare, mapAbout, mapHow.
"use strict";

const WL_EVERY = 5000, WL_OLD = 30 * 60, WL_GONE = 86400; // old: it looks it. gone: it says so
const wl = { viewer: [...crypto.getRandomValues(new Uint8Array(12))].map((n) => n.toString(16).padStart(2, "0")).join(""), got: null, heard: 0, wrong: "", page: "live", timer: 0, ask: 0, map: null, said: "", noMap: false };

const wlPost = async (path, what) => {
  const { status, body } = await api(`/api/live/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(body?.error || "adlerOS's server didn't answer.");
  return body;
};

// ------------------------------------------------------------- in words

// How long ago Home Assistant heard of it, by the server's clock.
const wlNow = (got = wl.got, heard = wl.heard) => (got ? got.now + Math.max(0, (Date.now() - heard) / 1000) : Date.now() / 1000);
const wlSince = (d, now = wlNow()) => (d.at ? Math.max(0, now - d.at) : Infinity);
const wlIsOld = (d, now) => wlSince(d, now) > WL_OLD;
function wlAge(seconds) {
  if (!Number.isFinite(seconds)) return "nobody knows when";
  const say = (n, one) => `${n} ${one}${n === 1 ? "" : "s"} ago`;
  return seconds < 60 ? "just now" : seconds < 3600 ? say(Math.floor(seconds / 60), "minute") : seconds < 2 * 86400 ? say(Math.floor(seconds / 3600), "hour") : say(Math.floor(seconds / 86400), "day");
}
const wlMetres = (a, b) => Math.hypot(a.lat - b.lat, (a.lon - b.lon) * Math.cos((b.lat * Math.PI) / 180)) * 111320;
const wlHas = (d) => Number.isFinite(d.lat) && Number.isFinite(d.lon);

// Where that is: Home Assistant's own name for it, else a place you named here.
function wlWhere(d) {
  if (d.gone) return "Not in Home Assistant any more";
  if (d.home) return "Home";
  if (d.place) return d.place;
  if (!d.known) return "Doesn't share a place now";
  const near = wlHas(d) && (wr.all?.places || []).filter((p) => p.name && !p.hidden).map((p) => [p, wlMetres(d, p)]).sort((a, b) => a[1] - b[1])[0];
  return near && near[1] < Math.max(120, Math.min(300, d.accuracy || 0)) ? near[0].says : wlHas(d) ? "On the way" : "Away";
}
function wlWords(d, now = wlNow()) {
  if (d.gone) return "";
  const since = wlSince(d, now), sure = wlHas(d) && d.accuracy >= 50 ? `give or take ${wrFar(d.accuracy)}` : "";
  return [since > WL_GONE ? `Last heard of ${wlAge(since)}` : wlAge(since).replace(/^./, (c) => c.toUpperCase()), sure, d.silent && "the phone couldn't be asked"].filter(Boolean).join(", ");
}

// ------------------------------------------------------------- the page

async function wlDraw() {
  clearTimeout(wl.timer);
  Object.assign(wl, { map: null, said: "" });
  if (wl.page === "share") return wlShare();
  wlFrame();
  if (wl.got) wlShow();
  await wlTick();
}

function wlFrame() {
  const main = $("wr-main");
  main.replaceChildren(wrHead("Live", "Where everybody is now"), el("div", { class: "wl-say", id: "wl-say", role: "status" }), el("div", { class: "wr-two", id: "wl-two" }, el("div", { class: "wr-lists", id: "wl-list" }, el("p", { class: "td-none" }, "Asking Home Assistant…")), el("div", { class: "wr-lists", id: "wl-side" })));
}

const wlOpen = () => isOpen("places") && wr.view === "live" && wl.page === "live";

// Again and again while it's open and in front. Nobody looking is nobody asking.
async function wlTick() {
  clearTimeout(wl.timer);
  if (!wlOpen()) return wlLeave();
  if (!document.hidden) await wlLoad();
  clearTimeout(wl.timer);
  wl.timer = setTimeout(wlTick, WL_EVERY);
}
async function wlLoad(what = null) {
  const ask = ++wl.ask;
  try {
    const got = what ? await wlPost("look", { viewer: wl.viewer, on: what.on }) : await lkGet(`/api/live?viewer=${wl.viewer}`);
    if (ask !== wl.ask) return;
    Object.assign(wl, { got, heard: Date.now(), wrong: "" });
  } catch (e) {
    if (ask !== wl.ask) return;
    wl.wrong = e.message;
  }
  if (wlOpen()) wlShow();
}
// Gone to something else: the phones aren't asked for us any more.
function wlLeave() {
  clearTimeout(wl.timer);
  if (wl.got?.liveFor > 0) { wl.got.liveFor = 0; wlPost("look", { viewer: wl.viewer, on: false }).catch(() => {}); }
}

function wlEmpty(text, ...buttons) {
  wl.map = null;
  $("wl-side").replaceChildren();
  $("wl-list").replaceChildren(el("div", { class: "td-part wr-empty" }, ...[].concat(text).map((t) => el("p", {}, t)), ...buttons));
}

function wlShow() {
  const got = wl.got, now = wlNow(), list = got?.devices || [];
  const words = JSON.stringify([wl.wrong, got?.connected, Math.ceil((got?.liveFor || 0) / 60), list.map((d) => [d.id, d.name, wlWhere(d), wlWords(d, now), d.battery, d.ringing, d.canRing, wlHas(d)])]);
  if (words !== wl.said && $("wl-list")) { wl.said = words; wlRows(got, list, now); } // a row stays the same under your finger while it says the same
  wlDots(list, now);
}

function wlRows(got, list, now) {
  const say = $("wl-say"), left = Math.ceil((got?.liveFor || 0) / 60);
  if (!got) { say.replaceChildren(); return wlEmpty(wl.wrong, wrButton("Try again", wlTick), wrButton("Open Home", () => openHass())); }
  if (!got.connected) {
    say.replaceChildren();
    return wlEmpty(["Live shows where your phone is, and the people who share with you. Home Assistant knows that from its app on each phone.", "Connect Home Assistant first, in Home. Then put its app on your phone and allow it to know where you are."], wrButton("Open Home", () => openHass()));
  }
  if (!list.length) { say.replaceChildren(); return wlEmpty("Nobody is on the map yet. Being in Home Assistant isn't enough for that: you pick who's here and what shows, and everybody else has to have said yes.", wrButton("Pick who's on the map", () => wlTo("share"))); }
  const ask = list.some((d) => d.canAsk);
  say.replaceChildren(...(wl.wrong ? [el("p", { class: "wl-wrong" }, `${wl.wrong.replace(/\.$/, "")}. This is what it said last.`)] : []),
    ...(ask ? [left ? wrButton(`Live, ${left} min left. Stop`, () => wlLoad({ on: false }), "chip-button wl-on") : wrButton("Follow live", () => wlLoad({ on: true }), "chip-button primary")] : []),
    wrButton("Who's on the map", () => wlTo("share")),
    el("p", { class: "td-none" }, left ? "Their phones are asked every 15 seconds. It stops by itself." : ask ? "This is what Home Assistant last heard. Follow live asks the phones themselves, for a quarter of an hour." : "This is what Home Assistant last heard."));
  $("wl-list").replaceChildren(el("section", { class: "td-part" }, ...list.map((d) => wlRow(d, now))));
}

function wlRow(d, now) {
  const old = d.gone || wlIsOld(d, now), low = Number.isFinite(d.battery) && d.battery <= 20;
  const line = tdLine({ title: d.name, sub: [wlWhere(d), wlWords(d, now)].filter(Boolean).join(" · "), side: Number.isFinite(d.battery) ? `${Math.round(d.battery)}%` : "", mark: el("i", { class: `wr-mark ${old ? "" : d.mine ? "work" : "people"}` }), cls: `${old ? "wl-old" : ""}${low ? " wl-low" : ""}`, run: () => { if (wlHas(d)) wl.map?.go(d.lat, d.lon); } });
  const more = [...(d.canRing ? [wrButton(d.ringing ? "Stop ringing" : "Ring", () => wlRing(d), `chip-button${d.ringing ? " wl-on" : ""}`)] : []), ...(wlHas(d) ? [wrButton("Directions", () => wlWay(d))] : [])];
  return el("div", { class: "wl-one" }, line, ...(more.length ? [el("div", { class: "wl-more" }, ...more)] : []));
}

// On a phone this opens its navigation app with the way there, as Car mode does.
function wlWay(d) { window.open(`https://www.google.com/maps/dir/?api=1&destination=${d.lat},${d.lon}`, "_blank", "noopener"); }

async function wlRing(d) {
  const on = !d.ringing;
  if (on && !d.mine && !(await confirmDialog({ title: `Ring ${d.name}?`, body: "It's loud, also when the phone is on silent.", button: "Ring" }))) return;
  try {
    await wlPost("ring", { id: d.id, on });
    d.ringing = on;
    toast(on ? `Asked ${d.name} to ring.` : "Asked it to stop.");
  } catch (e) { toast(e.message); }
  if (wlOpen()) wlShow();
}

function wlTo(page) { if (page !== "live") wlLeave(); wl.page = page; wlDraw(); }

// ------------------------------------------------------------- on the map

const wlDot = (d, now) => ({ lat: d.lat, lon: d.lon, label: wlIsOld(d, now) ? `${d.name}, ${wlAge(wlSince(d, now))}` : d.name, size: 20, metres: d.accuracy, cls: `live ${wlIsOld(d, now) ? "old" : d.mine ? "work" : "people"}`, run: () => wl.map?.go(d.lat, d.lon) });
function wlDots(list, now) {
  const dots = list.filter(wlHas).map((d) => wlDot(d, now)), side = $("wl-side");
  if (!side || !dots.length) return side?.replaceChildren(), void (wl.map = null);
  if (wl.map?.isConnected) return wl.map.show({ dots });
  side.replaceChildren(wl.map = wrMap({ dots }));
}
