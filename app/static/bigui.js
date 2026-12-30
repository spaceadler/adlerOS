// Big screens: adlerOS's own apps drawn big, for the car (a finger on a
// phone on a mount: CarPlay) and the TV (a remote from the sofa: tvOS).
//
// Each app (Music, Podcasts, Videos, Live TV, Photos, Books, Calendar, and
// Phone in the car) says what it has as pages: a page has tabs (Music:
// Recently Played, Radio, Playlists, Albums, Artists), or a hero (an album: its
// cover, Play and Shuffle) and sections of items in a list, a grid or a
// shelf (a row across), or a screen of its own (`node`: Phone's keypad). An
// item plays, opens its own page, or shows (a photo). One drawing for both, the
// sizes and the moving about of each mode their own (css/bigui.css .big-car,
// .big-tv): in the car a rail down the side (home, the apps) and what's
// playing along the bottom, and what you pick to hear sends you to the
// car's Now Playing; on the TV tabs along the top, everything reached with
// the arrows (tv.js), Back to go back, and a Now Playing of its own.
// Uses $, el, svg, api, toast, winLoad, winSave, openWindow, closeWindow,
// Music's, Podcasts', Videos', Live TV's (iptv, ltReady, ltGroups, ltTune,
// ltStop), Photos' (gaGet, gaThumb), Books', Calendar's and Phone's
// (dialer.js: dial, phData, phPeople, phCall, phWho, PH_KEYS…) own parts,
// carOn/carShow/carGo (car.js) and tvOn/tvFocusSoon (tv.js).
"use strict";

const big = { built: false, mode: "", app: "", stack: [], gen: 0, timer: null, viewer: null, live: null, videoWatch: null };

const BIG_ICONS = {
  back: ["m15 18-6-6 6-6"], home: ["M3 11l9-8 9 8", "M5 10v10h14V10"],
  play: ["M7 4l13 8-13 8z"], pause: ["M7 4h3v16H7z", "M14 4h3v16h-3z"], next: ["M5 4l10 8-10 8z", "M19 5v14"], prev: ["M19 20 9 12l10-8z", "M5 19V5"],
  shuffle: ["M16 3h5v5", "M4 20 21 3", "M21 16v5h-5", "M15 15l6 6", "M4 4l5 5"],
  back30: ["M3 12a9 9 0 1 0 3-6.7", "M3 4v5h5"], fwd30: ["M21 12a9 9 0 1 1-3-6.7", "M21 4v5h-5"],
  nav: ["M3 11l18-8-8 18-2-8z"], close: ["M18 6 6 18", "M6 6l12 12"],
  heart: ["M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21.2l8.8-8.8a5.5 5.5 0 0 0 0-7.8z"],
  star: ["M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L12 17.4l-5.6 2.9 1.1-6.2L3 9.7l6.2-.9z"],
  zoomIn: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3", "M11 8v6", "M8 11h6"], zoomOut: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3", "M8 11h6"], left: ["m15 18-6-6 6-6"], right: ["m9 18 6-6-6-6"],
};

// The apps drawn big: the app of adlerOS's each one is (own-apps.js: its name
// and icon), and its root page.
const BIG_APPS = {
  music: { icon: "music", root: () => bigMusicRoot() },
  podcasts: { icon: "podcasts", root: () => bigPodsRoot() },
  videos: { icon: "videos", root: () => bigVideosRoot() },
  livetv: { icon: "iptv", root: () => bigLiveRoot() },
  photos: { icon: "gallery", root: () => bigPhotosRoot() },
  books: { icon: "books", root: () => bigBooksRoot() },
  calendar: { icon: "calendar", root: () => bigCalendarRoot() },
  phone: { icon: "phone", root: () => bigPhoneRoot() },
};
for (const a of Object.values(BIG_APPS)) a.name = ownApp(a.icon).name;
const BIG_CAR_APPS = ["phone", "music", "podcasts", "calendar", "photos", "videos", "livetv"];

function bigOn() { return big.built && !$("big").hidden && !$("big").dataset.closing; }

// The big app coming up over the TV's (or the car's) home, and going.
function bigShow() {
  const node = $("big");
  delete node.dataset.closing;
  for (const a of node.getAnimations()) a.cancel();
  const was = node.hidden;
  node.hidden = false;
  if (was && motionOK()) node.animate([{ opacity: 0, transform: "scale(0.985)" }, { opacity: 1, transform: "none" }], { duration: 320, easing: "cubic-bezier(0.2, 0.8, 0.2, 1)" });
}
function bigHide() {
  const node = $("big");
  if (node.hidden) return;
  if (!motionOK()) { node.hidden = true; return; }
  node.dataset.closing = "1";
  const done = () => { if (node.dataset.closing) { node.hidden = true; delete node.dataset.closing; } };
  node.animate([{ opacity: 1 }, { opacity: 0, transform: "scale(1.012)" }], { duration: 220, easing: "ease-in", fill: "forwards" });
  setTimeout(() => { done(); for (const a of node.getAnimations()) a.cancel(); }, 230); // on a timer: even where nothing is drawn
}

// ------------------------------------------------------------- the frame

function bigBuild() {
  if (big.built) return;
  big.built = true;
  const node = el("section", { id: "big", class: "big", hidden: "", "aria-label": "App" },
    el("nav", { class: "big-rail", id: "big-rail", "aria-label": "Apps" }),
    el("div", { class: "big-main", id: "big-main", role: "main" },
      el("header", { class: "big-head", id: "big-head" }),
      el("div", { class: "big-tabs", id: "big-tabs", role: "tablist" }),
      el("div", { class: "big-body", id: "big-body" }),
      el("div", { class: "big-mini", id: "big-mini", hidden: "" })),
    el("div", { class: "big-viewer", id: "big-viewer", hidden: "" }),
    el("div", { class: "big-live", id: "big-live", hidden: "" }));
  $("desktop").after(node);
}

// Opens an app big: `mode` "car" or "tv"; `tab`: on that tab. Music on
// the TV with a song loaded opens at its Now Playing (Back: the library),
// unless `now` is false (a page of it was asked for).
const bigNowEntry = () => ({ page: { title: "Now Playing", nowPlaying: true }, load: null, tab: 0, cache: new Map() });
const bigHasSong = () => typeof muCurrent === "function" && Boolean(muCurrent());
async function bigOpen(app, mode, { tab = 0, now = true } = {}) {
  if (!BIG_APPS[app]) return;
  bigBuild();
  big.mode = mode;
  big.app = app;
  const root = $("big");
  root.className = `big big-${mode}`;
  root.dataset.app = app;
  bigShow();
  bigViewerClose();
  bigLiveClose();
  bigRail();
  big.stack = [{ page: null, load: BIG_APPS[app].root, tab, cache: new Map() }];
  if (now && app === "music" && mode === "tv" && bigHasSong()) big.stack.push(bigNowEntry());
  clearInterval(big.timer);
  big.timer = setInterval(bigTick, 1000);
  await bigDraw();
}

// An app opened at one of its pages (from the TV's feed): Back goes to the
// app's first page.
async function bigOpenPage(app, mode, load) {
  await bigOpen(app, mode, { now: false });
  if (bigOn() && big.app === app) bigPush(load);
}

function bigClose() {
  if (!big.built) return;
  bigHide();
  bigViewerClose();
  bigLiveClose();
  clearInterval(big.timer);
  big.stack = [];
  big.app = "";
  if (big.mode === "tv" && typeof tvFocusSoon === "function") tvFocusSoon();
}

// Back: the page before, else out of the app.
function bigBack() {
  if (!bigOn()) return false;
  if (big.live) { bigLiveClose(); return true; }
  if (big.viewer) { bigViewerClose(); return true; }
  if (big.stack.length > 1) { big.stack.pop(); bigDraw(true); return true; }
  bigClose();
  return true;
}

// Opens a page over this one; `load`: a function giving the page (or a
// promise of it).
// Where this page was scrolled to and what had the focus, to come back to.
function bigRemember(top) {
  if (!top) return;
  top.scroll = $("big-body").scrollTop;
  top.focus = [...$("big-body").querySelectorAll("button")].indexOf(document.activeElement);
}

function bigPush(load) {
  const top = big.stack.at(-1);
  bigRemember(top);
  big.stack.push({ page: null, load, tab: 0, cache: new Map() });
  bigDraw();
}

// The car's rail: home (the car's own screen), the apps, the time.
function bigRail() {
  const rail = $("big-rail");
  if (big.mode !== "car") return rail.replaceChildren();
  const home = el("button", { type: "button", class: "big-rail-home", "aria-label": "Car home" }, svg(BIG_ICONS.home));
  home.addEventListener("click", bigClose);
  rail.replaceChildren(el("div", { class: "big-rail-clock", id: "big-clock" }), home,
    ...BIG_CAR_APPS.map((id) => {
      const b = el("button", { type: "button", class: `big-rail-app${id === big.app ? " on" : ""}`, "aria-label": BIG_APPS[id].name },
        el("img", { src: ownIcon(BIG_APPS[id].icon), alt: "", draggable: "false" }));
      b.addEventListener("click", () => (id === big.app ? (big.stack.length > 1 ? bigOpen(id, "car") : null) : bigOpen(id, "car")));
      return b;
    }));
  bigTick();
}

function bigTick() {
  if (!bigOn()) return;
  const clock = $("big-clock");
  if (clock) clock.textContent = new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  bigMini();
  if (big.stack.at(-1)?.page?.nowPlaying) bigNowUpdate();
}

// ------------------------------------------------------------- drawing

