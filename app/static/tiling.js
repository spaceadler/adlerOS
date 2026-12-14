// Desktop mode, after Hyprland: windows tile or float (Settings → Window
// layout, each computer its own), ten workspaces, and Alt doing what Super
// does there. Tiling is dwindle's: a new window takes half of the one in
// front, split along its longer side. The animations are in css/windows.css, on
// the same curves. With several screens (screens.js) each screen tiles its
// own windows, and the workspaces switch together or, Settings →
// Workspaces, each screen its own.
// Uses $, el, wm, desktopMode, plateFor, winLoad, winSave, winArea, winApply,
// winRemember, winSnap, winCycle, isOpen, raiseWindow, minimizeWindow,
// toggleMaximize, winActivateTop, toast, openMenu, toggleDrawer,
// openTerminal, toggleFiles, openSettings, confirmLogout, loadCatalog,
// loadSettings, runAction, settings, state, closeWindow, winScreenOf,
// winPlaceScreen, winModeBox, and screens.js's screenRects, screenAt,
// screenBeside, screenFocused, screenOfPointer, scrFocusOn, scrPin,
// workspacesEach.
"use strict";

const TILING_KEY = "adleros.tiling";
const TILE_GAP_OUT = 10;
const TILE_GAP_IN = 5;
const WS_COUNT = 10;
const WS_SLIDE = { duration: 500, easing: "cubic-bezier(0.05, 0.9, 0.1, 1.05)" }; // workspaces, 1, 5, wind
// trees: one per workspace and screen ("3:0"); scr: the screen each tiled
// window is on; on, prevOn: each screen's workspace, when each has its own.
const tiles = { trees: {}, boxes: {}, floating: new Set(), ws: {}, scr: {}, current: 1, previous: 1, on: [], prevOn: [], osdTimer: null, mapOver: false };

function tilingOn() { return desktopMode() && !landOn() && winLoad(TILING_KEY, false) === true; } // not on a phone on its side
// Floating or tiling (kept as false or true; "panorama", from a layout
// adlerOS had for a while, is floating).
function windowLayout() { return winLoad(TILING_KEY, false) === true ? "tiling" : "floating"; }
function setWindowLayout(mode) {
  if (mode === windowLayout()) return;
  winSave(TILING_KEY, mode === "tiling");
  tiles.trees = {};
  for (const id of wm.order) tiles.scr[id] = winPlaceScreen(id); // each tiles on the screen it's on
  winLayout();
  toast(mode === "tiling" ? "Tiling: windows share the screen; Alt+V floats one." : "Floating windows.");
}

function tilesReset() {
  Object.assign(tiles, { trees: {}, boxes: {}, floating: new Set(), ws: {}, scr: {}, current: 1, previous: 1, on: [], prevOn: [] });
  for (const id of wm.windows.keys()) $(id)?.classList.remove("off-ws");
}

// ---------------------------------------------------------- workspaces

// The workspace screen i shows: the one they all show, or its own.
function wsShown(i) { return workspacesEach() ? tiles.on[i] || 1 : tiles.current; }
// The one you're on (the screen you're working on), and the one before.
function wsCurrent() { return wsShown(screenFocused()); }
function wsPrevious() { return workspacesEach() ? tiles.prevOn[screenFocused()] || 1 : tiles.previous; }
function wsOf(id) { return tiles.ws[id] || wsShown(winScreenOf(id)); }
function wsHere(id) { return !desktopMode() || wsOf(id) === wsShown(winScreenOf(id)); }
// A new window: on the screen the pointer is on (where winPlace puts it,
// unless it has a place of its own), on the workspace that screen shows.
function wsClaim(id) {
  tiles.scr[id] = screenOfPointer();
  tiles.ws[id] = wsShown(wm.geometry[id] ? winScreenOf(id) : tiles.scr[id]);
  $(id)?.classList.remove("off-ws");
}
// Moved onto another screen whose workspace is its own: that one's now.
function wsFollow(id, from) {
  const at = winScreenOf(id);
  if (workspacesEach() && at !== from) tiles.ws[id] = wsShown(at);
}
// Each window shown, or not, as its screen's workspace says (the screens
// or Settings → Workspaces changed).
function wsRefresh() {
  if (workspacesEach()) screenRects().forEach((_, i) => { tiles.on[i] ||= tiles.current; }); // a screen come since
  for (const id of wm.windows.keys()) if (isOpen(id)) $(id).classList.toggle("off-ws", !wsHere(id));
}
// Settings → Workspaces changed: each screen starts on the one they all
// showed, or they all show the one you're on.
function wsRegroup() {
  const n = screenRects().length;
  if (workspacesEach()) {
    tiles.on = Array.from({ length: n }, () => tiles.current);
    tiles.prevOn = Array.from({ length: n }, () => tiles.previous);
  } else {
    tiles.current = tiles.on[screenFocused()] || tiles.current;
  }
  tiles.trees = {};
}
const wsWindows = (n, at = null) => [...wm.windows.keys()].filter((id) => isOpen(id) && wsOf(id) === n && (at === null || winScreenOf(id) === at));

