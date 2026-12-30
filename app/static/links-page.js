// Links: everything you've linked across your apps (links.js), by subject. A
// subject is a note with three links or more: a course, a job, an application.
// Its page has what's coming up, what's to do, and its notes, papers, emails,
// people and photos, also those linked to its events and tasks. All of them
// are in the list, to search and unlink.
// Uses $, el, svg, api, toast, openMenu, confirmDialog, links.js, bigEvents,
// calGoTo, tkGoTo, rdButton, gaThumb, tdLine, tdTile, tdTime, tdYmd, tdDays,
// winLoad, winSave, registerWindow, openWindow, closeWindow, toggleWindow.
"use strict";

const LP_ICONS = { back: ["m15 18-6-6 6-6"], close: ["M18 6 6 18", "M6 6l12 12"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
// One colour a kind, always the same one. The chips say which is which.
const LP_COLOURS = { event: "#338ced", person: "#e76624", photo: "#00a888", document: "#d28e05", file: "#e24d8b", task: "#0aac23", note: "#9887ef", mail: "#eb6263" };
const LP_MANY = { event: "Events", person: "Contacts", photo: "Photos", document: "Documents", file: "Files", task: "Tasks", note: "Notes", mail: "Emails" };
const LP_VIEWS = { subjects: "Subjects", list: "List" };
const LP_SUBJECT = 3; // links a note has to have
const LP_AHEAD = 60, LP_SOON = 30; // days looked ahead, and for a subject to be among the first
const lp = { links: [], things: new Map(), off: new Set(), view: "subjects", subject: null, q: "", events: null, tasks: [], built: false };
const lpKey = (t) => `${t.kind}|${t.key}`;

function openLinks() {
  lpBuild();
  openWindow("links");
  lpLoad();
}
function toggleLinks() { toggleWindow("links", openLinks); }
function closeLinks() { closeWindow("links"); }

function lpBuild() {
  if (lp.built) return;
  lp.built = true;
  const kept = winLoad("adleros.links", {});
  lp.view = LP_VIEWS[kept.view] ? kept.view : "subjects";
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Links" }, svg(LP_ICONS.close));
  close.addEventListener("click", closeLinks);
  document.body.insertBefore(el("section", { id: "links", class: "sheet music-app links-app", "aria-label": "Links", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("main", { class: "td-main lp-main", id: "lp-main", tabindex: "-1" })), $("modal"));
  registerWindow("links", { title: "Links", close: closeLinks, hide: closeLinks, dock: "links", size: [980, 720] });
}

// Every link, and each thing with what it's linked to (Your Year's chapters too).
function lpTake(links) {
  lp.links = links;
  lp.things = new Map();
  for (const l of links) for (const [me, other] of [[l.a, l.b], [l.b, l.a]]) {
    const at = lp.things.get(lpKey(me)) || { ...me, to: [] };
    at.to.push({ ...other, link: l.id });
    lp.things.set(lpKey(me), at);
  }
}

async function lpLoad() {
  try { lpTake((await lkGet("/api/links/all")).links); }
  catch (e) { $("lp-main").replaceChildren(el("p", { class: "td-none" }, e.message)); return; }
  if (!lp.events) $("lp-main").replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  const [events, tasks] = await Promise.all([bigEvents(LP_AHEAD).catch(() => null), lkGet(`/api/tasks/due?${new URLSearchParams({ until: tdYmd(tdDays(366)), tz: lkZone() })}`).catch(() => ({ tasks: [] }))]);
  lp.away = !events;
  lp.events = new Map();
  for (const e of events || []) if (!lp.events.has(lkEvent(e).key)) lp.events.set(lkEvent(e).key, e); // when it's next
  lp.tasks = tasks.tasks;
  lpDraw();
}

const lpShown = () => [...lp.things.values()].filter((t) => !lp.off.has(t.kind));

function lpDraw() {
  const main = $("lp-main"), body = el("div", { class: `lp-body ${lp.view}` });
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(LP_ICONS.more));
  const matched = lp.links.filter((l) => l.role === "matched").length;
  more.addEventListener("click", () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [{ label: "Look again", run: lpLoad }, ...(matched ? [{ label: `Remove the ${matched} matched for you…`, destructive: true, run: () => lpUnmatch(matched) }] : [])]); });
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show as" }, ...Object.entries(LP_VIEWS).map(([id, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(lp.view === id) }, name);
    b.addEventListener("click", () => { lp.view = id; lp.subject = null; winSave("adleros.links", { view: id }); lpDraw(); });
    return b;
  }));
  const s = (n, one, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
  const subject = lp.view === "subjects" && lp.subject && lp.things.get(lp.subject), back = el("button", { type: "button", class: "mu-icon", title: "All subjects", "aria-label": "All subjects" }, svg(LP_ICONS.back));
  back.addEventListener("click", () => { lp.subject = null; lpDraw(); });
  main.replaceChildren(el("header", { class: "td-head" }, subject ? back : "", el("div", {}, el("p", {}, subject ? s(subject.to.length, "link") : `${s(lp.links.length, "link")} between ${s(lp.things.size, "thing")}`), el("h1", { dir: "auto" }, subject ? subject.title : "Links")), views, more), body);
  if (subject) return lpSubject(body, subject);
  if (!lp.links.length) return body.replaceChildren(el("p", { class: "td-none" }, "Nothing's linked yet. Use Linked on an event, a contact, a task or a document, or Links… in the menu of a note, a file, a photo or an email."));
  if (lp.view === "list") { body.before(lpChips()); lpList(body); } else lpSubjects(body);
}

