// The rest of what Monica knows about someone, on their page in Contacts:
// the people around them, what you did together, calls and conversations,
// reminders, tasks, gifts, debts, events in their life, how you met, pets,
// addresses, tags, photos and papers. A part shows once there's something in
// it; Add (at the top of the page) puts in the first. A line opens to change
// it, and has a menu (a right click, or a long press).
// Uses $, el, svg, api, toast, openModal, closeModal, confirmDialog, menuOn,
// openMenu, lkItem, lkPerson, ctGet, ctPost, ctShow, tdYmd.
"use strict";

const CM_KINDS = {
  calls: "Call", activities: "Something you did", conversations: "Conversation", reminders: "Reminder", tasks: "Task", gifts: "Gift", debts: "Debt",
  relationships: "Someone around them", events: "Event in their life", pets: "Pet", addresses: "Address", fields: "Another way to reach them",
  tags: "Tag", met: "How you met", food: "Food they like or can't have", work: "Work",
};
const CM_EVERY = { one_time: ["Once"], week: ["Every week", "weeks"], month: ["Every month", "months"], year: ["Every year", "years"] };
const CM_GIFT = { idea: "Idea", offered: "Given", received: "Received" };
const CM_SHOWN = 6; // of what was between you, before Show all

// at: whose page it is: { ref: their id here, card: from the address book, page: its nodes, more: what came }.
let cmAt = null;
let cmLists = null; // what the forms offer (kinds of relationship…), asked for once

const cmDay = (day) => (day ? new Date(`${day}T00:00`).toLocaleDateString([], { day: "numeric", month: "short", year: "numeric" }) : "");
const cmFirst = () => cmAt.name.split(" ")[0];
const cmEvery = (r) => (r.every !== "one_time" && r.number > 1 ? `Every ${r.number} ${CM_EVERY[r.every][1]}` : CM_EVERY[r.every]?.[0] || "");
const cmSize = (n) => (n > 1e6 ? `${(n / 1e6).toFixed(1)} MB` : `${Math.max(1, Math.round(n / 1000))} KB`);

// ---------------------------------------------------------- on their page

// The parts, empty and hidden until cmLoad fills them.
function cmParts(p, { card, known }) {
  const part = (title) => el("section", { class: "ct-section", hidden: "" }, el("h2", {}, title), el("div"));
  cmAt = { ref: p.id, card, known, name: p.name, p, more: null, all: false,
    about: el("div"), reach: el("div"), family: part("The people around them"), ahead: part("To remember"), past: part("Talked and met"), life: part("In their life"), gifts: part("Gifts and debts"), files: part("Photos and papers"),
    say: el("p", { class: "vd-dim ct-more" }) };
  return cmAt;
}

function cmAddButton() {
  const at = cmAt, add = el("button", { type: "button", class: "mu-button secondary", "aria-haspopup": "menu" }, svg(CT_ICONS.plus), "Add");
  add.addEventListener("click", () => { const r = add.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, cmAddMenu(at)); });
  return add;
}

function cmAddMenu(at) {
  const form = (kind, label) => ({ label: `${label || CM_KINDS[kind]}…`, run: () => cmEdit(kind) }), more = at.more;
  return [
    { label: "Talked and met", items: [form("activities"), form("calls"), form("conversations")] },
    { label: "To remember", items: [form("reminders"), form("tasks")] },
    { label: "Gifts and debts", items: [form("gifts"), form("debts")] },
    { label: "About them", items: [form("relationships"), form("events"), !more?.met && form("met"), !more?.food && form("food"), !at.card && !more?.job && !more?.company && form("work"), form("pets"), form("tags"), form("addresses"), form("fields")].filter(Boolean) },
    { label: "Photo…", run: () => cmPick("photos") }, { label: "Paper or file…", run: () => cmPick("documents") },
  ];
}

