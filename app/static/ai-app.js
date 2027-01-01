// AI: chats with a model of yours that can look in the apps you pick, and adds
// or changes things when you say yes. This is the window: the chats down the
// side, and the one that's open. What runs, and what has to be asked, is
// decided by adlerOS's server (app/features/ai_*.py); the page shows it.
// (static/ai.js is something else: the keys for AI apps elsewhere.)
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow, toggleWindow,
// registerWindow, registerNav, sideToggle, confirmDialog, nameDialog, openMenu,
// menuOn, openModal, closeModal, copyText, isOpen; ai-app-*.js.
"use strict";

const AC_SVG = {
  close: ["M18 6 6 18", "M6 6l12 12"], back: ["m15 18-6-6 6-6"], plus: ["M12 5v14", "M5 12h14"], chats: ["M4 6h16", "M4 12h16", "M4 18h10"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"],
  send: ["M12 19V5", "m6 11 6-6 6 6"], stop: ["M7 7h10v10H7z"], look: ["M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z", "m20 20-4-4"], down: ["m6 9 6 6 6-6"], gear: ["M4 7h10", "M18 7h2", "M4 17h2", "M10 17h10", "M16 5v4", "M8 15v4"],
};
const ac = { built: false, view: "chat", chat: null, chats: [], apps: [], picked: [], con: { connections: [], inUse: null, mayChange: true }, open: new Map(), drafts: new Map(), ticks: 0 };

async function acGet(path) {
  const { status, body } = await api(`/api/ai/${path}`).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(body?.error || "adlerOS's server didn't answer.");
  return body;
}
// Gives what it says, or null after saying why not. say: where, instead of a toast.
async function acPost(path, body, say = null) {
  const got = await api(`/api/ai/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (got.status === 401) showLock();
  if (got.status === 200) return got.body;
  const why = got.body?.error || "adlerOS's server didn't answer.";
  if (say) say.textContent = why; else toast(why);
  return null;
}

// ------------------------------------------------------------- the window

async function openAi() {
  acBuild();
  openWindow("ai");
  await acLoad();
}
async function acOpenSetup() { // from Settings, Connections
  acBuild();
  openWindow("ai");
  await acList();
  acSetup();
}
function toggleAi() { toggleWindow("ai", () => openAi()); }
function closeAi() {
  acAutoOff(ac.chat, true); // nobody is looking any more
  closeWindow("ai");
}

function acBuild() {
  if (ac.built) return;
  ac.built = true;
  const close = acButton(svg(AC_SVG.close), closeAi, "sheet-close mu-close", { "aria-label": "Close AI" });
  const section = el("section", { id: "ai", class: "sheet music-app ai-app", "aria-label": "AI", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close,
    el("div", { class: "mu-shell", id: "ac-shell" },
      el("aside", { class: "mu-side" }, acButton(el("span", { class: "ac-in" }, svg(AC_SVG.plus), "New chat"), acNew, "mu-button secondary ac-new"), el("nav", { class: "mu-side-nav", id: "ac-chats", "aria-label": "Chats" }),
        acButton(el("span", { class: "ac-in" }, svg(AC_SVG.gear), "Connections"), acSetup, "mu-nav ac-to-setup")),
      el("main", { class: "mu-main ac-main", id: "ac-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("ac-shell").append(sideToggle(section, "ai"));
  registerWindow("ai", { title: "AI", close: closeAi, hide: closeAi, dock: "ai", size: [1080, 760] });
  registerNav("ai", (dir) => { if (dir < 0 && ac.view !== "chat") acBackToChat(); });
  setInterval(() => { if (isOpen("ai") && !$("ai").classList.contains("minimized")) acAutoTick(); }, 1000);
}
// view: chat, setup, edit or log. On a phone the chats have the whole window
// until one is picked.
function acAt(view) {
  if (view !== "chat") acAutoOff(ac.chat, true);
  ac.view = view;
  $("ac-shell").classList.remove("listing");
  if (view !== "chat") acSide();
}

async function acCons() {
  try { ac.con = await acGet("connections"); } catch (e) { toast(e.message); }
}
async function acList() {
  try {
    const got = await acGet("chats");
    Object.assign(ac, { chats: got.chats, apps: got.apps, picked: got.picked });
  } catch (e) { toast(e.message); }
  acSide();
}
async function acLoad() {
  await Promise.all([acCons(), acList()]);
  if (!ac.con.connections.length && !ac.chats.length) return acSetup();
  if (ac.view !== "chat" && ac.chat) return undefined;
  if (ac.chat?.id) { if (!ac.chat.run) await acReload(ac.chat); return acShow(ac.chat); }
  return ac.chat ? acShow(ac.chat) : acNew();
}

// --------------------------------------------------------------- the side

function acSide() {
  const side = $("ac-chats");
  if (!side) return;
  side.replaceChildren(...(ac.chats.length ? ac.chats.map((row) => {
    const live = ac.open.get(row.id), on = ac.view === "chat" && ac.chat?.id === row.id;
    const b = acButton(el("span", { dir: "auto" }, ...acPlain(row.title || "A chat")), () => acOpen(row.id), `mu-nav${on ? " on" : ""}`, { title: row.title, ...(on ? { "aria-current": "page" } : {}) });
    if (live?.run) b.append(el("em", { class: "ml-count ac-dot", title: "It's answering" }));
    else if (row.waiting) b.append(el("em", { class: "ml-count", title: "Waits for your yes" }, String(row.waiting)));
    return menuOn(b, () => acChatMenu(row));
  }) : [el("p", { class: "mu-empty-line" }, "Your chats show up here.")]));
}
const acChatMenu = (row) => [{ label: "Rename…", run: () => acRename(row) }, { label: "Delete…", destructive: true, run: () => acDelete(row) }];

async function acRename(row) {
  const title = await nameDialog({ title: "Rename the chat", value: row.title, button: "Rename" });
  const got = title && await acPost("chat/title", { chat: row.id, title });
  if (!got) return;
  const c = ac.open.get(row.id);
  if (c) { c.title = got.title; acPaint(c); }
  acList();
}
async function acDelete(row) {
  if (!await confirmDialog({ title: "Delete this chat?", body: `"${row.title}" is gone for good, with everything in it. What it changed in your apps stays, and so do its lines in the log, without their words.`, button: "Delete", destructive: true })) return;
  const got = await acPost("chat/remove", { chat: row.id });
  if (!got) return;
  const here = ac.chat?.id === row.id;
  ac.open.delete(row.id);
  Object.assign(ac, { chats: got.chats, picked: got.picked });
  if (here) { ac.chat = null; acNew(); } else acSide();
}

// ------------------------------------------------------------------ chats

function acNew() {
  const had = ac.chat && !ac.chat.id && !ac.chat.run ? ac.chat : null;
  acShow(had || { id: null, title: "New chat", apps: [...ac.picked], messages: [], auto: { on: false }, run: null });
  $("ac-write")?.focus();
}
async function acOpen(id) {
  const had = ac.open.get(id);
  const c = had || { id, title: ac.chats.find((x) => x.id === id)?.title || "", apps: [], messages: [], auto: { on: false }, run: null, opening: true };
  ac.open.set(id, c);
  acShow(c);
  if (!c.run) await acReload(c);
  if (c.opening) { c.opening = false; acPaint(c); }
}
// Back where you were before the connections or the log.
function acBackToChat() { if (ac.chat?.id) acOpen(ac.chat.id); else acNew(); }

function acShow(c) {
  if (ac.chat !== c) { acKeepDraft(); acAutoOff(ac.chat, true); }
  ac.chat = c;
  acAt("chat");
  const write = el("textarea", { id: "ac-write", class: "field-input", rows: "1", placeholder: "Ask about your day, or for something to be done", "aria-label": "Your message" });
  write.value = ac.drafts.get(c.id || "") || "";
  write.addEventListener("keydown", (e) => {
    // On a phone Enter is a new line, like in its other apps.
    if (e.key !== "Enter" || e.shiftKey || e.isComposing || matchMedia("(pointer: coarse)").matches) return;
    e.preventDefault();
    acSend();
  });
  $("ac-main").replaceChildren(el("div", { class: "ac-chat" },
    el("header", { class: "ac-head" }, acButton(svg(AC_SVG.chats), () => $("ac-shell").classList.add("listing"), "mu-icon ac-to-chats", { title: "Chats", "aria-label": "Chats" }), el("h1", { id: "ac-title", dir: "auto" }),
      acButton(el("span", { id: "ac-con" }), (e) => acConMenu(e.currentTarget), "chip-button ac-con-button", { title: "The connection that answers. Press to switch", "aria-haspopup": "menu" }),
      acButton(svg(AC_SVG.more), (e) => acMore(e.currentTarget), "mu-icon", { title: "More", "aria-label": "More", "aria-haspopup": "menu" })),
    el("div", { id: "ac-auto", class: "ac-auto", role: "status", hidden: "" }),
    el("div", { id: "ac-log", class: "ac-talk", role: "log", "aria-label": "The chat", tabindex: "0" }),
    el("footer", { class: "ac-foot" }, el("div", { id: "ac-apps", class: "ac-chips", role: "group", "aria-label": "What it can look in" }),
      el("form", { class: "ac-write" }, write, acButton(svg(AC_SVG.send), () => (ac.chat.run ? ac.chat.run.stop.abort() : acSend()), "ac-send", { id: "ac-send" })))));
  $("ac-main").querySelector("form").addEventListener("submit", (e) => { e.preventDefault(); acSend(); });
  for (const m of c.messages) m.node = null;
  acPaintCon();
  acPaint(c, true);
  acSide();
}
function acKeepDraft() {
  const write = $("ac-write");
  if (write && ac.chat) ac.drafts.set(ac.chat.id || "", write.value);
}

function acMore(at) {
  const c = ac.chat, r = at.getBoundingClientRect(), row = c.id && { id: c.id, title: c.title };
  openMenu(r.left, r.bottom + 4, [...(row ? [c.auto?.on ? { label: "Stop auto mode", run: () => acAutoOff(c) } : { label: "Auto mode…", run: () => (c.run ? toast("It's still answering.") : acAutoDialog(c)) }, acChatMenu(row)[0]] : []),
    { label: "What it changed", run: acLog }, { label: "Connections…", run: acSetup }, ...(row ? [acChatMenu(row)[1]] : [])]);
}

// ---------------------------------------------------------- what's on screen

function acPaintCon() {
  const con = ac.con.connections.find((x) => x.id === ac.con.inUse);
  $("ac-con")?.replaceChildren(...(con ? [el("b", {}, ...acPlain(con.name)), " ", el("span", {}, ...acPlain(con.model))] : [ac.con.connections.length ? "Pick a connection" : "No connection"]), svg(AC_SVG.down));
}

// Everything of a chat that isn't a word coming in. Messages keep their nodes.
function acPaint(c, fresh = false) {
  if (c !== ac.chat || ac.view !== "chat" || !$("ac-log")) return;
  const log = $("ac-log"), end = fresh || acAtEnd();
  $("ac-title").replaceChildren(...acPlain(c.title));
  for (const m of c.messages) {
    if (!m.node) m.node = el("div", { class: `ac-message ${m.role}` });
    acDrawMessage(c, m);
  }
  const wanted = c.messages.map((m) => m.node), stop = acStopped(c);
  if (!c.messages.length) wanted.push(el("div", { class: "mu-empty ac-empty" }, el("h2", {}, c.opening ? "Opening…" : "What can it do for you?"), el("p", {}, c.opening ? "" : "It looks in the apps picked below. Anything it wants to add or change, it shows you first.")));
  if (c.run && !c.run.end) wanted.push(el("p", { class: "ac-busy", role: "status" }, c.run.speaks?.text && !c.run.speaks.looked.length ? "Writing…" : "Thinking…"));
  else if (c.busy) wanted.push(el("p", { class: "ac-busy", role: "status" }, "It's answering. Another device asked, or you opened it again meanwhile."));
  if (stop) wanted.push(el("div", { class: "ac-stopped", role: "status" }, el("p", {}, ...acPlain(stop.text)), ...(stop.switch ? [acButton("Switch the connection", (e) => acConMenu(e.currentTarget))] : []), ...(stop.again ? [acButton("Go on", acGoOn)] : [])));
  const was = [...log.childNodes];
  for (const n of was) if (!wanted.includes(n)) n.remove();
  wanted.forEach((n, i) => { if (log.childNodes[i] !== n) log.insertBefore(n, log.childNodes[i] || null); });
  log.setAttribute("aria-busy", String(Boolean(c.run)));
  const send = $("ac-send"), write = $("ac-write"), what = c.run ? "Stop" : "Send";
  send.replaceChildren(svg(AC_SVG[c.run ? "stop" : "send"]));
  send.title = what;
  send.setAttribute("aria-label", what);
  write.placeholder = acWaiting(c).length ? "Writing something else counts as a no" : "Ask about your day, or for something to be done";
  acPaintApps(c);
  acPaintAuto(c);
  if (end) acToEnd(true);
}

function acDrawMessage(c, m) {
  const node = m.node;
  if (m.role === "user") { if (!node.firstChild) menuOn(node, () => [{ label: "Copy", run: () => copyText(m.text) }]).append(el("div", { dir: "auto" }, ...acPlain(m.text))); return; }
  if (!node.firstChild) {
    m.parts = { thought: el("details", { class: "ac-thought", hidden: "" }, el("summary", {}, "What it thought"), el("p", { dir: "auto" })), text: el("div", { class: "ac-text", dir: "auto" }), looked: el("div", { class: "ac-looks" }), changes: el("div", { class: "ac-cards" }), by: el("small", { class: "ac-by" }) };
    node.append(...Object.values(m.parts));
    menuOn(m.parts.text, () => [{ label: "Copy", run: () => copyText(m.text) }]);
  }
  const { thought, text, looked, changes, by } = m.parts;
  if (m.thought) { thought.hidden = false; thought.lastChild.replaceChildren(...acPlain(m.thought)); }
  acDraw(text, m.text);
  m.looked.forEach((x, i) => { if (!looked.childNodes[i]) looked.append(acLook(x)); });
  // A card is drawn again when it or what it waits for is different.
  const key = JSON.stringify([Boolean(c.run), acWaiting(c).map((x) => x.id), m.changes.map((x) => [x.id, x.state, x.undo, x.error])]);
  if (m.changes.length && m.key !== key) { m.key = key; changes.replaceChildren(...m.changes.map((x) => acCard(c, x))); }
  by.replaceChildren(...(m.text || m.changes.length ? acPlain([m.connection, m.model].filter(Boolean).join(", ")) : []));
}

const acAtEnd = () => { const log = $("ac-log"); return !log || log.scrollHeight - log.scrollTop - log.clientHeight < 90; };
// Down to the newest, unless you scrolled up to read.
function acToEnd(always = false) {
  const log = $("ac-log");
  if (log && (always || acAtEnd())) log.scrollTop = log.scrollHeight;
}

// ------------------------------------------------------- what it can look in

function acPaintApps(c) {
  const box = $("ac-apps"), key = JSON.stringify([c.apps, Boolean(c.run || c.busy), ac.apps.length]);
  if (box.dataset.key === key && box.childElementCount) return;
  box.dataset.key = key;
  box.replaceChildren(...c.apps.map((id) => ac.apps.find((a) => a.id === id)).filter(Boolean).map((a) => {
    const chip = acButton(el("span", { class: "ac-in" }, acAppIcon(a.id), a.name, ...(a.private ? [el("small", {}, "private")] : []), svg(AC_SVG.close)), () => acPick(c, c.apps.filter((x) => x !== a.id)), `ac-chip${a.private ? " private" : ""}`, { title: `Take ${a.name} out`, "aria-label": `Take ${a.name} out of this chat` });
    chip.disabled = Boolean(c.run || c.busy);
    return chip;
  }), acButton(el("span", { class: "ac-in" }, svg(AC_SVG.plus), c.apps.length ? "Apps" : "Pick what it can look in"), () => acPickDialog(c), "ac-chip ac-add"));
}
async function acPick(c, apps) {
  if (c.run) { toast("It's still answering."); return false; }
  if (c.id) {
    const got = await acPost("chat/apps", { chat: c.id, apps });
    if (!got) return false;
    c.apps = got.apps;
    acAuto(c, { on: false });
  } else c.apps = ac.apps.map((a) => a.id).filter((id) => apps.includes(id));
  acPaint(c);
  return true;
}
function acPickDialog(c) {
  const boxes = ac.apps.map((a) => {
    const box = el("input", { type: "checkbox", value: a.id });
    box.checked = c.apps.includes(a.id);
    return [a, box, el("label", { class: "ac-pick" }, box, acAppIcon(a.id), el("span", {}, el("b", {}, a.name), el("small", {}, a.about)))];
  });
  const list = (secret) => el("div", { class: "ac-picks" }, ...boxes.filter(([a]) => a.private === secret).map(([, , row]) => row));
  const done = acButton("Done", async () => { if (await acPick(c, boxes.filter(([, box]) => box.checked).map(([a]) => a.id))) closeModal(); }, "button-primary wide");
  openModal(el("div", { class: "dialog material ac-dialog", role: "dialog", "aria-modal": "true", "aria-label": "What it can look in" }, el("h2", {}, "What can it look in?"),
    el("p", {}, "Only in this chat. A small model does better with a few. When it can read anything of yours, every search on the web asks you first, also after you take that app out again."), list(false), el("h3", {}, "Private"), el("p", { class: "ac-note" }, "These are never picked for you."), list(true),
    el("div", { class: "dialog-actions" }, acButton("Cancel", closeModal, "button-secondary"), done)));
}

// --------------------------------------------------------------- writing

async function acSend() {
  const c = ac.chat, write = $("ac-write"), text = write.value.trim();
  if (!text || c.run) return;
  if (!ac.con.inUse) { toast(ac.con.connections.length ? "Pick a connection first." : "Add a connection first."); return acConMenu($("ac-con").parentNode); }
  const mine = { role: "user", at: Date.now() / 1000, text }, cards = acWaiting(c);
  write.value = "";
  ac.drafts.delete(c.id || "");
  c.messages.push(mine);
  await acStream(c, "say", { text, ...(c.id ? { chat: c.id } : { apps: c.apps }) }, () => { for (const x of cards) x.state = "refused"; }, (why) => {
    // It wasn't taken, so it's back where you wrote it.
    c.messages = c.messages.filter((m) => m !== mine);
    if (ac.chat === c && $("ac-write") && !$("ac-write").value) $("ac-write").value = text;
    else ac.drafts.set(c.id || "", text);
    c.problem = { text: why, switch: true, again: false };
  });
}
function acGoOn() {
  const c = ac.chat;
  if (c.id && !c.run) acStream(c, "go-on", { chat: c.id }, null, (why) => { c.problem = { text: why, switch: true, again: true }; });
}
