// The time part: the alarm by the first event, tasks made from other things,
// what Calendar has from other apps, a trip's papers and a place's page. Every
// name is made up, and a stranger's title is always only a text.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { beforeEach, test } from "node:test";
import vm from "node:vm";
import { Event_, Page, STATIC } from "./page.mjs";

const EVIL = "<img src=x onerror=alert(1)> \u202egnp.exe";
let page, says;
const $$ = (s, at = page.document) => at.querySelectorAll(s), button = (label, at) => $$("button", at).find((b) => b.textContent === label);
const press = async (label, at) => { const b = button(label, at); assert.ok(b, `a button ${label}`); b.click(); await page.settle(); };
const posted = (start = "") => page.asked.filter((a) => a.method === "POST" && a.path.startsWith(start)).map((a) => a.body);
const asked = (start) => page.asked.filter((a) => a.path.startsWith(start));
const send = async (form) => { form.dispatchEvent(new Event_("submit")); await page.settle(); };
const modal = () => page.document.getElementById("modal");
const labels = (code) => [...page.get(code)].flat().filter(Boolean).map((i) => i.label);

beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  says = {
    "/api/tasks/projects": { projects: [{ id: "p1", title: "Home" }, { id: "p2", title: "Boat" }] },
    "/api/tasks/change": (b) => (b.action === "task-create" ? { task: { id: "7", project: b.project, title: b.task.title } } : { ok: true }),
    "/api/links/change": { id: "l1", new: true },
    "/api/links?": { links: [] },
    "/api/time/task": (b) => (b ? { id: "w1" } : { items: [] }),
    "/api/time/later": { items: [], all: true },
  };
  page.answer = (where, options = {}) => {
    const key = Object.keys(says).filter((k) => where.startsWith(k)).sort((a, b) => b.length - a.length)[0];
    if (!key) return [404, {}];
    const said = typeof says[key] === "function" ? says[key](options.body ? JSON.parse(options.body) : null, where) : says[key];
    return Array.isArray(said) ? said : [200, said];
  };
});

// ------------------------------------------------------------- the alarm

// Seven in the morning is the latest, ten past six what was worked out.
const ALARM = `({ id: "a1", h: 7, m: 0, days: [], on: true, label: "", first: { before: 60, earliest: "05:30", others: "" } })`;
const at = (clock, day = "2026-05-13") => `new Date("${day}T${clock}:00")`;
function plan(clock = "06:10", more = {}) {
  const s = (c) => Date.parse(`2026-05-13T${c}:00`) / 1000;
  page.get("winSave")("adleros.clockFirst", { at: 1, plans: [{ id: "a1", day: "2026-05-13", at: s(clock), latest: s("07:00"), first: { before: 60, earliest: "05:30", others: "" }, why: "“Ferry” begins at 07:10.", missed: "", known: true, ...more }] });
}
const due = (clock, a = ALARM) => page.get(`taDue(${a}, ${at(clock)})`);

test("it rings early once its time has come, and for five minutes at most", () => {
  plan();
  assert.deepEqual(["06:09", "06:10", "06:14", "06:15", "07:00"].map((c) => due(c)), [false, true, true, false, false]);
});

test("without an answer, an old one or one that's later, its own time stays", () => {
  const next = () => page.get(`+taNext(${ALARM}, ${at("07:00")}, ${at("05:00")})`), seven = Date.parse("2026-05-13T07:00:00");
  assert.equal(next(), seven);
  plan("06:10", { day: "2026-05-12" });
  assert.equal(next(), seven);
  plan("08:00");
  assert.equal(next(), seven);
  assert.equal(due("08:00"), false);
  plan("06:10", { first: { before: 90, earliest: "05:30", others: "" } }); // from before he changed it
  assert.equal(next(), seven);
  plan("06:10", { at: "soon" });
  assert.equal(next(), seven);
  plan();
  assert.equal(next(), Date.parse("2026-05-13T06:10:00"));
});

test("rung early, it doesn't ring again at its own time, on any device", () => {
  plan();
  const a = page.get(`(() => { const a = ${ALARM}; taMark(a, +${at("06:11")}); return a; })()`);
  assert.equal(a.early, Date.parse("2026-05-13T06:11:00") / 60000);
  page.window.rung = a;
  assert.equal(page.get(`taNext(rung, ${at("07:00")}, ${at("06:20")})`), null);
  assert.equal(page.get(`taDue(rung, ${at("06:12")})`), false);
  assert.ok(page.get(`taNext(rung, ${at("07:00", "2026-05-14")}, ${at("06:20", "2026-05-14")})`), "the next day it does");
});

