// Metrics: everything adlerOS counts or compares about you, one line each with
// its switch: what it reads, where it shows, what's kept of it and whether an
// AI can ask for it. Off means it isn't worked out (features/metrics.py), and
// what was kept is only deleted when you say so. Above them your mood beside
// the messages of each day, which shows nowhere else. A page of Overview,
// opened from Settings too.
// Uses $, el, api, toast, showLock, confirmDialog, tdTab, tdOn, tdYmd, lbPlus, lkZone,
// moMany, feBars, feSays, sg, yt, ytKnow.
"use strict";

const MT_SPANS = { 30: "30 days", 90: "90 days", 365: "A year" };
const MT_MORE = "more"; // in the list of people: those who aren't offered first
const MT_FRESH = 60 * 1000;
const mt = { at: 0, page: null, open: new Set(), ask: 0, known: null, days: 90, person: "", more: false, view: null, looking: 0 };

const mtAll = (page) => page.groups.flatMap((g) => g.metrics);

// Whether something the browser adds up by itself may be. When the server
// can't say, it isn't: it could be one you turned off.
async function mtOn(id) {
  if (Date.now() - mt.at > MT_FRESH) mt.known = null; // another device may have turned one off
  if (!mt.known) mt.at = Date.now();
  mt.known ??= api("/api/metrics").then(({ status, body }) => (status === 200 ? mtTake(body) : null), () => null);
  const known = await mt.known;
  if (!known) mt.known = null; // asked again the next time
  return known?.get(id) === true;
}
function mtTake(page) {
  const known = new Map(mtAll(page).map((m) => [m.id, m.on && !m.without.length]));
  Object.assign(mt, { known: Promise.resolve(known), at: Date.now() });
  return known;
}

function openMetrics() {
  tdTab("metrics");
  if (!mt.page) $("mt-main").replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  return mtLoad();
}

async function mtLoad() {
  const ask = ++mt.ask, { status, body } = await api("/api/metrics").catch(() => ({ status: 0 }));
  if (ask !== mt.ask) return;
  if (status === 401) showLock();
  if (status !== 200) return $("mt-main").replaceChildren(el("p", { class: "td-none" }, "It didn't answer. Try again in a moment."));
  mtSeen(body);
  mtDraw();
  await mtLook();
}

// What the switches say now, for the pages that go by them too.
function mtSeen(page) {
  mt.page = page;
  mtTake(page);
  sg.lines = {};
  const time = mtAll(page).find((m) => m.id === "time");
  if (time && time.on !== yt.on) { Object.assign(yt, { apps: {}, plays: new Map() }); ytKnow({ on: time.on }); }
}

