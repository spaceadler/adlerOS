// Contacts: your address book (CardDAV: the one your phone keeps, on
// Radicale), with Monica (a personal CRM) as its extras: a person's notes
// and what you know of them, linked by name, made in Monica when you first
// add a note. Without an address book, the people in Monica alone, as below.
// Monica: through adlerOS's server
// (a token pasted once, in Connect; it never reaches the browser). A to Z
// down the side with a search; a person's page: how to reach them (emails,
// phones…), their birthday, what you know about them and your notes; new,
// edit and delete, all written back to Monica (starring is only on Monica's
// own pages: its API can't), so its own pages and
// apps have them too. The rest it knows about someone: contacts-more.js.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, toggleWindow, sideToggle, confirmDialog.
"use strict";

const CT_ICONS = {
  person: ["M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2", "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"],
  plus: ["M12 5v14", "M5 12h14"],
  back: ["m15 18-6-6 6-6"],
  link: ["M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1", "M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"],
  star: ["M12 3l2.8 5.8 6.2.9-4.5 4.4 1.1 6.2L12 17.4l-5.6 2.9 1.1-6.2L3 9.7l6.2-.9z"],
  close: ["M18 6 6 18", "M6 6l12 12"],
  search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"],
  trash: ["M3 6h18", "M8 6V4h8v2", "M6 6l1 14h10l1-14"],
  edit: ["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"],
};
// Monica's kinds of contact field, as Contacts adds them.
const CT_KINDS = [["email", "Email"], ["phone", "Phone"]];

const ct = { built: false, status: null, dav: null, all: [], list: [], q: "", view: { kind: "home" }, person: null };
const ctDav = () => Boolean(ct.dav?.ok);
const ctOnline = () => ctDav() || Boolean(ct.status?.ok);
const CT_PHONE_TYPES = [["mobile", "Mobile"], ["iphone", "iPhone"], ["home", "Home"], ["work", "Work"], ["main", "Main"], ["other", "Other"]];
const CT_EMAIL_TYPES = [["home", "Home"], ["work", "Work"], ["other", "Other"]];

