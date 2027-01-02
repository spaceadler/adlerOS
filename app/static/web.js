// Web: a small browser for what 4get finds. The bar takes words or an address,
// the results are drawn here, a result is read here without its clutter (or
// opened in a tab), and the start page has your favourites and recent searches.
// Pages and pictures come through adlerOS's server, not from the sites.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// menuOn, openMenu, copyText, confirmDialog, nameDialog, showLock,
// lkGet, lkItem, lkPage, LB_ICONS, KEY_ALL, keysOf, keyWritten, lkSection.
"use strict";

const WB_KINDS = [["web", "Web"], ["images", "Images"], ["videos", "Videos"], ["news", "News"]];
const WB_MOST = 50; // pages kept to go back to
const wb = { built: false, now: null, past: [], next: [], kept: null, ask: 0 };

// q: search for it. page: {url, title}, read it.
function openWeb({ q = "", kind = "web", page = null } = {}) {
  wbBuild();
  openWindow("web");
  if (page) return wbRead(page);
  if (q) return wbSearch(q, kind);
  if (!wb.now) wbGo({ view: "start" });
  else if (wb.now.view === "start") wbDraw();
  if (wb.now.view === "start" && matchMedia("(pointer: fine)").matches) $("wb-q").focus();
}
function closeWeb() { closeWindow("web"); }
function toggleWeb() { toggleWindow("web", openWeb); }

// el, without the parts that aren't there.
const wbEl = (tag, attrs, ...kids) => el(tag, attrs, ...kids.filter(Boolean));
const wbHost = (url) => { try { return new URL(url).hostname.replace(/^www\./, ""); } catch { return ""; } };
const wbPicture = (url, small = true) => `/api/web/picture?${new URLSearchParams({ u: url, ...(small ? { size: "small" } : {}) })}`;
const wbButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };
const wbIcon = (paths, label, run, id) => { const b = el("button", { type: "button", class: "mu-icon", id, title: label, "aria-label": label }, svg(paths)); b.addEventListener("click", run); return b; };
function wbTab(url) { window.open(url, "_blank", "noopener,noreferrer"); }

