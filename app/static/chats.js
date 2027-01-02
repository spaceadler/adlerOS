// Chats: WhatsApp, Instagram, Telegram, Signal and Discord in one window, over
// Matrix and its bridges. This is the window, its list and its settings; a
// chat's messages are in chats-room.js, writing in chats-write.js.
// Everything in a chat comes from outside, names too. It's only ever drawn as
// text (el's children), each piece with its own writing direction, and nothing
// in it is fetched from anywhere but adlerOS.
// While the window's open it asks adlerOS for news, which answers as soon as a
// chat changes.
// Uses $, el, svg, api, toast, showLock, state, openApp, openWindow, closeWindow,
// toggleWindow, registerWindow, registerNav, sideToggle, menuOn, confirmDialog,
// isOpen, winLoad, winSave, lkItem, lkChat, and Mail's list and form styles (ml-),
// lkItems.
"use strict";

const CH_ICONS = {
  all: ["M4 5h16v11H9l-5 4z"], unread: ["M4 5h16v11H9l-5 4z", "M12 10.5h.01"], old: ["M4 7h16v12H4z", "M3 4h18v3H3z", "M10 11h4"], bots: ["M7 9h10v9H7z", "M12 9V5", "M10 13h.01", "M14 13h.01", "M4 13v2", "M20 13v2"],
  search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"], close: ["M18 6 6 18", "M6 6l12 12"], back: ["m15 18-6-6 6-6"], settings: ["M4 7h10", "M18 7h2", "M16 5v4", "M4 17h2", "M10 17h10", "M8 15v4"],
  link: ["M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1", "M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"], reply: ["m9 7-5 5 5 5", "M4 12h10a6 6 0 0 1 6 6"], react: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "M8.5 14a4 4 0 0 0 7 0", "M9 9.5h.01", "M15 9.5h.01"],
  more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"], file: ["M6 3h8l4 4v14H6z", "M14 3v4h4"], play: ["M8 5v14l11-7z"], down: ["M12 5v14", "m6 13 6 6 6-6"], attach: ["M12 5v14", "M5 12h14"], send: ["M12 20V5", "m6 11 6-6 6 6"],
};
const CH_KINDS = { image: "Photo", video: "Video", audio: "Recording", file: "File", sticker: "Sticker", location: "A place", other: "Something only Element shows" };
const ch = { built: false, status: null, list: [], archive: [], at: 0, ready: false, invites: 0, view: "all", q: "", found: null, page: "chats", room: null, out: [], drafts: new Map(), loop: 0, wait: null };

