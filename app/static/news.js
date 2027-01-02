// News: the sites you follow, from Miniflux, which fetches them and keeps
// what's read and starred. Feeds by category down the side, the articles
// newest first, and the one you're reading beside them. adlerOS's server
// keeps the key; the browser never has it.
// An article is a page of its own in a sandboxed frame: nothing in it runs.
// For feeds that only carry a summary, "Whole article" has Miniflux fetch
// the original; that's remembered for each feed, on this device.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, registerNav, toggleWindow, sideToggle, confirmDialog,
// nameDialog, openModal, closeModal, openMenu, isOpen, winLoad, winSave, and
// Mail's list styles (ml-), lkItems, lkSection, LK_MAKE.
// Without Miniflux, adlerOS's server fetches the feeds (status.local).
"use strict";

const NW_ICONS = {
  unread: ["M4 5h13v14H6a2 2 0 0 1-2-2z", "M17 9h3v8a2 2 0 0 1-2 2", "M7 9h7", "M7 13h7"], all: ["M4 6h16", "M4 12h16", "M4 18h10"], star: ["m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"],
  folder: ["M3 6h6l2 2h10v11H3z"], feed: ["M5 11a8 8 0 0 1 8 8", "M5 5a14 14 0 0 1 14 14", "M6 18h.01"], plus: ["M12 5v14", "M5 12h14"], search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"],
  refresh: ["M20 11a8 8 0 1 0-2.3 6.3", "M20 5v6h-6"], back: ["m15 18-6-6 6-6"], close: ["M18 6 6 18", "M6 6l12 12"], done: ["M20 6 9 17l-5-5"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"],
  link: ["M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1", "M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"], older: ["M12 5v14", "m6 13 6 6 6-6"], newer: ["M12 19V5", "m6 11 6-6 6 6"],
};
const NW_EVERY = 5 * 60 * 1000;
const nw = { built: false, status: null, groups: [], unread: 0, view: "unread", only: true, q: "", list: [], total: 0, more: false, busy: false, open: null, page: "news", ask: 0, full: {}, shut: [] };

async function nwApi(path, options) {
  const { status, body } = await api(`/api/news/${path}`, options).catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); throw new Error("Log in again."); }
  if (status !== 200) throw Object.assign(new Error(body?.error || "News can't reach adlerOS's server right now"), { status, refused: body?.refused });
  return body;
}
const nwPost = (what, body) => nwApi(what, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const nwDo = (what, more = {}) => nwPost("change", { do: what, ...more });
const nwTry = async (run) => { try { return await run(); } catch (e) { toast(`${e.message}.`); return null; } };

// ------------------------------------------------------------- the window

async function openNews() {
  nwBuild();
  openWindow("news");
  if (nw.status?.connected && nw.groups.length) return nwRefresh();
  await nwLoad();
}
// An article from elsewhere (Overview).
async function nwGoTo(e) {
  await openNews();
  if ($("nw-reader")) nwOpen(e);
}
function toggleNews() { toggleWindow("news", () => openNews()); }
function closeNews() { closeWindow("news"); }

function nwBuild() {
  if (nw.built) return;
  nw.built = true;
  Object.assign(nw, winLoad("adleros.news", {}));
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close News" }, svg(NW_ICONS.close));
  close.addEventListener("click", closeNews);
  const search = el("input", { class: "field-input mu-search", id: "nw-search", type: "search", placeholder: "Search articles", spellcheck: "false", autocomplete: "off" });
  search.addEventListener("change", () => nwSearch(search.value.trim()));
  search.addEventListener("input", () => { if (!search.value) nwSearch(""); });
  const section = el("section", { id: "news", class: "sheet music-app news-app", "aria-label": "News", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "nw-shell" },
      el("aside", { class: "mu-side" }, el("label", { class: "mu-search-box" }, svg(NW_ICONS.search), search), el("nav", { class: "mu-side-nav", id: "nw-side", "aria-label": "Feeds" })),
      el("main", { class: "mu-main ml-main", id: "nw-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("nw-shell").append(sideToggle(section, "news"));
  registerWindow("news", { title: "News", close: closeNews, hide: () => closeWindow("news"), dock: "news", size: [1180, 760] });
  registerNav("news", (dir) => { if (dir < 0 && nw.open) nwShut(); });
  section.addEventListener("keydown", (e) => {
    if (e.altKey || e.ctrlKey || e.metaKey || e.target.closest("input, select, textarea") || nw.page !== "news") return;
    const run = { j: () => nwStep(1), k: () => nwStep(-1), s: () => nw.open && nwStar(nw.open), m: () => nw.open && nwRead(nw.open, !nw.open.read), v: () => nw.open && nwOriginal(nw.open) }[e.key];
    if (!run) return;
    e.preventDefault();
    run();
  });
  setInterval(() => { if (isOpen("news") && !document.hidden && nw.page === "news") nwRefresh(); }, NW_EVERY);
}
const nwKeep = () => winSave("adleros.news", { view: nw.view, only: nw.only, full: nw.full, shut: nw.shut });

function nwSay(text, again) {
  const box = el("div", { class: "mu-empty" }, el("p", {}, text));
  if (again) { const b = el("button", { type: "button", class: "mu-button secondary" }, "Try again"); b.addEventListener("click", again); box.append(b); }
  $("nw-main").replaceChildren(box);
}
async function nwLoad() {
  nwSay("Opening your news…");
  try {
    nw.status = await nwApi("status");
    if (!nw.status.connected) return nwConnectPage();
    await nwFeeds();
  } catch (e) { return e.status === 409 ? nwConnectPage(e.refused ? "Miniflux no longer takes the key you gave. Paste a new one." : "") : nwSay(`${e.message}.`, nwLoad); }
  if (!nwKnown(nw.view)) nw.view = "unread";
  if (nw.status.local && !nwAllFeeds().length) return nwNoneYet();
  nwPick(nw.view);
}
// Nothing followed yet.
function nwNoneYet() {
  nw.page = "news";
  nwSay("The sites you follow show up here, their newest articles first.");
  const b = el("button", { type: "button", class: "mu-button primary" }, "Follow a site");
  b.addEventListener("click", nwAddDialog);
  $("nw-main").querySelector(".mu-empty").append(b);
}
async function nwFeeds() {
  const { categories, unread } = await nwApi("feeds");
  Object.assign(nw, { groups: categories, unread });
  nwSide();
}
const nwAllFeeds = () => nw.groups.flatMap((g) => g.feeds.map((f) => ({ ...f, group: g })));
function nwKnown(view) {
  const [what, id] = view.split("-");
  return !id || (what === "feed" ? nwAllFeeds().some((f) => f.id === Number(id)) : nw.groups.some((g) => g.id === Number(id)));
}
function nwName(view) {
  const [what, id] = view.split("-");
  if (!id) return { unread: "Unread", all: "All articles", starred: "Starred" }[view];
  return (what === "feed" ? nwAllFeeds().find((f) => f.id === Number(id))?.title : nw.groups.find((g) => g.id === Number(id))?.title) || "News";
}

// ------------------------------------------------------------- the side

function nwIcon(f) {
  if (!f.icon) return svg(NW_ICONS.feed);
  const img = el("img", { class: "nw-icon", src: `/api/news/icon?feed=${f.id}`, alt: "", loading: "lazy" });
  img.addEventListener("error", () => img.replaceWith(svg(NW_ICONS.feed)));
  return img;
}
function nwSide() {
  const row = (view, icon, name, count, cls = "") => {
    const b = el("button", { type: "button", class: `mu-nav ${cls}${nw.page === "news" && nw.view === view ? " on" : ""}`, title: name }, icon, el("span", { dir: "auto" }, name), count ? el("em", { class: "ml-count" }, String(count)) : "");
    b.addEventListener("click", () => nwPick(view));
    return b;
  };
  const groups = nw.groups.flatMap((g) => {
    const shut = nw.shut.includes(g.id), head = row(`category-${g.id}`, svg(NW_ICONS.folder), g.title, g.unread, "nw-group");
    const fold = el("span", { class: `nw-fold${shut ? " shut" : ""}`, title: shut ? "Show its feeds" : "Hide its feeds" }, svg(["m6 9 6 6 6-6"]));
    fold.addEventListener("click", (e) => { e.stopPropagation(); nw.shut = shut ? nw.shut.filter((x) => x !== g.id) : [...nw.shut, g.id]; nwKeep(); nwSide(); });
    if (g.feeds.length) head.append(fold);
    head.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, [{ label: "Mark all as read", run: () => nwReadAll(`category-${g.id}`) }, ...(g.feeds.length || nw.groups.length < 2 ? [] : [{ label: "Remove", destructive: true, run: async () => { if (await nwTry(() => nwDo("remove-category", { category: g.id }))) nwLoad(); } }])]); });
    return [head, ...(shut ? [] : g.feeds.map((f) => {
      const b = row(`feed-${f.id}`, nwIcon(f), f.title, f.unread, "nw-feed");
      if (f.problem) { b.classList.add("problem"); b.title = `Its last fetch failed: ${f.problem}`; }
      b.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, nwFeedMenu({ ...f, group: g })); });
      return b;
    }))];
  });
  const add = el("button", { type: "button", class: "mu-nav mu-nav-new nw-add" }, svg(NW_ICONS.plus), el("span", {}, "Follow a site"));
  add.addEventListener("click", nwAddDialog);
  const src = el("button", { type: "button", class: `mu-nav mu-nav-new${nw.page === "connect" ? " on" : ""}` }, svg(NW_ICONS.link), el("span", {}, nw.status?.connected && !nw.status.local ? `Miniflux: ${nw.status.user}` : "Connect Miniflux"));
  src.addEventListener("click", () => nwConnectPage());
  $("nw-side").replaceChildren(...(nw.status?.connected ? [row("unread", svg(NW_ICONS.unread), "Unread", nw.unread), row("starred", svg(NW_ICONS.star), "Starred"), row("all", svg(NW_ICONS.all), "All articles"), add, el("p", { class: "mu-side-title" }, "Feeds"), ...groups] : []), src);
}
function nwFeedMenu(f) {
  return [
    { label: "Mark all as read", run: () => nwReadAll(`feed-${f.id}`) }, { label: "Look for new articles", run: async () => { if (await nwTry(() => nwDo("refresh", { feed: f.id }))) nwRefresh(); } },
    { label: "Rename…", run: async () => { const title = await nameDialog({ title: "Rename feed", value: f.title, button: "Rename" }); if (title && await nwTry(() => nwDo("edit", { feed: f.id, title }))) nwRefresh(); } },
    { label: "Move to", items: nw.groups.map((g) => ({ label: g.title, checked: g.id === f.group.id, run: async () => { if (g.id !== f.group.id && await nwTry(() => nwDo("edit", { feed: f.id, category: g.id }))) nwRefresh(); } })) },
    ...(f.site ? [{ label: "Open its site", run: () => window.open(f.site, "_blank", "noopener,noreferrer") }] : []), ...lkItems(LK_MAKE.feed(f)),
    { label: "Stop following", destructive: true, run: () => nwRemove(f) },
  ];
}
async function nwRemove(f) {
  if (!(await confirmDialog({ title: `Stop following “${f.title}”?`, body: nw.status?.local ? "Its articles go too, the starred ones as well." : "Its articles go from Miniflux too, the starred ones as well.", button: "Stop following", destructive: true }))) return;
  if (!(await nwTry(() => nwDo("remove", { feed: f.id })))) return;
  if (nw.view === `feed-${f.id}`) nw.view = "unread";
  nwLoad();
}