test("switched on after the early time, it waits for its own", () => {
  plan();
  assert.equal(due("06:12", `({ ...${ALARM}, lastRang: ${Date.parse("2026-05-13T06:11:00") / 60000} })`), false);
});

test("any other alarm is as it was", () => {
  plan();
  const other = `({ id: "a1", h: 7, m: 0, days: [], on: true })`;
  assert.equal(due("06:10", other), false);
  assert.equal(page.get(`(() => { const a = ${other}; taMark(a, +${at("06:10")}); return "early" in a; })()`), false);
  assert.equal(page.get(`taLine(${other})`), "");
});

test("the editor wants an earliest time that isn't after its own", () => {
  const form = page.get(`globalThis.f = taForm({ h: 7, m: 0 })`), on = form.node.querySelector("input[type=checkbox]"), time = form.node.querySelector(`input[aria-label="Never before"]`);
  assert.equal(form.read(7, 0), null);
  on.checked = true;
  assert.throws(() => form.read(7, 0), /how early/);
  time.value = "08:00";
  assert.throws(() => form.read(7, 0), /after the alarm/);
  time.value = "05:30";
  assert.deepEqual({ ...JSON.parse(JSON.stringify(form.read(7, 0))) }, { before: 60, earliest: "05:30", others: "" });
});

// ------------------------------------------------------------- tasks

test("what can be a task, and what can't", () => {
  for (const [kind, label] of [["book", "Read it later…"], ["film", "Watch it later…"], ["series", "Watch it later…"], ["episode", "Hear it later…"], ["audiobook", "Hear it later…"], ["article", "Read it later…"], ["issue", "Make it a task…"]])
    assert.ok(labels(`twItems({ kind: "${kind}", key: "k", title: "T", at: {} })`).includes(label), kind);
  for (const kind of ["photo", "song", "chat"]) assert.deepEqual(labels(`twItems({ kind: "${kind}", key: "k", title: "T", at: {} })`), []);
  assert.deepEqual(labels(`twItems({ kind: "recording", key: "5", title: "T", at: {} })`), ["Plan a time for it…"]);
  const issue = (open) => labels(`gtIssueMenu({ repo: "toni/kayak-log", n: 4, title: "T", open: ${open}, url: "https://x.example.org" }, () => {})`);
  assert.ok(issue(true).includes("Make it a task…"));
  assert.ok(!issue(false).includes("Make it a task…"));
});

const later = async (of) => { page.window.of = of; page.get("twLater(of)"); await page.settle(); return modal().querySelector("form"); };
const BOOK = { kind: "book", key: "a/T.epub", title: EVIL, at: {} };

test("nothing is made before the click, and ticking itself off is off until it's ticked", async () => {
  const form = await later(BOOK);
  assert.deepEqual(posted(), []);
  assert.equal(form.querySelector("input[type=text]").value, `Read: ${EVIL}`);
  assert.equal($$('img[src="x"]', modal()).length, 0);
  assert.equal(form.querySelector("input[type=checkbox]").checked, false);
  await send(form);
  assert.equal(posted("/api/tasks/change").length, 1);
  assert.equal(posted("/api/links/change").length, 1);
  assert.deepEqual(posted("/api/time/task"), []);
});

test("with the box ticked it waits for that one, and Undo takes both back", async () => {
  const form = await later(BOOK);
  form.querySelector("input[type=checkbox]").checked = true;
  await send(form);
  const [watch] = posted("/api/time/task");
  assert.deepEqual([watch.kind, watch.task, watch.of.kind, watch.of.key], ["finish", "7", "book", "a/T.epub"]);
  await press("Undo");
  assert.deepEqual(posted("/api/time/later"), [{ id: "w1", remove: true }]);
  assert.equal(posted("/api/tasks/change").at(-1).action, "task-delete");
});

test("when it can't tick itself off, the task is still there and it says so", async () => {
  says["/api/time/task"] = [400, { error: "That issue is closed already." }];
  const form = await later({ kind: "issue", key: "toni/kayak-log#4", title: "T", at: {} });
  form.querySelector("input[type=checkbox]").checked = true;
  await send(form);
  assert.ok(page.document.body.textContent.includes("That issue is closed already."));
  assert.equal(posted("/api/tasks/change").length, 1);
});

