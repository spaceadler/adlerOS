// Drive, in Car mode: your speed in big figures over a map that turns the way
// you drive, the next event, and the people who share with you. It doesn't
// give directions: one button hands that to the phone's navigation app, as
// Navigate does. Where you are comes from this browser and stays in it. The
// browser only gives it on an https address. Without a map (map-ground.js)
// there's the speed, the way you're heading and the next event.
// Uses $, el, svg, api, car, CAR_ICONS, carOn, carNavigate, carNextEvent,
// winLoad, winSave, mapMake, mapDrop, mapProgram, wlAge, wlHas, wlMetres, wrFar.
"use strict";

const HUD_KEY = "adleros.hud"; // mph or km/h, on this device
const HUD_LOST = 10, HUD_PEOPLE = 15000, HUD_OLD = 30 * 60; // seconds without a fix, how often the others are asked about, when they look old
const hud = { on: false, watch: null, timer: 0, others: 0, at: null, map: null, me: null, marks: new Map(), got: null, heard: 0, wake: null, wrong: "", making: false };

// ------------------------------------------------------------- the numbers

// One fix after another: how fast and which way, from the phone where it says
// so, else worked out from the two. Standing still keeps the way you faced.
function hudStep(was, fix) {
  const next = { lat: fix.lat, lon: fix.lon, at: fix.at, sure: fix.sure ?? 0, speed: null, heading: was?.heading ?? null };
  const gone = was ? wlMetres(next, was) : 0, took = was ? (fix.at - was.at) / 1000 : 0;
  if (Number.isFinite(fix.speed) && fix.speed >= 0) next.speed = fix.speed;
  else if (took >= 0.5 && took <= 15 && next.sure <= 50) next.speed = gone / took > 90 ? was.speed : gone / took; // 324 km/h: a jump, not a drive
  if (next.speed !== null && next.speed < 0.8) next.speed = 0;
  if (Number.isFinite(fix.heading) && next.speed > 1) next.heading = fix.heading;
  else if (!Number.isFinite(fix.heading) && took <= 15 && gone > Math.max(8, next.sure / 2)) next.heading = (Math.atan2((next.lon - was.lon) * Math.cos((next.lat * Math.PI) / 180), next.lat - was.lat) * 180 / Math.PI + 360) % 360;
  return next;
}
const hudMph = () => winLoad(HUD_KEY, {}).mph ?? /-(US|GB)$/i.test(navigator.language || "");
const hudSpeed = (metres, mph) => (metres === null ? "–" : String(Math.round(metres * (mph ? 2.236936 : 3.6))));
const hudWay = (deg) => (deg === null ? "" : ["North", "North east", "East", "South east", "South", "South west", "West", "North west"][Math.round(deg / 45) % 8]);
const hudZoom = (speed) => 17 - 2.5 * Math.min(1, (speed || 0) / 36); // the faster, the further ahead

// ------------------------------------------------------------- open and close

function hudOpen() {
  if (hud.on) return;
  Object.assign(hud, { on: true, at: null, wrong: "", got: null, making: false });
  const big = (cls, icon, label, run) => { const b = el("button", { type: "button", class: `hud-button ${cls}` }, svg(icon), el("span", {}, label)); b.addEventListener("click", run); return b; };
  const speed = el("button", { type: "button", class: "hud-speed", id: "hud-speed" }, el("b", { id: "hud-fast" }, "–"), el("span", { id: "hud-unit" }));
  speed.addEventListener("click", () => { winSave(HUD_KEY, { mph: !hudMph() }); hudShow(); });
  const back = big("back", CAR_ICONS.collapse, "Back", hudClose);
  document.body.insertBefore(el("section", { id: "hud", class: "hud", "aria-label": "Drive" },
    el("div", { class: "hud-map", id: "hud-map", "aria-hidden": "true" }),
    el("div", { class: "hud-top" }, el("div", { class: "hud-event", id: "hud-event", hidden: "" }), el("div", { class: "hud-clock", id: "hud-clock" })),
    el("p", { class: "hud-wrong", id: "hud-wrong", role: "status" }),
    el("div", { class: "hud-others", id: "hud-others" }),
    el("div", { class: "hud-low" }, speed, el("div", { class: "hud-way" }, el("i", { class: "hud-needle", id: "hud-needle", hidden: "" }, svg(["M12 3 19 20l-7-4-7 4z"])), el("span", { id: "hud-heading" }))),
    el("div", { class: "hud-buttons" }, big("nav", CAR_ICONS.pin, "Navigate", () => carNavigate()), back),
    el("p", { class: "hud-note" }, "No directions here. Navigate opens your navigation app. ", el("span", { id: "hud-credit", hidden: "" }, "© OpenStreetMap contributors"))), $("modal"));
  back.focus();
  document.addEventListener("visibilitychange", hudAwake);
  document.addEventListener("keydown", hudKey);
  hudAwake();
  hudFind();
  hudShow();
  hudOthers();
  hud.timer = setInterval(hudShow, 1000);
  if (!car.event) carNextEvent().then(hudShow);
}