async function ctGet(path) {
  const { status, body } = await api(`/api/contacts/${path}`).catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); throw new Error("login"); }
  if (status === 409 && body?.status) { ct.status = body.status; throw new Error(body.error || "Monica isn't connected"); }
  if (status !== 200) throw new Error(body?.error || "Contacts can't reach the server right now.");
  return body;
}
async function ctPost(what, body) {
  const { status, body: got } = await api(`/api/contacts/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); return null; }
  return got || { ok: false, error: "No answer from the server." };
}

// ------------------------------------------------------------- the window

async function openContacts() {
  ctBuild();
  openWindow("contacts");
  await ctLoad();
}
function toggleContacts() { toggleWindow("contacts", () => openContacts()); }
function closeContacts() { closeWindow("contacts"); }
// Someone from elsewhere (search, Overview).
async function ctGoTo(id) {
  await openContacts();
  if (ctOnline()) ctShow({ kind: "person", id });
}

function ctBuild() {
  if (ct.built) return;
  ct.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Contacts" }, svg(CT_ICONS.close));
  close.addEventListener("click", closeContacts);
  const search = el("input", { class: "field-input mu-search", id: "ct-search", type: "search", placeholder: "Search", spellcheck: "false", autocomplete: "off" });
  let timer = null;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => { ct.q = search.value.trim(); ctLoadList(); }, 250);
  });
  const add = el("button", { type: "button", class: "mu-nav ct-new" }, svg(CT_ICONS.plus), el("span", {}, "New contact"));
  add.addEventListener("click", () => ctShow({ kind: "edit", id: null }));
  const section = el("section", { id: "contacts", class: "sheet music-app contacts-app", "aria-label": "Contacts", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "ct-shell" },
      el("aside", { class: "mu-side", id: "ct-side" }, el("label", { class: "mu-search-box" }, svg(CT_ICONS.search), search), add,
        el("nav", { class: "mu-side-nav ct-list", id: "ct-list", "aria-label": "People" }), el("div", { class: "vd-source", id: "ct-source" })),
      el("main", { class: "mu-main", id: "ct-main", tabindex: "-1" })));
  document.body.insertBefore(section, $("modal"));
  $("ct-shell").append(sideToggle(section, "contacts"));
  registerWindow("contacts", { title: "Contacts", close: closeContacts, hide: () => closeWindow("contacts"), dock: "contacts", size: [1000, 700] });
  $("ct-main").replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, "Opening your contacts…")));
}

async function ctLoad() {
  [ct.dav, ct.status] = await Promise.all([ctGet("cards-status").catch((e) => ({ error: e.message })), ctGet("status").catch((e) => ({ error: e.message }))]);
  ctSource();
  if (!ctOnline()) { ct.list = []; ctList(); return ctShow({ kind: "connect" }, true); }
  await ctLoadList();
  ctRender();
  cfLoad().then(cfShow); // the faces come when Immich has answered
}

async function ctLoadList(again = false) {
  if (ctDav()) {
    // The whole book at once (a person's is short), searched here.
    try { ct.all = (await ctGet(`cards${again ? "?again=1" : ""}`)).contacts; } catch (e) { toast(e.message); }
    const q = ct.q.toLowerCase();
    ct.list = q ? ct.all.filter((c) => [c.name, c.nickname, c.company, ...c.phones.map((x) => x.value), ...c.emails.map((x) => x.value)].join(" ").toLowerCase().includes(q)) : ct.all;
    return ctList();
  }
  if (!ctOnline()) return;
  const all = [];
  try {
    // Every page of them (a hundred a page): a person's list is short enough.
    for (let page = 1; page <= 50; page++) {
      const got = await ctGet(`list?page=${page}${ct.q ? `&q=${encodeURIComponent(ct.q)}` : ""}`);
      all.push(...got.contacts);
      if (page >= (got.pages || 1)) break;
    }
  } catch (e) {
    toast(e.message);
  }
  ct.list = all.sort((a, b) => a.name.localeCompare(b.name)); // across pages too
  ctList();
}

// ------------------------------------------------------------- the side

function ctAvatar(c, size = "") {
  if (c.photo) return el("img", { class: `ct-avatar${size ? ` ${size}` : ""}`, src: `/api/contacts/card-photo?id=${c.id}`, alt: "", loading: "lazy" });
  const them = cfOf(c), plain = el("span", { class: `ct-avatar${size ? ` ${size}` : ""}`, style: c.color ? `background:${c.color}` : "", "aria-hidden": "true" },
    c.initials || (c.name || "?").slice(0, 1).toUpperCase());
  if (!them) return plain;
  const img = el("img", { class: `ct-avatar${size ? ` ${size}` : ""}`, src: `/api/gallery/face/${them.id}`, alt: "", loading: "lazy" });
  img.addEventListener("error", () => img.replaceWith(plain));
  return img;
}

// The people: in the side (a wide window), and on a phone the first page
// itself (ct-home-list), as an iPhone's Contacts.
function ctList() {
  const nav = $("ct-list");
  if (!nav) return;
  nav.replaceChildren(...ctRows());
  $("ct-home-list")?.replaceChildren(...ctRows());
}
function ctRows() {
  if (!ctOnline()) return [];
  if (!ct.list.length) return [el("p", { class: "vd-dim ct-none" }, ct.q ? "No one by that name." : "No one yet.")];
  const starred = ct.list.filter((c) => c.starred);
  const rows = [];
  const row = (c) => {
    const on = ct.view.kind === "person" && ct.view.id === c.id;
    const b = el("button", { type: "button", class: `mu-nav ct-row${on ? " on" : ""}`, "data-id": c.id }, ctAvatar(c), el("span", {}, c.name));
    b.addEventListener("click", () => ctShow({ kind: "person", id: c.id }));
    return menuOn(b, () => [{ label: "Open", run: () => b.click() }, { label: "Edit…", run: () => ctShow({ kind: "edit", id: c.id }) }, lkItem(lkPerson(c)), ...cfItems(c), { label: "Copy the name", run: () => copyText(c.name) }]);
  };
  if (starred.length && !ct.q) rows.push(el("h3", { class: "ct-letter" }, "Starred"), ...starred.map(row));
  let letter = "";
  for (const c of ct.list) {
    const first = (c.name[0] || "#").toUpperCase();
    const l = /[A-Z]/.test(first) ? first : "#";
    if (l !== letter) { letter = l; rows.push(el("h3", { class: "ct-letter" }, l)); }
    rows.push(row(c));
  }
  return rows;
}

function ctSource() {
  const src = el("button", { type: "button", class: "mu-nav vd-source-button" }, svg(CT_ICONS.link),
    el("span", {}, ctDav() ? `${ct.dav.book}${ct.status?.ok ? " + Monica" : ""}` : ct.status?.ok ? `Monica${ct.status.user ? `: ${ct.status.user}` : ""}` : "Connect"));
  src.addEventListener("click", () => ctShow({ kind: "connect" }));
  $("ct-source")?.replaceChildren(src);
}

function ctShow(view, replace = false) {
  if (JSON.stringify(view) !== JSON.stringify(ct.view)) viewIn($("ct-main"));
  ct.view = view;
  ctList();
  ctRender();
  if (!replace) $("ct-main")?.focus({ preventScroll: true });
}

async function ctRender() {
  const main = $("ct-main");
  if (!main) return;
  const page = el("div", { class: "mu-page ct-page" });
  const v = ct.view;
  // On a phone, a person (or the edit) is a page of its own: back to the list.
  const back = el("button", { type: "button", class: "mu-button secondary ct-back" }, svg(CT_ICONS.back), "Contacts");
  back.addEventListener("click", () => { ctShow({ kind: "home" }); viewBack($("ct-main")); });
  main.replaceChildren(...(["person", "edit"].includes(v.kind) ? [back] : []), page);
  if (v.kind === "connect") return ctConnectPage(page);
  if (!ctOnline()) return ctConnectPage(page);
  if (v.kind === "person") return ctDav() ? ctCardPage(page, v.id) : ctPersonPage(page, v.id);
  if (v.kind === "edit") return ctDav() ? ctCardEdit(page, v.id) : ctEditPage(page, v.id);
  page.append(el("div", { class: "mu-empty ct-pick" }, el("h2", {}, "Contacts"),
    el("p", {}, ct.list.length ? `${ct.list.length} ${ct.list.length === 1 ? "person" : "people"}. Pick one, or search.` : "No one yet: New contact adds the first."), sgLine("contacts")));
  // A phone's first page: the search, New contact and everyone.
  const search = el("input", { class: "field-input mu-search", type: "search", placeholder: "Search", value: ct.q, spellcheck: "false", autocomplete: "off" });
  let timer = null;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => { ct.q = search.value.trim(); if ($("ct-search")) $("ct-search").value = ct.q; ctLoadList(); }, 250);
  });
  const add = el("button", { type: "button", class: "mu-nav ct-new" }, svg(CT_ICONS.plus), el("span", {}, "New contact"));
  add.addEventListener("click", () => ctShow({ kind: "edit", id: null }));
  page.append(el("div", { class: "ct-phone-home" }, el("h1", { class: "ct-phone-title" }, "Contacts"), sgLine("contacts"),
    el("label", { class: "mu-search-box ct-phone-search" }, svg(CT_ICONS.search), search), add,
    el("nav", { class: "ct-list ct-home-list", id: "ct-home-list", "aria-label": "People" }, ...ctRows())));
}

// ------------------------------------------------------------- a person

async function ctPersonPage(page, id) {
  page.append(el("p", { class: "vd-dim" }, "Opening…"));
  let p;
  try {
    p = await ctGet(`contact?id=${id}`);
  } catch (e) {
    page.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, e.message)));
    return;
  }
  if (ct.view.kind !== "person" || ct.view.id !== id) return; // moved on meanwhile
  ct.person = p;
  const edit = el("button", { type: "button", class: "mu-button secondary" }, svg(CT_ICONS.edit), "Edit");
  edit.addEventListener("click", () => ctShow({ kind: "edit", id }));
  const del = el("button", { type: "button", class: "mu-button secondary" }, svg(CT_ICONS.trash), "Delete");
  del.addEventListener("click", async () => {
    if (!await confirmDialog({ title: `Delete ${p.name}?`, body: "From Monica too, with their notes and everything else it keeps about them.", button: "Delete", destructive: true })) return;
    const got = await ctPost("delete", { id });
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    toast(`${p.name}: deleted.`);
    await ctLoadList();
    ctShow({ kind: "home" }, true);
  });
  const sub = [p.nickname && `“${p.nickname}”`, [p.job, p.company].filter(Boolean).join(" at ")].filter(Boolean).join(" · ");
  const more = cmParts(p, { card: false, known: true }), chats = cwPerson(p.id);
  const head = el("header", { class: "mu-head ct-head" }, cfAvatar(p),
    el("div", {}, el("h1", {}, p.name), sub ? el("p", { class: "vd-dim" }, sub) : ""),
    el("div", { class: "ct-actions" }, cmAddButton(), edit, del));

  // How to reach them: emails and phones as links, the rest as text.
  const href = (f) => (f.kind === "email" || /mail/i.test(f.type) ? `mailto:${f.value}` : f.kind === "phone" || /phone/i.test(f.type) ? `tel:${f.value.replace(/\s/g, "")}`
    : /^https?:\/\//.test(f.value) ? f.value : null);
  const fields = p.fields.map((f) => {
    const x = el("button", { type: "button", class: "ct-x", "aria-label": `Remove ${f.value}` }, svg(CT_ICONS.close));
    x.addEventListener("click", async () => {
      const got = await ctPost("field-delete", { id, fieldId: f.id });
      if (!got?.ok) return toast(got?.error || "That didn't work.");
      ctShow({ kind: "person", id }, true);
    });
    const link = href(f);
    return menuOn(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, f.type || f.kind),
      link ? el("a", { href: link, target: link.startsWith("http") ? "_blank" : "", rel: "noopener noreferrer" }, f.value) : el("span", {}, f.value), x),
    () => [{ label: "Copy", run: () => copyText(f.value) }, { label: "Change…", run: () => cmEdit("fields", { id: f.id, way: f.typeId, value: f.value }) }, { label: "Remove", destructive: true, run: () => x.click() }]);
  });
  const kind = el("select", { class: "field-input ct-kind", "aria-label": "Kind" }, ...CT_KINDS.map(([k, label]) => el("option", { value: k }, label)));
  const value = el("input", { class: "field-input", type: "text", placeholder: "Add an email or phone", "aria-label": "Email or phone" });
  const addField = async () => {
    if (!value.value.trim()) return value.focus();
    const got = await ctPost("field-add", { id, kind: kind.value, value: value.value.trim() });
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    ctShow({ kind: "person", id }, true);
  };
  value.addEventListener("keydown", (e) => { if (e.key === "Enter") addField(); });
  value.addEventListener("input", () => { if (value.value.includes("@")) kind.value = "email"; else if (/^[+\d][\d\s()-]{4,}$/.test(value.value)) kind.value = "phone"; });

  const about = [];
  if (p.birthday) {
    const [y, m, d] = p.birthday.date.split("-").map(Number);
    const when = new Date(p.birthday.yearUnknown ? 2000 : y, m - 1, d).toLocaleDateString([], { day: "numeric", month: "long", ...(p.birthday.yearUnknown ? {} : { year: "numeric" }) });
    about.push(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Birthday"), el("span", {}, when)));
  }
  // These two until the rest has come, which has them too, to change.
  for (const a of p.addresses) more.about.append(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Address"), el("span", {}, a)));
  if (p.tags.length) more.about.append(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Tags"), el("span", {}, p.tags.join(", "))));
  if (p.description) about.push(el("p", { class: "ct-description" }, p.description));

  const noteBox = el("textarea", { class: "field-input ct-note-input", rows: "3", placeholder: "A note: what you talked about, what to remember…" });
  const addNote = el("button", { type: "button", class: "mu-button primary" }, "Add note");
  addNote.addEventListener("click", async () => {
    if (!noteBox.value.trim()) return noteBox.focus();
    addNote.disabled = true;
    const got = await ctPost("note-add", { id, body: noteBox.value.trim() });
    addNote.disabled = false;
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    ctShow({ kind: "person", id }, true);
  });
  const notes = p.notes.map((n) => {
    const x = el("button", { type: "button", class: "ct-x", "aria-label": "Delete this note" }, svg(CT_ICONS.close));
    x.addEventListener("click", async () => {
      if (!await confirmDialog({ title: "Delete this note?", body: n.body.slice(0, 140), button: "Delete", destructive: true })) return;
      const got = await ctPost("note-delete", { id, noteId: n.id });
      if (!got?.ok) return toast(got?.error || "That didn't work.");
      ctShow({ kind: "person", id }, true);
    });
    return el("div", { class: "ct-note" }, el("div", { class: "ct-note-top" }, el("span", { class: "vd-dim" }, n.at), x), el("p", {}, n.body));
  });

  page.replaceChildren(head,
    el("section", { class: "ct-section" }, el("h2", {}, "Reach them"), ...fields, el("div", { class: "ct-add" }, kind, value)),
    el("section", { class: "ct-section", ...(about.length || more.about.childElementCount ? {} : { hidden: "" }) }, el("h2", {}, "About"), ...about, more.about),
    more.ahead, more.family, more.past,
    ctOver(p, chats), cwSection(p, chats), ctTogether(p, p.fields.filter((f) => f.kind === "email" || /mail/i.test(f.type)).map((f) => f.value), chats), personMore(p),
    el("section", { class: "ct-section" }, el("h2", {}, "Linked"), lkSection(lkPerson(p), { title: false })),
    more.life, more.gifts, more.files,
    el("section", { class: "ct-section" }, el("h2", {}, "Notes"), noteBox, el("div", { class: "ct-add-row" }, addNote), ...notes), more.say);
  cmLoad(more);
}

// --------------------------------------------------- you and them

// The mails between you, the events with them, the photos they're in, and
// when you were last in touch by any of it: each app asked by itself.
function ctTogether(p, emails, chats = Promise.resolve(null)) {
  const last = el("p", { class: "vd-dim ct-last" }), parts = el("div"), found = [];
  const box = el("section", { class: "ct-section ct-together", hidden: "" }, el("h2", {}, "You and them"), last, parts);
  const ask = async (part) => { const { status, body } = await api(`/api/contacts/together?${new URLSearchParams({ part, key: String(p.id), name: p.name, emails: emails.join(","), tz: lkZone() })}`).catch(() => ({ status: 0 })); return status === 200 ? body : null; };
  const touch = (at, how) => {
    if (!at) return;
    found.push([at, how]);
    const [when, what] = found.sort((a, b) => b[0] - a[0])[0], days = Math.round((new Date().setHours(0, 0, 0, 0) - new Date(when * 1000).setHours(0, 0, 0, 0)) / 86400000);
    last.textContent = `Last in touch ${days < 1 ? "today" : days === 1 ? "yesterday" : days < 14 ? `${days} days ago` : days < 60 ? `${Math.round(days / 7)} weeks ago` : days < 730 ? `${Math.round(days / 30.4)} months ago` : `${Math.round(days / 365)} years ago`}, ${what}.`;
  };
  const slots = ["events", "mail", "photos"].map(() => el("div"));
  parts.append(...slots);
  const put = (slot, title, ...rows) => { slot.replaceChildren(el("h3", { class: "lk-title" }, title), ...rows); box.hidden = false; };
  const day = (at) => at.toLocaleDateString([], { day: "numeric", month: "short", ...(at.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
  const row = (thing, side, run) => lkRow(thing, { side, run });
  ask("events").then((got) => {
    if (!got || !(got.next.length || got.last.length)) return;
    touch(got.lastAt, "at an event");
    const line = (e) => row(lkEvent(e), day(new Date(e.allDay ? `${e.start}T00:00` : e.start)), () => calGoTo(e));
    put(slots[0], got.times ? `Events (${got.times} so far)` : "Events", ...got.next.map(line), ...got.last.flatMap((e) => [line(e), lbThatDay(e.allDay ? e.start.slice(0, 10) : tdYmd(new Date(e.start)), { title: "The rest of that day" }) || ""]));
  });
  if (emails.length) ask("mail").then((got) => {
    if (!got?.items.length) return;
    touch(got.items[0].date, "by email");
    put(slots[1], `Mail (${got.total})`, ...got.items.map((m) => row({ kind: "mail", title: m.subject || "(no subject)" }, `${m.kind === "sent" ? "You, " : ""}${m.date ? day(new Date(m.date * 1000)) : ""}`, () => mlGoTo(m))));
  });
  chats.then(async (got) => { if (got && await mtOn("together")) touch(Math.max(got.mine, got.theirs) / 1000, "in a chat"); });
  ask("photos").then((got) => {
    if (!got?.items.length) return;
    put(slots[2], "Photos", got.person ? cfAll(got.person) : "", el("div", { class: "ct-photos" }, ...got.items.map((a) => {
      const b = el("button", { type: "button", "aria-label": `A photo of ${p.name}` }, el("img", { src: `/api/gallery/thumb/${a.id}`, alt: "", loading: "lazy" }));
      b.addEventListener("click", async () => { await openGallery(); gaOpen({ list: got.items }, a.id); });
      return b;
    })));
  });
  return box;
}

// You and them over the years: a line for each year, your trips together and
// the towns (features/company.py). Hidden until there's something. Monica's
// people have their numbers and emails in fields, a card has a list of each.
function ctOver(p, chats = Promise.resolve(null)) {
  const box = el("section", { class: "ct-section ct-over", hidden: "" });
  const of = (kind) => (p.fields ? p.fields.filter((f) => f.kind === kind || new RegExp(kind === "phone" ? "phone" : "mail", "i").test(f.type)) : p[`${kind}s`] || []).map((f) => f.value).join(",");
  const count = { photos: ["photo"], events: ["event"], calls: ["call"], together: ["thing you did", "things you did"], messages: ["message"] };
  const line = (y) => tdLine({ title: String(y.year), sub: Object.entries(count).filter(([k]) => y[k]).map(([k, say]) => moMany(y[k], ...say)).join(", "), side: y.days ? moMany(y.days, "day") : "", run: () => openYear(y.year) });
  const got = {};
  // Drawn with what has come: neither waits for the other.
  const draw = () => {
    const g = got.over, years = new Map((g?.years || []).map((y) => [y.year, { ...y }]));
    for (const [year, messages] of got.chats?.years || []) years.set(year, { year, ...years.get(year), messages });
    if (!years.size) return;
    const since = g && new Date(`${g.since}T00:00`).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" });
    box.replaceChildren(el("h2", {}, "Over the years"), ...(g ? [el("p", { class: "vd-dim ct-last" }, `${moMany(g.days, "day")} together that adlerOS knows of, the first on ${since}.${g.towns.length > 1 ? ` Mostly in ${new Intl.ListFormat("en").format(g.towns.slice(0, 3).map(([t]) => t))}.` : ""}`)] : []),
      ...[...years.values()].sort((a, b) => b.year - a.year).map(line),
      ...(g?.trips.length ? [el("h3", { class: "lk-title" }, "Trips together"), ...g.trips.map((t) => tdLine({ title: t.title, sub: tpDates(t), side: moMany(t.days, "day"), run: () => openTrips({ id: t.id }) }))] : []), (g && lbThatDay(g.since, { title: "The first day, from your apps" })) || "");
    box.hidden = false;
  };
  const wrong = (e) => console.error("over the years", e);
  api(`/api/contacts/together?${new URLSearchParams({ part: "over", key: String(p.id), name: p.name, emails: of("email"), phones: of("phone"), tz: lkZone() })}`).then(({ status, body }) => {
    if (status === 200 && body.years.length) { got.over = body; draw(); }
  }).catch(wrong);
  chats.then((body) => { if (body?.years.length) { got.chats = body; draw(); } }).catch(wrong);
  return box;
}

// ------------------------------------------------------------- edit

async function ctEditPage(page, id) {
  const p = id ? (ct.person?.id === id ? ct.person : await ctGet(`contact?id=${id}`).catch(() => null)) : null;
  if (id && !p) { page.append(el("div", { class: "mu-empty" }, el("p", {}, "Couldn't open them."))); return; }
  const field = (label, input) => el("label", { class: "ct-edit-field" }, el("span", { class: "ct-label" }, label), input);
  const input = (name, value = "", attrs = {}) => el("input", { class: "field-input", type: "text", name, value, ...attrs });
  const fill = ct.view.fill || {}; // from a mail: who wrote it (mail-keep.js)
  const first = input("first", p?.first || fill.first || "", { required: "", maxlength: "50" });
  const last = input("last", p?.last || fill.last || "", { maxlength: "100" });
  const nick = input("nickname", p?.nickname || "", { maxlength: "100" });
  const bday = input("birthday", p?.birthday ? (p.birthday.yearUnknown ? p.birthday.date.slice(5) : p.birthday.date) : "", { placeholder: "YYYY-MM-DD, or MM-DD", inputmode: "numeric" });
  const desc = el("textarea", { class: "field-input", name: "description", rows: "3", maxlength: "255" }, p?.description || "");
  const save = el("button", { type: "submit", class: "mu-button primary" }, id ? "Save" : "Add");
  const cancel = el("button", { type: "button", class: "mu-button secondary" }, "Cancel");
  cancel.addEventListener("click", () => ctShow(id ? { kind: "person", id } : { kind: "home" }));
  const form = el("form", { class: "ct-edit" }, field("First name", first), field("Last name", last), field("Nickname", nick),
    field("Birthday", bday), field("About them", desc), fill.email ? el("p", { class: "vd-dim" }, `${fill.email} is added to them too.`) : "", el("div", { class: "ct-add-row" }, cancel, save));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    save.disabled = true;
    const got = await ctPost(id ? "update" : "create", { id, first: first.value, last: last.value, nickname: nick.value, birthday: bday.value, description: desc.value });
    save.disabled = false;
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    if (fill.email && !(await ctPost("field-add", { id: got.id || id, kind: "email", value: fill.email }))?.ok) toast(`${fill.email} couldn't be added to them.`);
    else toast(id ? "Saved." : `${first.value.trim()}: added.`);
    await ctLoadList();
    ctShow({ kind: "person", id: got.id || id });
  });
  page.append(el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, id ? `Edit ${p.name}` : "New contact"))), form);
  first.focus();
}