async function bigDraw(restore = false) {
  const top = big.stack.at(-1);
  if (!top) return;
  const gen = ++big.gen;
  const body = $("big-body");
  const tabsBox = $("big-tabs");
  if (!top.page) {
    $("big-head").replaceChildren(bigHeadBack(), el("h1", { class: "big-title" }, top.title || BIG_APPS[big.app].name));
    tabsBox.replaceChildren();
    tabsBox.bigPage = null;
    body.replaceChildren(el("p", { class: "big-loading" }, "Loading…"));
    try { top.page = await top.load(); } catch (e) { top.page = { title: BIG_APPS[big.app].name, empty: e?.message || "It didn't open." }; }
    if (gen !== big.gen) return;
  }
  const page = top.page;
  top.title = page.title;
  $("big-head").replaceChildren(bigHeadBack(), el("div", { class: "big-titles" },
    page.kicker ? el("div", { class: "big-kicker" }, page.kicker) : "", el("h1", { class: "big-title" }, page.title || "")));
  // Tabs: their own pages, each drawn once and kept while you're here.
  let content = page;
  if (page.tabs?.length) {
    // The same tabs: only which is on changes (the focus stays where it is).
    if (tabsBox.bigPage !== page) {
      tabsBox.bigPage = page;
      tabsBox.replaceChildren(...page.tabs.map((t, i) => {
        const b = el("button", { type: "button", role: "tab", class: "big-tab" }, t.label);
        b.addEventListener("click", () => { if (top.tab === i) return; top.tab = i; top.scroll = 0; bigDraw(); });
        // On the TV, as in tvOS: the focus on a tab shows it.
        if (big.mode === "tv") b.addEventListener("focus", () => { if (top.tab !== i) { top.tab = i; top.scroll = 0; bigDraw(); } });
        return b;
      }));
    }
    [...tabsBox.children].forEach((b, i) => { b.classList.toggle("on", i === top.tab); b.setAttribute("aria-selected", String(i === top.tab)); });
    if (big.mode === "tv" && !$("big").contains(document.activeElement)) tabsBox.querySelector(".big-tab.on")?.focus({ preventScroll: true });
    if (!top.cache.has(top.tab)) {
      body.replaceChildren(el("p", { class: "big-loading" }, "Loading…"));
      let got;
      try { got = await page.tabs[top.tab].page(); } catch (e) { got = { empty: e?.message || "It didn't open." }; }
      top.cache.set(top.tab, got);
      if (gen !== big.gen) return;
    }
    content = top.cache.get(top.tab);
  } else { tabsBox.replaceChildren(); tabsBox.bigPage = null; }
  body.replaceChildren(...bigContent(content));
  body.classList.toggle("big-body-now", Boolean(page.nowPlaying)); // sized to fit (css/last.css)
  body.classList.toggle("big-body-fill", Boolean(content.node)); // a screen of its own: the room there is
  body.scrollTop = restore || top.scroll ? top.scroll || 0 : 0;
  if (!page.nowPlaying) (restore ? viewBack : viewFwd)(body);
  else viewIn(body, { dy: 0, ms: 360 });
  bigMini();
  if (page.nowPlaying) bigNowUpdate();
  if (big.mode === "tv") {
    const keep = document.activeElement;
    const back = restore && top.focus >= 0 ? body.querySelectorAll("button")[top.focus] : null;
    if (back) back.focus({ preventScroll: true });
    else if (!$("big").contains(keep) || !keep.isConnected) {
      (tabsBox.querySelector(".big-tab.on") && !top.scroll ? tabsBox.querySelector(".big-tab.on")
        : body.querySelector(".big-now-ctl.primary") || body.querySelector("button, [tabindex='0']"))?.focus({ preventScroll: true });
    }
  }
}

function bigHeadBack() {
  if (big.stack.length <= 1 && big.mode === "car") return "";
  const b = el("button", { type: "button", class: "big-back", "aria-label": big.stack.length > 1 ? "Back" : "Close" }, svg(BIG_ICONS.back));
  b.addEventListener("click", bigBack);
  return b;
}

function bigContent(page) {
  if (page.nowPlaying) return [bigNowPage()];
  if (page.node) return [page.node()];
  const out = [];
  if (page.hero) out.push(bigHero(page.hero));
  for (const s of page.sections || []) if (s.items?.length) out.push(bigSection(s));
  if (!out.length || (!page.hero && !(page.sections || []).some((s) => s.items?.length))) out.push(el("p", { class: "big-empty" }, page.empty || "Nothing here yet."));
  return out;
}

function bigHero(h) {
  const actions = (h.actions || []).map((a) => {
    const b = el("button", { type: "button", class: `big-action${a.primary ? " primary" : ""}` }, a.icon ? svg(a.icon) : "", el("span", {}, a.label));
    b.addEventListener("click", a.run);
    return b;
  });
  return el("div", { class: `big-hero shape-${h.shape || "square"}` },
    h.art ? el("div", { class: "big-hero-art" }, h.art) : "",
    el("div", { class: "big-hero-text" }, h.kicker ? el("div", { class: "big-kicker" }, h.kicker) : "",
      el("h2", {}, h.title || ""), h.sub ? el("p", { class: "big-hero-sub" }, h.sub) : "", h.text ? el("p", { class: "big-hero-about" }, h.text) : "",
      actions.length ? el("div", { class: "big-actions" }, ...actions) : ""));
}

// A long one (all your albums) is drawn 120 at a time, the next as you
// come near the end.
const BIG_CHUNK = 120;
function bigSection(s) {
  const layout = s.layout || "list";
  const make = (it) => (layout === "list" ? bigRow(it) : bigTile(it, s.shape));
  const box = el("div", { class: `big-items ${layout}${s.shape ? ` shape-${s.shape}` : ""}` }, ...s.items.slice(0, BIG_CHUNK).map(make));
  if (s.items.length > BIG_CHUNK && layout !== "shelf") {
    let shown = BIG_CHUNK;
    const more = el("div", { class: "big-more", "aria-hidden": "true" });
    const watch = new IntersectionObserver((seen) => {
      if (!seen.some((e) => e.isIntersecting)) return;
      box.append(...s.items.slice(shown, shown + BIG_CHUNK).map(make));
      shown += BIG_CHUNK;
      if (shown >= s.items.length) { watch.disconnect(); more.remove(); }
    }, { rootMargin: "600px" });
    requestAnimationFrame(() => watch.observe(more));
    return el("section", { class: `big-section ${layout}` }, s.title ? el("h3", { class: "big-section-title" }, s.title) : "", box, more);
  }
  return el("section", { class: `big-section ${layout}` }, s.title ? el("h3", { class: "big-section-title" }, s.title) : "", box);
}

function bigPress(node, it) {
  node.addEventListener("click", () => {
    if (it.page) return bigOn() ? bigPush(it.page) : bigOpenPage(it.app || big.app, carOn() ? "car" : "tv", it.page);
    it.run?.();
  });
  return node;
}

function bigBar(frac) {
  if (!(frac > 0.005)) return "";
  const bar = el("span", { class: "big-progress" }, el("span", {}));
  bar.firstChild.style.width = `${Math.round(Math.min(1, frac) * 100)}%`;
  return bar;
}

// An item's picture: made when it's drawn (a function), or made already.
const bigArt = (it) => (typeof it.art === "function" ? it.art() : it.art);

// `action` ({ icon, label, run }): a button of its own on the row's right
// (Phone's Recents: the row opens who it was, this calls).
function bigRow(it) {
  const row = bigRowButton(it);
  if (!it.action) return row;
  const b = el("button", { type: "button", class: "big-row-action", "aria-label": it.action.label }, svg(it.action.icon));
  b.addEventListener("click", it.action.run);
  return el("div", { class: "big-row-box" }, row, b);
}

function bigRowButton(it) {
  return bigPress(el("button", { type: "button", class: `big-row${it.now ? " now" : ""}` },
    it.lead != null ? el("span", { class: "big-row-lead" }, it.lead) : it.art ? el("span", { class: `big-row-art shape-${it.shape || "square"}` }, bigArt(it) || "") : "",
    el("span", { class: "big-row-text" }, el("span", { class: "big-row-title" }, it.title || ""), it.sub ? el("span", { class: "big-row-sub" }, it.sub) : "", bigBar(it.progress)),
    it.side ? el("span", { class: "big-row-side" }, it.side) : "",
    it.page ? el("span", { class: "big-row-go" }, svg(BIG_ICONS.right)) : ""), it);
}

function bigTile(it, shape) {
  const art = el("span", { class: `big-tile-art shape-${it.shape || shape || "square"}` }, bigArt(it) || "", bigBar(it.progress));
  return bigPress(el("button", { type: "button", class: "big-tile" }, art,
    it.title ? el("span", { class: "big-tile-title" }, it.title) : "", it.sub ? el("span", { class: "big-tile-sub" }, it.sub) : ""), it);
}

// What's playing, along the bottom (the car): a tap goes to the car's own
// Now Playing; its button plays and pauses.
function bigMini() {
  const mini = $("big-mini");
  if (!mini || big.mode !== "car") { if (mini) mini.hidden = true; return; }
  const pods = typeof carPods === "function" && carPods();
  const id = typeof muCurrent === "function" ? muCurrent() : null;
  if (!pods && !id) { mini.hidden = true; return; }
  const s = id ? muSong(id) : null;
  const key = pods ? `p|${pc.np.id}|${pc.np.ep}` : `m|${id}`;
  const paused = pods ? pc.audio.paused : music.audio.paused;
  if (mini.dataset.key !== key) {
    mini.dataset.key = key;
    const n = pods ? pcNow() : null;
    const open = el("button", { type: "button", class: "big-mini-open" },
      el("span", { class: "big-mini-art" }, pods ? pcArt(n.item || pc.byId.get(pc.np.id) || {}, 200) : musicArt(id)),
      el("span", { class: "big-mini-text" }, el("strong", {}, pods ? n.title : s?.title || ""), el("span", {}, pods ? n.sub || "" : s ? muArtists(s) : "")));
    open.addEventListener("click", bigClose);
    const play = el("button", { type: "button", class: "big-mini-play", id: "big-mini-play" });
    play.addEventListener("click", () => { (typeof carPods === "function" && carPods()) ? pcToggle() : musicToggle(); setTimeout(bigMini, 120); });
    mini.replaceChildren(open, play);
  }
  const play = $("big-mini-play");
  if (play.dataset.paused !== String(paused)) {
    play.dataset.paused = String(paused);
    play.replaceChildren(svg(paused ? BIG_ICONS.play : BIG_ICONS.pause));
    play.setAttribute("aria-label", paused ? "Play" : "Pause");
  }
  mini.hidden = false;
}

