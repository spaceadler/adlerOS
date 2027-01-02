// The map everything is drawn on: one file of OpenStreetMap on your own
// machine (data/maps), which MapLibre draws in the browser. Both programs are
// loaded with the first map. Where there's no file, or the browser can't draw
// it (no WebGL), everybody who asks here gets null and draws without it.
// Uses $, el, api, toast, openModal, closeModal, winLoad, winSave, bytes.
"use strict";

const MAP_LIGHT = "adleros.map.light"; // the light map, on this device
const mapGl = { now: null, can: null, lib: null, drawn: new Set() };

const mapLight = () => winLoad(MAP_LIGHT, {}).light === true;
const mapLanguage = () => (navigator.language || "en").slice(0, 2).toLowerCase();

// What /api/map says: {file, wrong}. Kept once there's a file, asked again until then.
async function mapAbout(again = false) {
  if (again || !mapGl.now?.file) {
    const { status, body } = await api("/api/map").catch(() => ({ status: 0 }));
    mapGl.now = status === 200 ? body : null;
  }
  return mapGl.now;
}

function mapCan() {
  if (mapGl.can === null) {
    const gl = document.createElement("canvas").getContext("webgl2");
    mapGl.can = Boolean(gl);
    gl?.getExtension("WEBGL_lose_context")?.loseContext?.(); // a browser has only so many
  }
  return mapGl.can;
}

const mapGet = (node) => new Promise((resolve, reject) => {
  node.addEventListener("load", resolve);
  node.addEventListener("error", () => { node.remove(); reject(new Error("couldn't load the map's program")); });
  document.head.append(node);
});
function mapProgram() {
  mapGl.lib ||= (async () => {
    const [lib] = await Promise.all([import("/static/vendor/maplibre.js"), mapGet(el("script", { src: "/static/vendor/pmtiles.js" })), mapGet(el("link", { rel: "stylesheet", href: "/static/vendor/maplibre.css" }))]);
    lib.setWorkerUrl("/static/vendor/maplibre-worker.js");
    lib.addProtocol("pmtiles", new window.pmtiles.Protocol().tile);
    return lib;
  })().catch((e) => { mapGl.lib = null; throw e; });
  return mapGl.lib;
}

// A MapLibre map in `box`, or null. look: mapStyle's. still(): whether it's
// wanted after the wait.
async function mapMake(box, { look = {}, still = () => box.isConnected, ...options } = {}) {
  const about = await mapAbout();
  if (!about?.file || !mapCan()) return null;
  const lib = await mapProgram().catch(() => null);
  if (!lib || !still()) return null;
  // The ones whose page went on to something else.
  for (const m of mapGl.drawn) if (!m.getContainer().isConnected) mapDrop(m);
  try {
    const m = new lib.Map({ container: box, style: mapStyle(about.file, { language: mapLanguage(), ...look }), attributionControl: false, fadeDuration: 0, pixelRatio: Math.min(devicePixelRatio || 1, 2), ...options });
    m.on("error", (e) => console.warn("map:", e.error?.message || e)); // a piece that didn't come: the rest still shows
    mapGl.drawn.add(m);
    return m;
  } catch (e) {
    console.warn("map:", e);
    return null;
  }
}
function mapDrop(m) {
  mapGl.drawn.delete(m);
  try { m?.remove(); } catch { /* its page is gone, and so is it */ }
}

// The ground under a map that moves itself (Places', Trips', Gallery's): it
// only follows. Gives {show(cx, cy, z), light(on)}, or null. The middle is in
// the whole world's 0 to 1, and z counts tiles of 256 as those maps do.
async function mapGround(box) {
  const under = el("div", { class: "map-ground", "aria-hidden": "true" });
  box.prepend(under);
  const m = await mapMake(under, { look: { dark: !mapLight() }, interactive: false, center: [0, 0], zoom: 0 });
  if (!m) { under.remove(); return null; }
  return {
    show(cx, cy, z) { m.jumpTo({ center: [mapTurn(cx) * 360 - 180, (Math.atan(Math.sinh(Math.PI * (1 - 2 * cy))) * 180) / Math.PI], zoom: z - 1 }); },
    light(on) { m.setStyle(mapStyle(mapGl.now.file, { dark: !on, language: mapLanguage() })); },
  };
}
const mapTurn = (x) => ((x % 1) + 1) % 1;
// The least zoom at which the world is as high as the box: MapLibre shows nothing past its ends.
const mapLeast = (high) => Math.max(1, Math.ceil(Math.log2(Math.max(1, high) / 256)));

// ------------------------------------------------------------- without one

// Says how a map gets here. Settings, and the button on a map that has none.
async function mapHow() {
  const about = await mapAbout(true), f = about?.file;
  const done = el("button", { type: "button", class: "button-primary" }, "Done");
  done.addEventListener("click", closeModal);
  const line = (text) => el("code", { class: "map-line" }, text);
  openModal(el("div", { class: "dialog material map-how", role: "dialog", "aria-modal": "true", "aria-label": "The map" }, el("h2", {}, "A map of your own"),
    f ? el("p", {}, `The map in use is ${f.name}, ${bytes(f.size)}, from ${new Date(f.at * 1000).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })}.${mapCan() ? "" : " This browser can't draw it, as it has no WebGL 2."}`)
      : el("p", {}, "Places, Trips, Gallery and Car mode can draw streets from one file on your own machine. Nobody else then sees which places you look at."),
    ...(about?.wrong?.length ? [el("p", { class: "map-wrong" }, `Can't be used: ${about.wrong.join(", ")}. It's either not whole or another kind of file.`)] : []),
    el("p", {}, f ? "For newer streets or another region, run this in adlerOS's folder on the machine it runs on:" : "Run this in adlerOS's folder on the machine it runs on. It says how big the map is and asks before it downloads:"),
    line("agent/get-map.sh switzerland"),
    el("p", {}, "Without a name it lists the regions it knows. Any other box works too, as west,south,east,north:"),
    line("agent/get-map.sh alps 5.5,43.5,16.5,48.5"),
    el("p", { class: "map-small" }, "The map is OpenStreetMap's, cut out of Protomaps' daily file. A small country takes about 1 GB, and a number from 1 to 15 at the end asks for less detail."),
    el("div", { class: "dialog-actions" }, done)));
}