async function mtSend(what, body) {
  const { status, body: got } = await api(`/api/metrics/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) { toast(got?.error || "That didn't work. Try again."); return false; }
  mt.ask++; // one that's still on its way is older than this
  mtSeen(got);
  mtDraw();
  return true;
}

function mtSwitch(on, label, turn) {
  const b = el("button", { class: "switch", type: "button", role: "switch", "aria-checked": String(on), "aria-label": label }, el("span"));
  b.addEventListener("click", async () => {
    b.setAttribute("aria-checked", String(!on));
    if (!await turn(!on)) b.setAttribute("aria-checked", String(on));
  });
  return b;
}

function mtDraw() {
  const main = $("mt-main"), top = main.scrollTop, every = mtAll(mt.page), off = every.filter((m) => !m.on).length;
  const all = el("button", { type: "button", class: "chip-button" }, mt.open.size ? "Close the details" : "Show all details");
  all.addEventListener("click", () => { mt.open = new Set(mt.open.size ? [] : every.map((m) => m.id)); mtDraw(); });
  main.replaceChildren(
    el("header", { class: "td-head" }, el("div", {}, el("p", {}, `${moMany(every.length, "thing")} counted or compared, ${off ? `${off} of them off` : "all of them on"}`), el("h1", {}, "Metrics")), all),
    el("p", { class: "mt-say" }, "Everything adlerOS counts or compares about you, and what it reads for that. What's off isn't worked out at all. What was kept of it stays until you delete it here."),
    el("div", { id: "mt-texting" }), ...mt.page.groups.flatMap(mtGroup));
  main.scrollTop = top;
  mtTexting();
}

function mtGroup(g) {
  const on = g.metrics.some((m) => m.on);
  return [el("div", { class: "mt-group" }, el("div", {}, el("h2", { class: "lb-next" }, g.name), el("small", {}, g.about)),
    mtSwitch(on, `All of ${g.name}`, async (to) => { const sent = await mtSend("turn", { group: g.id, on: to }); if (sent) { toast(`${g.name}: all ${to ? "on" : "off"}.`); mtLook(); } return sent; })),
    el("section", { class: "td-part" }, ...g.metrics.map(mtRow))];
}

const mtList = (words) => new Intl.ListFormat("en").format(words);

function mtRow(m) {
  const fact = (name, ...say) => el("div", {}, el("dt", {}, name), el("dd", {}, ...say));
  const turn = mtSwitch(m.on, m.name, async (on) => {
    const sent = await mtSend("turn", { id: m.id, on });
    if (sent) { toast(on ? `${m.name} is on. ${m.again}` : `${m.name} is off.`); mtLook(); }
    return sent;
  });
  const more = el("details", mt.open.has(m.id) ? { open: "" } : {}, el("summary", {}, "What it reads and keeps"), el("dl", {},
    fact("Reads", mtList(m.reads)), fact("Shows in", mtList(m.shows)),
    fact("Keeps", ...(m.stored.length ? m.stored.map((s) => el("p", {}, `${s.what} In ${s.file}.`)) : ["Nothing. It's worked out when it's shown, and some of it stays in memory for a while."])),
    fact("AI", m.ai.length ? `An AI or a key that may use ${mtList(m.ai)} can ask for it.` : "No AI and no key can ask for it."), fact("On again", m.again)));
  more.addEventListener("toggle", () => { if (more.open) mt.open.add(m.id); else mt.open.delete(m.id); });
  return el("div", { class: "mt-row" }, el("div", { class: "td-words" }, el("b", {}, m.name), el("small", {}, m.about),
    m.on && m.without.length ? el("small", { class: "mt-why" }, `Nothing is worked out, since it needs ${mtList(m.without)}, which is off.`) : "",
    m.kept ? el("div", { class: "mt-kept" }, el("small", {}, "What was kept before is still there."), mtForget(m)) : "", more), turn);
}

function mtForget(m) {
  const b = el("button", { type: "button", class: "chip-button" }, "Delete what's kept…");
  b.addEventListener("click", async () => {
    const what = m.stored.map((s) => s.what).join(" ");
    if (await confirmDialog({ title: `Delete what's kept of ${m.name}?`, body: `${what} This can't be undone. ${mtAfter(m)}`, button: "Delete", destructive: true }) && await mtSend("forget", { id: m.id })) toast("Deleted.");
  });
  return b;
}
const mtAfter = (m) => (m.id === "places" ? "The names you gave your places go too, and which ones you hid." : m.id === "texts" ? "If you turn it on again, it's all counted anew from your chats." : "The apps themselves keep what they have.");

// --------------------------------------------- your mood beside the messages

async function mtLook() {
  if (!await mtOn("mood-texting")) { mt.view = null; return mtTexting(); }
  const ask = ++mt.looking, to = new Date(), from = lbPlus(to, 1 - mt.days);
  const { status, body } = await api(`/api/metrics/texting?${new URLSearchParams({ from: tdYmd(from), to: tdYmd(to), tz: lkZone(), person: mt.person })}`).catch(() => ({ status: 0 }));
  if (ask !== mt.looking) return;
  mt.view = status === 200 ? body : null; // without Mood or Chats there's nothing to show
  mtTexting();
}

function mtTexting() {
  const box = $("mt-texting"), v = mt.view;
  if (!box) return;
  if (!v?.mood || !v.since) return box.replaceChildren();
  const { label, min, max } = v.mood, day = (d) => new Date(`${d}T00:00`).toLocaleDateString([], { weekday: "short", day: "numeric", month: "long" });
  const pick = el("select", { class: "field-input", "aria-label": "With whom" }, el("option", { value: "" }, "With everybody"), ...[...v.people, ...(mt.more ? v.others : [])].map((p) => el("option", { value: p.id, ...(p.id === mt.person ? { selected: "" } : {}) }, p.name)),
    !mt.more && v.others.length ? el("option", { value: MT_MORE }, "Somebody else…") : "");
  pick.value = mt.person;
  pick.addEventListener("change", () => {
    if (pick.value === MT_MORE) { mt.more = true; return mtTexting(); }
    mt.person = pick.value;
    mtLook();
  });
  const spans = el("div", { class: "yt-spans", role: "group", "aria-label": "How long" }, ...Object.entries(MT_SPANS).map(([n, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(Number(n) === mt.days) }, name);
    b.addEventListener("click", () => { mt.days = Number(n); mtLook(); });
    return b;
  }));
  const sums = v.days.map((d) => d.yours + d.theirs), month = (i) => { const d = new Date(`${v.days[i].day}T00:00`); return d.getDate() === 1 ? d.toLocaleDateString([], { month: "short" }) : ""; };
  const bars = (title, values, top, words) => el("div", { class: "mt-chart" }, el("h3", {}, title), feBars(values, top, words, month));
  box.replaceChildren(el("h2", { class: "lb-next" }, "Mood next to texting"), el("section", { class: `td-part mt-beside${mt.days > 100 ? " mt-long" : ""}` }, el("div", { class: "mt-pick" }, pick, spans),
    bars(`${label}, ${min} to ${max}`, v.days.map((d) => (d.mood == null ? null : d.mood - min)), max - min, (i) => `${day(v.days[i].day)}: ${v.days[i].mood == null ? "nothing entered" : v.days[i].mood}`),
    bars(`Messages a day, ${Math.max(...sums).toLocaleString()} at most`, sums, Math.max(...sums), (i) => `${day(v.days[i].day)}: ${moMany(sums[i], "message")}, ${v.days[i].yours} from you`),
    v.said ? el("p", {}, `On days with more than ${moMany(v.said.usual, "message")} (${moMany(v.said.much[0], "day")}), ${label} was ${v.said.much[1]} on average. On days without (${moMany(v.said.rest[0], "day")}), it was ${v.said.rest[1]}.`)
      : el("p", {}, "There are too few days with both to compare them yet."),
    el("small", {}, [v.said ? "That can be chance. What's more than chance is under Side by side in Suggestions, and that says nothing about why either." : "",
      `The messages are counted by Chats, by the day and without their words, since ${new Date(`${v.since}T00:00`).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })}, with the old chats you brought in. Only contacts who are known for certain count, and no groups.`,
      v.reading ? "Older ones are still being counted." : "", v.shifted ? "Their days go by the clock of the machine adlerOS runs on, which isn't the one you're at now, so what was written around midnight can be a day off." : "", "It's only shown here."].filter(Boolean).join(" "))));
}
