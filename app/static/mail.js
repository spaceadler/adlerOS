// Mail: your accounts, each from its own server (IMAP), through adlerOS's
// server, which keeps the logins: they never reach the browser. An account's
// folders down the side, its messages newest first, and the one you're
// reading beside them (on a phone, a page of its own).
// An HTML message is a page of its own in a sandboxed frame: nothing in it
// can run, and pictures from the internet (which tell the sender you opened
// it) load only when you say so.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, registerNav, toggleWindow, sideToggle, confirmDialog,
// isOpen, viewIn, bytes, winLoad, winSave, lkItem, lkItems, lkSection, lkMail.
"use strict";

const ML_ICONS = {
  make: ["M12 5v14", "M5 12h14"],
  inbox: ["M4 13h4l1.5 3h5L16 13h4", "M4 13 6.5 5h11L20 13v6H4z"],
  sent: ["m21 3-9.5 18-2.5-8-8-2.5z", "M21 3 9 13"],
  drafts: ["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"],
  archive: ["M3 4h18v4H3z", "M5 8v12h14V8", "M10 12h4"],
  all: ["M3 4h18v4H3z", "M5 8v12h14V8", "M10 12h4"],
  junk: ["M12 3 2 20h20z", "M12 10v4", "M12 17v.01"],
  trash: ["M3 6h18", "M8 6V4h8v2", "M6 6l1 14h10l1-14"],
  flagged: ["M5 21V4", "M5 4h13l-3 4.5 3 4.5H5"],
  folder: ["M3 6h6l2 2h10v11H3z"],
  person: ["M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2", "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"],
  search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"],
  refresh: ["M20 11a8 8 0 1 0-2.3 6.3", "M20 5v6h-6"],
  back: ["m15 18-6-6 6-6"],
  close: ["M18 6 6 18", "M6 6l12 12"],
  star: ["m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.9-5.2-2.8-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z"],
  pin: ["M9 3.5h6l-1 6 3.5 3.5h-11L10 9.5z", "M12 13v7.5"],
  clip: ["m20 11-8.5 8.5a5 5 0 0 1-7-7L13 4a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4L14.5 7"],
  unread: ["M3 6h18v12H3z", "m3 7 9 6 9-6"],
  write: ["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"],
  reply: ["M9 7 4 12l5 5", "M4 12h10a6 6 0 0 1 6 6v1"],
  replyAll: ["M7 7l-5 5 5 5", "M12 7l-5 5 5 5", "M7 12h8a6 6 0 0 1 6 6v1"],
  move: ["M3 6h6l2 2h10v11H3z", "M8 13.5h7", "m12.5 11 2.5 2.5-2.5 2.5"],
  forward: ["m15 7 5 5-5 5", "M20 12H10a6 6 0 0 0-6 6v1"],
};
// Where the usual ones are, and what login each wants.
const ML_PROVIDERS = [
  { id: "purelymail", name: "Purelymail", host: "imap.purelymail.com", port: 993,
    help: "Your full address and its password. With two-step login on, make an app password in Purelymail and use that." },
  { id: "icloud", name: "iCloud", host: "imap.mail.me.com", port: 993, login: "Your main iCloud address",
    help: "It needs an app-specific password: account.apple.com, Sign-In and Security, App-Specific Passwords. Your aliases and Hide My Email addresses arrive in the same mailbox, so add iCloud once, with the main address." },
  { id: "gmail", name: "Gmail", host: "imap.gmail.com", port: 993, help: "It needs an app password: myaccount.google.com/apppasswords (two-step login has to be on)." },
  { id: "fastmail", name: "Fastmail", host: "imap.fastmail.com", port: 993, help: "It needs an app password: Settings, Privacy & Security." },
  { id: "other", name: "Another server", host: "", port: 993, help: "Any IMAP server with TLS. Its name and port are in your provider's help." },
];
const ML_EVERY = 90 * 1000; // new mail is looked for this often while the window's open

const ml = {
  built: false, accounts: [], account: null, folders: [], folder: null, q: "", validity: "",
  list: [], pins: [], last: "", more: false, stuck: false, busy: false, open: null, page: "mail", listAsk: 0, readAsk: 0, folderAsk: 0, timer: null, draft: null, gone: new Set(), drag: null,
};

