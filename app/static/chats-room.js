// Chats: one chat and its messages. The newest are at the bottom, older ones
// come as you scroll up, and nothing jumps while you read further up.
// A page of messages can bring reactions to older ones ("late"): they're added
// to those, also when they're only loaded afterwards (chMerge).
// What's written is drawn by chText: text, and the addresses in it as links
// that say where they go. Nothing here makes HTML out of a message.
// Uses chats.js, chats-write.js, $, el, svg, api, toast, bytes, copyText,
// menuOn, openMenu, nameDialog, isActive, downloadFile, viewAddress.
"use strict";

const CH_PAGE = 40;
const CH_TOGETHER = 10 * 60 * 1000; // messages this close are one block
const CH_NEAR = 90; // pixels from the bottom that still are the bottom

function chOpen(id, at = "") {
  const c = chEntry(id);
  if (!c) return toast("That chat isn't here any more.");
  const r = { id, messages: [], older: "", newer: "", tail: !at, late: new Map(), fresh: 0, mark: "", readTo: "", reply: null, busy: false, again: false, until: 0, ready: false };
  ch.room = r;
  $("ch-split").classList.add("reading");
  const line = el("div", { class: "ch-line", id: "ch-line", tabindex: "0", role: "log", "aria-label": "Messages" }, el("div", { class: "ch-messages", id: "ch-messages" }));
  const down = el("button", { type: "button", class: "ch-down", id: "ch-down", hidden: "" }, svg(CH_ICONS.down), el("span", {}));
  down.addEventListener("click", () => chLatest());
  line.addEventListener("scroll", () => chScrolled());
  $("ch-pane").replaceChildren(chHead(c), el("div", { class: "ch-middle" }, line, down), chWriter(c));
  chList();
  chLoadRoom(r, at, c.unread);
}
async function chLoadRoom(r, at, unread) {
  const c = chEntry(r.id), say = (...what) => $("ch-messages").replaceChildren(el("div", { class: "ml-note ch-say" }, ...what));
  if (c.encrypted) return say(el("p", {}, "This chat is encrypted, and only an app that holds its keys can read it. Open it in Element."), chElementButton());
  say("Opening…");
  let got;
  try { got = await chApi(at ? `around?room=${encodeURIComponent(r.id)}&id=${encodeURIComponent(at)}&n=${CH_PAGE}` : `messages?room=${encodeURIComponent(r.id)}&n=${CH_PAGE}`); } catch (e) {
    if (ch.room === r) say(el("p", {}, chDot(e.message)), chButton("Try again", "secondary", () => chOpen(r.id, at)));
    return;
  }
  if (ch.room !== r) return; // you opened another one meanwhile
  Object.assign(r, { messages: got.messages.reverse(), older: got.older, newer: at ? got.newer : "", ready: true });
  chLate(r, got.late);
  if (!at && unread) r.mark = r.messages.filter((m) => !m.mine).at(-unread)?.id || "";
  $("ch-messages").replaceChildren();
  chDraw();
  if (at) chShow(at);
  else chBottom();
  chScrolled();
}
function chShut() {
  ch.room = null;
  $("ch-split")?.classList.remove("reading");
  $("ch-pane")?.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, ch.list.length ? "Pick a chat to read it." : "")));
  if ($("ch-rows")) chList();
}

function chHead(c) {
  const back = el("button", { type: "button", class: "ch-icon ch-back", "aria-label": "Back to the list", title: "Back to the list" }, svg(CH_ICONS.back));
  back.addEventListener("click", () => chShut());
  const what = [c.app_name, c.bot ? "the bridge itself" : ch.archive.includes(c) ? "an old chat" : c.encrypted ? "encrypted" : c.direct ? "" : "a group"].filter(Boolean).join(", ");
  return el("header", { class: "ch-head" }, back, chFace(c.name, c.picture, c.app ? chMark(c.app, c.app_name) : ""), el("div", {}, el("h1", { dir: "auto" }, c.name), el("p", {}, what)), cwHead(c));
}

// --------------------------------------------------- what comes, older and newer