// ------------------------------------------------------------- connect

function ctConnectPage(page) {
  const s = ct.status || {};
  // The address book first: where it is, or why there's none.
  const d = ct.dav || {};
  page.append(el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, "Address book"))),
    el("div", { class: "vd-connect" }, el("p", {}, d.local ? `${d.count} ${d.count === 1 ? "contact" : "contacts"}, kept as .vcf files in ${d.local.replace("/user/", "")}, in your storage. For your phone to have them too, connect a CardDAV server: CALDAV_USER and CALDAV_PASSWORD in ${settingsFile()} for Radicale, as Calendar does, or CARDDAV_URL, CARDDAV_USER and CARDDAV_PASSWORD for another.`
      : ctDav() ? `${d.book}: ${d.count} ${d.count === 1 ? "contact" : "contacts"}, the ones your phone has (CardDAV, on the same server as Calendar). What you change here, your phone has too.`
      : d.error === "nologin" ? "No address book yet: Contacts uses your CalDAV login (CALDAV_USER and CALDAV_PASSWORD in the settings file, as Calendar does), or CARDDAV_URL, CARDDAV_USER and CARDDAV_PASSWORD for another server."
        : d.error === "nobook" ? "Your CalDAV server has no address book. Make one there (your phone's Contacts can, with a CardDAV account), or set CARDDAV_URL."
          : d.error === "refused" ? "The address book's server refused the login." : "No address book: Contacts shows Monica's people instead.")));
  page.append(el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, "Monica"))));
  const box = el("div", { class: "vd-connect" });
  page.append(box);
  if (s.ok) {
    const off = el("button", { type: "button", class: "mu-button secondary" }, "Disconnect");
    off.addEventListener("click", async () => {
      const got = await ctPost("connect", { token: "" });
      if (got?.ok) { toast("Disconnected."); await ctLoad(); }
    });
    box.append(el("p", {}, `Connected${s.user ? ` as ${s.user}` : ""}. ${ctDav() ? "It keeps your notes about people, and all else you know of them" : "Your contacts are Monica's"}: what you change here, its own pages have too.`), off);
    return;
  }
  const why = s.error === "nomonica" ? "Contacts keeps your people in Monica, a personal CRM. Install it from the App Store (or set MONICA_URL in the settings file if it runs elsewhere), then come back here."
    : s.error === "refused" ? "Monica no longer takes the token you gave. Paste a new one."
      : s.error === "unreachable" ? "Monica isn't answering right now. Is it running? The App Store starts it. The token is kept."
        : "Contacts shows and changes the people in Monica, a personal CRM: how to reach them, their birthdays, your notes.";
  const input = el("input", { class: "field-input vd-key", type: "password", placeholder: "Monica API token", autocomplete: "off", spellcheck: "false", "aria-label": "Monica API token" });
  const go = el("button", { type: "button", class: "mu-button primary" }, "Connect");
  const run = async () => {
    const token = input.value.trim();
    if (!token) return input.focus();
    go.disabled = true;
    const got = await ctPost("connect", { token });
    go.disabled = false;
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    toast(`Connected${got.user ? ` as ${got.user}` : ""}.`);
    await ctLoad();
    ctShow({ kind: "home" }, true);
  };
  go.addEventListener("click", run);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") run(); });
  box.append(el("p", {}, why), ...(s.error === "nomonica" ? [] : [
    el("ol", { class: "vd-steps" }, el("li", {}, "Open Monica and make your account (its first page)."),
      el("li", {}, "Settings (top right), then API, then Create a new token under Personal access tokens. Call it adlerOS."),
      el("li", {}, "Copy the token (it's long) and paste it here.")),
    el("div", { class: "vd-key-row" }, input, go)]));
}