// Something to hear was picked: in the car, its Now Playing (the car's
// home); on the TV, a Now Playing page.
function bigListen() {
  if (carOn()) { bigClose(); return; }
  const page = bigNowEntry();
  if (bigOn() && big.stack.at(-1)?.page?.nowPlaying) return bigNowUpdate(); // already there
  if (!bigOn()) {
    // From the TV's home: Now Playing on its own; Back goes home.
    bigBuild();
    big.mode = "tv";
    big.app = "music";
    $("big").className = "big big-tv";
    $("big").dataset.app = "music";
    bigShow();
    bigRail();
    big.stack = [page];
    clearInterval(big.timer);
    big.timer = setInterval(bigTick, 1000);
  } else { bigRemember(big.stack.at(-1)); big.stack.push(page); }
  bigDraw().then(bigNowUpdate);
}

function bigNowPage() {
  const ctl = (id, icon, label, run, primary = false) => {
    const b = el("button", { type: "button", class: `big-now-ctl${primary ? " primary" : ""}`, id, "aria-label": label }, svg(icon));
    b.addEventListener("click", () => { run(); setTimeout(bigNowUpdate, 150); });
    return b;
  };
  const pods = () => typeof carPods === "function" && carPods();
  return el("div", { class: "big-now", id: "big-now" }, el("div", { class: "big-now-bg", id: "big-now-bg", "aria-hidden": "true" }),
    el("div", { class: "big-now-art", id: "big-now-art" }),
    el("div", { class: "big-now-text" }, el("div", { class: "big-now-title", id: "big-now-title" }), el("div", { class: "big-now-sub", id: "big-now-sub" }),
      bigNowSeekBar(), el("div", { class: "big-now-times" }, el("span", { id: "big-now-at" }), el("span", { id: "big-now-left" })),
      el("div", { class: "big-now-ctls" },
        ctl("big-now-prev", BIG_ICONS.prev, "Back", () => (pods() ? pcSkip(-30) : musicPrev())),
        ctl("big-now-play", BIG_ICONS.play, "Play", () => (pods() ? pcToggle() : musicToggle()), true),
        ctl("big-now-next", BIG_ICONS.next, "Next", () => (pods() ? pcSkip(30) : musicNext())),
        // The song a favorite (or not), as in Music.
        bigNowFav())),
    el("div", { class: "big-now-lyrics", id: "big-now-lyrics" }));
}

// Where in the song: a bar to seek through. The remote: on it, left and
// right go back and on 10 s (up and down leave it); a pointer: a press or a
// drag anywhere along it.
function bigNowSeekBar() {
  const bar = el("div", { class: "big-now-bar", id: "big-now-seek", role: "slider", tabindex: "0", "aria-label": "Where in it", "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": "0" },
    el("span", { id: "big-now-bar" }), el("i", { class: "big-now-knob", "aria-hidden": "true" }));
  const frac = (e) => { const r = bar.getBoundingClientRect(); return Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)); };
  bar.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    bar.setPointerCapture(e.pointerId);
    bar.classList.add("seeking");
    bigNowSeek(frac(e));
  });
  bar.addEventListener("pointermove", (e) => { if (bar.hasPointerCapture(e.pointerId)) bigNowSeek(frac(e)); });
  const up = () => bar.classList.remove("seeking");
  bar.addEventListener("pointerup", up);
  bar.addEventListener("pointercancel", up);
  return bar;
}
// What's playing and how long it is: a podcast's (in the car), else the song's.
function bigNowLength() {
  const pods = typeof carPods === "function" && carPods();
  if (pods) return { pods, dur: pc.np?.duration || 0, at: pcPos() };
  const d = music.audio.duration;
  return { pods, dur: Number.isFinite(d) ? d : 0, at: music.audio.currentTime || 0 };
}
function bigNowSeek(f) {
  const { pods, dur } = bigNowLength();
  if (!dur) return; // a station: nowhere to go
  if (pods) pcSeek(f * dur); else music.audio.currentTime = f * dur;
  bigNowUpdate();
}
function bigNowSkip(by) {
  const { pods, dur, at } = bigNowLength();
  if (!dur) return;
  const bar = $("big-now-seek");
  bar?.classList.add("seeking");
  clearTimeout(bigNowSkip.timer);
  bigNowSkip.timer = setTimeout(() => bar?.classList.remove("seeking"), 400);
  if (pods) pcSkip(by); else music.audio.currentTime = Math.max(0, Math.min(dur - 0.5, at + by));
  bigNowUpdate();
}

function bigNowFav() {
  const b = el("button", { type: "button", class: "big-now-ctl big-now-fav", id: "big-now-fav", "aria-label": "Add to Favorites", hidden: "" }, svg(BIG_ICONS.heart));
  b.addEventListener("click", () => { const id = muCurrent(); if (id) musicToggleFavorite(id); });
  return b;
}

// The TV's Now Playing: the song's words beside it, the line being sung lit
// and in the middle (synced ones; plain ones just to read).
async function bigLyricsLoad(id) {
  if (big.lyrics?.id === id) return bigLyricsDraw();
  big.lyrics = { id, loading: true, lines: [] };
  bigLyricsDraw();
  const s = id ? muSong(id) : null;
  const r = s?.lyrics && !s.station ? await api(`/api/music/lyrics?id=${encodeURIComponent(id)}`).catch(() => ({ status: 0 })) : { status: 200, body: {} };
  if (big.lyrics?.id !== id) return;
  big.lyrics = r.status === 200 && r.body?.text ? { id, ...musicParseLyrics(r.body.text) } : { id, lines: [] };
  bigLyricsDraw();
}

function bigLyricsDraw() {
  const box = $("big-now-lyrics");
  if (!box) return;
  const l = big.lyrics;
  const now = $("big-now");
  requestAnimationFrame(() => { if (now.isConnected) now.dataset.settled = "1"; });
  // The next song's words on their way: the layout stays as it is (no
  // flicker between two songs with words), the old ones go.
  if (l?.loading) { box.replaceChildren(); return; }
  const has = Boolean(l && l.lines.length);
  box.classList.toggle("synced", Boolean(has && l.synced));
  box.replaceChildren(...(has ? l.lines.map((line, i) => {
    const p = el("p", { class: "big-now-line", "data-i": String(i) }, line.text || "♪");
    if (l.synced) p.addEventListener("click", () => { music.audio.currentTime = Math.max(0, line.t); });
    return p;
  }) : []));
  // With words and without are two layouts: the cover and the song glide
  // from one to the other (not on the page's first drawing).
  const change = () => now.classList.toggle("with-lyrics", has);
  if (now.classList.contains("with-lyrics") === has) change();
  else if (!now.dataset.settled) change();
  else flip([$("big-now-art"), [now.querySelector(".big-now-text"), false]], change);
  if (has) {
    l.at = null;
    bigLyricsFollow(true);
    viewIn(box, { dx: 30, dy: 0, ms: 480 });
  }
}

function bigLyricsFollow(jump = false) {
  const l = big.lyrics, box = $("big-now-lyrics");
  if (!box || !l?.synced || !l.lines.length || l.id !== muCurrent()) return;
  const t = music.audio.currentTime + 0.2;
  let i = -1;
  for (let k = 0; k < l.lines.length && l.lines[k].t <= t; k++) i = k;
  if (i === l.at && jump !== true) return;
  l.at = i;
  box.querySelectorAll(".big-now-line").forEach((n, k) => { n.classList.toggle("past", k < i); n.classList.toggle("now", k === i); });
  const line = box.querySelector(`.big-now-line[data-i="${Math.max(0, i)}"]`);
  if (line) {
    const at = box.scrollTop + line.getBoundingClientRect().top - box.getBoundingClientRect().top;
    const top = at - box.clientHeight / 2 + line.offsetHeight / 2;
    // A jump (a seek) straight there; the next line, a glide.
    box.scrollTo({ top, behavior: jump === true || Math.abs(top - box.scrollTop) > box.clientHeight / 2 ? "auto" : "smooth" });
  }
}
if (typeof music !== "undefined") music.audio.addEventListener("timeupdate", () => { if ($("big-now-lyrics") && bigOn()) bigLyricsFollow(); });