// Two lists of reactions to the same message as one. The same page may come
// twice, so whoever is in both counts once.
function chMerge(a, b) {
  const out = new Map(a.map((r) => [r.key, r]));
  for (const r of b) {
    const had = out.get(r.key), who = [...new Set([...(had?.who || []), ...r.who])];
    out.set(r.key, had ? { key: r.key, who, mine: had.mine || r.mine, count: Math.max(had.count, r.count, who.length) } : r);
  }
  return [...out.values()];
}
// late: {message: its reactions}, for messages older than the page it came with.
function chLate(r, late) {
  for (const [id, got] of Object.entries(late || {})) r.late.set(id, chMerge(r.late.get(id) || [], got));
  for (const m of r.messages) if (r.late.has(m.id)) { m.reactions = chMerge(m.reactions, r.late.get(m.id)); r.late.delete(m.id); }
}
const chFresh = (r, got) => { const have = new Set(r.messages.map((m) => m.id)); return got.messages.reverse().filter((m) => !have.has(m.id)); };

async function chMore(way) {
  const r = ch.room;
  if (!r?.ready || r.busy || !r[way] || Date.now() < r.until) return;
  r.busy = true;
  try {
    const got = await chApi(`messages?room=${encodeURIComponent(r.id)}&n=${CH_PAGE}&${way === "older" ? "before" : "after"}=${encodeURIComponent(r[way])}`);
    if (ch.room !== r) return;
    const more = chFresh(r, got);
    r.messages = way === "older" ? [...more, ...r.messages] : [...r.messages, ...more];
    r[way] = got[way];
    chLate(r, got.late);
    chHold(chDraw);
  } catch (e) {
    r.until = Date.now() + 5000;
    if (ch.room === r) toast(chDot(e.message));
  } finally { r.busy = false; }
  if (ch.room !== r) return;
  if (!r.newer && !r.tail) { r.tail = r.again = true; } // read on to the end: from here it's live
  if (r.again) { r.again = false; await chCatch(); }
  chScrolled();
}

// Something changed in the open chat: its newest page again, which has what's
// new, edited and deleted in it.
async function chCatch() {
  const r = ch.room;
  if (!r?.ready) return;
  if (!r.tail) { r.fresh++; return chDown(); }
  if (r.busy) { r.again = true; return; }
  r.busy = true;
  try {
    const got = await chApi(`messages?room=${encodeURIComponent(r.id)}&n=${CH_PAGE}`);
    if (ch.room === r) chTail(r, got);
  } catch { /* the next news brings it */ } finally { r.busy = false; }
  if (r.again && ch.room === r) { r.again = false; await chCatch(); }
}
function chTail(r, got) {
  const now = got.messages.reverse(), ids = new Set(now.map((m) => m.id)), had = new Set(r.messages.map((m) => m.id)), last = r.messages.at(-1)?.time || 0;
  const from = r.messages.findIndex((m) => ids.has(m.id)), low = chLow();
  if (from < 0) Object.assign(r, { older: got.older }); // a long time away, or a new chat: start from here
  r.messages = [...(from < 0 ? [] : r.messages.slice(0, from).filter((m) => !ids.has(m.id))), ...now];
  chLate(r, got.late);
  const sent = ch.out.filter((o) => o.id && ids.has(o.id));
  ch.out = ch.out.filter((o) => !sent.includes(o));
  if (low) { chDraw(); chBottom(); } else {
    r.fresh += now.filter((m) => !had.has(m.id) && !m.mine && m.time >= last).length;
    chHold(chDraw);
  }
  chScrolled();
}

// --------------------------------------------------------------- scrolling

