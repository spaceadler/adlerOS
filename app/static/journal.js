// Journal: your dated notes as a journal. The parts (Diary, Dreams…) down
// the side with a month to pick days from, the entries, and the one you're
// reading, with the one before and after a key away (← and →).
// An entry is a note in your storage, as Luna has it: written here as
// Markdown, shown the way Luna shows it, saved as you type. If it changed
// somewhere else meanwhile, nothing is written over: you choose.
// A locked part's entries are encrypted here first (journal-lock.js).
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, registerNav, toggleWindow, sideToggle, confirmDialog,
// nameDialog, filePicker, filesPost, openMenu, openLuna, openFiles, fileUrl,
// winLoad, winSave, mdRender, mdDate, isOpen, jl… (journal-lock.js), jn… (journal-numbers.js), and Mail's list styles (ml-),
// lkItem, lkSection, LK_MAKE.
"use strict";

const JR_ICONS = {
  book: ["M5 4h12a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z", "M5 18a2 2 0 0 1 2-2h12", "M9 8h6"], all: ["M4 6h16", "M4 12h16", "M4 18h10"], plus: ["M12 5v14", "M5 12h14"],
  write: ["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"], search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"], close: ["M18 6 6 18", "M6 6l12 12"],
  back: ["m15 18-6-6 6-6"], on: ["m9 18 6-6-6-6"], older: ["M19 12H5", "m11 6-6 6 6 6"], newer: ["M5 12h14", "m13 6 6 6-6 6"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"],
  lock: ["M6 11h12v9H6z", "M9 11V7.5a3 3 0 0 1 6 0V11"], unlocked: ["M6 11h12v9H6z", "M9 11V7.5a3 3 0 0 1 5.8-1"],
};
const JR_WAIT = 1000; // saved this long after the last letter
const jr = { built: false, data: null, part: "*", q: "", hits: null, open: null, month: null, ask: 0, searchAsk: 0 };

// ------------------------------------------------------------- the window

async function openJournal() {
  jrBuild();
  openWindow("journal");
  await jrLoad();
}
// Today's entry, to write (Overview): the one there is, or a new one.
async function jrToday(e) {
  await openJournal();
  if (jr.data?.folder) await jrNew(jrDay(new Date()), e);
}
// One of its entries, by its path (Your Year).
async function openJournalAt(path) {
  await openJournal();
  const e = jr.data?.folder && jrAll().find((x) => x.path === path);
  if (e) await jrOpen(e); else toast("That entry isn't there any more.");
}
function toggleJournal() { toggleWindow("journal", () => openJournal()); }
function closeJournal() { jrSave().then((ok) => { if (ok) jlLockAll(); }); closeWindow("journal"); }

function jrBuild() {
  if (jr.built) return;
  jr.built = true;
  jr.part = winLoad("adleros.journalPart", "*");
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Journal" }, svg(JR_ICONS.close));
  close.addEventListener("click", closeJournal);
  const search = el("input", { class: "field-input mu-search", id: "jr-search", type: "search", placeholder: "Search your journal", spellcheck: "false", autocomplete: "off" });
  let timer = null;
  search.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => jrSearch(search.value.trim()), 250); });
  const section = el("section", { id: "journal", class: "sheet music-app journal-app", "aria-label": "Journal", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "jr-shell" },
      el("aside", { class: "mu-side", id: "jr-side" }, el("div", { id: "jr-write" }), el("label", { class: "mu-search-box" }, svg(JR_ICONS.search), search),
        el("nav", { class: "mu-side-nav", id: "jr-parts", "aria-label": "Parts" }), el("div", { class: "jr-month", id: "jr-month" })),
      el("main", { class: "mu-main ml-main", id: "jr-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("jr-shell").append(sideToggle(section, "journal"));
  registerWindow("journal", { title: "Journal", close: closeJournal, hide: closeJournal, dock: "journal", size: [1100, 740] });
  registerNav("journal", (dir) => jrStep(dir));
  section.addEventListener("keydown", (e) => {
    const dir = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (!dir || e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.target.closest("input, textarea, select, .jr-month")) return;
    e.preventDefault();
    jrStep(dir);
  });
  // Unsaved letters, as the page goes: written with the request that outlives it.
  addEventListener("pagehide", () => jrSave(true));
  // Encrypting can't finish as a page goes: the browser asks you first.
  addEventListener("beforeunload", (e) => { if (jl.busy || (jr.open?.locked && (jr.open.dirty || jr.open.saving))) e.preventDefault(); });
  jlWatch(section);
  document.addEventListener("visibilitychange", () => { if (document.hidden) jrSave(); else if (isOpen("journal")) jrLoad(true); });
}

const jrQuery = (path) => api(path).catch(() => ({ status: 0, body: null }));
const jrPost = (what, body) => api(`/api/journal/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0, body: null }));

async function jrLoad(quiet = false) {
  const ask = ++jr.ask;
  if (!jr.data) $("jr-main").replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, "Opening your journal…")));
  const { status, body } = await jrQuery("/api/journal");
  if (ask !== jr.ask) return;
  if (status === 401) return showLock();
  if (status !== 200) {
    if (quiet || jr.data) return;
    const again = el("button", { type: "button", class: "mu-button secondary" }, "Try again");
    again.addEventListener("click", () => jrLoad());
    return $("jr-main").replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, body?.error || "Journal can't reach adlerOS's server right now."), again));
  }
  jr.data = body;
  if (jr.part !== "*" && !body.parts.some((p) => p.id === jr.part)) jr.part = "*";
  if (!body.folder) return jrStartPage();
  for (const p of body.parts) if (jlOpen(p.id)) jlRead(p);
  jrSide();
  if (!$("jr-split")) jrShell(); else jrRows();
  if (jr.open && !jr.open.dirty && !jr.open.editing) {
    const now = jrAll().find((e) => e.path === jr.open.path);
    if (!now) { jr.open = null; jrRead(); } else if (now.mtime !== jr.open.mtime) jrOpen(now);
  }
}

// No journal yet: a new one, or a folder you have.
function jrStartPage() {
  for (const id of ["jr-write", "jr-parts", "jr-month"]) $(id).replaceChildren();
  const make = el("button", { type: "button", class: "mu-button primary" }, "Start a journal");
  make.addEventListener("click", () => jrChoose({ start: true }));
  const pick = el("button", { type: "button", class: "mu-button secondary" }, "Use a folder I have");
  pick.addEventListener("click", jrPickFolder);
  $("jr-main").replaceChildren(el("div", { class: "mu-empty" }, el("h2", {}, "Journal"),
    el("p", {}, "A journal is a folder of notes, one a day. They stay ordinary files in your storage, so Luna and your sync have them too."), el("div", { class: "mu-head-actions" }, make, pick)));
}
async function jrPickFolder() {
  const path = await filePicker({ title: "The folder your journal is in", folder: true, start: jr.data?.folder || "/user" });
  if (path) jrChoose({ path });
}
async function jrChoose(what) {
  await jrSave();
  const { status, body } = await jrPost("folder", what);
  if (status !== 200) return toast(body?.error || "That didn't work.");
  Object.assign(jr, { data: null, open: null, part: "*", month: null });
  $("jr-main").replaceChildren();
  jrLoad();
}

// ------------------------------------------------------------- the side

const jrParts = () => (jr.data?.parts || []).filter((p) => jr.part === "*" || p.id === jr.part);
const jrWith = (p) => p.entries.map((e) => ({ ...e, ...(e.locked ? { line: jlLine(e) } : {}), part: p }));
const jrAll = () => (jr.data?.parts || []).flatMap(jrWith);
// What's listed, newest first; the undated ones after.
function jrList() {
  const list = jr.hits ? jr.hits.map((h) => ({ ...jrAll().find((e) => e.path === h.path), line: h.line })).filter((e) => e.path) : jrParts().flatMap(jrWith);
  return list.sort((a, b) => (a.date && b.date ? (a.date < b.date ? 1 : a.date > b.date ? -1 : 0) : a.date ? -1 : b.date ? 1 : a.name.localeCompare(b.name)));
}
const jrDay = (d) => mdDate("YYYY-MM-DD", d);
const jrAsDate = (text) => { const [y, m, d] = text.split("-").map(Number); return new Date(y, m - 1, d || 1); };
function jrTitle(e, long = false) {
  if (!e.date) return e.name;
  const rest = e.name.slice(e.date.length).trim();
  const said = jrAsDate(e.date).toLocaleDateString([], e.date.length === 7 ? { month: "long", year: "numeric" } : { ...(long ? { weekday: "long" } : {}), day: "numeric", month: "long", year: "numeric" });
  return rest ? `${said}, ${rest.replace(/^[-_ ]+/, "")}` : said;
}

function jrSide() {
  const write = el("button", { type: "button", class: "mu-button primary ml-write" }, svg(JR_ICONS.write), "New entry");
  write.addEventListener("click", (e) => jrNew(jrDay(), e));
  $("jr-write").replaceChildren(...(jr.data.writable ? [write] : []));
  const row = (id, name, count, lock) => {
    const b = el("button", { type: "button", class: `mu-nav${!jr.hits && jr.part === id ? " on" : ""}` }, svg(id === "*" ? JR_ICONS.all : lock ? (jlOpen(id) ? JR_ICONS.unlocked : JR_ICONS.lock) : JR_ICONS.book), el("span", {}, name), el("em", { class: "ml-count" }, String(count)));
    b.addEventListener("click", () => jrPick(id));
    const part = jr.data.parts.find((p) => p.id === id);
    if (part) b.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, jrPartMenu(part)); });
    return b;
  };
  const extra = el("button", { type: "button", class: "mu-nav mu-nav-new" }, svg(JR_ICONS.plus), el("span", {}, "New part"));
  extra.addEventListener("click", jrNewPart);
  $("jr-parts").replaceChildren(row("*", "All entries", jrAll().length), ...jr.data.parts.map((p) => row(p.id, p.name, p.entries.length, p.lock !== null)), ...(jr.data.writable ? [extra] : []), ...(jrAll().length ? [jnButton()] : []));
  jrMonth();
}
function jrPick(id) {
  Object.assign(jr, { part: id, q: "", hits: null });
  jr.searchAsk++;
  $("jr-search").value = "";
  winSave("adleros.journalPart", id);
  jrSide();
  jrRows();
}
// A part's menu: a right click on it. Its lock's items and Delete are in ⋯ too.
function jrPartMenu(part) {
  return [...jlPartItems(part), { label: "Show in Files", run: () => openFiles(part.folder) }, ...jrPartDelete(part)];
}
const jrPartDelete = (part) => (part?.id && jr.data.writable ? [{ label: "Delete this part…", destructive: true, run: () => jrDeletePart(part) }] : []);
async function jrDeletePart(part) {
  const n = part.entries.length;
  if (!(await confirmDialog({ title: `Delete “${part.name}”?`, body: `${n ? `Its ${jlMany(n)} and everything else in its folder go` : "Its folder goes"} to the Trash in Files, where you can put it back.${part.lock ? " It stays encrypted there, so keep its passphrase." : ""}`, button: "Delete", destructive: true }))) return;
  if (jr.open?.part.id === part.id) { if (!(await jrSave())) return; jr.open = null; }
  if (await filesPost("delete", { paths: [part.folder] })) { jl.keys.delete(part.id); toast(`${part.name} is in the Trash.`); }
  await jrLoad();
  jrRead();
}
async function jrNewPart() {
  const made = await jlPartDialog();
  if (!made) return;
  const { status, body } = await jrPost("part", { name: made.name, ...(made.lock ? { lock: made.lock } : {}) });
  if (status !== 200) return toast(body?.error || "That didn't work.");
  jr.part = body.id;
  if (made.key) { jl.keys.set(body.id, made.key); jl.touched = Date.now(); }
  await jrLoad();
}

// A month, the days with an entry marked. A day opens its entry, or starts one.
function jrMonth() {
  const at = jr.month ||= (() => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), 1); })();
  const days = new Map();
  for (const e of jrParts().flatMap((p) => p.entries)) if (e.date?.length === 10 && !days.has(e.date)) days.set(e.date, e);
  const turn = (by, label, icon) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label }, svg(icon)); b.addEventListener("click", () => { jr.month = new Date(at.getFullYear(), at.getMonth() + by, 1); jrMonth(); }); return b; };
  const today = el("button", { type: "button", class: "jr-month-name", title: "This month" }, at.toLocaleDateString([], { month: "long", year: "numeric" }));
  today.addEventListener("click", () => { jr.month = null; jrMonth(); });
  const start = (at.getDay() - CAL_FIRST + 7) % 7, count = new Date(at.getFullYear(), at.getMonth() + 1, 0).getDate();
  const cells = Array.from({ length: start }, () => el("i"));
  for (let n = 1; n <= count; n++) {
    const day = jrDay(new Date(at.getFullYear(), at.getMonth(), n)), has = days.has(day);
    const b = el("button", { type: "button", class: `jr-day${has ? " has" : ""}${day === jrDay() ? " today" : ""}${jr.open?.date === day ? " on" : ""}`, "aria-label": `${n}${has ? ", has an entry" : ""}` }, String(n));
    if (!has && (day > jrDay() || !jr.data.writable)) b.disabled = true;
    b.addEventListener("click", (e) => {
      const those = jrParts().flatMap((p) => jrWith(p).filter((x) => x.date === day));
      if (!those.length) return jrNew(day, e);
      if (those.length === 1) return jrOpen(those[0]);
      openMenu(e.clientX, e.clientY, those.map((x) => ({ label: x.name === x.date ? x.part.name : `${x.part.name}: ${x.name}`, run: () => jrOpen(x) })));
    });
    cells.push(b);
  }
  $("jr-month").replaceChildren(el("div", { class: "jr-month-head" }, turn(-1, "The month before", JR_ICONS.back), today, turn(1, "The month after", JR_ICONS.on)),
    el("div", { class: "jr-days" }, ...Array.from({ length: 7 }, (_, i) => el("b", { "aria-hidden": "true" }, new Date(2026, 0, 4 + CAL_FIRST + i).toLocaleDateString([], { weekday: "narrow" }))), ...cells));
}

async function jrSearch(q) {
  if (q === jr.q) return;
  jr.q = q;
  const ask = ++jr.searchAsk;
  if (q) {
    const { status, body } = await jrQuery(`/api/journal/search?q=${encodeURIComponent(q)}`);
    if (ask !== jr.searchAsk) return;
    if (status !== 200) return toast(body?.error || "The search didn't get an answer.");
    jr.hits = [...body.hits, ...jlSearch(q)];
  } else jr.hits = null;
  jrSide();
  jrRows();
}

// ------------------------------------------------------------- the list

function jrShell() {
  $("jr-main").replaceChildren(el("div", { class: "ml-split", id: "jr-split" },
    el("div", { class: "ml-list" }, el("header", { class: "ml-list-head" }, el("div", {}, el("h1", { id: "jr-name" }), el("p", { id: "jr-sub" })), jrMoreButton()), el("div", { class: "ml-rows", id: "jr-rows" })),
    el("article", { class: "ml-reader", id: "jr-reader", tabindex: "-1" })));
  jrRows();
  jrRead();
}
function jrMoreButton() {
  const b = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(JR_ICONS.more));
  b.addEventListener("click", (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, [...jlMenu(), { label: "Show in Files", run: () => openFiles(jr.data.folder) }, { label: "Use another folder…", run: jrPickFolder }, ...jrPartDelete(jr.data.parts.find((p) => p.id === jr.part))]); });
  return b;
}
function jrRows() {
  const box = $("jr-rows");
  if (!box) return;
  const list = jrList();
  $("jr-name").textContent = jr.hits ? "Search" : jr.part === "*" ? "All entries" : jrParts()[0]?.name || "Journal";
  $("jr-sub").textContent = `${list.length} ${list.length === 1 ? "entry" : "entries"}${jr.hits ? ` for “${jr.q}”` : ""}`;
  if (!list.length) return box.replaceChildren(el("p", { class: "ml-note" }, jr.hits ? "Nothing found in your journal." : "No entries yet."));
  const many = jr.hits || (jr.part === "*" && jr.data.parts.length > 1);
  let month = "";
  box.replaceChildren(...list.flatMap((e) => {
    const row = el("button", { type: "button", class: `ml-row jr-row${jr.open?.path === e.path ? " on" : ""}` },
      el("span", { class: "ml-row-top" }, el("b", { dir: "auto" }, jrTitle(e)), many ? el("time", {}, e.part.name) : ""), el("span", { class: "ml-row-sub" }, el("span", { dir: "auto" }, e.line || "Nothing written yet")));
    row.addEventListener("click", () => jrOpen(e));
    row.addEventListener("contextmenu", (ev) => { ev.preventDefault(); openMenu(ev.clientX, ev.clientY, jrMenu(e)); });
    const now = e.date ? jrAsDate(e.date).toLocaleDateString([], { month: "long", year: "numeric" }) : "Without a date";
    const head = now !== month ? [el("p", { class: "mu-side-title" }, now)] : [];
    month = now;
    return [...head, row];
  }));
}
// Of a part with a lock nothing leaves this window, not even of a file in it that can be read.
const jrShut = (e) => e.locked || (e.part?.lock ?? null) !== null;
function jrMenu(e) {
  return [...(jr.data.vault && !e.locked ? [{ label: "Open in Luna", run: async () => { await jrSave(); openLuna(e.path); } }] : []), ...(jrShut(e) ? [] : [lkItem(LK_MAKE.entry(e))]), { label: "Show in Files", run: () => openFiles(e.path.split("/").slice(0, -1).join("/")) },
    ...(jr.data.writable ? [{ label: "Delete", destructive: true, run: () => jrDelete(e) }] : [])];
}
async function jrDelete(e) {
  if (!(await confirmDialog({ title: `Delete “${jrTitle(e)}”?`, body: "It goes to the Trash in Files, where you can put it back.", button: "Delete", destructive: true }))) return;
  if (jr.open?.path === e.path) { clearTimeout(jr.open.timer); jr.open = null; }
  if (await filesPost("delete", { paths: [e.path] })) toast("It's in the Trash.");
  await jrLoad();
  jrRead();
}

// ------------------------------------------------------------- an entry

// The one before (older) or after, in what's listed.
function jrNext(dir) {
  const list = jrList(), at = list.findIndex((e) => e.path === jr.open?.path);
  return at < 0 ? null : list[at - dir] || null;
}
function jrStep(dir) {
  if (!jr.open || jr.open.editing) return;
  const to = jrNext(dir);
  if (to) jrOpen(to);
}

async function jrOpen(e, edit = false) {
  if (jr.open?.path !== e.path && !(await jrSave())) return;
  const o = { path: e.path, date: e.date, name: e.name, part: e.part, locked: e.locked, text: null, mtime: null, editing: false, dirty: false, writable: false };
  jr.open = o;
  jn.on = false;
  $("jn-open")?.classList.remove("on");
  if (e.date) { const d = jrAsDate(e.date); jr.month = new Date(d.getFullYear(), d.getMonth(), 1); }
  jrRows();
  jrMonth();
  jrRead();
  const { status, body } = await jrQuery(`/api/files/text?path=${encodeURIComponent(e.path)}`);
  if (jr.open !== o) return;
  if (status === 401) return showLock();
  if (status === 200 && o.locked) {
    o.sealed = !jlOpen(o.part.id);
    if (o.sealed) { o.edit = edit; return jrRead(); }
    try { body.text = await jlUnseal(o.part.id, body.text); } catch { o.problem = "This entry can't be decrypted. The file is damaged, or it's from another journal."; }
    if (jr.open !== o) return;
    if (o.problem) return jrRead();
  }
  if (status !== 200) { o.problem = body?.error || "It can't be read right now."; return jrRead(); }
  Object.assign(o, { text: body.text, mtime: body.mtime, writable: body.writable && jr.data.writable });
  if (edit && o.writable) o.editing = true;
  jrRead();
  $("jr-rows").querySelector(".ml-row.on")?.scrollIntoView?.({ block: "nearest" });
}

// The properties at a note's top stay as they are: you write under them.
const jrFront = (text) => /^---\r?\n[\s\S]*?\r?\n---[ \t]*(?:\r?\n|$)/.exec(text)?.[0] || "";

function jrRead() {
  const box = $("jr-reader"), o = jr.open;
  if (!box) return;
  $("jr-split").classList.toggle("reading", Boolean(o) || jn.on);
  if (!o && jn.on) return jnDraw(box);
  if (!o) return box.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, jrAll().length ? "Pick an entry to read it." : jr.data.writable ? "Write your first entry with New entry." : "")));
  const icon = (name, label, run, off = false) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(JR_ICONS[name])); b.addEventListener("click", run); return b; };
  const back = el("button", { type: "button", class: "mu-button secondary ml-back" }, svg(JR_ICONS.back), "Entries");
  back.addEventListener("click", async () => { if (await jrSave()) { jr.open = null; jrRows(); jrRead(); } });
  const edit = el("button", { type: "button", class: `mu-button ${o.editing ? "primary" : "secondary"}` }, o.editing ? "Done" : "Edit");
  edit.addEventListener("click", () => (o.editing ? jrDone() : jrEdit()));
  const bar = el("div", { class: "ml-bar" }, back, el("span", { class: "jr-state", id: "jr-state", role: "status" }),
    ...(o.editing ? [] : [icon("older", "The one before (←)", () => jrStep(-1), !jrNext(-1)), icon("newer", "The one after (→)", () => jrStep(1), !jrNext(1))]), ...(o.writable ? [edit] : []),
    icon("more", "More", (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, jrMenu(o)); }));
  const head = el("header", { class: "ml-head" }, el("h1", { dir: "auto" }, jrTitle(o, true)), el("p", { class: "ml-date" }, o.part.name));
  const parts = [bar, head];
  if (o.clash) {
    const mine = el("button", { type: "button", class: "mu-button secondary" }, "Keep mine"), theirs = el("button", { type: "button", class: "mu-button secondary" }, "Take the other");
    mine.addEventListener("click", jrKeepMine);
    theirs.addEventListener("click", () => { o.dirty = false; o.clash = false; jrOpen(o); });
    parts.push(el("div", { class: "ml-blocked" }, "This entry was changed somewhere else while you were writing. Nothing has been written over.", mine, theirs));
  }
  if (o.problem) parts.push(el("p", { class: "ml-note" }, o.problem));
  else if (o.sealed) parts.push(jlAsk(o.part, () => jrOpen(o, o.edit)));
  else if (o.text === null) parts.push(el("p", { class: "ml-note" }, "Loading…"));
  else if (o.editing) parts.push(jrEditor(o));
  else {
    const text = o.text.slice(jrFront(o.text).length);
    const shown = el("div", { class: "md-view jr-text", dir: "auto" }, text.trim() ? mdRender(text, jrCtx(o)) : el("p", { class: "ml-note" }, "Nothing written yet."));
    if (o.writable) shown.addEventListener("dblclick", jrEdit);
    parts.push(shown, jrShut(o) ? "" : lkSection(LK_MAKE.entry(o), { seen: true }));
  }
  const then = o.text === null || o.problem ? null : lbBeside(o);
  if (then) parts.push(then);
  box.replaceChildren(...parts);
}

// What Luna's renderer asks about links and pictures: files beside the entry.
function jrCtx(o) {
  const folder = o.path.split("/").slice(0, -1).join("/");
  const at = (href) => {
    let raw = String(href).split("#")[0];
    try { raw = decodeURIComponent(raw); } catch { /* as it is */ }
    const out = [];
    for (const p of `${raw[0] === "/" ? jr.data.vault || "" : folder}/${raw}`.split("/")) if (p === "..") out.pop(); else if (p && p !== ".") out.push(p);
    return `/${out.join("/")}`;
  };
  const entry = (path) => jrAll().find((e) => e.path === path || e.path === `${path}.md`);
  return {
    properties: false, tag: () => {}, toggleTask: null, base: () => el("p", { class: "ml-note" }, "A table from Luna: open the entry there to see it."),
    resolve: (href) => { const e = entry(at(href)) || jrAll().find((x) => x.name === String(href).split("#")[0]); return { path: e?.path || at(href), exists: true, heading: "" }; },
    open: (link) => {
      if (link.external) return window.open(link.href, "_blank", "noopener,noreferrer");
      const e = entry(link.target?.path);
      if (e) jrOpen(e); else if (link.target && jr.data.vault) openLuna(link.target.path);
    },
    embed: (name, opts) => {
      if (!/\.(png|jpe?g|gif|webp|svg|avif)$/i.test(name)) return null; // a link to it instead
      const img = el("img", { src: fileUrl(at(name), true), alt: opts?.alt || "", loading: "lazy", ...(opts?.width ? { width: opts.width } : {}) });
      img.addEventListener("error", () => img.replaceWith(el("span", { class: "ml-note" }, name)));
      return img;
    },
    media: (src) => fileUrl(at(src), true),
  };
}

function jrEditor(o) {
  const front = jrFront(o.text);
  const area = el("textarea", { class: "field-input ml-writing jr-writing", id: "jr-writing", "aria-label": "The entry", dir: "auto", placeholder: "Write…" });
  area.value = o.text.slice(front.length);
  area.addEventListener("input", () => { o.text = front + area.value; o.dirty = true; jrState("Not saved yet"); clearTimeout(o.timer); o.timer = setTimeout(() => jrSave(), JR_WAIT); });
  area.addEventListener("blur", () => jrSave());
  area.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); jrDone(); } });
  return area;
}
function jrState(text) { const s = $("jr-state"); if (s) s.textContent = text; }
function jrEdit() {
  if (!jr.open?.writable || jr.open.text === null) return;
  jr.open.editing = true;
  jrRead();
  const area = $("jr-writing");
  area?.focus();
  area?.setSelectionRange(area.value.length, area.value.length);
}
async function jrDone() {
  if (!(await jrSave())) return;
  jr.open.editing = false;
  await jrLoad(true);
  jrRead();
  $("jr-reader").focus();
}

// Whether what's open is safe on the server. last: the page is going away.
async function jrSave(last = false) {
  const o = jr.open;
  clearTimeout(o?.timer);
  if (o?.saving) { await o.saving; return jrSave(last); }
  if (!o?.dirty) return true;
  if (o.clash) { toast("Choose which version to keep first."); return false; }
  const text = o.text;
  const send = (sent) => api("/api/files/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: o.path, text: sent, mtime: o.mtime }), ...(last ? { keepalive: true } : {}) });
  o.saving = (o.locked ? jlSeal(o.part.id, text).then(send) : send(text)).catch(() => ({ status: 0, body: null }));
  const { status, body } = await o.saving;
  o.saving = null;
  if (status === 200) {
    o.mtime = body.mtime;
    o.dirty = o.text !== text;
    if (o.locked) jlKeep(o.path, text, body.mtime);
    if (jr.open === o) jrState(o.dirty ? "Not saved yet" : "Saved");
    return o.dirty ? jrSave(last) : true;
  }
  if (status === 401) showLock();
  else if (body?.conflict || status === 404) { o.clash = true; if (jr.open === o) jrRead(); }
  else { jrState("Not saved"); toast(`${body?.error || "adlerOS can't be reached"}. Your text is still here.`); }
  return false;
}
// What you wrote, over the version that's there now (or as new, if it's gone).
async function jrKeepMine() {
  const o = jr.open;
  const { status, body } = await jrQuery(`/api/files/text?path=${encodeURIComponent(o.path)}`);
  if (status !== 200 && status !== 404) return toast("adlerOS can't be reached. Your text is still here.");
  o.mtime = status === 200 ? body.mtime : null;
  o.clash = false;
  await jrSave();
  jrRead();
}

// ------------------------------------------------------------- a new one

async function jrNew(day, e) {
  if (!(await jrSave())) return;
  const parts = jrParts();
  if (!parts.length) return toast("Make a part of the journal first (New part).");
  if (parts.length === 1) return jrMake(parts[0], day);
  const r = e.currentTarget?.getBoundingClientRect?.() || { left: e.clientX, bottom: e.clientY };
  openMenu(r.left, r.bottom + 4, jr.data.parts.map((p) => ({ label: p.name, run: () => jrMake(p, day) })));
}
// Today's, if there's one already, is opened to go on with.
async function jrMake(part, day) {
  if (part.lock === false) return toast("This part's lock can't be read, so nothing can be added to it.");
  if (part.lock && !jlOpen(part.id) && !(await jlUnlockDialog(part))) return;
  const name = part.monthly ? day.slice(0, 7) : day, had = part.entries.find((x) => x.name === name && x.locked === Boolean(part.lock));
  if (had) return jrOpen({ ...had, part }, true);
  const path = `${part.folder}/${name}.md${part.lock ? ".locked" : ""}`;
  const text = String(part.template || "").replace(/\{\{\s*(name|title|date|time)(?::([^}]*))?\s*\}\}/g, (_, what, format) =>
    (what === "name" || what === "title" ? name : mdDate(format || (what === "date" ? "YYYY-MM-DD" : "HH:mm"), what === "date" ? jrAsDate(day) : new Date())));
  if (!(await filesPost("text", { path, text: part.lock ? await jlSeal(part.id, text) : text, create: true }))) return;
  // Its link on its folder's own page (Diary: Diary.md), as Luna does.
  if (jr.data.vault && !part.lock) await api("/api/notes/list", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ vault: jr.data.vault, path: path.slice(jr.data.vault.length + 1) }) }).catch(() => {});
  Object.assign(jr, { q: "", hits: null });
  $("jr-search").value = "";
  await jrLoad();
  const made = jrAll().find((x) => x.path === path);
  if (made) { await jrOpen(made, true); $("jr-writing")?.focus(); }
}