// To workspace n: this one's windows slide away, n's slide in (focus, if it
// was one of them, goes to `focus`). Each screen its own: only that
// screen's (the one you're working on, or focus's), sliding a little and
// fading, so none crosses the screen beside it.
function switchWorkspace(n, focus) {
  if (!desktopMode() || n < 1 || n > WS_COUNT) return;
  const each = workspacesEach();
  const at = each ? (focus ? winScreenOf(focus) : screenFocused()) : null;
  const was = each ? wsShown(at) : tiles.current;
  if (n === was) {
    if (focus) raiseWindow(focus, true);
    return;
  }
  const dir = n > was ? 1 : -1;
  const leaving = wsWindows(was, at).filter((id) => id !== focus);
  if (each) {
    tiles.prevOn[at] = was;
    tiles.on[at] = n;
  } else {
    tiles.previous = tiles.current;
    tiles.current = n;
  }
  const far = each ? `${Math.round(screenRects()[at].w / 4)}px` : "100vw";
  const out = (d) => (each ? { translate: `calc(${d} * ${far}) 0`, opacity: 0 } : { translate: `${d * 100}vw 0` });
  for (const id of leaving) {
    $(id).animate([{ translate: "0 0", ...(each ? { opacity: 1 } : {}) }, out(-dir)], WS_SLIDE).onfinish = () => {
      if (!wsHere(id)) $(id).classList.add("off-ws");
    };
  }
  for (const id of wsWindows(n, at)) {
    $(id).classList.remove("off-ws");
    $(id).animate([out(dir), { translate: "0 0", ...(each ? { opacity: 1 } : {}) }], WS_SLIDE);
  }
  winLayout();
  if (focus && isOpen(focus)) raiseWindow(focus, true);
  else winActivateTop();
  wsOsd(at ?? screenFocused());
}

// Hyprland's movetoworkspace: the window goes, and you go with it.
function moveToWorkspace(n) {
  const id = wm.active;
  if (!id || n === wsOf(id)) return;
  tiles.ws[id] = n;
  switchWorkspace(n, id);
}

// A moment's look at all ten, in the bottom right as you change workspace:
// each a small screen with its windows on it (a box, its app's icon in the
// middle), yours outlined in white. Click one to go there; the pointer on
// it keeps it up.
const WS_MAP_W = 420;
const WS_MAP_GAP = 4;
function wsBox(id) {
  const g = wm.geometry[id];
  const tiled = tilingOn() && !tiles.floating.has(id) && !wm.windows.get(id)?.floats && tiles.boxes[id];
  if (tiled) return tiles.boxes[id];
  if (!g) return null;
  return winModeBox(id, g) || g;
}

