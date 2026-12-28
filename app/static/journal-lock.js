// Journal's locked parts: entries encrypted in this browser before they're
// saved, so the server, the sync and the backups only ever have ciphertext.
// - A part has one random key (AES-256-GCM) that encrypts its entries, each
//   save with a fresh nonce. The key itself is in the part's folder, wrapped
//   with one made from your passphrase (PBKDF2, SHA-256), so changing the
//   passphrase rewrites that one file. There's no way in without it.
// - An unlocked key is only in this page's memory, and can't be read out of
//   it. It's forgotten when Journal closes, after JL_IDLE without a touch,
//   or when you say so.
// - Not hidden: how many entries there are, their dates (the files' names)
//   and about how long each is.
// Browsers have the cryptography only on https pages.
// Uses $, el, svg, api, toast, openModal, closeModal, and jr… (journal.js).
"use strict";

const JL_ROUNDS = 600000; // PBKDF2's, as OWASP advises for SHA-256
const JL_IDLE = 10 * 60 * 1000;
const JL_HEAD = "adleros-journal-1"; // an entry's first line; then its nonce, then the words
const JL_SHORTEST = 8;
const jl = { keys: new Map(), words: new Map(), touched: 0 }; // part's id -> key; path -> { text, mtime }, while unlocked

const jlCan = () => Boolean(globalThis.crypto?.subtle);
const jlOpen = (id) => jl.keys.has(id);
const jlTo64 = (bytes) => { let s = ""; for (const b of new Uint8Array(bytes)) s += String.fromCharCode(b); return btoa(s); };
const jlFrom64 = (text) => Uint8Array.from(atob(text), (c) => c.charCodeAt(0));
const jlRandom = (n) => crypto.getRandomValues(new Uint8Array(n));

// ------------------------------------------------------------- keys

// The key a passphrase makes, for wrapping the part's own.
async function jlFromWords(phrase, salt, iterations) {
  const words = await crypto.subtle.importKey("raw", new TextEncoder().encode(phrase.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
  return crypto.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt, iterations }, words, { name: "AES-GCM", length: 256 }, false, ["encrypt", "decrypt"]);
}
async function jlWrap(raw, phrase) {
  const salt = jlRandom(16), iv = jlRandom(12), by = await jlFromWords(phrase, salt, JL_ROUNDS);
  return { v: 1, iterations: JL_ROUNDS, salt: jlTo64(salt), iv: jlTo64(iv), key: jlTo64(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, by, raw)) };
}
// The part's key itself, or null for a wrong passphrase.
async function jlUnwrap(lock, phrase) {
  const by = await jlFromWords(phrase, jlFrom64(lock.salt), lock.iterations);
  try { return await crypto.subtle.decrypt({ name: "AES-GCM", iv: jlFrom64(lock.iv) }, by, jlFrom64(lock.key)); } catch { return null; }
}
const jlUse = (raw) => crypto.subtle.importKey("raw", raw, "AES-GCM", false, ["encrypt", "decrypt"]);

async function jlSeal(id, text) {
  const key = jl.keys.get(id);
  if (!key) throw new Error("locked");
  const iv = jlRandom(12);
  return `${JL_HEAD}\n${jlTo64(iv)}\n${jlTo64(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, key, new TextEncoder().encode(text)))}\n`;
}
async function jlUnseal(id, sealed) {
  const [head, iv, words] = sealed.trim().split(/\r?\n/);
  if (head !== JL_HEAD) throw new Error("not a locked entry");
  return new TextDecoder().decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: jlFrom64(iv) }, jl.keys.get(id), jlFrom64(words)));
}

// ------------------------------------------------------------- unlocking