async function mlApi(path, options) {
  const { status, body } = await api(`/api/mail/${path}`, options).catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); throw new Error("Log in again."); }
  if (status !== 200) throw Object.assign(new Error(body?.error || "Mail can't reach adlerOS's server right now."), { status, refused: body?.refused });
  return body;
}
const mlPost = (what, body) => mlApi(what, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
const mlQuery = (args) => new URLSearchParams(args).toString();
const mlAbout = (m) => mlQuery({ account: m.account, folder: m.folder, validity: m.validity, uid: m.uid });

// ------------------------------------------------------------- the window

async function openMail() {
  mlBuild();
  openWindow("mail");
  if (!ml.accounts.length) await mlLoad();
  else mlRefresh();
}
function toggleMail() { toggleWindow("mail", () => openMail()); }
function closeMail() { closeWindow("mail"); }
// A message from elsewhere (search, Overview): its account, its folder, and it open.
async function mlGoTo(m) {
  mlBuild();
  openWindow("mail");
  try {
    if (!ml.accounts.length) ml.accounts = (await mlApi("accounts")).accounts;
    if (m.account !== ml.account || !ml.folders.length) {
      Object.assign(ml, { account: m.account, folders: [], folder: null, list: [], pins: [], open: null, q: "", page: "mail" });
      ml.listAsk++;
      ml.readAsk++;
      winSave("adleros.mailAccount", m.account);
      mlSide();
      mlSay("Opening your mail…");
      if (!(await mlLoadFolders())) return;
    }
  } catch (e) { return mlSay(e.message, true); }
  mlPickFolder(m.folder);
  ml.validity = m.validity;
  mlOpen(m);
}

function mlBuild() {
  if (ml.built) return;
  ml.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Mail" }, svg(ML_ICONS.close));
  close.addEventListener("click", closeMail);
  const search = el("input", { class: "field-input mu-search", id: "ml-search", type: "search", placeholder: "Search this folder", spellcheck: "false", autocomplete: "off" });
  // On Enter, or once it's emptied: the server reads the messages through for each search.
  search.addEventListener("change", () => mlSearch(search.value.trim()));
  search.addEventListener("input", () => { if (!search.value) mlSearch(""); });
  const section = el("section", { id: "mail", class: "sheet music-app mail-app", "aria-label": "Mail", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "ml-shell" },
      el("aside", { class: "mu-side", id: "ml-side" }, el("div", { id: "ml-write" }), el("div", { id: "ml-accounts" }), el("label", { class: "mu-search-box" }, svg(ML_ICONS.search), search),
        el("nav", { class: "mu-side-nav", id: "ml-folders", "aria-label": "Folders" })),
      el("main", { class: "mu-main ml-main", id: "ml-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("ml-shell").append(sideToggle(section, "mail"));
  registerWindow("mail", { title: "Mail", close: closeMail, hide: () => closeWindow("mail"), dock: "mail", size: [1120, 740] });
  registerNav("mail", (dir) => { if (dir < 0 && ml.open) mlCloseMessage(); });
  ml.timer = setInterval(() => { if (isOpen("mail") && !document.hidden && ml.page === "mail") mlRefresh(); }, ML_EVERY);
}

async function mlLoad() {
  mlSay("Opening your mail…");
  try {
    ml.accounts = (await mlApi("accounts")).accounts;
  } catch (e) { return mlSay(e.message, true); }
  if (!ml.accounts.length) { ml.account = null; mlSide(); return mlAccountsPage(); }
  const kept = winLoad("adleros.mailAccount", "");
  await mlPickAccount((ml.accounts.find((a) => a.id === kept) || ml.accounts[0]).id);
}

// The whole main part as one line, with Try again when it went wrong.
function mlSay(text, again = false) {
  const box = el("div", { class: "mu-empty" }, el("p", {}, text));
  if (again) {
    const retry = el("button", { type: "button", class: "mu-button secondary" }, "Try again");
    retry.addEventListener("click", () => (ml.account ? mlPickAccount(ml.account) : mlLoad()));
    box.append(retry);
  }
  $("ml-main").replaceChildren(box);
}

async function mlPickAccount(id) {
  Object.assign(ml, { account: id, folders: [], folder: null, list: [], pins: [], open: null, q: "", page: "mail" });
  ml.listAsk++;
  ml.readAsk++;
  $("ml-search").value = "";
  winSave("adleros.mailAccount", id);
  mlSide();
  mlSay("Opening your mail…");
  try {
    if (!(await mlLoadFolders())) return;
  } catch (e) {
    if (ml.account !== id) return;
    return e.refused ? mlAccountsPage(ml.accounts.find((a) => a.id === id), e.message) : mlSay(e.message, true);
  }
  const first = ml.folders.find((f) => f.kind === "inbox") || ml.folders[0];
  if (!first) return mlSay("This account has no folders.");
  mlPickFolder(first.id);
}

// False when you'd moved on to another account meanwhile.
async function mlLoadFolders() {
  const id = ml.account;
  const ask = ++ml.folderAsk;
  const { folders } = await mlApi(`folders?${mlQuery({ account: id })}`);
  if (ml.account !== id || ask !== ml.folderAsk) return false;
  ml.folders = folders;
  mlSide();
  return true;
}

function mlSide() {
  const box = $("ml-accounts");
  if (!box) return;
  const parts = [];
  if (ml.accounts.length) {
    for (const a of ml.accounts) {
      const b = el("button", { type: "button", class: `mu-nav ml-account${a.id === ml.account && ml.page === "mail" ? " on" : ""}`, title: a.email }, svg(ML_ICONS.person), el("span", {}, a.name || a.email));
      b.addEventListener("click", () => mlPickAccount(a.id));
      parts.push(b);
    }
  }
  const setup = el("button", { type: "button", class: `mu-nav mu-nav-new${ml.page === "accounts" ? " on" : ""}` }, svg(["M12 5v14", "M5 12h14"]), el("span", {}, ml.accounts.length ? "Accounts" : "Add an account"));
  setup.classList.add("ml-setup");
  setup.addEventListener("click", () => mlAccountsPage());
  box.replaceChildren(...parts, setup);
  const write = el("button", { type: "button", class: `mu-button ${ml.page === "compose" ? "secondary" : "primary"} ml-write` }, svg(ML_ICONS.write), ml.draft ? "Your message" : "New message");
  write.addEventListener("click", () => mlCompose());
  $("ml-write").replaceChildren(...(ml.accounts.length ? [write] : []));
  $("ml-folders").replaceChildren(...ml.folders.map((f) => {
    const b = el("button", { type: "button", class: `mu-nav${ml.page === "mail" && f.id === ml.folder ? " on" : ""}`, title: f.path },
      svg(ML_ICONS[f.kind] || ML_ICONS.folder), el("span", {}, f.name), f.unread ? el("em", { class: "ml-count" }, String(f.unread)) : "");
    if (f.depth && !f.kind) b.style.paddingLeft = `${10 + Math.min(f.depth, 4) * 14}px`;
    b.addEventListener("click", () => mlPickFolder(f.id));
    mlDropOn(b, f.id);
    return b;
  }));
}

// ------------------------------------------------------------- the list

function mlPickFolder(id) {
  Object.assign(ml, { folder: id, open: null, q: "", page: "mail" });
  ml.readAsk++;
  $("ml-search").value = "";
  mlSide();
  mlShell();
  mlFirstPage();
}
function mlSearch(q) {
  if (!ml.folder || q === ml.q) return;
  ml.q = q;
  if (ml.page !== "mail") { ml.page = "mail"; ml.open = null; mlSide(); }
  mlShell();
  mlFirstPage();
}

// The list and the reader, side by side.
function mlShell() {
  const f = ml.folders.find((x) => x.id === ml.folder);
  const refresh = el("button", { type: "button", class: "mu-icon", title: "Look for new mail", "aria-label": "Look for new mail" }, svg(ML_ICONS.refresh));
  refresh.addEventListener("click", async () => { refresh.disabled = true; await mlRefresh(true); refresh.disabled = false; });
  const rows = el("div", { class: "ml-rows", id: "ml-rows" });
  rows.addEventListener("scroll", () => { if (rows.scrollTop + rows.clientHeight > rows.scrollHeight - 500) mlMore(); });
  $("ml-main").replaceChildren(el("div", { class: `ml-split${ml.open ? " reading" : ""}`, id: "ml-split" },
    el("div", { class: "ml-list" }, el("header", { class: "ml-list-head" }, el("div", {}, el("h1", {}, ml.q ? "Search" : f?.name || "Mail"), el("p", { id: "ml-sub" }, "")), refresh), rows),
    el("article", { class: "ml-reader", id: "ml-reader", tabindex: "-1" })));
  mlRender();
}

// A page of the list as the server has it, without what's been moved or
// deleted since it was asked.
async function mlPage(after) {
  const from = { account: ml.account, folder: ml.folder };
  const got = await mlApi(mlListUrl(after));
  const all = got.messages.length;
  const here = (m) => !ml.gone.has(mlAbout({ ...from, validity: got.validity, uid: m.uid }));
  got.messages = got.messages.filter(here);
  got.pinned = got.pinned.filter(here);
  got.total -= all - got.messages.length;
  return got;
}
const mlListUrl = (after = "") => `messages?${mlQuery({ account: ml.account, folder: ml.folder, q: ml.q, after })}`;

async function mlFirstPage() {
  const ask = ++ml.listAsk;
  Object.assign(ml, { list: [], pins: [], more: false, stuck: false, last: "", busy: true });
  $("ml-rows").replaceChildren(el("p", { class: "ml-note" }, ml.q ? "Searching…" : "Loading…"));
  $("ml-sub").textContent = "";
  try {
    const got = await mlPage();
    if (ask !== ml.listAsk) return;
    Object.assign(ml, { list: got.messages, pins: got.pinned, last: got.last, more: got.more, validity: got.validity, busy: false });
    mlRows(got.total);
  } catch (e) {
    if (ask !== ml.listAsk) return;
    ml.busy = false;
    const again = el("button", { type: "button", class: "mu-button secondary" }, "Try again");
    again.addEventListener("click", mlFirstPage);
    $("ml-rows")?.replaceChildren(el("p", { class: "ml-note" }, e.message), el("p", { class: "ml-note" }, again));
  }
}

async function mlMore() {
  if (ml.busy || !ml.more || ml.stuck) return;
  ml.busy = true;
  const ask = ml.listAsk;
  try {
    const got = await mlPage([ml.last, ...ml.list.slice(-20).reverse().map((m) => m.uid)].filter(Boolean).join(","));
    if (ask !== ml.listAsk) return;
    if (got.validity !== ml.validity) return mlFirstPage();
    const have = new Set(ml.list.map((m) => m.uid));
    ml.list.push(...got.messages.filter((m) => !have.has(m.uid)));
    Object.assign(ml, { last: got.last || ml.last, more: got.more, busy: false });
    mlRows();
  } catch (e) {
    if (ask !== ml.listAsk) return;
    Object.assign(ml, { busy: false, stuck: true }); // until Try again, or the next refresh
    mlRows();
    toast(e.message);
  }
}

// New mail, and what other devices read: the first page again, put on top
// of what's there. A longer list you'd scrolled to stays.
async function mlRefresh(say = false) {
  if (!ml.folder || ml.busy || ml.drag || ml.page !== "mail") return;
  const ask = ml.listAsk;
  try {
    const [, got] = await Promise.all([mlLoadFolders(), mlPage()]);
    if (ask !== ml.listAsk || ml.busy || ml.page !== "mail") return;
    if (got.validity !== ml.validity) return mlFirstPage();
    ml.pins = got.pinned;
    ml.stuck = false;
    const fresh = new Set(got.messages.map((m) => m.uid));
    const end = ml.list.findIndex((m) => m.uid === got.last);
    // Older pages only where the first one still joins up with them.
    if (end < 0 || !got.more) Object.assign(ml, { list: got.messages, last: got.last, more: got.more });
    else ml.list = [...got.messages, ...ml.list.slice(end + 1).filter((m) => !fresh.has(m.uid))];
    mlRows(got.total);
  } catch (e) {
    if (say) toast(e.message);
  }
}

function mlWhen(seconds, long = false) {
  if (!seconds) return "";
  const d = new Date(seconds * 1000);
  if (long) return d.toLocaleString([], { weekday: "short", day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
  const now = new Date();
  if (d.toDateString() === now.toDateString()) return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return d.toLocaleDateString([], { day: "numeric", month: "short", ...(d.getFullYear() === now.getFullYear() ? {} : { year: "numeric" }) });
}
const mlWho = (people) => people.map((p) => p.name || p.email).join(", ");

function mlRows(total) {
  const box = $("ml-rows");
  if (!box) return;
  if (total !== undefined) ml.total = total;
  if (ml.drag) { ml.drag.redraw = true; return; } // the row in your hand stays; drawn once it's let go
  total ??= ml.total;
  if (total !== undefined) $("ml-sub").textContent = ml.q ? `${total} for “${ml.q}”` : `${total} ${total === 1 ? "message" : "messages"}`;
  // The pinned ones first, however old; each only once.
  const pinned = new Set(ml.pins.map((m) => m.uid));
  const shown = [...ml.pins, ...ml.list.filter((m) => !pinned.has(m.uid))];
  if (!shown.length) return box.replaceChildren(el("p", { class: "ml-note" }, ml.q ? "Nothing found in this folder." : "No messages here."));
  const kind = ml.folders.find((f) => f.id === ml.folder)?.kind;
  const focused = document.activeElement?.closest?.(".ml-row")?.dataset.uid;
  box.replaceChildren(...shown.map((m) => {
    const who = kind === "sent" || kind === "drafts" ? `To: ${mlWho(m.to) || "nobody yet"}` : mlWho(m.from) || "Unknown sender";
    // Not a button: Firefox doesn't let those be dragged.
    const row = el("div", { role: "button", tabindex: "0", class: `ml-row${m.seen ? "" : " unread"}${ml.open?.uid === m.uid ? " on" : ""}`, "data-uid": m.uid },
      el("span", { class: "ml-row-top" }, el("b", { dir: "auto" }, who), el("time", {}, mlWhen(m.date))),
      el("span", { class: "ml-row-sub" }, el("span", { dir: "auto" }, m.subject || "(no subject)"), mlToggle(m, "pin"), mlToggle(m, "star"), m.files ? svg(ML_ICONS.clip) : ""));
    if (!m.seen) row.setAttribute("aria-label", `Unread. ${who}. ${m.subject || "No subject"}. ${mlWhen(m.date)}`);
    row.addEventListener("click", () => mlOpen(m));
    row.addEventListener("keydown", (e) => { if (e.target === row && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); mlOpen(m); } });
    row.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, mlMenu(m)); });
    mlDraggable(row, m);
    return row;
  }), ml.more ? mlOlder() : "");
  if (focused) box.querySelector(`[data-uid="${focused}"]`)?.focus({ preventScroll: true });
  // At its end already (or too short to scroll), it asks by itself.
  if (ml.more && box.clientHeight && box.scrollTop + box.clientHeight > box.scrollHeight - 500) mlMore();
}
// The list's last line, while there's more.
function mlOlder() {
  if (!ml.stuck) return el("p", { class: "ml-note" }, "Loading older messages…");
  const again = el("button", { type: "button", class: "mu-button secondary" }, "Try again");
  again.addEventListener("click", () => { ml.stuck = false; mlRows(); mlMore(); });
  return el("p", { class: "ml-note" }, "Older messages didn't load. ", again);
}

// ------------------------------------------------------------- a message

async function mlOpen(m) {
  const at = { account: ml.account, folder: ml.folder, validity: ml.validity, uid: m.uid };
  const ask = ++ml.readAsk;
  ml.open = { ...at, row: m, body: null, pictures: false };
  mlRows();
  mlRender();
  $("ml-reader").focus({ preventScroll: true });
  viewIn($("ml-reader"));
  try {
    const body = await mlApi(`message?${mlAbout(at)}`);
    if (ask !== ml.readAsk) return;
    ml.open.body = body;
    if (mlIsDraft(ml.open) && !body.html && !body.encrypted) { const o = ml.open; ml.open = null; return mlGoOn(o); }
    mlRender();
    if (!m.seen) mlSeen(m, true, at);
  } catch (e) {
    if (ask !== ml.readAsk) return;
    ml.open.error = e.message;
    mlRender();
  }
}
const mlIsDraft = (o) => ml.folders.some((f) => f.id === o.folder && f.kind === "drafts");
function mlCloseMessage() {
  const uid = ml.open?.uid;
  ml.open = null;
  ml.readAsk++;
  mlRender();
  mlRows();
  $("ml-rows")?.querySelector(`[data-uid="${uid}"]`)?.focus({ preventScroll: true });
}

// ------------------------------------------------------------- moving, deleting

const mlHere = () => ({ account: ml.account, folder: ml.folder, validity: ml.validity });

function mlMenu(m) {
  const at = mlHere();
  return [
    { label: "Open", run: () => mlOpen(m) },
    { label: m.seen ? "Mark unread" : "Mark read", run: () => mlSeen(m, !m.seen, at) },
    { label: m.flagged ? "Remove star" : "Star", run: () => mlMark(m, "star", at) },
    { label: m.pinned ? "Unpin" : "Pin to the top", run: () => mlMark(m, "pin", at) },
    { label: "Move to", items: mlMoveItems(m, at) },
    ...mlMakeItems(mlRef(m, at)),
    ...lkItems(() => lkMail({ ...at, uid: m.uid, subject: m.subject })),
    { label: mlForever(at.folder) ? "Delete forever" : "Delete", run: () => mlDelete(m, at), destructive: true },
  ];
}
const mlMoveItems = (m, at) => ml.folders.filter((f) => f.id !== at.folder).map((f) => ({ label: f.kind ? f.name : f.path, run: () => mlMove(m, at, f.id) }));

// Deleting moves to Trash; from Trash (or without one) it's for good.
function mlForever(folder) {
  const trash = ml.folders.find((f) => f.kind === "trash");
  return !trash || trash.id === folder;
}
async function mlDelete(m, at) {
  const forever = mlForever(at.folder);
  if (forever && !(await confirmDialog({ title: "Delete this message forever?", body: m.subject || "(no subject)", button: "Delete forever", destructive: true }))) return;
  const trash = ml.folders.find((f) => f.kind === "trash");
  mlTake(m, at, "delete", { forever }, forever ? "Deleted." : `Moved to ${trash.name}.`, forever ? "" : trash.id);
}
function mlMove(m, at, to) {
  const name = ml.folders.find((f) => f.id === to)?.name || "that folder";
  mlTake(m, at, "move", { to }, `Moved to ${name}.`, to);
}

// A message dragged from the list onto a folder at the side. With a mouse
// only: on a touch screen holding one opens its menu.
function mlDraggable(row, m) {
  if (!matchMedia("(pointer: fine)").matches) return;
  row.draggable = true;
  row.addEventListener("dragstart", (e) => {
    ml.drag = { m, at: mlHere(), redraw: false };
    e.dataTransfer.setData("text/x-adleros-mail", m.uid);
    e.dataTransfer.effectAllowed = "move";
    row.classList.add("leaving");
  });
  row.addEventListener("dragend", () => {
    const redraw = ml.drag?.redraw;
    ml.drag = null;
    if (!ml.gone.has(mlAbout({ ...mlHere(), uid: m.uid }))) row.classList.remove("leaving"); // dropped nowhere
    if (redraw) mlRows();
  });
}
function mlDropOn(node, folder) {
  node.addEventListener("dragover", (e) => {
    if (!ml.drag || ml.drag.at.folder === folder) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = "move";
    node.classList.add("drop");
  });
  node.addEventListener("dragleave", () => node.classList.remove("drop"));
  node.addEventListener("drop", (e) => {
    node.classList.remove("drop");
    if (!ml.drag || ml.drag.at.folder === folder) return;
    e.preventDefault();
    mlMove(ml.drag.m, ml.drag.at, folder);
  });
}

// Takes a message out of its folder. Its row goes once the server has done it.
async function mlTake(m, at, what, args, done, to) {
  const key = mlAbout({ ...at, uid: m.uid });
  if (ml.gone.has(key)) return; // already on its way
  ml.gone.add(key);
  const row = document.querySelector(`#ml-rows [data-uid="${m.uid}"]`);
  if (ml.account === at.account && ml.folder === at.folder) row?.classList.add("leaving");
  try {
    await mlPost(what, { ...at, uids: [m.uid], ...args });
  } catch (e) {
    ml.gone.delete(key);
    row?.classList.remove("leaving");
    toast(e.message);
    return mlRefresh(); // it may have gone all the same, or a refresh left it out
  }
  toast(done);
  if (ml.account !== at.account) return;
  if (!m.seen) {
    for (const [id, by] of [[at.folder, -1], [to, 1]]) {
      const f = ml.folders.find((x) => x.id === id);
      if (f) f.unread = Math.max(0, (f.unread || 0) + by);
    }
  }
  mlSide();
  if (ml.open?.uid === m.uid && ml.open.folder === at.folder) { ml.open = null; ml.readAsk++; mlRender(); }
  if (ml.folder !== at.folder || ml.page !== "mail") return;
  const drawn = [...$("ml-rows").querySelectorAll(".ml-row")].findIndex((r) => r.dataset.uid === m.uid);
  const count = ml.list.length + ml.pins.length;
  ml.pins = ml.pins.filter((x) => x.uid !== m.uid);
  ml.list = ml.list.filter((x) => x.uid !== m.uid);
  if (ml.list.length + ml.pins.length === count) return;
  if (ml.last === m.uid) ml.last = ml.list.at(-1)?.uid || "";
  if (!ml.list.length && ml.more) return mlFirstPage();
  const focused = document.activeElement?.dataset?.uid === m.uid || !document.activeElement || document.activeElement === document.body;
  mlRows(Math.max(0, ml.total - 1));
  // The keyboard goes on from the message that took its place.
  if (focused) $("ml-rows")?.querySelectorAll(".ml-row")[Math.max(0, drawn)]?.focus({ preventScroll: true });
}

// A star is the server's own mark, so your other mail apps show it too. A
// pin is adlerOS's: it keeps the message at the top of its folder.
const ML_MARKS = {
  star: { key: "flagged", on: "Remove star", off: "Star" },
  pin: { key: "pinned", on: "Unpin", off: "Pin to the top" },
};
// The same message may be in the list, among the pinned and open: all of them.
const mlCopies = (m, at) => [m, ...(ml.account === at.account && ml.folder === at.folder ? [...ml.pins, ...ml.list] : []),
  ...(ml.open?.account === at.account && ml.open.folder === at.folder ? [ml.open.row] : [])].filter((x) => x.uid === m.uid);

async function mlMark(m, what, at) {
  const { key } = ML_MARKS[what];
  const on = !m[key];
  try {
    await mlPost(what, { ...at, uids: [m.uid], on });
  } catch (e) { return toast(e.message); }
  if (!ml.busy) ml.listAsk++; // a refresh asked before this would undo it
  for (const x of mlCopies(m, at)) x[key] = on;
  if (what === "pin" && ml.account === at.account && ml.folder === at.folder && !ml.q) {
    const row = ml.pins.find((x) => x.uid === m.uid) || ml.list.find((x) => x.uid === m.uid) || m;
    ml.pins = [...(on ? [row] : []), ...ml.pins.filter((x) => x.uid !== m.uid)];
  }
  mlRows();
  if (ml.open?.row.uid === m.uid) mlShowMark($(`ml-${what}`), what, ml.open.row);
}
function mlShowMark(button, what, m) {
  if (!button) return;
  const { key, on, off } = ML_MARKS[what];
  button.classList.toggle("on", Boolean(m[key]));
  button.title = m[key] ? on : off;
  button.setAttribute("aria-label", button.title);
  button.setAttribute("aria-pressed", String(Boolean(m[key])));
}
// The small star and pin on a row: there when it's set, or under the mouse.
function mlToggle(m, what) {
  const button = el("button", { type: "button", tabindex: "-1", class: `ml-mark ${what}` }, svg(ML_ICONS[what]));
  mlShowMark(button, what, m);
  button.addEventListener("click", (e) => { e.stopPropagation(); mlMark(m, what, mlHere()); });
  return button;
}

async function mlSeen(m, seen, at) {
  try {
    await mlPost("seen", { account: at.account, folder: at.folder, validity: at.validity, uids: [m.uid], seen });
  } catch (e) { return toast(e.message); }
  if (!ml.busy) ml.listAsk++; // a refresh asked before this would undo it
  if (ml.account !== at.account) return;
  const f = ml.folders.find((x) => x.id === at.folder);
  if (f && m.seen !== seen) f.unread = Math.max(0, (f.unread || 0) + (seen ? -1 : 1));
  for (const x of mlCopies(m, at)) x.seen = seen;
  mlSide();
  mlRows();
}

function mlRender() {
  const box = $("ml-reader");
  if (!box) return;
  $("ml-split").classList.toggle("reading", Boolean(ml.open));
  const o = ml.open;
  if (!o) return box.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, "Pick a message to read it.")));
  const back = el("button", { type: "button", class: "mu-button secondary ml-back" }, svg(ML_ICONS.back), ml.folders.find((f) => f.id === o.folder)?.name || "Back");
  back.addEventListener("click", mlCloseMessage);
  if (!o.body) return box.replaceChildren(el("div", { class: "ml-bar" }, back), el("div", { class: "mu-empty" }, el("p", {}, o.error || "Opening…")));
  const b = o.body;
  const person = (p) => el("span", { class: "ml-person", dir: "auto" }, p.name && p.email ? `${p.name} <${p.email}>` : p.name || p.email);
  const line = (label, people) => (people.length ? el("p", { class: "ml-line" }, el("span", {}, label), ...people.slice(0, 12).map(person), people.length > 12 ? `and ${people.length - 12} more` : "") : "");
  const at = { account: o.account, folder: o.folder, validity: o.validity };
  const act = (icon, label, run) => {
    const button = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label }, svg(ML_ICONS[icon]));
    button.addEventListener("click", run);
    return button;
  };
  const [star, pin] = ["star", "pin"].map((what) => {
    const button = act(what, "", () => mlMark(o.row, what, at));
    button.id = `ml-${what}`;
    button.classList.add("ml-mark", what);
    mlShowMark(button, what, o.row);
    return button;
  });
  const parts = [el("div", { class: "ml-bar" }, back, star, pin, act("reply", "Reply", () => mlAnswer(o, "reply")), act("replyAll", "Reply to all", () => mlAnswer(o, "all")),
    act("forward", "Forward", () => mlAnswer(o, "forward")), act("unread", "Mark unread", async () => { await mlSeen(o.row, false, o); if (ml.open === o) mlCloseMessage(); }),
    act("move", "Move to another folder", (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, mlMoveItems(o.row, at)); }),
    act("make", "Make a task or an event of it", (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [...mlMakeItems(mlRef(o.row, o)), ...mbItems(o), lkItem(() => lkMail(mlRef(o.row, o)))]); }),
    act("trash", mlForever(o.folder) ? "Delete forever" : "Delete", () => mlDelete(o.row, at))),
    el("header", { class: "ml-head" }, el("h1", { dir: "auto" }, b.subject || "(no subject)"), line("From", b.from), line("To", b.to), line("Cc", b.cc), el("p", { class: "ml-date" }, mlWhen(b.date || o.row.date, true)))];
  if (b.files.length) {
    parts.push(el("div", { class: "ml-files" }, ...b.files.map((f) => {
      const file = el("a", { class: "ml-file", href: `/api/mail/file?${mlAbout(o)}&n=${f.n}`, download: f.name, title: `Download ${f.name}` }, svg(ML_ICONS.clip), el("span", {}, f.name), el("small", {}, bytes(f.size)));
      file.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, mlFileMenu(o, f)); });
      const keep = el("button", { type: "button", class: "mu-icon ml-file-keep", title: `Save ${f.name} to Documents`, "aria-label": `Save ${f.name} to Documents` }, svg(["M6 3h8l4 4v5", "M6 3v18h6", "M17 14v7", "m14 18 3 3 3-3"]));
      keep.addEventListener("click", () => mlToDocuments(mlRef(o.row, o), f, keep));
      return el("span", { class: "ml-file-box" }, file, ...(docSendable([f.name]) ? [keep] : []));
    })));
  }
  parts.push(mbOffers(o));
  // Another app's draft with formatting: opened as it looks, and gone on with once you say so.
  if (b.html && mlIsDraft(o)) {
    const go = el("button", { type: "button", class: "mu-button primary" }, "Go on writing");
    go.addEventListener("click", () => mlGoOn(o));
    parts.push(el("div", { class: "ml-blocked" }, el("span", {}, "This draft has formatting. Going on with it here keeps the words, not the formatting."), go));
  }
  if (b.encrypted) parts.push(el("p", { class: "ml-note" }, "This message is encrypted. Mail can't open those yet: download its parts for your PGP app."));
  if (b.html) {
    if (b.pictures && !o.pictures) {
      const show = el("button", { type: "button", class: "mu-button secondary" }, "Load pictures");
      show.addEventListener("click", () => { o.pictures = true; mlRender(); });
      parts.push(el("div", { class: "ml-blocked" }, el("span", {}, "Pictures from the internet are blocked: loading them can tell the sender you opened this."), show));
    }
    parts.push(mlFrame(o));
  } else if (!b.encrypted) parts.push(el("div", { class: "ml-text", dir: "auto" }, ...(b.text ? mlLinked(b.text) : ["This message has no text."])));
  box.replaceChildren(...parts, lkSection((quiet) => lkMail(mlRef(o.row, o), quiet)));
  box.scrollTop = 0;
}