// ------------------------------------------------------------- the list

function nwPick(view) {
  Object.assign(nw, { view, q: "", open: null, page: "news" });
  $("nw-search").value = "";
  nwKeep();
  nwSide();
  nwShell();
  nwFirst();
}
function nwSearch(q) {
  if (!nw.status?.connected || q === nw.q) return;
  Object.assign(nw, { q, open: null, page: "news", ...(q && nw.view === "unread" ? { view: "all" } : {}) });
  nwSide();
  nwShell();
  nwFirst();
}
const nwPlain = () => nw.view !== "unread" && nw.view !== "starred"; // where "Unread only" is a choice
function nwShell() {
  const icon = (name, label, run) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label }, svg(NW_ICONS[name])); b.addEventListener("click", () => run(b)); return b; };
  const only = el("button", { type: "button", class: "nw-only", "aria-pressed": String(nw.only) }, "Unread only");
  only.addEventListener("click", () => { nw.only = !nw.only; nwKeep(); nwShell(); nwFirst(); });
  const rows = el("div", { class: "ml-rows", id: "nw-rows" });
  rows.addEventListener("scroll", () => { if (rows.scrollTop + rows.clientHeight > rows.scrollHeight - 600) nwMore(); });
  $("nw-main").replaceChildren(el("div", { class: "ml-split", id: "nw-split" },
    el("div", { class: "ml-list" }, el("header", { class: "ml-list-head" }, el("div", {}, el("h1", { dir: "auto" }, nw.q ? "Search" : nwName(nw.view)), el("p", { id: "nw-sub" })), el("div", { class: "nw-tools" }, ...(nwPlain() && !nw.q ? [only] : []),
      ...(nw.view !== "starred" && !nw.q ? [icon("done", "Mark all as read", () => nwReadAll(nw.view))] : []), icon("refresh", "Look for new articles", async (b) => { b.disabled = true; await nwTry(() => nwDo("refresh")); await nwRefresh(true); b.disabled = false; }))), rows),
    el("article", { class: "ml-reader", id: "nw-reader", tabindex: "-1" })));
  nwReader();
}
const nwUnreadOnly = () => !nw.q && (nw.view === "unread" || (nwPlain() && nw.only));
const nwUrl = (skip) => `entries?${new URLSearchParams({ view: nw.view, q: nw.q, skip, unread: nwUnreadOnly() ? "1" : "0" })}`;