test("the shopping list goes into one task's notes, without what's bought", async () => {
  page.get("twShop")({ name: "Week", items: [{ text: "Plums", done: false }, { text: "Salt", done: true }, { text: EVIL, done: false }] });
  await page.settle();
  await send(modal().querySelector("form"));
  const made = posted("/api/tasks/change")[0].task;
  assert.equal(made.description, `- Plums\n- ${EVIL}`);
  assert.ok(made.due);
});

test("Automations lists each with its switch, and hides the part when there's none", async () => {
  const empty = page.get("twList()");
  await page.settle();
  assert.equal(empty.hidden, true);
  says["/api/time/later"] = { all: true, items: [{ id: "w1", kind: "finish", on: true, state: "waiting", words: `“${EVIL}” is ticked off once it is finished`, said: "", problem: "" }, { id: "w2", kind: "away", on: true, state: "away", words: "Away", said: "Desk off.", problem: "" }, { id: "w3", kind: "issue", on: true, state: "done", words: "Done one", said: "Closed.", problem: "" }] };
  const box = page.get("twList()");
  await page.settle();
  assert.equal($$(".tw-line", box).length, 3);
  assert.equal($$('img[src="x"]', box).length, 0);
  assert.ok(button("Put back now", box));
  $$(".lk-x", box)[0].click();
  await page.settle();
  assert.deepEqual(posted("/api/time/later"), [{ id: "w1", remove: true }]);
  await press("Put back now", box);
  assert.deepEqual(posted("/api/time/later").at(-1), { id: "w2", back: true });
});

// ------------------------------------------------------------- the calendar

async function calendar(items) {
  says["/api/calendar/status"] = { ok: true, calendars: [{ id: "c1", name: "Mine" }] };
  says["/api/calendar/events"] = { events: [] };
  says["/api/time/bars?"] = (_, where) => { const which = new URLSearchParams(where.split("?")[1]).get("what"); return { items: items[which] || [], set: which in items }; };
  page.get(`cal.day = new Date("2026-05-13T00:00")`);
  page.get("cal").prefs.view = "month";
  page.get("openCalendar()");
  for (let i = 0; i < 4; i++) await page.settle();
}

test("trips and meals are bars that open their own app, and can be hidden", async () => {
  await calendar({ trips: [{ id: "t1", title: EVIL, from: "2026-05-12", to: "2026-05-14" }], meals: [{ id: "7", day: "2026-05-13", meal: "dinner", title: "Lentil soup", recipe: "lentil-soup" }] });
  const bars = page.get("tcBars()");
  assert.deepEqual([...bars].map((b) => b.title), [EVIL, "Dinner: Lentil soup"]);
  assert.equal(page.get("calYmd")(bars[0].e), "2026-05-15", "over all its days");
  for (const b of bars) assert.ok(!b.uid && !b.href, "no event, so nothing can change or drag it");
  assert.equal($$('#calendar img[src="x"]').length, 0);
  assert.ok(page.document.getElementById("calendar").textContent.includes("Planned meals"));
  assert.ok(!page.document.getElementById("calendar").textContent.includes("Planned recordings"), "only the apps there are");
  page.get("openTrips = (x) => { globalThis.went = x; }");
  page.get("calShowEvent")(bars[0], page.document.body);
  assert.equal(page.window.went.id, "t1");
  $$(".tc-lists .cal-list")[0].click();
  await page.settle();
  assert.deepEqual([...page.get("tcBars()")].map((b) => b.title), ["Dinner: Lentil soup"]);
});

test("an event's card: writing opens a chat or a mail, and sends nothing", async () => {
  says["/api/time/event/people"] = { people: [{ id: "2", name: "Jonas Brandt", chat: { room: "!j:example.org", app: "Signal" }, email: "jonas@example.org" }], names: [EVIL] };
  says["/api/time/event/place"] = { place: { id: 1, name: "Boathouse", visits: 4, last: 1778000000, ways: [{ from: "Corner bakery", minutes: 20, times: 3 }] } };
  says["/api/time/event/memos"] = { memos: [{ path: "/user/Voice Memos/Idea.m4a", name: "Idea", at: 1 }] };
  const box = page.get(`tcAround({ uid: "u1", title: "Lunch", location: "Boathouse", allDay: false, start: "2026-05-13T12:00:00", s: ${at("12:00")}, e: ${at("13:00")} })`);
  await page.settle();
  for (const words of ["Jonas Brandt", "Signal", "Mail", "You were at Boathouse 4 times", "about 20 min", "Idea"]) assert.ok(box.textContent.includes(words), `${words} in ${box.textContent}`);
  assert.equal($$('img[src="x"]', box).length, 0);
  page.get("chGoTo = (room) => { globalThis.room = room; }");
  await press("Signal", box);
  assert.equal(page.window.room, "!j:example.org");
  assert.deepEqual(posted("/api/links"), []);
  await press("Link it", box);
  assert.equal(posted("/api/links/change")[0].b.key, "/user/Voice Memos/Idea.m4a");
});