const chLow = () => { const l = $("ch-line"); return !l || l.scrollHeight - l.scrollTop - l.clientHeight < CH_NEAR; };
function chBottom() { const l = $("ch-line"); if (l) l.scrollTop = l.scrollHeight; }
// Draws without moving what you're reading.
function chHold(draw) {
  const l = $("ch-line"), top = l.getBoundingClientRect().top;
  const first = [...$("ch-messages").children].find((n) => n.dataset.id && n.getBoundingClientRect().bottom > top), was = first?.getBoundingClientRect().top;
  draw();
  const now = first && [...$("ch-messages").children].find((n) => n.dataset.id === first.dataset.id);
  if (now) l.scrollTop += now.getBoundingClientRect().top - was;
}
function chScrolled() {
  const l = $("ch-line"), r = ch.room;
  if (!l || !r) return;
  if (chLow() && r.tail) r.fresh = 0;
  chDown();
  if (l.clientHeight) { // it's on the screen
    if (l.scrollTop < 400 && r.older) chMore("older");
    else if (r.newer && l.scrollHeight - l.scrollTop - l.clientHeight < 400) chMore("newer");
  }
  chRead();
}
function chDown() {
  const b = $("ch-down"), r = ch.room;
  if (!b || !r) return;
  b.hidden = r.tail && chLow();
  b.querySelector("span").textContent = r.fresh ? (r.tail && r.fresh > 1 ? `${r.fresh} new messages` : "New messages") : "";
  b.setAttribute("aria-label", r.fresh ? "New messages, go down" : "To the newest");
}
function chLatest() {
  const r = ch.room;
  if (!r.tail) return chOpen(r.id);
  chBottom();
  chScrolled();
}
function chShow(id) {
  const node = [...$("ch-messages").children].find((n) => n.dataset.id === id);
  node?.scrollIntoView({ block: "center" });
  node?.classList.add("found");
  if (node) setTimeout(() => node.classList.remove("found"), 2200);
  return Boolean(node);
}
// To the message an answer is to: here, or opened around it.
function chJump(id) { if (!chShow(id)) chOpen(ch.room.id, id); }

// Read up to the last one, once it's on the screen of a window you're using.
async function chRead() {
  const r = ch.room;
  if (!r?.ready || !r.tail || document.hidden || !isActive("chats") || !chLow() || ch.archive.some((c) => c.id === r.id)) return;
  const last = r.messages.findLast((m) => !m.mine);
  if (!last || last.id === r.readTo) return;
  const before = r.readTo;
  r.readTo = last.id;
  await chPost("read", { room: r.id, id: last.id }).catch(() => { r.readTo = before; });
}

// ---------------------------------------------------------------- drawing

function chDraw() {
  const r = ch.room, c = r && chEntry(r.id);
  if (!c || !r.ready) return;
  const out = [];
  let day = null, before = null;
  for (const [i, m] of r.messages.entries()) {
    const date = new Date(m.time).toDateString(), next = r.messages[i + 1];
    if (date !== day) out.push({ key: `day ${date}`, sig: chDayName(m.time), make: () => el("p", { class: "ch-day" }, chDayName(m.time)) });
    if (m.id === r.mark) out.push({ key: "mark", sig: "", make: () => el("p", { class: "ch-day ch-new" }, "New messages") });
    const first = date !== day || m.id === r.mark || !chSame(before, m), last = !next || !chSame(m, next) || new Date(next.time).toDateString() !== date || next.id === r.mark;
    out.push({ key: m.id, sig: JSON.stringify([m, first, last]), make: () => chMessage(m, c, first, last) });
    day = date;
    before = m;
  }
  if (!r.messages.length && !r.older) out.push({ key: "none", sig: "", make: () => el("p", { class: "ch-day" }, "Nothing here yet.") });
  const done = new Set(r.messages.map((m) => m.id));
  for (const o of ch.out) if (o.room === r.id && !done.has(o.id)) out.push({ key: `out ${o.txn}`, sig: `${o.state} ${o.error}`, make: () => chOutgoing(o) });
  chFill($("ch-messages"), out);
}
const chSame = (a, b) => Boolean(a) && a.sender === b.sender && a.kind !== "emote" && b.kind !== "emote" && b.time - a.time < CH_TOGETHER;
function chDayName(ms) {
  const days = chDays(ms), at = new Date(ms);
  return days === 0 ? "Today" : days === 1 ? "Yesterday" : at.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long", ...(at.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
}