function bigNowUpdate() {
  if (!$("big-now-title")) return;
  const pods = typeof carPods === "function" && carPods();
  const id = typeof muCurrent === "function" ? muCurrent() : null;
  let title = "Nothing playing", sub = "", paused = true, at = 0, dur = 0, art = null, key = "none";
  if (pods) {
    const n = pcNow();
    title = n.title; sub = n.sub || ""; paused = pc.audio.paused; at = pcPos(); dur = pc.np.duration || 0;
    key = `p|${pc.np.id}|${pc.np.ep}`;
    if ($("big-now-art").dataset.key !== key) art = pcArt(n.item || pc.byId.get(pc.np.id) || {}, 600);
  } else if (id) {
    const s = muSong(id);
    title = s?.station && s.now ? s.now : s?.title || ""; sub = s ? (s.station ? s.title : muArtists(s)) : "";
    paused = music.audio.paused; at = music.audio.currentTime || 0; dur = Number.isFinite(music.audio.duration) ? music.audio.duration : 0;
    key = `m|${id}`;
    if ($("big-now-art").dataset.key !== key) art = musicArt(id);
  }
  if ($("big-now-art").dataset.key !== key) {
    $("big-now-art").dataset.key = key;
    $("big-now-art").replaceChildren(art || "");
    // The cover, blurred, behind it all; the words for a song.
    const img = $("big-now-art").querySelector("img");
    fadeBackground($("big-now-bg"), img?.src || "");
    if (!pods && id) bigLyricsLoad(id);
    else { big.lyrics = null; bigLyricsDraw(); }
  }
  $("big-now-title").textContent = title;
  $("big-now-sub").textContent = sub;
  const pct = dur ? Math.min(100, (at / dur) * 100) : 0;
  $("big-now-bar").style.width = `${pct}%`;
  const seek = $("big-now-seek");
  if (seek) {
    seek.style.setProperty("--at", `${pct}%`);
    seek.setAttribute("aria-valuenow", String(Math.round(pct)));
    seek.classList.toggle("fixed", !dur);
  }
  const clock = (t) => { t = Math.max(0, Math.round(t)); const h = Math.floor(t / 3600), m = Math.floor((t % 3600) / 60), s = String(t % 60).padStart(2, "0"); return h ? `${h}:${String(m).padStart(2, "0")}:${s}` : `${m}:${s}`; };
  $("big-now-at").textContent = dur ? clock(at) : "";
  $("big-now-left").textContent = dur ? `-${clock(dur - at)}` : "";
  const play = $("big-now-play");
  if (play.dataset.paused !== String(paused)) { play.dataset.paused = String(paused); play.replaceChildren(svg(paused ? BIG_ICONS.play : BIG_ICONS.pause)); play.setAttribute("aria-label", paused ? "Play" : "Pause"); }
  const fav = $("big-now-fav");
  if (fav) {
    const song = !pods && id && typeof music !== "undefined" && music.songs.has(id);
    fav.hidden = !song;
    if (song && !fav.classList.contains("fav-busy")) {
      const on = music.favorites.has(id);
      fav.classList.toggle("on", on);
      fav.setAttribute("aria-pressed", String(on));
      fav.setAttribute("aria-label", on ? "Remove from Favorites" : "Add to Favorites");
    }
  }
  $("big-now-prev").replaceChildren(svg(pods ? BIG_ICONS.back30 : BIG_ICONS.prev));
  $("big-now-next").replaceChildren(svg(pods ? BIG_ICONS.fwd30 : BIG_ICONS.next));
}

// ------------------------------------------------------------- the photo viewer

// Full screen, one at a time, all of it in sight (its edges at the
// screen's): swiped (or the arrows) to the next, a video plays; the zoom
// button (or a double tap) fills the screen with it, dragged to look
// about; the X (or Back) closes it.
function bigViewerOpen(list, i) {
  big.viewer = { list, i, zoom: false, x: 50, y: 50 };
  const v = $("big-viewer");
  const button = (cls, icon, label, run) => {
    const b = el("button", { type: "button", class: `big-viewer-btn ${cls}`, "aria-label": label }, svg(icon));
    b.addEventListener("click", (e) => { e.stopPropagation(); run(); });
    return b;
  };
  v.replaceChildren(el("div", { class: "big-viewer-stage", id: "big-viewer-stage" }),
    button("close", BIG_ICONS.close, "Close", bigViewerClose),
    button("zoom", BIG_ICONS.zoomIn, "Zoom in", () => bigViewerZoom(!big.viewer.zoom)),
    button("prev", BIG_ICONS.left, "Previous", () => bigViewerStep(-1)),
    button("next", BIG_ICONS.right, "Next", () => bigViewerStep(1)),
    el("div", { class: "big-viewer-count", id: "big-viewer-count" }));
  v.hidden = false;
  // Zoomed, a drag looks about; not zoomed, a swipe goes to the next one.
  let down = null, lastTap = 0;
  v.onpointerdown = (e) => {
    if (e.target.closest(".big-viewer-btn") || e.target.tagName === "VIDEO" && !big.viewer.zoom) { down = null; return; }
    down = { x: e.clientX, y: e.clientY, px: big.viewer.x, py: big.viewer.y };
    if (big.viewer.zoom) v.setPointerCapture?.(e.pointerId);
  };
  v.onpointermove = (e) => {
    if (!down || !big.viewer.zoom) return;
    big.viewer.x = Math.min(100, Math.max(0, down.px - ((e.clientX - down.x) / v.clientWidth) * 150));
    big.viewer.y = Math.min(100, Math.max(0, down.py - ((e.clientY - down.y) / v.clientHeight) * 150));
    bigViewerPlace();
  };
  v.onpointerup = (e) => {
    if (!down) return;
    const dx = e.clientX - down.x, dy = e.clientY - down.y;
    down = null;
    if (Math.abs(dx) < 10 && Math.abs(dy) < 10) {
      if (Date.now() - lastTap < 320) { lastTap = 0; bigViewerZoom(!big.viewer.zoom); } else lastTap = Date.now();
      return;
    }
    if (!big.viewer.zoom && Math.abs(dx) > 50) bigViewerStep(dx < 0 ? 1 : -1);
  };
  bigViewerShow();
  if (big.mode === "tv") v.querySelector(".next")?.focus({ preventScroll: true });
}

function bigViewerShow() {
  const { list, i } = big.viewer;
  const a = list[i];
  const stage = $("big-viewer-stage");
  stage.replaceChildren(a.video
    ? el("video", { src: `/api/gallery/video/${a.id}`, controls: "", autoplay: "", playsinline: "", poster: gaThumb(a.id, "preview") })
    : el("img", { src: gaThumb(a.id, "preview"), alt: "", draggable: "false" }));
  $("big-viewer-count").textContent = `${i + 1} of ${list.length}`;
  // The next one, ready.
  const n = list[i + 1];
  if (n && !n.video) new Image().src = gaThumb(n.id, "preview");
}

function bigViewerStep(dir) {
  if (!big.viewer) return;
  const j = big.viewer.i + dir;
  if (j < 0 || j >= big.viewer.list.length) return;
  big.viewer.i = j;
  bigViewerShow();
  bigViewerZoom(false);
}

// Zoomed: it fills the screen (what's past the edges, dragged into sight).
function bigViewerZoom(on) {
  if (!big.viewer) return;
  big.viewer.zoom = on;
  big.viewer.x = big.viewer.y = 50;
  bigViewerPlace();
  const b = $("big-viewer").querySelector(".zoom");
  b.replaceChildren(svg(on ? BIG_ICONS.zoomOut : BIG_ICONS.zoomIn));
  b.setAttribute("aria-label", on ? "Zoom out" : "Zoom in");
  $("big-viewer").classList.toggle("zoomed", on);
}

function bigViewerPlace() {
  const m = $("big-viewer-stage")?.firstElementChild;
  if (!m) return;
  m.classList.toggle("zoomed", big.viewer.zoom);
  m.style.objectPosition = `${big.viewer.x}% ${big.viewer.y}%`;
}

function bigViewerClose() {
  if (!big.built) return;
  big.viewer = null;
  const v = $("big-viewer");
  v.hidden = true;
  v.replaceChildren();
}

// The TV's keys in the viewer: left and right are the photos. On a channel:
// up and down (Page Up and Down, a remote's channel keys) zap, and any key
// shows what's on (the first Enter only that).
function bigKeys(e) {
  if (big.live) {
    const quiet = $("big-live").classList.contains("quiet");
    bigLiveBanner();
    const step = { ArrowUp: -1, PageUp: -1, ChannelDown: -1, ArrowDown: 1, PageDown: 1, ChannelUp: 1 }[e.key];
    if (step) { bigLiveStep(step); return true; }
    const enter = e.key === "Enter" || e.key === " ";
    return enter && (bigLiveResume() || quiet);
  }
  // On Now Playing's bar: left and right seek.
  if (document.activeElement?.id === "big-now-seek" && (e.key === "ArrowLeft" || e.key === "ArrowRight")) { bigNowSkip(e.key === "ArrowLeft" ? -10 : 10); return true; }
  if (!big.viewer) return false;
  if (e.key === "ArrowLeft" || e.key === "ArrowRight") { bigViewerStep(e.key === "ArrowLeft" ? -1 : 1); return true; }
  return false;
}

// ------------------------------------------------------------- Music

async function bigMusicReady() {
  if (typeof musicBuild === "function") musicBuild();
  if (!music.loaded) await musicLoad();
  if (!music.loaded) throw new Error("Your music didn't load.");
}

const bigCount = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

function bigAlbumItem(a) {
  return { title: a.title, sub: a.artist || "Unknown artist", art: () => musicArt(a.cover), page: () => bigAlbumPage(a) };
}
function bigListItem(p) {
  return { title: p.name, sub: bigCount(p.items.length, "song"), art: () => musicListArt(p), page: () => bigPlaylistPage(p) };
}

// A station from the internet (yours, in Music's Radio): plays at once.
function bigStationItem(x) {
  const id = `station:${x.id}`;
  return { title: x.name, sub: muCurrent() === id && muSong(id)?.now ? muSong(id).now : "Live radio", now: muCurrent() === id,
    art: () => musicStationArt(x.name, muSong(id)?.logo), run: () => { musicPlayStation(x); bigListen(); } };
}
// One made from your library (an artist's, a genre's…): it doesn't run out.
function bigLibraryStationItem(st) {
  return { title: st.label, sub: st.sub, shape: st.round ? "round" : undefined,
    art: () => (st.list ? musicListArt(st.list) : musicArt(st.art, { round: st.round })), run: () => { musicRadio(st); bigListen(); } };
}

// Recently played: Music's own (music/home.js musicRecent), the same everywhere.
function bigMusicRecent() {
  return musicRecent(30).map((r) => (r.kind === "album" ? bigAlbumItem(r.item) : r.kind === "station" ? bigStationItem(r.item) : bigListItem(r.item)));
}

