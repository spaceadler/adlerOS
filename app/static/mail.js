// Mail: your accounts, each from its own server (IMAP), through adlerOS's
// server, which keeps the logins: they never reach the browser. An account's
// folders down the side, its messages newest first, and the one you're
// reading beside them (on a phone, a page of its own).
// An HTML message is a page of its own in a sandboxed frame: nothing in it
// can run, and pictures from the internet (which tell the sender you opened
// it) load only when you say so.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, registerNav, toggleWindow, sideToggle, confirmDialog,
// isOpen, viewIn, bytes, winLoad, winSave.
"use strict";

const ML_ICONS = {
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
  clip: ["m20 11-8.5 8.5a5 5 0 0 1-7-7L13 4a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4L14.5 7"],
  unread: ["M3 6h18v12H3z", "m3 7 9 6 9-6"],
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
  list: [], last: "", more: false, busy: false, open: null, page: "mail", listAsk: 0, readAsk: 0, folderAsk: 0, timer: null,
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
      el("aside", { class: "mu-side", id: "ml-side" }, el("div", { id: "ml-accounts" }), el("label", { class: "mu-search-box" }, svg(ML_ICONS.search), search),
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
  Object.assign(ml, { account: id, folders: [], folder: null, list: [], open: null, q: "", page: "mail" });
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
  $("ml-folders").replaceChildren(...ml.folders.map((f) => {
    const b = el("button", { type: "button", class: `mu-nav${ml.page === "mail" && f.id === ml.folder ? " on" : ""}`, title: f.path },
      svg(ML_ICONS[f.kind] || ML_ICONS.folder), el("span", {}, f.name), f.unread ? el("em", { class: "ml-count" }, String(f.unread)) : "");
    if (f.depth && !f.kind) b.style.paddingLeft = `${10 + Math.min(f.depth, 4) * 14}px`;
    b.addEventListener("click", () => mlPickFolder(f.id));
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

const mlListUrl = (after = "") => `messages?${mlQuery({ account: ml.account, folder: ml.folder, q: ml.q, after })}`;

async function mlFirstPage() {
  const ask = ++ml.listAsk;
  Object.assign(ml, { list: [], more: false, last: "", busy: true });
  $("ml-rows").replaceChildren(el("p", { class: "ml-note" }, ml.q ? "Searching…" : "Loading…"));
  $("ml-sub").textContent = "";
  try {
    const got = await mlApi(mlListUrl());
    if (ask !== ml.listAsk) return;
    Object.assign(ml, { list: got.messages, last: got.last, more: got.more, validity: got.validity, busy: false });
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
  if (ml.busy || !ml.more) return;
  ml.busy = true;
  const ask = ml.listAsk;
  try {
    const got = await mlApi(mlListUrl(ml.last));
    if (ask !== ml.listAsk) return;
    if (got.validity !== ml.validity) return mlFirstPage();
    const have = new Set(ml.list.map((m) => m.uid));
    ml.list.push(...got.messages.filter((m) => !have.has(m.uid)));
    Object.assign(ml, { last: got.last || ml.last, more: got.more, busy: false });
    mlRows();
  } catch (e) {
    if (ask !== ml.listAsk) return;
    Object.assign(ml, { busy: false, more: false }); // the refresh, or the folder again, tries once more
    toast(e.message);
  }
}

// New mail, and what other devices read: the first page again, put on top
// of what's there. A longer list you'd scrolled to stays.
async function mlRefresh(say = false) {
  if (!ml.folder || ml.busy || ml.page !== "mail") return;
  const ask = ml.listAsk;
  try {
    const [, got] = await Promise.all([mlLoadFolders(), mlApi(mlListUrl())]);
    if (ask !== ml.listAsk || ml.busy || ml.page !== "mail") return;
    if (got.validity !== ml.validity) return mlFirstPage();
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
  if (total !== undefined) $("ml-sub").textContent = ml.q ? `${total} for “${ml.q}”` : `${total} ${total === 1 ? "message" : "messages"}`;
  if (!ml.list.length) return box.replaceChildren(el("p", { class: "ml-note" }, ml.q ? "Nothing found in this folder." : "No messages here."));
  const kind = ml.folders.find((f) => f.id === ml.folder)?.kind;
  const focused = document.activeElement?.closest?.(".ml-row")?.dataset.uid;
  box.replaceChildren(...ml.list.map((m) => {
    const who = kind === "sent" || kind === "drafts" ? `To: ${mlWho(m.to) || "nobody yet"}` : mlWho(m.from) || "Unknown sender";
    const row = el("button", { type: "button", class: `ml-row${m.seen ? "" : " unread"}${ml.open?.uid === m.uid ? " on" : ""}`, "data-uid": m.uid },
      el("span", { class: "ml-row-top" }, el("b", { dir: "auto" }, who), el("time", {}, mlWhen(m.date))),
      el("span", { class: "ml-row-sub" }, el("span", { dir: "auto" }, m.subject || "(no subject)"), m.flagged ? svg(ML_ICONS.flagged) : "", m.files ? svg(ML_ICONS.clip) : ""));
    if (!m.seen) row.setAttribute("aria-label", `Unread. ${who}. ${m.subject || "No subject"}. ${mlWhen(m.date)}`);
    row.addEventListener("click", () => mlOpen(m));
    return row;
  }), ml.more ? el("p", { class: "ml-note" }, "Loading older messages…") : "");
  if (focused) box.querySelector(`[data-uid="${focused}"]`)?.focus({ preventScroll: true });
  // A list shorter than the window never scrolls, so it asks by itself.
  if (ml.more && box.clientHeight && box.scrollHeight <= box.clientHeight + 40) mlMore();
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
    mlRender();
    if (!m.seen) mlSeen(m, true, at);
  } catch (e) {
    if (ask !== ml.readAsk) return;
    ml.open.error = e.message;
    mlRender();
  }
}
function mlCloseMessage() {
  const uid = ml.open?.uid;
  ml.open = null;
  ml.readAsk++;
  mlRender();
  mlRows();
  $("ml-rows")?.querySelector(`[data-uid="${uid}"]`)?.focus({ preventScroll: true });
}

async function mlSeen(m, seen, at) {
  try {
    await mlPost("seen", { account: at.account, folder: at.folder, validity: at.validity, uids: [m.uid], seen });
  } catch (e) { return toast(e.message); }
  if (ml.account !== at.account) return;
  const f = ml.folders.find((x) => x.id === at.folder);
  if (f && m.seen !== seen) f.unread = Math.max(0, (f.unread || 0) + (seen ? -1 : 1));
  m.seen = seen;
  const listed = ml.folder === at.folder && ml.list.find((x) => x.uid === m.uid); // a refresh may have made it anew
  if (listed) listed.seen = seen;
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
  const unread = el("button", { type: "button", class: "mu-button secondary" }, svg(ML_ICONS.unread), "Mark unread");
  unread.addEventListener("click", async () => { await mlSeen(o.row, false, o); if (ml.open === o) mlCloseMessage(); });
  const person = (p) => el("span", { class: "ml-person", dir: "auto" }, p.name && p.email ? `${p.name} <${p.email}>` : p.name || p.email);
  const line = (label, people) => (people.length ? el("p", { class: "ml-line" }, el("span", {}, label), ...people.slice(0, 12).map(person), people.length > 12 ? `and ${people.length - 12} more` : "") : "");
  const parts = [el("div", { class: "ml-bar" }, back, unread),
    el("header", { class: "ml-head" }, el("h1", { dir: "auto" }, b.subject || "(no subject)"), line("From", b.from), line("To", b.to), line("Cc", b.cc), el("p", { class: "ml-date" }, mlWhen(b.date || o.row.date, true)))];
  if (b.files.length) {
    parts.push(el("div", { class: "ml-files" }, ...b.files.map((f) => el("a", { class: "ml-file", href: `/api/mail/file?${mlAbout(o)}&n=${f.n}`, download: f.name, title: `Download ${f.name}` },
      svg(ML_ICONS.clip), el("span", {}, f.name), el("small", {}, bytes(f.size))))));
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
  box.replaceChildren(...parts);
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
      const change = el("button", { type: "button", class: "mu-button secondary" }, "Change login");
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
  if (fix) address.input.readOnly = true;
  const help = el("p", { class: "vd-dim" });
  const said = el("p", { class: "ml-problem", role: "alert" }, problem);
  const chips = el("div", { class: "ml-providers", role: "group", "aria-label": "Where the account is" });
  const pick = (p, given = p) => {
    provider = p;
    host.input.value = given.host;
    port.input.value = given.port;
    help.textContent = p.help;
    address.input.placeholder = p.login || "you@example.com";
    host.row.hidden = port.row.hidden = p.id !== "other";
    chips.replaceChildren(...ML_PROVIDERS.map((x) => {
      const b = el("button", { type: "button", class: `mu-button ${x === provider ? "primary" : "secondary"}`, "aria-pressed": String(x === provider) }, x.name);
      b.addEventListener("click", () => pick(x));
      return b;
    }));
  };
  pick(provider, fix || provider);
  const go = el("button", { type: "submit", class: "mu-button primary" }, fix ? "Save" : "Add account");
  const form = el("form", { class: "ml-form" }, chips, help, address.row, password.row, host.row, port.row, name.row, user.row, said, go,
    el("p", { class: "vd-dim" }, "The login is kept on this machine, in adlerOS's own data folder, readable by you alone. It goes only to that mail server, over TLS."));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    said.textContent = "";
    go.disabled = true;
    go.textContent = "Logging in…";
    try {
      const { account } = await mlPost("connect", { email: address.input.value.trim(), password: password.input.value, name: name.input.value.trim(),
        host: host.input.value.trim(), port: port.input.value.trim(), user: user.input.value.trim() });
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
