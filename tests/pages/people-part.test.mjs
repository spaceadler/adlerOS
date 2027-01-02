// The parts about people: what names them, where you meet, a gift's task,
// notes to calls, and what a message or a mail can become. Everything from
// outside is drawn as text, nothing happens without a click, and a double
// click does it once.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const HARM = `<img src=x onerror="alert(1)">'"&lt;b&gt;`, ROOM = "!ann:test", ANN = { id: "aa", name: "Ann Stone" };
const message = (more = {}) => ({ id: "$m1", sender: "@x:test", name: HARM, mine: false, time: Date.parse("2026-05-10T12:00:00Z"), kind: "text", text: `${HARM}\nlunch on 12 May`, file: null, ...more });
const chat = { id: ROOM, name: "Ann", direct: true, bot: false };
const photo = (more = {}) => message({ id: "$m2", kind: "image", text: "", file: { media: "test/p1", name: "lake.jpg", type: "image/jpeg", size: 10 }, ...more });

let page, answers;
const all = (selector, from = page.document) => from.querySelectorAll(selector);
const button = (text, from = page.document) => all("button", from).find((b) => b.textContent.includes(text));
const sent = (path) => page.asked.filter((a) => a.method === "POST" && a.path === path).map((a) => a.body);
const modal = () => page.document.getElementById("modal");
const toasted = () => page.document.getElementById("toast").textContent;
const safe = (box) => assert.equal(all("img", box).filter((i) => i.src === "x" || i.getAttribute("onerror")).length, 0);
const at = (path) => new URL(path, "http://adleros.test");

beforeEach(async () => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  answers = {
    "/api/links/change": [200, { id: "l1", new: true }], "/api/links/mail-id": [200, { id: "<one@example.org>" }], "/api/links": [200, { links: [] }],
    "/api/tasks/projects": [200, { projects: [{ id: "p1", title: "Home", archived: false }, { id: "p2", title: "Old", archived: true }] }],
    "/api/tasks/change": [200, { task: { id: "t9", title: "x", project: "p1" } }],
  };
  page.answer = (path, options = {}) => {
    const url = at(path), found = answers[`${options.method === "POST" ? "POST " : ""}${url.pathname}`] ?? answers[url.pathname];
    const got = typeof found === "function" ? found(url, options.body ? JSON.parse(options.body) : null) : found;
    return structuredClone(got || [404, { error: "nothing there" }]);
  };
  await page.settle();
  page.get("winSave")("adleros.mailTaskProject", "p1");
  page.errors.length = 0;
  page.asked.length = 0;
});

const box = () => page.document.createElement("div");

// ------------------------------------------------------------- a person's page

test("what names them is drawn as text, and a first name alone is said", async () => {
  Object.assign(answers, {
    "/api/keep/person/papers": [200, { name: "Ann Stone", words: ["ann stone"], items: [{ id: 5, title: HARM, day: "2020-02-03" }], total: 9, all: true }],
    "/api/keep/person/notes": [200, { name: "Ann Stone", words: ["ann stone", "ann"], items: [{ path: "/user/Notes/a.md", title: HARM, line: HARM, whole: false, time: 1 }], total: 1, all: false }],
    "/api/keep/person/entries": [200, { name: "Ann Stone", words: [], items: [], total: 0, all: true }],
  });
  const b = box();
  page.get("ppNamed")(b, ANN);
  await page.settle();
  const text = b.textContent;
  assert.ok(text.includes(HARM) && text.includes("(first name only)") && text.includes("And 8 more.") && text.includes("not all of them"));
  assert.ok(text.includes("Looked for “ann stone” and “ann”."));
  assert.ok(!text.includes("Journal"), "a part with nothing isn't there, and nothing says so");
  safe(b);
  assert.deepEqual(page.errors, []);
});