// Which kinds are shown: a click hides one or brings it back.
function lpChips() {
  const count = {};
  for (const t of lp.things.values()) count[t.kind] = (count[t.kind] || 0) + 1;
  return el("div", { class: "lp-chips", role: "group", "aria-label": "Kinds" }, ...Object.keys(LP_COLOURS).filter((k) => count[k]).map((k) => {
    const b = el("button", { type: "button", "aria-pressed": String(!lp.off.has(k)) }, el("i", { style: `background: ${LP_COLOURS[k]}` }), `${LP_MANY[k]} ${count[k]}`);
    b.addEventListener("click", () => { if (!lp.off.delete(k)) lp.off.add(k); lpDraw(); });
    return b;
  }));
}

// ------------------------------------------------------------ subjects

// A note with only what a bigger one already has (a professor's, inside the
// course's) is part of that one, not a subject by itself.
function lpHubs() {
  const all = [...lp.things.values()].filter((t) => t.kind === "note" && t.to.length >= LP_SUBJECT).sort((a, b) => b.to.length - a.to.length), hubs = [];
  for (const t of all) if (!hubs.some((h) => { const has = new Set([lpKey(h), ...h.to.map(lpKey)]); return t.to.every((o) => has.has(lpKey(o))); })) hubs.push(t);
  return hubs;
}

// Everything about it: its own links, then what its events and tasks are
// linked to. own: the link it has itself, which can be taken away.
function lpAbout(t) {
  const found = new Map(t.to.map((o) => [lpKey(o), { ...o, own: o.link }]));
  for (const o of t.to) if (o.kind === "event" || o.kind === "task") for (const far of lp.things.get(lpKey(o))?.to || []) if (lpKey(far) !== lpKey(t) && !found.has(lpKey(far))) found.set(lpKey(far), { ...far, via: o.title });
  return [...found.values()];
}

