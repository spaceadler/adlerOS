// Links between things in your apps: a mail on a task, a note on a lecture,
// a paper on a person. "Linked" is on a thing's own page (an event, a task, a
// person, a mail, a document), and "Connect to…" in its menu (connect.js); a
// link shows at both its ends, and a click opens the other one in its app.
// A thing is {kind, key, title, at}: at is what its app needs to open it. day
// may stand beside them, for which time of an event or a song is meant; a link
// doesn't keep it.
// Uses el, svg, api, toast, showLock, closeModal, menuOn, tdYmd, lkItem,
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
const lkDay = (at) => (/^\d{4}-\d\d-\d\d$/.test(at || "") ? at : at && !Number.isNaN(new Date(at).getTime()) ? tdYmd(new Date(at)) : ""); // yours, of a day or a moment
const lkEvent = (e) => ({ kind: "event", key: e.uid || e.id.slice(0, e.id.lastIndexOf("|")), title: e.title || "(No title)", at: {}, day: lkDay(e.start) });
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
// quiet: nobody asked, so nothing is said when it has none.
async function lkMail(m, quiet = false) {
  const { status, body } = await api(`/api/links/mail-id?${new URLSearchParams({ account: m.account, folder: m.folder, validity: m.validity, uid: m.uid })}`).catch(() => ({ status: 0 }));
  if (status !== 200 || !body.id) { if (!quiet) toast(body?.error || "This message can't be linked: it has no ID of its own."); return null; }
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