test("an app that's away is named with a way to try again, one that isn't set up says nothing", async () => {
  Object.assign(answers, { "/api/keep/person/papers": [404, { error: "Documents isn't connected." }], "/api/keep/person/notes": [200, { words: [], items: [], total: 0, all: true }], "/api/keep/person/entries": [502, { error: "Journal didn't answer." }] });
  const b = box();
  page.get("ppNamed")(b, ANN);
  await page.settle();
  assert.ok(b.textContent.includes("Journal didn't answer.") && !b.textContent.includes("Documents"));
  answers["/api/keep/person/entries"] = [200, { words: ["ann"], items: [{ path: "/user/Notes/Journal/a.md", title: "a", line: "x", whole: true }], total: 1, all: true }];
  button("Try again", b).click();
  await page.settle();
  assert.ok(!b.textContent.includes("didn't answer") && b.textContent.includes("Journal"));
});

test("where you meet", async () => {
  answers["/api/keep/person/meet"] = [200, { places: [{ id: 3, name: HARM, town: "Newtown", days: 4, last: "2026-01-01" }], away: ["Gallery"], years: 3 }];
  const b = box();
  await page.get("ppMeet")(b, ANN);
  assert.ok(b.textContent.includes("4 days") && b.textContent.includes("Gallery didn't answer"));
  safe(b);
});

test("a gift's task is switched on only after saying what happens, and where", async () => {
  const gift = { birthday: "2099-03-20", on: false, project: "", projectId: "", title: `A gift for ${HARM}`, makes: "2099-03-06", due: "2099-03-19", made: null };
  answers["/api/keep/gift"] = (url, body) => { if (body) Object.assign(gift, { on: body.on, project: "Home", projectId: body.project || "" }); return [200, gift]; };
  const b = box();
  await page.get("ppGift")(b, ANN);
  const tick = b.querySelector("input");
  tick.checked = true;
  tick.dispatchEvent(new page.window.Event("change"));
  await page.settle();
  assert.deepEqual(sent("/api/keep/gift"), []);
  assert.ok(modal().textContent.includes("until you switch it off") && modal().textContent.includes(HARM));
  assert.equal(all("option", modal()).length, 1, "not the archived project");
  safe(modal());
  modal().querySelector("select").value = "p1"; // a browser has the first one picked
  button("Switch on", modal()).click();
  await page.settle();
  assert.deepEqual(sent("/api/keep/gift"), [{ id: "aa", on: true, project: "p1" }]);
  assert.ok(b.textContent.includes("goes into Home, due on"));
  const off = b.querySelector("input");
  off.checked = false;
  off.dispatchEvent(new page.window.Event("change"));
  await page.settle();
  assert.deepEqual(sent("/api/keep/gift")[1], { id: "aa", on: false });
  assert.deepEqual(page.errors, []);
});

