// The map in Places: your places as dots and a day's way as a line. It draws
// those by itself, on the streets of your own map where there's one
// (map-ground.js). Without it, streets are asked of a map server only once
// you've said so, as it then sees which area you look at.
// Uses el, svg, api, GA_ICONS, GA_TILE, gaTileUrl, gaMercator, drawnScale,
// winLoad, winSave, mapGround, mapAbout, mapHow, mapLight, mapLeast, MAP_LIGHT.
"use strict";

const WR_MAP = "adleros.places.map"; // whether the streets are shown, on this device

const MAP_TONE = ["M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M12 3v2", "M12 19v2", "M3 12h2", "M19 12h2", "m5.6 5.6 1.4 1.4", "m17 17 1.4 1.4", "m5.6 18.4 1.4-1.4", "m17 7 1.4-1.4"];

// dots: [{lat, lon, label, size, cls, run, metres}] (metres: how sure the
// place is, as a circle), path: [[lat, lon]]. What comes back can be told of
// others with .show({dots}), and to go somewhere with .go(lat, lon).
let wrKey = ""; // CARTO's, asked for until there is one
function wrMap({ dots, path = [] }) {
  const at = (p) => { const [x, y] = gaMercator(p[0], p[1]); return { x, y }; };
  const placed = (list) => list.map((d) => ({ ...d, ...at([d.lat, d.lon]) })), way = path.map(at);
  let places = placed(dots);
  const tiles = el("div", { class: "ga-tiles" }), line = svg([]), pins = el("div", { class: "ga-pins" });
  line.classList.add("wr-way");
  line.replaceChildren(document.createElementNS("http://www.w3.org/2000/svg", "polyline"));
  const button = (label, icon, run) => { const b = el("button", { type: "button", class: "ga-vbutton", title: label, "aria-label": label }, svg(GA_ICONS[icon])); b.addEventListener("click", run); return b; };
  const credit = el("div", { class: "ga-map-credit" }, "© OpenStreetMap contributors · © CARTO");
  const streets = el("button", { type: "button" }), own = el("button", { type: "button" }, "Get your own map"), ask = el("div", { class: "wr-streets", hidden: "" }, streets, own);
  const tone = button("Light or dark map", "plus", () => { winSave(MAP_LIGHT, { light: !mapLight() }); map.ground?.light(mapLight()); box.classList.toggle("light", mapLight()); });
  tone.classList.add("map-tone");
  tone.replaceChildren(svg(MAP_TONE));
  tone.hidden = true;
  own.addEventListener("click", () => mapHow());
  streets.addEventListener("click", () => { map.streets = !map.streets; winSave(WR_MAP, { streets: map.streets }); say(); keyed(); });
  const box = el("div", { class: "ga-map wr-map", tabindex: "0", role: "region", "aria-label": "Map" }, tiles, line, pins, el("div", { class: "ga-map-zoom" }, button("Zoom in", "plus", () => zoom(1)), button("Zoom out", "minus", () => zoom(-1)), mapGrow(() => box, soonly)), ask, tone, credit);
  const map = { z: 13, cx: 0.5, cy: 0.5, streets: winLoad(WR_MAP, {}).streets === true, images: new Map(), fitted: false, raf: 0, ground: null, tried: false };
  function soonly() { soon(); }
  const say = () => {
    credit.hidden = !map.streets && !map.ground;
    credit.textContent = map.ground ? "© OpenStreetMap contributors" : "© OpenStreetMap contributors · © CARTO";
    ask.hidden = !map.tried || Boolean(map.ground);
    tone.hidden = !map.ground;
    streets.textContent = map.streets ? "Hide the streets" : "Show the streets";
    streets.title = map.streets ? "" : "They come from CARTO's map server, which then sees which area you look at";
  };
  let ready = Boolean(wrKey);
  // The streets wait for the key: without it CARTO writes "API key required" on them.
  const keyed = async () => {
    if (map.streets && !ready) {
      const { status, body } = await api("/api/places/map-key").catch(() => ({ status: 0 }));
      if (status === 200) wrKey = body.key || "";
      ready = true;
    }
    draw();
  };
  say();
  // Your own map first. Only without it do the streets from CARTO come into question.
  const begin = async () => {
    map.ground = await mapGround(box);
    map.tried = true;
    box.classList.toggle("light", Boolean(map.ground) && mapLight());
    own.hidden = Boolean(map.ground) || Boolean((await mapAbout())?.file);
    say();
    if (!map.ground && map.streets) return keyed();
    draw();
  };

  function fit() {
    const all = way.length ? [...way, ...places] : places;
    if (!all.length || !box.clientWidth) return;
    map.fitted = true;
    const xs = all.map((p) => p.x), ys = all.map((p) => p.y), [x0, x1, y0, y1] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
    map.cx = (x0 + x1) / 2;
    map.cy = (y0 + y1) / 2;
    const room = Math.min((box.clientWidth - 90) / Math.max(x1 - x0, 1e-9), (box.clientHeight - 90) / Math.max(y1 - y0, 1e-9)) / GA_TILE;
    map.z = Math.max(1, Math.min(15, Math.floor(Math.log2(Math.max(room, 2)))));
  }

  function draw() {
    if (!box.isConnected || !box.clientWidth) return;
    if (!map.began) { map.began = true; begin(); }
    if (!map.fitted) fit();
    const w = box.clientWidth, h = box.clientHeight;
    if (map.ground) {
      map.z = Math.max(map.z, mapLeast(h));
      const half = h / 2 / (GA_TILE * 2 ** map.z);
      map.cy = Math.max(half, Math.min(1 - half, map.cy));
      map.ground.show(map.cx, map.cy, map.z);
    }
    const n = 2 ** map.z, world = GA_TILE * n, left = map.cx * world - w / 2, top = map.cy * world - h / 2, keep = new Set();
    if (map.streets && ready && map.tried && !map.ground) for (let ty = Math.max(0, Math.floor(top / GA_TILE)); ty <= Math.min(n - 1, Math.floor((top + h) / GA_TILE)); ty++) for (let tx = Math.floor(left / GA_TILE); tx <= Math.floor((left + w) / GA_TILE); tx++) {
      const id = `${map.z}/${tx}/${ty}`;
      keep.add(id);
      let img = map.images.get(id);
      if (!img) map.images.set(id, img = el("img", { class: "ga-tile-img", src: gaTileUrl(map.z, ((tx % n) + n) % n, ty, wrKey), alt: "", draggable: "false", referrerpolicy: "no-referrer" }));
      img.style.transform = `translate(${Math.round(tx * GA_TILE - left)}px, ${Math.round(ty * GA_TILE - top)}px)`;
      if (!img.isConnected) tiles.append(img);
    }
    for (const [id, img] of map.images) if (!keep.has(id)) { img.remove(); map.images.delete(id); }
    const on = (p) => [Math.round(p.x * world - left), Math.round(p.y * world - top)];
    line.setAttribute("viewBox", `0 0 ${w} ${h}`);
    line.firstChild.setAttribute("points", way.map((p) => on(p).join(",")).join(" "));
    // Names where there's room: the first (the biggest) wins.
    const taken = [];
    const sure = places.filter((p) => p.metres > 0).map((p) => [p, p.metres * 2 ** map.z / (156543 * Math.cos((p.lat * Math.PI) / 180))]).filter(([p, px]) => px > (p.size || 14) / 2 && px < 2 * (w + h));
    pins.replaceChildren(...sure.map(([p, px]) => { const [x, y] = on(p); return el("i", { class: `wr-sure ${p.cls || ""}`, style: `width: ${Math.round(2 * px)}px; height: ${Math.round(2 * px)}px; transform: translate(${x - Math.round(px)}px, ${y - Math.round(px)}px)` }); }), ...places.map((p) => {
      const [x, y] = on(p), size = p.size || 14, wide = Math.min(p.label.length, 24) * 7 + size + 10;
      const free = !taken.some(([a, b, c]) => Math.abs(b - y) < 18 && x < a + c && a < x + wide);
      if (free) taken.push([x, y, wide]);
      const pin = el("button", { type: "button", class: `wr-dot ${p.cls || ""}`, title: p.label, "aria-label": p.label }, el("i", { style: `width: ${size}px; height: ${size}px` }), free ? el("span", { dir: "auto" }, p.label) : "");
      pin.style.transform = `translate(${x - size / 2}px, ${y}px) translateY(-50%)`;
      pin.addEventListener("click", () => p.run?.());
      return pin;
    }));
  }
  const soon = () => { if (!map.raf) map.raf = requestAnimationFrame(() => { map.raf = 0; draw(); }); };

  function zoom(by, px = box.clientWidth / 2, py = box.clientHeight / 2) {
    const z = Math.max(1, Math.min(18, map.z + by)), dx = px - box.clientWidth / 2, dy = py - box.clientHeight / 2, was = GA_TILE * 2 ** map.z, now = GA_TILE * 2 ** z;
    map.cx += dx / was - dx / now; // what's under the pointer stays there
    map.cy += dy / was - dy / now;
    map.z = z;
    draw();
  }
  const down = new Map();
  let apart = 0, wheelAt = 0;
  const between = () => { const [a, b] = [...down.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  box.addEventListener("pointerdown", (e) => {
    if (e.target.closest("button")) return;
    box.setPointerCapture(e.pointerId);
    down.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (down.size === 2) apart = between();
  });
  box.addEventListener("pointermove", (e) => {
    const was = down.get(e.pointerId);
    if (!was) return;
    down.set(e.pointerId, { x: e.clientX, y: e.clientY });
    const k = drawnScale(box);
    if (down.size === 2) {
      const now = between(), by = Math.round(Math.log2(now / Math.max(1, apart)));
      if (by) { const r = box.getBoundingClientRect(), [a, b] = [...down.values()]; apart = now; zoom(by, ((a.x + b.x) / 2 - r.left) / k, ((a.y + b.y) / 2 - r.top) / k); }
      return;
    }
    const world = GA_TILE * 2 ** map.z * k;
    map.cx -= (e.clientX - was.x) / world;
    map.cy = Math.max(0, Math.min(1, map.cy - (e.clientY - was.y) / world));
    soon();
  });
  for (const over of ["pointerup", "pointercancel"]) box.addEventListener(over, (e) => down.delete(e.pointerId));
  box.addEventListener("wheel", (e) => {
    if (e.ctrlKey) return; // Ctrl and the wheel zoom the window itself
    e.preventDefault();
    if (Date.now() - wheelAt < 160) return;
    wheelAt = Date.now();
    const r = box.getBoundingClientRect(), k = drawnScale(box);
    zoom(e.deltaY < 0 ? 1 : -1, (e.clientX - r.left) / k, (e.clientY - r.top) / k);
  }, { passive: false });
  box.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] }[e.key];
    if (e.target !== box || !(step || e.key === "+" || e.key === "-")) return;
    e.preventDefault();
    if (!step) return zoom(e.key === "+" ? 1 : -1);
    map.cx += (step[0] * 80) / (GA_TILE * 2 ** map.z);
    map.cy += (step[1] * 80) / (GA_TILE * 2 ** map.z);
    draw();
  });
  new ResizeObserver(soon).observe(box);
  box.show = (now) => { places = placed(now.dots); soon(); };
  box.go = (lat, lon, z = 15) => { Object.assign(map, { cx: at([lat, lon]).x, cy: at([lat, lon]).y, z: Math.max(map.z, z), fitted: true }); draw(); };
  return box;
}