function hudClose() {
  if (!hud.on) return;
  hud.on = false;
  clearInterval(hud.timer);
  clearTimeout(hud.others);
  if (hud.watch !== null) navigator.geolocation?.clearWatch(hud.watch);
  hud.wake?.release?.().catch?.(() => {});
  document.removeEventListener("visibilitychange", hudAwake);
  document.removeEventListener("keydown", hudKey);
  if (hud.map) mapDrop(hud.map);
  hud.marks.clear();
  Object.assign(hud, { watch: null, wake: null, map: null, me: null, at: null, got: null });
  $("hud")?.remove();
}
function hudKey(e) { if (e.key === "Escape" && $("modal").hidden) hudClose(); }

// The screen stays on. The browser lets go of that when you look at another
// app, so it's asked for again.
async function hudAwake() {
  if (!hud.on || document.visibilityState !== "visible" || !navigator.wakeLock) return;
  const lock = await navigator.wakeLock.request("screen").catch(() => null);
  if (hud.on) hud.wake = lock;
  else lock?.release().catch(() => {});
}

// ------------------------------------------------------------- where you are

function hudFind() {
  if (!window.isSecureContext) { hud.wrong = "A browser only tells where you are on an https address. Open adlerOS at its https name to see your speed and the map."; return; }
  if (!navigator.geolocation) { hud.wrong = "This browser can't tell where you are."; return; }
  hud.wrong = "Looking for your position…";
  hud.watch = navigator.geolocation.watchPosition((p) => {
    if (!hud.on) return;
    const c = p.coords;
    hud.at = hudStep(hud.at, { lat: c.latitude, lon: c.longitude, sure: c.accuracy, speed: c.speed ?? NaN, heading: c.heading ?? NaN, at: Date.now() });
    hud.wrong = "";
    hudShow();
    hudFollow();
  }, (e) => {
    if (e.code === 1) hud.wrong = "This browser wasn't allowed to know where you are. Allow it for this address in its settings.";
    else if (!hud.at) hud.wrong = "No position yet. It takes a moment under a roof.";
    hudShow();
  }, { enableHighAccuracy: true, maximumAge: 1000, timeout: 20000 });
}

function hudShow() {
  if (!hud.on || !$("hud")) return;
  const now = Date.now(), lost = !hud.at || (now - hud.at.at) / 1000 > HUD_LOST, mph = hudMph(), e = car.event;
  $("hud").classList.toggle("lost", lost);
  $("hud-fast").textContent = hudSpeed(lost ? null : hud.at.speed, mph);
  $("hud-unit").textContent = mph ? "mph" : "km/h";
  $("hud-speed").setAttribute("aria-label", `${$("hud-fast").textContent} ${$("hud-unit").textContent}. Press for ${mph ? "km/h" : "mph"}`);
  const way = hud.at?.heading ?? null;
  $("hud-heading").textContent = hudWay(way);
  $("hud-needle").hidden = way === null || Boolean(hud.map); // the map turns instead
  if (way !== null) $("hud-needle").style.transform = `rotate(${Math.round(way)}deg)`;
  $("hud-clock").textContent = new Date(now).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  $("hud-wrong").textContent = hud.wrong || (lost ? "The position was lost. It comes back by itself." : "");
  const soon = e && e.at.getTime() > now, left = soon ? Math.round((e.at.getTime() - now) / 60000) : 0;
  $("hud-event").hidden = !soon;
  if (soon) $("hud-event").replaceChildren(el("b", {}, `${e.at.toDateString() === new Date(now).toDateString() ? "" : `${e.at.toLocaleDateString([], { weekday: "short" })} `}${e.at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}${left < 100 ? `, in ${left} min` : ""}`), el("span", { dir: "auto" }, e.title || "(No title)"), ...(e.location ? [el("small", { dir: "auto" }, String(e.location).split("\n")[0].slice(0, 120))] : []));
  hudPeople();
}

