// "Connect to…", for every kind of thing in every app: in its menu (lkItem),
// on its page (lkSection), and the one dialog behind both (lkDialog): what it's
// linked to already, what shares its day first, and a search over all your apps.
// LK_MAKE has what makes a thing of each app's own rows, with the key the
// register (app/register) knows it by, so a link opens from both its ends. A
// new kind needs a line in LK_KINDS (links.js) and here, and lkItem or lkItems
// in its menu: tests/pages/connect.test.mjs fails without.
// Uses el, api, toast, openModal, closeModal, LK_KINDS, lkGet, lkSend, lkUnlink,
// lkEnd, lkRow, lkOpen, lkZone, arCan, arAsk, arItem, arFold, arDay, arApps.
"use strict";

// ---------------------------------------------------------- what each app has

const lkMade = (kind, key, title, more = {}) => ({ kind, key: String(key), title: title || LK_KINDS[kind].name, at: {}, ...more });
const LK_MAKE = {
  event: lkEvent, task: lkTask, person: lkPerson, note: lkNote, file: lkFile, mail: lkMail, document: lkDocument, photo: lkPhoto, place: lkPlace, trip: lkTrip, page: lkPage, repo: lkRepo, issue: lkIssue, torrent: lkTorrent, chat: lkChat,
  call: (r, name = "") => lkMade("call", `${Math.floor(r.at / 1000)}|${String(r.number).slice(0, 60)}`, `Call with ${name || r.name || r.number}`, { day: lkDay(r.at) }),
  alarm: (a) => lkMade("alarm", a.id, a.label || "Alarm"),
  device: (d) => lkMade("device", d.id, d.name),
  entry: (e) => lkMade("entry", e.path, [e.part?.name, jrTitle(e)].filter(Boolean).join(", ")),
  song: (s) => lkMade("song", s.id, s.title),
  album: (a) => lkMade("album", a.key, a.title),
  playlist: (p) => lkMade("playlist", p.id, p.name),
  episode: (show, e) => lkMade("episode", `${show}|${e.ep}`, e.title, { at: { show } }),
  audiobook: (b) => lkMade("audiobook", b.id, b.title),
  book: (b) => lkMade("book", b.id, b.title),
  // An episode is its series: that's what has a page in Videos.
  film: (v) => (v.type === "episode" && v.seriesId ? LK_MAKE.series({ id: v.seriesId, name: v.series }) : lkMade("film", v.id, v.name)),
  series: (v) => lkMade("series", v.id, v.name),
  recording: (r) => lkMade("recording", r.id, r.title, { day: lkDay(r.start) }),
  article: (e) => lkMade("article", e.id, e.title, { at: e.url && e.url.length <= 1000 ? { url: e.url } : {} }),
  feed: (f) => lkMade("feed", f.id, f.title),
  memo: (m) => lkMade("memo", vmPath(m), m.name.replace(/\.\w+$/, "")),
  recipe: (r) => lkMade("recipe", r.slug, r.name),
  meal: (p) => lkMade("meal", p.id, p.title, { day: p.day }),
  mood: (e) => lkMade("mood", e.id, `Mood, ${new Date(e.at).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })}`, { day: lkDay(e.at) }),
  syncfolder: (f) => lkMade("syncfolder", f.id, f.name),
  syncdevice: (d) => lkMade("syncdevice", d.id, d.name),
};

// The menu's words. of: the thing, or a function that finds it out (a mail's ID).
// lkItems adds "Around this", for what has no page of its own that shows it.
const lkItem = (of) => ({ label: "Connect to…", run: async () => lkDialog(typeof of === "function" ? await of() : of) });
const lkItems = (of) => [lkItem(of), ...(typeof of === "function" || arCan(of) ? [arItem(of)] : []), ...twItems(of)];

// ---------------------------------------------------------- on a thing's page

// "Linked" for a thing's page: what it's linked to, a button for more, and
// "Around this", closed. of: the thing, or a function that finds it out when
// it's needed. seen: nothing is asked until it's on the screen.
function lkSection(of, { title = true, seen = typeof of === "function" } = {}) {
  const list = el("div", { class: "lk-list" }), add = el("button", { type: "button", class: "lk-add" }, "+ Connect to…");
  let known = typeof of === "function" ? null : of;
  const thing = async (quiet = false) => (known ||= await of(quiet));
  const draw = async () => { const me = await thing(true); if (me) await lkLinked(me, list, draw); };
  add.addEventListener("click", async () => { const me = await thing(); if (me) lkDialog(me, draw); });
  const node = el("section", { class: "lk", "aria-label": "Linked" }, title ? el("h3", { class: "lk-title" }, "Linked") : "", list, add, typeof of === "function" || arCan(of) ? arFold(() => thing(), draw) : "");
  if (seen) lkSeen(node, draw); else draw();
  return node;
}
// Runs it once, when the node comes into view.
function lkSeen(node, run) {
  const watch = new IntersectionObserver((all) => { if (all.some((e) => e.isIntersecting)) { watch.disconnect(); run(); } });
  watch.observe(node);
}
// What a thing is linked to, as rows in a list. Gives their keys.
async function lkLinked(me, list, again) {
  try {
    const { links } = await lkGet(`/api/links?${new URLSearchParams({ kind: me.kind, key: me.key })}`);
    list.replaceChildren(...links.map((l) => lkRow(l, { run: () => { closeModal(); lkOpen(l); }, remove: () => lkUnlink(l.id, me, l, again) })));
    return new Set(links.map(lkId));
  } catch (e) { list.replaceChildren(el("p", { class: "lk-none" }, e.message)); return new Set(); }
}
const lkId = (t) => `${t.kind} ${t.key}`;

