// Links between things in your apps: a mail on a task, a note on a lecture,
// a paper on a person. "Linked" is on a thing's own page (an event, a task, a
// person, a mail, a document), and "Links…" in its menu; a link shows at both
// its ends, and a click opens the other one in its app.
// A thing is {kind, key, title, at}: at is what its app needs to open it.
// Uses el, svg, api, toast, openModal, closeModal, showLock, openInside,
// docShow, openDocuments, gaOpen, openEntry, tdLine's look (css/today.css).
"use strict";

const LK_KINDS = {
  person: { icon: "contacts", name: "Contact" }, event: { icon: "calendar", name: "Event" }, task: { icon: "tasks", name: "Task" }, note: { icon: "luna", name: "Note" },
  mail: { icon: "mail", name: "Email" }, document: { icon: "documents", name: "Document" }, photo: { icon: "gallery", name: "Photo" }, place: { icon: "places", name: "Place" }, trip: { icon: "trips", name: "Trip" }, file: { icon: "files", name: "File" }, page: { icon: "web", name: "Web page" }, repo: { icon: "code", name: "Repository" }, issue: { icon: "code", name: "Issue" }, torrent: { icon: "torrents", name: "Torrent" },
  call: { icon: "phone", name: "Call" }, alarm: { icon: "clock", name: "Alarm" }, device: { icon: "hass", name: "Device" }, entry: { icon: "journal", name: "Journal" },
  song: { icon: "music", name: "Song" }, album: { icon: "music", name: "Album" }, playlist: { icon: "music", name: "Playlist" }, episode: { icon: "podcasts", name: "Episode" }, audiobook: { icon: "podcasts", name: "Audiobook" }, book: { icon: "books", name: "Book" },
  film: { icon: "videos", name: "Film" }, series: { icon: "videos", name: "Series" }, recording: { icon: "iptv", name: "Recording" }, article: { icon: "news", name: "Article" }, feed: { icon: "news", name: "Feed" }, memo: { icon: "voice-memos", name: "Voice memo" },
  recipe: { icon: "recipes", name: "Recipe" }, meal: { icon: "recipes", name: "Meal" }, mood: { icon: "mood", name: "Mood" }, syncfolder: { icon: "sync", name: "Synced folder" }, syncdevice: { icon: "sync", name: "Sync device" }, chat: { icon: "chats", name: "Chat" },
};
const lkZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
const lkName = (path) => path.split("/").pop();

// What each app calls its things, as a thing to link.
const lkEvent = (e) => ({ kind: "event", key: e.uid || e.id.slice(0, e.id.lastIndexOf("|")), title: e.title || "(No title)", at: {} });
const lkTask = (t) => ({ kind: "task", key: String(t.id), title: t.title, at: { project: String(t.project ?? "") } });
// number: Monica's people have one, an address book's cards don't.
const lkPerson = (p) => ({ kind: "person", key: String(p.id), title: p.name, at: typeof p.id === "number" ? { number: "1" } : {} });
const lkNote = (path) => ({ kind: "note", key: path, title: lkName(path).replace(/\.md$/i, ""), at: {} });
const lkFile = (path, kind = "") => (/\.md$/i.test(path) ? lkNote(path) : { kind: "file", key: path, title: lkName(path), at: { kind } });
const lkDocument = (d) => ({ kind: "document", key: String(d.id), title: d.title || `Document ${d.id}`, at: {} });
const lkPlace = (p) => ({ kind: "place", key: String(p.id), title: p.says, at: {} });
const lkTrip = (t) => ({ kind: "trip", key: t.id, title: t.title, at: {} });
const lkPage = (p) => ({ kind: "page", key: p.url, title: p.title || p.url, at: {} });
const lkRepo = (r) => ({ kind: "repo", key: r.name, title: r.name.split("/")[1], at: {} });
// A pull request too: Gitea counts both together.
const lkIssue = (i) => ({ kind: "issue", key: `${i.repo}#${i.n}`, title: i.title, at: {} });
const lkTorrent = (t) => ({ kind: "torrent", key: t.id, title: t.name, at: {} });
const lkChat = (c) => ({ kind: "chat", key: c.id, title: c.name, at: {} });
const lkPhoto = (id, name) => ({ kind: "photo", key: id, title: name || "A photo", at: {} });
// A mail's number changes when it's moved: its Message-ID is what it's known by.
async function lkMail(m) {
  const { status, body } = await api(`/api/links/mail-id?${new URLSearchParams({ account: m.account, folder: m.folder, validity: m.validity, uid: m.uid })}`).catch(() => ({ status: 0 }));
  if (status !== 200 || !body.id) { toast(body?.error || "This message can't be linked: it has no ID of its own."); return null; }
  return { kind: "mail", key: `${m.account}|${body.id}`, title: m.subject || "(no subject)", at: { folder: m.folder } };
}