test("apps that are away leave nothing behind on it", async () => {
  says["/api/time/event"] = [502, { error: "That app didn't answer." }];
  const box = page.get(`tcAround({ uid: "u1", title: "Lunch", location: "x", allDay: false, start: "2026-05-13T12:00:00", s: ${at("12:00")}, e: ${at("13:00")} })`);
  await page.settle();
  assert.equal(box.textContent, "");
});

// ------------------------------------------------------------- a trip and a place

const TRIP = { id: "t1", title: "Two lakes", from: "2026-05-09", to: "2099-05-11", note: "", list: [] };

test("without https nothing can be kept, and it says why", async () => {
  says["/api/links?"] = { links: [{ id: "l1", kind: "document", key: "41", title: EVIL, at: {} }] };
  page.window.isSecureContext = false;
  page.window.trip = TRIP;
  const box = page.get("tqTrip(trip)");
  await page.settle();
  assert.ok(!button("Keep on this device", box));
  assert.match(box.textContent, /over https/);
  assert.equal($$('img[src="x"]', box).length, 0);
});

test("away: what happens is said before it's on, and nothing is picked for him", async () => {
  says["/api/time/away"] = (b, where) => (b ? { away: null } : where.includes("choices") ? { away: null, choices: [{ id: "light.desk", name: "Desk", state: "on" }] } : { away: null });
  page.window.trip = TRIP;
  const box = page.get("tqTrip(trip)");
  await page.settle();
  await press("Set it up…", box);
  const form = modal().querySelector("form");
  assert.match(form.textContent, /Nothing is picked yet/);
  await send(form);
  assert.deepEqual(posted("/api/time/away"), []);
  form.querySelector(".tq-thing select").value = "off";
  form.dispatchEvent(new Event_("input"));
  assert.match(form.textContent, /at 10:00, once: Desk off/);
  await send(form);
  assert.deepEqual(posted("/api/time/away"), [{ trip: "t1", things: [{ id: "light.desk", do: "off" }], at: "10:00", back: "" }]);
});

test("a place: tasks, whose home, and a first line of what he ate", async () => {
  says["/api/time/place?"] = { name: "Boathouse", home: [{ id: "2", name: EVIL }], tasks: [{ id: "7", project: "p1", title: EVIL, done: false }], notes: [], eaten: "", away: "" };
  says["/api/time/place/note"] = { ok: true };
  says["/api/notes/vaults"] = { current: "/user/Notes", vaults: [] };
  says["/api/files/mkdir"] = [409, { error: "there's already something called that" }];
  let n = 0;
  says["/api/files/text"] = () => (n++ ? { ok: true, mtime: 1 } : [409, { error: "there's one by that name already", exists: true }]);
  const box = page.get(`tpxPlace({ id: 1, says: "Boat/house..", kind: "food" })`);
  await page.settle();
  assert.equal($$('img[src="x"]', box).length, 0);
  assert.equal(box.querySelector("h2").textContent, "What you ate here");
  box.querySelector(".tx-eaten input").value = "Plum cake,\n good";
  await send(box.querySelector(".tx-eaten"));
  const saved = posted("/api/files/text");
  assert.deepEqual(saved.map((s) => [s.path, s.create]), [["/user/Notes/Places/Boat house.md", true], ["/user/Notes/Places/Boat house 2.md", true]], "never over a note that's there");
  assert.match(saved[1].text, /\n- \d{4}-\d\d-\d\d: Plum cake, good\n$/);
  assert.deepEqual(posted("/api/time/place/note"), [{ place: 1, path: "/user/Notes/Places/Boat house 2.md" }]);
});

test("what counts something about him is asked only when it's opened", async () => {
  says["/api/time/mood-places"] = { items: [], side: 14, label: "Mood" };
  const [mood] = page.get("tpxAll()");
  await page.settle();
  assert.deepEqual(asked("/api/time/mood"), []);
  mood.open = true;
  mood.dispatchEvent(new Event_("toggle"));
  await page.settle();
  assert.match(mood.textContent, /14 days there and 14 without/);
});

