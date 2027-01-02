// Whose a chat is, somebody's chats on their page, and who's waiting
// (chats-people.js): drawn as text, a guess shown as one, undone when you
// want, and nothing there at all without Chats.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const HARM = `<img src=x onerror="alert(1)">'"&lt;b&gt;`, ROOM = "!ann:test", NOW = Date.now();
const chat = (more = {}) => ({ id: ROOM, name: "Ann", picture: "", app: "whatsapp", app_name: "WhatsApp", direct: true, bot: false, encrypted: false, unread: 0, mentions: 0, last: null, ...more });
const unknown = { ask: true, person: null, name: "", how: "", no: false, maybe: [{ id: "aa", name: HARM, why: "a name like it" }] };
const person = (more = {}) => ({ ready: true, chats: [], mine: 0, theirs: 0, years: [], maybe: [], ...more });

let page, s;
const all = (selector, from = page.document) => from.querySelectorAll(selector);
const sent = (what) => page.asked.filter((a) => a.method === "POST" && a.path === `/api/chats/${what}`).map((a) => a.body);
const button = (text, from = page.document) => all("button", from).find((b) => b.textContent.includes(text));

beforeEach(async () => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  s = { chats: [chat()], who: unknown, person: person(), waiting: [], refuse: 0 };
  page.answer = (path, options = {}) => {
    const url = new URL(path, "http://adleros.test"), what = url.pathname.replace("/api/chats/", "");
    if (!url.pathname.startsWith("/api/chats/")) return [404, {}];
    if (s.refuse) return [s.refuse, { error: "Chats isn't connected" }];
    if (options.method === "POST") return [200, what === "who" ? { ...s.who, was: s.was ?? null } : { ok: true }];
    if (what === "status") return [200, { connected: true, url: "http://m", user: "@me:test", ready: true, error: "" }];
    if (what === "list") return [200, { ready: true, at: 5, invites: 0, chats: s.chats, archive: [] }];
    if (what === "messages") return [200, { room: ROOM, encrypted: false, messages: [], older: "", newer: "", late: {} }];
    if (what === "news") return [200, { at: 5, reset: false, rooms: [] }];
    return [200, structuredClone({ who: s.who, person: s.person, waiting: { items: s.waiting } }[what] || {})];
  };
  await page.settle();
  page.errors.length = 0;
});

test("a chat's header asks who it is, and a guess is only that", async () => {
  await page.get("chGoTo")(ROOM);
  await page.settle();
  const b = all(".ch-who button")[0];
  assert.equal(b.textContent, "Who is this?");
  b.click();
  const items = all("#menu button").map((x) => x.textContent);
  assert.ok(items.some((t) => t.includes(HARM) && t.includes("a name like it")));
  assert.equal(all("#menu img").length, 0);
  button("None of my contacts", page.document.getElementById("menu")).click();
  await page.settle();
  assert.deepEqual(sent("who"), [{ room: ROOM, person: "" }]);
  assert.deepEqual(page.errors, []);
});

test("one that's known opens their contact, and what you said can be taken back", () => {
  const menu = (got) => [...page.get("cwMenu")(chat(), got, () => {}).map((i) => i.label)];
  assert.deepEqual(menu({ ...unknown, person: "aa", name: "Mira", how: "number", maybe: [] }), ["Open their contact", "Somebody else…", "None of my contacts"]);
  assert.deepEqual(menu({ ...unknown, person: "aa", name: "Mira", how: "said", maybe: [] }), ["Open their contact", "Somebody else…", "None of my contacts", "Forget what I said"]);
  assert.deepEqual(menu({ ...unknown, how: "said", no: true, maybe: [] }), ["Pick a contact…", "Forget what I said"]);
  assert.equal(page.get("cwId")("7"), 7);
  assert.equal(page.get("cwId")("0123456789abcdef"), "0123456789abcdef");
});

test("a group and a bridge aren't asked about", async () => {
  for (const c of [chat({ direct: false }), chat({ bot: true })]) assert.equal(page.get("cwHead")(c).children.length, 0);
  await page.settle();
  assert.equal(page.asked.filter((a) => a.path.includes("/who")).length, 0);
});