// The message's own page, as tall as what's in it. Its scripts can't run
// (the sandbox has no allow-scripts, its policy says none); same-origin is
// only so its height can be measured from here.
function mlFrame(o) {
  const frame = el("iframe", { class: "ml-frame", title: "The message", sandbox: "allow-same-origin allow-popups allow-popups-to-escape-sandbox", referrerpolicy: "no-referrer",
    src: `/api/mail/html?${mlAbout(o)}${o.pictures ? "&pictures=1" : ""}` });
  let width = 0;
  const fit = () => {
    const doc = frame.contentDocument;
    if (!doc?.body) return;
    const at = $("ml-reader")?.scrollTop;
    frame.style.height = "0";
    frame.style.height = `${Math.min(Math.max(doc.documentElement.scrollHeight, doc.body.scrollHeight) + 18, 60000)}px`;
    if (at !== undefined && $("ml-reader")) $("ml-reader").scrollTop = at;
  };
  frame.addEventListener("load", () => {
    fit();
    for (const img of frame.contentDocument?.images || []) if (!img.complete) { img.addEventListener("load", fit); img.addEventListener("error", fit); }
  });
  new ResizeObserver(() => { if (frame.clientWidth !== width) { width = frame.clientWidth; fit(); } }).observe(frame);
  return frame;
}

