// "Connect to…" and "Around this": every kind of thing has a maker whose key is
// the register's, a line in its own app's menu, a part on its page if it has
// one, and opens; the one dialog; and what's around a thing, asked for only
// when somebody opens it.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { beforeEach, test } from "node:test";
import { Event_, Page, STATIC } from "./page.mjs";

const EVIL = "<img src=x onerror=alert(1)> \u202egnp.exe";
const source = fs.readFileSync(path.join(STATIC, "../features/links.py"), "utf8"), from = source.indexOf("\nKINDS = (");
const KINDS = [...source.slice(from, source.indexOf(")\n", from)).matchAll(/"(\w+)"/g)].map((m) => m[1]).sort();
const AT = Date.parse("2026-05-13T12:00:00");

// For each kind: how its app gives its menu (the items, or a node to right
// click), the key the register has for it, and where its page has "Linked".
// A new kind needs a line here. page: null where its app has no page for one.
const WAYS = {
  event: { menu: `(() => { const n = el("div", {}); calEventHooks(n, { uid: "u1", title: "T", start: "2026-05-13T12:00:00" }); return n; })()`, key: "u1", page: ["calendar.js", "lkEvent"] },
  task: { menu: `tkTaskMenu({ id: "7", project: 1, title: "T" })`, key: "7", page: ["tasks.js", "lkTask"] },
  person: { menu: `cmRow("met", { person: { in: "aa", name: "T" } }, { label: "L", title: "T" })`, key: "aa", page: ["contacts.js", "lkPerson"] },
  note: { menu: `(() => { adler.vault = "/user/Notes"; adler.index = { writable: false, files: [] }; return mdFileMenu("a.md"); })()`, key: "/user/Notes/a.md", title: /^a$/, page: null },
  file: { menu: `entryMenu({ name: "a.pdf", dir: false, kind: "pdf", size: 1 }, "/user/a.pdf")`, key: "/user/a.pdf", title: /^a\.pdf$/, page: null },
  mail: { menu: `(() => { Object.assign(ml, { account: "m1", folder: "INBOX", validity: "1" }); return mlMenu({ uid: 5, subject: "T" }); })()`, key: "m1|<a@example.org>", page: ["mail.js", "(quiet) => lkMail"] },
  document: { menu: `docDocMenu({ id: 41, title: "T", tags: [] })`, key: "41", page: ["documents.js", "lkDocument"] },
  photo: { menu: `gaMenuItems({ id: "p1" })`, key: "p1", title: /^A photo$/, page: ["gallery.js", "lkPhoto"] },
  place: { menu: `tdLine({ title: "T", of: lkPlace({ id: 3, says: "T" }), run: () => {} })`, key: "3", page: ["places.js", "lkPlace"] },
  trip: { menu: `tpMenu({ id: "t1", title: "T", from: "2026-05-13", to: "2026-05-14" })`, key: "t1", page: ["trips.js", "lkTrip"] },
  page: { menu: `wbItems({ url: "https://lake.example.org/", title: "T" })`, key: "https://lake.example.org/", page: ["web.js", "lkPage"] },
  repo: { menu: `gtRepoMenu({ name: "toni/kayak-log" }, () => {})`, key: "toni/kayak-log", title: /^kayak-log$/, page: ["code-repo.js", "lkRepo"] },
  issue: { menu: `gtIssueMenu({ repo: "toni/kayak-log", n: 4, title: "T" }, () => {})`, key: "toni/kayak-log#4", page: ["code-issues.js", "lkIssue"] },
  torrent: { menu: `(() => { qb.all = { categories: [], tags: [], speed: {} }; return qbMenu({ id: "aaaa", name: "T", tags: [] }); })()`, key: "aaaa", page: ["torrents-one.js", "lkTorrent"] },
  call: { menu: `(() => { winSave(PH_KEY, { recents: [{ at: ${AT + 123}, number: "0795550101", name: "T" }] }); const m = el("div", {}); phRecents(m); return m.querySelector(".ph-row-box"); })()`, key: `${AT / 1000}|0795550101`, page: null },
  alarm: { menu: `(() => { winSave(CL_KEY, { alarms: [{ id: "a1", h: 7, m: 0, days: [], on: true, label: "T" }] }); const m = el("div", {}); clAlarms(m); return m.querySelector(".cl-alarm"); })()`, key: "a1", page: null },
  device: { menu: `void haCardMenu({ id: "light.desk", name: "T", kind: "light" }, 0, 0)`, key: "light.desk", page: null },
  entry: { menu: `(() => { jr.data = { vault: "", writable: false }; return jrMenu({ path: "/user/J/Diary/2026-05-13.md", name: "2026-05-13", date: "2026-05-13", part: { name: "Diary", lock: null } }); })()`, key: "/user/J/Diary/2026-05-13.md", title: /^Diary, .*13.*2026/, page: ["journal.js", "LK_MAKE.entry"] },
  song: { menu: `(() => { music.songs.set("Lake/One.mp3", { id: "Lake/One.mp3", title: "T", artists: [] }); return musicIdsMenu(["Lake/One.mp3"]); })()`, key: "Lake/One.mp3", page: null },
  album: { menu: `musicIdsMenu(["x", "y"], { album: { key: "elan\\u0001lake", title: "T", ids: [] } })`, key: "elan\u0001lake", page: ["music/views.js", "LK_MAKE.album"] },
  playlist: { menu: `musicListMenu({ id: "Rowing.m3u8", name: "T", items: [] })`, key: "Rowing.m3u8", page: ["music/views.js", "LK_MAKE.playlist"] },
  episode: { menu: `pcEpisodeRow({ id: "Pond Talk", ep: "01.mp3", title: "T", duration: 60 })`, key: "Pond Talk|01.mp3", at: { show: "Pond Talk" }, page: null },
  audiobook: { menu: `void pcItemMenu({ id: "li_1", kind: "book", title: "T", duration: 60 }, 0, 0)`, key: "li_1", page: ["podcasts.js", "LK_MAKE.audiobook"] },
  book: { menu: `bkMenu({ id: "a/T.epub", title: "T" })`, key: "a/T.epub", page: null },
  film: { menu: `vdMenu({ id: "v1", type: "movie", name: "T" })`, key: "v1", page: ["videos.js", "LK_MAKE"] },
  series: { menu: `vdMenu({ id: "e1", type: "episode", name: "One", seriesId: "s1", series: "T" })`, key: "s1", page: ["videos.js", "LK_MAKE"] },
  recording: { menu: `lgRecordingMenu({ id: 5, title: "T", start: "2026-05-13T12:00:00Z" })`, key: "5", page: null },
  article: { menu: `nwMenu({ id: 9, title: "T", url: "https://news.example.org/9" })`, key: "9", at: { url: "https://news.example.org/9" }, page: ["news.js", "LK_MAKE.article"] },
  feed: { menu: `nwFeedMenu({ id: 2, title: "T", group: { id: 1 } })`, key: "2", page: null },
  memo: { menu: `void vmMenu({ name: "T.m4a" }, 0, 0)`, key: "/user/Voice Memos/T.m4a", page: null },
  recipe: { menu: `(() => { rp.all = [{ id: "r1", slug: "lentil-soup", name: "T", about: "", tags: [] }]; rpList(); return document.querySelector(".rp-card"); })()`, before: `openRecipes()`, key: "lentil-soup", page: ["recipes.js", "LK_MAKE.recipe"] },
  meal: { menu: `rpMealRow({ id: 7, title: "T", day: "2026-05-13", meal: "dinner" }, el("i", {})).querySelector(".td-line")`, key: "7", page: null },
  mood: { menu: `(() => { fe.status = {}; return feEntry({ id: "e1", at: ${AT}, values: [], people: [], text: "" }); })()`, key: "e1", page: null, title: /^Mood, .*13.*2026/ },
  syncfolder: { menu: `syFolderMenu({ id: "notes-1", name: "T" })`, key: "notes-1", page: ["sync-folder.js", "LK_MAKE.syncfolder"] },
  syncdevice: { menu: `syDeviceMenu({ id: "AAAAAAA-BBBBBBB", name: "T" })`, key: "AAAAAAA-BBBBBBB", page: ["sync-folder.js", "LK_MAKE.syncdevice"] },
  chat: { menu: `chRowMenu({ id: "!a:example.org", name: "T" })`, key: "!a:example.org", page: null },
};

