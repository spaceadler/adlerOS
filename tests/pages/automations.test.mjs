// The Automations window (automations.js, automations-form.js): the list, the
// steps built from what the server says there is, the try, the yes a serious
// one needs, and that a stranger's words are only ever text.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const EVIL = "<img src=x onerror=alert(1)> \u202egnp.exe {title}";
const text = (name, needed, fields = []) => ({ name, kind: "text", about: `The ${name}`, needed, fields, pick: null, hints: [] });
const PARTS = {
  apps: [{ id: "mail", name: "Mail", private: true, outside: true, events: { new: "A mail came in" }, between: false }, { id: "brandnew", name: "Brand New", private: false, outside: false, events: { bloom: "A flower opened" }, between: true }, { id: "calendar", name: "Calendar", private: true, outside: false, events: {}, between: true }],
  fields: [{ id: "title", says: "Its title", outside: true, always: false }, { id: "day", says: "The day", outside: false, always: true }],
  facts: [{ id: "title", says: "its title", kind: "text", how: ["has", "is", "one_of"], always: false }, { id: "weekday", says: "the day of the week", kind: "weekday", how: ["one_of"], always: true }, { id: "now", says: "what's on then", kind: "now", how: ["is"], always: true }],
  hours: [1, 6], starts: [{ name: "Pay", when: { kind: "event", app: "mail", event: "new" }, if: [], do: [{ tool: "tasks_add", args: { title: "Pay {title}" } }] }],
  tools: [{ id: "tasks_add", title: "Add a task", app: "tasks", appName: "Tasks", about: "Adds a task.", level: 2, private: true, takes: [text("title", true, ["title", "day"]), text("list", false)] },
    { id: "home_do", title: "Switch something", app: "home", appName: "Home", about: "Switches.", level: 3, private: false, takes: [{ ...text("id", true), pick: "device" }, { ...text("do", true), hints: ["on", "off"] }] }],
};
const ONE = { id: "a1", name: EVIL, on: true, when: PARTS.starts[0].when, if: [], do: PARTS.starts[0].do, why: "", sentence: `When ${EVIL}`, problem: "", last: { id: 4, state: "done", at: 1767350000, did: [] } };
const LIST = { all: { on: true, why: "" }, automations: [ONE] };
const ASK = { yes: "abc", tool: "home_do", title: "Switch something", app: "home", level: 3, why: "it changes your house", fields: [{ name: "id", about: "", value: "light.desk", says: "Desk" }], present: { known: true, rows: [{ name: "state", now: "off", then: "on" }], note: "" }, depends: { known: true, links: [] }, undoable: true, mail: [], out: false, anyone: true };
const RUN = { id: 4, automation: "a1", name: EVIL, at: 1767350000, because: EVIL, state: "done", said: "", depth: 1, did: [{ title: "Add a task", app: "tasks", state: "done", error: "", undo: true, fields: [{ name: "title", about: "", value: EVIL }] }] };
const TRIED = { sentence: "When a mail came in, add a task", looked: 3, would: 2, unknown: 0, own: 0, often: true, full: false, rows: [{ at: 1767350000, because: EVIL, outside: true, do: [{ title: "Add a task", app: "tasks", wrong: "", fields: [{ name: "title", about: "", value: EVIL }] }] }] };

let page, main, replies;
const $$ = (s, from = main) => from.querySelectorAll(s);
const button = (label, from = main) => $$("button", from).find((b) => b.textContent === label || b.getAttribute("aria-label") === label);
const press = async (label, from) => { const b = button(label, from); assert.ok(b, `a button ${label}`); b.click(); await page.settle(); };
const field = (label) => $$("input, select, textarea").find((i) => i.getAttribute("aria-label") === label);
const put = (label, value, type = "input") => { const f = field(label); assert.ok(f, label); f.value = value; f.dispatchEvent(new page.window.Event(type)); };
const posted = (path) => page.asked.filter((a) => a.path === `/api/automations${path}` && a.method === "POST").map((a) => a.body);
const safe = (from) => { assert.equal($$("img", from).filter((i) => !i.getAttribute("src").startsWith("/static/") && !i.classList.contains("ac-icon")).length, 0); assert.ok(from.textContent.includes("<img src=x") && from.textContent.includes("U+202E") && !from.textContent.includes("\u202e")); };

beforeEach(async () => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  replies = { "": [200, LIST], "/parts": [200, PARTS], "/test": [200, TRIED], "/save": [200, LIST], "/turn": [200, { ...LIST, all: { on: false, why: "" } }], "/history": [200, { runs: [RUN], more: false, days: 90 }], "/undo": [200, { ...RUN, did: [{ ...RUN.did[0], state: "undone", undo: false }] }], "/things": [200, { things: [{ key: "light.desk", title: "Desk", about: "Study", starts: "" }] }] };
  page.answer = (path, options) => { const r = path.startsWith("/api/automations") && replies[path.slice("/api/automations".length).split("?")[0]]; return typeof r === "function" ? r(JSON.parse(options.body)) : r || [404, {}]; };
  await page.get("openAutomations")();
  await page.settle();
  main = page.document.getElementById("au-main");
  page.asked.length = 0;
});