async function chApi(path, options) {
  const { status, body } = await api(`/api/chats/${path}`, options).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw Object.assign(new Error(body?.error || (status === 401 ? "Log in again" : "Chats can't reach adlerOS's server right now")), { status, bot: Boolean(body?.bot) });
  return body;
}
const chPost = (what, body) => chApi(what, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const chDot = (text) => (/[.!?]$/.test(text) ? text : `${text}.`);
const chButton = (label, kind, run) => { const b = el("button", { type: "button", class: `mu-button ${kind}` }, label); b.addEventListener("click", run); return b; };

// Nodes in this order, and only what changed is made again: a film that plays
// goes on, and the keyboard's place stays. wanted: [{key, sig, make}].
function chFill(box, wanted) {
  const have = box.chHave || new Map(), next = new Map(), at = document.activeElement;
  let refocus = null;
  for (const w of wanted) {
    const old = have.get(w.key), same = old?.sig === w.sig;
    next.set(w.key, same ? old : { sig: w.sig, node: w.make() });
    if (old && !same && at && old.node.contains(at)) refocus = next.get(w.key).node;
  }
  const keep = new Set([...next.values()].map((x) => x.node));
  for (const n of [...box.childNodes]) if (!keep.has(n)) n.remove();
  let spot = box.firstChild;
  for (const n of keep) { if (spot === n) spot = n.nextSibling; else box.insertBefore(n, spot); }
  box.chHave = next;
  refocus?.focus({ preventScroll: true });
}

// ------------------------------------------------------------- the window

async function openChats() {
  chBuild();
  openWindow("chats");
  if (ch.status?.connected && ch.ready && ch.page === "chats") return chResume();
  await chLoad();
}
function toggleChats() { toggleWindow("chats", () => openChats()); }
function closeChats() { chRest(); closeWindow("chats"); }
// From Settings: open at the page to connect.
async function chConnect() { await openChats(); chSettingsPage(); }

function chBuild() {
  if (ch.built) return;
  ch.built = true;
  ch.view = winLoad("adleros.chats", "all");
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Chats" }, svg(CH_ICONS.close));
  close.addEventListener("click", closeChats);
  const search = el("input", { class: "field-input mu-search", id: "ch-search", type: "search", placeholder: "Search", "aria-label": "Search chats and messages", spellcheck: "false", autocomplete: "off" });
  search.addEventListener("input", () => chSearch(search.value));
  const section = el("section", { id: "chats", class: "sheet music-app chats-app", "aria-label": "Chats", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "ch-shell" },
      el("aside", { class: "mu-side" }, el("label", { class: "mu-search-box" }, svg(CH_ICONS.search), search), el("nav", { class: "mu-side-nav", id: "ch-side", "aria-label": "Which chats" })),
      el("main", { class: "mu-main ml-main", id: "ch-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("ch-shell").append(sideToggle(section, "chats"));
  registerWindow("chats", { title: "Chats", close: closeChats, hide: closeChats, dock: "chats", size: [1120, 760] });
  registerNav("chats", (dir) => { if (dir < 0 && ch.room) chShut(); });
  section.addEventListener("keydown", chKeys);
  for (const type of ["focusin", "pointerdown"]) section.addEventListener(type, () => chRead());
  document.addEventListener("visibilitychange", () => { if (!isOpen("chats") || !ch.ready) return; if (document.hidden) chRest(); else chResume(); });
}
// Up and down in the list; Escape: the answer you were writing, then the chat.
function chKeys(e) {
  if (e.altKey || e.ctrlKey || e.metaKey) return;
  const row = e.target.closest?.(".ch-row");
  if (row && (e.key === "ArrowDown" || e.key === "ArrowUp")) {
    const rows = [...$("ch-rows").querySelectorAll(".ch-row")];
    e.preventDefault();
    rows[rows.indexOf(row) + (e.key === "ArrowDown" ? 1 : -1)]?.focus();
  } else if (e.key === "Escape" && ch.room && !e.target.matches?.("input")) {
    e.stopPropagation();
    if (ch.room.reply) chReply(null);
    else chShut();
  }
}

function chSay(text, again) {
  const box = el("div", { class: "mu-empty" }, el("p", {}, text));
  if (again) box.append(chButton("Try again", "secondary", again));
  $("ch-main").replaceChildren(box);
}
async function chLoad() {
  chRest();
  chSay("Opening your chats…");
  try {
    ch.status = await chApi("status");
    if (!ch.status.connected || ch.status.error === "refused") return chSettingsPage();
    await chFetch();
  } catch (e) { return e.status === 409 ? chSettingsPage() : chSay(chDot(e.message), chLoad); }
  chMain();
  chListen();
}
function chMain() {
  ch.page = "chats";
  const split = el("div", { class: "ml-split ch-split", id: "ch-split" },
    el("div", { class: "ml-list" }, el("div", { class: "ml-list-head" }, el("div", {}, el("h1", { id: "ch-title" }), el("p", { id: "ch-sub", role: "status" }))), el("div", { class: "ml-rows", id: "ch-rows" })),
    el("div", { class: "ml-reader ch-pane", id: "ch-pane" }));
  $("ch-main").replaceChildren(split);
  chList();
  if (ch.room && chEntry(ch.room.id)) chOpen(ch.room.id);
  else chShut();
}

// ------------------------------------------------------------- what's new

async function chFetch() {
  const got = await chApi("list");
  Object.assign(ch, { list: got.chats, archive: got.archive, at: got.at, ready: got.ready, invites: got.invites });
}
const chEntry = (id) => ch.list.find((c) => c.id === id) || ch.archive.find((c) => c.id === id) || null;
const chRest = () => { ch.loop++; ch.wait?.abort(); };

async function chResume() {
  try { await chFetch(); } catch (e) { if (e.status === 409) return chLoad(); }
  if (ch.page === "chats") chList();
  chCatch();
  chListen();
}
// Asks for news for as long as the window is there to show it.
async function chListen() {
  chRest();
  const turn = ch.loop;
  while (turn === ch.loop && isOpen("chats") && !document.hidden) {
    const began = Date.now();
    let rest = 250;
    try {
      ch.wait = new AbortController();
      const got = await chApi(`news?after=${ch.at}&wait=25`, { signal: ch.wait.signal });
      if (turn !== ch.loop) return;
      if (got.reset || got.at !== ch.at) await chNews(got);
      else if (Date.now() - began < 3000) rest = 5000; // answered at once with nothing: no need to hurry
    } catch (e) {
      if (turn !== ch.loop || e.status === 401) return;
      if (e.status === 409) return void chLoad();
      rest = 5000;
    }
    await new Promise((done) => setTimeout(done, rest));
  }
}
async function chNews(got) {
  await chFetch();
  if (got.reset || !got.rooms.length || ch.status.error) ch.status = await chApi("status");
  if (ch.status.error === "refused" || !ch.status.connected) return chLoad();
  if (ch.page !== "chats") return chSide();
  chList();
  if (ch.room && !chEntry(ch.room.id) && ch.ready) return chShut();
  if (ch.room && (got.reset || got.rooms.includes(ch.room.id))) await chCatch();
}

// ------------------------------------------------------------- the list

const chIsView = (c) => (ch.view === "unread" ? c.unread > 0 && !c.bot : ch.view === "bots" ? c.bot : ch.view.startsWith("app-") ? c.app === ch.view.slice(4) && !c.bot : !c.bot);
const chFold = (s) => s.normalize("NFKD").replace(/\p{M}/gu, "").toLocaleLowerCase();
const CH_VIEWS = { all: "Chats", unread: "Unread", old: "Old chats", bots: "Bridges" };

function chSide() {
  const apps = new Map(), people = ch.list.filter((c) => !c.bot);
  for (const c of people) if (c.app) apps.set(c.app, { name: c.app_name, n: (apps.get(c.app)?.n || 0) + c.unread });
  const unread = people.reduce((n, c) => n + c.unread, 0), bots = ch.list.filter((c) => c.bot);
  if (!(ch.view in CH_VIEWS || apps.has(ch.view.slice(4)))) ch.view = "all";
  const row = (view, icon, name, count) => {
    const b = el("button", { type: "button", class: `mu-nav${ch.page === "chats" && ch.view === view ? " on" : ""}`, title: name }, icon, el("span", {}, name), count ? el("em", { class: "ml-count" }, String(count)) : "");
    b.addEventListener("click", () => chPick(view));
    return b;
  };
  const set = el("button", { type: "button", class: `mu-nav mu-nav-new${ch.page === "settings" ? " on" : ""}` }, svg(CH_ICONS.settings), el("span", {}, "Chats settings"));
  set.addEventListener("click", () => chSettingsPage());
  $("ch-side").replaceChildren(...(ch.status?.connected ? [row("all", svg(CH_ICONS.all), "All chats"), row("unread", svg(CH_ICONS.unread), "Unread", unread),
    ...[...apps].sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, a]) => row(`app-${id}`, chMark(id, a.name), a.name, a.n)),
    ...(ch.archive.length ? [row("old", svg(CH_ICONS.old), "Old chats")] : []), ...(bots.length ? [row("bots", svg(CH_ICONS.bots), "Bridges", bots.reduce((n, c) => n + c.unread, 0))] : []), set] : []));
}
function chPick(view) {
  ch.view = view;
  winSave("adleros.chats", view);
  if (ch.page !== "chats") return chMain();
  if (!chBeside()) chShut();
  chList();
  $("ch-rows").scrollTop = 0;
}

// Whether the list is there beside an open chat (not in a narrow window).
const chBeside = () => $("ch-rows")?.clientHeight > 0;

// Which app a chat is from: a small round letter in its colour.
const chMark = (app, name) => el("i", { class: "ch-mark", "data-app": app, title: name, "aria-label": name, role: "img" }, [...name][0] || "");
const chMedia = (ref, more = "") => (/^[\w.:[\]-]+\/[\w-]+$/.test(ref || "") ? `/api/chats/media/${ref}${more}` : "");
function chFace(name, picture, mark = "") {
  const letter = el("span", { "aria-hidden": "true" }, [...name.trim()][0]?.toUpperCase() || "?"), src = chMedia(picture, "?w=96"), face = el("span", { class: "ch-face" }, letter);
  if (src) {
    const img = el("img", { src, alt: "", loading: "lazy" });
    img.addEventListener("error", () => img.remove());
    face.append(img);
  }
  if (mark) face.append(mark);
  return face;
}
const chClock = (ms) => new Date(ms).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const chDays = (ms) => Math.round((new Date().setHours(0, 0, 0, 0) - new Date(ms).setHours(0, 0, 0, 0)) / 86400000);
function chWhen(ms) {
  const days = chDays(ms), at = new Date(ms);
  return days <= 0 ? chClock(ms) : days === 1 ? "Yesterday" : days < 7 ? at.toLocaleDateString([], { weekday: "short" }) : at.toLocaleDateString([], { day: "numeric", month: "short", ...(at.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
}
const chWords = (m) => m.text || CH_KINDS[m.kind] || "";

function chRow(c, { name = c.name, line, time, run, on = false, cls = "" }) {
  const b = el("button", { type: "button", class: `ch-row${on ? " on" : ""}${c.unread ? " unread" : ""}${cls}`, "data-id": c.id, ...(on ? { "aria-current": "true" } : {}) }, chFace(c.name, c.picture, c.app ? chMark(c.app, c.app_name) : ""),
    el("span", { class: "ch-row-text" }, el("span", { class: "ml-row-top" }, el("b", { dir: "auto" }, name), time ? el("time", {}, chWhen(time)) : ""),
      el("span", { class: "ml-row-sub" }, line, c.unread ? el("em", { class: "ch-unread", title: `${c.unread} unread` }, c.unread > 99 ? "99+" : String(c.unread)) : "")));
  b.addEventListener("click", run);
  return b;
}
function chLast(c) {
  if (c.encrypted) return el("span", {}, "Encrypted, open it in Element");
  const m = c.last, who = !m ? "" : m.mine ? "You" : c.direct ? "" : m.name;
  return el("span", {}, ...(who ? [el("bdi", {}, who), ": "] : []), m ? el("bdi", {}, chWords(m)) : "");
}

function chList() {
  chSide();
  const q = chFold(ch.q.trim()), from = ch.view === "old" ? ch.archive : q ? [...ch.list, ...ch.archive] : ch.list.filter(chIsView);
  const rows = from.filter((c) => !q || chFold(c.name).includes(q)), here = ch.room?.id;
  $("ch-title").textContent = q ? "Search" : CH_VIEWS[ch.view] || ch.list.find((c) => c.app === ch.view.slice(4))?.app_name || "Chats";
  $("ch-sub").textContent = ch.status?.error === "unreachable" ? "Matrix isn't answering. This is from before." : !ch.ready ? "Reading your chats. The first time takes a while." : ch.view === "bots" && !q ? "Here you talk to the bridges, not to people." : ch.view === "old" && !q ? "Brought in from Beeper. Nothing new comes in here." : "";
  const note = (key, text, button = "") => ({ key, sig: text, make: () => el("div", { class: "ml-note" }, text, button) });
  const out = rows.map((c) => ({ key: c.id, sig: JSON.stringify([c, c.id === here, c.last && chWhen(c.last.time)]), make: () => menuOn(chRow(c, { line: chLast(c), time: c.last?.time, on: c.id === here, run: () => chOpen(c.id) }), () => chRowMenu(c)) }));
  if (!rows.length) out.push(note("none", q ? "No chat with that name." : ch.view === "unread" ? "You've read everything." : ch.ready ? "No chats here." : ""));
  if (ch.invites && ch.view === "all" && !q) out.push(note("asked", `${ch.invites === 1 ? "Somebody asks" : `${ch.invites} ask`} you into a chat. You answer that in Element.`, chElementButton()));
  if (q) out.push(...chFoundRows());
  chFill($("ch-rows"), out);
}
const chRowMenu = (c) => [{ label: "Open", run: () => chOpen(c.id) }, ...lkItems(lkChat(c)),
  c.unread && c.last && { label: "Mark as read", run: () => chPost("read", { room: c.id, id: c.last.id }).then(chFetch).then(chList, (e) => toast(chDot(e.message))) }];

// The app Matrix's chats are seen in otherwise, for what Chats can't do.
const chElement = () => state.apps.find((a) => a.known === "matrix" || a.id === "matrix");
function chElementButton(kind = "secondary") {
  return chElement()?.url ? chButton("Open Element", kind, () => openApp(chElement())) : "";
}

// ------------------------------------------------------------- searching

let chSearchTimer = null;
function chSearch(q) {
  Object.assign(ch, { q, found: null });
  if (!ch.ready) return;
  clearTimeout(chSearchTimer);
  if (ch.page !== "chats") chMain();
  if (q.trim() && !chBeside()) chShut();
  chList();
  if (q.trim().length > 1) chSearchTimer = setTimeout(() => chFind(), 450);
}
async function chFind(at = "") {
  const q = ch.q;
  const got = await chApi(`search?q=${encodeURIComponent(q.trim())}${at ? `&at=${encodeURIComponent(at)}` : ""}`).catch((e) => ({ error: chDot(e.message) }));
  if (q !== ch.q) return; // you typed on
  ch.found = { ...got, results: [...(at ? ch.found?.results || [] : []), ...(got.results || [])] };
  if (ch.page === "chats") chList();
}
function chFoundRows() {
  const f = ch.found;
  if (ch.q.trim().length < 2) return [];
  const title = (text) => ({ key: `say ${text}`, sig: "", make: () => el("p", { class: "mu-side-title" }, text) });
  if (!f) return [title("Messages"), { key: "wait", sig: "", make: () => el("p", { class: "ml-note" }, "Searching…") }];
  const more = f.next ? [{ key: "more", sig: f.next, make: () => chButton("More", "secondary", () => chFind(f.next)) }] : [];
  if (f.error || !f.results.length) return [title("Messages"), { key: "no", sig: f.error || "", make: () => el("p", { class: "ml-note" }, f.error || "No message with these words.") }, ...more];
  return [title("Messages"), ...f.results.map((m) => ({ key: `found ${m.id}`, sig: JSON.stringify(m), make: () => chRow({ id: m.room, name: m.chat, picture: "", app: m.app, app_name: m.app_name, unread: 0 },
    { line: el("span", {}, el("bdi", {}, m.mine ? "You" : m.name), ": ", el("bdi", {}, chWords(m))), time: m.time, cls: " found", run: () => chOpen(m.room, m.id) }) })), ...more];
}

// ------------------------------------------------------------- connecting, and its settings

function chSettingsPage() {
  Object.assign(ch, { page: "settings", room: null });
  chSide();
  const s = ch.status || {}, page = el("div", { class: "mu-page" }, el("header", { class: "mu-head" }, el("h1", {}, s.connected && !s.error ? "Chats settings" : "Matrix")));
  $("ch-main").replaceChildren(page);
  page.append(s.connected && s.error !== "refused" ? chChoices(s) : chLogin(s));
}
function chSwitch(name, tells, on, run) {
  const b = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(on), "aria-label": name }, el("span"));
  b.addEventListener("click", async () => {
    const want = b.getAttribute("aria-checked") !== "true";
    try { ch.status = await run(want); b.setAttribute("aria-checked", String(want)); } catch (e) { toast(chDot(e.message)); }
  });
  return el("div", { class: "alert-row" }, el("div", { class: "alert-words" }, el("div", {}, name), el("div", { class: "row-detail" }, tells)), b);
}
function chChoices(s) {
  const off = async () => {
    if (!(await confirmDialog({ title: "Disconnect Chats?", body: "adlerOS forgets its login. Your chats stay in Matrix, and the apps stay linked there.", button: "Disconnect" }))) return;
    try { await chPost("disconnect", {}); } catch (e) { return toast(chDot(e.message)); }
    Object.assign(ch, { list: [], archive: [], out: [], ready: false, room: null, status: null });
    ch.drafts.clear();
    chLoad();
  };
  return el("div", { class: "ml-form ch-choices" },
    chSwitch("Let people see you've read it", "Their app shows that you read their message, as WhatsApp does it. Off, only you know.", !s.quiet, (on) => chPost("settings", { quiet: !on })),
    chSwitch("Show the message in notifications", "Off, a notification says who wrote and in which chat. It can go out by email too, if you turn that on in Settings.", s.tell_text, (on) => chPost("settings", { tell_text: on })),
    chSwitch("Tell me who's waiting for an answer", "Between six and nine in the evening, once: who wrote to you hours or days ago and has no answer. Their names, not what they wrote.", s.tell_waiting, (on) => chPost("settings", { tell_waiting: on })),
    el("p", {}, `Connected as ${s.user}. Linking WhatsApp or another app, starting a chat, calls and encrypted chats are Element's.`),
    el("div", { class: "mu-head-actions" }, chButton("Back to your chats", "primary", () => chMain()), chElementButton(), chButton("Disconnect", "secondary", off)));
}
function chLogin(s) {
  const field = (name, attrs) => { const i = el("input", { class: "field-input", autocomplete: "off", spellcheck: "false", autocapitalize: "off", ...attrs }); return [i, el("label", { class: "ml-field" }, name, i)]; };
  const [user, userField] = field("Your name there", { type: "text", placeholder: "anna", autocomplete: "username" }), [word, wordField] = field("Password", { type: "password", autocomplete: "current-password" });
  const [url, urlField] = field(s.url ? "Address (only if it isn't the one among your apps)" : "Address", { type: "url", placeholder: s.url || "https://matrix.example.com" });
  const said = el("p", { class: "ml-problem", role: "alert" }, s.error === "refused" ? "Matrix no longer takes the login adlerOS had. Log in again." : ""), go = el("button", { type: "submit", class: "mu-button primary" }, "Connect");
  const form = el("form", { class: "ml-form" }, el("p", {}, "WhatsApp, Instagram, Telegram, Signal and Discord in one window. Your own Matrix server has the chats, and its bridges talk to the apps. You link an app once, in Element."),
    el("p", {}, "adlerOS logs in once with your password and doesn't keep it. It keeps the session Matrix gives it, called adlerOS, which you can end in Element too."), userField, wordField, urlField, said, go);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled) return;
    const empty = [user, word].find((i) => !i.value.trim());
    if (empty) return empty.focus();
    go.disabled = true;
    said.textContent = "";
    try {
      await chPost("connect", { user: user.value.trim(), password: word.value, url: url.value.trim() });
      word.value = "";
      chLoad();
    } catch (x) { said.textContent = chDot(x.message); }
    go.disabled = false;
  });
  return form;
}