let page, around, found, linked;
const $$ = (s, at = page.document) => at.querySelectorAll(s), button = (label, at) => $$("button", at).find((b) => b.textContent === label);
const press = async (label, at) => { const b = button(label, at); assert.ok(b, `a button ${label}`); b.click(); await page.settle(); };
const asked = (start) => page.asked.filter((a) => a.path.startsWith(start)), posted = () => page.asked.filter((a) => a.method === "POST").map((a) => a.body);
const item = (kind, key, says, more = {}) => ({ kind, key, title: `${kind} ${key}`, at: {}, app: page.get("LK_KINDS")[kind].icon, start: "2026-05-13", end: "", about: "", outside: false, shares: ["day"], says, linked: false, ...more });
const rightClick = (node) => node.dispatchEvent(new Event_("contextmenu", { clientX: 0, clientY: 0 }));
const TASK = { kind: "task", key: "1", title: EVIL, at: { project: "2" } };

beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  around = { thing: {}, has: { day: true, place: false, people: true }, items: [item("photo", "p1", "Same time, with Mira Falk"), item("mail", "m1|x", "Same day", { title: EVIL, outside: true }), item("trip", "t1", "Same day", { linked: true })], more: { tasks: 2 }, away: ["news"], cut: 0 };
  found = [item("event", "u1", ""), item("note", "/user/a.md", "", { title: EVIL })];
  linked = [];
  let n = 0;
  page.answer = (where, options) => {
    if (where.startsWith("/api/links/mail-id")) return [200, { id: "<a@example.org>" }];
    if (where === "/api/links/change") {
      const body = JSON.parse(options.body);
      if (body.do === "add") { linked.push({ id: `l${++n}`, ...body.b }); return [200, { id: `l${n}`, new: true }]; }
      linked = linked.filter((l) => l.id !== body.id);
      return [200, { ok: true }];
    }
    if (where.startsWith("/api/links?")) return [200, { links: linked }];
    if (where.startsWith("/api/around")) return where.includes("apps=tasks") ? [200, { ...around, items: [item("task", "8", "Same day"), item("task", "9", "Same day")], more: {} }] : [200, around];
    if (where.startsWith("/api/connect/find")) return [200, { items: where.includes("apps=calendar") || where.includes("kind=") ? found : [], away: where.includes("mail") ? ["mail"] : [] }];
    return [404, {}];
  };
});