test("on a contact's page: their chats, the newest first, and maybe more", async () => {
  s.person = person({ mine: NOW - 5 * 864e5, theirs: NOW - 4 * 864e5, chats: [{ room: "!1:t", name: HARM, app: "signal", app_name: "Signal", old: false, how: "said", time: NOW }, { room: "!2:t", name: "Mira", app: "whatsapp", app_name: "WhatsApp", old: true, how: "said", time: 0 }], maybe: [{ room: "!3:t", name: "mira", app: "telegram", app_name: "Telegram", why: "a name like it" }] });
  const p = { id: "aa", name: "Mira Falk" }, box = page.get("cwSection")(p, page.get("cwPerson")("aa"));
  assert.ok(box.hidden);
  await page.settle();
  assert.ok(!box.hidden);
  assert.deepEqual(all(".td-line b", box).map((b) => b.textContent), [HARM, "Mira", "mira"]);
  assert.equal(all("img", box).length, 0);
  assert.match(box.querySelector(".ct-last").textContent, /^Last written: you on .*, they on .*\.$/);
  button("It's them", box).click();
  await page.settle();
  all(".ct-x", box)[0].click();
  await page.settle();
  assert.deepEqual(sent("who"), [{ room: "!3:t", person: "aa" }, { room: "!1:t", person: "" }]);
  assert.deepEqual(page.errors, []);
});

test("messages are in Over the years, with or without the rest", async () => {
  const lines = async (years, over) => {
    const before = page.answer;
    page.answer = (path, o) => (path.includes("part=over") ? over : before(path, o));
    const box = page.get("ctOver")({ id: "aa", name: "Mira", phones: [], emails: [] }, Promise.resolve(person({ years })));
    await page.settle();
    page.answer = before;
    return box.hidden ? null : all(".td-line", box).map((l) => `${l.querySelector("b").textContent}: ${l.querySelector("small").textContent}`);
  };
  const over = [200, { since: "2024-08-02", days: 2, years: [{ year: 2024, days: 2, photos: 1 }], trips: [], towns: [] }];
  assert.deepEqual(await lines([[2026, 40], [2024, 1]], over), ["2026: 40 messages", "2024: 1 photo, 1 message"]);
  assert.deepEqual(await lines([[2026, 40]], [502, {}]), ["2026: 40 messages"]);
  assert.deepEqual(await lines([], over), ["2024: 1 photo"]);
  assert.equal(await lines([], [502, {}]), null);
});

test("who's waiting, without what they wrote, and Not waiting", async () => {
  s.waiting = [{ room: ROOM, message: "$1", name: HARM, person: null, app: "whatsapp", app_name: "WhatsApp", time: NOW - 5 * 36e5 }];
  const rows = await page.get("cwWaiting")();
  assert.equal(rows.length, 1);
  assert.equal(rows[0].querySelector("b").textContent, HARM);
  assert.equal(all("img", rows[0]).length, 0);
  button("Not waiting", rows[0]).click();
  await page.settle();
  assert.deepEqual(sent("waiting"), [{ room: ROOM, until: NOW - 5 * 36e5 }]);
  s.waiting = [];
  assert.equal(await page.get("cwWaiting")(), null);
});

test("a day's messages", () => {
  const [title, one, two] = page.get("LB_PARTS").chats({ total: 9, items: [{ room: ROOM, name: HARM, person: null, group: false, apps: ["Signal", "WhatsApp"], mine: 2, theirs: 4, days: 1 }, { room: "!g", name: "Climbing", person: null, group: true, apps: ["WhatsApp"], mine: 3, theirs: 0, days: 1 }] });
  assert.equal(title, "Messages (9)");
  assert.deepEqual([one, two].map((n) => [n.querySelector("b").textContent, n.querySelector("small").textContent, n.querySelector(".td-side").textContent]), [[HARM, "Signal, WhatsApp", "6, 2 yours"], ["Climbing", "A group, WhatsApp", "3"]]);
  assert.ok(!page.get("LB_PARTS").chats({ total: 0, items: [] }));
});

test("without Chats there's nothing and no error", async () => {
  for (const code of [409, 502]) {
    s.refuse = code;
    const box = page.get("cwSection")({ id: "aa", name: "Mira" }, page.get("cwPerson")("aa")), head = page.get("cwHead")(chat());
    await page.settle();
    assert.ok(box.hidden);
    assert.equal(head.children.length, 0);
  }
  s.refuse = 409;
  assert.equal(await page.get("cwWaiting")(), null);
  assert.equal(await page.get("tdDone")("chats"), null);
  assert.deepEqual(page.errors, []);
});
