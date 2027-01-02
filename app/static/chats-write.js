// Chats: writing. What you send shows at once and stays until the chat itself
// has it. Each message has an id of its own (txn), made here: when an answer
// gets lost, Retry sends the same id, and Matrix takes it for the same message.
// A bridge obeys what's written in its own chat, and in any chat a line that
// starts with its word (!wa). Those are asked about first, every time; the
// server refuses them without that (409, bot).
// Uses chats.js, chats-room.js, chats-photo.js, $, el, svg, toast, bytes, confirmDialog.
"use strict";

const CH_MOST = 100 * 1024 * 1024; // bytes a file may have, as on the server
const CH_COMMAND = /^[^\S\n]*![A-Za-z]/m;
const chLines = new Map(); // chat -> the one being sent, so they arrive in order

const chTxn = () => [...crypto.getRandomValues(new Uint8Array(16))].map((n) => n.toString(16).padStart(2, "0")).join("");
function chDraft(id) {
  if (!ch.drafts.has(id)) ch.drafts.set(id, { text: "", files: [] });
  return ch.drafts.get(id);
}

// Where typing brings up a keyboard on the screen, which covers half the chat.
const chTouch = () => document.body.classList.contains("phone") || matchMedia("(pointer: coarse)").matches;

// The box at the bottom of a chat, with what you'd begun there.
function chWriter(c) {
  if (c.encrypted) return "";
  if (c.old) return chGoOn(c);
  const d = chDraft(c.id), box = el("form", { class: "ch-write", id: "ch-write" }), phone = document.body.classList.contains("phone");
  const text = el("textarea", { class: "field-input", id: "ch-text", rows: "1", dir: "auto", placeholder: c.bot ? "A command for the bridge" : "Message", "aria-label": c.bot ? "A command for the bridge" : "Message" });
  const pick = el("input", { type: "file", multiple: "", hidden: "" }), add = el("button", { type: "button", class: "ch-icon", title: "Add a photo or a file", "aria-label": "Add a photo or a file" }, svg(CH_ICONS.attach));
  const send = el("button", { type: "submit", class: "ch-icon ch-send", title: "Send", "aria-label": "Send" }, svg(CH_ICONS.send));
  // A tap on Send leaves the cursor where it is, so the keyboard stays up, or stays away.
  send.addEventListener("mousedown", (e) => e.preventDefault());
  const grow = () => { text.style.height = "auto"; text.style.height = `${Math.min(text.scrollHeight, 180)}px`; };
  text.value = d.text;
  text.addEventListener("input", () => { d.text = text.value; grow(); });
  // On a phone Enter is a new line, as its chat apps have it: there's no Shift to hold.
  text.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey && !e.isComposing && !phone) { e.preventDefault(); chSubmit(c.id); } });
  text.addEventListener("paste", (e) => { const files = [...(e.clipboardData?.files || [])]; if (files.length) { e.preventDefault(); chAttach(c.id, files); } });
  add.addEventListener("click", () => pick.click());
  pick.addEventListener("change", () => { chAttach(c.id, [...pick.files]); pick.value = ""; });
  box.addEventListener("submit", (e) => { e.preventDefault(); chSubmit(c.id); });
  box.append(el("div", { class: "ch-with", id: "ch-with" }), el("div", { class: "ch-write-row" }, add, pick, text, send));
  const pane = $("ch-pane"), files = (e) => e.dataTransfer?.types.includes("Files");
  pane.ondragover = (e) => { if (files(e) && $("ch-write")) { e.preventDefault(); pane.classList.add("drop"); } };
  pane.ondragleave = (e) => { if (!pane.contains(e.relatedTarget)) pane.classList.remove("drop"); };
  pane.ondrop = (e) => { pane.classList.remove("drop"); if (ch.room && $("ch-write") && e.dataTransfer?.files.length) { e.preventDefault(); chAttach(ch.room.id, [...e.dataTransfer.files]); } };
  requestAnimationFrame(() => { chWith(); grow(); if (!chTouch()) text.focus({ preventScroll: true }); });
  return box;
}

