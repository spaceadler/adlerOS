// What a mail can become: a task, an event in your calendar, a file in
// Documents. Its words come along as notes, and a date it names (or its
// invitation) is filled in, for you to check before it's made. The new one is
// linked to the mail, so each opens the other.
// Uses mail.js (mlApi, mlQuery), links.js, calNew, calCheck, calBuild,
// openModal, closeModal, el, api, toast.
"use strict";

const mlRef = (m, at = m) => ({ account: at.account, folder: at.folder, validity: at.validity, uid: m.uid, subject: m.subject || m.body?.subject });
const mlWhenAbout = (ref) => mlApi(`about?${mlQuery({ account: ref.account, folder: ref.folder, validity: ref.validity, uid: ref.uid, tz: lkZone() })}`);

// The mail's own ID first: linked once the other end is there.
async function mlLinkTo(ref, other) {
  const me = await lkMail(ref);
  if (me) await lkSend({ do: "add", a: me, b: other });
}

async function mlMakeEvent(ref) {
  let about;
  try { about = await mlWhenAbout(ref); } catch (e) { return toast(e.message); }
  calBuild();
  if (!cal.status?.ok) await calCheck();
  if (!calCanEdit()) return toast("Connect your calendar first: open Calendar, it says how.");
  const w = about.when, day = (s) => calFromYmd(s);
  const fill = { title: w?.title || about.subject, location: w?.location || "", notes: w?.from === "invitation" && w.notes ? w.notes : [about.from && `From ${about.from}`, about.text].filter(Boolean).join("\n\n") };
  const made = (uid, title) => { if (uid) mlLinkTo(ref, { kind: "event", key: uid, title: title || about.subject || "(No title)", at: {} }); toast("It's in your calendar."); };
  if (!w) calNew({ fill, made });
  else if (w.allDay) calNew({ allDay: true, day: day(w.start), end: day(w.end), fill, made });
  else calNew({ start: new Date(w.start), end: new Date(w.end), fill, made });
}

async function mlMakeTask(ref) {
  let about;
  try { about = await mlWhenAbout(ref); } catch (e) { return toast(e.message); }
  const when = about.when && tdYmd(new Date(about.when.allDay ? `${about.when.start}T00:00` : about.when.start));
  mkTask({ heading: "New task from this mail", title: about.subject, due: when, words: about.when?.words ? `The mail says: “${about.when.words}”` : "", description: [about.from && `From ${about.from}`, about.text.slice(0, 2000)].filter(Boolean).join("\n\n"), made: (task) => mlLinkTo(ref, lkTask(task)) });
}

// A task about something, filled in for you to check. other: what it's
// linked to once it's made; made: told the task.
async function mkTask({ heading, title: name, due: day = "", words = "", description = "", other = null, made = null }) {
  const p = await api("/api/tasks/projects").catch(() => ({ status: 0 }));
  if (p.status !== 200) return toast(p.body?.error || "Tasks didn't answer.");
  const projects = p.body.projects.filter((x) => !x.archived);
  if (!projects.length) return toast("Make a project in Tasks first.");
  const kept = winLoad("adleros.mailTaskProject", "");
  const title = el("input", { class: "field-input wide-input", type: "text", maxlength: "250", value: (name || "").slice(0, 250), "aria-label": "What to do" });
  const due = el("input", { class: "field-input", type: "date", value: day || "", "aria-label": "Due" });
  const notes = el("textarea", { class: "field-input wide-input keep-words", rows: "4", maxlength: "20000", dir: "auto", "aria-label": "Notes" }); // all that's saved is seen first
  notes.value = description;
  const project = el("select", { class: "field-input", "aria-label": "Project" }, ...projects.map((x) => el("option", { value: x.id }, x.title)));
  if (projects.some((x) => x.id === kept)) project.value = kept;
  const add = el("button", { type: "submit", class: "button-primary wide" }, "Add task"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  const form = el("form", {}, title, el("label", { class: "pl-length" }, "Due", due), el("label", { class: "pl-length" }, "In", project),
    words ? el("p", { class: "ml-found" }, words) : "", description ? notes : "", el("div", { class: "dialog-actions" }, cancel, add));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (add.disabled) return; // sent already
    if (!title.value.trim()) return title.focus();
    add.disabled = true;
    winSave("adleros.mailTaskProject", project.value);
    const { status, body } = await api("/api/tasks/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "task-create", project: project.value,
      task: { title: title.value.trim(), description: notes.value, ...(due.value ? { due: new Date(`${due.value}T23:59`).toISOString() } : {}) } }) }).catch(() => ({ status: 0 }));
    add.disabled = false;
    if (status !== 200) return toast(body?.error || "Tasks didn't answer.");
    closeModal();
    toast(`Added to ${projects.find((x) => x.id === project.value).title}.`);
    if (other) lkSend({ do: "add", a: other, b: lkTask(body.task) });
    made?.(body.task);
  });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "New task" }, el("h2", {}, heading), form));
  title.select();
}

async function mlToDocuments(ref, f, button) {
  if (button) button.disabled = true;
  try {
    const got = await mlPost("to-documents", { account: ref.account, folder: ref.folder, validity: ref.validity, uid: ref.uid, n: String(f.n) });
    await keepPaper(await lkMail(ref), got, "its mail");
  } catch (e) { toast(e.message); }
  if (button) button.disabled = false;
}

const mlMakeItems = (ref) => [{ label: "Make a task…", run: () => mlMakeTask(ref) }, { label: "Make an event…", run: () => mlMakeEvent(ref) }];

// A file of the open mail: a right click (or its button) puts it in Documents.
function mlFileMenu(o, f) {
  return [{ label: "Download", run: () => mlFileLink(o, f).click() }, { label: "Save to Documents", run: () => mlToDocuments(mlRef(o.row, o), f) }];
}
const mlFileLink = (o, f) => el("a", { href: `/api/mail/file?${mlAbout({ ...mlRef(o.row, o) })}&n=${f.n}`, download: f.name });