async function lkGet(path) {
  const { status, body } = await api(path).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) throw new Error(body?.error || "adlerOS's server didn't answer.");
  return body;
}
async function lkSend(what) {
  const { status, body } = await api("/api/links/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) toast(body?.error || "adlerOS's server didn't answer.");
  return status === 200 && body;
}

// Takes a link away, with a moment to bring it back. me, t: its two ends.
async function lkUnlink(id, me, t, then) {
  if (!await lkSend({ do: "remove", id })) return;
  toast(`${me.title || "It"} and ${t.title || "that"} aren't linked any more.`, { label: "Undo", run: async () => { if (await lkSend({ do: "add", a: lkEnd(me), b: lkEnd(t) })) then?.(); } });
  then?.();
}
const lkEnd = ({ kind, key, title, at }) => ({ kind, key, title, at: at || {} });
// The menu's words for a thing that can be linked. of: the thing, or a function
// that finds it out (a mail's ID).
const lkItem = (of) => ({ label: "Links…", run: async () => lkDialog(typeof of === "function" ? await of() : of) });

// The thing itself, in its app.
// Where an app has no page for one of its things, the app opens where it is.
const lkVideo = async (t) => { if (t.key.startsWith("l:")) return openEntry({ name: lkName(t.key), dir: false, kind: "video", size: 0 }, t.key.slice(2)); await openVideos(); vdShow({ kind: "item", id: t.key }); };
const lkShow = async (id) => { await openPodcasts(); if (!pc.byId.has(id)) throw new Error("That isn't in Podcasts any more."); pcShow({ kind: "item", id }); };
const LK_OPEN = {
  call: () => openPhone("recents"), alarm: () => openClock("alarms"), device: () => openHass(), entry: (t) => openJournalAt(t.key),
  song: async (t) => { await openMusic(); const s = music.songs.get(t.key); if (!s) throw new Error("That song isn't in your library any more."); musicShow({ kind: "album", key: musicAlbumKey(s) }); },
  album: async (t) => { await openMusic(); musicShow({ kind: "album", key: t.key }); }, playlist: async (t) => { await openMusic(); musicShow({ kind: "playlist", key: t.key }); },
  episode: (t) => lkShow(t.at.show || t.key.split("|")[0]), audiobook: (t) => lkShow(t.key),
  book: async (t) => { await openBooks(); if (!bkById(t.key)) throw new Error("That book isn't there any more."); await bkOpenBook(t.key); },
  film: lkVideo, series: lkVideo, recording: () => openIptv(), feed: () => openNews(),
  article: (t) => (/^https?:/i.test(t.at.url || "") ? openWeb({ page: { url: t.at.url, title: t.title } }) : openNews()),
  memo: (t) => openEntry({ name: lkName(t.key), dir: false, kind: "audio", size: 0 }, t.key),
  recipe: (t) => openRecipes({ slug: t.key }), meal: () => openRecipes({ view: "week" }), mood: () => openMood(),
  syncfolder: (t) => openSync({ folder: t.key }), syncdevice: () => openSync({ view: "devices" }), chat: (t) => chGoTo(t.key),
};
async function lkOpen(t) {
  try {
    if (LK_OPEN[t.kind]) await LK_OPEN[t.kind](t);
    else if (t.kind === "event") calGoTo(await lkGet(`/api/calendar/find?${new URLSearchParams({ uid: t.key, tz: lkZone() })}`));
    else if (t.kind === "task") tkGoTo({ id: t.key, project: t.at.project, title: t.title, labels: [] });
    else if (t.kind === "person") ctGoTo(t.at.number ? Number(t.key) : t.key);
    else if (t.kind === "note") openLuna(t.key);
    else if (t.kind === "mail") { const cut = t.key.indexOf("|"); mlGoTo(await lkGet(`/api/links/mail?${new URLSearchParams({ account: t.key.slice(0, cut), id: t.key.slice(cut + 1), folder: t.at.folder || "" })}`)); }
    else if (t.kind === "place") openPlaces({ place: Number(t.key) });
    else if (t.kind === "trip") openTrips({ id: t.key });
    else if (t.kind === "page") openWeb({ page: { url: t.key, title: t.title } });
    else if (t.kind === "repo") openCode({ repo: t.key });
    else if (t.kind === "issue") { const [repo, n] = t.key.split("#"); openCode({ repo, n: Number(n) }); }
    else if (t.kind === "torrent") openTorrents({ id: t.key });
    else if (t.kind === "document") { await openDocuments(); docShow({ kind: "doc", id: Number(t.key) }); }
    else if (t.kind === "photo") { await openGallery(); gaOpen({ list: [{ id: t.key, isImage: true }] }, t.key); }
    else openEntry({ name: lkName(t.key), dir: t.at.kind === "folder", kind: t.at.kind || "file", size: 0 }, t.key);
  } catch (e) { toast(e.message); }
}

// Right click: open it, its own links, and with remove the link itself.
function lkRow(t, { side = "", run, remove = null, open = "Open" }) {
  const row = el("div", { class: "lk-row" });
  const main = el("button", { type: "button", class: "lk-thing" }, el("img", { src: `/api/dock-icon/${LK_KINDS[t.kind].icon}`, alt: "" }), el("span", { class: "lk-words" }, el("b", { dir: "auto" }, t.title || LK_KINDS[t.kind].name), el("small", { dir: "auto" }, side || LK_KINDS[t.kind].name)));
  main.addEventListener("click", run);
  row.append(main);
  if (remove) {
    const x = el("button", { type: "button", class: "lk-x", title: "Take the link away", "aria-label": `Take the link to ${t.title} away` }, svg(["M18 6 6 18", "M6 6l12 12"]));
    x.addEventListener("click", remove);
    row.append(x);
  }
  return menuOn(row, () => [{ label: open, run }, t.key && lkItem(lkEnd(t)), remove && { label: "Unlink", destructive: true, run: remove }]);
}

// "Linked" for a thing's page: what it's linked to, and a button for more.
// of: the thing, or a function that finds it out (a mail's ID) when needed.
function lkSection(of, { title = true } = {}) {
  const list = el("div", { class: "lk-list" });
  const add = el("button", { type: "button", class: "lk-add" }, "+ Link something");
  const thing = async () => (typeof of === "function" ? (of = await of()) : of);
  const draw = async () => {
    const me = await thing();
    if (!me) return;
    try {
      const { links } = await lkGet(`/api/links?${new URLSearchParams({ kind: me.kind, key: me.key })}`);
      list.replaceChildren(...links.map((l) => lkRow(l, { run: () => { closeModal(); lkOpen(l); }, remove: () => lkUnlink(l.id, me, l, draw) })));
    } catch (e) { list.replaceChildren(el("p", { class: "lk-none" }, e.message)); }
  };
  add.addEventListener("click", async () => {
    const me = await thing();
    if (me) lkPick(me, draw);
  });
  draw();
  return el("section", { class: "lk", "aria-label": "Linked" }, title ? el("h3", { class: "lk-title" }, "Linked") : "", list, add);
}

// From a menu: the same, in a dialog.
function lkDialog(thing) {
  if (!thing) return;
  const done = el("button", { type: "button", class: "button-secondary" }, "Done");
  done.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Links" }, el("h2", { dir: "auto" }, thing.title), el("p", {}, "What it's linked to"),
    lkSection(thing, { title: false }), el("div", { class: "dialog-actions" }, done)));
}