test("every kind is made and has its line in its own app's menu", async () => {
  assert.deepEqual(Object.keys(WAYS).sort(), KINDS, "a new kind: give it a maker, a menu and a line here");
  assert.deepEqual(Object.keys(page.get("LK_MAKE")).sort(), KINDS);
  const wrong = [];
  for (const [kind, way] of Object.entries(WAYS)) {
    try { await menuHasIt(kind, way); } catch (e) { wrong.push(`${kind}: ${e.message}`); }
  }
  assert.deepEqual(wrong, []);
});
async function menuHasIt(kind, way) {
  let items = null, got = null;
  page.window.openMenu = (x, y, list) => { items = list; };
  page.window.lkDialog = (t) => { got = t; };
  if (way.before) { await page.get(way.before); await page.settle(); }
  const gave = page.get(way.menu);
  if (gave?.dispatchEvent) rightClick(gave); else if (gave) items = gave;
  const lines = items.filter(Boolean).filter((i) => i.label === "Connect to…");
  assert.equal(lines.length, 1, "once in its menu");
  await lines[0].run();
  assert.deepEqual([got?.kind, got?.key], [kind, way.key]);
  assert.match(got.title, way.title || /T/);
  if (way.at) assert.deepEqual({ ...got.at }, way.at);
  for (const v of Object.values(got.at)) assert.equal(typeof v, "string");
  // Without a page, Around this is in its menu, if it can have any.
  if (!way.page) assert.equal(items.filter(Boolean).some((i) => i.label === "Around this…"), page.get("arCan")(got));
}

test("a thing with a page of its own has Linked on it", () => {
  for (const [kind, { page: at }] of Object.entries(WAYS)) if (at) assert.ok(fs.readFileSync(path.join(STATIC, at[0]), "utf8").includes(`lkSection(${at[1]}`), `${kind}: ${at[0]}`);
});

test("every kind opens", () => {
  const open = fs.readFileSync(path.join(STATIC, "links.js"), "utf8");
  for (const kind of KINDS) assert.ok(page.get("LK_OPEN")[kind] || open.includes(`t.kind === "${kind}"`) || kind === "file", kind);
});

test("a locked part of the journal offers nothing", () => {
  page.get(`jr.data = { vault: "", writable: true }`);
  for (const e of [`locked: true, part: { lock: {} }`, `locked: false, part: { lock: {} }`, `locked: false, part: { lock: false }`]) assert.equal(page.get(`jrMenu({ path: "/user/a.md", ${e} })`).some((i) => /Connect|Around/.test(i.label)), false, e);
});

test("the dialog: what shares its day first, then a search over every app", async () => {
  page.get("lkDialog")(TASK);
  await page.settle();
  const dialog = page.document.querySelector(".lk-dialog"), shown = () => $$(".lk-results .lk-row", dialog).filter((r) => !r.hidden).map((r) => r.querySelector("b").textContent);
  assert.deepEqual(shown(), ["photo p1", EVIL, "trip t1"]);
  const input = dialog.querySelector("input"), type = async (words) => { input.value = words; input.dispatchEvent(new Event_("input")); await page.wait(400); };
  await type("bo");
  const finds = asked("/api/connect/find").map((a) => new URLSearchParams(a.path.split("?")[1]).get("apps").split(","));
  assert.equal(finds.length, 3);
  assert.deepEqual(finds.flat().sort(), [...new Set(Object.values(page.get("LK_KINDS")).map((k) => k.icon))].sort());
  assert.deepEqual(shown(), ["event u1", EVIL]);
  assert.ok(dialog.textContent.includes("Mail didn't answer."));
  assert.equal($$("img", dialog).filter((i) => i.getAttribute("src") === "x").length, 0);
  page.asked.length = 0;
  dialog.querySelector("select").value = "note";
  dialog.querySelector("select").dispatchEvent(new Event_("change"));
  await page.settle();
  assert.deepEqual(asked("/api/connect/find").map((a) => new URLSearchParams(a.path.split("?")[1]).get("kind")), ["note"]);
  await type("");
  assert.deepEqual(shown(), ["photo p1", EVIL, "trip t1"]);
  assert.equal(asked("/api/around").length, 0); // it has those still
});

