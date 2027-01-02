// Tasks made from things in your other apps (an issue, or a book, film,
// podcast or article for later), tasks for a place, and the day you shop. One
// can tick itself off, or remind you once you're at its place, when you turn
// that on for it. The list of all of those is at the end of Automations.
// What makes a task is always your click in the dialog, where the name can be
// changed first: an issue's or an article's title is somebody else's words.
// Uses el, api, toast, openModal, closeModal, winLoad, winSave, showLock,
// lkSend, lkTask, lkEnd, lkMade, LK_KINDS, calNew (calendar.js), tkGoTo, tdYmd,
// auSwitch, acPlain (automations).
"use strict";

const TW_MAKE = { issue: "Make it a task…", book: "Read it later…", film: "Watch it later…", series: "Watch it later…", episode: "Hear it later…", audiobook: "Hear it later…", article: "Read it later…" };
const TW_SELF = { issue: "Tick it off once the issue is closed", book: "Tick it off once I've finished the book", film: "Tick it off once I've watched it", series: "Tick it off once I've watched all of it", episode: "Tick it off once I've heard it", audiobook: "Tick it off once I've heard it", article: "Tick it off once it's marked as read" };
const TW_WORD = { issue: "", book: "Read: ", film: "Watch: ", series: "Watch: ", episode: "Listen: ", audiobook: "Listen: ", article: "Read: " };
const TW_STATES = { done: "Done", failed: "Didn't work", unclear: "Not known", away: "Away now", doing: "At it" };

async function twAsk(path, body) {
  const { status, body: got } = await api(`/api/time/${path}`, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(got?.error || "adlerOS's server didn't answer.");
  return got;
}
async function twChange(what) {
  const { status, body } = await api("/api/tasks/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(body?.error || "Tasks didn't answer.");
  return body;
}
const twButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };

// For a thing's menu (connect.js's lkItems): a task of it, and a time for what's watched.
const twItems = (of) => (!of || typeof of === "function" ? [] : [TW_MAKE[of.kind] && { label: TW_MAKE[of.kind], run: () => twLater(of) }, ["film", "series", "recording"].includes(of.kind) && { label: "Plan a time for it…", run: () => twPlan(of) }].filter(Boolean));
function twLater(of) {
  return twTask({ heading: of.kind === "issue" ? "A task for this issue" : "For later", title: `${TW_WORD[of.kind]}${of.title}`, of, self: TW_SELF[of.kind], watch: { kind: of.kind === "issue" ? "issue" : "finish", of: lkEnd(of) },
    note: of.kind === "article" ? "If it's marked as read already, it goes back to unread." : "" });
}

// An evening with a film, in the calendar: the editor opens, filled in, and nothing is there until you save it.
async function twPlan(of) {
  if (!cal.status?.ok) await calCheck();
  const start = new Date(), long = of.seconds || 7200;
  start.setHours(20, 0, 0, 0);
  if (start < new Date()) start.setDate(start.getDate() + 1);
  calNew({ start, end: new Date(+start + Math.ceil(long / 900) * 900000), fill: { title: of.title }, made: (uid, title) => lkSend({ do: "add", a: { kind: "event", key: uid, title, at: {} }, b: lkEnd(of) }) });
}

// ------------------------------------------------------- the one dialog

// of: what it's linked to. self: the words of the box that turns watch on,
// which isn't ticked until you do. then: told the task.
async function twTask({ heading, title: name, description = "", due: day = "", of = null, self = "", watch = null, note = "", places = null, then = null }) {
  let projects;
  try { projects = (await lkGet("/api/tasks/projects")).projects.filter((x) => !x.archived); } catch (e) { return toast(e.message); }
  if (!projects.length) return toast("Make a project in Tasks first.");
  const kept = winLoad("adleros.mailTaskProject", "");
  const title = el("input", { class: "field-input wide-input", type: "text", maxlength: "250", value: (name || "").slice(0, 250), "aria-label": "What to do", dir: "auto" });
  const due = el("input", { class: "field-input", type: "date", value: day, "aria-label": "Due" });
  const project = el("select", { class: "field-input", "aria-label": "Project" }, ...projects.map((x) => el("option", { value: x.id }, x.title)));
  if (projects.some((x) => x.id === kept)) project.value = kept;
  const tick = el("input", { type: "checkbox" }), error = el("p", { class: "error", role: "alert" });
  const add = el("button", { type: "submit", class: "button-primary wide" }, "Add task");
  const form = el("form", {}, title, el("label", { class: "pl-length" }, "Due", due), el("label", { class: "pl-length" }, "In", project),
    self ? el("label", { class: "tw-self" }, tick, el("span", {}, self)) : "", note ? el("p", { class: "ml-found" }, note) : "", error, el("div", { class: "dialog-actions" }, twButton("Cancel", closeModal, "button-secondary"), add));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (add.disabled) return;
    if (!title.value.trim()) return title.focus();
    add.disabled = true;
    winSave("adleros.mailTaskProject", project.value);
    let task, watching = null, wrong = "";
    try { task = (await twChange({ action: "task-create", project: project.value, task: { title: title.value.trim(), description, ...(due.value ? { due: new Date(`${due.value}T23:59`).toISOString() } : {}) } })).task; } catch (x) { add.disabled = false; error.textContent = x.message; return; }
    if (of) await lkSend({ do: "add", a: lkTask(task), b: lkEnd(of) });
    if (tick.checked && watch) try { watching = await twAsk("task", { ...watch, task: String(task.id) }); } catch (x) { wrong = x.message; }
    closeModal();
    then?.(task);
    toast([`Added to ${projects.find((x) => x.id === project.value)?.title || "Tasks"}.`, wrong && `${wrong} So it's a task like any other.`, watching?.here && "You're there now, so you're reminded the next time."].filter(Boolean).join(" "), { label: "Undo", run: async () => {
      try {
        if (watching) await twAsk("later", { id: watching.id, remove: true });
        await twChange({ action: "task-delete", id: task.id });
        then?.(null);
      } catch (x) { toast(x.message); }
    } });
  });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": heading }, el("h2", {}, heading), form));
  title.select();
}