// ------------------------------------------------------------- the map

async function hudFollow() {
  const at = hud.at;
  if (!hud.map && !hud.making) {
    hud.making = true; // tried once: without a map it stays a speedometer
    const m = await mapMake($("hud-map"), { look: { dark: true, tilt: true }, still: () => hud.on && Boolean($("hud-map")), interactive: false, center: [at.lon, at.lat], bearing: at.heading || 0, pitch: 55, zoom: hudZoom(at.speed) });
    if (!m) return;
    if (!hud.on) return mapDrop(m);
    const { Marker } = await mapProgram();
    hud.map = m;
    hud.me = new Marker({ element: el("div", { class: "hud-me" }, svg(["M12 2 20 21l-8-4.5L4 21z"])), rotationAlignment: "map", pitchAlignment: "map" }).setLngLat([at.lon, at.lat]).addTo(m);
    $("hud").classList.add("mapped");
    $("hud-credit").hidden = false;
    hudShow();
  }
  if (!hud.map || !hud.at) return;
  const { lat, lon, heading, speed } = hud.at, high = $("hud-map").clientHeight || 0;
  hud.me.setLngLat([lon, lat]).setRotation(heading || 0);
  // You're low on the screen, so there's more to see ahead.
  hud.map.easeTo({ center: [lon, lat], bearing: heading || 0, pitch: 55, zoom: hudZoom(speed), padding: { top: Math.round(high * 0.35), bottom: 0, left: 0, right: 0 }, duration: motionOK() ? 1000 : 0, easing: (t) => t });
}

// ------------------------------------------------------------- the others

// What Home Assistant last heard of the ones on the live map. Their phones
// aren't asked from here.
async function hudOthers() {
  clearTimeout(hud.others);
  if (!hud.on) return;
  if (!document.hidden) {
    const { status, body } = await api("/api/live").catch(() => ({ status: 0 }));
    if (!hud.on) return;
    if (status === 200) Object.assign(hud, { got: body, heard: Date.now() });
    hudShow();
  }
  hud.others = setTimeout(hudOthers, HUD_PEOPLE);
}

async function hudPeople() {
  const now = hud.got ? hud.got.now + (Date.now() - hud.heard) / 1000 : 0;
  const list = (hud.got?.devices || []).filter((d) => !d.mine && wlHas(d)).map((d) => ({ ...d, since: d.at ? now - d.at : Infinity }));
  const far = (d) => (hud.at ? wrFar(wlMetres(d, hud.at)) : "");
  $("hud-others").replaceChildren(...list.slice(0, 4).map((d) => el("div", { class: `hud-other${d.since > HUD_OLD ? " old" : ""}` }, el("b", { dir: "auto" }, d.name), el("span", {}, [far(d), wlAge(d.since)].filter(Boolean).join(", ")))));
  if (!hud.map) return;
  const { Marker } = await mapProgram();
  if (!hud.map) return;
  for (const [id, mark] of hud.marks) if (!list.some((d) => d.id === id)) { mark.remove(); hud.marks.delete(id); }
  for (const d of list) {
    let mark = hud.marks.get(d.id);
    if (!mark) hud.marks.set(d.id, mark = new Marker({ element: el("div", { class: "hud-mark" }, el("i", {}), el("span", { dir: "auto" }, d.name)) }).setLngLat([d.lon, d.lat]).addTo(hud.map));
    mark.setLngLat([d.lon, d.lat]);
    mark.getElement().classList.toggle("old", d.since > HUD_OLD);
  }
}