async function nwFirst() {
  const ask = ++nw.ask;
  Object.assign(nw, { list: [], more: false, busy: true });
  $("nw-rows").replaceChildren(el("p", { class: "ml-note" }, nw.q ? "Searching…" : "Loading…"));
  $("nw-sub").textContent = "";
  try {
    const got = await nwApi(nwUrl(0));
    if (ask !== nw.ask) return;
    Object.assign(nw, { list: got.entries, total: got.total, more: got.total > got.entries.length, busy: false });
    nwRows();
  } catch (e) {
    if (ask !== nw.ask) return;
    nw.busy = false;
    if (e.refused) return nwConnectPage("Miniflux no longer takes the key you gave. Paste a new one.");
    const again = el("button", { type: "button", class: "mu-button secondary" }, "Try again");
    again.addEventListener("click", nwFirst);
    $("nw-rows").replaceChildren(el("p", { class: "ml-note" }, `${e.message}.`), el("p", { class: "ml-note" }, again));
  }
}
async function nwMore() {
  if (nw.busy || !nw.more) return;
  nw.busy = true;
  const ask = nw.ask;
  // What you've read since is no longer among the unread ones it counts.
  const skip = nwUnreadOnly() ? nw.list.filter((e) => !e.read).length : nw.view === "starred" ? nw.list.filter((e) => e.starred).length : nw.list.length;
  try {
    const got = await nwApi(nwUrl(skip));
    if (ask !== nw.ask) return;
    const have = new Set(nw.list.map((e) => e.id));
    nw.list.push(...got.entries.filter((e) => !have.has(e.id)));
    Object.assign(nw, { more: got.entries.length > 0 && got.total > skip + got.entries.length, busy: false });
    nwRows();
  } catch (e) {
    if (ask !== nw.ask) return;
    Object.assign(nw, { busy: false, more: false });
    toast(`${e.message}.`);
  }
}
// What's new, put on top; what you're looking at stays, read or not.
async function nwRefresh(say = false) {
  if (nw.busy || nw.page !== "news" || !$("nw-rows")) return;
  const ask = nw.ask;
  try {
    const [, got] = await Promise.all([nwFeeds(), nwApi(nwUrl(0))]);
    if (ask !== nw.ask || nw.busy || nw.page !== "news") return;
    const now = new Map(got.entries.map((e) => [e.id, e])), have = new Set(nw.list.map((e) => e.id));
    for (const e of nw.list) if (now.has(e.id)) Object.assign(e, { read: now.get(e.id).read, starred: now.get(e.id).starred });
    nw.list = [...nw.list, ...got.entries.filter((e) => !have.has(e.id))].sort((a, b) => (a.date < b.date ? 1 : a.date > b.date ? -1 : b.id - a.id));
    nw.total = got.total;
    nwRows();
  } catch (e) { if (say) toast(`${e.message}.`); }
}

