// Several screens, in desktop mode: one browser window stretched over two
// or three monitors is one wide page to the browser, so adlerOS works out
// where each monitor is and makes each a screen of its own: maximize and
// the halves fill that screen, windows tile on each, a new window opens on
// the screen the pointer is on, and each screen has its menu bar, its dock
// and the whole wallpaper. Workspaces switch together, or each screen has
// its own (Settings → Workspaces).
//
// Where the monitors are: what you said in Settings → Screens; else the
// browser's own screen list (Chrome's Window Management API, once you've
// allowed it: asked when you pick "Find them" there); else a guess, from
// how many times the monitor the window is on fits into it (equal monitors
// side by side, or one above the other).
// Uses $, el, wm, winLoad, winSave, desktopMode, landOn, winLayout,
// wsRefresh, sizeDock, magnify, menuFor, openMenu, mbScreens, toast.
"use strict";

const SCREENS_KEY = "adleros.screens"; // "auto", "1", "2", "3" (side by side), "2v" (one above the other)
const WS_EACH_KEY = "adleros.workspaces"; // "together" or "each"
const scr = { list: null, key: "", api: null, pointer: [0, 0], focus: 0, count: 1 };

function screensWanted() { return String(winLoad(SCREENS_KEY, "auto")); }
// Each screen its own workspaces (only with more than one).
function workspacesEach() { return screenRects().length > 1 && winLoad(WS_EACH_KEY, "together") === "each"; }

// The screens, in the page's own pixels ({ x, y, w, h } from its top left),
// left to right and top to bottom. One, the whole page, outside desktop mode.
function screenRects() {
  const key = [innerWidth, innerHeight, desktopMode(), landOn(), screensWanted(), scr.api ? scr.api.screens.length : 0, screenX, screenY].join("|");
  if (scr.list && key === scr.key) return scr.list;
  scr.key = key;
  const whole = [{ x: 0, y: 0, w: innerWidth, h: innerHeight }];
  const want = screensWanted();
  let list = whole;
  if (desktopMode() && !landOn()) {
    if (want === "2" || want === "3") list = scrSplit(Number(want), 1);
    else if (want === "2v") list = scrSplit(1, 2);
    else if (want === "auto") list = scrFromApi() || scrGuess() || whole;
  }
  scr.list = list;
  return list;
}

// cols × rows equal screens.
function scrSplit(cols, rows) {
  const out = [];
  for (let r = 0; r < rows; r++) {
    for (let c = 0; c < cols; c++) {
      const x = Math.round((innerWidth * c) / cols), y = Math.round((innerHeight * r) / rows);
      out.push({ x, y, w: Math.round((innerWidth * (c + 1)) / cols) - x, h: Math.round((innerHeight * (r + 1)) / rows) - y });
    }
  }
  return out;
}

// The browser's own list: each monitor where it meets the page. The page's
// corner on the desktop is the window's, less its frame (its sides' are
// even; the rest is the toolbar, on top). Wayland doesn't tell a page where
// its window is (screenX is 0 there), so on Linux this may only be right
// for a window that starts on the left monitor.
function scrFromApi() {
  const screens = scr.api?.screens;
  if (!screens?.length) return null;
  const side = Math.max(0, (outerWidth - innerWidth) / 2);
  const ox = screenX + side, oy = screenY + Math.max(0, outerHeight - innerHeight - side);
  const out = [];
  for (const s of screens) {
    const x1 = Math.max(s.left, ox), y1 = Math.max(s.top, oy);
    const x2 = Math.min(s.left + s.width, ox + innerWidth), y2 = Math.min(s.top + s.height, oy + innerHeight);
    if (x2 - x1 >= 200 && y2 - y1 >= 200) out.push({ x: Math.round(x1 - ox), y: Math.round(y1 - oy), w: Math.round(x2 - x1), h: Math.round(y2 - y1) });
  }
  if (out.length < 2) return null;
  return out.sort((a, b) => a.y - b.y || a.x - b.x);
}