// ------------------------------------------------------------- a card

const ctTypeName = (list, type) => list.find(([k]) => k === type)?.[1] || type.replace(/^./, (c) => c.toUpperCase());

async function ctCardPage(page, id) {
  page.append(el("p", { class: "vd-dim" }, "Opening…"));
  let p;
  try {
    p = await ctGet(`card?id=${id}`);
  } catch (e) {
    page.replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, e.message)));
    return;
  }
  if (ct.view.kind !== "person" || ct.view.id !== id) return;
  ct.person = p;
  const edit = el("button", { type: "button", class: "mu-button secondary" }, svg(CT_ICONS.edit), "Edit");
  edit.addEventListener("click", () => ctShow({ kind: "edit", id }));
  const del = el("button", { type: "button", class: "mu-button secondary" }, svg(CT_ICONS.trash), "Delete");
  del.addEventListener("click", async () => {
    if (!await confirmDialog({ title: `Delete ${p.name}?`, body: "From your address book, so from your phone too. Their notes in Monica stay.", button: "Delete", destructive: true })) return;
    const got = await ctPost("card-delete", { id });
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    toast(`${p.name}: deleted.`);
    await ctLoadList();
    ctShow({ kind: "home" }, true);
  });
  const sub = [p.nickname && `“${p.nickname}”`, [p.job, p.company].filter(Boolean).join(" at ")].filter(Boolean).join(" · ");
  const reach = [
    ...p.phones.map((f) => el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, ctTypeName(CT_PHONE_TYPES, f.type)),
      el("a", { href: `tel:${f.value.replace(/[^\d+*#,;]/g, "")}` }, f.value))),
    ...p.emails.map((f) => el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, ctTypeName(CT_EMAIL_TYPES, f.type)), el("a", { href: `mailto:${f.value}` }, f.value))),
  ];
  const about = [];
  if (p.birthday) {
    const [y, m, d] = p.birthday.length === 10 ? p.birthday.split("-").map(Number) : [2000, ...p.birthday.split("-").map(Number)];
    about.push(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Birthday"),
      el("span", {}, new Date(y, m - 1, d).toLocaleDateString([], { day: "numeric", month: "long", ...(p.birthday.length === 10 ? { year: "numeric" } : {}) }))));
  }
  for (const a of p.addresses) about.push(el("div", { class: "ct-field" }, el("span", { class: "ct-label" }, "Address"), el("span", {}, a)));
  if (p.note) about.push(el("p", { class: "ct-description" }, p.note));
  // Monica's side: their notes (and what Monica knows of them).
  const notes = el("section", { class: "ct-section" }, el("h2", {}, "Notes"));
  if (!p.monicaOn) {
    const go = el("button", { type: "button", class: "mu-button secondary" }, "Connect Monica");
    go.addEventListener("click", () => ctShow({ kind: "connect" }));
    notes.append(el("p", { class: "vd-dim" }, "Notes about people are kept in Monica, a personal CRM."), go);
  } else {
    const box = el("textarea", { class: "field-input ct-note-input", rows: "3", placeholder: "A note: what you talked about, what to remember…" });
    const add = el("button", { type: "button", class: "mu-button primary" }, "Add note");
    add.addEventListener("click", async () => {
      if (!box.value.trim()) return box.focus();
      add.disabled = true;
      const got = await ctPost("card-note-add", { id, body: box.value.trim() });
      add.disabled = false;
      if (!got?.ok) return toast(got?.error || "That didn't work.");
      ctShow({ kind: "person", id }, true);
    });
    if (p.monica?.description) notes.append(el("p", { class: "ct-description" }, p.monica.description));
    notes.append(box, el("div", { class: "ct-add-row" }, add));
    if (!p.monica) notes.append(el("p", { class: "vd-dim" }, p.monicaError || "Not in Monica yet: the first note, or anything from Add, puts them there."));
    for (const n of p.monica?.notes || []) {
      const x = el("button", { type: "button", class: "ct-x", "aria-label": "Delete this note" }, svg(CT_ICONS.close));
      x.addEventListener("click", async () => {
        if (!await confirmDialog({ title: "Delete this note?", body: n.body.slice(0, 140), button: "Delete", destructive: true })) return;
        const got = await ctPost("note-delete", { id: String(p.monica.id), noteId: n.id });
        if (!got?.ok) return toast(got?.error || "That didn't work.");
        ctShow({ kind: "person", id }, true);
      });
      notes.append(el("div", { class: "ct-note" }, el("div", { class: "ct-note-top" }, el("span", { class: "vd-dim" }, n.at), x), el("p", {}, n.body)));
    }
  }
  const more = cmParts(p, { card: true, known: Boolean(p.monica) }), chats = cwPerson(p.id);
  page.replaceChildren(el("header", { class: "mu-head ct-head" }, cfAvatar(p), el("div", {}, el("h1", {}, p.name), sub ? el("p", { class: "vd-dim" }, sub) : ""),
    el("div", { class: "ct-actions" }, p.monicaOn ? cmAddButton() : "", edit, del)),
  el("section", { class: "ct-section" }, el("h2", {}, "Reach them"), ...(reach.length ? reach : [el("p", { class: "vd-dim cm-none" }, "No number or email yet: Edit adds them.")]), more.reach),
  el("section", { class: "ct-section", ...(about.length ? {} : { hidden: "" }) }, el("h2", {}, "About"), ...about, more.about), more.ahead, more.family, more.past,
  ctOver(p, chats), cwSection(p, chats), ctTogether(p, p.emails.map((f) => f.value), chats), personMore(p), el("section", { class: "ct-section" }, el("h2", {}, "Linked"), lkSection(lkPerson(p), { title: false })), more.life, more.gifts, more.files, notes, more.say);
  cmLoad(more);
}