function nwWhen(text, long = false) {
  const d = new Date(text), ago = (Date.now() - d) / 60000;
  if (!text || Number.isNaN(d.getTime())) return "";
  if (long) return d.toLocaleString([], { weekday: "short", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
  if (ago >= 0 && ago < 60) return `${Math.max(1, Math.round(ago))} min`;
  if (ago >= 0 && ago < 24 * 60) return `${Math.round(ago / 60)} hr`;
  return d.toLocaleDateString([], { day: "numeric", month: "short", ...(d.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
}
function nwRows() {
  const box = $("nw-rows");
  if (!box) return;
  $("nw-sub").textContent = nw.q ? `${nw.total} for “${nw.q}”` : `${nw.total} ${nwUnreadOnly() ? "unread" : nw.total === 1 ? "article" : "articles"}`;
  if (!nw.list.length) return box.replaceChildren(el("p", { class: "ml-note" }, nw.q ? "Nothing found." : !nwAllFeeds().length ? "You don't follow anything yet. Use Follow a site." : nw.view === "starred" ? "Star an article to keep it here." : nwUnreadOnly() ? "Nothing unread." : "No articles here."));
  const focused = document.activeElement?.closest?.(".nw-row")?.dataset.id;
  box.replaceChildren(...nw.list.map((e) => {
    const pic = e.picture ? el("img", { class: "nw-pic", src: e.picture, alt: "", loading: "lazy", referrerpolicy: "no-referrer" }) : "";
    if (pic) pic.addEventListener("error", () => { pic.remove(); e.picture = ""; });
    const row = el("button", { type: "button", class: `ml-row nw-row${e.read ? "" : " unread"}${nw.open?.id === e.id ? " on" : ""}`, "data-id": e.id },
      el("span", { class: "nw-from" }, el("span", { dir: "auto" }, e.from), el("time", {}, nwWhen(e.date))), el("b", { dir: "auto" }, e.title || "Untitled", e.starred ? svg(NW_ICONS.star) : ""), pic);
    row.addEventListener("click", () => nwOpen(e));
    row.addEventListener("contextmenu", (ev) => { ev.preventDefault(); openMenu(ev.clientX, ev.clientY, nwMenu(e)); });
    return row;
  }), nw.more ? el("p", { class: "ml-note" }, "Loading older articles…") : "");
  if (focused) box.querySelector(`[data-id="${focused}"]`)?.focus({ preventScroll: true });
  if (nw.more && box.clientHeight && box.scrollHeight <= box.clientHeight + 40) nwMore();
}
function nwMenu(e) {
  return [{ label: e.read ? "Mark as unread" : "Mark as read", run: () => nwRead(e, !e.read) }, { label: e.starred ? "Remove the star" : "Star", run: () => nwStar(e) }, ...lkItems(LK_MAKE.article(e)), { label: "Open its site", run: () => nwOriginal(e) }];
}

// ------------------------------------------------------------- doing things

// Shown at once, and taken back if Miniflux didn't take it.
async function nwRead(e, read) {
  if (e.read === read) return;
  const count = (by) => { for (const g of nw.groups) for (const f of g.feeds) if (f.id === e.feed) { f.unread = Math.max(0, f.unread + by); g.unread = Math.max(0, g.unread + by); nw.unread = Math.max(0, nw.unread + by); } };
  const put = (now) => { e.read = now; count(now ? -1 : 1); nwSide(); nwRows(); if (nw.open === e) nwBar(); };
  put(read);
  if (!(await nwTry(() => nwDo("read", { ids: [e.id], read })))) put(!read);
}
async function nwStar(e) {
  const put = () => { e.starred = !e.starred; nwRows(); if (nw.open === e) nwBar(); };
  put();
  if (!(await nwTry(() => nwDo("star", { id: e.id, on: e.starred })))) put();
}
async function nwReadAll(view) {
  const n = view === "unread" || view === "all" ? nw.unread : view.startsWith("feed") ? nwAllFeeds().find((f) => `feed-${f.id}` === view)?.unread : nw.groups.find((g) => `category-${g.id}` === view)?.unread;
  if (!n) return toast("Nothing unread there.");
  if (!(await confirmDialog({ title: `Mark ${n} ${n === 1 ? "article" : "articles"} as read?`, body: nwName(view === "all" ? "unread" : view) === "Unread" ? "In every feed." : `In ${nwName(view)}.`, button: "Mark as read" }))) return;
  if (!(await nwTry(() => nwDo("read-all", { view })))) return;
  await nwTry(nwFeeds);
  nwFirst();
}
function nwOriginal(e) { if (/^https?:\/\//i.test(e.url)) window.open(e.url, "_blank", "noopener,noreferrer"); else toast("This article has no address of its own."); }

// ------------------------------------------------------------- an article

function nwOpen(e) {
  nw.open = e;
  nwRead(e, true);
  nwRows();
  nwReader();
  $("nw-rows").querySelector(".ml-row.on")?.scrollIntoView?.({ block: "nearest" });
}
function nwShut() { nw.open = null; nwRows(); nwReader(); }
function nwStep(by) {
  const at = nw.list.findIndex((e) => e === nw.open || e.id === nw.open?.id), to = nw.list[at < 0 ? 0 : at + by];
  if (to) nwOpen(to);
  if (at + by >= nw.list.length - 3) nwMore();
}
function nwBar() {
  const bar = $("nw-bar"), e = nw.open;
  if (!bar || !e) return;
  const icon = (name, label, run, cls = "") => { const b = el("button", { type: "button", class: `mu-icon ${cls}`, title: label, "aria-label": label }, svg(NW_ICONS[name])); b.addEventListener("click", run); return b; };
  const back = el("button", { type: "button", class: "mu-button secondary ml-back" }, svg(NW_ICONS.back), "Articles");
  back.addEventListener("click", nwShut);
  const full = el("button", { type: "button", class: `mu-button ${nw.full[e.feed] ? "primary" : "secondary"}`, "aria-pressed": String(Boolean(nw.full[e.feed])), title: "Fetch it from its site, for all of this feed's articles" }, "Whole article");
  full.addEventListener("click", () => { if (nw.full[e.feed]) delete nw.full[e.feed]; else nw.full[e.feed] = true; nwKeep(); nwReader(); });
  const open = el("button", { type: "button", class: "mu-button secondary" }, "Open its site");
  open.addEventListener("click", () => nwOriginal(e));
  bar.replaceChildren(back, icon("newer", "The one before (K)", () => nwStep(-1)), icon("older", "The next one (J)", () => nwStep(1)), icon("star", e.starred ? "Remove the star (S)" : "Star (S)", () => nwStar(e), e.starred ? "on mu-fill" : ""),
    icon("unread", e.read ? "Mark as unread (M)" : "Mark as read (M)", () => nwRead(e, !e.read), e.read ? "" : "on"), full, open);
}
function nwReader() {
  const box = $("nw-reader"), e = nw.open;
  if (!box) return;
  $("nw-split").classList.toggle("reading", Boolean(e));
  if (!e) return box.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, nw.list.length || nw.busy ? "Pick an article to read it." : "")));
  const facts = [e.from, e.author, nwWhen(e.date, true), e.minutes ? `${e.minutes} min` : ""].filter(Boolean).join(" · ");
  const comments = /^https?:\/\//i.test(e.comments) ? [el("a", { class: "ml-file", href: e.comments, target: "_blank", rel: "noopener noreferrer" }, "Comments")] : [];
  const files = [...comments, ...e.files.map((f) => el("a", { class: "ml-file", href: f.url, target: "_blank", rel: "noopener noreferrer" }, el("span", {}, decodeURIComponent(f.url.split("?")[0].split("/").pop().replace(/%(?![0-9a-f]{2})/gi, "%25")) || "File"), el("small", {}, f.type)))];
  box.replaceChildren(el("div", { class: "ml-bar", id: "nw-bar" }), el("header", { class: "ml-head" }, el("h1", { dir: "auto" }, e.title || "Untitled"), el("p", { class: "ml-date", dir: "auto" }, facts)),
    ...(files.length ? [el("div", { class: "ml-files" }, ...files)] : []), nwFrame(e), lkSection(LK_MAKE.article(e), { seen: true }));
  nwBar();
  box.scrollTop = 0;
}
// The article's page, as tall as what's in it (same-origin only so that can
// be measured; the sandbox lets nothing run).
function nwFrame(e) {
  const full = Boolean(nw.full[e.feed]), note = el("p", { class: "ml-note" }, full ? "Fetching the whole article…" : "Loading…");
  const holder = el("div", {}, note);
  fetchPage();
  async function fetchPage() {
    const src = `/api/news/page?id=${e.id}${full ? "&full=1" : ""}`;
    const frame = el("iframe", { class: "ml-frame nw-frame", title: e.title || "The article", sandbox: "allow-same-origin allow-popups allow-popups-to-escape-sandbox", referrerpolicy: "no-referrer", src });
    let width = 0;
    const fit = () => {
      const doc = frame.contentDocument;
      if (!doc?.body) return;
      const at = $("nw-reader")?.scrollTop;
      frame.style.height = "0";
      frame.style.height = `${Math.min(Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight) + 18, 120000)}px`;
      if (at !== undefined && $("nw-reader")) $("nw-reader").scrollTop = at;
    };
    frame.addEventListener("load", () => {
      const doc = frame.contentDocument;
      if (!doc || doc.contentType !== "text/html") { // an error, as JSON
        let why = "";
        try { why = JSON.parse(doc.body.textContent).error; } catch { /* no reason given */ }
        frame.remove();
        note.textContent = full ? `${why || "Its site didn't give it"}. Press Whole article again for what the feed has.` : `${why || "It can't be read right now"}.`;
        return;
      }
      note.remove();
      fit();
      for (const img of doc.images) if (!img.complete) { img.addEventListener("load", fit); img.addEventListener("error", fit); }
      doc.addEventListener("keydown", (k) => { if ((/^[jksmv]$/.test(k.key) || KEY_ALL.some((a) => a.scope === "news" && keysOf(a).includes(keyWritten(k)))) && !k.ctrlKey && !k.metaKey && !k.altKey) $("nw-reader")?.dispatchEvent(new KeyboardEvent("keydown", { key: k.key, bubbles: true })); });
    });
    new ResizeObserver(() => { if (frame.clientWidth !== width) { width = frame.clientWidth; fit(); } }).observe(frame);
    holder.append(frame);
  }
  return holder;
}

// ------------------------------------------------------------- following

function nwAddDialog() {
  const url = el("input", { class: "field-input", type: "text", inputmode: "url", placeholder: "A site or a feed: example.com", "aria-label": "Address", autocomplete: "off", autocapitalize: "off", spellcheck: "false" });
  const where = el("select", { class: "field-input", "aria-label": "Category" }, ...nw.groups.map((g) => el("option", { value: g.id }, g.title)), el("option", { value: "new" }, "New category…"));
  const group = el("input", { class: "field-input", type: "text", placeholder: "The category's name", "aria-label": "The category's name", hidden: "" });
  where.addEventListener("change", () => { group.hidden = where.value !== "new"; if (!group.hidden) group.focus(); });
  const said = el("p", { class: "ml-problem", role: "alert" }), choices = el("div", { class: "nw-choices" });
  const ok = el("button", { type: "submit", class: "mu-button primary" }, "Follow"), cancel = el("button", { type: "button", class: "mu-button secondary" }, "Cancel"), file = el("input", { type: "file", accept: ".opml,.xml", hidden: "" }), pick = el("button", { type: "button", class: "mu-link nw-import" }, "Import from another reader (OPML)");
  cancel.addEventListener("click", closeModal);
  const go = async (address) => {
    if (!address) return url.focus();
    if (where.value === "new" && !group.value.trim()) return group.focus();
    ok.disabled = true;
    said.textContent = "";
    choices.replaceChildren(el("p", { class: "ml-note" }, "Looking for its feed…"));
    try {
      const got = await nwDo("add", { url: address, ...(where.value === "new" ? { newCategory: group.value.trim() } : { category: Number(where.value) }) });
      if (got.choices) return choices.replaceChildren(el("p", { class: "ml-note" }, "It has several feeds. Which one?"), ...got.choices.map((c) => { const b = el("button", { type: "button", class: "mu-nav", title: c.url }, svg(NW_ICONS.feed), el("span", {}, c.title)); b.addEventListener("click", () => go(c.url)); return b; }));
      closeModal();
      await nwFeeds();
      nwPick(`feed-${got.feed}`);
    } catch (e) { choices.replaceChildren(); said.textContent = `${e.message}.`; } finally { ok.disabled = false; }
  };
  pick.addEventListener("click", () => file.click());
  file.addEventListener("change", async () => {
    if (!file.files[0]) return;
    choices.replaceChildren(el("p", { class: "ml-note" }, "Importing…"));
    try { await nwPost("import", { opml: await file.files[0].text() }); closeModal(); toast("Imported. The articles come in over the next minutes."); nwLoad(); } catch (e) { choices.replaceChildren(); said.textContent = `${e.message}.`; }
  });
  const form = el("form", {}, url, where, group, said, choices, pick, file, el("div", { class: "dialog-actions" }, cancel, ok));
  form.addEventListener("submit", (e) => { e.preventDefault(); if (!ok.disabled) go(url.value.trim()); });
  openModal(el("div", { class: "dialog material nw-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Follow a site" }, el("h2", {}, "Follow a site"), form));
  url.focus();
}

// ------------------------------------------------------------- connecting

function nwConnectPage(why = "") {
  Object.assign(nw, { page: "connect", open: null });
  nw.ask++;
  nw.busy = false;
  nwSide();
  const s = nw.status || {}, page = el("div", { class: "mu-page" }, el("header", { class: "mu-head" }, el("h1", {}, "Miniflux")));
  $("nw-main").replaceChildren(page);
  const form = el("form", { class: "ml-form" });
  page.append(form);
  if (s.connected && !s.local && !why) {
    const off = el("button", { type: "button", class: "mu-button secondary" }, "Disconnect"), back = el("button", { type: "button", class: "mu-button primary" }, "Back to the news");
    off.addEventListener("click", async () => { if (await nwTry(() => nwPost("connect", { token: "" }))) { Object.assign(nw, { groups: [], list: [], status: null }); nwLoad(); } });
    back.addEventListener("click", () => nwPick(nw.view));
    return form.append(el("p", {}, `Connected as ${s.user}. Your feeds, what's read and what's starred are Miniflux's, so its own page and your phone's reader have the same.`), el("div", { class: "mu-head-actions" }, back, off));
  }
  const url = el("input", { class: "field-input", type: "url", placeholder: "https://rss.example.com", "aria-label": "Miniflux's address", autocomplete: "off", spellcheck: "false" });
  const token = el("input", { class: "field-input", type: "password", placeholder: "Miniflux API key", "aria-label": "Miniflux API key", autocomplete: "off" }), said = el("p", { class: "ml-problem", role: "alert" }), go = el("button", { type: "submit", class: "mu-button primary" }, "Connect");
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled) return;
    if (!token.value.trim()) return token.focus();
    go.disabled = true;
    const got = await nwPost("connect", { token: token.value.trim(), url: url.value.trim() }).catch((x) => ({ error: `${x.message}.` }));
    go.disabled = false;
    if (!got.ok) { said.textContent = got.error; return; }
    toast(`Connected as ${got.user}.`);
    nwLoad();
  });
  if (s.local && !why) {
    const back = el("button", { type: "button", class: "mu-button secondary" }, "Back to the news"), file = s.local.replace("/user/", "");
    back.addEventListener("click", () => nwPick(nw.view));
    form.append(el("p", {}, `News works without it: it fetches the sites you follow itself, and keeps the list in ${file}, in your storage.`),
      el("p", {}, `With Miniflux, a feed reader that runs on your own machine, your phone's reader can have the same news, with the same articles read and starred.${s.found ? "" : " It isn't among your apps here: install it from the App Store, or give the address of one you have."} News then shows Miniflux's sites. To take yours along, import ${file} with Follow a site afterwards.`), el("div", { class: "mu-head-actions" }, back));
  } else form.append(el("p", {}, why || (s.found ? "News shows the sites you follow, from Miniflux, a feed reader that runs on your own machine." : "News shows the sites you follow, from Miniflux, a feed reader that runs on your own machine. It isn't among your apps here: install it from the App Store, or give the address of one you have.")));
  form.append(el("p", {}, "In Miniflux, open Settings, API Keys, make one for adlerOS, and paste it here."), ...(s.fixed ? [] : [el("label", { class: "ml-field" }, s.found ? "Address (only if it isn't the one among your apps)" : "Address", url)]), el("label", { class: "ml-field" }, "API key", token), said, go);
}