function wbBuild() {
  if (wb.built) return;
  wb.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Web" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeWeb);
  const field = el("input", { id: "wb-q", class: "field-input", type: "search", placeholder: "Search, or an address", "aria-label": "Search the web, or an address", list: "wb-recent", enterkeyhint: "search", autocomplete: "off", autocapitalize: "off", spellcheck: "false", maxlength: "500" });
  const form = el("form", { role: "search" }, field, el("datalist", { id: "wb-recent" }));
  form.addEventListener("submit", (e) => { e.preventDefault(); wbAsked(field.value); });
  const bar = el("div", { class: "wb-bar" }, wbIcon(LB_ICONS.left, "Back ([)", wbBack, "wb-back"), wbIcon(LB_ICONS.right, "Forward (])", wbForward, "wb-forward"), form, wbIcon(["M4 11 12 4l8 7", "M6 10v10h12V10"], "Start page", () => wb.now?.view !== "start" && wbGo({ view: "start" }), "wb-home"));
  const section = el("section", { id: "web", class: "sheet music-app today-app web-app", "aria-label": "Web", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("div", { class: "td-pages" }, bar, el("main", { class: "td-main", id: "wb-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  registerWindow("web", { title: "Web", close: closeWeb, hide: closeWeb, dock: "web", size: [1040, 780] });
  section.addEventListener("keydown", wbKey);
}

function wbKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest("input, select, textarea")) return;
  const v = wb.now, page = v?.view === "page" ? v.page : v?.view === "picture" ? v.of.items[v.at] : v?.view === "results" ? v.items?.find((r) => r.url === document.activeElement?.closest?.(".wb-hit")?.dataset.url) : null;
  const run = { "/": () => { $("wb-q").focus(); $("wb-q").select(); }, j: () => wbStep(1), k: () => wbStep(-1), "[": wbBack, "]": wbForward, s: () => page && wbStar(page), v: () => page && wbTab(page.url),
    ArrowLeft: v?.view === "picture" && (() => wbTurn(-1)), ArrowRight: v?.view === "picture" && (() => wbTurn(1)) }[e.key];
  if (!run) return;
  e.preventDefault();
  run();
}
function wbStep(by) {
  const all = [...$("wb-main").querySelectorAll(".wb-hit .wb-open")], at = all.indexOf(document.activeElement?.closest?.(".wb-hit")?.querySelector(".wb-open"));
  all[Math.max(0, Math.min(all.length - 1, at + by))]?.focus();
}

// ------------------------------------------------------------- back and forth

function wbGo(v) {
  if (wb.now) { wb.now.top = $("wb-main").scrollTop; wb.past = [...wb.past, wb.now].slice(-WB_MOST); }
  wb.next = [];
  wb.now = v;
  wbDraw();
}
function wbMove(from, to) {
  if (!wb[from].length) return;
  wb.now.top = $("wb-main").scrollTop;
  wb[to].push(wb.now);
  wb.now = wb[from].pop();
  wbDraw();
}
function wbBack() { wbMove("past", "next"); }
function wbForward() { wbMove("next", "past"); }

function wbDraw() {
  const v = wb.now;
  $("wb-back").disabled = !wb.past.length;
  $("wb-forward").disabled = !wb.next.length;
  $("wb-q").value = v.view === "page" ? v.page.url : v.view === "picture" ? v.of.q : v.q || "";
  ({ start: wbStart, results: wbResults, page: wbPage, picture: wbShow })[v.view](v);
  $("wb-main").scrollTop = v.top || 0;
}

async function wbChange(what) {
  const { status, body } = await api("/api/web/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) { toast(body?.error || "adlerOS's server didn't answer."); return false; }
  wbKept(body);
  return true;
}
function wbKept(body) {
  wb.kept = body;
  $("wb-recent").replaceChildren(...body.recent.map((r) => el("option", { value: r.q })));
}

// What was typed: an address is read here, anything else is searched for.
function wbAsked(said) {
  const text = said.trim();
  if (!text) return;
  if (/^https?:\/\/\S+$/i.test(text)) return wbRead({ url: text });
  if (/^[\p{L}\d-]+(\.[\p{L}\d-]+)*\.\p{L}{2,}(:\d+)?([/?#]\S*)?$/u.test(text)) return wbRead({ url: `https://${text}`, typed: text }); // or words with a dot in them (node.js)
  wbSearch(text, wb.now?.view === "results" ? wb.now.kind : "web");
}

// ------------------------------------------------------------- the start page

async function wbStart(v) {
  const main = $("wb-main"), head = el("header", { class: "td-head" }, el("div", {}, el("h1", {}, "Web")));
  if (!wb.kept) main.replaceChildren(head, el("p", { class: "td-none" }, "Looking…"));
  let status;
  try { [status] = await Promise.all([lkGet("/api/web/status"), lkGet("/api/web/start").then(wbKept)]); }
  catch (e) { if (wb.now === v) main.replaceChildren(head, el("p", { class: "td-none" }, e.message)); return; }
  if (wb.now !== v) return;
  const why = {
    noapp: "Web shows what 4get finds. That's a search engine for your own machine, which asks the others for you. Install it, and Web finds it by itself. If it runs on another machine, put its address in the settings file as FOURGET_URL.",
    noapi: "4get is there, but its API is turned off. Turn on API_ENABLED in its settings, and searching works here.",
    captcha: "4get wants a captcha solved before it answers. Turn off BOT_PROTECTION in its settings, and searching works here.",
    unreachable: "4get doesn't answer at the moment.",
  }[status.error];
  const { favourites, recent, keep } = wb.kept;
  main.replaceChildren(head, ...(why ? [el("div", { class: "td-part wr-empty" }, el("p", {}, why), wbButton("Look again", () => wbDraw()))] : []),
    el("section", { class: "wb-part" }, el("h2", {}, "Favourites"), favourites.length ? el("div", { class: "wb-favourites" }, ...favourites.map(wbFavourite)) : el("p", { class: "td-none" }, "Press the star on a page or a result, and it's here.")),
    el("section", { class: "wb-part" }, el("h2", {}, "Recent searches"),
      recent.length ? el("div", { class: "lp-chips" }, ...recent.slice(0, 20).map(wbRecent)) : el("p", { class: "td-none" }, keep ? "Nothing yet." : "They aren't kept."),
      el("div", { class: "wb-under" }, ...(recent.length ? [wbButton("Clear them", wbForget)] : []), wbButton(keep ? "Don't keep them" : "Keep them", async () => { if (await wbChange({ do: "keep", on: !keep })) wbAgain(); }))));
}
const wbAgain = () => { if (wb.now.view === "start") wbDraw(); };
async function wbForget() {
  if (await confirmDialog({ title: "Clear your recent searches?", body: "They go from every device. Your favourites stay.", button: "Clear", destructive: true }) && await wbChange({ do: "forget" })) wbAgain();
}
function wbFavourite(f) {
  const face = el("span", { class: "wb-face", "aria-hidden": "true" }, (wbHost(f.url)[0] || "?").toUpperCase());
  const img = el("img", { src: `/api/web/icon?host=${encodeURIComponent(wbHost(f.url))}`, alt: "", loading: "lazy" });
  img.addEventListener("load", () => face.replaceChildren(img), { once: true });
  const a = el("a", { class: "wb-favourite", href: f.url, rel: "noopener noreferrer", title: f.url }, face, el("b", { dir: "auto" }, f.title), el("small", {}, wbHost(f.url)));
  wbPress(a, () => wbRead(f));
  return menuOn(a, () => [...wbItems(f), { label: "Rename…", run: async () => { const title = await nameDialog({ title: "Its name", value: f.title, button: "Rename" }); if (title && await wbChange({ do: "rename", url: f.url, title })) wbAgain(); } }]);
}
function wbRecent(r) {
  const b = el("button", { type: "button", dir: "auto" }, r.q);
  b.addEventListener("click", () => wbSearch(r.q, r.kind));
  return menuOn(b, () => [{ label: "Search again", run: () => wbSearch(r.q, r.kind) }, { label: "Forget it", destructive: true, run: async () => { if (await wbChange({ do: "forget", q: r.q })) wbAgain(); } }]);
}

// A link that opens here; with Ctrl or the middle button it's the browser's.
function wbPress(a, run) {
  a.addEventListener("click", (e) => { if (e.ctrlKey || e.metaKey || e.shiftKey) return; e.preventDefault(); run(); });
  a.target = "_blank";
  return a;
}

// ------------------------------------------------------------- favourites

const wbStarred = (url) => Boolean(wb.kept?.favourites.some((f) => f.url === url));
async function wbStar(p) {
  const at = wb.kept?.favourites.findIndex((f) => f.url === p.url) ?? -1, was = wb.kept?.favourites[at];
  if (!await wbChange(was ? { do: "unstar", url: p.url } : { do: "star", url: p.url, title: p.title || wbHost(p.url) })) return;
  const back = async () => { if (await wbChange(was ? { do: "star", ...was, at } : { do: "unstar", url: p.url })) wbStarDrawn(); };
  toast(was ? "Not a favourite any more." : "In your favourites.", { label: "Undo", run: back });
  wbStarDrawn();
}
function wbStarDrawn() {
  wbAgain();
  const b = $("wb-star");
  if (b && wb.now.view === "page") { const on = wbStarred(wb.now.page.url); b.classList.toggle("primary", on); b.setAttribute("aria-pressed", String(on)); }
}
// What a right click on anything with an address offers.
const wbItems = (p) => [{ label: "Read it here", run: () => wbRead(p) }, { label: "Open in a tab", run: () => wbTab(p.url) }, { label: "Copy its address", run: () => copyText(p.url) },
  { label: wbStarred(p.url) ? "Remove from favourites" : "Add to favourites", run: () => wbStar(p) }, lkItem(lkPage(p)), tqItem(lkPage(p))];

// ------------------------------------------------------------- searching

function wbSearch(q, kind = "web", engine = "") {
  wbGo({ view: "results", q: q.trim(), kind, engine, items: null });
  return wbFind(wb.now);
}
async function wbPost(what) {
  const { status, body } = await api("/api/web/search", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(body?.error || "adlerOS's server didn't answer");
  return body;
}
async function wbFind(v) {
  Object.assign(v, { items: null, error: "" });
  if (wb.now === v) wbDraw();
  try {
    if (!wb.kept) wbKept(await lkGet("/api/web/start"));
    const got = await wbPost({ q: v.q, kind: v.kind, engine: v.engine });
    Object.assign(v, got, { engine: v.engine, by: got.engine });
    lkGet("/api/web/start").then(wbKept).catch(() => {}); // the search is among the recent ones now
  } catch (e) { v.error = e.message; }
  if (wb.now === v) wbDraw();
}
async function wbMore(v, button) {
  button.disabled = true;
  button.textContent = "Looking…";
  try {
    const got = await wbPost({ q: v.q, kind: v.kind, engine: v.by, more: v.more }), have = new Set(v.items.map((r) => r.picture || r.url)), at = v.items.length;
    v.items.push(...got.items.filter((r) => !have.has(r.picture || r.url)));
    v.more = got.more;
    if (wb.now !== v) return;
    v.top = $("wb-main").scrollTop;
    const by = document.activeElement === button || document.activeElement === document.body;
    wbDraw();
    if (by) $("wb-main").querySelectorAll(".wb-hit .wb-open")[at]?.focus({ preventScroll: true });
  } catch (e) { button.disabled = false; button.textContent = "More results"; toast(`${e.message}.`); }
}

// Which engine 4get asks: yours for this kind of search, from now on.
function wbEngines(v, at) {
  const box = at.getBoundingClientRect(), mine = wb.kept?.engines[v.kind] || "", list = wb.kept?.choices[v.kind] || [];
  const pick = async (engine) => { if (await wbChange({ do: "engine", kind: v.kind, engine })) { v.engine = ""; wbFind(v); } };
  openMenu(box.left, box.bottom + 4, [{ label: "Whichever answers", checked: !mine, run: () => pick("") }, ...list.map((e) => ({ label: e.name, checked: mine === e.id, run: () => pick(e.id) }))]);
}

function wbResults(v) {
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Search in" }, ...WB_KINDS.map(([id, name]) => { const b = el("button", { type: "button", "aria-pressed": String(v.kind === id) }, name); b.addEventListener("click", () => id !== v.kind && wbSearch(v.q, id)); return b; }));
  const engine = wbButton(v.engineName ? `From ${v.engineName}` : "Engine", () => wbEngines(v, engine));
  const top = el("div", { class: "wb-top" }, views, engine), main = $("wb-main");
  if (v.error) return main.replaceChildren(top, wbFailed(v));
  if (!v.items) return main.replaceChildren(top, el("p", { class: "td-none", role: "status" }, "Looking…"));
  const list = { web: wbHit, news: wbHit, videos: wbVideo, images: wbImage }[v.kind];
  const more = v.more && wbButton("More results", () => wbMore(v, more), "chip-button wb-more");
  const also = v.instead && v.instead.toLowerCase() !== v.q.toLowerCase() && el("p", { class: "wb-instead" }, "Did you mean ", wbButton(v.instead, () => wbSearch(v.instead, v.kind), "text-link"), "?");
  const related = v.related?.length && el("section", { class: "wb-part" }, el("h2", {}, "Related"), el("div", { class: "lp-chips" }, ...v.related.map((q) => wbRecentless(q, v.kind))));
  main.replaceChildren(...[top, also, ...(v.answers || []).map(wbAnswer),
    v.items.length ? el("div", { class: `wb-list wb-${v.kind}` }, ...v.items.map((r, i) => list(r, v, i))) : !v.answers?.length && el("p", { class: "td-none" }, "Nothing found. Another engine may have something, or other words."),
    more, related].filter(Boolean));
}
const wbRecentless = (q, kind) => { const b = el("button", { type: "button", dir: "auto" }, q); b.addEventListener("click", () => wbSearch(q, kind)); return b; };
function wbFailed(v) {
  const others = (wb.kept?.choices[v.kind] || []).filter((e) => e.id !== (v.engine || wb.kept.engines[v.kind]));
  return el("div", { class: "td-part wr-empty", role: "alert" }, el("p", { dir: "auto" }, `${v.error}.`), el("div", { class: "wb-under" }, wbButton("Try again", () => wbFind(v)), ...others.map((e) => wbButton(`Try ${e.name}`, () => { v.engine = e.id; wbFind(v); }))));
}

const wbWhen = (at) => (at ? new Date(at * 1000).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" }) : "");
const wbLong = (s) => { const two = (n) => String(n).padStart(2, "0"), h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60; return h ? `${h}:${two(m)}:${two(s % 60)}` : `${m}:${two(s % 60)}`; };
// A picture that goes away when it can't be had.
function wbImg(url, cls = "") {
  const img = el("img", { class: cls, src: wbPicture(url), alt: "", loading: "lazy" });
  img.addEventListener("error", () => img.remove());
  return img;
}

function wbAnswer(a) {
  return wbEl("section", { class: "td-part wb-answer" }, a.thumb && wbImg(a.thumb), wbEl("div", {}, a.title && wbEl("h2", { dir: "auto" }, a.title), wbEl("p", { dir: "auto" }, a.about),
    a.url && wbPress(wbEl("a", { href: a.url, rel: "noopener noreferrer" }, wbHost(a.url)), () => wbRead(a))));
}
function wbHit(r) {
  const title = wbPress(wbEl("a", { class: "wb-open", href: r.url, rel: "noopener noreferrer", dir: "auto" }, r.title), () => wbRead(r));
  const links = (r.links || []).map((l) => menuOn(wbPress(wbEl("a", { href: l.url, rel: "noopener noreferrer", dir: "auto" }, l.title), () => wbRead(l)), () => wbItems(l)));
  return menuOn(wbEl("article", { class: "wb-hit", "data-url": r.url }, wbEl("div", {}, wbEl("small", {}, [wbHost(r.url), r.author !== wbHost(r.url) && r.author, wbWhen(r.date)].filter(Boolean).join(" · ")), title, r.about && wbEl("p", { dir: "auto" }, r.about), links.length ? wbEl("div", { class: "wb-links" }, ...links) : null), r.thumb && wbImg(r.thumb)), () => wbItems(r));
}
function wbVideo(r) {
  const a = wbPress(wbEl("a", { class: "wb-open", href: r.url, rel: "noopener noreferrer" }, wbEl("span", { class: "wb-still" }, r.thumb && wbImg(r.thumb), (r.live || r.seconds) && wbEl("i", {}, r.live ? "Live" : wbLong(r.seconds))), wbEl("b", { dir: "auto" }, r.title)), () => wbTab(r.url));
  return menuOn(wbEl("article", { class: "wb-hit", "data-url": r.url }, a, wbEl("small", {}, [r.author || wbHost(r.url), r.views && `${r.views.toLocaleString()} views`, wbWhen(r.date)].filter(Boolean).join(" · "))), () => wbItems(r).slice(1));
}
function wbImage(r, v, i) {
  const wide = r.width && r.height ? Math.max(0.5, Math.min(3, r.width / r.height)) : 1.4;
  const b = el("button", { type: "button", class: "wb-open", title: r.title, "aria-label": r.title }, wbImg(r.thumb));
  b.addEventListener("click", () => wbGo({ view: "picture", of: v, at: i }));
  const box = el("div", { class: "wb-hit", "data-url": r.url }, b);
  box.style.setProperty("--wide", wide.toFixed(3));
  return menuOn(box, () => wbPictureItems(r));
}
const wbPictureItems = (r) => [{ label: "Open the picture", run: () => wbTab(r.picture) }, { label: "Copy the picture's address", run: () => copyText(r.picture) }, ...wbItems(r).map((i) => ({ "Read it here": { ...i, label: "Read its page here" }, "Open in a tab": { ...i, label: "Open its page in a tab" }, "Copy its address": { ...i, label: "Copy its page's address" } })[i.label] || i)];

// ------------------------------------------------------------- one picture

function wbTurn(by) {
  const v = wb.now, to = v.at + by;
  if (v.of.items[to]) { v.at = to; wbDraw(); }
}
function wbShow(v) {
  const r = v.of.items[v.at], img = el("img", { class: "wb-big", src: wbPicture(r.picture, false), alt: r.title });
  img.addEventListener("error", () => { if (r.thumb !== r.picture) img.src = wbPicture(r.thumb); }, { once: true });
  const before = wbIcon(LB_ICONS.left, "The picture before (←)", () => wbTurn(-1)), after = wbIcon(LB_ICONS.right, "The next picture (→)", () => wbTurn(1));
  before.disabled = !v.at;
  after.disabled = v.at === v.of.items.length - 1;
  $("wb-main").replaceChildren(el("div", { class: "wb-stage" }, before, menuOn(img, () => wbPictureItems(r)), after),
    el("h1", { class: "wb-title", dir: "auto" }, r.title), el("p", { class: "wb-facts" }, [wbHost(r.url), r.width && r.height && `${r.width} × ${r.height}`].filter(Boolean).join(" · ")),
    el("div", { class: "wb-under" }, wbButton("Open its page", () => wbTab(r.url)), wbButton("Open the picture", () => wbTab(r.picture))));
  $("wb-main").focus({ preventScroll: true });
}

// ------------------------------------------------------------- reading a page

async function wbRead(p) {
  wbGo({ view: "page", page: { url: p.url, title: p.title || "", typed: p.typed || "" } });
  if (!wb.kept) { await lkGet("/api/web/start").then(wbKept).catch(() => {}); wbStarDrawn(); }
}
function wbPage(v) {
  const p = v.page, title = el("h1", { class: "wb-title", dir: "auto" }, p.title || wbHost(p.url)), note = el("p", { class: "td-none", role: "status" }, "Fetching the page…");
  const star = wbButton("Favourite", () => wbStar(p));
  star.id = "wb-star";
  const holder = el("div", { class: "wb-reader" }, title, el("p", { class: "wb-facts" }, wbHost(p.url)), el("div", { class: "wb-under" }, wbButton("Open in a tab", () => wbTab(p.url)), star, wbButton("Copy its address", () => copyText(p.url)), wbButton("Connect to…", () => lkItem(lkPage(p)).run())), note);
  const frame = el("iframe", { class: "ml-frame wb-frame", title: p.title || "The page", sandbox: "allow-same-origin allow-popups allow-popups-to-escape-sandbox", referrerpolicy: "no-referrer", src: `/api/web/page?u=${encodeURIComponent(p.url)}` });
  let width = 0;
  const fit = () => {
    const doc = frame.contentDocument, top = $("wb-main").scrollTop;
    if (!doc?.body) return;
    frame.style.height = "0";
    frame.style.height = `${Math.min(Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight) + 18, 120000)}px`;
    if (wb.now === v) $("wb-main").scrollTop = top;
  };
  // Ready once its words are there: waiting for all its pictures would take long.
  let ready = false;
  const early = setInterval(() => { const doc = frame.contentDocument; if (!frame.isConnected) clearInterval(early); else if (doc?.URL !== "about:blank" && doc?.body && doc.readyState !== "loading") arrived(); }, 120);
  frame.addEventListener("load", () => { arrived(); fit(); });
  function arrived() {
    if (ready) return;
    ready = true;
    clearInterval(early);
    const doc = frame.contentDocument;
    if (!doc || doc.contentType !== "text/html") { // an error, as JSON
      let why = "";
      try { why = JSON.parse(doc.body.textContent).error; } catch { /* no reason given */ }
      frame.remove();
      note.textContent = `${why || "It can't be read here"}. In a tab you see it as it is.`;
      if (p.typed) note.after(wbButton(`Search for “${p.typed}”`, () => wbSearch(p.typed)));
      return;
    }
    note.remove();
    if (!p.title && doc.title) { p.title = doc.title; title.textContent = doc.title; }
    fit();
    if (v.top && wb.now === v) $("wb-main").scrollTop = v.top;
    for (const img of doc.images) if (!img.complete) { img.addEventListener("load", fit); img.addEventListener("error", fit); }
    // Its links are read here too, and the keys still work with the page in focus.
    doc.addEventListener("click", (e) => {
      const a = e.target.closest?.("a[href]");
      if (!a || !/^https?:/i.test(a.href) || e.ctrlKey || e.metaKey || e.shiftKey) return;
      e.preventDefault();
      wbRead({ url: a.href });
    });
    doc.addEventListener("keydown", (k) => { if (!k.ctrlKey && !k.metaKey && !k.altKey && KEY_ALL.some((a) => a.scope === "web" && [...a.made, ...keysOf(a)].includes(keyWritten(k)))) $("wb-main").dispatchEvent(new KeyboardEvent("keydown", { key: k.key, code: k.code, shiftKey: k.shiftKey, bubbles: true, cancelable: true })); });
  }
  new ResizeObserver(() => { if (frame.clientWidth !== width) { width = frame.clientWidth; fit(); } }).observe(frame);
  holder.append(frame, lkSection(lkPage(p), { seen: true }));
  $("wb-main").replaceChildren(holder);
  wbStarDrawn();
  $("wb-main").focus({ preventScroll: true });
}