// On the screen at's corner: its workspaces when each has its own, else
// all of the screens in each small one.
function wsOsd(at = screenFocused()) {
  let map = $("ws-map");
  if (!map) {
    map = el("div", { id: "ws-map", class: "ws-map material", role: "group", "aria-label": "Workspaces" });
    map.addEventListener("pointerenter", () => { tiles.mapOver = true; clearTimeout(tiles.osdTimer); });
    map.addEventListener("pointerleave", () => { tiles.mapOver = false; wsMapAway(); });
    document.body.append(map);
  }
  const each = workspacesEach();
  const areas = screenRects().map((_, i) => winArea(i));
  const area = each ? areas[at] : { x: 0, y: 0, w: Math.max(...areas.map((a) => a.x + a.w)), h: Math.max(...areas.map((a) => a.y + a.h)) };
  scrPin(map, at, { right: 16, bottom: 16 });
  const cellW = (WS_MAP_W - WS_MAP_GAP * (WS_COUNT - 1)) / WS_COUNT;
  const scale = cellW / area.w;
  const px = (v) => `${Math.round(v * scale)}px`;
  const order = [...wm.stack, ...wm.windows.keys()];
  map.replaceChildren(...Array.from({ length: WS_COUNT }, (_, i) => {
    const n = i + 1;
    const cell = el("button", { type: "button", class: `ws-cell${n === wsShown(at) ? " current" : ""}`, "aria-label": `Workspace ${n}`,
      style: `width: ${Math.round(cellW)}px; height: ${Math.round(area.h * scale)}px` }, el("span", { class: "ws-num" }, String(n % 10)));
    cell.addEventListener("click", () => { scrFocusOn(at); switchWorkspace(n); });
    const here = wsWindows(n, each ? at : null).filter((id) => !$(id).classList.contains("minimized") && !$(id).classList.contains("closing"))
      .sort((a, b) => order.indexOf(a) - order.indexOf(b));
    for (const id of here) {
      const b = wsBox(id);
      if (!b) continue;
      const w = wm.windows.get(id);
      const icon = w?.app ? plateFor(w.app) : el("img", { src: `/static/dock/${w?.icon || w?.dock || id}.svg`, alt: "", draggable: "false" });
      cell.append(el("span", { class: `ws-win${wm.active === id ? " active" : ""}`,
        style: `left: ${px(b.x - area.x)}; top: ${px(b.y - area.y)}; width: ${px(b.w)}; height: ${px(b.h)}` }, icon));
    }
    return cell;
  }));
  map.classList.add("shown");
  wsMapAway();
}

function wsMapAway() {
  clearTimeout(tiles.osdTimer);
  tiles.osdTimer = setTimeout(() => { if (!tiles.mapOver) $("ws-map")?.classList.remove("shown"); }, 1200);
}

// --------------------------------------------------------------- tiling

// A tree per workspace: { id } a window, or { split: "h"|"v", ratio, a, b }.
function tileLeaves(node) { return !node ? [] : node.id ? [node.id] : [...tileLeaves(node.a), ...tileLeaves(node.b)]; }
function tilePath(node, id, path = []) {
  if (!node) return null;
  if (node.id) return node.id === id ? path : null;
  return tilePath(node.a, id, [...path, [node, "a"]]) || tilePath(node.b, id, [...path, [node, "b"]]);
}

function tileInsert(tree, id, area) {
  if (!tree) return { id };
  // The window in front (before this one opened), else the last.
  const all = tileLeaves(tree);
  const near = all.includes(wm.active) && wm.active !== id ? wm.active : all[all.length - 1];
  const path = tilePath(tree, near);
  const leaf = path.length ? path[path.length - 1][0][path[path.length - 1][1]] : tree;
  const box = tiles.boxes[near] || area;
  const split = box.w >= box.h ? "h" : "v";
  const old = leaf.id;
  delete leaf.id;
  Object.assign(leaf, { split, ratio: 0.5, a: { id: old }, b: { id } });
  return tree;
}

function tileRemove(tree, id) {
  if (tree.id === id) return null;
  const path = tilePath(tree, id);
  const [parent, side] = path[path.length - 1];
  const sibling = side === "a" ? parent.b : parent.a;
  for (const key of Object.keys(parent)) delete parent[key];
  Object.assign(parent, sibling);
  return tree;
}

function tileArea(i = 0) {
  const a = winArea(i);
  return { x: a.x + TILE_GAP_OUT, y: a.y + TILE_GAP_OUT, w: a.w - TILE_GAP_OUT * 2, h: a.h - TILE_GAP_OUT * 2 };
}

