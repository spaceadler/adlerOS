// Suggestions (suggest.js): the part in Your Day, the line in an app, the page
// with its switches, saying no and taking it back, and that a button only ever
// opens something, whatever the words in it are.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const EVIL = "<img src=x onerror=alert(1)> \u202egnp.exe";
const thing = (kind, key, title) => ({ kind, key, title, at: {}, start: "2026-05-20", end: "", where: [], who: [], names: [], about: "", outside: true });
const ONE = { kind: "trip-coming", name: "What a trip still needs", key: "t1", what: EVIL, why: `It begins tomorrow. ${EVIL}`, say: "Open it", do: "open", fill: {}, about: [thing("trip", "t1", EVIL)], person: "" };
const MIRA = { kind: "birthday", name: "Birthdays nothing is planned for", key: "aa", what: "Mira's birthday", why: "It's on Tuesday.", say: "Make a task", do: "task", fill: { title: "Mira's birthday", due: "2026-05-19" }, about: [thing("person", "aa", "Mira")], person: "aa" };
const KINDS = [{ id: "birthday", name: MIRA.name, about: "In the two weeks before one", reads: ["Contacts", "Tasks"], private: false, page_only: false, on: true, why: "" }, { id: "pattern", name: "Side by side", about: "Together, not why", reads: ["Mood"], private: true, page_only: true, on: false, why: "Mood isn't set up." }];

let page, replies;
const $$ = (s, from = page.document) => from.querySelectorAll(s);
const button = (label, from) => $$("button", from).find((b) => b.textContent === label || b.getAttribute("aria-label") === label);
const press = async (label, from) => { const b = button(label, from); assert.ok(b, `a button ${label}`); b.click(); await page.settle(); };
const posted = () => page.asked.filter((a) => a.method === "POST").map((a) => [a.path, a.body]);
const put = async (node) => { page.document.body.append(node); await page.settle(); return node; };
// What its menu offers, without drawing it.
const menuOf = (s, then = () => {}) => { let items; page.window.openMenu = (x, y, got) => { items = got; }; $$(".sg-more", page.get("sgRow")(s, then))[0].click(); return items; };

beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  replies = { "": [200, { items: [ONE, MIRA] }], "/all": [200, { items: [ONE], kinds: KINDS, at: 1767350000, looking: false, no: 1 }], "/dismissed": [200, { items: [{ kind: "trip-coming", name: ONE.name, key: "t9", at: 1767350000, what: EVIL }], more: 0, never: [{ person: "bb", name: EVIL }] }] };
  page.answer = (path) => (path.startsWith("/api/suggest") ? replies[path.slice("/api/suggest".length).split("?")[0]] || [200, { ok: true }] : [404, {}]);
});

test("a few in Your Day, and none is no part at all", async () => {
  const nodes = await page.get("sgDay")();
  assert.equal(nodes.length, 2);
  assert.ok(page.asked.some((a) => a.path === "/api/suggest?for=day"));
  assert.equal($$("img", nodes[0]).length, 0);
  assert.ok(nodes[0].textContent.includes(EVIL));
  replies[""] = [200, { items: [] }];
  assert.equal(await page.get("sgDay")(), null);
  assert.ok(page.get("TD_PARTS").find((p) => p.id === "suggestions"));
});

test("a line in an app: asked for once, and nothing when it doesn't answer", async () => {
  const slot = await put(page.get("sgLine")("trips"));
  assert.equal($$(".sg-row", slot).length, 2);
  await put(page.get("sgLine")("trips"));
  assert.equal(page.asked.filter((a) => a.path === "/api/suggest?for=trips").length, 1);
  replies[""] = [500, {}];
  assert.equal($$(".sg-row", await put(page.get("sgLine")("books"))).length, 0);
});

test("the menu says no in three ways, and each can be undone", async () => {
  let again = 0;
  const ways = [["Not this one", "no", { kind: "birthday", key: "aa" }, "back", { kind: "birthday", key: "aa" }], ["Not this kind", "kind", { kind: "birthday", on: false }, "kind", { kind: "birthday", on: true }],
    ["Never suggest this person", "never", { person: "aa", on: true }, "never", { person: "aa", on: false }]];
  for (const [label, path, body, undo, back] of ways) {
    page.asked.length = 0;
    menuOf(MIRA, () => again++).find((i) => i.label === label).run();
    await page.settle();
    await press("Undo");
    assert.deepEqual(posted(), [[`/api/suggest/${path}`, body], [`/api/suggest/${undo}`, back]], label);
  }
  assert.equal(again, 6);
  assert.equal(menuOf(ONE).some((i) => i.label === "Never suggest this person"), false);
});

test("a button only opens: nothing is sent", async () => {
  const fills = { open: {}, task: MIRA.fill, plan: { id: "7", title: EVIL }, trip: { title: EVIL, from: "2026-05-20", to: "2026-05-21" }, photos: { day: "2026-05-20" }, links: {}, link: {}, meal: { day: "2026-05-20", slug: "soup", id: "r1", name: EVIL }, mood: {} };
  assert.deepEqual(Object.keys(page.get("SG_DO")).sort(), Object.keys(fills).sort());
  for (const [way, fill] of Object.entries(fills)) {
    page.asked.length = 0;
    const row = await put(page.get("sgRow")({ ...ONE, do: way, fill, about: [thing("trip", "t1", EVIL), thing("photo", "p1", EVIL)] }, () => {}));
    await press("Open it", row);
    assert.deepEqual(posted(), [], way);
  }
  assert.equal($$("img").filter((i) => i.getAttribute("src") === "x").length, 0);
});

test("the page: the switches, what was said no to, and bringing it back", async () => {
  await page.get("openSuggestions")();
  await page.settle();
  const main = page.document.getElementById("sg-main");
  for (const words of [EVIL, "Only shown on this page.", "Mood isn't set up."]) assert.ok(main.textContent.includes(words), words);
  assert.equal($$("img", main).length, 0);
  assert.deepEqual($$("[role=switch]", main).map((b) => b.getAttribute("aria-checked")), ["true", "false"]);
  page.asked.length = 0;
  $$("[role=switch]", main)[0].click();
  await page.settle();
  await press("Bring it back", main);
  await press("Allow again", main);
  await press("Look again", main);
  assert.deepEqual(posted(), [["/api/suggest/kind", { kind: "birthday", on: false }], ["/api/suggest/back", { kind: "trip-coming", key: "t9" }], ["/api/suggest/never", { person: "bb", on: false }], ["/api/suggest/look", {}]]);
});

test("a switch that didn't take goes back", async () => {
  await page.get("openSuggestions")();
  await page.settle();
  replies["/kind"] = [500, {}];
  const b = $$("[role=switch]", page.document.getElementById("sg-main"))[0];
  b.click();
  await page.settle();
  assert.equal(b.getAttribute("aria-checked"), "true");
});
