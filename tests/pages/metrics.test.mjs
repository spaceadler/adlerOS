// Metrics (metrics.js): every metric with its switch and what it reads, a whole
// group at once, deleting what was kept only after a yes, your mood beside the
// messages, and nothing added up in the browser of what's off.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const EVIL = "<img src=x onerror=alert(1)> \u202egnp.exe";
const metric = (id, name, more = {}) => ({ id, name, about: `About ${name}.`, reads: ["One app", "Another"], shows: ["Your Day"], stored: [], ai: [], on: true, without: [], again: "Again at once.", kept: false, ...more });
const made = () => ({ groups: [
  { id: "people", name: "People", about: "Who.", metrics: [metric("calls", "Calls", { stored: [{ file: "data/calls.db", what: "Each call." }], ai: ["Contacts"] }), metric("texts", "Messages a day")] },
  { id: "mood", name: "Mood, and the rest", about: "How.", metrics: [metric("mood", "Mood"), metric("mood-tells", "What goes together"), metric("mood-texting", "Mood next to texting", { without: [] })] },
  { id: "machine", name: "Machine", about: "What.", metrics: [metric("time", "Your Time"), metric("note-numbers", "Notes in numbers"), metric("events", "Events"), metric("together", "You and them")] }] });
const view = () => ({ days: [{ day: "2026-05-01", mood: 4, yours: 5, theirs: 7 }, { day: "2026-05-02", mood: null, yours: 0, theirs: 0 }], people: [{ id: "aa", name: EVIL }], others: [{ id: "zz", name: "Ada Reed" }],
  mood: { label: "Mood", min: 0, max: 5 }, since: "2025-01-02", reading: false, shifted: false, said: { usual: 6, much: [20, 3.5], rest: [30, 3.1] } });

let page, now, texting;
const $$ = (s, from = page.document.getElementById("mt-main")) => from.querySelectorAll(s);
const named = (label, from = page.document) => $$("button", from).find((b) => b.textContent === label || b.getAttribute("aria-label") === label);
const press = async (label, from) => { const b = named(label, from); assert.ok(b, `a button ${label}`); b.click(); await page.settle(); };
const posted = () => page.asked.filter((a) => a.method === "POST" && a.path.startsWith("/api/metrics")).map((a) => [a.path, a.body]);
const said = () => page.document.getElementById("mt-main").textContent;
const of = (id) => now.groups.flatMap((g) => g.metrics).find((m) => m.id === id);
const open = async () => { await page.get("openMetrics")(); await page.settle(); };

beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  now = made();
  texting = [200, view()];
  page.answer = (path, options = {}) => {
    if (path.startsWith("/api/metrics/texting")) return texting;
    if (path === "/api/metrics") return [200, structuredClone(now)];
    const body = options.body ? JSON.parse(options.body) : {};
    if (path === "/api/metrics/turn") {
      for (const m of body.group ? now.groups.find((g) => g.id === body.group).metrics : [of(body.id)]) Object.assign(m, { on: body.on, kept: !body.on && m.stored.length > 0 });
      return [200, structuredClone(now)];
    }
    if (path === "/api/metrics/forget") { of(body.id).kept = false; return [200, structuredClone(now)]; }
    return [404, {}];
  };
});

test("every metric says what it reads, keeps and who can ask for it", async () => {
  await open();
  assert.equal($$(".mt-row").length, 9);
  assert.ok(said().includes("9 things counted or compared, all of them on"));
  const calls = $$(".mt-row")[0].textContent;
  for (const words of ["About Calls.", "One app and Another", "Your Day", "Each call. In data/calls.db.", "An AI or a key that may use Contacts can ask for it."]) assert.ok(calls.includes(words), words);
  assert.ok($$(".mt-row")[1].textContent.includes("No AI and no key can ask for it."));
  assert.ok($$(".mt-row")[1].textContent.includes("Nothing. It's worked out when it's shown"));
});