async function bigMusicRoot() {
  await bigMusicReady();
  return { title: "Music", tabs: [
    { label: "Recently Played", page: () => ({
      hero: { title: "Your library", sub: bigCount(music.all.length, "song"), shape: "none",
        actions: [...(big.mode === "tv" && bigHasSong() ? [{ label: "Now Playing", icon: BIG_ICONS.play, primary: true, run: () => bigListen() }] : []),
          { label: "Shuffle all", icon: BIG_ICONS.shuffle, primary: !(big.mode === "tv" && bigHasSong()), run: () => { musicRadio({ kind: "all", label: "Your library" }); bigListen(); } }] },
      sections: [{ layout: big.mode === "tv" ? "shelf" : "grid", items: bigMusicRecent() }], empty: "Play an album, a playlist or a station and it's here." }) },
    // Radio: your stations from the internet, then the ones made from your
    // library. Adding a station is left to Music itself (its Radio).
    { label: "Radio", page: () => ({ sections: [
      { title: "Your stations", layout: big.mode === "tv" ? "shelf" : "grid", items: music.stations.map(bigStationItem) },
      { title: "Made from your library", layout: big.mode === "tv" ? "shelf" : "grid", items: musicStations().map(bigLibraryStationItem) }] }) },
    { label: "Playlists", page: () => ({ sections: [{ layout: "list", items: [...music.playlists].sort((a, b) => (b.mtime || 0) - (a.mtime || 0)).map(bigListItem) }], empty: "No playlists yet." }) },
    { label: "Albums", page: () => ({ sections: [{ layout: "grid", items: [...music.albums.values()].sort((a, b) => muCollator.compare(a.title, b.title)).map(bigAlbumItem) }] }) },
    { label: "Artists", page: () => ({ sections: [{ layout: "list", items: [...music.artists.values()].filter((a) => a.ids.length).sort((a, b) => muCollator.compare(a.name, b.name))
      .map((a) => ({ title: a.name, sub: bigCount(a.ids.length, "song"), shape: "round", art: () => musicArt(a.ids.find((id) => muSong(id)?.cover), { round: true }), page: () => bigArtistPage(a) })) }] }) },
  ] };
}

function bigSongs(ids, from, { numbers = false } = {}) {
  const cur = muCurrent();
  return ids.filter((id) => muSong(id)).map((id, i) => {
    const s = muSong(id);
    return { title: s.title, sub: numbers ? muArtists(s) : [muArtists(s), s.album].filter(Boolean).join(" · "), lead: numbers ? String(s.track || i + 1) : null,
      art: () => numbers ? null : musicArt(id), side: muTime(s.duration), now: id === cur,
      run: () => { musicPlayList(ids, i, { from, shuffle: false }); bigListen(); } };
  });
}

function bigPlayButtons(ids, from) {
  return [{ label: "Play", icon: BIG_ICONS.play, primary: true, run: () => { musicPlayList(ids, 0, { from, shuffle: false }); bigListen(); } },
    { label: "Shuffle", icon: BIG_ICONS.shuffle, run: () => { musicPlayList(ids, -1, { from, shuffle: true }); bigListen(); } }];
}

function bigAlbumPage(a) {
  return { title: a.title, hero: { art: musicArt(a.cover), title: a.title, sub: [a.artist, a.year].filter(Boolean).join(" · "), actions: bigPlayButtons(a.ids, a.title) },
    sections: [{ layout: "list", items: bigSongs(a.ids, a.title, { numbers: true }) }] };
}
function bigPlaylistPage(p) {
  return { title: p.name, hero: { art: musicListArt(p), title: p.name, sub: `${bigCount(p.items.length, "song")}, ${muLength(p.items)}`, actions: bigPlayButtons(p.items, p.name) },
    sections: [{ layout: "list", items: bigSongs(p.items, p.name) }] };
}
function bigArtistPage(a) {
  const albums = [...a.albums].map((k) => music.albums.get(k)).filter(Boolean).sort((x, y) => (y.year || 0) - (x.year || 0));
  const top = [...a.ids].sort((x, y) => (music.plays.counts[y] || 0) - (music.plays.counts[x] || 0)).slice(0, 40);
  return { title: a.name, hero: { art: musicArt(a.ids.find((id) => muSong(id)?.cover), { round: true }), shape: "round", title: a.name, sub: bigCount(a.ids.length, "song"),
    actions: [{ label: "Shuffle", icon: BIG_ICONS.shuffle, primary: true, run: () => { musicPlayList(a.ids, -1, { from: a.name, shuffle: true }); bigListen(); } }] },
  sections: [{ title: "Albums", layout: big.mode === "tv" ? "shelf" : "grid", items: albums.map(bigAlbumItem) }, { title: "Songs", layout: "list", items: bigSongs(top, a.name) }] };
}

// ------------------------------------------------------------- Podcasts

async function bigPodsReady() {
  if (typeof pcBuild === "function") pcBuild();
  if (!pc.loaded) await pcLoad();
  if (!pc.loaded) throw new Error("Your podcasts didn't load.");
}

function bigPodContinue() {
  return pcContinueList().map((x) => {
    const item = pc.byId.get(x.id);
    const d = x.p.d || item.duration || 0;
    return { title: x.ep ? pcEpisodeTitle(x.id, x.ep) || item.title : item.title, sub: x.ep ? item.title : item.author || "", art: () => pcArt(item, 300),
      progress: d ? x.p.t / d : 0, side: d ? `${pcLong(Math.max(0, d - x.p.t))} left` : "",
      run: () => { pcPlay(x.id, x.ep); bigListen(); } };
  });
}

function bigPodItem(item) {
  const st = item.kind === "book" ? pcState(item.id, "", item.duration) : null;
  return { title: item.title, sub: item.kind === "book" ? (st.done ? "Finished" : st.started ? st.text : item.author || "") : bigCount(item.count || 0, "episode"),
    art: () => pcArt(item, 400), progress: st?.started && !st.done ? st.frac : 0, page: () => bigPodPage(item) };
}

async function bigPodsRoot() {
  await bigPodsReady();
  const shows = pc.items.filter((i) => i.kind === "podcast"), books = pc.items.filter((i) => i.kind === "book");
  const by = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
  return { title: "Podcasts", tabs: [
    { label: "Continue", page: () => ({ sections: [{ layout: "list", items: bigPodContinue() }], empty: "Nothing half-heard: start an episode or a book." }) },
    { label: "Recently Played", page: () => ({ sections: [{ layout: big.mode === "tv" ? "shelf" : "grid", items: pcRecent(30).map(bigPodItem) }], empty: "Play an episode or a book and its show is here." }) },
    { label: "New Episodes", page: () => ({ sections: [{ layout: "list", items: pc.episodes.slice(0, 40).map((e) => bigEpisode(e, true)) }], empty: "No new episodes." }) },
    { label: "Shows", page: () => ({ sections: [{ layout: "grid", items: shows.sort((a, b) => by.compare(a.title, b.title)).map(bigPodItem) }], empty: "No podcasts yet." }) },
    { label: "Audiobooks", page: () => ({ sections: [{ layout: "grid", items: books.sort((a, b) => by.compare(a.title, b.title)).map(bigPodItem) }], empty: "No audiobooks yet." }) },
  ] };
}

function bigEpisode(e, show = false) {
  const st = pcState(e.id, e.ep, e.duration);
  const now = pc.np?.id === e.id && pc.np.ep === e.ep;
  return { title: e.title, sub: [pcDate(e.date), show ? e.show || pc.byId.get(e.id)?.title : ""].filter(Boolean).join(" · "),
    art: () => show ? pcArt(pc.byId.get(e.id) || { title: e.show }, 200) : null, side: st.done ? "Played" : st.text, progress: st.started && !st.done ? st.frac : 0, now,
    run: () => { pcPlay(e.id, e.ep); bigListen(); } };
}

async function bigPodPage(item) {
  const d = await pcDetail(item.id).catch(() => null);
  if (item.kind === "book") {
    const st = pcState(item.id, "", item.duration);
    const chapters = d?.chapters || [];
    return { title: item.title, hero: { art: pcArt(item, 600), title: item.title, sub: [item.author, pcLong(item.duration)].filter(Boolean).join(" · "),
      text: st.started ? st.text : "", actions: [{ label: st.started && !st.done ? "Resume" : "Play", icon: BIG_ICONS.play, primary: true, run: () => { pcPlay(item.id, ""); bigListen(); } }] },
    sections: [{ title: chapters.length ? "Chapters" : "", layout: "list", items: chapters.map((c, i) => ({ title: c.title || `Chapter ${i + 1}`, lead: String(i + 1), side: pcTime(c.start),
      run: () => { pcPlay(item.id, "", c.start); bigListen(); } })) }] };
  }
  const eps = (d?.episodes || []).map((e) => ({ ...e, id: item.id }));
  const next = eps.find((e) => { const st = pcState(item.id, e.ep, e.duration); return st.started && !st.done; }) || eps[0];
  return { title: item.title, hero: { art: pcArt(item, 600), title: item.title, sub: [item.author, bigCount(eps.length, "episode")].filter(Boolean).join(" · "),
    actions: next ? [{ label: pcState(item.id, next.ep, next.duration).started ? "Resume" : "Play latest", icon: BIG_ICONS.play, primary: true, run: () => { pcPlay(item.id, next.ep); bigListen(); } }] : [] },
  sections: [{ title: "Episodes", layout: "list", items: eps.map((e) => bigEpisode(e)) }] };
}

// ------------------------------------------------------------- Videos

function bigVideoItem(i, shape) {
  const wide = shape === "wide";
  return { title: i.type === "episode" ? i.series || i.name : i.name, sub: i.type === "episode" ? [vdSub(i), i.name].filter(Boolean).join(" · ") : vdSub(i),
    art: () => vdArt(i, { wide }), shape, progress: i.runtime && i.pos ? i.pos / i.runtime : 0,
    ...(i.type === "series" || i.type === "folder" || i.type === "season" ? { page: () => bigVideoPage(i) } : { run: () => bigPlayVideo(i) }) };
}