// A guess: the page is as wide as two (or three) of the monitor it's on, or
// as tall as two: that many, all the same size.
function scrGuess() {
  if (!screen.width || !screen.height) return null;
  const cols = innerWidth >= screen.width * 1.5 ? Math.min(4, Math.round(innerWidth / screen.width)) : 1;
  const rows = innerHeight >= screen.height * 1.5 ? Math.min(2, Math.round(innerHeight / screen.height)) : 1;
  return cols * rows > 1 ? scrSplit(cols, rows) : null;
}

// The screen a point is on (or the nearest).
function screenAt(x, y) {
  const list = screenRects();
  let best = 0, far = Infinity;
  list.forEach((s, i) => {
    const dx = Math.max(s.x - x, 0, x - (s.x + s.w)), dy = Math.max(s.y - y, 0, y - (s.y + s.h));
    if (dx + dy < far) { far = dx + dy; best = i; }
  });
  return best;
}

// The screen most of a box (page pixels) is on.
function screenOf(box) {
  const list = screenRects();
  if (list.length < 2) return 0;
  let best = screenAt(box.x + box.w / 2, box.y + box.h / 2), most = 0;
  list.forEach((s, i) => {
    const w = Math.min(s.x + s.w, box.x + box.w) - Math.max(s.x, box.x);
    const h = Math.min(s.y + s.h, box.y + box.h) - Math.max(s.y, box.y);
    if (w > 0 && h > 0 && w * h > most) { most = w * h; best = i; }
  });
  return best;
}

// The screen beside screen i that way (l, r, u, d), or null.
function screenBeside(i, dir) {
  const list = screenRects();
  const s = list[i];
  if (!s) return null;
  let best = null, far = Infinity;
  list.forEach((o, k) => {
    if (k === i) return;
    const along = dir === "l" ? s.x - (o.x + o.w) : dir === "r" ? o.x - (s.x + s.w) : dir === "u" ? s.y - (o.y + o.h) : o.y - (s.y + s.h);
    const across = dir === "l" || dir === "r" ? Math.min(s.y + s.h, o.y + o.h) - Math.max(s.y, o.y) : Math.min(s.x + s.w, o.x + o.w) - Math.max(s.x, o.x);
    if (along >= -2 && across > 0 && along < far) { far = along; best = k; }
  });
  return best;
}

// The screen you're working on: where you last clicked, or the window you
// last brought forward (Alt+H/L included). Alt+1 to 0 switch its workspace
// when each screen has its own.
function scrFocusOn(i) { scr.focus = i; }
function screenFocused() { return Math.min(scr.focus, screenRects().length - 1); }
document.addEventListener("pointerdown", (e) => { scr.pointer = [e.clientX, e.clientY]; scr.focus = screenAt(e.clientX, e.clientY); }, true);
document.addEventListener("pointermove", (e) => { scr.pointer = [e.clientX, e.clientY]; }, { capture: true, passive: true });
// Where a new window opens: the screen the pointer is on.
function screenOfPointer() { return screenAt(scr.pointer[0], scr.pointer[1]); }

// ------------------------------------------------------- what changes

// The screens changed (the window resized, a monitor came or went, a
// choice in Settings, desktop mode on or off): everything in its place.
function screensChanged() {
  scr.list = null;
  const n = screenRects().length;
  if (n < scr.count && desktopMode()) scrGather();
  scr.count = n;
  const many = n > 1;
  document.body.classList.toggle("screens", many);
  scrWallpaper();
  scrDocks();
  if (typeof mbScreens === "function") mbScreens();
  if (typeof sizeDock === "function") sizeDock();
  if (desktopMode()) {
    if (typeof wsRefresh === "function") wsRefresh();
    winLayout();
  }
}

// A screen gone (a monitor off, the window smaller): the windows that were
// on it come back whole onto the ones left.
function scrGather() {
  const areas = screenRects().map((_, i) => winArea(i));
  const right = Math.max(...areas.map((a) => a.x + a.w)), bottom = Math.max(...areas.map((a) => a.y + a.h));
  for (const [id, g] of Object.entries(wm.geometry)) {
    if (!isOpen(id) || !g || g.mode !== "normal") continue;
    if (g.x + g.w > right) g.x = Math.max(0, right - g.w);
    if (g.y + g.h > bottom) g.y = Math.max(0, bottom - g.h);
  }
}