// New or edit: names, company, numbers and emails (with their labels),
// birthday and a note; the rest of the card is kept as it is.
async function ctCardEdit(page, id) {
  const p = id ? (ct.person?.id === id ? ct.person : await ctGet(`card?id=${id}`).catch(() => null)) : null;
  if (id && !p) { page.append(el("div", { class: "mu-empty" }, el("p", {}, "Couldn't open them."))); return; }
  const field = (label, input) => el("label", { class: "ct-edit-field" }, el("span", { class: "ct-label" }, label), input);
  const input = (value = "", attrs = {}) => el("input", { class: "field-input", type: "text", value, ...attrs });
  const fill = ct.view.fill || {}; // from a mail: who wrote it (mail-keep.js)
  const first = input(p?.first || fill.first || "", { maxlength: "100" }), last = input(p?.last || fill.last || "", { maxlength: "100" });
  const nick = input(p?.nickname || "", { maxlength: "100" }), company = input(p?.company || "", { maxlength: "200" }), job = input(p?.job || "", { maxlength: "200" });
  const bday = input(p?.birthday || "", { placeholder: "YYYY-MM-DD, or MM-DD", inputmode: "numeric" });
  const note = el("textarea", { class: "field-input", rows: "3", maxlength: "5000" }, p?.note || "");
  // A list of numbers (or emails): a label and a value a row, + adds one.
  const rows = (items, types, placeholder, kind) => {
    const box = el("div", { class: "ct-multi" });
    const add = (item = { type: types[0][0], value: "" }) => {
      const known = types.some(([k]) => k === item.type);
      const type = el("select", { class: "field-input ct-kind" }, ...types.map(([k, label]) => el("option", { value: k }, label)), ...(known ? [] : [el("option", { value: item.type }, item.type)]));
      type.value = item.type;
      const value = el("input", { class: "field-input", type: kind, value: item.value, placeholder });
      const x = el("button", { type: "button", class: "ct-x", "aria-label": "Remove" }, svg(CT_ICONS.close));
      const row = el("div", { class: "ct-multi-row" }, type, value, x);
      x.addEventListener("click", () => row.remove());
      box.insertBefore(row, more);
    };
    const more = el("button", { type: "button", class: "mu-button secondary ct-more-button" }, svg(CT_ICONS.plus), kind === "tel" ? "Add a number" : "Add an email");
    more.addEventListener("click", () => add());
    box.append(more);
    for (const item of items) add(item);
    box.read = () => [...box.querySelectorAll(".ct-multi-row")].map((r) => ({ type: r.querySelector("select").value, value: r.querySelector("input").value.trim() })).filter((x) => x.value);
    return box;
  };
  const phones = rows(p?.phones || [{ type: "mobile", value: "" }], CT_PHONE_TYPES, "+41 79 123 45 67", "tel");
  const emails = rows([...(p?.emails || []), ...(fill.email ? [{ type: CT_EMAIL_TYPES[0][0], value: fill.email }] : [])], CT_EMAIL_TYPES, "name@example.com", "email");
  const save = el("button", { type: "submit", class: "mu-button primary" }, id ? "Save" : "Add");
  const cancel = el("button", { type: "button", class: "mu-button secondary" }, "Cancel");
  cancel.addEventListener("click", () => ctShow(id ? { kind: "person", id } : { kind: "home" }));
  const form = el("form", { class: "ct-edit" }, field("First name", first), field("Last name", last), field("Nickname", nick), field("Company", company), field("Job title", job),
    field("Phone", phones), field("Email", emails), field("Birthday", bday), field("Note", note), el("div", { class: "ct-add-row" }, cancel, save));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    save.disabled = true;
    const got = await ctPost("card-save", { id, first: first.value, last: last.value, nickname: nick.value, company: company.value, job: job.value,
      phones: phones.read(), emails: emails.read(), birthday: bday.value.trim(), note: note.value });
    save.disabled = false;
    if (!got?.ok) return toast(got?.error || "That didn't work.");
    toast(id ? "Saved: your phone has it too." : `${(first.value || company.value).trim()}: added.`);
    await ctLoadList();
    ctShow({ kind: "person", id: got.id || id });
  });
  page.append(el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, id ? `Edit ${p.name}` : "New contact"))), form);
  first.focus();
}
