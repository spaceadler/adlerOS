// Places' Live view, who's on it, Drive in Car mode, and the map's own style.
// Every name, place and number here is made up.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Page } from "./page.mjs";

const NOW = 1800000000, HOSTILE = `<img src=x onerror=alert(1)>"'`;
const person = (more = {}) => ({ id: "person.robin", name: "Robin", mine: false, agreed: "2026-12-01", canAsk: true, canRing: true, exact: true, at: NOW - 180, place: "", home: false, known: true, lat: 10.5, lon: 20.5, accuracy: 60, battery: 64, gone: false, ringing: false, silent: false, ...more });
let page, world;

beforeEach(() => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  world = { connected: true, devices: [person()], liveFor: 0, map: { file: null, wrong: [] }, fail: false };
  page.answer = (path, options = {}) => {
    const what = options.body ? JSON.parse(options.body) : {};
    if (path === "/api/map") return [200, world.map];
    if (path === "/api/live/list" && options.method !== "POST") return [200, { connected: world.connected, devices: world.devices.map((d) => ({ id: d.id, mine: d.mine, agreed: d.agreed, notify: "mobile_app_robin", battery: "", show: ["exact", "ring"] })) }];
    if (path === "/api/live/list") return [200, {}];
    if (path === "/api/live/choices") return [200, { choices: world.devices.map((d) => ({ id: d.id, kind: "person", name: d.name, notify: "", battery: "" })).concat({ id: "person.kim", kind: "person", name: "Kim", notify: "", battery: "" }), phones: ["mobile_app_robin"] }];
    if (path === "/api/live/ring") return [200, {}];
    if (path === "/api/live/look") world.liveFor = what.on ? 900 : 0;
    if (path.startsWith("/api/live")) return world.fail ? [502, { error: "Home Assistant doesn't answer." }] : [200, { connected: world.connected, now: NOW, liveFor: world.liveFor, devices: world.connected ? world.devices : [] }];
    return [404, {}];
  };
});
const text = (id) => page.document.getElementById(id)?.textContent ?? "";
const button = (words, within = page.document) => within.querySelectorAll("button").find((b) => b.textContent.startsWith(words));
const asked = (path, method = "GET") => page.asked.filter((a) => a.path.startsWith(path) && a.method === method);
async function open() { page.get("openPlaces")(); await page.settle(); await page.settle(); }

test("Places opens on Live, with a place, an age, how sure it is and the battery", async () => {
  await open();
  assert.equal(page.get("wr").view, "live");
  const said = text("wl-list");
  for (const words of ["Robin", "On the way", "3 minutes ago", "give or take", "64%", "Ring", "Directions"]) assert.ok(said.includes(words), `${words} in ${said}`);
});

test("without Home Assistant it opens on Timeline, and Live says how to connect", async () => {
  world.connected = false;
  await open();
  assert.equal(page.get("wr").view, "day");
  button("Live", page.document.getElementById("wr-main")).click();
  await page.settle();
  assert.match(text("wl-list"), /Connect Home Assistant first/);
});

test("nobody on the list: it says that being in Home Assistant isn't enough", async () => {
  world.devices = [];
  await open();
  assert.match(text("wl-list"), /Nobody is on the map yet/);
});

test("looking alone doesn't ask a phone, Follow live does, and leaving stops it", async () => {
  await open();
  assert.equal(asked("/api/live/look", "POST").length, 0);
  button("Follow live").click();
  await page.settle();
  assert.deepEqual(asked("/api/live/look", "POST").map((a) => a.body.on), [true]);
  assert.match(text("wl-say"), /Live, 15 min left/);
  page.get("wrTo")("day");
  await page.settle();
  assert.deepEqual(asked("/api/live/look", "POST").map((a) => a.body.on), [true, false]);
});

test("nothing is asked for while the page is hidden, or once it's closed", async () => {
  await open();
  const tick = async () => { const before = asked("/api/live?").length; await page.get("wlTick")(); await page.settle(); return asked("/api/live?").length - before; };
  assert.equal(await tick(), 1);
  page.document.hidden = true;
  assert.equal(await tick(), 0);
  page.document.hidden = false;
  page.document.getElementById("places").hidden = true;
  assert.equal(await tick(), 0);
});