test("picking one links it, shows it, and Undo takes it back", async () => {
  let changes = 0;
  page.get("lkDialog")({ ...TASK, day: "2026-05-13" }, () => changes++);
  await page.settle();
  assert.ok(asked("/api/around")[0].path.includes("day=2026-05-13"));
  const dialog = page.document.querySelector(".lk-dialog");
  $$(".lk-results .lk-thing", dialog)[0].click();
  await page.settle();
  assert.deepEqual(posted(), [{ do: "add", a: TASK, b: { kind: "photo", key: "p1", title: "photo p1", at: {} } }]);
  assert.equal($$(".lk-list .lk-row", dialog).length, 1);
  assert.equal($$(".lk-results .lk-row", dialog)[0].hidden, true);
  await press("Undo");
  assert.deepEqual(posted().at(-1), { do: "remove", id: "l1" });
  assert.equal($$(".lk-list .lk-row", dialog).length, 0);
  assert.equal($$(".lk-results .lk-row", dialog)[0].hidden, false);
  assert.equal(changes, 2);
});

test("on a page nothing around it is asked for until it's opened", async () => {
  const node = page.get("lkSection")(TASK);
  page.document.body.append(node);
  await page.settle();
  assert.deepEqual([asked("/api/links?").length, asked("/api/around").length], [1, 0]);
  const fold = node.querySelector("details"), toggle = async (open) => { fold.open = open; fold.dispatchEvent(new Event_("toggle")); await page.settle(); };
  await toggle(true);
  await toggle(false);
  await toggle(true);
  assert.equal(asked("/api/around").length, 1);
  const rows = $$(".ar-list .lk-row", node);
  assert.deepEqual(rows.map((r) => r.querySelector("small").textContent), ["Photo, same time, with Mira Falk", "Email, same day", "Trip, same day"]);
  assert.deepEqual(rows.map((r) => r.querySelector(".ar-link").textContent), ["Link", "Link", "Linked"]);
  assert.equal(rows[1].querySelector("b").textContent, EVIL);
  assert.ok(fold.textContent.includes("News didn't answer."));
  await press("Link", rows[0]);
  assert.deepEqual([posted().length, rows[0].querySelector(".ar-link").textContent, $$(".lk-list .lk-row", node).length], [1, "Linked", 1]);
  await press("Undo");
  assert.deepEqual([rows[0].querySelector(".ar-link").textContent, $$(".lk-list .lk-row", node).length], ["Link", 0]);
  await press("2 more from Tasks", node);
  assert.equal($$(".ar-list .lk-row", node).length, 5);
  await press("Look back a year", node);
  assert.ok(asked("/api/around").at(-1).path.includes("back=366"));
});

test("a page that isn't on the screen asks for nothing", async () => {
  page.document.body.append(page.get("lkSection")(TASK, { seen: true }), page.get(`lkSection((quiet) => lkMail({ account: "m1", folder: "INBOX", validity: "1", uid: 5 }, quiet))`));
  await page.settle();
  assert.equal(page.asked.filter((a) => /links|around/.test(a.path)).length, 0);
});

test("nothing around it, nothing to go by, or no answer: it says so", async () => {
  const says = async (answer) => { around = answer; page.get("arDialog")(TASK); await page.settle(); return page.document.querySelector(".ar-list").textContent; };
  assert.match(await says({ ...around, items: [], more: {}, away: [], has: { day: true } }), /^Nothing in your other apps shares/);
  assert.match(await says({ ...around, items: [], more: {}, away: [], has: {} }), /^It has no day, no place and no people/);
  page.answer = () => [404, { error: "Its app didn't answer." }];
  assert.equal(await says({}), "Its app didn't answer.");
  for (const kind of ["page", "file", "alarm", "syncfolder", "syncdevice", "feed", "playlist", "repo", "recipe", "device"]) assert.equal(page.get("lkSection")({ kind, key: "k", title: "T", at: {} }).querySelector("details"), null, kind);
  assert.ok(page.get("arCan")({ kind: "recipe", key: "k", day: "2026-05-13" }) && page.get("arCan")({ kind: "device", key: "person.mira" }));
});
