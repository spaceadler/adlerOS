// Getting ready for an event: its notes, files and tasks, and the voice memo
// from last time, on one page. Found by the words of its name (features/
// ready.py) and by what you've linked to it, which stays linked every week.
// Uses $, el, svg, api, openModal, closeModal, links.js, calGoTo, tkGoTo,
// openVoiceMemos, vmOpen, vm, tdTime, tdYmd.
"use strict";

const rdDay = (at) => new Date(at * 1000).toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" });

function rdButton(ev) {
  const b = el("button", { type: "button", class: "chip-button rd-button" }, "Get ready");
  b.addEventListener("click", () => rdOpen(ev));
  return b;
}

// ev: an event, as the calendar or Overview has it.
async function rdOpen(ev) {
  const start = new Date(ev.start), found = el("div", { class: "rd-found" }, el("p", { class: "lk-none" }, "Looking…"));
  const done = el("button", { type: "button", class: "button-secondary" }, "Close");
  done.addEventListener("click", closeModal);
  const uid = lkEvent(ev).key;
  openModal(el("div", { class: "dialog material lk-dialog rd", role: "dialog", "aria-modal": "true", "aria-label": "Get ready" }, el("h2", { dir: "auto" }, ev.title || "(No title)"),
    el("p", {}, [`${start.toLocaleDateString([], { weekday: "long" })}, ${tdTime(start)}`, ev.location].filter(Boolean).join(" · ")),
    el("div", { class: "rd-all" }, found, ...(uid ? [lkSection(lkEvent(ev))] : [])), el("div", { class: "dialog-actions" }, done)));
  let got;
  try { got = await lkGet(`/api/calendar/ready?${new URLSearchParams({ title: ev.title || "", uid, start: ev.start, tz: lkZone() })}`); } catch (e) { return found.replaceChildren(el("p", { class: "lk-none" }, e.message)); }
  const open = (run) => () => { closeModal(); run(); };
  const part = (title, rows) => (rows.length ? [el("section", {}, el("h3", { class: "lk-title" }, title), ...rows)] : []);
  const parts = [
    ...part("Last time", got.memo ? [lkRow({ ...lkFile(got.memo.path, "audio"), title: lkName(got.memo.path).replace(/\.\w+$/, "") }, { side: rdDay(got.memo.at), run: open(() => rdMemo(got.memo.path)) })] : []),
    ...part("Still to do", got.tasks.map((t) => lkRow(lkTask(t), { side: t.due ? `Due ${rdDay(new Date(t.due) / 1000)}` : "", run: open(() => tkGoTo(t)) }))),
    ...part("Notes", got.notes.map((n) => lkRow(lkNote(n.path), { side: rdDay(n.at), run: open(() => lkOpen(lkNote(n.path))) }))),
    ...part("Files", got.files.map((f) => lkRow(lkFile(f.path, f.kind), { side: rdDay(f.at), run: open(() => lkOpen(lkFile(f.path, f.kind))) })))];
  found.replaceChildren(...(parts.length ? parts : [el("p", { class: "lk-none" }, `Nothing of yours is called ${got.words.length ? `“${got.words.join(" ")}”` : "that"} yet. Link something below, and it's here every time.`)]));
}

async function rdMemo(path) {
  openVoiceMemos();
  await vmLoad();
  const memo = vm.list?.find((m) => m.name === lkName(path));
  if (memo) vmOpen(memo);
}