// Plain text with its web addresses as links.
function mlLinked(text) {
  const parts = [];
  let at = 0;
  for (const m of text.matchAll(/https?:\/\/[^\s<>"']+/g)) {
    const url = m[0].replace(/[.,;:!?)\]}]+$/, "");
    parts.push(text.slice(at, m.index), el("a", { href: url, target: "_blank", rel: "noopener noreferrer" }, url));
    at = m.index + url.length;
  }
  parts.push(text.slice(at));
  return parts;
}

// ------------------------------------------------------------- writing

// One message at a time on the page, kept while you look around in Mail (or
// close its window). It's saved in its account's Drafts folder a moment after
// you stop typing (mlKeep), so it's there after a reload and on your phone,
// and opened from Drafts you go on with it.
const ML_QUOTE = 60000; // letters of a message quoted in an answer
const ML_KEEP = 2500; // after you stop typing
const ML_KEEP_FILES = 15000; // with big files, which go up again with each save
const ML_KEEP_MOST = 30000; // typing without a stop
const mlFrom = () => ml.accounts.flatMap((a) => (a.addresses || [a.email]).map((email) => ({ account: a.id, email })));
const mlPeople = (people) => people.map((p) => (p.name && p.email ? `"${p.name.replace(/["\\]/g, "")}" <${p.email}>` : p.email)).filter(Boolean).join(", ");
const mlSame = (a, b) => a.toLowerCase() === b.toLowerCase();

