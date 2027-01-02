// The home screen's pages: adlerOS's own apps by kind, as they were before for
// whoever arranged them, a kind shared out over its pages, and Arrange by kind.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

let page, state;
beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  state = page.get("state");
});
// (Spread, since an array made inside the page isn't equal to one made here.)
const groups = () => [...page.get("homeGroups")()].map((g) => [g.name, [...g.items].map((i) => i.key.replace("adleros:", ""))]);
const apps = (n, genre) => Array.from({ length: n }, (_, i) => ({ id: `app${i}`, name: `App ${String(i).padStart(2, "0")}`, about: "", genre, url: "", up: true }));
/** How many apps each page got, drawn for a screen of so many across and a page. */
const drawn = (perRow, perPage) => {
  page.get("draw")(page.get("homeGroups")(), perRow, perPage);
  return page.document.querySelectorAll("#pages .app-grid").map((g) => [g.dataset.collection, g.children.length]);
};

test("by kind, every app once and none of the pages full", () => {
  state.admin = true;
  const now = groups();
  assert.deepEqual(now.map(([name, list]) => [name, list.length]), [["Your Day", 9], ["Listen & Watch", 6], ["Notes & Work", 9], ["Home & Away", 5], ["adlerOS", 8]]);
  assert.deepEqual(now.flatMap(([, list]) => list).sort(), [...page.get("OWN_APPS")].map((a) => a.id).sort());
  assert.deepEqual(now[2][1].slice(0, 4), ["luna", "notepad", "documents", "journal"]);
  state.admin = false;
  assert.ok(!groups().at(-1)[1].includes("terminal"));
});

test("one arranged by hand has the pages it had", () => {
  Object.assign(state, { admin: true, homePages: "before", order: { adleros: ["adleros:tasks", "adleros:calendar", "adleros:settings"] } });
  const now = groups();
  assert.deepEqual(now.map(([name, list]) => [name, list.length]), [["adlerOS", 5], ["Listen & Watch", 6], ["Your Day", 22], ["Notes & Documents", 4]]);
  assert.deepEqual(now[0][1], ["settings", "files", "app-store", "live-usage", "terminal"]);
  assert.deepEqual(now[2][1].slice(0, 5), ["tasks", "calendar", "today", "places", "trips"]);
});

test("a kind that needs several pages is shared out over them", () => {
  const size = page.get("pageSize");
  assert.equal(size(12, 6, 12), 12);
  assert.equal(size(13, 6, 12), 7); // not 12 and 1
  assert.equal(size(18, 6, 12), 12); // whole rows
  assert.equal(size(9, 4, 8), 5);
  for (const [row, whole] of [[4, 8], [4, 20], [6, 12], [6, 24], [3, 3], [1, 1]]) {
    for (let n = 1; n < 80; n++) {
      const s = size(n, row, whole), last = n - s * (Math.ceil(n / s) - 1);
      assert.ok(s <= whole && Math.ceil(n / s) === Math.ceil(n / whole) && last >= 1, `${n} at ${whole}`);
    }
  }
  state.homePages = "before";
  assert.equal(size(13, 6, 12), 12);
});

test("a new app goes on its kind's page, and the folders stay", () => {
  Object.assign(state, { collections: [{ id: "media", name: "Media" }], apps: apps(12, "media"), order: { media: ["folder:a", "app5"] }, folders: { a: { name: "Mine", collection: "media", apps: ["app0", "app1"] } } });
  assert.deepEqual(drawn(6, 12).filter(([c]) => c === "media"), [["media", 11]]);
  state.apps = apps(13, "media");
  assert.deepEqual(drawn(6, 12).filter(([c]) => c === "media"), [["media", 12]]);
  assert.deepEqual(groups().at(-1)[1].slice(0, 2), ["folder:a", "app5"]);
  assert.equal(groups().at(-1)[1].at(-1), "app12");
});

test("Arrange by kind shows the pages, then does it, and Undo takes it back", async () => {
  Object.assign(state, { homePages: "before", order: { adleros: ["adleros:tasks", "adleros:calendar"] } });
  let before = false;
  page.answer = (where, options) => {
    if (where.startsWith("/api/time?")) return [200, { rows: [["2026-05", 9, "mail", 500, 3], ["2026-05", 9, "store", 90, 1], ["2026-05", 9, "nextcloud", 900, 1]] }];
    if (where === "/api/settings") { before = JSON.parse(options.body).arrange !== null; return [200, { ok: true }]; }
    if (where === "/api/apps") return [200, { apps: [], homePages: before ? "kind" : "before", homeBefore: before, order: {} }];
    return [404, {}];
  };
  const posted = () => page.asked.filter((a) => a.method === "POST").map((a) => a.body.arrange);
  const press = (box, label) => page.document.querySelectorAll(`${box} button`).find((b) => b.textContent === label).dispatchEvent(new page.window.MouseEvent("click"));
  const menu = page.get("menuForItem")(page.get("$")("pages"));
  await menu.find((m) => m.label === "Arrange by kind…").run();
  assert.equal(posted().length, 0, "only shown so far");
  assert.deepEqual(page.document.querySelectorAll("#modal strong").map((s) => s.textContent), ["Your Day", "Listen & Watch", "Notes & Work", "Home & Away", "adlerOS"]);
  assert.ok(!page.document.querySelectorAll("#modal button").some((b) => b.textContent === "Put it back"));
  press("#modal", "Arrange");
  await page.settle();
  assert.deepEqual(posted()[0]["adleros-day"].slice(0, 4), ["adleros:mail", "adleros:tasks", "adleros:calendar", "adleros:today"]);
  assert.equal(posted()[0].adleros[0], "adleros:app-store");
  assert.equal(Object.values(posted()[0]).flat().length, page.get("OWN_APPS").length);
  assert.equal(state.homePages, "kind");
  press("#toast", "Undo");
  await page.settle();
  assert.equal(posted()[1], null);
  assert.equal(state.homePages, "before");
});

test("with how it was still kept, the dialog can put it back, and without Your Time it works too", async () => {
  state.homeBefore = true;
  await page.get("arrangeByKind")();
  const text = page.document.getElementById("modal").textContent;
  assert.ok(text.includes("Put it back") && !text.includes("use most"));
});
