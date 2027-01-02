// More on a person's page in Contacts: the papers, notes and journal entries
// that name them, where you usually meet, what you wrote about calls, and a
// task for a gift two weeks before their birthday, if you switch it on. Each
// part asks for its own when you scroll to it, and isn't there when it has
// nothing.
// Uses keep.js, links.js (lkRow, lkOpen, lkNote, lkDocument), tdLine,
// openPlaces, openModal, closeModal, el, api, toast, callNotesOf (call-notes.js).
"use strict";

const ppTitle = (words) => el("h2", {}, words);
const ppKey = (p) => String(p.id);

function personMore(p) {
  return el("div", { class: "keep-person" }, keepSeen((box) => ppGift(box, p)), keepSeen((box) => callNotesOf(box, p)), keepSeen((box) => ppNamed(box, p)), keepSeen((box) => ppMeet(box, p)));
}

// ------------------------------------------------------------- what names them

const PP_KINDS = [
  ["papers", "Papers", "Documents", (x) => [lkDocument(x), x.day ? new Date(`${x.day}T12:00`).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" }) : ""]],
  ["notes", "Notes", "Notes", (x) => [{ ...lkNote(x.path), title: x.title }, x.line]],
  ["entries", "Journal", "The journal", (x) => [{ kind: "entry", key: x.path, title: x.title, at: {} }, x.line]],
];

function ppNamed(box, p) {
  const parts = PP_KINDS.map(() => el("div", {})), section = el("section", { class: "ct-section", hidden: "" }, ppTitle("Where they're named"), ...parts), say = el("p", { class: "vd-dim" });
  section.append(say);
  box.append(section);
  const words = new Set();
  const one = async ([which, title, app, thing], part) => {
    let got;
    try { got = await keepGet(`person/${which}`, { id: ppKey(p) }); } catch (e) {
      if (/isn't connected|isn't there|no such contact/.test(e.message)) return;
      part.replaceChildren(el("h3", { class: "lk-title" }, title), keepAway(e.message, () => one([which, title, app, thing], part)));
      section.hidden = false;
      return;
    }
    part.replaceChildren();
    if (!got.items.length) return;
    got.words.forEach((w) => words.add(w));
    say.textContent = `Looked for ${[...words].map((w) => `“${w}”`).join(" and ")}. Who has only a first name there could be somebody else.`;
    const rows = got.items.map((x) => { const [t, side] = thing(x); return lkRow(t, { side: x.whole === false ? `${side} (first name only)` : side, run: () => lkOpen(t) }); });
    const left = [got.total > got.items.length && `${(got.total - got.items.length).toLocaleString()} more`, !got.all && "not all of them were looked through in time"].filter(Boolean).join(", ");
    part.append(el("h3", { class: "lk-title" }, title), ...rows, left ? el("p", { class: "vd-dim" }, `And ${left}.`) : "");
    section.hidden = false;
  };
  PP_KINDS.forEach((k, i) => one(k, parts[i]));
}

// ------------------------------------------------------------- where you meet

async function ppMeet(box, p) {
  let got;
  try { got = await keepGet("person/meet", { id: ppKey(p) }); } catch { return; } // no Places: nothing to say it from
  if (!got.places.length) return;
  box.replaceChildren(el("section", { class: "ct-section" }, ppTitle("Where you usually meet"),
    ...got.places.map((x) => tdLine({ title: x.name, sub: x.name.includes(x.town) ? "" : x.town, side: `${x.days} days`, run: () => openPlaces({ place: x.id }) })),
    el("p", { class: "vd-dim" }, `Where you were during events with them and where photos of them were taken, in the last ${got.years} years, on two days or more.${got.away.length ? ` ${got.away.join(" and ")} didn't answer.` : ""}`)));
}

// ------------------------------------------------------------- a gift

async function ppGift(box, p) {
  let got;
  try { got = await keepGet("gift", { id: ppKey(p) }); } catch { return; }
  if (!got.birthday) return box.replaceChildren();
  const tick = el("input", { type: "checkbox" }), again = () => ppGift(box, p);
  tick.checked = got.on;
  const say = el("p", { class: "vd-dim" }, ppGiftSays(got)), row = el("label", { class: "keep-tick" }, tick, el("span", {}, "A task for a gift, two weeks before"));
  const set = async (on, project) => {
    tick.disabled = true;
    try { await keepPost("gift", { id: ppKey(p), on, project }); } catch (e) { toast(e.message); }
    again();
  };
  tick.addEventListener("change", async () => {
    if (!tick.checked) { await set(false); return toast("No gift task for them any more.", { label: "Undo", run: () => set(true, got.projectId) }); }
    tick.checked = false; // until you said where
    const project = await ppProject(got);
    if (project) set(true, project);
  });
  const open = got.made?.sure ? el("button", { type: "button", class: "chip-button" }, "Open the task") : "";
  if (open) open.addEventListener("click", () => lkOpen({ kind: "task", key: got.made.task, title: got.title, at: { project: got.made.project } }));
  box.replaceChildren(el("section", { class: "ct-section" }, ppTitle("Birthday"), row, say, open));
  if (got.on && !got.made) {
    const { status, body } = await api("/api/tasks/projects").catch(() => ({ status: 0 }));
    if (status === 200 && !body.projects.some((x) => x.id === got.projectId && !x.archived)) say.textContent = `The project ${got.project} isn't there any more, so nothing will be made. Switch it off and on again to pick another.`;
  }
}

function ppGiftSays(got) {
  const born = `Their birthday is on ${keepDay(got.birthday)}.`;
  if (got.made) return `${born} ${got.made.sure ? "The task for it was made, so there won't be another before the next one." : "Tasks was asked for it and didn't say whether it was made, so look there. It isn't asked twice."}`;
  if (!got.on) return born;
  if (!got.makes) return `${born} The next task comes two weeks before the next one.`;
  const today = got.makes <= tdYmd(new Date());
  return `${born} ${today ? "In a moment" : `On ${keepDay(got.makes)}`} the task “${got.title}” goes into ${got.project}, due on ${keepDay(got.due)}.`;
}

// Which project, with what will happen said before.
async function ppProject(got) {
  const p = await api("/api/tasks/projects").catch(() => ({ status: 0 }));
  if (p.status !== 200) { toast(p.body?.error || "Tasks didn't answer."); return null; }
  const projects = p.body.projects.filter((x) => !x.archived);
  if (!projects.length) { toast("Make a project in Tasks first."); return null; }
  return new Promise((resolve) => {
    let done = false;
    const pick = el("select", { class: "field-input", "aria-label": "Project" }, ...projects.map((x) => el("option", { value: x.id }, x.title)));
    const ok = el("button", { type: "button", class: "button-primary wide" }, "Switch on"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
    const finish = (v) => { done = true; closeModal(); resolve(v); };
    ok.addEventListener("click", () => finish(pick.value));
    cancel.addEventListener("click", () => finish(null));
    const when = !got.makes ? "Two weeks before their next birthday" : got.makes <= tdYmd(new Date()) ? "In a moment, as it's less than two weeks away," : `On ${keepDay(got.makes)}`;
    openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "A task for a gift" }, el("h2", {}, "A task for a gift"),
      el("p", { dir: "auto" }, `${when} the task “${got.title}” is added to this project, and again before every birthday, until you switch it off. One you delete doesn't come back.`),
      el("label", { class: "pl-length" }, "In", pick), el("div", { class: "dialog-actions" }, cancel, ok)), { onClose: () => { if (!done) resolve(null); } });
  });
}