async function mlCompose(draft = null) {
  ml.readAsk++; // a draft still opening stays closed
  if (ml.open && !ml.open.body) ml.open = null;
  if (ml.draft) mlRehome(ml.draft);
  if (draft && ml.draft && !(await mlPutAway())) return mlCompose(); // it couldn't be saved: here it is
  ml.draft ||= { kind: "new", account: ml.account || ml.accounts[0]?.id, from: "", to: "", cc: "", bcc: "", subject: "", text: "", files: [], keep: [], about: null, ...draft,
    number: Array.from(crypto.getRandomValues(new Uint8Array(12)), (x) => x.toString(16).padStart(2, "0")).join("") };
  const d = ml.draft;
  if (!ml.accounts.some((a) => a.id === d.account && (a.addresses || [a.email]).some((x) => mlSame(x, d.from)))) d.from = ""; // a draft from an address you've taken off
  d.from ||= ml.accounts.find((a) => a.id === d.account)?.email || "";
  ml.page = "compose";
  ml.listAsk++;
  ml.busy = false;
  mlSide();
  mlComposePage();
}

// Its account was removed: it goes on from one that's left. What it had
// there (its draft, the files kept from another message) can't be reached.
function mlRehome(d) {
  if (!ml.accounts.length || d.sending || ml.accounts.some((a) => a.id === d.account)) return;
  if (d.keep.length) d.problem = `These were in the account you removed, so add them again: ${d.keep.map((f) => f.name).join(", ")}.`;
  Object.assign(d, { account: ml.accounts[0].id, from: ml.accounts[0].email, at: null, about: null, answers: null, keep: [] });
  mlKeepSoon(d);
}