// At the bottom of an old chat that has no live one yet. Its bridge opens that,
// and nobody else hears of it.
function chGoOn(c) {
  if (!c.goes_on) return el("p", { class: "ch-closed" }, "An old chat, to read and search.");
  const go = chButton(c.direct ? "Go on with this chat" : "Go on with this group", "primary", async () => {
    go.disabled = true;
    go.textContent = `Asking ${c.app_name}…`;
    try {
      const { room } = await chPost("go-on", { room: c.id });
      await chFetch();
      if (ch.room?.id === c.id) chOpen(room);
    } catch (e) { toast(chDot(e.message)); }
    if (go.isConnected) { go.disabled = false; go.textContent = c.direct ? "Go on with this chat" : "Go on with this group"; }
  });
  return el("div", { class: "ch-closed" }, el("p", {}, c.direct ? "This one isn't live yet. Nobody is told that you open it." : `This one isn't live yet. ${c.app_name} then brings in every group you're still in.`), go);
}

// What goes with the next message: the one it answers, and files.
function chWith() {
  const box = $("ch-with"), r = ch.room;
  if (!box || !r) return;
  const off = (label, run) => { const b = el("button", { type: "button", class: "ch-icon", title: label, "aria-label": label }, svg(CH_ICONS.close)); b.addEventListener("click", run); return b; };
  const d = chDraft(r.id);
  box.replaceChildren(...(r.reply ? [el("div", { class: "ch-answering" }, chQuote(r.reply, () => chJump(r.reply.id)), off("Don't answer it", () => chReply(null)))] : []),
    ...d.files.map((f) => el("div", { class: "ch-adding" }, svg(CH_ICONS.file), el("span", { dir: "auto" }, f.name), el("small", {}, bytes(f.size)), chHolds(f.type) ? el("small", { class: "ch-place" }, "It may say where it was taken") : "", off("Leave it out", () => { d.files = d.files.filter((x) => x !== f); chWith(); }))));
}
function chReply(m) {
  if (!ch.room) return;
  ch.room.reply = m && { id: m.id, name: m.name, mine: m.mine, kind: m.kind, text: m.text };
  chWith();
  $("ch-text")?.focus();
}
function chAttach(id, files) {
  const fit = files.filter((f) => f.size > 0 && f.size <= CH_MOST);
  if (fit.length < files.length) toast(files.some((f) => f.size > CH_MOST) ? "Files up to 100 MB." : "An empty file or a folder can't be sent.");
  chDraft(id).files.push(...fit);
  chWith();
  $("ch-text")?.focus();
}

// --------------------------------------------------------------- sending

const chAskBot = (c, text) => confirmDialog({
  title: "Send this to the bridge?", button: "Send the command",
  body: `${text ? `“${text.length > 200 ? `${text.slice(0, 200)}…` : text}” is` : "This would be"} a command to the ${c?.app_name ? `${c.app_name} ` : ""}bridge, not a message to a person. A command can log you out of the app or delete chats.`,
});

async function chSubmit(id) {
  const c = chEntry(id), d = chDraft(id), r = ch.room, text = d.text, files = d.files;
  if (!c || (!text.trim() && !files.length)) return;
  const command = c.bot || CH_COMMAND.test(text);
  if (command && !(await chAskBot(c, text.trim()))) return;
  if (r !== ch.room) return;
  const reply = r.reply, base = { room: id, bot: command, state: "", error: "", id: "" };
  // With files the words go under the first one.
  const out = files.length ? files.map((file, i) => ({ ...base, txn: chTxn(), file, text: i ? "" : text.trim(), reply: i ? null : reply })) : [{ ...base, txn: chTxn(), text: text.replace(/\s+$/, ""), reply }];
  Object.assign(d, { text: "", files: [] });
  r.reply = null;
  if ($("ch-text")) { $("ch-text").value = ""; $("ch-text").style.height = "auto"; }
  chWith();
  ch.out.push(...out);
  if (!r.tail) chOpen(id);
  await Promise.all(out.map(chSend));
}