// The shopping list on the day you shop: what's left to buy now goes into the
// task's notes. The list itself stays where it is.
function twShop(list) {
  const left = list.items.filter((i) => !i.done), day = new Date();
  day.setDate(day.getDate() + 1);
  twTask({ heading: "A task for the day you shop", title: `Shopping: ${list.name}`, description: left.slice(0, 200).map((i) => `- ${i.text}`).join("\n"), due: tdYmd(day), note: `${left.length} ${left.length === 1 ? "thing" : "things"} as of now in its notes. What you add to the list later isn't.` });
}

// ------------------------------------------------------- at a place

// For a task that's there: which place.
async function twAtPlace(task, then = null) {
  let places;
  try { places = (await lkGet(`/api/places?${new URLSearchParams({ tz: lkZone() })}`)).places.filter((p) => !p.hidden && p.name); } catch (e) { return toast(e.message); }
  if (!places.length) return toast("Name a place in Places first.");
  const which = el("select", { class: "field-input wide-input", "aria-label": "Which place" }, ...places.map((p) => el("option", { value: String(p.id) }, p.says))), error = el("p", { class: "error", role: "alert" }), go = el("button", { type: "submit", class: "button-primary" }, "Remind me");
  const form = el("form", {}, which, el("p", { class: "ml-found" }, TW_HOW), error, el("div", { class: "dialog-actions" }, twButton("Cancel", closeModal, "button-secondary"), go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    go.disabled = true;
    try {
      const got = await twAsk("task", { kind: "place", task: String(task.id), place: Number(which.value) });
      closeModal();
      toast(got.here ? "You're there now, so you're reminded the next time." : "You're reminded once, when you're there.", { label: "Undo", run: () => twAsk("later", { id: got.id, remove: true }).then(() => then?.(), (x) => toast(x.message)) });
      then?.();
    } catch (x) { go.disabled = false; error.textContent = x.message; }
  });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Remind me at a place" }, el("h2", { dir: "auto" }, `“${task.title}” at`), form));
}
const TW_HOW = "Once, when one of your own devices on the live map has been there for two minutes. Where you are isn't written down, and the reminder doesn't name the place.";

// What's turned on for a task, on its page. Empty for most of them.
function twOn(task) {
  const box = el("div", { class: "tw-on" });
  const draw = async () => {
    const got = await twAsk(`task?${new URLSearchParams({ id: String(task.id) })}`).catch(() => null);
    box.replaceChildren(...(got?.items || []).map((w) => twLine(w, draw)));
  };
  draw();
  return box;
}

// ------------------------------------------------------- all of them, in Automations

// One line: what it waits for, its switch, what it did, and a way to take it out.
function twLine(w, again) {
  const change = async (what) => { try { const got = await twAsk("later", { id: w.id, ...what }); if (got.said) toast(got.said); } catch (e) { toast(e.message); } again(); };
  const over = ["done", "failed", "unclear"].includes(w.state);
  const x = el("button", { type: "button", class: "lk-x", title: "Take it out", "aria-label": `Take out: ${w.words}` }, svg(["M18 6 6 18", "M6 6l12 12"]));
  x.addEventListener("click", () => change({ remove: true }));
  return el("div", { class: `tw-line${w.on && !over ? "" : " off"}` }, over ? el("i", { class: "tw-over", "aria-hidden": "true" }, w.state === "done" ? "✓" : "!") : auSwitch(w.on, w.words, (on) => change({ on })),
    el("span", { class: "tw-words" }, el("b", { dir: "auto" }, ...acPlain(w.words)), el("small", { dir: "auto" }, ...acPlain([TW_STATES[w.state], w.said, w.problem].filter(Boolean).join(". ").replaceAll("..", ".")))),
    w.state === "away" ? twButton("Put back now", () => change({ back: true })) : "", w.state === "away" ? "" : x);
}
function twList() {
  const box = el("section", { class: "td-part tw-list", hidden: "" });
  const draw = async () => {
    const got = await twAsk("later").catch(() => null);
    if (!got?.items.length) { box.hidden = true; return; }
    box.hidden = false;
    box.replaceChildren(el("h2", { class: "lb-title" }, "Turned on for one thing"), el("p", { class: "td-none" }, got.all ? "Each of these you turned on in its own app, and it happens once. The switch for all automations turns these off too." : "All automations are off, so none of these happens."), ...got.items.map((w) => twLine(w, draw)));
  };
  draw();
  return box;
}