// An answer to a message (reply, all) or the message passed on (forward).
// It's written from the address the message came to, so an alias answers
// as itself.
function mlAnswer(o, how) {
  const b = o.body;
  const mine = (ml.accounts.find((a) => a.id === o.account)?.addresses) || [];
  const isMine = (p) => mine.some((x) => mlSame(x, p.email));
  const from = mine.find((x) => [...b.to, ...b.cc].some((p) => mlSame(x, p.email))) || mine.find((x) => b.from.some((p) => mlSame(x, p.email))) || mine[0] || "";
  const date = mlWhen(b.date || o.row.date, true);
  const about = { account: o.account, folder: o.folder, validity: o.validity, uid: o.uid };
  const subject = (word) => (new RegExp(`^\\s*${word}:`, "i").test(b.subject) ? b.subject : `${word}: ${b.subject}`);
  if (how === "forward") {
    const lines = ["---------- Forwarded message ----------", `From: ${mlPeople(b.from)}`, `Date: ${date}`, `Subject: ${b.subject}`, `To: ${mlPeople(b.to)}`];
    return mlCompose({ kind: "forward", account: o.account, from, about, subject: subject("Fwd"), text: `\n\n${lines.join("\n")}\n\n${b.quote}`, keep: b.keep.map((f) => ({ ...f })) });
  }
  // Answering what you sent yourself goes to who you sent it to.
  const own = b.from.some(isMine);
  const to = own ? b.to : b.replyTo.length ? b.replyTo : b.from;
  const cc = how === "all" ? [...(own ? [] : b.to), ...b.cc].filter((p) => p.email && !isMine(p) && !to.some((t) => mlSame(t.email, p.email))) : [];
  const quote = b.quote.slice(0, ML_QUOTE).split("\n").map((l) => (l.startsWith(">") ? `>${l}` : `> ${l}`)).join("\n");
  mlCompose({ kind: "reply", account: o.account, from, about, to: mlPeople(to), cc: mlPeople(cc), subject: subject("Re"), text: `\n\nOn ${date}, ${mlWho(b.from)} wrote:\n${quote}` });
}

// A draft from the Drafts folder, to go on writing.
function mlGoOn(o) {
  const b = o.body, at = { account: o.account, folder: o.folder, validity: o.validity, uid: o.uid };
  if (ml.draft?.at?.uid === at.uid && ml.draft.at.folder === at.folder && ml.draft.account === at.account) return mlCompose(); // the one you have open
  return mlCompose({ kind: b.thread.reply ? "reply" : "new", account: o.account, from: b.from[0]?.email || "", to: mlPeople(b.to), cc: mlPeople(b.cc), bcc: mlPeople(b.bcc),
    subject: b.subject, text: (b.html ? b.quote : b.text).replace(/\n$/, ""), keep: b.keep.map((f) => ({ ...f })), about: at, at, thread: b.thread });
}

// What the server needs of it, for a save or to send it.
async function mlWritten(d) {
  const files = [];
  for (const f of d.files) files.push({ name: f.name, type: f.type, data: f.size ? await mlBase64(f) : "" });
  return { number: d.number, kind: d.kind, account: d.account, from: d.from, to: d.to, cc: d.cc, bcc: d.bcc, subject: d.subject, text: d.text,
    about: d.about, answers: d.answers, thread: d.thread, draft: d.at, keep: d.keep.map((f) => f.n), files };
}

function mlKeepSoon(d) {
  d.touched = true;
  d.since ||= Date.now();
  clearTimeout(d.timer);
  const size = [...d.files, ...d.keep].reduce((n, f) => n + f.size, 0);
  const wait = size > 2 * 1048576 ? ML_KEEP_FILES : ML_KEEP;
  d.timer = setTimeout(() => mlKeep(d), Math.max(0, Math.min(wait, d.since + Math.max(wait, ML_KEEP_MOST) - Date.now())));
}

// Saves it, once at a time: what's typed meanwhile is saved after. True once
// everything written is in Drafts.
async function mlKeep(d) {
  clearTimeout(d.timer);
  while (d.saving) await d.saving;
  if (!d.touched || d.sending || d.over) return !d.touched;
  if (![d.to, d.cc, d.bcc, d.subject, d.text].some((x) => x.trim()) && !d.files.length && !d.keep.length && !d.at) { d.touched = false; return true; }
  let done;
  d.saving = new Promise((resolve) => { done = resolve; });
  d.touched = false;
  d.since = 0;
  mlKept(d, "Saving…");
  try {
    const sent = [...d.files, ...d.keep]; // the server gives them back in this order, numbered as in the draft
    const got = await mlPost("draft", await mlWritten(d));
    if (d.kind === "reply" && !d.thread) d.answers = d.about; // marked answered once it's sent
    const now = new Map(sent.map((f, i) => [f, got.files[i]]));
    const kept = [...d.files, ...d.keep].filter((f) => now.get(f)).map((f) => now.get(f)); // less those taken out meanwhile
    const added = d.files.filter((f) => !now.has(f));
    d.files.splice(0, d.files.length, ...added);
    d.keep.splice(0, d.keep.length, ...kept);
    Object.assign(d, { at: got.draft, about: got.draft, thread: got.thread });
    d.drawFiles?.();
    mlKept(d, `Saved in Drafts, ${new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`);
  } catch (e) {
    d.touched = true;
    mlKept(d, `Not saved. ${e.message}`);
  }
  d.saving = null;
  done();
  if (ml.page === "mail" && mlIsDraft(ml)) mlRefresh(); // you went to look: the list has the new one
  return !d.touched;
}
function mlKept(d, text) {
  d.kept = text;
  if (ml.draft === d && $("ml-kept")) $("ml-kept").textContent = text;
}

