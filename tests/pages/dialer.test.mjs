// Phone's Recents (dialer.js): what you take out there is forgotten on the
// server too, and the shorter list is sent.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Event_, Page } from "./page.mjs";

const page = new Page();
page.load();
const RECENTS = [{ number: "0795550101", name: "Mira Falk", at: 1700000300000 }, { number: "0315550909", name: "", at: 1700000200000 }, { number: "0795550101", name: "Mira Falk", at: 1700000100000 }];
const main = page.document.createElement("div");
page.document.body.append(main);
let menu;
page.get("(seen) => { openMenu = (x, y, items) => seen(items); }")((items) => { menu = items; });
const left = () => JSON.parse(page.window.localStorage.getItem("adleros.phone")).recents;
const posts = (path) => page.asked.filter((a) => a.path === path && a.method === "POST").map((a) => a.body);

beforeEach(async () => {
  await page.settle();
  page.timers.clear();
  page.asked.length = 0;
  page.errors.length = 0;
  page.answer = () => [200, { ok: true }];
  page.window.localStorage.setItem("adleros.phone", JSON.stringify({ favorites: [{ name: "Mira Falk", number: "0795550101", type: "mobile" }], recents: RECENTS }));
  page.get("phRecents")(main);
});

test("Remove from Recents forgets that call and no other", async () => {
  const rows = main.querySelectorAll(".ph-row-box");
  assert.equal(rows.length, 3);
  rows[0].dispatchEvent(new Event_("contextmenu", { bubbles: true, clientX: 1, clientY: 1 }));
  menu.find((m) => m.label === "Remove from Recents").run();
  await page.settle();
  assert.deepEqual(posts("/api/phone/forget"), [{ at: RECENTS[0].at, number: "0795550101" }]);
  assert.deepEqual(left(), RECENTS.slice(1));
  await page.wait(300);
  assert.deepEqual(posts("/api/phone").map((b) => b.data.recents), [RECENTS.slice(1)]);
});

test("Clear forgets all of them and keeps the favorites", async () => {
  main.querySelectorAll("button").find((b) => b.textContent === "Clear").click();
  await page.settle();
  assert.deepEqual(posts("/api/phone/forget"), [{ all: true }]);
  assert.deepEqual(left(), []);
  await page.wait(300);
  const [sent] = posts("/api/phone");
  assert.deepEqual([sent.data.recents.length, sent.data.favorites.length], [0, 1]);
});

test("a server that's away doesn't stop it", async () => {
  page.answer = () => { throw new Error("away"); };
  main.querySelectorAll("button").find((b) => b.textContent === "Clear").click();
  await page.settle();
  assert.deepEqual(left(), []);
  assert.deepEqual(page.errors, []);
});

test("calling someone forgets nothing", async () => {
  page.get("phCall")("044 555 02 02", "Jonas Brandt");
  await page.settle();
  assert.deepEqual(posts("/api/phone/forget"), []);
  assert.equal(left().length, 4);
});