// Every kind of thing with these words, each app asked by itself.
const LK_LOOK = {
  person: (q) => lkInside("people", q, (p) => [lkPerson(p), p.about]),
  event: (q) => lkInside("events", q, (e) => [lkEvent(e), searchDay(e.start)]),
  task: (q) => lkInside("tasks", q, (t) => [lkTask(t), t.due ? `Due ${searchDay(t.due)}` : ""]),
  note: (q) => lkInside("notes", q, (n) => [lkNote(n.path), n.line]),
  document: async (q) => (await lkGet(`/api/paperless/list?${new URLSearchParams({ query: q })}`)).results.slice(0, 6).map((d) => [lkDocument(d), d.created ? searchDay(d.created.slice(0, 10)) : ""]),
  mail: (q) => lkInside("mail", q, (m) => [m, m.from[0]?.name || m.from[0]?.email || ""]),
  place: async (q) => (await lkGet(`/api/places?${new URLSearchParams({ tz: lkZone() })}`)).places.filter((p) => !p.hidden && (p.name || p.town).toLowerCase().includes(q.toLowerCase())).slice(0, 6).map((p) => [lkPlace(p), p.name ? p.town : ""]),
  trip: async (q) => (await lkGet(`/api/trips?${new URLSearchParams({ tz: lkZone() })}`)).trips.filter((t) => t.title.toLowerCase().includes(q.toLowerCase())).slice(0, 6).map((t) => [lkTrip(t), tpDates(t)]),
  page: async (q) => (await lkGet("/api/web/start")).favourites.filter((p) => `${p.title} ${p.url}`.toLowerCase().includes(q.toLowerCase())).slice(0, 6).map((p) => [lkPage(p), wbHost(p.url)]),
  repo: async (q) => (await lkGet("/api/code/repos")).repos.filter((r) => r.name.toLowerCase().includes(q.toLowerCase())).slice(0, 6).map((r) => [lkRepo(r), r.about]),
  issue: async (q) => (await lkGet(`/api/code/issues?${new URLSearchParams({ q, kind: "both", state: "all" })}`)).issues.slice(0, 6).map((i) => [lkIssue(i), `${i.repo} #${i.n}`]),
  torrent: async (q) => (await lkGet("/api/torrents")).torrents.filter((t) => t.name.toLowerCase().includes(q.toLowerCase())).slice(0, 6).map((t) => [lkTorrent(t), bytes(t.size)]),
  chat: async (q) => { const { chats, archive } = await lkGet("/api/chats/list"); return [...chats, ...archive].filter((c) => !c.bot && chFold(c.name).includes(chFold(q))).slice(0, 6).map((c) => [lkChat(c), c.app_name]); },
  file: async (q) => (await lkGet(`/api/files/search?q=${encodeURIComponent(q)}`)).items.filter((f) => !f.dir && !/\.md$/i.test(f.name)).slice(0, 6).map((f) => [lkFile(f.path, f.kind), f.path.split("/").slice(2, -1).join("/")]),
};
const lkInside = async (where, q, say) => (await lkGet(`/api/search/inside?${new URLSearchParams({ in: where, q, tz: lkZone() })}`)).items.map(say);