// A film plays in Videos' own player, full screen; when it's done (or
// stopped), back here.
function bigPlayVideo(i, queue = null) {
  vdBuild();
  openWindow("videos");
  vdPlay(i, queue ? { queue } : {});
  vdLoad();
  clearInterval(big.videoWatch);
  big.videoWatch = setInterval(() => {
    if (vd.player) return;
    clearInterval(big.videoWatch);
    closeWindow("videos");
    if (big.mode === "tv" && typeof tvFocusSoon === "function") tvFocusSoon();
  }, 500);
}

async function bigVideosRoot() {
  const status = await api("/api/videos/status").then((r) => r.body).catch(() => null);
  if (status?.source === "jellyfin") {
    const h = await api("/api/videos/home").then((r) => (r.status === 200 ? r.body : null)).catch(() => null);
    if (!h) throw new Error("Jellyfin didn't answer.");
    const tabs = [{ label: "Home", page: () => ({
      sections: [{ title: "Continue Watching", layout: big.mode === "tv" ? "shelf" : "grid", shape: "wide", items: h.resume.map((i) => bigVideoItem(i, "wide")) },
        { title: "Up Next", layout: big.mode === "tv" ? "shelf" : "grid", shape: "wide", items: h.next.map((i) => bigVideoItem(i, "wide")) },
        ...h.latest.map((s) => ({ title: `New in ${s.name}`, layout: big.mode === "tv" ? "shelf" : "grid", shape: "poster", items: s.items.map((i) => bigVideoItem(i, "poster")) }))],
      empty: "Nothing in Jellyfin yet." }) },
    ...(h.libraries || []).map((lib) => ({ label: lib.name, page: async () => {
      const got = await api(`/api/videos/library?id=${lib.id}&start=0&sort=name`).then((r) => (r.status === 200 ? r.body : null));
      return { sections: [{ layout: "grid", shape: "poster", items: (got?.items || []).map((i) => bigVideoItem(i, "poster")) }], empty: "Nothing in it yet." };
    } }))];
    return { title: "Videos", tabs };
  }
  const folders = await api("/api/videos/local").then((r) => (r.status === 200 ? r.body.folders : [])).catch(() => []);
  return { title: "Videos", sections: folders.filter((f) => f.items.length).map((f) => ({ title: f.name, layout: "grid", shape: "wide", items: f.items.map((i) => bigVideoItem(i, "wide")) })),
    empty: "Nothing to watch yet: connect Jellyfin in Videos, or put films in Media/Documentaries." };
}

async function bigVideoPage(i) {
  if (i.local) return { title: i.name, sections: [{ layout: "grid", shape: "wide", items: (i.items || []).map((x) => bigVideoItem(x, "wide")) }] };
  const d = await api(`/api/videos/item?id=${i.id}`).then((r) => (r.status === 200 ? r.body : null));
  if (!d) throw new Error("Jellyfin didn't answer.");
  if (d.type === "series") {
    const all = d.seasons.flatMap((s) => s.episodes);
    const next = all.find((e) => e.pos && !e.played) || all.find((e) => !e.played) || all[0];
    return { title: d.name, hero: { art: vdArt(d), shape: "poster", title: d.name, sub: vdSub(d), text: d.overview || "",
      actions: next ? [{ label: next.pos ? `Resume ${vdSub(next).split(" · ").pop()}` : `Play ${vdSub(next).split(" · ").pop()}`, icon: BIG_ICONS.play, primary: true, run: () => bigPlayVideo(next, all) }] : [] },
    sections: d.seasons.map((s) => ({ title: s.name, layout: "list", items: s.episodes.map((e) => ({ title: e.name, sub: [e.episode != null ? `Episode ${e.episode}` : "", vdTime(e.runtime)].filter(Boolean).join(" · "),
      art: () => vdArt(e, { wide: true }), shape: "wide", side: e.played ? "Watched" : "", progress: e.runtime && e.pos ? e.pos / e.runtime : 0, run: () => bigPlayVideo(e, all) })) })) };
  }
  if (d.type === "folder") return { title: d.name, sections: [{ layout: "grid", shape: "poster", items: (d.items || []).map((x) => bigVideoItem(x, "poster")) }] };
  return { title: d.name, hero: { art: vdArt(d), shape: "poster", title: d.name, sub: vdSub(d), text: d.overview || "",
    actions: [{ label: d.pos ? "Resume" : "Play", icon: BIG_ICONS.play, primary: true, run: () => bigPlayVideo(d) }] } };
}

// ------------------------------------------------------------- Photos

function bigPhotoTiles(assets) {
  const list = assets.map((a) => ({ id: a.id, video: a.isImage === false || a.type === "VIDEO" }));
  return assets.map((a, i) => ({ art: () => el("img", { src: gaThumb(a.id), alt: "", loading: "lazy", decoding: "async", draggable: "false" }), shape: "photo",
    run: () => bigViewerOpen(list, i) }));
}

// The newest photos of a timeline (all of them, an album's, your
// favorites): its latest months, up to `max`.
async function bigTimeline(params, max = 240) {
  const q = new URLSearchParams(params).toString();
  const buckets = await gaGet(`buckets?${q}`);
  // As many months as make `max`, asked for together.
  const need = [];
  let n = 0;
  for (const b of buckets) { if (n >= max) break; need.push(b); n += b.count || 0; }
  const got = await Promise.all(need.map((b) => gaGet(`bucket?${q}&timeBucket=${encodeURIComponent(b.timeBucket)}`).catch(() => null)));
  const out = [];
  for (const c of got) if (c) c.id.forEach((id, k) => out.push({ id, isImage: c.isImage[k] }));
  return out.slice(0, max);
}

async function bigPhotosRoot() {
  const status = await gaGet("status").catch(() => null);
  if (!status?.ok) throw new Error("Photos isn't connected to Immich yet: set it up in Photos.");
  return { title: BIG_APPS.photos.name, tabs: [
    { label: "Recent", page: async () => ({ sections: [{ layout: "grid", shape: "photo", items: bigPhotoTiles(await bigTimeline({ visibility: "timeline", order: "desc" })) }] }) },
    { label: "On This Day", page: async () => {
      const year = new Date().getFullYear();
      const mem = (await gaGet("memories").catch(() => [])).filter((m) => m.assets?.length);
      return { sections: mem.map((m) => ({ title: m.data?.year ? `${year - m.data.year} year${year - m.data.year === 1 ? "" : "s"} ago` : "A memory", layout: "grid", shape: "photo",
        items: bigPhotoTiles(m.assets.map((a) => ({ id: a.id, isImage: a.type === "IMAGE" }))) })), empty: "Nothing from this day in other years." };
    } },
    { label: "Albums", page: async () => {
      const albums = [...await gaGet("albums")].sort((a, b) => String(b.endDate || b.updatedAt).localeCompare(String(a.endDate || a.updatedAt)));
      return { sections: [{ layout: "grid", shape: "photo", items: albums.map((al) => ({ title: al.albumName, sub: `${al.assetCount.toLocaleString()} items`,
        art: () => al.albumThumbnailAssetId ? el("img", { src: gaThumb(al.albumThumbnailAssetId), alt: "", loading: "lazy", draggable: "false" }) : "",
        page: async () => ({ title: al.albumName, sections: [{ layout: "grid", shape: "photo", items: bigPhotoTiles(await bigTimeline({ albumId: al.id, order: al.order === "asc" ? "asc" : "desc" })) }], empty: "This album is empty." }) })) }],
      empty: "No albums yet." };
    } },
    { label: "Favorites", page: async () => ({ sections: [{ layout: "grid", shape: "photo", items: bigPhotoTiles(await bigTimeline({ isFavorite: "true", order: "desc" })) }], empty: "No favorites yet." }) },
  ] };
}

// ------------------------------------------------------------- Books (the TV)

function bigBookItem(b) {
  return { title: b.title, sub: b.pct >= 0.995 ? "Finished" : b.pct > 0 ? `${Math.max(1, Math.round(b.pct * 100))}%` : b.author || "", art: () => bkCover(b), shape: "poster",
    progress: b.pct > 0 && b.pct < 0.995 ? b.pct : 0, run: async () => { await openBooks(); bkOpenBook(b.id); if (typeof tvFocusSoon === "function") tvFocusSoon(); } };
}

async function bigBooksRoot() {
  if (typeof bkBuild === "function") bkBuild();
  if (!bk.loaded) await bkLoad();
  const item = bigBookItem;
  const by = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
  const reading = bk.books.filter((b) => b.at && b.pct < 0.995).sort((a, b) => b.at - a.at);
  return { title: "Books", tabs: [
    { label: "Reading Now", page: () => ({ sections: [{ title: "Continue Reading", layout: "shelf", shape: "poster", items: reading.map(item) },
      { title: "Recently Added", layout: "shelf", shape: "poster", items: [...bk.books].sort((a, b) => b.added - a.added).slice(0, 20).map(item) }], empty: "No books yet." }) },
    { label: "All Books", page: () => ({ sections: [{ layout: "grid", shape: "poster", items: [...bk.books].sort((a, b) => by.compare(a.title, b.title)).map(item) }], empty: "No books yet." }) },
  ] };
}

// ------------------------------------------------------------- Calendar