// The screen a tiled window is on, and the tree it's in.
function tileScreen(id) { return Math.min(Number.isInteger(tiles.scr[id]) ? tiles.scr[id] : 0, screenRects().length - 1); }
function tileKey(id) { return `${wsOf(id)}:${tileScreen(id)}`; }
// To screen i (and the workspace it shows, if each has its own).
function tileMoveTo(id, i) {
  tiles.scr[id] = i;
  if (workspacesEach()) tiles.ws[id] = wsShown(i);
  scrFocusOn(i);
}

function tileLay(node, r) {
  node.rect = r;
  if (node.id) {
    tiles.boxes[node.id] = { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.w), h: Math.round(r.h) };
    return;
  }
  const gap = TILE_GAP_IN * 2;
  if (node.split === "h") {
    const w = (r.w - gap) * node.ratio;
    tileLay(node.a, { x: r.x, y: r.y, w, h: r.h });
    tileLay(node.b, { x: r.x + w + gap, y: r.y, w: r.w - w - gap, h: r.h });
  } else {
    const h = (r.h - gap) * node.ratio;
    tileLay(node.a, { x: r.x, y: r.y, w: r.w, h });
    tileLay(node.b, { x: r.x, y: r.y + h + gap, w: r.w, h: r.h - h - gap });
  }
}

function tiledHere(id) {
  const w = wm.windows.get(id);
  return tilingOn() && isOpen(id) && wsOf(id) === wsShown(tileScreen(id)) && !$(id).classList.contains("minimized")
    && !tiles.floating.has(id) && !w?.floats;
}

// The box a tiled window has (winApply), or null: it floats.
function tileBox(id) { return tiledHere(id) ? tiles.boxes[id] || null : null; }

// After anything that changes what's open where: this workspace's tiled
// windows, in their places again.
function winLayout() {
  if (!desktopMode()) return;
  const n = screenRects().length;
  for (let i = 0; i < n; i++) {
    const key = `${wsShown(i)}:${i}`;
    const area = tileArea(i);
    const want = wm.order.filter((id) => tiledHere(id) && tileScreen(id) === i);
    let tree = tiles.trees[key] || null;
    for (const id of tileLeaves(tree)) if (!want.includes(id)) tree = tileRemove(tree, id);
    for (const id of want) {
      if (tileLeaves(tree).includes(id)) continue;
      tree = tileInsert(tree, id, area);
      tileLay(tree, area);
    }
    tiles.trees[key] = tree;
    if (tree) tileLay(tree, area);
  }
  for (const id of wm.windows.keys()) if (isOpen(id)) winApply(id);
}

// A tiled window dropped at (x, y): on another, they swap places; on
// another screen's empty part, it goes there.
function tileDrop(id, x, y) {
  const target = wm.order.find((o) => {
    const b = o !== id && tileBox(o);
    return b && x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h;
  });
  if (target) return tileSwap(id, target);
  const to = screenAt(x + winLeft(), y + winTop());
  if (to !== tileScreen(id)) tileMoveTo(id, to);
}

// Two tiled windows swap places (on two screens: each takes the other's).
function tileSwap(a, b) {
  const leaf = (tree, id) => {
    const p = tilePath(tree, id);
    return !p ? null : p.length ? p[p.length - 1][0][p[p.length - 1][1]] : tree;
  };
  const leafA = leaf(tiles.trees[tileKey(a)], a), leafB = leaf(tiles.trees[tileKey(b)], b);
  if (!leafA || !leafB) return;
  [leafA.id, leafB.id] = [b, a];
  [tiles.scr[a], tiles.scr[b]] = [tiles.scr[b], tiles.scr[a]];
  [tiles.ws[a], tiles.ws[b]] = [tiles.ws[b], tiles.ws[a]];
}

// Alt+V: out of the tiles (centred, its own size) or back in.
function toggleFloating(id) {
  if (!tilingOn()) return toast("Windows float already: Settings → Window layout → Tiling.");
  if (tiles.floating.has(id)) {
    tiles.floating.delete(id);
    tiles.scr[id] = winPlaceScreen(id); // back into the tiles of the screen it's on
  } else {
    tiles.floating.add(id);
    centerWindow(id);
  }
  winLayout();
  raiseWindow(id);
}

function centerWindow(id) {
  const g = wm.geometry[id];
  if (!g || tileBox(id)) return;
  const area = winArea(winScreenOf(id)); // on its screen
  g.mode = "normal";
  g.x = area.x + Math.round((area.w - g.w) / 2);
  g.y = area.y + Math.round((area.h - g.h) / 2);
  winApply(id);
  winRemember();
}

