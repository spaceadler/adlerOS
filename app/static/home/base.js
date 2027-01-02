// adlerOS, the home screen. Layout, paging and dock behaviour follow umbrelOS's
// desktop (packages/ui/src/modules/desktop); the code is our own.
// Everything is built with DOM calls, never innerHTML, so nothing from the
// catalog can inject markup.
"use strict";

// adlermd is Luna (since 2026-10-24): what this browser kept under its old
// name (the desktop's apps and their places, window sizes, its zoom) moves
// over, once.
try {
  for (const key of Object.keys(localStorage)) {
    if (!key.startsWith("adleros.")) continue;
    const value = localStorage.getItem(key);
    const now = value && value.includes("adlermd") ? value.replace(/adleros:adlermd/g, "adleros:luna").replace(/"adlermd"/g, '"luna"') : value;
    const name = key.includes("adlermd") ? key.replace(/adlermd/g, "luna") : key;
    if (name !== key || now !== value) {
      localStorage.setItem(name, now);
      if (name !== key) localStorage.removeItem(key);
    }
  }
} catch { /* nothing kept here */ }

const $ = (id) => document.getElementById(id);
const REFRESH_MS = 30000;

// Grid geometry per breakpoint: [phone, larger]. Larger screens follow
// umbrelOS's usePager (6×2 apps a page); a phone follows the iPhone's home
// screen (phone.js, ios.css): four across, as many rows as fit, and square
// widgets two app columns wide.
const GEOMETRY = {
  appW: [70, 120],
  appH: [90, 110],
  appXGap: [10, 30],
  appYGap: [6, 12],
  appsPerRowMax: [4, 6],
  rowsMax: [6, 2],
  paddingX: [20, 32],
  widgetH: [null, 150], // a phone's are square
};
// Widget slots above the apps, each two app columns wide (widgets.js).
const WIDGET_SLOTS = 3;
// The dock: icons grow from `size` to `zoomed` as the pointer comes within 150px.
const DOCK = { desktop: { size: 50, zoomed: 80, pad: 12 }, mobile: { size: 48, zoomed: 60, pad: 8 } };

const state = {
  apps: [],
  name: "",
  searchUrl: "https://duckduckgo.com/?q={QUERY}",
  webHere: false, // web searches open in Web instead of at searchUrl
  pageCount: 1,
  page: 0,
  layoutKey: "",
  tiles: new Map(), // app id -> {link, label, plate, warning}
  dock: [], // ids of the apps pinned to the dock, in order
  collections: [], // [{id, name}] from the server, in page order
  order: {}, // collection -> app ids, as you arranged them
  homePages: "kind", // adlerOS's own pages: by kind, or as they were "before" (collections.js)
  homeBefore: false, // whether there's an arrangement to put back (arrange.js)
  builtOn: {}, // an app of adlerOS's -> [{id, name}] of the apps it sits on (catalog/built-on.tsv)
};

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k === "class") node.className = v;
    // A style attribute is "inline style", which the page's CSP refuses; the
    // same set through the element's style is allowed.
    else if (k === "style") node.style.cssText = v;
    else node.setAttribute(k, v);
  }
  node.append(...children);
  return node;
}

function svg(paths, viewBox = "0 0 24 24") {
  const ns = "http://www.w3.org/2000/svg";
  const s = document.createElementNS(ns, "svg");
  s.setAttribute("viewBox", viewBox);
  s.setAttribute("aria-hidden", "true");
  for (const d of paths) {
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", d);
    s.append(p);
  }
  return s;
}

// Where this install's settings are, for a page that asks you to set one: a
// homelab's homelab.env (read as you save it), or standalone adlerOS's .env
// (mounted as one file, so adlerOS sees a change once it restarts).
function settingsFile() { return state.mode === "standalone" ? "adlerOS's settings file (.env)" : "homelab.env"; }
function settingsThen() { return state.mode === "standalone" ? ", and restart adlerOS" : ""; }

async function api(path, options = {}) {
  const response = await fetch(path, { credentials: "same-origin", ...options });
  let body = null;
  try { body = await response.json(); } catch { /* not JSON */ }
  return { status: response.status, body };
}

// ------------------------------------------------------------- motion

// Things that change, changing smoothly: unless the device asks for less
// motion (then they just change).
const motionOK = () => !matchMedia("(prefers-reduced-motion: reduce)").matches;

// A background picture (a cover, blurred; the wallpaper) to another: the new
// one loaded first, then the old one fades away over it. For every page
// that's coloured by what's playing.
function fadeBackground(node, url, ms = 900) {
  if (!node) return;
  const want = url ? `url("${url}")` : "";
  const token = (node.bgToken = (node.bgToken || 0) + 1);
  if ((node.bgWant ?? node.style.backgroundImage) === want) return;
  node.bgWant = want;
  const swap = () => {
    if (node.bgToken !== token) return;
    const before = node.style.backgroundImage;
    if (before === want) return;
    node.style.backgroundImage = want;
    if (!motionOK() || !node.isConnected) return;
    if (!before || before === "none") { // the first: it fades in
      node.animate([{ opacity: 0 }, { opacity: getComputedStyle(node).opacity }], { duration: ms * 0.7, easing: "ease-out" });
      return;
    }
    const old = node.cloneNode(false);
    old.removeAttribute("id");
    old.setAttribute("aria-hidden", "true");
    old.style.backgroundImage = before;
    old.style.pointerEvents = "none";
    node.after(old);
    old.animate([{ opacity: getComputedStyle(node).opacity }, { opacity: 0 }], { duration: ms, easing: "ease-in-out", fill: "forwards" });
    setTimeout(() => old.remove(), ms + 50); // on a timer: never left behind
  };
  const done = () => { swap(); if (node.bgToken === token && node.matches?.(COVER_BGS)) coverLava(node, url ? img : null); };
  if (!url) return done();
  const img = new Image();
  img.onload = img.onerror = done;
  img.src = url;
}