function chMessage(m, c, first, last) {
  const act = el("div", { class: "ch-act" }), group = !c.direct && !m.mine, can = !c.encrypted && !ch.archive.includes(c);
  const small = (label, icon, run) => { const b = el("button", { type: "button", class: "ch-icon", title: label, "aria-label": label }, svg(CH_ICONS[icon])); b.addEventListener("click", () => run(b)); return b; };
  const below = (b, items) => { const at = b.getBoundingClientRect(); openMenu(at.left, at.bottom + 4, items); };
  if (can) act.append(small("Reply", "reply", () => chReply(m)), ...(c.bot ? [] : [small("React", "react", (b) => below(b, chReactItems(m)))]));
  act.append(small("More", "more", (b) => below(b, chMenu(m, c, can))));
  const bubble = el("div", { class: "ch-bubble" });
  if (group && first) bubble.append(el("div", { class: "ch-name", dir: "auto", title: m.sender }, m.name));
  if (m.reply) bubble.append(chQuote(m.reply, () => chJump(m.reply.id)));
  if (m.file) bubble.append(chFile(m));
  if (m.kind === "emote") bubble.append(el("div", { class: "ch-text" }, el("bdi", {}, m.mine ? "You" : m.name), " ", el("bdi", {}, ...chText(m.text))));
  else if (m.kind === "location") bubble.append(el("div", { class: "ch-text", dir: "auto" }, "A place", m.place ? `: ${m.place.replace(/^geo:/, "").replace(",", ", ")}` : "", m.text ? "\n" : "", ...chText(m.text)));
  else if (m.text) bubble.append(el("div", { class: "ch-text", dir: "auto" }, ...chText(m.text)));
  else if (!m.file) bubble.append(el("div", { class: "ch-text ch-odd" }, "Chats can't show this one. Element can."));
  bubble.append(el("div", { class: "ch-foot" }, m.edited ? "edited " : "", el("time", { title: new Date(m.time).toLocaleString() }, chClock(m.time))));
  const reactions = m.reactions.length ? el("div", { class: "ch-reactions" }, ...m.reactions.map((r) => {
    const b = el("button", { type: "button", class: r.mine ? "on" : "", title: r.who.join(", "), "aria-label": `${r.key}, ${r.count}: ${r.who.join(", ")}` }, el("bdi", {}, r.key), r.count > 1 ? el("span", {}, String(r.count)) : "");
    b.addEventListener("click", () => (r.mine ? toast("Taking a reaction back works in the app it's from, or in Element.") : can && chReact(m, r.key)));
    return b;
  })) : "";
  const node = el("div", { class: `ch-msg${m.mine ? " mine" : ""}${first ? " first" : ""}${last ? " last" : ""}${m.kind === "notice" ? " notice" : ""}${group ? " group" : ""}`, "data-id": m.id },
    group ? (last ? chFace(m.name, m.picture) : el("span", { class: "ch-face none" })) : "", el("div", { class: "ch-body" }, bubble, reactions), act);
  return menuOn(node, () => chMenu(m, c, can));
}
function chMenu(m, c, can) {
  const file = chMedia(m.file?.media, "?download=1");
  return [can && { label: "Reply", run: () => chReply(m) }, can && !c.bot && { label: "React", items: chReactItems(m) }, m.text && { label: "Copy text", run: () => copyText(m.text) }, ...ckItems(m, c),
    file && { label: "Download", run: () => downloadFile("", file) }, { label: "Who wrote it", run: () => toast(`${m.name}: ${m.sender}`) }].filter(Boolean);
}
const CH_REACTIONS = ["\u{1F44D}", "\u2764\uFE0F", "\u{1F602}", "\u{1F62E}", "\u{1F622}", "\u{1F64F}"];
const chReactItems = (m) => [...CH_REACTIONS.map((key) => ({ label: key, run: () => chReact(m, key) })), { label: "Another one…", run: async () => { const key = await nameDialog({ title: "React with", button: "React" }); if (key) chReact(m, key); } }];