// Alt+U/P/I/O: 30px narrower, wider, shorter, taller. A tiled window moves
// the line it shares with its neighbour.
function resizeActive(dw, dh) {
  const id = wm.active;
  if (!id) return;
  if (tileBox(id)) {
    const path = tilePath(tiles.trees[tileKey(id)], id);
    for (const [axis, d] of [["h", dw], ["v", dh]]) {
      if (!d) continue;
      const step = [...path].reverse().find(([node]) => node.split === axis);
      if (!step) continue;
      const [node, side] = step;
      const size = axis === "h" ? node.rect.w : node.rect.h;
      node.ratio = Math.min(0.9, Math.max(0.1, node.ratio + (side === "a" ? d : -d) / size));
    }
    return winLayout();
  }
  const g = wm.geometry[id];
  if (g.mode !== "normal") {
    const r = $(id).getBoundingClientRect();
    Object.assign(g, { mode: "normal", x: r.left, y: r.top - winTop(), w: r.width, h: r.height });
  }
  g.w += dw;
  g.h += dh;
  winApply(id);
  winRemember();
}

// ------------------------------------------------------------ the keys

// The window nearest in a direction (l, r, u, d) from the one in front.
function windowToward(id, dir) {
  const here = $(id).getBoundingClientRect();
  const cx = here.left + here.width / 2;
  const cy = here.top + here.height / 2;
  let best = null;
  for (const o of wm.order) {
    if (o === id || !isOpen(o) || !wsHere(o) || $(o).classList.contains("minimized")) continue;
    const b = $(o).getBoundingClientRect();
    const dx = b.left + b.width / 2 - cx;
    const dy = b.top + b.height / 2 - cy;
    const sideways = dir === "l" || dir === "r";
    if (!(dir === "l" ? dx < -1 : dir === "r" ? dx > 1 : dir === "u" ? dy < -1 : dy > 1)) continue;
    const score = (sideways ? Math.abs(dx) : Math.abs(dy)) + (sideways ? Math.abs(dy) : Math.abs(dx)) * 2;
    if (!best || score < best.score) best = { id: o, score };
  }
  return best?.id || null;
}

function focusToward(dir) {
  const id = wm.active;
  const next = id ? windowToward(id, dir) : wm.order.find((o) => isOpen(o) && wsHere(o));
  if (next) raiseWindow(next, true);
}

// Alt+Shift+H/J/K/L: a tiled window swaps with its neighbour (none that
// way: to the screen beside, if there's one); a floating one goes to that
// half of the screen (up: all of it; down: its own size), and from a half
// already on that side, to the next screen's other half (from all of it,
// up, to the screen above).
function moveToward(dir) {
  const id = wm.active;
  if (!id) return;
  if (tileBox(id)) {
    const other = windowToward(id, dir);
    if (other && tileBox(other)) tileSwap(id, other);
    else {
      const next = screenBeside(tileScreen(id), dir);
      if (next === null) return;
      tileMoveTo(id, next);
    }
    winLayout();
    return raiseWindow(id, true);
  }
  const g = wm.geometry[id];
  if (dir === "d") {
    g.mode = "normal";
    winApply(id);
    return winRemember();
  }
  const mode = { l: "left", r: "right", u: "max" }[dir];
  const next = g.mode === mode ? screenBeside(winScreenOf(id), dir) : null;
  if (next !== null) {
    const from = winScreenOf(id);
    Object.assign(g, { screen: next, mode: dir === "l" ? "right" : dir === "r" ? "left" : "max" });
    winApply(id);
    wsFollow(id, from);
    scrFocusOn(next);
    return winRemember();
  }
  if (g.mode !== mode) winSnap(id, mode);
}

// Alt+Escape: Hyprland's power menu.
async function powerMenu() {
  const run = async (rowId) => {
    await loadCatalog();
    await loadSettings();
    const row = settings.catalog.rows.find((r) => r.id === rowId);
    if (row) runAction(row);
  };
  const r = { x: innerWidth / 2 - 90, y: innerHeight / 3 };
  openMenu(r.x, r.y, [
    { label: "Log out", run: confirmLogout },
    ...(state.admin ? [{ label: "Restart this machine…", run: () => run("restart") },
      { label: "Shut it down…", run: () => run("shutdown"), destructive: true }] : []),
  ]);
}

