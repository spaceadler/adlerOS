// Chats (chats.js, chats-room.js, chats-write.js), drawn by the page's own
// code from answers made up here: what somebody means harm with stays text,
// a message sent again is the same one, and a bridge's command is asked about.
import assert from "node:assert/strict";
import { beforeEach, test } from "node:test";
import { Event_, Page } from "./page.mjs";

const ROOM = "!ann:test", T = 1_790_000_000_000;
const HARM = `<img src=x onerror="alert(1)"><script>alert(2)</script>'"&lt;b&gt;`;
const chat = (more = {}) => ({ id: ROOM, name: "Ann", picture: "", app: "whatsapp", app_name: "WhatsApp", direct: true, bot: false, encrypted: false, unread: 0, mentions: 0, last: null, ...more });
const msg = (n, more = {}) => ({ id: `$${n}`, sender: "@whatsapp_1:test", name: "Ann", picture: "", mine: false, time: T + n * 1000, kind: "text", text: `words ${n}`, edited: false, reply: null, file: null, reactions: [], ...more });
const file = (more = {}) => ({ media: "test/one", thumb: "", name: "boat.jpg", type: "image/jpeg", size: 2048, w: 400, h: 300, duration: 0, ...more });

let page, s;
const $ = (id) => page.document.getElementById(id);
const all = (selector, from = page.document) => from.querySelectorAll(selector);
const node = (id) => all(".ch-msg").find((n) => n.dataset.id === id);
const asked = (what, method) => page.asked.filter((a) => a.path.startsWith(`/api/chats/${what}`) && (!method || a.method === method));
const button = (text, from = page.document) => all("button", from).find((b) => b.textContent === text);
const key = (target, name, more = {}) => target.dispatchEvent(new Event_("keydown", { bubbles: true, key: name, ...more }));

function answer(path, options = {}) {
  const url = new URL(path, "http://adleros.test"), what = url.pathname.replace("/api/chats/", ""), q = url.searchParams;
  if (!url.pathname.startsWith("/api/chats/")) return [200, {}];
  if (s.refuse[what]) return s.refuse[what](options, q);
  if (what === "status") return [200, { connected: s.connected, url: "http://m", user: "@me:test", ready: true, error: "", tell_text: false, quiet: false }];
  if (what === "list") return [200, structuredClone({ ready: true, at: s.at, invites: s.invites, chats: s.chats })];
  if (what === "news") return [200, { at: s.at, reset: false, rooms: s.moved.splice(0) }];
  if (what === "messages") {
    const got = q.get("before") ? s.before : q.get("after") ? s.after : { messages: s.messages, older: s.older, newer: "", late: s.late };
    return [200, structuredClone({ room: q.get("room"), encrypted: false, ...got, messages: [...got.messages].reverse() })];
  }
  if (what === "around") return [200, structuredClone({ room: ROOM, encrypted: false, messages: s.around, older: "s1", newer: "s9", late: {} })];
  if (what === "search") return [200, { results: s.found, count: s.found.length, words: [], next: "" }];
  if (what === "send" || what === "file") { s.sent++; return [200, { ok: true, id: `$sent${s.sent}` }]; }
  return [200, { ok: true }];
}
async function open(more = {}) {
  Object.assign(s, more);
  page.get("openChats")();
  await page.settle();
  all(".ch-row").find((r) => r.dataset.id === ROOM)?.click();
  await page.settle();
}
async function write(text, enter = {}) {
  const box = $("ch-text");
  box.value = text;
  box.dispatchEvent(new Event_("input"));
  key(box, "Enter", enter);
  await page.settle();
}

beforeEach(async () => {
  page = new Page();
  assert.deepEqual(page.load(), []);
  s = { connected: true, at: 5, invites: 0, chats: [chat()], messages: [msg(1), msg(2)], older: "", late: {}, moved: [], found: [], sent: 0, refuse: {}, around: [], before: null, after: null };
  page.answer = answer;
  await page.settle();
  page.errors.length = 0;
});