test("a switch turns one off, and a whole group at once", async () => {
  await open();
  await press("Calls");
  assert.equal(named("Calls").getAttribute("aria-checked"), "false");
  assert.ok(said().includes("1 of them off"));
  await press("All of Mood, and the rest");
  assert.deepEqual(posted(), [["/api/metrics/turn", { id: "calls", on: false }], ["/api/metrics/turn", { group: "mood", on: false }]]);
  assert.equal(named("All of Mood, and the rest").getAttribute("aria-checked"), "false");
  assert.ok(named("All of People").getAttribute("aria-checked") === "true"); // one of them still is
});

test("one that didn't take goes back", async () => {
  await open();
  const answer = page.answer;
  page.answer = (path, options) => (path === "/api/metrics/turn" ? [500, {}] : answer(path, options));
  await press("Calls");
  assert.equal(named("Calls").getAttribute("aria-checked"), "true");
});

test("what was kept goes only after a yes", async () => {
  await open();
  assert.equal(named("Delete what's kept…"), undefined);
  await press("Calls");
  await press("Delete what's kept…");
  assert.ok(page.document.getElementById("modal").textContent.includes("Each call. This can't be undone."));
  await press("Cancel");
  assert.equal(posted().length, 1);
  await press("Delete what's kept…");
  await press("Delete");
  assert.deepEqual(posted().at(-1), ["/api/metrics/forget", { id: "calls" }]);
  assert.equal(named("Delete what's kept…"), undefined);
});

test("one that needs another says so", async () => {
  of("mood-texting").without = ["Mood"];
  await open();
  assert.ok(said().includes("Nothing is worked out, since it needs Mood, which is off."));
  assert.equal(page.asked.filter((a) => a.path.startsWith("/api/metrics/texting")).length, 0);
});

test("mood beside the messages, for everybody or one person", async () => {
  await open();
  const box = page.document.getElementById("mt-texting"), pick = $$("select", box)[0];
  assert.deepEqual($$("option", pick).map((o) => o.textContent), ["With everybody", EVIL, "Somebody else…"]);
  assert.equal($$("img", box).length, 0);
  assert.ok(box.textContent.includes("On days with more than 6 messages (20 days), Mood was 3.5 on average. On days without (30 days), it was 3.1."));
  assert.ok(!box.textContent.includes("because"));
  assert.deepEqual($$(".fe-col", box).map((c) => c.getAttribute("aria-label")).map((s) => s.split(": ")[1]), ["4", "nothing entered", "12 messages, 5 from you", "0 messages, 0 from you"]);
  pick.value = "aa";
  pick.dispatchEvent(new page.window.Event("change"));
  await page.settle();
  assert.ok(page.asked.at(-1).path.includes("person=aa"));
  const again = $$("select", box)[0];
  again.value = "more"; // who died, is archived or is never to be suggested isn't offered first
  again.dispatchEvent(new page.window.Event("change"));
  assert.ok($$("option", box).some((o) => o.textContent === "Ada Reed"));
});

test("without Mood or Chats there's nothing in its place", async () => {
  texting = [404, { error: "Chats isn't connected" }];
  await open();
  assert.equal(page.document.getElementById("mt-texting").textContent, "");
  assert.ok(!said().includes("isn't connected"));
});

test("what's off isn't added up in the browser", async () => {
  const on = page.get("mtOn");
  assert.equal(await on("note-numbers"), true);
  await open();
  await press("Notes in numbers");
  assert.equal(await on("note-numbers"), false);
  page.asked.length = 0;
  await assert.rejects(page.get("nnLook")(), /This is off/);
  assert.equal(page.asked.length, 0);
  await press("Mood");
  of("mood-tells").without = ["Mood"];
  await open();
  assert.equal(await on("mood-tells"), false);
});

test("when the switches can't be read, nothing is added up", async () => {
  page.answer = () => [500, {}];
  assert.equal(await page.get("mtOn")("note-numbers"), false);
  page.answer = () => [200, structuredClone(now)];
  assert.equal(await page.get("mtOn")("note-numbers"), true);
});

test("Your Time stops counting at once when it's turned off here", async () => {
  const yt = page.get("yt");
  await open();
  assert.equal(yt.on, true);
  await press("Your Time", page.document.getElementById("mt-main")); // not the page of that name
  assert.equal(yt.on, false);
});

test("it's a page of Overview, and Settings has a button for it", () => {
  assert.ok(page.get("TD_TABS").metrics);
  assert.ok(page.get("OPENERS").metrics);
});