test("the list: a stranger's words are text, and each and all can be turned off", async () => {
  safe(main);
  const [all, one] = $$("[role=switch]");
  assert.deepEqual([all.getAttribute("aria-checked"), one.getAttribute("aria-checked")], ["true", "true"]);
  one.click();
  await page.settle();
  assert.deepEqual(posted("/turn"), [{ id: "a1", on: false }]);
  $$("[role=switch]")[0].click();
  await page.settle();
  assert.deepEqual(posted("/turn")[1], { on: true });
});

test("the steps are made from what there is, and a new app is among them", async () => {
  await press("New");
  put("What happens", "brandnew bloom", "change");
  await press("Next");
  await press("Add a condition");
  put("Compared with", "invoice");
  await press("Next");
  put("What it does", "tasks_add", "change");
  put("Title", "Look at ");
  const chip = button("Its title");
  assert.ok(chip.classList.contains("outside") && !button("The day").classList.contains("outside"));
  chip.click();
  assert.equal($$(".au-field").filter((f) => f.querySelector(".outside")).length, 1, "only the title takes one");
  await press("Next");
  const given = { name: "", when: { kind: "event", app: "brandnew", event: "bloom" }, if: [{ what: "title", how: "has", to: "invoice" }], do: [{ tool: "tasks_add", args: { title: "Look at {title}" } }] };
  assert.deepEqual(posted("/test"), [given]);
  assert.deepEqual(posted("/save"), [], "nothing is saved by trying");
  safe(main);
  assert.match(main.textContent, /2 times, out of 3 times/);
  assert.match(main.textContent, /more than 20 times within an hour/);
  await press("Save, leave it off");
  assert.deepEqual(posted("/save"), [{ ...given, on: false }]);
});

test("a time has only what a time has", async () => {
  await press("New");
  await press("It's a time");
  await press("Sat");
  put("At", "07:30");
  await press("Next");
  await press("Add a condition");
  assert.deepEqual(field("What").children.map((o) => o.getAttribute("value")), ["weekday", "now"]);
  await press("Next");
  put("What it does", "tasks_add", "change");
  assert.ok(!button("Its title") && button("The day"));
  await press("Next");
  assert.deepEqual(posted("/test")[0].when, { kind: "time", how: "daily", at: "07:30", days: [0, 1, 2, 3, 4, 5] });
});

test("a serious one shows what it touches, and is saved only after each tick", async () => {
  replies["/save"] = (body) => (body.yes ? [200, LIST] : [409, { error: "yes", asks: [ASK] }]);
  await press("Pay");
  await press("Do");
  put("What it does", "home_do", "change");
  await press("Find it…");
  const modal = page.document.getElementById("modal");
  modal.querySelector("input").value = "desk";
  modal.querySelector("form").dispatchEvent(new page.window.Event("submit"));
  await page.settle();
  modal.querySelector(".au-open").click();
  assert.equal(field("Id").value, "light.desk");
  await press("on");
  await press("Next");
  await press("Save and turn it on");
  const warn = modal.querySelector(".au-warn");
  assert.match(warn.textContent, /Desk/);
  assert.match(warn.textContent, /Somebody else can set this off/);
  const allow = button("Allow it", warn);
  assert.ok(allow.disabled);
  allow.click();
  assert.equal(posted("/save").length, 1);
  const tick = warn.querySelector("input");
  tick.checked = true;
  tick.dispatchEvent(new page.window.Event("change"));
  allow.click();
  await page.settle();
  assert.deepEqual(posted("/save")[1].yes, ["abc"]);
  assert.deepEqual(posted("/save")[1].do, [{ tool: "home_do", args: { id: "light.desk", do: "on" } }]);
});

test("saying no saves nothing", async () => {
  replies["/save"] = [409, { error: "yes", asks: [{ ...ASK, mail: ["ann@example.org"] }] }];
  await press("Pay");
  await press("Try it");
  await press("Save and turn it on");
  const modal = page.document.getElementById("modal");
  assert.match(modal.textContent, /ann@example\.org/);
  await press("Cancel", modal);
  assert.equal(posted("/save").length, 1);
  assert.ok(button("Save and turn it on"), "the form is still there");
});

test("the history says why and what, and undoes", async () => {
  await press("History");
  safe(main);
  await press("Undo");
  assert.deepEqual(posted("/undo"), [{ run: 4, which: 0 }]);
  assert.ok(!button("Undo"));
  assert.match(main.textContent, /Undone/);
});

test("what the server says no to is said, and nothing is lost", async () => {
  replies["/save"] = [400, { error: "That can't be done by an automation." }];
  await press("Pay");
  await press("Try it");
  await press("Save and turn it on");
  assert.match(main.textContent, /That can't be done by an automation\./);
  await press("Do");
  assert.equal(field("Title").value, "Pay {title}");
  assert.deepEqual(page.errors, []);
});