// Off the page, and in Drafts for later.
async function mlPutAway() {
  const d = ml.draft;
  if (!d) return true;
  if (d.sending) { toast("The last one is still being sent."); return false; }
  if (!(await mlKeep(d))) { toast(d.kept || "It couldn't be saved."); return false; }
  if (ml.draft === d) ml.draft = null;
  return true;
}

function mlLeaveCompose() {
  ml.page = "mail";
  if (!ml.folder) return mlPickAccount(ml.account || ml.accounts[0].id);
  mlSide();
  mlShell();
  mlFirstPage();
}

function mlComposePage() {
  const d = ml.draft;
  const typed = (input, key) => { input.addEventListener("input", () => { d[key] = input.value; mlKeepSoon(d); }); return input; };
  const line = (label, key, attrs = {}) => {
    const input = typed(el("input", { class: "field-input", type: "text", value: d[key], autocomplete: "off", spellcheck: "false", ...attrs }), key);
    return { input, row: el("label", { class: "ml-to" }, el("span", {}, label), input) };
  };
  const people = { autocapitalize: "off", inputmode: "email" };
  const to = line("To", "to", people);
  const cc = line("Cc", "cc", people);
  const bcc = line("Bcc", "bcc", people);
  const subject = line("Subject", "subject", { spellcheck: "true", dir: "auto" });
  const from = el("select", { class: "field-input" }, ...mlFrom().map((f) => el("option", { value: `${f.account} ${f.email}` }, f.email)));
  from.value = `${d.account} ${d.from}`;
  from.addEventListener("change", () => { const at = from.value.indexOf(" "); d.account = from.value.slice(0, at); d.from = from.value.slice(at + 1); if (d.at || d.touched) mlKeepSoon(d); });
  const more = el("button", { type: "button", class: "mu-button secondary ml-more" }, "Cc, Bcc");
  const showMore = (on) => { cc.row.hidden = bcc.row.hidden = !on; more.hidden = on; };
  more.addEventListener("click", () => { showMore(true); cc.input.focus(); });
  showMore(Boolean(d.cc || d.bcc));
  const text = typed(el("textarea", { class: "field-input ml-writing", "aria-label": "Message", dir: "auto", spellcheck: "true" }), "text");
  text.value = d.text;
  const files = el("div", { class: "ml-files" });
  const drawFiles = () => files.replaceChildren(...[...d.keep.map((f) => [f, d.keep]), ...d.files.map((f) => [f, d.files])].map(([f, list]) => {
    const off = el("button", { type: "button", class: "ml-file-off", title: `Take ${f.name} out`, "aria-label": `Take ${f.name} out` }, svg(ML_ICONS.close));
    off.addEventListener("click", () => { list.splice(list.indexOf(f), 1); drawFiles(); mlKeepSoon(d); });
    return el("span", { class: "ml-file" }, svg(ML_ICONS.clip), el("span", {}, f.name), el("small", {}, bytes(f.size)), off);
  }));
  drawFiles();
  d.drawFiles = drawFiles;
  const addFiles = (list) => {
    for (const f of list) d.files.push(f);
    mlKeepSoon(d);
    if ([...d.files, ...d.keep].reduce((n, f) => n + f.size, 0) > 25 * 1048576) toast("That's more than 25 MB together: mail servers refuse that.");
    drawFiles();
  };
  const picker = el("input", { type: "file", multiple: "", hidden: "" });
  picker.addEventListener("change", () => { addFiles(picker.files); picker.value = ""; });
  const clip = el("button", { type: "button", class: "mu-button secondary" }, svg(ML_ICONS.clip), "Attach");
  clip.addEventListener("click", () => picker.click());
  const send = el("button", { type: "submit", class: "mu-button primary" }, svg(ML_ICONS.sent), "Send");
  const discard = el("button", { type: "button", class: "mu-button secondary" }, "Discard");
  discard.addEventListener("click", async () => {
    if ((d.touched || d.at || d.saving) && !(await confirmDialog({ title: "Discard this message?", body: "It's taken out of Drafts too, for good.", button: "Discard", destructive: true }))) return;
    d.over = true;
    clearTimeout(d.timer);
    if (ml.draft === d) ml.draft = null;
    while (d.saving) await d.saving;
    if (d.at) await mlPost("undraft", { number: d.number, draft: d.at }).catch((e) => toast(`Its draft is still there. ${e.message}`));
    if (ml.page === "compose" && !ml.draft) mlLeaveCompose();
  });
  const later = el("button", { type: "button", class: "mu-button secondary", title: "Close it and keep it in Drafts" }, "Later");
  later.addEventListener("click", async () => { later.disabled = true; d.touched ||= !d.at; if (await mlPutAway()) mlLeaveCompose(); else later.disabled = false; });
  const said = el("p", { class: "ml-problem", role: "alert" }, d.problem || "");
  const title = { reply: "Reply", forward: "Forward" }[d.kind] || "New message";
  const form = el("form", { class: "ml-compose" }, el("header", { class: "ml-compose-head" }, el("h1", {}, title), el("span", { class: "ml-kept", id: "ml-kept", role: "status" }, d.kept || ""), discard, later, clip, send),
    mlFrom().length > 1 ? el("label", { class: "ml-to" }, el("span", {}, "From"), from) : "", el("div", { class: "ml-to-line" }, to.row, more), cc.row, bcc.row, subject.row, files, picker, said, text);
  const busy = (on) => { send.disabled = discard.disabled = later.disabled = on; send.lastChild.textContent = on ? "Sending…" : "Send"; };
  busy(Boolean(d.sending));
  form.addEventListener("submit", (e) => { e.preventDefault(); mlSend(d, busy, said); });
  // Enter in a line isn't Send; Ctrl+Enter is, from anywhere.
  form.addEventListener("keydown", (e) => {
    if (e.key !== "Enter" || e.isComposing) return;
    if (e.ctrlKey || e.metaKey) { e.preventDefault(); if (!send.disabled) form.requestSubmit(); }
    else if (e.target.matches("input")) e.preventDefault();
  });
  form.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); form.classList.add("drop"); } });
  form.addEventListener("dragleave", (e) => { if (!form.contains(e.relatedTarget)) form.classList.remove("drop"); });
  form.addEventListener("drop", (e) => { form.classList.remove("drop"); if (e.dataTransfer?.files.length) { e.preventDefault(); addFiles(e.dataTransfer.files); } });
  $("ml-main").replaceChildren(form);
  if (!d.to) to.input.focus();
  else { text.focus(); text.setSelectionRange(0, 0); text.scrollTop = 0; }
}