// Its events and tasks that have a day, the next first; late tasks on top.
function lpAhead(things) {
  return things.map((o) => {
    if (o.kind === "event") { const e = lp.events.get(o.key); return e && { o, e, at: e.at }; }
    if (o.kind === "task") { const task = lp.tasks.find((x) => String(x.id) === o.key); return task && { o, task, at: new Date(task.due) }; }
    return null;
  }).filter(Boolean).sort((a, b) => a.at - b.at);
}
const lpDays = (at) => Math.round((new Date(at).setHours(0, 0, 0, 0) - new Date().setHours(0, 0, 0, 0)) / 86400000);
const lpWhen = (at) => { const n = lpDays(at); return n < 0 ? "Late" : n === 0 ? "Today" : n === 1 ? "Tomorrow" : `In ${n} days`; };
const lpDate = (x) => { const day = x.at.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" }); return x.task ? `Due ${day}` : x.e.allDay ? day : `${day}, ${tdTime(x.at)}`; };

function lpSubjects(body) {
  const hubs = lpHubs().map((t) => ({ t, ahead: lpAhead(lpAbout(t)) })), soon = hubs.filter((h) => h.ahead.length && lpDays(h.ahead[0].at) <= LP_SOON).sort((a, b) => a.ahead[0].at - b.ahead[0].at), rest = hubs.filter((h) => !soon.includes(h));
  const card = ({ t, ahead }) => {
    const b = el("button", { type: "button", class: "td-part lp-subject" }, el("b", { dir: "auto" }, t.title), ...ahead.slice(0, 2).map((x) => el("span", { class: "lp-next" }, el("span", { dir: "auto" }, x.o.title), el("i", {}, lpWhen(x.at)))), ahead.length ? "" : el("small", {}, `${t.to.length} links`));
    b.addEventListener("click", () => { lp.subject = lpKey(t); lpDraw(); });
    return b;
  };
  const part = (name, list) => (list.length ? [el("h2", { class: "lp-name" }, name), el("div", { class: "lp-cards" }, ...list.map(card))] : []);
  body.append(...(lp.away ? [el("p", { class: "td-none" }, "Your calendar didn't answer, so events have no dates now.")] : []), ...part("Coming up", soon), ...part(soon.length ? "The rest" : "Subjects", rest),
    ...(hubs.length ? [] : [el("p", { class: "td-none" }, "A note with three links or more shows up here as a subject. Link a course's or a project's note to its events, papers and emails.")]));
  const bare = [...lp.events.values()].filter((e) => lpDays(e.at) <= 14 && !(e.href || "").includes("/adleros-birthdays/") && !lp.things.has(lpKey(lkEvent(e)))).slice(0, 8);
  if (bare.length) body.append(el("h2", { class: "lp-name" }, "In the next two weeks, with nothing linked"), el("section", { class: "td-part" }, ...bare.map((e) => tdLine({ title: e.title || "(No title)", sub: lpDate({ e, at: e.at }), side: "Link…", run: () => lkPick(lkEvent(e), lpLoad) }))));
}

function lpSubject(body, t) {
  const things = lpAbout(t), ahead = lpAhead(things), dated = new Set(ahead.map((x) => lpKey(x.o))), of = (...kinds) => things.filter((o) => kinds.includes(o.kind) && !dated.has(lpKey(o)));
  const row = (o, side = o.via ? `With ${o.via}` : "") => lkRow(o, { side, run: () => lkOpen(o), remove: o.own ? async () => { if (await lkSend({ do: "remove", id: o.own })) lpLoad(); } : null });
  const part = (name, rows, cls = "") => (rows.length ? [el("section", { class: `td-part ${cls}` }, el("h2", { class: "lp-name" }, name), ...rows)] : []);
  const open = el("button", { type: "button", class: "chip-button" }, "Open the note"), link = el("button", { type: "button", class: "chip-button secondary" }, "Link something…"), next = ahead.find((x) => x.e);
  open.addEventListener("click", () => lkOpen(t));
  link.addEventListener("click", () => lkPick({ kind: t.kind, key: t.key, title: t.title, at: t.at }, lpLoad));
  const photos = of("photo"), shown = photos.slice(0, 24), before = of("event");
  body.append(el("div", { class: "lp-do" }, open, link), el("div", { class: "lp-parts" },
    ...part("Coming up", [...ahead.slice(0, 12).map((x) => tdLine({ title: x.o.title, sub: lpDate(x), side: lpWhen(x.at), cls: lpDays(x.at) < 0 ? "late" : "", run: () => (x.e ? calGoTo(x.e) : tkGoTo(x.task)) })), ...(next ? [rdButton(next.e)] : [])], "lp-ahead"),
    ...part("Tasks without a day, or done", of("task").map((o) => row(o))), ...part("Notes", of("note").map((o) => row(o))), ...part("Papers and files", of("document", "file").map((o) => row(o))),
    ...part("Emails", of("mail").map((o) => row(o))), ...part("People", of("person").map((o) => row(o)))),
  ...part(photos.length > shown.length ? `Photos (${shown.length} of ${photos.length})` : "Photos", shown.length ? [el("div", { class: "td-tiles photos" }, ...shown.map((o) => tdTile({ art: () => el("img", { src: gaThumb(o.key), alt: "", loading: "lazy" }), title: o.via || o.title, run: () => lkOpen(o) })))] : []),
  ...(before.length ? [el("details", { class: "td-part lp-thing" }, el("summary", {}, el("span", { class: "lk-words" }, el("b", {}, lp.away ? "Events" : "Other events")), el("span", { class: "td-side" }, String(before.length))), ...before.map((o) => row(o)))] : []));
}

function lpList(body) {
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: "Search your links", "aria-label": "Search your links", spellcheck: "false", value: lp.q });
  const list = el("div", { class: "lp-things" });
  const draw = () => {
    const words = lp.q.toLowerCase().split(/\s+/).filter(Boolean), says = (t) => words.every((w) => (t.title || "").toLowerCase().includes(w));
    const found = lpShown().map((t) => ({ t, to: t.to.filter((o) => !lp.off.has(o.kind) && (says(t) || says(o))) })).filter((x) => x.to.length)
      .sort((a, b) => says(b.t) - says(a.t) || b.to.length - a.to.length || (a.t.title || "").localeCompare(b.t.title || ""));
    list.replaceChildren(...found.slice(0, 150).map(({ t, to }) => {
      const box = el("details", { class: "td-part lp-thing", ...(words.length && found.length < 6 ? { open: "" } : {}) },
        el("summary", {}, el("img", { src: `/api/dock-icon/${LK_KINDS[t.kind].icon}`, alt: "" }), el("span", { class: "lk-words" }, el("b", { dir: "auto" }, t.title || LK_KINDS[t.kind].name), el("small", {}, LK_KINDS[t.kind].name)), el("span", { class: "td-side" }, String(to.length))));
      const fill = () => {
        if (!box.open || box.querySelector(".lk-row, .lp-open")) return;
        const open = el("button", { type: "button", class: "lk-add lp-open" }, "Open it");
        open.addEventListener("click", () => lkOpen(t));
        box.append(...to.map((o) => lkRow(o, { run: () => lkOpen(o), remove: async () => { if (await lkSend({ do: "remove", id: o.link })) lpLoad(); } })), open);
      };
      box.addEventListener("toggle", fill);
      fill();
      return box;
    }), found.length > 150 ? el("p", { class: "td-none" }, `And ${found.length - 150} more. Search to narrow it down.`) : found.length ? "" : el("p", { class: "td-none" }, "Nothing found."));
  };
  find.addEventListener("input", () => { lp.q = find.value.trim(); draw(); });
  body.append(find, list);
  draw();
}

async function lpUnmatch(n) {
  if (!(await confirmDialog({ title: `Remove ${n} ${n === 1 ? "link" : "links"}?`, body: "Only what was matched for you. The links you made stay, and nothing in your apps changes.", button: "Remove", destructive: true }))) return;
  if (await lkSend({ do: "unmatch" })) lpLoad();
}