// The button that lets a map grow over its whole window and go back to its
// place. A stand-in keeps the place meanwhile, and what's in the middle stays
// there, as the map is drawn again at every size on the way.
const MAP_GROW = { big: ["M4 14v6h6", "M20 10V4h-6", "M14 10l6-6", "M4 20l6-6"], small: ["M10 20v-6H4", "M14 4v6h6", "M20 4l-6 6", "M4 20l6-6"] };
const MAP_GROW_MS = 420;
function mapGrow(boxOf, draw) {
  const b = el("button", { type: "button", class: "ga-vbutton map-grow" });
  let hold = null, big = false, moving = null, gone = null;
  const say = () => { b.replaceChildren(svg(big ? MAP_GROW.small : MAP_GROW.big)); b.title = big ? "Make the map small again" : "Make the map as big as the window"; b.setAttribute("aria-label", b.title); b.setAttribute("aria-pressed", String(big)); };
  const px = (r) => Object.fromEntries(Object.entries(r).map(([k, v]) => [k, `${v}px`]));
  // Where something is in the window, in the window's own (zoomed) pixels.
  const within = (sheet, r, k) => { const s = sheet.getBoundingClientRect(); return { left: (r.left - s.left) / k, top: (r.top - s.top) / k, width: r.width / k, height: r.height / k }; };
  const key = (e) => {
    if (e.key !== "Escape" || !big || !boxOf().contains(document.activeElement)) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    toggle();
  };
  function done(box) {
    moving = null;
    if (big) return;
    window.removeEventListener("keydown", key, true);
    gone?.disconnect();
    box.classList.remove("map-big");
    box.removeAttribute("style");
    if (hold.isConnected) hold.replaceWith(box); else box.remove();
    hold = null;
    draw();
  }
  function toggle() {
    const box = boxOf(), sheet = box.closest(".sheet"), k = drawnScale(box);
    if (!sheet) return;
    const from = within(sheet, box.getBoundingClientRect(), k), round = getComputedStyle(box).borderRadius, focused = box.contains(document.activeElement);
    moving?.cancel();
    big = !big;
    if (big && !hold) {
      hold = el("div", { class: `${box.className} map-hold`, "aria-hidden": "true" });
      box.replaceWith(hold);
      box.classList.add("map-big");
      sheet.append(box);
      window.addEventListener("keydown", key, true);
      gone = new ResizeObserver(() => { if (!hold?.isConnected) { big = false; moving?.cancel(); done(box); } }); // its page went on to something else
      gone.observe(hold);
    }
    const bar = sheet.querySelector(":scope > .win-bar"), top = bar?.offsetHeight ? within(sheet, bar.getBoundingClientRect(), k) : null, all = within(sheet, sheet.getBoundingClientRect(), k), at = top ? top.top + top.height : 0;
    const to = big ? { left: 0, top: at, width: all.width, height: all.height - at } : within(sheet, hold.getBoundingClientRect(), k);
    if (big) Object.assign(box.style, { left: "0", top: `${at}px`, width: "auto", height: "auto", right: "0", bottom: "0" });
    say();
    if (focused) (big ? box : b).focus({ preventScroll: true });
    if (!box.animate || matchMedia("(prefers-reduced-motion: reduce)").matches) return done(box);
    const run = moving = box.animate([{ ...px(from), borderRadius: round }, { ...px(to), borderRadius: big ? "0px" : getComputedStyle(hold).borderRadius }], { duration: MAP_GROW_MS, easing: "cubic-bezier(0.32, 0.72, 0, 1)", fill: big ? "none" : "forwards" });
    run.onfinish = () => { if (moving !== run) return; done(box); run.cancel(); };
  }
  b.addEventListener("click", toggle);
  say();
  return b;
}
