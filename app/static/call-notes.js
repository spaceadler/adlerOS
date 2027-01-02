// Phone: a note to a call you made, and calling somebody back as a task. A
// note is shown on the call, on its number's page, and on the page of whoever
// has that number. It stays when Recents is cleared.
// Uses keep.js, dialer.js (phTail, phWhen, phRender), mkTask (mail-make.js),
// lkPerson, menuOn, openModal, closeModal, el, toast.
"use strict";

const cn = { notes: null, asked: false };
const cnKey = (at, number) => `${Math.floor(at / 1000)}|${number}`;
const cnOf = (r) => cn.notes?.get(cnKey(r.at, r.number)) || "";
const cnWhen = (at) => new Date(at).toLocaleString([], { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });

// Asked for once Phone shows a call, then it's drawn again with them.
async function cnLoad() {
  if (cn.asked) return;
  cn.asked = true;
  try { cn.notes = new Map((await keepGet("calls")).notes.map((n) => [cnKey(n.at, n.number), n.text])); } catch { cn.asked = false; return; }
  if (cn.notes.size && $("ph-main")) phRender();
}

async function cnWrite(r, text, then) {
  let got;
  try { got = await keepPost("calls", { at: r.at, number: r.number, text }); } catch (e) { toast(e.message); return false; }
  cn.notes ||= new Map();
  if (text.trim()) cn.notes.set(cnKey(r.at, r.number), text.trim()); else cn.notes.delete(cnKey(r.at, r.number));
  if (!text.trim() && got.was) toast("The note is gone.", { label: "Undo", run: () => cnWrite(r, got.was, then) });
  then();
  return true;
}

function cnEdit(r, name, then = phRender) {
  const box = el("textarea", { class: "field-input wide-input", rows: "5", maxlength: "5000", dir: "auto", "aria-label": "Note" }), was = r.text ?? cnOf(r);
  box.value = was;
  const save = el("button", { type: "button", class: "button-primary wide" }, "Save"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  save.addEventListener("click", async () => { if (save.disabled) return; save.disabled = true; if (await cnWrite(r, box.value, then)) closeModal(); save.disabled = false; });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "A note to this call" }, el("h2", { dir: "auto" }, `The call with ${name || r.number}`), el("p", {}, cnWhen(r.at)), box,
    el("div", { class: "dialog-actions" }, cancel, save)));
  box.focus();
}

// A task to call somebody, filled in to look over. other: the call or the person it's linked to.
const cnBack = (name, number, other) => mkTask({ heading: "A task to call back", title: `Call ${name || number} back`, due: tdYmd(new Date()), description: number ? `Number: ${number}` : "", other });
const cnCall = (r, name) => ({ kind: "call", key: cnKey(r.at, r.number), title: `Call with ${name || r.number}`, at: {} });

// A call's menu.
function cnItems(r, name) {
  const has = cnOf(r);
  return [{ label: has ? "Change the note…" : "Add a note…", run: () => cnEdit(r, name) }, has && { label: "Remove the note", run: () => cnWrite(r, "", phRender) },
    { label: "Call back, as a task…", run: () => cnBack(name, r.number, cnCall(r, name)) }].filter(Boolean);
}

function cnLine(note, name, then) {
  const words = el("p", { class: "keep-note", dir: "auto" }, note.text), b = el("button", { type: "button", class: "chip-button" }, "Change…");
  b.addEventListener("click", () => cnEdit(note, name, then));
  return menuOn(el("div", { class: "ct-note" }, el("div", { class: "ct-note-top" }, el("span", { class: "vd-dim" }, `${cnWhen(note.at)}, ${note.number}`), b), words),
    () => [{ label: "Change the note…", run: () => cnEdit(note, name, then) }, { label: "Copy", run: () => copyText(note.text) }, { label: "Remove the note", destructive: true, run: () => cnWrite(note, "", then) }]);
}

// Under a person's or a number's calls in Phone, with the ones whose call was cleared.
function cnHistory(numbers, name) {
  cnLoad();
  const tails = new Set(numbers.map(phTail).filter(Boolean));
  const some = [...(cn.notes || [])].map(([key, text]) => ({ at: Number(key.split("|")[0]) * 1000, number: key.slice(key.indexOf("|") + 1), text })).filter((n) => tails.has(phTail(n.number))).sort((a, b) => b.at - a.at);
  return some.length ? [el("h3", { class: "ph-history-title" }, "Notes to calls"), ...some.map((n) => cnLine(n, name, phRender))] : [];
}

// On their page in Contacts.
async function callNotesOf(box, p) {
  let got;
  try { got = await keepGet("calls", { id: String(p.id) }); } catch { return; }
  const again = () => callNotesOf(box, p);
  box.replaceChildren(...(got.notes.length ? [el("section", { class: "ct-section" }, el("h2", {}, "Notes to calls"), ...got.notes.map((n) => cnLine(n, p.name, again)))] : []));
}