// ------------------------------------------------------------- papers offline

class Cache {
  kept = new Map();
  name = (x) => new URL(typeof x === "string" ? x : x.url, "https://os.example.org").pathname;
  async put(x, r) { this.kept.set(this.name(x), r); }
  async match(x) { return this.kept.get(this.name(x))?.clone(); }
  async delete(x) { return this.kept.delete(this.name(x)); }
  async keys() { return [...this.kept.keys()].map((p) => ({ url: `https://os.example.org${p}` })); }
  async addAll(all) { for (const f of all) await this.put(f, new Response(f)); }
}
function browser(more = {}) {
  const all = new Map(), heard = {}, registered = new Set();
  const caches = { all, open: async (n) => { if (!all.has(n)) all.set(n, new Cache()); return all.get(n); }, has: async (n) => all.has(n), delete: async (n) => all.delete(n) };
  const w = { caches, registered, heard, isSecureContext: true, URL, Response, Blob, location: { href: "https://os.example.org/", origin: "https://os.example.org" }, Date, console,
    navigator: { serviceWorker: { register: async (f) => registered.add(f), getRegistration: async () => ({ unregister: async () => registered.clear() }) }, storage: { persist: async () => true } },
    addEventListener: (type, run) => { heard[type] = run; }, skipWaiting() {}, clients: { claim() {} }, ...more };
  w.self = w;
  vm.createContext(w);
  return w;
}
const run = (w, file) => vm.runInContext(fs.readFileSync(path.join(STATIC, "papers", file), "utf8"), w);
const paper = (type, body = "x") => async () => new Response(body, { headers: { "Content-Type": type } });
const PASS = { kind: "document", key: "41", title: EVIL };

test("a paper is kept, listed and deleted, and with the last one all of it goes", async () => {
  const w = browser({ fetch: paper("application/pdf") });
  run(w, "store.js");
  assert.equal((await w.ppList()).length, 0);
  assert.equal(w.caches.all.size, 0, "looking keeps nothing");
  await w.ppKeep(TRIP, PASS, "/api/paperless/preview/41");
  const [kept] = await w.ppList();
  assert.deepEqual([kept.title, kept.trip, kept.type], [EVIL, "Two lakes", "application/pdf"]);
  assert.equal(w.registered.size, 1);
  await w.ppDelete(kept.url);
  assert.deepEqual([w.caches.all.size, w.registered.size], [0, 0]);
});

test("nothing that could run is kept, nor an error's page, nor without https", async () => {
  for (const type of ["text/html", "image/svg+xml", "application/javascript", ""]) {
    const w = browser({ fetch: paper(type) });
    run(w, "store.js");
    await assert.rejects(w.ppKeep(TRIP, PASS, "/x"), /Only PDFs/, type);
    assert.equal(w.caches.all.size, 0);
  }
  const no = browser({ fetch: async () => new Response("{}", { status: 401 }) });
  run(no, "store.js");
  await assert.rejects(no.ppKeep(TRIP, PASS, "/x"), /couldn't be fetched/);
  const plain = browser({ fetch: paper("application/pdf"), isSecureContext: false });
  run(plain, "store.js");
  await assert.rejects(plain.ppKeep(TRIP, PASS, "/x"), /https/);
});

test("the worker answers for the papers' folder only, from this device", async () => {
  let online = true;
  const w = browser({ fetch: async (r) => { if (!online) throw new TypeError("offline"); return new Response(`net ${typeof r === "string" ? r : r.url}`); } });
  run(w, "sw.js");
  const ask = async (where, method = "GET") => { let said = null; w.heard.fetch({ request: { url: `https://os.example.org${where}`, method }, respondWith: (r) => { said = r; } }); return said && await (await said).text(); };
  await new Promise((done) => w.heard.install({ waitUntil: (p) => p.then(done) }));
  await (await w.caches.open("adleros-papers")).put("/static/papers/kept/t1/a", new Response("the ticket"));
  for (const other of ["/", "/api/tasks", "/static/app.js"]) assert.equal(await ask(other), null, other);
  assert.equal(await ask("/static/papers/index.html", "POST"), null);
  online = false;
  assert.equal(await ask("/static/papers/kept/t1/a"), "the ticket");
  assert.match(await ask("/static/papers/kept/t1/b"), /isn't on this device/);
  assert.ok(await ask("/static/papers/index.html"));
});