async function bigEvents(days) {
  const ymd = (d) => d.toLocaleDateString("sv-SE");
  const from = new Date(), to = new Date(Date.now() + days * 86400000);
  const q = new URLSearchParams({ from: ymd(from), to: ymd(to), tz: Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC" });
  const r = await api(`/api/calendar/events?${q}`);
  if (r.status === 409) throw new Error("Calendar isn't set up yet: connect it in Calendar.");
  if (r.status !== 200) throw new Error("Can't reach your calendar.");
  const at = (e) => (e.allDay ? new Date(`${e.start}T00:00`) : new Date(e.start));
  const end = (e) => (e.allDay ? new Date(`${e.end || e.start}T00:00`).getTime() + (e.end ? 0 : 86400000) : new Date(e.end || e.start).getTime());
  return (r.body.events || []).filter((e) => end(e) > Date.now()).map((e) => ({ ...e, at: at(e) })).sort((a, b) => a.at - b.at);
}

function bigDayName(d) {
  const today = new Date(); today.setHours(0, 0, 0, 0);
  const day = new Date(d); day.setHours(0, 0, 0, 0);
  const n = Math.round((day - today) / 86400000);
  return n <= 0 ? "Today" : n === 1 ? "Tomorrow" : day.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" });
}

function bigEventItem(e) {
  const time = e.allDay ? "All day" : e.at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return { title: e.title || "(No title)", sub: e.location || "", lead: time, page: () => bigEventPage(e) };
}

function bigEventPage(e) {
  const when = e.allDay ? `${bigDayName(e.at)}, all day` : `${bigDayName(e.at)}, ${e.at.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}${e.end ? `–${new Date(e.end).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}` : ""}`;
  const actions = e.location && big.mode === "car" ? [{ label: "Navigate there", icon: BIG_ICONS.nav, primary: true, run: () => carGo(e.location) }] : [];
  return { title: e.title || "(No title)", hero: { shape: "none", kicker: when, title: e.title || "(No title)", sub: e.location || "", text: e.notes || "", actions } };
}

async function bigCalendarRoot() {
  const events = await bigEvents(14);
  const byDay = new Map();
  for (const e of events) {
    const k = bigDayName(e.at);
    if (!byDay.has(k)) byDay.set(k, []);
    byDay.get(k).push(e);
  }
  const today = events.filter((e) => bigDayName(e.at) === "Today");
  return { title: "Calendar", tabs: [
    { label: "Today", page: () => ({ sections: [{ layout: "list", items: today.map(bigEventItem) }], empty: "Nothing else today." }) },
    { label: "Coming Up", page: () => ({ sections: [...byDay].map(([day, list]) => ({ title: day, layout: "list", items: list.map(bigEventItem) })), empty: "Nothing in the next two weeks." }) },
  ] };
}

// --------------------------------------------------------------- Phone

// In the car, after CarPlay's Phone: Favorites as faces to tap (Android
// Auto's way: one big target each), Recents (a tap opens who it was, the
// green button on the right calls, as an iPhone's), Contacts by letter (a
// person: their numbers), and the Keypad, the number and the call button
// beside the keys. A call goes to the phone itself (dialer.js phCall: a tel: link; an
// iPhone asks "Call …?", then CarPlay or the car has it), and is in Recents
// on every device. Nothing here changes your favorites or contacts: that's
// for Phone on the home screen, parked.

const BIG_PHONE_TABS = { favorites: 0, recents: 1, contacts: 2, keypad: 3 };

// Their photo, else their initials on a colour of their own.
function bigPhoneFace(id, name) {
  const c = id != null ? (dial.people || []).find((x) => x.id === id) : null;
  if (c?.photo) return el("img", { src: `/api/contacts/card-photo?id=${encodeURIComponent(c.id)}`, alt: "", loading: "lazy", decoding: "async", draggable: "false" });
  const face = el("span", { class: "big-face" }, /\p{L}/u.test(name || "") ? initials(name) : "#");
  face.style.setProperty("--face-hue", String(hue(name || "#")));
  return face;
}

const bigPhoneType = (type) => PH_TYPES[type] || type || "phone";

function bigPhoneCall(number, name) {
  phCall(number, name);
  // Recents again the next time it's shown (now, if it is).
  const root = big.app === "phone" ? big.stack[0] : null;
  if (!root) return;
  root.cache.delete(BIG_PHONE_TABS.recents);
  if (big.stack.length === 1 && root.tab === BIG_PHONE_TABS.recents) bigDraw(true);
}

function bigPhoneWhen(at) {
  const t = new Date(at), today = new Date();
  if (t.toDateString() === today.toDateString()) return t.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
  const days = Math.round((new Date(today.toDateString()) - new Date(t.toDateString())) / 86400000);
  return days === 1 ? "Yesterday" : days < 7 ? t.toLocaleDateString([], { weekday: "short" }) : t.toLocaleDateString([], { day: "numeric", month: "short" });
}

async function bigPhoneRoot() {
  await phPeople();
  return { title: "Phone", tabs: [
    { label: "Favorites", page: () => ({ sections: [{ layout: "grid", shape: "round", items: phData().favorites.map((f) => ({
      title: f.name, sub: bigPhoneType(f.type), shape: "round", art: () => bigPhoneFace(f.id, f.name), run: () => bigPhoneCall(f.number, f.name) })) }],
      empty: "No favorites yet. The star beside a number in Phone (on the home screen, parked) puts it here." }) },
    { label: "Recents", page: () => ({ sections: [{ layout: "list", items: phData().recents.slice(0, 60).map((r) => {
      const who = phWho(r.number);
      const name = who?.name || r.name || "";
      const person = who ? (dial.people || []).find((c) => c.id === who.id) : null;
      return { title: name || r.number, sub: name ? bigPhoneType(who?.type) : "", side: bigPhoneWhen(r.at), shape: "round",
        art: () => bigPhoneFace(who?.id, name || r.number),
        page: () => (person ? bigPhonePerson(person) : bigPhoneNumber(r.number, name)),
        action: { icon: PH_ICONS.call, label: `Call ${name || r.number}`, run: () => bigPhoneCall(r.number, name) } };
    }) }], empty: "No calls yet. The ones made from adlerOS show here (your phone's own list is the phone's)." }) },
    { label: "Contacts", page: () => bigPhoneContacts() },
    { label: "Keypad", page: () => ({ node: bigPhoneKeypad }) },
  ] };
}

// Everyone with a number, under their letter. A tap opens them (a call is
// never one slip of the finger away in a list going by).
function bigPhoneContacts() {
  const people = dial.people || [];
  const byLetter = new Map();
  for (const c of people) {
    const l = /\p{L}/u.test(c.name[0] || "") ? c.name[0].toUpperCase() : "#";
    if (!byLetter.has(l)) byLetter.set(l, []);
    byLetter.get(l).push(c);
  }
  return { sections: [...byLetter].map(([l, list]) => ({ title: l, layout: "list", items: list.map((c) => ({
    title: c.name, sub: c.phones.length > 1 ? `${c.phones.length} numbers` : bigPhoneType(c.phones[0]?.type), shape: "round",
    art: () => bigPhoneFace(c.id, c.name), page: () => bigPhonePerson(c) })) })),
  empty: "No one with a number yet: Phone calls the people in your address book (Contacts)." };
}

function bigPhonePerson(c) {
  return { title: c.name,
    hero: { title: c.name, sub: c.company || "", shape: "round", art: bigPhoneFace(c.id, c.name),
      actions: c.phones[0] ? [{ label: c.phones.length > 1 ? `Call ${bigPhoneType(c.phones[0].type)}` : "Call", icon: PH_ICONS.call, primary: true, run: () => bigPhoneCall(c.phones[0].value, c.name) }] : [] },
    sections: [{ layout: "list", items: c.phones.map((p) => ({ title: bigPhoneType(p.type), sub: p.value,
      side: el("span", { class: "big-call-mark" }, svg(PH_ICONS.call)), run: () => bigPhoneCall(p.value, c.name) })) }] };
}

// A number that's no one's in your contacts: it, and Call.
function bigPhoneNumber(number, name) {
  return { title: name || number,
    hero: { title: name || number, sub: name ? number : "Not in your contacts", shape: "round", art: bigPhoneFace(null, name || "#"),
      actions: [{ label: "Call", icon: PH_ICONS.call, primary: true, run: () => bigPhoneCall(number, name) }] },
    sections: [{ layout: "list", items: [{ title: number, sub: "phone",
      side: el("span", { class: "big-call-mark" }, svg(PH_ICONS.call)), run: () => bigPhoneCall(number, name) }] }] };
}

// The keypad: the number (its end, when it's long) and whose it is, the
// call and delete buttons, the keys. The same number as Phone's (dial.typed).
function bigPhoneKeypad() {
  const number = el("div", { class: "big-keypad-number" }, el("span", {}));
  const who = el("div", { class: "big-keypad-who" });
  const del = el("button", { type: "button", class: "big-keypad-del", "aria-label": "Delete" }, svg(PH_ICONS.back));
  const show = () => {
    number.firstChild.textContent = dial.typed;
    number.classList.toggle("long", number.firstChild.offsetWidth > number.clientWidth);
    const w = phWho(dial.typed);
    who.textContent = w ? `${w.name} · ${bigPhoneType(w.type)}` : "";
    del.classList.toggle("on", Boolean(dial.typed));
  };
  const type = (ch) => { if (dial.typed.length < 40) { dial.typed += ch; show(); } };
  const keys = PH_KEYS.map(([digit, letters]) => {
    const b = el("button", { type: "button", class: "big-key", "aria-label": digit }, el("strong", {}, digit), el("span", {}, letters));
    let held = null;
    // Hold 0 for +, as on a phone.
    b.addEventListener("pointerdown", () => { if (digit === "0") held = setTimeout(() => { held = "plus"; type("+"); }, 550); });
    b.addEventListener("click", () => {
      if (held === "plus") { held = null; return; }
      clearTimeout(held);
      held = null;
      type(digit);
    });
    return b;
  });
  let hold = null;
  // Held: all of it.
  del.addEventListener("pointerdown", () => { hold = setTimeout(() => { dial.typed = ""; show(); hold = "all"; }, 600); });
  del.addEventListener("click", () => { if (hold === "all") { hold = null; return; } clearTimeout(hold); dial.typed = dial.typed.slice(0, -1); show(); });
  const call = el("button", { type: "button", class: "big-keypad-call", "aria-label": "Call" }, svg(PH_ICONS.call));
  call.addEventListener("click", () => {
    if (dial.typed) return bigPhoneCall(dial.typed, phWho(dial.typed)?.name || "");
    const last = phData().recents[0]; // as an iPhone: the last number, ready to call
    if (last) { dial.typed = last.number; show(); }
  });
  const node = el("div", { class: "big-keypad" },
    el("div", { class: "big-keypad-show" }, number, who),
    el("div", { class: "big-keypad-keys" }, ...keys),
    el("div", { class: "big-keypad-acts" }, el("span", { "aria-hidden": "true" }), call, del));
  requestAnimationFrame(show);
  return node;
}

// ------------------------------------------------------------- Live TV

// Your channels (iptv.js reads them): Favorites, All Channels, and the
// playlists' groups. A channel plays the whole screen, over the page it was
// picked on: on the TV, Up and Down (Page Up and Down, a remote's channel
// keys) go to the one before or after it in that list; in the car, its
// buttons do (for the passengers). What's on shows along the bottom for a
// few seconds, and again with a key or a tap; Back, or the X, closes it.

function bigChannelArt(c) {
  const initial = () => el("span", { class: "big-channel-initial" }, c.name.slice(0, 2));
  if (!c.logo) return el("span", { class: "big-channel" }, initial());
  const img = el("img", { src: c.logo, alt: "", loading: "lazy", decoding: "async", draggable: "false" });
  img.addEventListener("error", () => img.replaceWith(initial()));
  return el("span", { class: "big-channel" }, img);
}

function bigChannelItem(c, list) {
  return { title: c.name, sub: lgLine(c) || c.group, art: () => bigChannelArt(c), shape: "wide", run: () => bigLivePlay(list, list.indexOf(c)) };
}

async function bigLiveRoot() {
  await ltReady();
  if (!iptv.at) throw new Error(iptv.errors[0] || "Live TV didn't load.");
  if (!iptv.playlists.length && !iptv.vini) throw new Error("No channels yet: add a playlist or connect ViniPlay in Live TV, on the home screen or a computer.");
  if (!iptv.channels.length) throw new Error(iptv.errors.length ? `Couldn't read ${iptv.errors[0]}.` : "Your playlists have no channels.");
  const grid = (list) => ({ sections: [{ layout: "grid", shape: "wide", items: list.map((c) => bigChannelItem(c, list)) }] });
  const favorites = iptv.channels.filter((c) => iptv.favorites.has(c.id));
  const groups = ltGroups();
  return { title: "Live TV", tabs: [
    ...(favorites.length ? [{ label: "Favorites", page: () => grid(favorites) }] : []),
    { label: "All Channels", page: () => grid(iptv.channels) },
    ...(groups.length > 1 ? [{ label: "Groups", page: () => ({ sections: [{ layout: "list", items: groups.map(([g, n]) => ({ title: g, sub: bigCount(n, "channel"),
      page: () => ({ title: g, ...grid(iptv.channels.filter((c) => c.group === g)) }) })) }] }) }] : []),
  ] };
}

// The channel `list[i]`, the whole screen (Live TV opened first, from the
// TV's home). Music and podcasts pause for it, and the Live TV window stops.
async function bigLivePlay(list, i) {
  if (!bigOn()) await bigOpen("livetv", carOn() ? "car" : "tv");
  if (typeof ltStop === "function") ltStop();
  if (typeof music !== "undefined" && !music.audio.paused) music.audio.pause();
  if (typeof pc !== "undefined" && pc.audio && !pc.audio.paused) pc.audio.pause();
  if (!big.live) {
    // What had the focus, to come back to: a tile of this app (not the TV's home behind it).
    const from = $("big-main").contains(document.activeElement) ? document.activeElement : null;
    big.live = { list, i, gen: 0, hls: null, timer: null, from };
    const button = (cls, icon, label, run) => {
      const b = el("button", { type: "button", class: `big-live-btn ${cls}`, "aria-label": label }, svg(icon));
      b.addEventListener("click", (e) => { e.stopPropagation(); run(); });
      return b;
    };
    const v = $("big-live");
    v.replaceChildren(el("div", { class: "big-live-stage", id: "big-live-stage" }), el("p", { class: "big-live-say", id: "big-live-say" }),
      el("div", { class: "big-live-bar" },
        el("span", { class: "big-live-logo", id: "big-live-logo" }),
        el("div", { class: "big-live-text" }, el("strong", { id: "big-live-name" }), el("span", { id: "big-live-sub" })),
        el("div", { class: "big-live-ctls" },
          button("prev", BIG_ICONS.prev, "The channel before", () => bigLiveStep(-1)),
          button("next", BIG_ICONS.next, "The channel after", () => bigLiveStep(1)),
          button("fav", BIG_ICONS.star, "Add to Favorites", bigLiveFav),
          button("close", BIG_ICONS.close, "Close", bigLiveClose))));
    v.onpointerdown = (e) => { if (!e.target.closest(".big-live-btn")) { bigLiveBanner(); bigLiveResume(); } };
    v.hidden = false;
    $("big-main").inert = true; // the focus and the keys stay with the channel
    if (big.mode === "tv") v.querySelector(".next").focus({ preventScroll: true });
  } else Object.assign(big.live, { list, i });
  bigLiveTune();
}

// The playing one, stopped and let go (its stream too).
function bigLiveDrop() {
  big.live?.hls?.destroy();
  if (big.live) big.live.hls = null;
  const old = $("big-live-stage")?.querySelector("video");
  if (old) { old.pause(); old.removeAttribute("src"); old.load(); }
}

// The channel on a favorite (or not): kept in Live TV's Favorites.
function bigLiveFavShow() {
  const b = $("big-live")?.querySelector(".big-live-btn.fav");
  const c = big.live?.list[big.live.i];
  if (!b || !c || b.classList.contains("fav-busy")) return;
  const on = iptv.favorites.has(c.id);
  b.classList.toggle("on", on);
  b.setAttribute("aria-pressed", String(on));
  b.setAttribute("aria-label", on ? `Remove ${c.name} from Favorites` : `Add ${c.name} to Favorites`);
}
async function bigLiveFav() {
  const c = big.live?.list[big.live.i];
  if (!c) return;
  const on = !iptv.favorites.has(c.id);
  let got = null;
  const ok = await favPress(() => [$("big-live")?.querySelector(".big-live-btn.fav")], async () => {
    got = await ltPost("favorite", { id: c.id, on });
    if (!got?.ok) return false;
    iptv.favorites = new Set(got.favorites);
    bigLiveFavShow();
    return true;
  }, on);
  if (!ok) toast(got?.error || "That didn't work.");
  else toast(on ? `${c.name} is in your favorites.` : `${c.name} isn't a favorite any more.`);
}

async function bigLiveTune() {
  const live = big.live;
  if (!live) return;
  bigLiveFavShow();
  bigLiveDrop();
  const gen = ++live.gen;
  const here = () => big.live === live && live.gen === gen;
  const c = live.list[live.i];
  const video = el("video", { class: "big-live-video", autoplay: "", playsinline: "", inert: "" });
  $("big-live-stage").replaceChildren(video);
  $("big-live-logo").replaceChildren(bigChannelArt(c));
  $("big-live-name").textContent = c.name;
  $("big-live-sub").textContent = [c.group, live.list.length > 1 ? `${live.i + 1} of ${live.list.length}` : ""].filter(Boolean).join(" · ");
  const say = $("big-live-say");
  say.textContent = `Tuning in to ${c.name}…`;
  const tuned = () => { if (here() && (video.currentTime > 0 || video.readyState >= 3)) say.textContent = ""; };
  for (const ev of ["playing", "timeupdate", "canplay"]) video.addEventListener(ev, tuned);
  // A slow channel answers after the browser stopped counting the tap that
  // asked for it, and it may then hold back the sound: a tap (or Enter) plays it.
  video.addEventListener("canplay", () => {
    if (here() && video.paused) video.play().catch(() => { if (here()) say.textContent = big.mode === "tv" ? "Press Enter to play." : "Tap to play."; });
  }, { once: true });
  bigLiveBanner();
  const hls = await ltTune(video, c, (why) => { if (here()) say.textContent = `${c.name} won't play here: ${why}.`; }, here);
  if (here()) live.hls = hls;
  else hls?.destroy();
}

// Held back (see bigLiveTune): played now, on a tap or Enter. Whether it was.
function bigLiveResume() {
  const video = $("big-live-stage")?.querySelector("video");
  if (!video?.paused || video.readyState < 2) return false;
  video.play().catch(() => {});
  return true;
}

function bigLiveStep(dir) {
  const live = big.live;
  if (!live || live.list.length < 2) return;
  live.i = (live.i + dir + live.list.length) % live.list.length;
  bigLiveTune();
}

// What's on, along the bottom: for a few seconds after a change, a key or a tap.
function bigLiveBanner() {
  const v = $("big-live");
  if (!big.live || !v) return;
  v.classList.remove("quiet");
  clearTimeout(big.live.timer);
  big.live.timer = setTimeout(() => v.classList.add("quiet"), 4000);
}

function bigLiveClose() {
  if (!big.live) return;
  bigLiveDrop();
  clearTimeout(big.live.timer);
  const from = big.live.from;
  big.live = null;
  const v = $("big-live");
  v.hidden = true;
  v.classList.remove("quiet");
  v.replaceChildren();
  $("big-main").inert = false;
  if (big.mode === "tv") (from?.isConnected ? from : $("big-body").querySelector("button"))?.focus({ preventScroll: true });
}