// Settings → Screens: "Find them" asks the browser for its list of screens
// (it asks you first; Chrome and Edge only, over HTTPS).
function setScreens(v) {
  winSave(SCREENS_KEY, v);
  if (v === "auto") {
    screensAsk().then((ok) => {
      if (!ok && "getScreenDetails" in window) toast("The browser didn't give the screens: adlerOS guesses them from the window's size.");
      screensChanged();
    });
  }
  screensChanged();
}
function setWorkspaces(v) {
  winSave(WS_EACH_KEY, v);
  if (typeof wsRegroup === "function") wsRegroup();
  screensChanged();
}

async function screensAsk() {
  if (scr.api) return true;
  if (!("getScreenDetails" in window) || !window.isSecureContext) return false;
  try {
    scr.api = await window.getScreenDetails();
  } catch {
    return false;
  }
  scr.api.addEventListener("screenschange", screensChanged);
  return true;
}
// At the start, only if it's allowed already: it never asks by itself.
(async () => {
  if (!("getScreenDetails" in window) || !navigator.permissions) return;
  for (const name of ["window-management", "window-placement"]) {
    try {
      if ((await navigator.permissions.query({ name })).state === "granted") {
        if (await screensAsk()) screensChanged();
        return;
      }
    } catch { /* this browser doesn't know that name */ }
  }
})();

// ------------------------------------------------------- the wallpaper

// The whole picture on each screen, not one stretched over them all: the
// wallpaper and each window's blurred glass (which lines up with it) hold a
// part per screen (css/folders.css .wp-screen), the picture fitted to each.
function scrWallpaper() {
  const hosts = [$("wallpaper"), ...document.querySelectorAll(".sheet-wallpaper")];
  for (const host of hosts) if (host) scrPaint(host);
}
function scrPaint(host) {
  const list = screenRects();
  const want = list.length > 1 ? list : [];
  const have = [...host.querySelectorAll(":scope > .wp-screen")];
  while (have.length > want.length) have.pop().remove();
  while (have.length < want.length) {
    const part = el("div", { class: "wp-screen", "aria-hidden": "true" });
    host.append(part);
    have.push(part);
  }
  want.forEach((s, i) => Object.assign(have[i].style, { left: `${s.x}px`, top: `${s.y}px`, width: `${s.w}px`, height: `${s.h}px` }));
}

// ------------------------------------------------------------ the docks

// A dock on each screen: the one dock (home/dock.js) on the first, and on each of
// the others a copy, kept the same as it changes. A click or a right-click
// on a copy is the real dock's, at the copy's place; pins are dragged about
// on the first.
const SCR_DOCK_ATTRS = ["class", "hidden", "aria-label", "href", "src", "title", "inert", "data-app", "data-dock", "data-window"];
const scrDockWatch = new MutationObserver(scrDockSync);

function scrDocks() {
  const main = $("dock");
  if (!main) return;
  const list = screenRects();
  const want = desktopMode() && list.length > 1 ? list.length - 1 : 0;
  const copies = [...document.querySelectorAll(".dock-copy")];
  while (copies.length > want) copies.pop().remove();
  while (copies.length < want) {
    const copy = scrDockCopy();
    (copies.at(-1) || main).after(copy);
    copies.push(copy);
  }
  scrDockRefill();
  const place = (dock, s) => {
    dock.style.left = s ? `${Math.round(s.x + s.w / 2)}px` : "";
    dock.style.bottom = s ? `${Math.round(innerHeight - s.y - s.h + 10)}px` : "";
  };
  place(main, want ? list[0] : null);
  copies.forEach((c, k) => place(c, list[k + 1]));
  scrDockWatch.disconnect();
  if (want) scrDockWatch.observe(main, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: SCR_DOCK_ATTRS });
}

