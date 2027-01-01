// "Over the years" on a person's page (contacts.js): what it asks for, what it
// shows, and that both kinds of page have it. The people are made up.
import assert from "node:assert/strict";
import { test } from "node:test";
import { Page } from "./page.mjs";

const page = new Page();
page.load();
const OVER = { since: "2024-08-02", days: 7, years: [{ year: 2026, days: 5, photos: 4, events: 1, calls: 2, together: 1 }, { year: 2024, days: 2, photos: 1, events: 0, calls: 1, together: 2 }],
  trips: [{ id: "t1", title: "Two lakes", from: "2026-05-09", to: "2026-05-11", days: 2 }], towns: [["Lucerne", 3], ["Bern", 1]] };
const NONE = { since: null, days: 0, years: [], trips: [], towns: [] };
const CARD = { id: "0123456789abcdef", name: "Mira Falk", first: "Mira", last: "Falk", nickname: "", job: "", company: "", birthday: "", note: "", photo: false, initials: "MF", addresses: [],
  phones: [{ type: "mobile", value: "+41 79 555 01 01" }, { type: "work", value: "044 555 02 02" }], emails: [{ type: "home", value: "mira@example.org" }, { type: "work", value: "mira@work.example.org" }], monica: null, monicaOn: false };
const MONICAS = { id: 7, name: "Jonas Brandt", first: "Jonas", last: "Brandt", nickname: "", job: "", company: "", initials: "JB", color: "", starred: false, birthday: null, description: "", addresses: [], tags: [], notes: [], url: "http://monica.test/people/7",
  fields: [{ id: 1, kind: "email", type: "Email", value: "jonas@example.org" }, { id: 2, kind: "phone", type: "Phone", value: "079 555 03 03" }, { id: 3, kind: "", type: "Work phone", value: "044 555 04 04" }, { id: 4, kind: "", type: "Telegram", value: "@jonas" }] };

const over = (said) => { page.asked.length = 0; page.errors.length = 0; page.answer = (path) => (path.includes("part=over") ? [200, said] : [404, {}]); };
const sent = () => { const all = page.asked.filter((a) => a.path.includes("part=over")); assert.equal(all.length, 1, "asked once"); return Object.fromEntries(new URL(all[0].path, "http://adleros.test").searchParams); };
const shown = (box) => box.querySelectorAll(".td-line").map((l) => [l.querySelector("b").textContent, l.querySelector("small")?.textContent ?? "", l.querySelector(".td-side")?.textContent ?? ""]);

async function opened(p, said = OVER) {
  over(said);
  const box = page.get("ctOver")(p);
  assert.ok(box.hidden, "hidden until there's something");
  await page.settle();
  assert.deepEqual(page.errors, []);
  return box;
}

test("an address book's card sends its emails and phones", async () => {
  await opened(CARD);
  const { tz, ...rest } = sent();
  assert.deepEqual(rest, { part: "over", key: "0123456789abcdef", name: "Mira Falk", emails: "mira@example.org,mira@work.example.org", phones: "+41 79 555 01 01,044 555 02 02" });
  assert.ok(tz);
});

test("Monica's person sends the ones in their fields, and nothing else of them", async () => {
  await opened(MONICAS);
  const { tz, ...rest } = sent();
  assert.deepEqual(rest, { part: "over", key: "7", name: "Jonas Brandt", emails: "jonas@example.org", phones: "079 555 03 03,044 555 04 04" });
});

test("a card with no number and no email is asked about all the same", async () => {
  const box = await opened({ ...CARD, phones: [], emails: [] });
  assert.equal(sent().emails + sent().phones, "");
  assert.ok(!box.hidden);
});

test("both show a line for each year, the towns and the trips", async () => {
  for (const p of [CARD, MONICAS]) {
    const box = await opened(p);
    assert.ok(!box.hidden);
    assert.deepEqual(shown(box).slice(0, 2), [["2026", "4 photos, 1 event, 2 calls, 1 thing you did", "5 days"], ["2024", "1 photo, 1 call, 2 things you did", "2 days"]]);
    assert.deepEqual([shown(box)[2][0], shown(box)[2][2]], ["Two lakes", "2 days"]);
    const says = box.querySelector(".ct-last").textContent;
    assert.match(says, /^7 days together/);
    assert.match(says, /2024/);
    assert.match(says, /Mostly in Lucerne and Bern\./);
  }
});

test("hidden with no years, and when it can't be known", async () => {
  for (const p of [CARD, MONICAS]) assert.ok((await opened(p, NONE)).hidden);
  for (const status of [400, 409, 502]) {
    page.answer = () => [status, { error: "no" }];
    const box = page.get("ctOver")(CARD);
    await page.settle();
    assert.ok(box.hidden, `hidden at ${status}`);
  }
  assert.deepEqual(page.errors, []);
});

async function personPage(draw, p, said) {
  page.asked.length = 0;
  page.errors.length = 0;
  page.answer = (path) => (path.includes("part=over") ? [200, said] : /^\/api\/contacts\/(card|contact)\?id=/.test(path) ? [200, p] : [404, {}]);
  const main = page.document.createElement("div");
  page.document.body.append(main);
  page.get(`(id) => { ct.view = { kind: "person", id }; }`)(p.id);
  await page.get(draw)(main, p.id);
  await page.settle();
  const box = main.querySelector(".ct-over");
  main.remove();
  assert.ok(box, `${draw} has Over the years`);
  assert.deepEqual(page.errors, []);
  return box;
}

for (const [draw, p, emails] of [["ctCardPage", CARD, "mira@example.org,mira@work.example.org"], ["ctPersonPage", MONICAS, "jonas@example.org"]]) {
  test(`${draw} shows it`, async () => {
    const box = await personPage(draw, p, OVER);
    assert.equal(sent().emails, emails);
    assert.ok(!box.hidden);
    assert.equal(shown(box)[0][0], "2026");
  });
  test(`${draw} leaves it hidden with no years`, async () => assert.ok((await personPage(draw, p, NONE)).hidden));
}