test("an old place looks old and says so", async () => {
  world.devices = [person({ at: NOW - 3 * 86400 }), person({ id: "person.kim", name: "Kim", at: null, known: false, lat: undefined, lon: undefined, battery: undefined })];
  await open();
  const rows = page.document.getElementById("wl-list").querySelectorAll(".td-line");
  assert.ok(rows.every((r) => r.classList.contains("wl-old")));
  assert.match(rows[0].textContent, /Last heard of 3 days ago/);
  assert.match(rows[1].textContent, /Doesn't share a place now/);
});

test("a name made to do harm is only text", async () => {
  world.devices = [person({ name: HOSTILE, place: HOSTILE })];
  await open();
  const main = page.document.getElementById("wr-main");
  assert.ok(main.textContent.includes(HOSTILE));
  assert.equal(main.querySelectorAll("img").filter((i) => i.hasAttribute("onerror")).length, 0);
  page.get("wlTo")("share");
  await page.settle();
  assert.ok(main.textContent.includes(HOSTILE));
  assert.equal(main.querySelectorAll("img").filter((i) => i.hasAttribute("onerror")).length, 0);
});

test("Home Assistant away: what it said last stays, with a word about it", async () => {
  await open();
  world.fail = true;
  await page.get("wlTick")();
  assert.match(text("wl-say"), /Home Assistant doesn't answer\. This is what it said last/);
  assert.match(text("wl-list"), /Robin/);
});

test("the page on sharing says what it means, since when, and how to stop", async () => {
  await open();
  button("Who's on the map").click();
  await page.settle();
  const said = text("wr-main");
  for (const words of ["Said yes on ", "2026", "Take off the map", "How you stop", "Location sent", "doesn't show a message", "writes no place down"]) assert.ok(said.includes(words), words);
});

test("somebody else isn't put on the map without their yes", async () => {
  await open();
  page.get("wlTo")("share");
  await page.settle();
  button("Kim").click();
  const form = page.document.getElementById("modal").querySelector("form"), ticks = form.querySelectorAll("input");
  const send = async () => { form.dispatchEvent(new page.window.Event("submit", { bubbles: true })); await page.settle(); };
  await send();
  assert.equal(asked("/api/live/list", "POST").length, 0);
  assert.match(form.textContent, /only when they said yes/);
  ticks[1].checked = true;
  await send();
  const [{ body }] = asked("/api/live/list", "POST");
  assert.deepEqual([body.put.id, body.put.mine, body.put.agreed], ["person.kim", false, true]);
});

test("nothing of a place is kept in the browser", async () => {
  await open();
  const store = page.window.localStorage;
  for (let i = 0; i < store.length; i++) assert.ok(!/10\.5|20\.5|Robin/.test(store.getItem(store.key(i))), store.key(i));
});

// ------------------------------------------------------------- Drive

test("speed and heading come from the phone, else from two places", () => {
  const step = page.get("hudStep"), at = (lat, lon, s, more = {}) => ({ lat, lon, at: s * 1000, sure: 5, speed: NaN, heading: NaN, ...more });
  assert.equal(step(null, at(0, 0, 0)).speed, null);
  const told = step(null, at(0, 0, 0, { speed: 20, heading: 90 }));
  assert.deepEqual([told.speed, told.heading], [20, 90]);
  const east = step(step(null, at(0, 0, 0)), at(0, 0.0009, 5)); // 100 m in 5 s
  assert.ok(Math.abs(east.speed - 20) < 0.5 && Math.abs(east.heading - 90) < 0.5);
  const still = step(east, at(0, 0.0009, 6, { speed: 0.2 }));
  assert.deepEqual([still.speed, still.heading], [0, east.heading]); // at a light it doesn't spin
  const jump = step(east, at(1, 1, 7));
  assert.equal(jump.speed, east.speed);
  assert.deepEqual([page.get("hudSpeed")(20, false), page.get("hudSpeed")(20, true), page.get("hudSpeed")(null, false)], ["72", "45", "–"]);
  assert.deepEqual([0, 44, 359].map(page.get("hudWay")), ["North", "North east", "North"]);
});

test("Drive works without a map or a position, and says why", async () => {
  page.window.isSecureContext = false;
  page.get("hudOpen")();
  await page.settle();
  assert.match(text("hud-wrong"), /https address/);
  assert.match(text("hud"), /No directions here/);
  assert.match(text("hud-others"), /Robin/);
  page.get("hudClose")();
  assert.equal(page.document.getElementById("hud"), null);
});

test("Drive follows the browser's position, and lets go of it when closed", async () => {
  let tell, cleared = null;
  page.window.navigator.geolocation = { watchPosition: (ok) => { tell = ok; return 7; }, clearWatch: (id) => { cleared = id; } };
  page.get("winSave")("adleros.hud", { mph: false });
  page.get("hudOpen")();
  tell({ coords: { latitude: 1, longitude: 2, accuracy: 5, speed: 25, heading: 180 } });
  await page.settle();
  assert.equal(text("hud-fast"), "90");
  assert.equal(text("hud-heading"), "South");
  assert.ok(!page.asked.some((a) => JSON.stringify(a).includes("latitude") || /lat=|lon=/.test(a.path)));
  page.get("hudClose")();
  assert.equal(cleared, 7);
});

// --------------------------------------------------------------- the map

test("the map's style asks nobody but adlerOS", () => {
  for (const look of [{}, { dark: false }, { dark: true, tilt: true, language: "ar" }]) {
    const style = page.get("mapStyle")({ url: "/api/map/file/home.pmtiles" }, look), said = JSON.stringify(style);
    assert.equal(style.glyphs, undefined);
    assert.equal(style.sprite, undefined);
    for (const [where] of said.matchAll(/https?:\/\/[^"/]+/g)) assert.equal(where, "http://adleros.test");
  }
});

test("without a file there's no ground, and the map says how to get one", async () => {
  const box = page.document.createElement("div");
  page.document.body.append(box);
  assert.equal(await page.get("mapGround")(box), null);
  assert.equal(box.childNodes.length, 0);
  await page.get("mapHow")();
  assert.match(text("modal"), /agent\/get-map\.sh switzerland/);
});