function scrDockCopy() {
  const copy = el("nav", { class: "dock dock-copy", "aria-label": "Dock" });
  const real = (e) => {
    const item = e.target.closest?.(".dock-item");
    return item && copy.contains(item) ? scrNodeAt($("dock"), scrPath(item, copy)) : null;
  };
  copy.addEventListener("click", (e) => {
    const item = real(e);
    if (!item) return;
    e.preventDefault();
    e.stopPropagation();
    item.dispatchEvent(new MouseEvent("click", { bubbles: true, cancelable: true, button: e.button, clientX: e.clientX, clientY: e.clientY,
      ctrlKey: e.ctrlKey, metaKey: e.metaKey, shiftKey: e.shiftKey, altKey: e.altKey }));
  });
  copy.addEventListener("contextmenu", (e) => {
    const item = real(e);
    e.preventDefault();
    e.stopPropagation();
    const items = item && menuFor(item);
    if (items) openMenu(e.clientX, e.clientY, items);
  });
  copy.addEventListener("pointermove", magnify);
  copy.addEventListener("pointerleave", sizeDock);
  return copy;
}

// Every copy made again from the dock.
function scrDockRefill() {
  const main = $("dock");
  for (const copy of document.querySelectorAll(".dock-copy")) {
    copy.className = `${main.className} dock-copy`;
    copy.hidden = main.hidden;
    copy.style.gap = main.style.gap;
    copy.replaceChildren(...[...main.childNodes].map((n) => n.cloneNode(true)));
  }
}

// What changed in the dock, changed in each copy: an item come or gone
// makes them again; a mark, a label or a title only changes that (an icon
// made again would load again, a flash each time a window's title changes).
function scrDockSync(records) {
  const main = $("dock");
  const copies = [...document.querySelectorAll(".dock-copy")];
  if (!main || !copies.length) return;
  if (records.some((r) => r.type === "childList" && r.target === main)) return scrDockRefill();
  for (const r of records) {
    if (r.target === main) {
      if (r.attributeName === "hidden") for (const c of copies) c.hidden = main.hidden;
      if (r.attributeName === "class") for (const c of copies) c.className = `${main.className} dock-copy`;
      continue;
    }
    const path = scrPath(r.target, main);
    if (!path) continue; // gone already
    for (const c of copies) {
      const twin = scrNodeAt(c, path);
      if (!twin) return scrDockRefill();
      if (r.type === "attributes") {
        const v = r.target.getAttribute(r.attributeName);
        if (v === null) twin.removeAttribute(r.attributeName); else twin.setAttribute(r.attributeName, v);
      } else if (r.type === "characterData") twin.data = r.target.data;
      else twin.replaceChildren(...[...r.target.childNodes].map((n) => n.cloneNode(true)));
    }
  }
}

// Where a node is under root, as child numbers; and back.
function scrPath(node, root) {
  const path = [];
  for (let n = node; n !== root; n = n.parentNode) {
    if (!n?.parentNode) return null;
    path.unshift([...n.parentNode.childNodes].indexOf(n));
  }
  return path;
}
function scrNodeAt(root, path) {
  let n = root;
  for (const i of path || []) n = n?.childNodes[i];
  return n || null;
}

// The dock on screen i (for a window going into it, the genie).
function scrDockFor(i) {
  return (i > 0 && document.querySelectorAll(".dock-copy")[i - 1]) || $("dock");
}

// A panel that drops down from the menu bar (Control Center, Notification
// Center, the workspaces' map): on screen i, at its corner.
function scrPin(node, i, { top = null, right = null, bottom = null } = {}) {
  const list = screenRects();
  const s = list.length > 1 ? list[Math.min(i, list.length - 1)] : null;
  node.style.top = s && top !== null ? `${s.y + top}px` : "";
  node.style.right = s && right !== null ? `${innerWidth - s.x - s.w + right}px` : "";
  node.style.bottom = s && bottom !== null ? `${innerHeight - s.y - s.h + bottom}px` : "";
}

// Desktop mode can be on from the start (windows.js): the screens as they are now.
screensChanged();