test("the window opens with its list and a chat, newest last, without an error", async () => {
  await open({ chats: [chat({ unread: 1, last: { id: "$2", kind: "image", text: "", sender: "x", name: "Ann", mine: false, time: T } }), chat({ id: "!b:test", name: "WhatsApp bridge", bot: true }), chat({ id: "!o:test", name: "Hut trip", old: true })], invites: 1 });
  assert.deepEqual(all(".ch-row").map((r) => r.dataset.id), [ROOM, "!o:test"]); // the bridge is apart, an old chat isn't
  assert.match(all(".ch-row")[0].textContent, /Ann.*Photo/);
  assert.match($("ch-rows").textContent, /asks you into a chat/);
  assert.deepEqual(all("#ch-side .mu-nav").map((n) => n.querySelector("span").textContent), ["All chats", "Unread", "WhatsApp", "Bridges", "Chats settings"]);
  assert.deepEqual(all(".ch-msg").map((n) => n.dataset.id), ["$1", "$2"]);
  assert.equal(all(".ch-day").length, 2); // the day, and where the new ones begin
  assert.deepEqual(asked("read", "POST").map((a) => a.body), [{ room: ROOM, id: "$2" }]);
  assert.deepEqual(page.errors, []);
});

test("names, text and files that mean harm are drawn as text", async () => {
  const harm = msg(1, { name: HARM, sender: "@whatsapp_9:test", text: HARM, reply: { id: "$0", name: HARM, mine: false, kind: "text", text: HARM }, reactions: [{ key: HARM, count: 1, mine: false, who: [HARM] }] });
  const files = [msg(2, { kind: "file", text: HARM, file: file({ name: HARM }) }), msg(3, { kind: "image", text: "", file: file({ media: "../../evil?x", thumb: "http://evil.test/a.png" }) }), msg(4, { kind: "image", text: "", file: file({ name: HARM, w: "1; background: url(http://evil.test)", h: HARM }) }), msg(5, { kind: "emote", text: HARM }), msg(6, { kind: "location", text: HARM, place: `geo:${HARM}` })];
  await open({ chats: [chat({ name: HARM, direct: false, app_name: HARM, last: { id: "$1", kind: "text", text: HARM, sender: "x", name: HARM, mine: false, time: T } })], messages: [harm, ...files], found: [{ ...harm, room: ROOM, chat: HARM, app: "whatsapp", app_name: HARM, archived: false }] });
  page.get("chSearch")("script");
  await page.wait(500);
  assert.ok(all(".ch-row.found").length);
  const box = $("chats");
  assert.equal(all("script", box).length + all("iframe", box).length, 0);
  assert.ok(box.textContent.includes(HARM));
  for (const n of all("*", box)) {
    for (const k of n.attributes_.keys()) assert.ok(!/^on/i.test(k), `${n.localName} has ${k}`);
    for (const k of ["src", "href"]) if (n.hasAttribute(k)) assert.match(n.getAttribute(k), /^\/(api\/chats\/media|static)\//);
    assert.ok(!/url\(/.test(n.style.cssText || ""));
  }
  assert.ok(all("#ch-messages .ch-text").filter((n) => !n.getAttribute("class").includes("odd")).every((n) => n.getAttribute("dir") === "auto" || n.querySelector("bdi")));
  assert.deepEqual(page.errors, []);
});

test("addresses in a text are links to what they say, and only the web, mail and phone", () => {
  const links = (text) => {
    const out = page.get("chText")(text), box = page.document.createElement("div");
    box.append(...out);
    if (!all("a", box).some((a) => a.textContent !== a.getAttribute("href"))) assert.ok(text.startsWith(box.textContent.slice(0, 4)));
    return all("a", box).map((a) => [a.textContent, a.getAttribute("href"), a.getAttribute("rel"), a.getAttribute("target"), a.getAttribute("referrerpolicy")]);
  };
  const as = (shown, href = shown) => [shown, href, "noopener noreferrer", "_blank", "no-referrer"];
  assert.deepEqual(links("see https://example.org/a?b=1. Or (http://example.org/x_(y)), ok"), [as("https://example.org/a?b=1"), as("http://example.org/x_(y)")]);
  assert.deepEqual(links("mailto:ann@example.org tel:+41795550101"), [as("mailto:ann@example.org"), as("tel:+41795550101")]);
  for (const bad of ["javascript:alert(1)", "data:text/html,x", "file:///etc/passwd", "vbscript:x", "intent://x", "https://bank.example@evil.test/", "https://", "//evil.test", "ftp://a.test"]) assert.deepEqual(links(bad), [], bad);
  // A site written with a letter that looks like another shows what it is.
  const [[shown, href]] = links("https://\u0430pple.com/login");
  assert.equal(shown, href);
  assert.match(shown, /^https:\/\/xn--/);
  assert.match(links("https://good.test\\.evil.test/")[0]?.[0] || "https://good.test/", /^https:\/\/good\.test\//);
});

test("a message that failed stays, and Retry sends the same one", async () => {
  await open();
  let fail = true;
  s.refuse.send = (options) => (fail ? [502, { error: "Matrix didn't answer" }] : [200, { ok: true, id: "$new" }]);
  await write("hello");
  assert.equal($("ch-text").value, "");
  const failed = all(".ch-msg.failed");
  assert.equal(failed.length, 1);
  assert.match(failed[0].textContent, /hello.*Not sent.*Matrix didn't answer\./);
  fail = false;
  s.messages.push(msg(3, { id: "$new", mine: true, text: "hello" }));
  button("Retry", failed[0]).click();
  await page.settle();
  const sent = asked("send", "POST").map((a) => a.body);
  assert.equal(sent.length, 2);
  assert.match(sent[0].txn, /^[A-Za-z0-9_-]{8,64}$/);
  assert.deepEqual(sent[1], sent[0]);
  assert.equal(all(".ch-msg").filter((n) => n.textContent.includes("hello")).length, 1);
  assert.ok(node("$new").classList.contains("mine"));
  await write("another");
  assert.notEqual(asked("send", "POST").at(-1).body.txn, sent[0].txn);
});

test("the keyboard on the screen doesn't come by itself, and stays after sending", async () => {
  await open();
  await page.wait(50);
  assert.equal(page.document.activeElement, $("ch-text")); // with a mouse the cursor is there already
  const tap = new Event_("mousedown", { bubbles: true });
  all(".ch-send")[0].dispatchEvent(tap);
  assert.ok(tap.defaultPrevented); // so the tap doesn't take the cursor away

  const was = page.get("matchMedia");
  page.window.matchMedia = (media) => ({ ...was(media), matches: media.includes("coarse") });
  page.get("chShut")();
  page.document.activeElement?.blur?.();
  all(".ch-row").find((r) => r.dataset.id === ROOM).click();
  await page.wait(50);
  assert.ok($("ch-text"));
  assert.notEqual(page.document.activeElement, $("ch-text"));
});

test("Shift and Enter is a new line, and an answer names its message", async () => {
  await open();
  await write("one", { shiftKey: true });
  await write("one", { isComposing: true });
  assert.equal(asked("send").length, 0);

  all("button", node("$1")).find((b) => b.title === "Reply").click();
  await write("yes");
  assert.equal(asked("send")[0].body.reply, "$1");
  await write("no");
  assert.equal(asked("send")[1].body.reply, undefined);
});

test("reactions to older messages join those there are, once, also when loaded later", async () => {
  const thumbs = (who, mine = false) => ({ key: "\u{1F44D}", count: who.length, mine, who });
  await open({ messages: [msg(5, { reactions: [thumbs(["Bob"])] }), msg(6)], older: "s5", late: { $1: [thumbs(["Ann"])] } });
  const counts = (id) => all(".ch-reactions button", node(id)).map((b) => [b.textContent, b.title]);
  assert.deepEqual(counts("$5"), [["\u{1F44D}", "Bob"]]);
  s.before = { messages: [msg(1, { reactions: [thumbs(["Me"], true), { key: "!", count: 1, mine: false, who: ["Cy"] }] }), msg(2)], older: "", newer: "", late: {} };
  await page.get("chMore")("older");
  await page.settle();
  assert.deepEqual(all(".ch-msg").map((n) => n.dataset.id), ["$1", "$2", "$5", "$6"]);
  assert.deepEqual(counts("$1"), [["\u{1F44D}2", "Me, Ann"], ["!", "Cy"]]);
  // The newest page again, twice, with one more: nobody counts twice.
  s.late = { $1: [thumbs(["Ann", "Dan"])] };
  await page.get("chCatch")();
  await page.get("chCatch")();
  assert.deepEqual(counts("$1")[0], ["\u{1F44D}3", "Me, Ann, Dan"]);
});

test("what's new comes by itself: edited, deleted and added", async () => {
  await open({ messages: [msg(1), msg(2), msg(3)] });
  const kept = node("$1");
  Object.assign(s, { at: 6, moved: [ROOM], messages: [msg(1), msg(3, { text: "other words", edited: true }), msg(4)] });
  await page.wait(5000);
  assert.deepEqual(all(".ch-msg").map((n) => n.dataset.id), ["$1", "$3", "$4"]);
  assert.match(node("$3").textContent, /other words.*edited/);
  assert.equal(node("$1"), kept); // not drawn again
});

test("a command is asked about first, every time", async () => {
  const asking = [];
  let yes = false;
  const ask = () => page.get("(run) => { confirmDialog = run; }")(async (q) => { asking.push(q); return yes; });
  ask();
  await open();
  await write("!wa logout");
  assert.equal(asked("send").length, 0);
  assert.equal($("ch-text").value, "!wa logout"); // still there
  assert.match(asking[0].body, /command to the WhatsApp bridge/);
  yes = true;
  await write("!wa logout");
  await write("ok\n !wa help");
  assert.equal(asking.length, 3);
  assert.ok(asked("send").every((a) => a.body.bot === true));
  await write("plain!");
  assert.equal(asking.length, 3);
  assert.equal(asked("send").at(-1).body.bot, undefined);
  // The server knows better than the page: asked then, and the same message sent.
  s.refuse.send = (options) => (JSON.parse(options.body).bot ? [200, { ok: true, id: "" }] : [409, { error: "A command", bot: true }]);
  await write("hm");
  const [first, again] = asked("send").slice(-2).map((a) => a.body);
  assert.equal(asking.length, 4);
  assert.deepEqual(again, { ...first, bot: true });
  yes = false;
  await write("hm no");
  assert.equal(all(".ch-msg.failed").length, 1);
});

test("in a bridge's own chat everything is a command, files too", async () => {
  const asking = [];
  page.get("(run) => { confirmDialog = run; }")(async (q) => { asking.push(q); return false; });
  await open({ chats: [chat({ bot: true })] });
  page.get("chPick")("bots");
  all(".ch-row")[0].click();
  await page.settle();
  await write("help");
  page.get("chAttach")(ROOM, [{ name: "a.txt", size: 3, type: "text/plain" }]);
  await write("");
  assert.equal(asking.length, 2);
  assert.equal(asked("send").length + asked("file").length, 0);
  assert.equal(all("button", node("$1")).some((b) => b.title === "React"), false);
});

test("files go with the words under the first, and not when they're too big", async () => {
  await open();
  page.get("chAttach")(ROOM, [{ name: "a b.txt", size: 3, type: "text/plain" }, { name: "c.bin", size: 4, type: "" }, { name: "big", size: 200 * 1024 * 1024, type: "" }]);
  await write("look");
  const sent = asked("file", "PUT").map((a) => Object.fromEntries(new URL(a.path, "http://x").searchParams));
  assert.deepEqual(sent.map((q) => [q.name, q.caption, q.room]), [["a b.txt", "look", ROOM], ["c.bin", undefined, ROOM]]);
  assert.notEqual(sent[0].txn, sent[1].txn);
  assert.equal(asked("send").length, 0);
});

const seg = (kind, ...body) => [0xff, kind, (body.length + 2) >> 8, (body.length + 2) & 255, ...body];
const letters = (text) => [...text].map((c) => c.charCodeAt(0));
// Exif with a turn of 6 and a place, as a phone writes it, in either order of bytes.
const exif = (little) => {
  const n = (v, size) => { const out = Array.from({ length: size }, (_, i) => v >>> (8 * (size - 1 - i)) & 255); return little ? out.reverse() : out; };
  return [...letters("Exif"), 0, 0, ...letters(little ? "II" : "MM"), ...n(42, 2), ...n(8, 4), ...n(2, 2), ...n(0x8825, 2), ...n(4, 2), ...n(1, 4), ...n(60, 4), ...n(0x0112, 2), ...n(3, 2), ...n(1, 4), ...n(6, 2), 0, 0, ...n(0, 4), ...letters("PLACE 31.9N")];
};
const scan = [...seg(0xda, 1, 2, 3), 1, 0xff, 0, 0xff, 0xd0, 7, 0xff, 0xff, 0xc4, 0, 3, 9, ...seg(0xda, 4), 5];

test("a photo goes without the place it was taken, and the right way up", async () => {
  await open();
  const clean = page.get("chNoPlace"), kept = [...seg(0xe2, ...letters("ICC_PROFILE"), 0, 1), ...seg(0xdb, 8, 8)];
  for (const little of [true, false]) {
    const photo = Uint8Array.from([0xff, 0xd8, ...seg(0xe1, ...exif(little)), ...seg(0xe1, ...letters("http://ns.adobe.com/xap/1.0/ PLACE")), ...seg(0xed, ...letters("PLACE")), ...seg(0xfe, ...letters("PLACE")), ...kept, ...scan, 0xff, 0xd9, ...letters("a film with a PLACE")]);
    const out = clean(photo), text = String.fromCharCode(...out);
    assert.ok(!text.includes("PLACE") && !text.includes("adobe"));
    assert.equal(page.get("chTurn")(out.subarray(12)), 6);
    assert.deepEqual([...out.slice(38)], [...kept, ...scan, 0xff, 0xd9]);
    assert.deepEqual([...clean(out)], [...out]);
  }
  const png = (kind, ...body) => [0, 0, 0, body.length, ...letters(kind), ...body, 1, 2, 3, 4], head = [0x89, 0x50, 0x4e, 0x47, 13, 10, 26, 10];
  assert.deepEqual([...clean(Uint8Array.from([...head, ...png("IHDR", 1), ...png("eXIf", 9), ...png("iTXt", 9), ...png("IDAT", 2), ...png("IEND"), 7]))], [...head, ...png("IHDR", 1), ...png("IDAT", 2), ...png("IEND")]);
  assert.throws(() => clean(Uint8Array.from([0xff, 0xd8, 0xff, 0xe1, 0xff, 0xff, 1])), /damaged/);
  assert.throws(() => clean(Uint8Array.from([0xff, 0xd8, 1, 2, 3])), /damaged/);
  assert.deepEqual([...clean(Uint8Array.from([1, 2, 3]))], [1, 2, 3]);

  const photo = Uint8Array.from([0xff, 0xd8, ...seg(0xe1, ...exif(true)), ...scan, 0xff, 0xd9]);
  const jpeg = Object.assign(new Blob([photo], { type: "image/jpeg" }), { name: "a.jpg" });
  page.get("chAttach")(ROOM, [jpeg, { name: "a.mp4", size: 5, type: "video/mp4" }]);
  assert.equal(all(".ch-place").length, 1);
  await write("here");
  for (let i = 0; i < 20 && asked("file", "PUT").length < 2; i++) await page.settle();
  const sent = asked("file", "PUT").map((a) => a.body ?? a.options?.body);
  assert.equal(sent.length, 2);
  assert.ok(!(await sent[0].text()).includes("PLACE"));
  assert.ok(photo.length > sent[0].size);
});

test("an old chat and an encrypted one can't be written in", async () => {
  await open({ chats: [chat({ encrypted: true }), chat({ id: "!o:test", name: "Hut trip", old: true })] });
  assert.equal($("ch-text"), null);
  assert.match($("ch-pane").textContent, /Open it in Element/);
  assert.equal(asked("messages").length, 0);
  all(".ch-row")[1].click();
  await page.settle();
  assert.equal($("ch-text"), null);
  assert.equal(all("button", node("$1")).some((b) => b.title === "Reply"), false);
  assert.equal(asked("read").length, 0);
});

test("an old chat goes on in its live one, which opens by the old one's id as well", async () => {
  await open({ chats: [chat(), chat({ id: "!o:test", name: "Bob", old: true, goes_on: true })], refuse: { "go-on": () => { s.chats = [chat(), chat({ id: "!n:test", name: "Bob", before: "!o:test" })]; return [200, { room: "!n:test" }]; } } });
  all(".ch-row").find((r) => r.dataset.id === "!o:test").click();
  await page.settle();
  all("#ch-pane .ch-closed button")[0].click();
  await page.settle();
  assert.deepEqual(asked("go-on", "POST").map((a) => a.body), [{ room: "!o:test" }]);
  assert.ok($("ch-text"));
  page.get("chShut")();
  page.get("chOpen")("!o:test");
  await page.settle();
  await write("hi again");
  assert.equal(asked("send", "POST").at(-1).body.room, "!n:test");
});

test("what the old chat has is read there, and not answered or marked as read", async () => {
  await open({ messages: [msg(1, { old: true }), msg(2, { old: true })] });
  assert.equal(all("button", node("$2")).some((b) => b.title === "Reply"), false);
  assert.equal(asked("read", "POST").length, 0);
});

test("found elsewhere: opened around it, and back to the newest", async () => {
  await open({ around: [msg(1, { id: "$far", text: "long ago" })], messages: [msg(1, { reply: { id: "$far", name: "Ann", mine: false, kind: "text", text: "long ago" } })] });
  all(".ch-quote")[0].click();
  await page.settle();
  assert.equal(asked("around").length, 1);
  assert.deepEqual(all(".ch-msg").map((n) => n.dataset.id), ["$far"]);
  Object.assign(s, { at: 7, moved: [ROOM] });
  await page.wait(5000);
  assert.equal($("ch-down").hidden, false);
  assert.equal($("ch-down").textContent, "New messages");
  $("ch-down").click();
  await page.settle();
  assert.deepEqual(all(".ch-msg").map((n) => n.dataset.id), ["$1"]);
});

test("connecting: the password goes once and isn't left in the page", async () => {
  await open({ connected: false });
  const [user, word] = all("#ch-main input");
  assert.match($("ch-main").textContent, /doesn't keep it/);
  user.value = "me";
  word.value = "right horse";
  s.connected = true;
  all("#ch-main form")[0].dispatchEvent(new Event_("submit"));
  await page.settle();
  assert.deepEqual(asked("connect").map((a) => a.body), [{ user: "me", password: "right horse", url: "" }]);
  assert.equal(word.value, "");
  assert.equal(all(".ch-row").length, 1);
});

test("the setting for read receipts is the server's", async () => {
  await open();
  page.get("chSettingsPage")();
  const [read, tell] = all("#ch-main .switch");
  assert.deepEqual([read, tell].map((b) => b.getAttribute("aria-checked")), ["true", "false"]);
  read.click();
  tell.click();
  await page.settle();
  assert.deepEqual(asked("settings").map((a) => a.body), [{ quiet: true }, { tell_text: true }]);
  assert.deepEqual([read, tell].map((b) => b.getAttribute("aria-checked")), ["false", "true"]);
});

test("the keyboard: along the list, and Escape back out", async () => {
  await open({ chats: [chat(), chat({ id: "!b:test", name: "Bob" })] });
  const rows = all(".ch-row");
  rows[0].focus();
  key(rows[0], "ArrowDown");
  assert.equal(page.document.activeElement.dataset.id, "!b:test");
  key($("ch-text"), "Escape");
  assert.equal(all(".ch-msg").length, 0);
  assert.ok(!$("ch-split").classList.contains("reading"));
});