// ---------------------------------------------------------- the dialog

// The apps are asked in three questions, so that what's quick is there first.
const LK_QUICK = ["calendar", "contacts", "tasks", "trips", "luna", "journal", "places", "mood", "phone", "clock", "voice-memos", "web", "chats"];
const LK_NEXT = ["documents", "gallery", "code", "recipes", "news", "books", "torrents", "hass", "sync", "iptv"];
const lkGroups = () => { const every = [...new Set(Object.values(LK_KINDS).map((k) => k.icon))]; return [LK_QUICK, LK_NEXT, every.filter((a) => !LK_QUICK.includes(a) && !LK_NEXT.includes(a))]; };

// Makes one, and says so with a moment to take it back. then: after either.
async function lkLink(me, other, then) {
  const made = await lkSend({ do: "add", a: lkEnd(me), b: lkEnd(other) });
  if (!made) return false;
  if (made.new) toast(`Linked to ${other.title}.`, { label: "Undo", run: async () => { if (await lkSend({ do: "remove", id: made.id })) then?.(); } });
  else toast(`Already linked to ${other.title}.`);
  then?.();
  return true;
}

// The one dialog. thing: what's connected. then: after each change.
function lkDialog(thing, then = null) {
  if (!thing) return;
  const input = el("input", { class: "field-input wide-input", type: "search", placeholder: "Search all your apps", spellcheck: "false", autocomplete: "off", "aria-label": "Look for what to connect it to" });
  const kind = el("select", { class: "field-input", "aria-label": "Only one kind of thing" }, el("option", { value: "" }, "Everything"), ...Object.entries(LK_KINDS).sort((a, b) => a[1].name.localeCompare(b[1].name)).map(([id, k]) => el("option", { value: id }, k.name)));
  const linked = el("div", { class: "lk-list" }), had = el("div", {}, el("h3", { class: "lk-title" }, "Linked already"), linked), results = el("div", { class: "lk-results", "aria-live": "polite" }), done = el("button", { type: "button", class: "button-secondary" }, "Done");
  let timer = null, asked = 0, have = new Set(), near = null;
  const redraw = async () => {
    have = await lkLinked(thing, linked, changed);
    had.hidden = !linked.childNodes.length;
    for (const row of results.querySelectorAll("[data-thing]")) row.hidden = have.has(row.dataset.thing);
  };
  const changed = () => { redraw(); then?.(); };
  const row = (t, side) => { const r = lkRow(t, { side, run: () => lkLink(thing, t, changed), open: "Connect it" }); r.dataset.thing = lkId(t); r.hidden = have.has(lkId(t)); return r; };
  const note = (words) => el("p", { class: "lk-none", role: "status" }, words);
  // Before anything is typed: what shares its day, its place or its people.
  const offer = async () => {
    const ask = ++asked;
    if (!arCan(thing)) return results.replaceChildren();
    results.replaceChildren(note("Looking for what shares its day…"));
    near ||= arAsk(thing, { each: 2 }).catch(() => null);
    const got = await near;
    if (ask !== asked) return;
    const rows = (got?.items || []).map((t) => row(t, `${LK_KINDS[t.kind].name}, ${arLower(t.says)}`));
    results.replaceChildren(...(rows.length ? [el("h3", { class: "lk-title" }, "Around it"), ...rows] : []));
  };
  const look = async () => {
    const q = input.value.trim();
    if (q.length < 2) return offer();
    const ask = ++asked, groups = kind.value ? [[]] : lkGroups(), parts = groups.map(() => el("div", {})), says = note("Looking…"), away = [];
    results.replaceChildren(...parts, says);
    await Promise.all(groups.map(async (apps, i) => {
      const got = await lkGet(`/api/connect/find?${new URLSearchParams({ q, tz: lkZone(), ...(kind.value ? { kind: kind.value } : { apps: apps.join(",") }) })}`).catch(() => null);
      if (ask !== asked) return;
      if (!got) return away.push(...(kind.value ? [LK_KINDS[kind.value].icon] : apps));
      away.push(...got.away);
      parts[i].replaceChildren(...got.items.filter((t) => lkId(t) !== lkId(thing)).map((t) => row(t, [LK_KINDS[t.kind].name, t.kind !== "note" && arDay(t.start), t.about].filter(Boolean).join(", "))));
    }));
    if (ask !== asked) return;
    says.textContent = [results.querySelector(".lk-row") ? "" : "Nothing found.", away.length ? arApps(away) : ""].filter(Boolean).join(" ");
  };
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(look, 350); });
  kind.addEventListener("change", () => { clearTimeout(timer); look(); });
  done.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Connect to" }, el("h2", { dir: "auto" }, `Connect “${thing.title}” to`), el("div", { class: "lk-look" }, input, kind), results, had, el("div", { class: "dialog-actions" }, done)));
  input.focus();
  redraw();
  offer();
}
const lkPick = lkDialog; // as Overview's Links calls it