async function cmLoad(at = cmAt) {
  if (!at.known) return; // not in Monica yet
  try {
    at.more = await ctGet(`more?${new URLSearchParams({ id: at.ref, tz: lkZone() })}`);
  } catch (e) {
    at.say.textContent = e.message;
    return;
  }
  if (at === cmAt) cmDraw(at);
}

function cmFill(section, rows) {
  section.lastElementChild.replaceChildren(...rows);
  section.hidden = !rows.length;
}

function cmDraw(at) {
  const m = at.more, row = cmRow;
  // About them.
  const about = [];
  if (m.dead) about.push(row("", {}, { label: "Died", title: m.died ? (m.diedYearUnknown ? new Date(`${m.died}T00:00`).toLocaleDateString([], { day: "numeric", month: "long" }) : cmDay(m.died)) : "The day isn't known" }));
  if (!at.card && (m.job || m.company)) about.push(row("work", m, { label: "Work", title: [m.job, m.company].filter(Boolean).join(" at ") }));
  const cards = at.card ? at.p.addresses.join("\n").toLowerCase() : "";
  for (const a of m.addresses) if (!cards || !a.street || !cards.includes(a.street.toLowerCase())) about.push(row("addresses", a, { label: a.name || "Address", title: [a.street, [a.postal, a.city].filter(Boolean).join(" "), a.province, a.countryName].filter(Boolean).join(", ") }));
  if (m.met) about.push(row("met", m.met, { label: "You met", title: [cmDay(m.met.date), m.met.through && `through ${m.met.through.name}`].filter(Boolean).join(", ") || m.met.text, sub: m.met.date || m.met.through ? m.met.text : "" }));
  if (m.food) about.push(row("food", { text: m.food }, { label: "Food", title: m.food }));
  for (const p of m.pets) about.push(row("pets", p, { label: p.label, title: p.name || "No name yet" }));
  if (m.touch) about.push(row("", {}, { label: "In touch", title: `Every ${m.touch.every} days`, sub: m.touch.next ? `Next by ${cmDay(m.touch.next)}` : "" }));
  if (m.tags.length) about.push(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Tags"), el("span", { class: "cm-tags" }, ...m.tags.map((t) => menuOn(el("span", { class: "cm-tag" }, t.name), () => [{ label: "Another tag…", run: () => cmEdit("tags") }, { label: "Take it off", destructive: true, run: () => cmRemove("tags", t, false) }])))));
  at.about.replaceChildren(...about);
  at.about.closest(".ct-section").hidden = !at.about.closest(".ct-section").querySelector(".ct-field, .ct-description");

  // Ways to reach them the card doesn't have (Monica's own page lists all of its).
  const bare = (v) => v.toLowerCase().replace(/[^\p{L}\p{N}]/gu, ""), has = new Set(at.card ? [...at.p.phones, ...at.p.emails].map((x) => bare(x.value)) : []);
  at.reach.replaceChildren(...(at.card ? m.fields.filter((f) => !has.has(bare(f.value))) : []).map((f) => row("fields", f, { label: f.label, title: f.value })));
  if (at.reach.childElementCount) at.reach.parentElement.querySelector(".cm-none")?.remove();

  cmFill(at.family, m.relationships.map((r) => row("relationships", r, { label: r.label, title: r.person.name, run: cmGoTo(r.person) })));

  const today = tdYmd(new Date());
  cmFill(at.ahead, [
    ...m.reminders.map((r) => row(r.own ? "reminders" : "", r, { label: cmDay(r.next || r.date), title: r.title, sub: [r.next ? cmEvery(r) : "Over", r.text].filter(Boolean).join(" · "), cls: r.next === today ? "now" : r.next ? "" : "cm-over" })),
    ...[...m.tasks].sort((a, b) => a.done - b.done).map(cmTask)]);

  const past = [
    ...m.activities.map((a) => { const others = a.people.filter((p) => p.id !== m.id).map((p) => p.name); return { kind: "activities", x: a, say: { title: a.title, sub: [a.typeName, others.length && `with ${others.join(", ")}`, a.text].filter(Boolean).join(" · ") } }; }),
    ...m.calls.map((c) => ({ kind: "calls", x: c, say: { title: c.them ? `${cmFirst()} called` : "You called", sub: c.text, menu: c.them ? [{ label: "Call back, as a task…", run: () => cnBack(ct.person.name, "", lkPerson(ct.person)) }] : [] } })),
    ...m.conversations.map((c) => { const last = c.messages.at(-1); return { kind: "conversations", x: c, say: { title: c.wayName ? `You wrote (${c.wayName})` : "You wrote", sub: last ? `${last.me ? "You" : cmFirst()}: ${last.text}` : "" } }; }),
  ].sort((a, b) => b.x.date.localeCompare(a.x.date));
  const lines = (at.all ? past : past.slice(0, CM_SHOWN)).map(({ kind, x, say }) => row(kind, x, { label: cmDay(x.date), ...say }));
  if (past.length > lines.length) {
    const all = el("button", { type: "button", class: "mu-button secondary cm-all" }, `Show all ${past.length}`);
    all.addEventListener("click", () => { at.all = true; cmDraw(at); });
    lines.push(all);
  }
  cmFill(at.past, lines);

  cmFill(at.life, m.events.map((e) => row("events", e, { label: cmDay(e.date), title: e.name || e.label, sub: [e.name && e.label, e.text].filter(Boolean).join(" · ") })));

  cmFill(at.gifts, [
    ...[...m.debts].sort((a, b) => a.done - b.done).map((d) => row("debts", d, { label: d.done ? "Settled" : "Debt", title: d.mine ? `You owe ${d.money}` : `${cmFirst()} owes you ${d.money}`, sub: d.text, cls: d.done ? "cm-over" : "",
      menu: [{ label: d.done ? "Not settled after all" : "Settled", run: () => cmSave("debts", d, { done: !d.done }) }] })),
    ...m.gifts.map((g) => row("gifts", g, { label: CM_GIFT[g.status], title: g.title, sub: [cmDay(g.date), g.money, g.text].filter(Boolean).join(" · "),
      menu: [...Object.entries(CM_GIFT).filter(([k]) => k !== g.status).map(([k, label]) => ({ label: k === "idea" ? "Only an idea" : label, run: () => cmSave("gifts", g, { status: k }) })),
        /^https?:\/\//.test(g.url) && { label: "Open its page", run: () => window.open(g.url, "_blank", "noopener") }] }))]);

  const photos = m.photos.map((x) => {
    const b = el("button", { type: "button", "aria-label": x.name || "A photo" }, el("img", { src: `/api/contacts/photo?id=${x.id}`, alt: "", loading: "lazy" }));
    b.addEventListener("click", () => cmPhoto(x));
    return menuOn(b, () => [{ label: "Open", run: () => cmPhoto(x) }, { label: "Delete…", destructive: true, run: () => cmRemove("photos", x) }]);
  });
  cmFill(at.files, [...(photos.length ? [el("div", { class: "ct-photos" }, ...photos)] : []),
    ...m.documents.map((d) => row("documents", d, { label: cmSize(d.size), title: d.name, run: () => window.open(d.url, "_blank", "noopener") }))]);

  at.say.replaceChildren(...(m.missing.length ? [`Not everything came (${m.why}). `] : []), "All of this is kept in ", el("a", { href: m.url, target: "_blank", rel: "noopener noreferrer" }, "Monica"), ".");
}

// Someone else: their page here, else Monica's; nothing for one who's only a name.
function cmGoTo(p) {
  return p.in ? () => ctShow({ kind: "person", id: p.in }) : p.url ? () => window.open(p.url, "_blank", "noopener") : null;
}

// A line: its label, what it says, and what a click does (changing it, unless told).
function cmRow(kind, x, { label, title, sub = "", cls = "", run = null, menu = [] }) {
  const edit = CM_KINDS[kind] ? () => cmEdit(kind, x) : null, go = run || edit, one = ["met", "food", "work"].includes(kind);
  const words = el("span", { class: "cm-words" }, el("span", { dir: "auto" }, title), sub ? el("small", { dir: "auto" }, sub) : "");
  const line = el(go ? "button" : "div", { ...(go ? { type: "button" } : {}), class: `ct-field cm-row ${cls}` }, el("span", { class: "ct-label" }, label), words);
  if (go) line.addEventListener("click", go);
  const person = x.person?.in ? { id: x.person.in, name: x.person.name } : null;
  return menuOn(line, () => [run && { label: "Open", run }, ...menu, edit && { label: "Change…", run: edit }, person && lkItem(lkPerson(person)), { label: "Copy", run: () => copyText([title, sub].filter(Boolean).join("\n")) },
    kind && !one && { label: "Delete…", destructive: true, run: () => cmRemove(kind, x) }]);
}

function cmTask(t) {
  const line = cmRow("tasks", t, { label: "", title: t.title, sub: t.text, cls: t.done ? "cm-over" : "", menu: [{ label: t.done ? "Not done after all" : "Done", run: () => cmSave("tasks", t, { done: !t.done }) }] });
  const tick = el("input", { type: "checkbox", "aria-label": `${t.title}: done` });
  tick.checked = t.done;
  tick.addEventListener("change", () => cmSave("tasks", t, { done: tick.checked }));
  return el("div", { class: "cm-task" }, tick, line);
}

function cmPhoto(x) {
  const close = el("button", { type: "button", class: "button-secondary" }, "Close");
  close.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material cm-photo", role: "dialog", "aria-modal": "true", "aria-label": "Photo" }, el("img", { src: `/api/contacts/photo?id=${x.id}`, alt: x.name }), el("div", { class: "dialog-actions" }, close)));
}

// ------------------------------------------------------------- changing

// After a change: the parts again. Someone Monica didn't have is there now,
// and a change of work is in the page's own heading, so then all of it.
async function cmAgain(at, whole = false) {
  if (at !== cmAt || ct.view.kind !== "person" || ct.view.id !== at.ref) return;
  if (whole || !at.known) return ctShow({ kind: "person", id: at.ref }, true);
  await cmLoad(at);
}

// Sent as the thing was, with what's new in it. → what went wrong, or "".
async function cmSend(kind, x, changes = {}) {
  const at = cmAt, got = await ctPost("more-save", { ...x, ...changes, id: at.ref, kind, item: x?.id });
  if (!got?.ok) return got?.error || "That didn't work.";
  await cmAgain(at, kind === "work" || (kind === "fields" && !at.card));
  return "";
}
async function cmSave(kind, x, changes) {
  const wrong = await cmSend(kind, x, changes);
  if (wrong) { toast(wrong); if (cmAt.more) cmDraw(cmAt); }
}

async function cmRemove(kind, x, ask = true) {
  const at = cmAt, name = x.title || x.name || x.person?.name || x.label || x.value || "this";
  const body = kind === "relationships" ? (x.person.in || x.person.url ? `${x.person.name} stays in your contacts. Only what they are to ${at.name} goes.` : "") : kind === "activities" && x.people.length > 1 ? "It goes from everyone who was there." : "";
  if (ask && !await confirmDialog({ title: kind === "relationships" ? `${name} isn't their ${x.label.toLowerCase()}?` : `Delete ${name}?`, body, button: "Delete", destructive: true })) return;
  const got = await ctPost("more-delete", { id: at.ref, kind, item: x.id });
  if (!got?.ok) return toast(got?.error || "That didn't work.");
  await cmAgain(at, kind === "fields" && !at.card);
}

function cmPick(kind) {
  const at = cmAt, input = el("input", { type: "file", ...(kind === "photos" ? { accept: "image/*" } : {}) });
  input.addEventListener("change", () => input.files[0] && cmUpload(at, kind, input.files[0]));
  input.click();
}
async function cmUpload(at, kind, file) {
  if (file.size > 20 * 1024 * 1024) return toast("Up to 20 MB.");
  toast(`Adding ${file.name}…`);
  const data = await new Promise((done) => { const r = new FileReader(); r.onload = () => done(String(r.result).split(",")[1] || ""); r.onerror = () => done(""); r.readAsDataURL(file); });
  const got = await ctPost("file-add", { id: at.ref, kind, name: file.name, data });
  toast(got?.ok ? `${file.name}: added.` : got?.error || "That didn't work.");
  if (got?.ok) await cmAgain(at);
}

// ------------------------------------------------------------- the forms

// What each asks for: [name, label, type, …]. Types: line, text, day, money,
// count, tick, pick (with its choices), person, people, messages.
function cmFields(kind, x) {
  const L = cmLists, ways = (L?.ways || []).map((w) => [w.id, w.label]), name = cmFirst();
  const none = (list) => [["", "Not said"], ...list], remind = x ? [] : [["remind", "Remind me every year", "tick"]];
  return {
    calls: [["date", "When", "day"], ["them", "Who called", "pick", [["", "You"], ["1", name]]], ["text", "What you talked about", "text"]],
    activities: [["title", "What you did", "line"], ["date", "When", "day"], ["type", "Kind", "pick", none((L?.activities || []).map((a) => [a.id, a.label]))], ["people", "Who else was there", "people"], ["text", "More about it", "text"]],
    conversations: [["date", "When", "day"], ["way", "Where", "pick", ways], ["messages", "What was said", "messages"]],
    reminders: [["title", "What of", "line"], ["date", x ? "First on" : "On", "day"], ["every", "How often", "pick", Object.entries(CM_EVERY).map(([k, [label]]) => [k, label])], ["number", "Every how many (weeks, months, years)", "count"], ["text", "More about it", "text"]],
    tasks: [["title", "What's to do", "line"], ["text", "More about it", "text"]],
    gifts: [["title", "What it is", "line"], ["status", "It's", "pick", [["idea", "An idea"], ["offered", `Given to ${name}`], ["received", `From ${name}`]]], ["date", "When", "day?"], ["amount", "Price", "money"], ["url", "Web page", "line"], ["text", "More about it", "text"]],
    debts: [["mine", "Who owes", "pick", [["1", `You owe ${name}`], ["", `${name} owes you`]]], ["amount", "How much", "money"], ["text", "What for", "text"]],
    relationships: [...(x ? [] : [["person", "Who", "person"]]), ["relation", `What they are to ${name}`, "pick", (L?.relations || []).map((r) => [r.id, r.label])]],
    events: [["event", "What happened", "pick", [...(L?.events || []), ...(x && !(L?.events || []).some(([k]) => k === x.event) ? [[x.event, x.label]] : [])]], ["date", "When", "day"], ["name", "In your words", "line"], ["text", "More about it", "text"], ...remind],
    pets: [["pet", "Animal", "pick", L?.pets || []], ["name", "Name", "line"]],
    addresses: [["name", "Label", "line"], ["street", "Street", "line"], ["postal", "Postcode", "line"], ["city", "Town", "line"], ["province", "Region", "line"], ["country", "Country", "pick", none(L?.countries || [])]],
    fields: [["way", "Kind", "pick", ways], ["value", "Number, address or name there", "line"]],
    tags: [["name", "Tag", "line"]],
    met: [["date", "When", "day?"], ["through", "Through", "person"], ["text", "How it went", "text"], ["remind", "Remind me every year", "tick"]],
    food: [["text", "What they like, or can't have", "text"]],
    work: [["job", "Job", "line"], ["company", "Company", "line"]],
  }[kind];
}

async function cmEdit(kind, x = null) {
  const at = cmAt, today = tdYmd(new Date());
  if (!cmLists && ["activities", "conversations", "relationships", "events", "pets", "addresses", "fields"].includes(kind)) {
    try { cmLists = await ctGet("choices"); } catch (e) { return toast(e.message); }
    if (at !== cmAt) return;
  }
  const start = { every: "one_time", number: 1, status: "idea", mine: true, pet: "dog", ...(["gifts", "met"].includes(kind) ? {} : { date: today }), ...x,
    ...(kind === "activities" && x ? { people: x.people.filter((p) => p.id !== at.more?.id) } : {}),
    ...(kind === "relationships" && x ? { relation: cmLists.relations.find((r) => r.type === x.type)?.id } : {}) };
  const inputs = cmFields(kind, x).map(([name, label, type, choices]) => cmInput(name, label, type, start[name], choices));
  const save = el("button", { type: "submit", class: "button-primary wide" }, x ? "Save" : "Add"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel"), error = el("p", { class: "error", role: "alert" });
  cancel.addEventListener("click", closeModal);
  const form = el("form", {}, ...inputs.map((i) => i.node), error, el("div", { class: "dialog-actions" }, cancel, save));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (save.disabled) return;
    save.disabled = true;
    error.textContent = "";
    const values = Object.fromEntries(inputs.map((i) => [i.name, i.read()]));
    if ("them" in values) values.them = Boolean(values.them);
    if ("mine" in values) values.mine = Boolean(values.mine);
    const wrong = at === cmAt ? await cmSend(kind, x, values) : "You've moved on to someone else.";
    save.disabled = false;
    if (wrong) error.textContent = wrong; else if (form.isConnected) closeModal();
  });
  const title = x && CM_KINDS[kind] && !["met", "food", "work"].includes(kind) ? `Change: ${CM_KINDS[kind].toLowerCase()}` : CM_KINDS[kind];
  openModal(el("div", { class: "dialog material cm-dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", {}, title), form));
  (form.querySelector("input:not([type=date]):not([type=checkbox]), textarea") || form.querySelector("input, select"))?.focus();
}

// One line of a form: { name, node, read }.
function cmInput(name, label, type, value, choices) {
  const wrap = (input) => el("label", { class: "ct-edit-field" }, el("span", { class: "ct-label" }, label), input), plain = (input) => ({ name, node: wrap(input), read: () => input.value.trim() });
  if (type === "text") return plain(el("textarea", { class: "field-input", rows: "3", maxlength: "20000" }, value || ""));
  if (type === "line") return plain(el("input", { class: "field-input", type: "text", maxlength: "255", value: value || "" }));
  if (type === "money") return plain(el("input", { class: "field-input", type: "text", inputmode: "decimal", value: value || "" }));
  if (type === "count") return plain(el("input", { class: "field-input", type: "number", min: "1", max: "100", value: String(value || 1) }));
  if (type === "day" || type === "day?") return plain(el("input", { class: "field-input", type: "date", value: value || "", ...(type === "day" ? { required: "" } : {}) }));
  if (type === "tick") {
    const input = el("input", { type: "checkbox" });
    input.checked = Boolean(value);
    return { name, node: el("label", { class: "cm-tick" }, input, label), read: () => input.checked };
  }
  if (type === "pick") {
    const input = el("select", { class: "field-input" }, ...choices.map(([k, words]) => el("option", { value: String(k) }, words)));
    const want = value === true ? "1" : String(value || "");
    if (choices.some(([k]) => String(k) === want)) input.value = want;
    return plain(input);
  }
  if (type === "messages") return cmMessages(name, label, value || []);
  return cmPeople(name, label, value, type === "people");
}

// Who: found by typing, among your contacts. One, or several; a new name is
// fine for one of the people around them (Monica keeps a name alone).
function cmPeople(name, label, value, several) {
  const picked = (several ? value || [] : value ? [value] : []).map((p) => ({ id: p.in || p.id, name: p.name })), chips = el("span", { class: "cm-tags" }), found = el("div", { class: "cm-found" });
  const input = el("input", { class: "field-input", type: "text", placeholder: "Type a name", autocomplete: "off", spellcheck: "false", "aria-label": label });
  const draw = () => {
    chips.replaceChildren(...picked.map((p) => {
      const chip = el("button", { type: "button", class: "cm-tag", title: "Take off", "aria-label": `Take ${p.name} off` }, p.name, " ×");
      chip.addEventListener("click", () => { picked.splice(picked.indexOf(p), 1); draw(); input.focus(); });
      return chip;
    }));
    input.hidden = !several && picked.length > 0;
  };
  let asked = 0, timer = null, near = []; // near: who the typing found
  const look = async () => {
    const q = input.value.trim(), mine = ++asked;
    if (!q) return found.replaceChildren();
    const all = ctDav() ? ct.all.filter((c) => c.name.toLowerCase().includes(q.toLowerCase())) : (await ctGet(`list?q=${encodeURIComponent(q)}`).catch(() => ({ contacts: [] }))).contacts;
    if (mine !== asked) return;
    near = all;
    found.replaceChildren(...all.filter((c) => c.id !== cmAt.ref && !picked.some((p) => p.id === c.id)).slice(0, 6).map((c) => {
      const b = el("button", { type: "button", class: "mu-nav ct-row" }, ctAvatar(c), el("span", {}, c.company ? `${c.name} (${c.company})` : c.name));
      b.addEventListener("click", () => { picked.push({ id: c.id, name: c.name }); input.value = ""; found.replaceChildren(); draw(); if (several) input.focus(); });
      return b;
    }));
  };
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(look, 200); });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && found.firstElementChild) { e.preventDefault(); found.firstElementChild.click(); } });
  draw();
  // A name typed whole counts as picked; another goes as typed, for the server to say.
  const typed = () => { const q = input.value.trim(), same = near.filter((c) => c.name.toLowerCase() === q.toLowerCase()); return same.length === 1 ? { id: same[0].id } : q ? { name: q } : {}; };
  const read = () => (several ? [...picked.map((p) => p.id), ...Object.values(typed())] : picked[0] ? { id: picked[0].id } : typed());
  return { name, node: el("div", { class: "ct-edit-field" }, el("span", { class: "ct-label" }, label), chips, input, found, ...(name === "person" ? [el("small", { class: "vd-dim" }, "Someone who isn't in your contacts: their first name is enough.")] : [])), read };
}

function cmMessages(name, label, value) {
  const box = el("div", { class: "ct-multi" }), more = el("button", { type: "button", class: "mu-button secondary ct-more-button" }, svg(CT_ICONS.plus), "Another message");
  const add = (m) => {
    const by = el("select", { class: "field-input ct-kind", "aria-label": "Who wrote it" }, el("option", { value: "1" }, "You"), el("option", { value: "" }, cmFirst()));
    by.value = m.me ? "1" : "";
    const text = el("textarea", { class: "field-input", rows: "2", "aria-label": "Message" }, m.text), row = el("div", { class: "ct-multi-row" }, by, text);
    row.message = () => ({ id: m.id, me: Boolean(by.value), text: text.value.trim() });
    box.insertBefore(row, more);
    return text;
  };
  more.addEventListener("click", () => { const last = [...box.querySelectorAll("select")].at(-1); add({ me: last ? !last.value : true, text: "" }).focus(); });
  box.append(more);
  (value.length ? value : [{ me: true, text: "" }]).forEach(add);
  return { name, node: el("div", { class: "ct-edit-field" }, el("span", { class: "ct-label" }, label), box), read: () => [...box.querySelectorAll(".ct-multi-row")].map((r) => r.message()) };
}