function closeActive() {
  if (desktopMode()) return wm.active && wm.windows.get(wm.active)?.close();
  for (const [id, w] of wm.windows) if (isOpen(id) && !w.float) return w.close();
}

// Alt and a key (by where it is: Alt changes what some keys type). Anywhere,
// even in the terminal, since that's what these are for; the window keys
// and workspaces only in desktop mode.
// Like exec alacritty / nautilus: with one open, another (desktop mode).
const openOrNew = (open, again, ids) => () => (desktopMode() && [...ids()].some((id) => isOpen(id)) ? again() : open());
const ALT_KEYS = {
  Space: () => toggleSearch(),
  // (Each wrapped: terminal.js and files.js load after this one.)
  Enter: openOrNew(() => openTerminal(), () => newTerminalWindow(), () => terms.keys()),
  KeyT: openOrNew(() => openTerminal(), () => newTerminalWindow(), () => terms.keys()),
  KeyE: openOrNew(() => openFiles(filesHome()), () => newFilesWindow(), () => fileWins.keys()),
  "Shift+KeyP": () => openSettings("wallpaper"),
  Escape: () => powerMenu(),
  KeyM: () => confirmLogout(),
  KeyW: () => closeActive(),
};
const ALT_WINDOW_KEYS = {
  Tab: () => winCycle(false),
  "Shift+Tab": () => winCycle(true),
  KeyV: () => wm.active && toggleFloating(wm.active),
  KeyF: () => wm.active && toggleMaximize(wm.active),
  KeyC: () => wm.active && centerWindow(wm.active),
  KeyH: () => focusToward("l"),
  KeyL: () => focusToward("r"),
  KeyK: () => focusToward("u"),
  KeyJ: () => focusToward("d"),
  "Shift+KeyH": () => moveToward("l"),
  "Shift+KeyL": () => moveToward("r"),
  "Shift+KeyK": () => moveToward("u"),
  "Shift+KeyJ": () => moveToward("d"),
  KeyN: () => ncToggle(), // the Notification Center (menubar.js)
  KeyU: () => resizeActive(-30, 0),
  KeyP: () => resizeActive(30, 0),
  KeyI: () => resizeActive(0, -30),
  KeyO: () => resizeActive(0, 30),
  KeyS: () => switchWorkspace(Math.min(WS_COUNT, wsCurrent() + 1)),
  KeyA: () => switchWorkspace(Math.max(1, wsCurrent() - 1)),
  KeyD: () => switchWorkspace(wsPrevious()),
};
for (let n = 1; n <= WS_COUNT; n++) {
  ALT_WINDOW_KEYS[`Digit${n % 10}`] = () => switchWorkspace(n);
  ALT_WINDOW_KEYS[`Shift+Digit${n % 10}`] = () => moveToWorkspace(n);
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Alt") document.body.classList.add("alt-held");
  if (!e.altKey || e.ctrlKey || e.metaKey || $("lock")?.hidden === false) return;
  const key = `${e.shiftKey ? "Shift+" : ""}${e.code}`;
  const run = ALT_KEYS[key] || (desktopMode() && ALT_WINDOW_KEYS[key]);
  if (!run) return;
  e.preventDefault();
  e.stopImmediatePropagation();
  run();
}, true);
document.addEventListener("keyup", (e) => { if (e.key === "Alt") document.body.classList.remove("alt-held"); }, true);
window.addEventListener("blur", () => document.body.classList.remove("alt-held"));

// Alt and a drag anywhere on a window moves it (an app's page too: while
// Alt is down a shield covers it, css/windows.css).
document.addEventListener("pointerdown", (e) => {
  if (!e.altKey || e.button !== 0 || !desktopMode()) return;
  const sheet = e.target.closest?.(".sheet");
  if (!sheet || !wm.windows.has(sheet.id) || !isOpen(sheet.id)) return;
  e.stopPropagation();
  winDragStart(e, sheet.id, "move", sheet);
}, true);