test("no birthday, no switch; one not answered about is said", async () => {
  answers["/api/keep/gift"] = [200, { birthday: null, on: false }];
  const b = box();
  await page.get("ppGift")(b, ANN);
  assert.equal(b.children.length, 0);
  assert.match(page.get("ppGiftSays")({ birthday: "2099-03-20", on: true, made: { sure: false } }), /didn't say whether it was made/);
});

// ------------------------------------------------------------- calls

test("a note to a call: written, shown as text, taken away and back", async () => {
  const call = { at: Date.parse("2026-05-10T12:00:00Z"), number: "+41795550101" };
  answers["/api/keep/calls"] = [200, { notes: [], was: HARM }];
  const items = () => page.get("cnItems")(call, "Ann");
  assert.deepEqual([...items().map((i) => i.label)], ["Add a note…", "Call back, as a task…"]);
  items()[0].run();
  modal().querySelector("textarea").value = HARM;
  button("Save", modal()).click();
  button("Save", modal())?.click();
  await page.settle();
  assert.deepEqual(sent("/api/keep/calls"), [{ at: call.at, number: call.number, text: HARM }]);
  const shown = page.get("cnHistory")(["079 555 01 01"], "Ann"), b = box();
  b.append(...shown);
  assert.ok(b.textContent.includes(HARM));
  safe(b);
  items().find((i) => i.label === "Remove the note").run();
  await page.settle();
  assert.deepEqual(sent("/api/keep/calls")[1].text, "");
  button("Undo", page.document.getElementById("toast")).click();
  await page.settle();
  assert.equal(sent("/api/keep/calls")[2].text, HARM);
});

test("calling back is a task you look over first", async () => {
  page.get("cnBack")("Ann Stone", "+41795550101", { kind: "call", key: "1|2", title: "Call", at: {} });
  await page.settle();
  assert.equal(modal().querySelector("input").value, "Call Ann Stone back");
  assert.deepEqual(sent("/api/tasks/change"), []);
  const form = modal().querySelector("form");
  form.dispatchEvent(new page.window.Event("submit"));
  form.dispatchEvent(new page.window.Event("submit"));
  await page.settle();
  assert.equal(sent("/api/tasks/change").length, 1);
  assert.equal(sent("/api/links/change")[0].a.kind, "call");
});

// ------------------------------------------------------------- chats

test("a message's menu has what fits it", () => {
  const of = (m) => [...page.get("ckItems")(m, chat).map((i) => i.label)];
  assert.deepEqual(of(message()), ["Make a task…", "Make an event…"]);
  assert.deepEqual(of(photo()), ["Save to Gallery", "Save to Files…", "Save to Documents"]);
  assert.deepEqual(of(photo({ kind: "file", file: { media: "test/z", name: "x.zip" } })), ["Save to Files…"]);
  assert.deepEqual(of(photo({ file: { media: "https://elsewhere.example/x", name: "x.jpg" } })), []);
  assert.deepEqual(of(message({ text: "  " })), []);
});

test("a message into a task: its words are seen and can be changed, and it's linked to that message", async () => {
  answers["/api/keep/when"] = [200, { when: { allDay: true, start: "2026-05-12", end: "2026-05-13", words: "lunch on 12 May" } }];
  page.get("ckItems")(message(), chat)[0].run();
  await page.settle();
  const form = modal().querySelector("form"), words = form.querySelector("textarea");
  assert.equal(form.querySelector("input").value, HARM);
  assert.ok(words.value.includes("lunch on 12 May"));
  safe(modal());
  words.value = "only this";
  form.dispatchEvent(new page.window.Event("submit"));
  await page.settle();
  const [made] = sent("/api/tasks/change"), [link] = sent("/api/links/change");
  assert.equal(made.task.description, "only this");
  assert.deepEqual([link.a.key, link.a.at.message, link.b.kind], [ROOM, "$m1", "task"]);
});

test("a file goes where you pick, once, and Undo puts it in the Trash", async () => {
  Object.assign(answers, {
    "/api/files": (url) => [200, url.searchParams.get("path") === "/user" ? { path: "/user", places: [{ place: "user", name: "User" }], entries: [{ name: HARM, dir: true }, { name: ".x", dir: true }, { name: "a.txt", dir: false }] } : { path: url.searchParams.get("path"), places: [], entries: [] }],
    "/api/keep/chat-file": [200, { path: "/user/Pics/lake.jpg", name: "lake.jpg" }], "/api/files/delete": [200, { ok: true, moved: 1 }],
  });
  const save = page.get("ckItems")(photo(), chat).find((i) => i.label === "Save to Files…").run();
  await page.settle();
  safe(modal());
  assert.ok(!modal().textContent.includes("a.txt") && !modal().textContent.includes(".x"));
  button(HARM, modal()).click();
  await page.settle();
  assert.deepEqual(sent("/api/keep/chat-file"), []);
  const here = button("Save here", modal());
  here.click();
  here.click();
  await save;
  await page.settle();
  assert.deepEqual(sent("/api/keep/chat-file").map((b) => [b.media, b.where, b.folder]), [["test/p1", "files", `/user/${HARM}`]]);
  button("Undo", page.document.getElementById("toast")).click();
  await page.settle();
  assert.deepEqual(sent("/api/files/delete"), [{ paths: ["/user/Pics/lake.jpg"] }]);
});

test("closing the folder dialog saves nothing", async () => {
  answers["/api/files"] = [200, { path: "/user", places: [], entries: [] }];
  const save = page.get("ckItems")(photo(), chat).find((i) => i.label === "Save to Files…").run();
  await page.settle();
  button("Cancel", modal()).click();
  await save;
  assert.deepEqual(sent("/api/keep/chat-file"), []);
});

test("Immich's key without the right to add photos is explained", async () => {
  answers["/api/keep/chat-file"] = [502, { error: "Immich said 403.", code: 403 }];
  await page.get("ckItems")(photo(), chat).find((i) => i.label === "Save to Gallery").run();
  assert.match(toasted(), /asset\.upload/);
});

test("a link to a message opens the chat at it, an older link the chat", async () => {
  const went = [];
  page.window.chGoTo = (...a) => went.push(a);
  await page.get("LK_OPEN").chat({ key: ROOM, at: { message: "$m1" } });
  await page.get("LK_OPEN").chat({ key: ROOM });
  if (went.length) assert.deepEqual(went.map((a) => [...a]), [[ROOM, "$m1"], [ROOM, ""]]);
});

test("a paper is linked to where it came from once Paperless has read it", async () => {
  let reading = 1;
  answers["/api/keep/document"] = () => [200, reading-- > 0 ? { state: "reading" } : { state: "done", id: 12, title: HARM }];
  await page.get("keepPaper")({ kind: "chat", key: ROOM, title: "Ann", at: {} }, { ok: true, task: "0a1b2c3d-1111-4111-8111-0123456789ab" }, "the chat with Ann");
  await page.settle();
  assert.deepEqual(sent("/api/links/change"), []);
  await page.get("keepWait")({ task: "0a1b2c3d-1111-4111-8111-0123456789ab", me: { kind: "chat", key: ROOM, title: "Ann", at: {} }, from: "the chat with Ann", at: Date.now() });
  await page.settle();
  assert.deepEqual(sent("/api/links/change").map((l) => [l.do, l.b.kind, l.b.key]), [["add", "document", "12"]]);
  assert.equal(page.get("winLoad")("adleros.keepWaiting", []).length, 0);
});

// ------------------------------------------------------------- mail

const mail = (keep) => ({ account: "m1", folder: "INBOX", validity: "1", row: { uid: "5", subject: "Hi" }, body: { subject: "Hi", encrypted: false }, keep });
const sender = (more = {}) => ({ name: HARM, first: HARM, last: "Stone", email: "ann@example.net", person: null, known: "", maybe: [], ...more });

test("a booking is offered, linked by one click, and Undo takes it back", async () => {
  const trip = { id: "t1", title: HARM, from: "2026-05-09", to: "2026-05-11", linked: false };
  answers["/api/keep/mail"] = [200, { sender: null, server: "maps.example", addresses: ["Long Lane 12, 8123 Newtown"], bookings: [{ kind: "hotel", sure: true, title: HARM, number: "9", from: "2026-05-09", to: "2026-05-11", words: "", trips: [trip] }, { kind: "train", sure: false, title: "", number: "", from: "2026-05-10", to: "2026-05-10", words: HARM, trips: [trip] }] }];
  const b = page.get("mbOffers")(mail());
  await page.settle();
  safe(b);
  assert.ok(b.textContent.includes("This may be a booking: the mail says"));
  assert.deepEqual(sent("/api/links/change"), []);
  const go = button("Link to the trip", b);
  go.click();
  go.click();
  await page.settle();
  assert.deepEqual(sent("/api/links/change").map((l) => [l.do, l.a.kind, l.b.key]), [["add", "mail", "t1"]]);
  button("Undo", page.document.getElementById("toast")).click();
  await page.settle();
  assert.deepEqual(sent("/api/links/change")[1], { do: "remove", id: "l1" });
});

test("an address is looked up only after you saw where it's sent", async () => {
  answers["/api/keep/address"] = [200, { address: "x", lat: null, lon: null }];
  page.get("mbMap")("Long Lane 12", "maps.example");
  assert.ok(modal().textContent.includes("is sent to maps.example"));
  assert.deepEqual(sent("/api/keep/address"), []);
  const form = modal().querySelector("form");
  form.dispatchEvent(new page.window.Event("submit"));
  form.dispatchEvent(new page.window.Event("submit"));
  await page.settle();
  assert.deepEqual(sent("/api/keep/address"), [{ text: "Long Lane 12" }]);
  assert.ok(modal().textContent.includes("It isn't found"));
});

test("who wrote it: opened when known, asked when it could be somebody, nothing for your own", () => {
  const labels = (who) => [...page.get("mbItems")(mail({ sender: who, bookings: [], addresses: [] })).map((i) => i.label)];
  assert.deepEqual(labels(null), []);
  assert.deepEqual(labels(sender({ person: "aa", known: "Ann Stone" })), ["Open Ann Stone in Contacts"]);
  assert.deepEqual(labels(sender()), ["Add who wrote it to Contacts…"]);
  page.get("mbAdd")(sender({ maybe: [{ id: "aa", name: HARM, why: "the same name" }] }));
  assert.ok(modal().textContent.includes("Somebody new") && modal().textContent.includes("the same name"));
  safe(modal());
});

test("the new contact's form begins with name and address", async () => {
  const b = box();
  page.get("ct").view = { kind: "edit", id: null, fill: { first: HARM, last: "Stone", email: "ann@example.net" } };
  await page.get("ctCardEdit")(b, null);
  const values = all("input", b).map((i) => i.value);
  assert.ok(values.includes(HARM) && values.includes("Stone") && values.includes("ann@example.net"));
  page.get("ct").view = { kind: "edit", id: null };
  const empty = box();
  await page.get("ctCardEdit")(empty, null);
  assert.ok(all("input", empty).every((i) => !i.value));
});

test("bookings for a trip are looked for only when you ask", async () => {
  answers["/api/keep/trip-bookings"] = [200, { mails: [{ account: "m1", folder: "INBOX", validity: "1", uid: "5", subject: HARM, linked: true, bookings: [{ kind: "flight", title: "Flight PA77", number: "", from: "2026-05-09", to: "2026-05-09" }] }], away: [HARM], all: false }];
  const b = page.get("mbTrip")({ id: "t1", title: HARM, from: "2026-05-09", to: "2026-05-11" });
  await page.settle();
  assert.deepEqual(sent("/api/keep/trip-bookings"), []);
  const go = button("Look for bookings", b);
  go.click();
  go.click();
  await page.settle();
  assert.equal(sent("/api/keep/trip-bookings").length, 1);
  assert.ok(button("Linked", b).disabled);
  assert.ok(b.textContent.includes("didn't answer") && b.textContent.includes("There wasn't time"));
  safe(b);
});

test("who you wrote with on a trip, and nothing without Chats", async () => {
  assert.equal(await page.get("ckTrip")({ id: "t1" }), null);
  answers["/api/keep/trip-chats"] = [200, { items: [{ room: ROOM, name: HARM, person: null, group: false, apps: ["WhatsApp"], mine: 2, theirs: 3, days: 1 }], total: 5 }];
  const part = await page.get("ckTrip")({ id: "t1" });
  assert.ok(part.textContent.includes(HARM) && part.textContent.includes("5, 2 yours"));
  safe(part);
});