function chQuote(reply, run) {
  const words = reply.text || CH_KINDS[reply.kind] || "A message that isn't here";
  const b = el("button", { type: "button", class: "ch-quote", title: "Go to this message" }, el("b", { dir: "auto" }, reply.mine ? "You" : reply.name || "Somebody"), el("span", { dir: "auto" }, words));
  b.addEventListener("click", run);
  return b;
}

// ------------------------------------------------- files, and the text itself

function chFile(m) {
  const f = m.file, url = chMedia(f.media), shape = f.w > 0 && f.h > 0 ? `aspect-ratio: ${Math.min(Math.max(f.w / f.h, 0.4), 3)}; ` : "";
  const gone = () => el("div", { class: "ch-text ch-odd" }, `${CH_KINDS[m.kind] || "File"}: it can't be fetched.`);
  if (!url) return gone();
  if (m.kind === "image" || m.kind === "sticker" || m.kind === "video") {
    const small = m.kind === "video" ? chMedia(f.thumb, "?w=800") : chMedia(f.thumb || f.media, "?w=800"), what = CH_KINDS[m.kind];
    const b = el("button", { type: "button", class: `ch-picture ${m.kind}`, style: shape && small ? `${shape}width: ${Math.min(f.w, f.h > f.w ? 240 : 340)}px;` : "", title: f.name, "aria-label": `${what}: ${f.name}` });
    if (small) {
      const img = el("img", { src: small, alt: "", loading: "lazy" }), low = shape ? null : chLow();
      img.addEventListener("load", () => { if (low && ch.room?.tail) chBottom(); });
      img.addEventListener("error", () => img.replaceWith(el("span", {}, what)));
      b.append(img);
    } else b.append(el("span", {}, `${what}${f.size ? `, ${bytes(f.size)}` : ""}`));
    if (m.kind === "video") b.append(svg(CH_ICONS.play));
    b.addEventListener("click", () => viewAddress(m.kind === "video" ? "video" : "image", f.name, url, chMedia(f.media, "?download=1")));
    return b;
  }
  if (m.kind === "audio") return el("audio", { class: "ch-audio", controls: "", preload: "none", src: url, title: f.name });
  return el("a", { class: "ml-file ch-file", href: chMedia(f.media, "?download=1"), download: "" }, svg(CH_ICONS.file), el("span", { dir: "auto" }, f.name), f.size ? el("small", {}, bytes(f.size)) : "");
}

// A message's text, with its addresses as links. A link's words are the
// address it goes to, as written or, where that reads like another site (a
// foreign letter for a Latin one), as it really is. Only the web, mail and phone numbers:
// anything else stays text. So does one with a name before its site
// (https://bank.example@elsewhere.example), which only misleads.
const CH_ADDRESS = /\b(?:https?:\/\/|mailto:|tel:)[^\s<>"\u201c\u201d\u00ab\u00bb]+/gi;
function chText(text) {
  const out = [];
  let at = 0;
  for (const found of text.matchAll(CH_ADDRESS)) {
    let words = found[0].replace(/[.,;:!?'*_~]+$/, "");
    while (/[)\]}]$/.test(words) && words.split(/[)\]}]/).length > words.split(/[([{]/).length) words = words.slice(0, -1).replace(/[.,;:!?'*_~]+$/, "");
    const link = chLink(words);
    if (!link) continue;
    out.push(text.slice(at, found.index), link);
    at = found.index + words.length;
  }
  out.push(text.slice(at));
  return out.filter((x) => x !== "");
}
function chLink(words) {
  let url;
  try { url = new URL(words); } catch { return null; }
  const web = url.protocol === "http:" || url.protocol === "https:";
  if (!(web ? url.hostname && !url.username && !url.password : ["mailto:", "tel:"].includes(url.protocol) && url.pathname)) return null;
  const start = `${url.protocol}//${url.host}`, same = !web || (words.toLowerCase().startsWith(start) && !/[^/?#]/.test(words.slice(start.length, start.length + 1)));
  return el("a", { class: "ch-link", href: url.href, target: "_blank", rel: "noopener noreferrer", referrerpolicy: "no-referrer", dir: "ltr", title: url.href }, same ? words : url.href);
}