const mlBase64 = (file) => new Promise((resolve, reject) => {
  const reader = new FileReader();
  reader.onload = () => resolve(reader.result.slice(reader.result.indexOf(",") + 1));
  reader.onerror = () => reject(new Error(`${file.name} can't be read. Take it out, or add it again.`));
  reader.readAsDataURL(file);
});

async function mlSend(d, busy, said) {
  if (d.sending) return;
  if (!`${d.to}${d.cc}${d.bcc}`.trim()) { said.textContent = "It needs someone to go to."; return; }
  if (!d.subject.trim() && !(await confirmDialog({ title: "Send it without a subject?", button: "Send" }))) return;
  if (d.sending || ml.draft !== d) return;
  d.sending = true;
  clearTimeout(d.timer);
  d.problem = said.textContent = "";
  busy(true);
  try {
    while (d.saving) await d.saving;
    const got = await mlPost("send", await mlWritten(d));
    ml.draft = null;
    toast(got.refused.length ? `Sent, but the server refused ${got.refused.join(", ")}.` : got.note ? `Sent. ${got.note}` : "Sent.");
    if (ml.page === "compose") mlLeaveCompose();
    else mlSide();
  } catch (e) {
    d.sending = false;
    d.problem = e.message;
    mlKeepSoon(d);
    if (ml.page === "compose") mlComposePage(); // it may have been left and opened again meanwhile
    else toast(e.message);
  }
}
document.addEventListener("visibilitychange", () => { if (document.hidden && ml.draft?.touched) mlKeep(ml.draft); });
window.addEventListener("beforeunload", (e) => { if (ml.draft?.touched || ml.draft?.sending) e.preventDefault(); });

// ------------------------------------------------------------- the accounts

// fix: an account whose login was refused, to give its password again.
function mlAccountsPage(fix = null, problem = "") {
  ml.page = "accounts";
  ml.open = null;
  ml.listAsk++;
  ml.readAsk++;
  ml.busy = false;
  mlSide();
  const page = el("div", { class: "mu-page ml-setup-page" });
  if (ml.accounts.length) {
    page.append(el("header", { class: "mu-head" }, el("h1", {}, "Accounts")), ...ml.accounts.map((a) => {
      const change = el("button", { type: "button", class: "mu-button secondary" }, "Change");
      change.addEventListener("click", () => mlAccountsPage(a));
      const off = el("button", { type: "button", class: "mu-button secondary" }, "Remove");
      off.addEventListener("click", async () => {
        if (!(await confirmDialog({ title: `Remove ${a.email}?`, body: "adlerOS forgets its login. The mail stays on its server.", button: "Remove", destructive: true }))) return;
        try { await mlPost("disconnect", { account: a.id }); } catch (e) { return toast(e.message); }
        ml.accounts = ml.accounts.filter((x) => x.id !== a.id);
        if (ml.account === a.id) Object.assign(ml, { account: null, folders: [], folder: null, list: [] });
        mlAccountsPage();
      });
      return el("div", { class: "ml-account-row" }, el("div", {}, el("b", {}, a.name || a.email), el("small", {}, `${a.email}, ${a.host}`)), change, off);
    }));
  }
  page.append(el("header", { class: "mu-head" }, el("h1", {}, fix ? fix.email : ml.accounts.length ? "Add another" : "Add your mail")), mlAccountForm(fix, problem));
  $("ml-main").replaceChildren(page);
}

function mlAccountForm(fix, problem) {
  let provider = (fix && ML_PROVIDERS.find((p) => p.host === fix.host)) || ML_PROVIDERS[fix ? ML_PROVIDERS.length - 1 : 0];
  const field = (label, attrs) => {
    const input = el("input", { class: "field-input", autocomplete: "off", spellcheck: "false", autocapitalize: "off", ...attrs });
    return { input, row: el("label", { class: "ml-field" }, el("span", {}, label), input) };
  };
  const address = field("Email address", { type: "email", value: fix?.email || "" });
  const password = field("Password", { type: "password", autocomplete: "new-password" });
  const name = field("Name here (optional)", { type: "text", placeholder: "Personal, Work…", value: fix?.name || "", maxlength: "60" });
  const host = field("IMAP server", { type: "text", placeholder: "imap.example.com" });
  const port = field("Port", { type: "text", inputmode: "numeric" });
  const user = field("User name, if it isn't the address", { type: "text", value: fix && fix.user !== fix.email ? fix.user : "" });
  const sender = field("Your name on what you send (optional)", { type: "text", value: fix?.sender || "", maxlength: "80", placeholder: "Nothing: only the address shows" });
  const aliases = field("Other addresses you write from (optional)", { type: "text", value: (fix?.addresses || []).slice(1).join(", "), placeholder: "Aliases of this account, commas between" });
  const smtp = field("Server for sending (SMTP)", { type: "text", placeholder: "smtp.example.com" });
  const smtpPort = field("Its port", { type: "text", inputmode: "numeric", placeholder: "465" });
  if (fix) { address.input.readOnly = true; password.input.placeholder = "Empty: the one it has"; }
  const help = el("p", { class: "vd-dim" });
  const said = el("p", { class: "ml-problem", role: "alert" }, problem);
  const chips = el("div", { class: "ml-providers", role: "group", "aria-label": "Where the account is" });
  const pick = (p, given = p) => {
    provider = p;
    host.input.value = given.host;
    port.input.value = given.port;
    help.textContent = p.help;
    address.input.placeholder = p.login || "you@example.com";
    for (const f of [host, port, smtp, smtpPort]) f.row.hidden = p.id !== "other";
    smtp.input.value = p.id === "other" && given.smtp || "";
    smtpPort.input.value = p.id === "other" && given.smtpPort || "";
    chips.replaceChildren(...ML_PROVIDERS.map((x) => {
      const b = el("button", { type: "button", class: `mu-button ${x === provider ? "primary" : "secondary"}`, "aria-pressed": String(x === provider) }, x.name);
      b.addEventListener("click", () => pick(x));
      return b;
    }));
  };
  pick(provider, fix || provider);
  const go = el("button", { type: "submit", class: "mu-button primary" }, fix ? "Save" : "Add account");
  const form = el("form", { class: "ml-form" }, chips, help, address.row, password.row, host.row, port.row, smtp.row, smtpPort.row, name.row, sender.row, aliases.row, user.row, said, go,
    el("p", { class: "vd-dim" }, "The login is kept on this machine, in adlerOS's own data folder, readable by you alone. It goes only to that account's mail servers, over TLS."));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    said.textContent = "";
    go.disabled = true;
    go.textContent = "Logging in…";
    try {
      const { account } = await mlPost("connect", { email: address.input.value.trim(), password: password.input.value, name: name.input.value.trim(),
        host: host.input.value.trim(), port: port.input.value.trim(), user: user.input.value.trim(),
        sender: sender.input.value.trim(), aliases: aliases.input.value.trim(), smtp: smtp.input.value.trim(), smtpPort: smtpPort.input.value.trim() });
      const at = ml.accounts.findIndex((a) => a.id === account.id);
      if (at < 0) ml.accounts.push(account);
      else ml.accounts[at] = account;
      toast(`${account.email} is connected.`);
      await mlPickAccount(account.id);
    } catch (err) {
      said.textContent = err.message;
      go.disabled = false;
      go.textContent = fix ? "Save" : "Add account";
    }
  });
  return form;
}