function chSend(o) {
  Object.assign(o, { state: "sending", error: "" });
  chDraw();
  chBottom();
  const run = (chLines.get(o.room) || Promise.resolve()).then(() => chDeliver(o));
  chLines.set(o.room, run);
  return run;
}
async function chDeliver(o) {
  try {
    const got = o.file ? await chPut(o) : await chPost("send", { room: o.room, text: o.text, txn: o.txn, ...(o.reply ? { reply: o.reply.id } : {}), ...(o.bot ? { bot: true } : {}) });
    Object.assign(o, { state: "sent", id: got.id });
    const r = ch.room;
    if (!got.id || r?.id !== o.room || r.messages.some((m) => m.id === got.id)) ch.out = ch.out.filter((x) => x !== o);
    chDraw();
    if (r?.id === o.room) await chCatch();
  } catch (e) {
    if (e.bot && !o.bot) { // the server knows it for a command, and the page didn't
      if (await chAskBot(chEntry(o.room), o.text)) { o.bot = true; return chDeliver(o); }
      e = new Error("It wasn't sent, since it's a command to the bridge");
    }
    Object.assign(o, { state: "failed", error: chDot(e.message) });
    if (ch.room?.id === o.room) chDraw();
    else toast(`A message to ${chEntry(o.room)?.name || "a chat"} wasn't sent.`);
  }
}
async function chPut(o) {
  // JPEG and PNG go without the place they were taken (chats-photo.js).
  const f = o.file, body = (o.clean ||= /^image\//.test(f.type) || /\.(jpe?g|png)$/i.test(f.name || "") ? new Blob([chNoPlace(new Uint8Array(await f.arrayBuffer()))], { type: f.type }) : f), size = (o.size ||= await chMeasure(f));
  const query = new URLSearchParams({ room: o.room, name: f.name || "photo.png", txn: o.txn, ...(o.text ? { caption: o.text } : {}), ...(o.reply ? { reply: o.reply.id } : {}), ...size, ...(o.bot ? { bot: "1" } : {}) });
  return chApi(`file?${query}`, { method: "PUT", headers: { "Content-Type": f.type || "application/octet-stream" }, body });
}
// A picture's size, so the other side can leave room for it. Without one it goes too.
async function chMeasure(file) {
  if (!/^image\//.test(file.type) || typeof createImageBitmap !== "function") return {};
  try { const b = await createImageBitmap(file), size = { w: b.width, h: b.height }; b.close(); return size; } catch { return {}; }
}

// One of yours that the chat doesn't have yet.
function chOutgoing(o) {
  const failed = o.state === "failed", bubble = el("div", { class: "ch-bubble" });
  if (o.reply) bubble.append(chQuote(o.reply, () => chJump(o.reply.id)));
  if (o.file) bubble.append(el("div", { class: "ch-adding" }, svg(CH_ICONS.file), el("span", { dir: "auto" }, o.file.name), el("small", {}, bytes(o.file.size))));
  if (o.text) bubble.append(el("div", { class: "ch-text", dir: "auto" }, o.text));
  bubble.append(el("div", { class: "ch-foot" }, failed ? "Not sent" : o.state === "sent" ? "Sent" : "Sending…"));
  const body = el("div", { class: "ch-body" }, bubble);
  if (failed) {
    const drop = () => { ch.out = ch.out.filter((x) => x !== o); chDraw(); };
    body.append(el("div", { class: "ch-failed", role: "alert" }, el("span", {}, o.error), chButton("Retry", "primary", () => chSend(o)), chButton("Remove", "secondary", drop)));
  }
  return el("div", { class: `ch-msg mine first last ${failed ? "failed" : "waiting"}` }, body);
}

async function chReact(m, key) {
  const room = ch.room?.id;
  if (!room) return;
  try { await chPost("react", { room, id: m.id, key, txn: chTxn() }); } catch (e) { return toast(chDot(e.message)); }
  if (ch.room?.id === room) chCatch();
}