async function jlUnlock(part, phrase) {
  const raw = await jlUnwrap(part.lock, phrase);
  if (!raw) return false;
  jl.keys.set(part.id, await jlUse(raw));
  jl.touched = Date.now();
  jrSide();
  jlRead(part);
  return true;
}
// Every entry's words, for how they start and for search; a few at a time.
async function jlRead(part) {
  const todo = part.entries.filter((e) => e.locked && jl.words.get(e.path)?.mtime !== e.mtime);
  if (!todo.length) return;
  const one = async () => {
    for (let e = todo.shift(); e; e = todo.shift()) {
      const { status, body } = await api(`/api/files/text?path=${encodeURIComponent(e.path)}`).catch(() => ({ status: 0 }));
      if (!jlOpen(part.id)) return;
      try { if (status === 200) { const text = await jlUnseal(part.id, body.text); if (jlOpen(part.id)) jl.words.set(e.path, { text, mtime: e.mtime }); } } catch { /* said when it's opened */ }
    }
  };
  await Promise.all([one(), one(), one(), one()]);
  if (jlOpen(part.id)) jrRows();
}
const jlKeep = (path, text, mtime) => jl.words.set(path, { text, mtime });
const jlBody = (text) => text.slice(jrFront(text).length);
function jlLine(e) {
  if (!jl.words.has(e.path)) return "Locked";
  return jlBody(jl.words.get(e.path).text).split("\n").map((l) => l.replace(/^[\s>#*+-]+(\[.\]\s*)?/, "").replace(/[*_`=~]{2,}|!?\[|\]\([^)]*\)|\]\]/g, "").trim()).find(Boolean)?.slice(0, 180) || "";
}
function jlSearch(q) {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean), hits = [];
  for (const e of jrAll()) {
    if (!jl.words.has(e.path)) continue;
    const text = jlBody(jl.words.get(e.path).text);
    if (words.every((w) => `${e.name}\n${text}`.toLowerCase().includes(w))) hits.push({ path: e.path, line: text.split("\n").find((l) => words.some((w) => l.toLowerCase().includes(w)))?.trim().slice(0, 180) || "" });
  }
  return hits;
}

// Everything locked again, and what was decrypted forgotten.
function jlLockAll() {
  if (!jl.keys.size) return;
  jl.keys.clear();
  jl.words.clear();
  if (jr.open?.locked) jr.open = null;
  if (jr.hits) jr.hits = jr.hits.filter((h) => !h.path.endsWith(".locked"));
  if (!jr.data?.folder) return;
  jrSide();
  jrRows();
  jrRead();
}
async function jlLockNow() { if (await jrSave()) jlLockAll(); }
function jlWatch(section) {
  for (const t of ["pointerdown", "keydown", "wheel"]) section.addEventListener(t, () => { jl.touched = Date.now(); }, { passive: true, capture: true });
  // What couldn't be saved yet keeps it unlocked, or it would be lost.
  setInterval(() => { if (jl.keys.size && Date.now() - jl.touched > JL_IDLE) jlLockNow(); }, 15000);
}
function jlMenu() {
  const part = jr.data.parts.find((p) => p.id === jr.part);
  return [...(jl.keys.size ? [{ label: "Lock now", run: jlLockNow }] : []), ...(part?.lock && jr.data.writable ? [{ label: "Change its passphrase…", run: () => jlChange(part) }] : [])];
}

// ------------------------------------------------------------- asking

const JL_HTTPS = "Locked parts need adlerOS on an https address: browsers have the cryptography only there.";
const jlBox = (label, attrs = {}) => el("input", { class: "field-input", type: "password", placeholder: label, "aria-label": label, autocomplete: "off", ...attrs });

// In the entry's place: its passphrase. then: once it's right.
function jlAsk(part, then) {
  if (!part.lock) return el("p", { class: "ml-note" }, "This part's lock file is missing or damaged. Put .journal-lock.json back in its folder from a backup, or its entries can't be opened.");
  if (!jlCan()) return el("p", { class: "ml-note" }, JL_HTTPS);
  const input = jlBox("Passphrase"), said = el("p", { class: "ml-problem", role: "alert" }), go = el("button", { type: "submit", class: "mu-button primary" }, "Unlock");
  const form = el("form", { class: "ml-form jl-ask" }, el("p", {}, `${part.name} is locked.`), input, said, go);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!input.value || go.disabled) return;
    go.disabled = true;
    const right = await jlUnlock(part, input.value);
    go.disabled = false;
    if (right) return then();
    said.textContent = "That's not the passphrase.";
    input.select();
  });
  requestAnimationFrame(() => input.focus());
  return form;
}
function jlUnlockDialog(part) {
  return new Promise((resolve) => {
    let done = false;
    const cancel = el("button", { type: "button", class: "mu-button secondary" }, "Cancel");
    const form = jlAsk(part, () => { done = true; closeModal(); resolve(true); });
    cancel.addEventListener("click", closeModal);
    openModal(el("div", { class: "dialog material jl-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Unlock" }, form, el("div", { class: "dialog-actions" }, cancel)), { onClose: () => { if (!done) resolve(false); } });
  });
}
function jlPhraseWrong(a, b) {
  if (a.length < JL_SHORTEST) return `At least ${JL_SHORTEST} characters, please. A few unrelated words are best.`;
  return a === b ? "" : "The two aren't the same.";
}
// A dialog whose fields go() checks: it returns what's wrong, or nothing.
function jlForm({ title, fields, button, go, note }) {
  return new Promise((resolve) => {
    let answer = null;
    const said = el("p", { class: "ml-problem", role: "alert" }), ok = el("button", { type: "submit", class: "mu-button primary" }, button), cancel = el("button", { type: "button", class: "mu-button secondary" }, "Cancel");
    cancel.addEventListener("click", closeModal);
    const form = el("form", {}, ...fields, ...(note ? [note] : []), said, el("div", { class: "dialog-actions" }, cancel, ok));
    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      if (ok.disabled) return;
      ok.disabled = true;
      try {
        const got = await go();
        if (typeof got === "string") { said.textContent = got; return; }
        answer = got;
        closeModal();
      } catch { said.textContent = "That didn't work. Nothing was changed."; } finally { ok.disabled = false; }
    });
    openModal(el("div", { class: "dialog material jl-dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", {}, title), form), { onClose: () => resolve(answer) });
    fields[0].focus();
  });
}
// { name }, and for a locked one its lock and key; null if you didn't.
function jlPartDialog() {
  const name = el("input", { class: "field-input", type: "text", placeholder: "Its name", "aria-label": "Its name", autocomplete: "off", spellcheck: "false" });
  const tick = el("input", { type: "checkbox" }), one = jlBox("Passphrase", { autocomplete: "new-password" }), two = jlBox("Passphrase again", { autocomplete: "new-password" });
  const more = el("div", { class: "jl-more", hidden: "" }, one, two, el("p", {}, "Entries are encrypted in this browser. If you forget the passphrase, nobody can get them back, adlerOS included."));
  if (!jlCan()) tick.disabled = true;
  tick.addEventListener("change", () => { more.hidden = !tick.checked; if (tick.checked) one.focus(); });
  return jlForm({ title: "A new part of your journal", button: "Create", fields: [name, el("label", { class: "jl-tick" }, tick, jlCan() ? "Lock it with a passphrase" : JL_HTTPS), more], go: async () => {
    if (!name.value.trim()) return "It needs a name.";
    if (!tick.checked) return { name: name.value.trim() };
    const wrong = jlPhraseWrong(one.value, two.value);
    if (wrong) return wrong;
    const raw = jlRandom(32);
    return { name: name.value.trim(), lock: await jlWrap(raw, one.value), key: await jlUse(raw) };
  } });
}
async function jlChange(part) {
  if (!jlCan()) return toast(JL_HTTPS);
  const old = jlBox("Passphrase now"), one = jlBox("New passphrase", { autocomplete: "new-password" }), two = jlBox("New passphrase again", { autocomplete: "new-password" });
  const done = await jlForm({ title: `${part.name}'s passphrase`, button: "Change", fields: [old, one, two], go: async () => {
    const wrong = jlPhraseWrong(one.value, two.value);
    if (wrong) return wrong;
    const raw = await jlUnwrap(part.lock, old.value);
    if (!raw) return "That's not the passphrase it has now.";
    const { status, body } = await jrPost("lock", { name: part.id, lock: await jlWrap(raw, one.value), was: part.lock.key });
    return status === 200 ? { ok: true } : `${body?.error || "adlerOS can't be reached"}.`;
  } });
  if (!done) return;
  toast("The passphrase is changed.");
  jrLoad();
}
