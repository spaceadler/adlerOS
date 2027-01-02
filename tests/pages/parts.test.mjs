// The new parts where the page shows them: a day's calls, people, trips and
// films, what search finds inside more apps, and that the page and the server
// name the same parts.
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import { test } from "node:test";
import { Page, STATIC } from "./page.mjs";

const page = new Page();
page.load();
const words = (part, got, week = false) => { const out = page.get("LB_PARTS")[part](got, week); return out && [out[0], ...out.slice(1).map((n) => [n.querySelector("b").textContent, n.querySelector("small")?.textContent ?? "", n.querySelector(".td-side")?.textContent ?? ""])]; };
const server = (file, name) => { const text = fs.readFileSync(path.join(STATIC, "../features", file), "utf8"), from = text.indexOf(`\n${name} = {`); return [...text.slice(from, text.indexOf("}\n", from)).matchAll(/"(\w+)":/g)].map((m) => m[1]); };

test("a day's calls, people, trips and films", () => {
  const call = { day: "2026-05-10", at: null, number: "", person: null, name: "Jonas Brandt", them: true, text: "About the boat" };
  assert.deepEqual(words("calls", { total: 2, items: [call, { ...call, them: false, text: "", person: "x", name: "Mira Falk" }] }), ["Calls (2)", ["Jonas Brandt", "Called you · About the boat", ""], ["Mira Falk", "You called", ""]]);
  const who = { id: null, name: "Ravi Stone", days: 2, how: ["photos", "calls", "events", "together"] };
  assert.deepEqual(words("people", { total: 1, items: [who] }), ["Who you were with (1)", ["Ravi Stone", "In photos, on the phone, at an event, together", ""]]);
  assert.equal(words("people", { total: 1, items: [who] }, true)[1][2], "2 days");
  assert.equal(words("trips", { items: [{ id: "t1", title: "Two lakes", from: "2026-05-09", to: "2026-05-11" }] })[1][0], "Two lakes");
  assert.deepEqual(words("videos", { items: [{ kind: "film", title: "Paper Moons", times: 1 }, { kind: "series", title: "Harbour Lights", times: 2 }] }), ["Watched", ["Paper Moons", "", ""], ["Harbour Lights", "2 episodes", ""]]);
});

test("nothing from that day shows nothing", () => {
  for (const part of ["calls", "people", "trips", "videos"]) assert.ok(!words(part, { total: 0, items: [] }), part);
});

test("search shows what it found inside and opens it", () => {
  const found = { trips: { kind: "trip", key: "t1", title: "Two lakes", sub: "2026-05-09 to 2026-05-11" }, places: { kind: "place", key: "1", title: "Boathouse", sub: "Lucerne" }, recipes: { kind: "recipe", key: "lentil-soup", title: "Lentil soup", sub: "Dinner" }, documents: { kind: "document", key: "42", title: "Kayak receipt", sub: "2026-05-09" }, code: { kind: "repo", key: "toni/kayak-log", title: "toni/kayak-log", sub: "" }, torrents: { kind: "torrent", key: "a", title: "tinylinux-12.iso", sub: "systems" } };
  const opened = [];
  page.get("(seen) => { lkOpen = (t) => seen(t.kind); openRecipes = (r) => seen(r.slug); }")((x) => opened.push(x));
  for (const [where, item] of Object.entries(found)) {
    page.get("(w, items) => { looking.found[w] = { items }; }")(where, [item]);
    const [row] = page.get("searchInside")(where);
    assert.deepEqual([row.in, row.name, row.key], [where, item.title, `${where}:${item.key}`]);
    if (where === "trips") assert.ok(!row.sub.includes("2026-05-09"), "the days in words");
    page.get("openInside")(where, item);
  }
  assert.deepEqual(opened, ["trip", "place", "lentil-soup", "document", "repo", "torrent"]);
});

test("the page and the server name the same parts", () => {
  const same = (a, b, what) => assert.deepEqual([...a].sort(), [...b].sort(), what);
  same(Object.keys(page.get("YS_GROWN")), [...server("years.py", "GROWN"), "commits"], "how years compare");
  same(Object.keys(page.get("INSIDE")), server("inside.py", "INSIDE"), "search");
  const days = server("lookback.py", "PARTS");
  for (const part of Object.keys(page.get("LB_PARTS")).filter((p) => p !== "chats")) assert.ok(days.includes(part), `the server has no ${part} of a day`);
  assert.ok(!days.includes("chats") && page.get("lbPath")("chats", "2026-05-10", "2026-05-10").startsWith("/api/chats/days?")); // not among what an AI may ask for
  for (const part of ["people", "calls"]) for (const list of ["YR_PARTS", "YV_PARTS", "YR_ERAS", "TP_PARTS"]) assert.ok(page.get(list).includes(part), `${part} in ${list}`);
});