// Looking for the other end; picking one makes the link. then: after it.
function lkPick(me, then) {
  const input = el("input", { class: "field-input wide-input", type: "search", placeholder: "A person, place, trip, event, task, note, email, document, file, favourite page, issue, torrent or chat", spellcheck: "false", autocomplete: "off", "aria-label": "Look for it" });
  const results = el("div", { class: "lk-results" });
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  let timer = null, asked = 0;
  const link = async (found) => {
    const other = found.kind === undefined || found.uid ? await lkMail(found) : found; // a mail, as search has it
    const made = other && await lkSend({ do: "add", a: me, b: other });
    if (!made) return;
    closeModal();
    if (made.new) toast(`Linked to ${other.title}.`, { label: "Undo", run: async () => { if (await lkSend({ do: "remove", id: made.id })) then?.(); } });
    else toast(`Already linked to ${other.title}.`);
    then?.();
  };
  const look = (q) => {
    const ask = ++asked, parts = Object.keys(LK_LOOK).map((kind) => el("div", { "data-kind": kind }));
    results.replaceChildren(...parts);
    if (q.length < 2) return;
    let waiting = parts.length;
    Object.entries(LK_LOOK).forEach(async ([kind, find], i) => {
      const found = await find(q).catch(() => []); // an app that isn't set up, or doesn't answer
      if (ask !== asked) return;
      parts[i].replaceChildren(...found.filter(([t]) => !(t.kind === me.kind && t.key === me.key)).map(([t, about]) => lkRow(kind === "mail" ? { kind, title: t.subject || "(no subject)" } : t, { side: about, run: () => link(t), open: "Link it" })));
      if (!--waiting && !results.querySelector(".lk-row")) results.replaceChildren(el("p", { class: "lk-none" }, "Nothing found."));
    });
  };
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(() => look(input.value.trim()), 350); });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Link something" }, el("h2", { dir: "auto" }, `Link “${me.title}” to`), input, results, el("div", { class: "dialog-actions" }, cancel)));
  input.focus();
}
