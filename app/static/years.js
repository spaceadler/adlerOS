// This Day: what you were doing on this day a year ago, two years ago, and so
// on back to the first year your apps know, each with all of them; and how a
// few numbers grew from year to year. The arrows go to other days.
// Uses $, el, svg, api, tdTab, tdYmd, lkZone, lbFill, lbPlus, LB_ICONS, LB_PARTS,
// moMany, ytLong, feSays, winLoad, winSave.
"use strict";

const YS_KEY = "adleros.years"; // what it showed last, on this device
const YS_VIEWS = { day: "The day", week: "Its week", grown: "How it grew" };
const YS_SPANS = { month: ["Month", "The 30 days up to"], season: ["Season", "The three months up to"], year: ["Year", "The year up to"] };
const YS_GROWN = {
  photos: ["Photos and videos", (n) => n.toLocaleString()], music: ["Music", (n) => ytLong(n)], words: ["Words in your journal", (n) => n.toLocaleString()], places: ["Places you were at", (n) => n.toLocaleString()],
  finished: ["Things you finished", (n) => n.toLocaleString()], events: ["Events", (n) => n.toLocaleString()], commits: ["Commits", (n) => n.toLocaleString()], mood: ["Mood, on average", (n) => n.toLocaleString([], { maximumFractionDigits: 1 })],
  people: ["People you were with", (n) => n.toLocaleString()], calls: ["Calls", (n) => n.toLocaleString()], trips: ["Days on trips", (n) => n.toLocaleString()], videos: ["Films and series", (n) => ytLong(n)], heard: ["Podcasts and audiobooks", (n) => ytLong(n)], tv: ["Live TV", (n) => ytLong(n)],
  books: ["Books finished", (n) => n.toLocaleString()], news: ["Articles read", (n) => n.toLocaleString()], mail: ["Emails written", (n) => n.toLocaleString()], documents: ["Documents", (n) => n.toLocaleString()], recipes: ["Recipes cooked", (n) => n.toLocaleString()], memos: ["Voice memos", (n) => n.toLocaleString()], calculator: ["Calculations", (n) => n.toLocaleString()], home: ["Things that went on at home", (n) => n.toLocaleString()], torrents: ["Linux ISO's", (n) => n.toLocaleString()], synced: ["Files synced", (n) => n.toLocaleString()], time: ["Time in adlerOS", (n) => ytLong(n)],
};
const ys = { day: null, ask: 0 };
const ysKept = () => { const k = winLoad(YS_KEY, {}); return { view: YS_VIEWS[k.view] ? k.view : "day", span: YS_SPANS[k.span] ? k.span : "month" }; };
const ysSay = (d, more = {}) => d.toLocaleDateString([], { day: "numeric", month: "long", ...more });
// The same day in another year; 29 February is the 28th where there's none.
const ysIn = (d, year) => { const to = new Date(year, d.getMonth(), d.getDate()); return to.getMonth() === d.getMonth() ? to : new Date(year, d.getMonth() + 1, 0); };

function openYears(day = new Date()) {
  ys.day = new Date(day.getFullYear(), day.getMonth(), day.getDate());
  tdTab("years");
  ysLoad();
}

async function ysLoad() {
  const ask = ++ys.ask, day = ys.day, { view } = ysKept(), today = tdYmd(new Date());
  const nav = (label, icon, n, off) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => { ys.day = lbPlus(day, n); ysLoad(); }); return b; };
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...Object.entries(YS_VIEWS).map(([id, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(id === view) }, name);
    b.addEventListener("click", () => { winSave(YS_KEY, { ...ysKept(), view: id }); ysLoad(); });
    return b;
  }));
  const now = tdYmd(day) === today, back = now ? "" : el("button", { type: "button", class: "chip-button" }, "Today"), say = el("p", { role: "status" }, "Looking…"), body = el("div", {}), main = $("ys-main");
  if (back) back.addEventListener("click", () => openYears());
  main.scrollTop = 0;
  main.replaceChildren(el("header", { class: "td-head" }, el("div", {}, say, el("h1", {}, ysSay(day))), views, back, nav("The day before", LB_ICONS.left, -1), nav("The day after", LB_ICONS.right, 1, now)), body);
  if (view === "grown") { say.textContent = "The same time in each year, side by side"; return ysGrown(body, ask); }
  const { status, body: got } = await api(`/api/years?${new URLSearchParams({ tz: lkZone() })}`).catch(() => ({ status: 0 }));
  if (ask !== ys.ask) return;
  const years = (got?.years || []).filter((y) => y < day.getFullYear());
  say.textContent = status !== 200 ? "adlerOS's server didn't answer." : years.length ? "What you were doing, year by year" : "Your apps have no earlier years yet. Come back to this day next year.";
  await ysEach(body, day, years, view === "week", ask);
}

// Asked a year at a time, when it's about to be seen: some apps take seconds
// to look that far back. A year with nothing is only named at the end.
async function ysEach(box, day, years, week, ask) {
  const none = [], end = el("p", { class: "td-none ys-end" });
  let any = false;
  box.append(end);
  for (const year of years) {
    const at = ysIn(day, year), from = week ? lbPlus(at, -3) : at, to = week ? lbPlus(at, 3) : at, n = day.getFullYear() - year;
    const parts = el("div", { class: "td-parts lb-week" }), wait = el("p", { class: "td-none" }, "Looking…");
    const one = el("section", { class: "ys-year", "aria-label": String(year) }, el("header", {}, el("h2", {}, n === 1 ? "Last year" : `${n} years ago`), el("p", {}, week ? `${ysSay(from)} to ${ysSay(to, { year: "numeric" })}` : ysSay(at, { weekday: "long", year: "numeric" }))), wait, parts);
    end.before(one);
    await ysNear(one);
    if (ask !== ys.ask) return;
    const many = await lbFill(parts, tdYmd(from), tdYmd(to), week, "", Object.keys(LB_PARTS), true);
    if (ask !== ys.ask) return;
    wait.remove();
    if (many) any = true; else { one.remove(); none.push(year); }
  }
  if (none.length) end.textContent = any ? `Nothing from ${new Intl.ListFormat("en").format(none.map(String))}.` : `Your apps have nothing from this ${week ? "week" : "day"} in earlier years.${week ? "" : " Try its week."}`;
}
const ysNear = (node) => new Promise((done) => {
  if (typeof IntersectionObserver === "undefined") return done();
  const look = new IntersectionObserver((seen) => { if (seen.some((x) => x.isIntersecting)) { look.disconnect(); done(); } }, { root: $("ys-main"), rootMargin: "500px" });
  look.observe(node);
  const gone = setInterval(() => { if (!node.isConnected) { clearInterval(gone); look.disconnect(); done(); } }, 2000);
  done = ((was) => () => { clearInterval(gone); was(); })(done);
});

// ------------------------------------------------------------ how it grew

async function ysGrown(box, ask) {
  const { span } = ysKept(), day = tdYmd(ys.day), cards = el("div", { class: "td-parts lb-week" }), young = [], end = el("p", { class: "td-none ys-end", role: "status" }, "Counting…");
  const spans = el("div", { class: "lp-views ys-spans", role: "group", "aria-label": "How much of each year" }, ...Object.entries(YS_SPANS).map(([id, [name]]) => {
    const b = el("button", { type: "button", "aria-pressed": String(id === span) }, name);
    b.addEventListener("click", () => { winSave(YS_KEY, { ...ysKept(), span: id }); ysLoad(); });
    return b;
  }));
  box.append(el("div", { class: "ys-bar" }, spans, el("p", {}, `${YS_SPANS[span][1]} ${ysSay(ys.day)}, in each year`)), cards, end);
  const all = Object.entries(YS_GROWN).map(([part, [name, says]]) => {
    const slot = el("section", { class: "td-part ys-card", hidden: "" });
    cards.append(slot);
    return async () => {
      const { status, body } = await api(`/api/years/grown?${new URLSearchParams({ part, day, span, tz: lkZone() })}`).catch(() => ({ status: 0 }));
      if (ask !== ys.ask) return;
      if (status !== 200 && status !== 409) { slot.append(el("h2", { class: "lb-title" }, name), el("p", { class: "td-none" }, "Didn't answer.")); slot.hidden = false; return; }
      const got = body?.years || [];
      if (got.filter(([, n]) => n).length < 2) { if (got.length) young.push(name); return; }
      slot.append(...ysCard(name, got, says));
      slot.hidden = false;
    };
  });
  // Four at a time: together they'd ask every app at once.
  await Promise.all([0, 1, 2, 3].map(async () => { while (all.length && ask === ys.ask) await all.shift()(); }));
  if (ask !== ys.ask) return;
  end.textContent = young.length ? `Only one year of these so far, so there's nothing to hold them against yet: ${new Intl.ListFormat("en").format(young.map((x) => x.replace(/^./, (c) => c.toLowerCase())))}.` : cards.querySelector(".ys-card:not([hidden])") ? "" : "Your apps have only one year so far. This fills up as the years go by.";
}

// A number and a column for each year, the last one strongest.
function ysCard(name, years, says) {
  const most = Math.max(...years.map(([, n]) => n), 1), [year, n] = years.at(-1), before = years.at(-2)[1];
  const than = before ? (n === before ? `The same as in ${years.at(-2)[0]}` : `${says(before)} in ${years.at(-2)[0]}`) : `None in ${years.at(-2)[0]}`;
  return [el("h2", { class: "lb-title" }, name), el("p", { class: "ys-now" }, el("b", {}, says(n)), el("span", {}, `in ${year}. ${than}.`)),
    el("div", { class: "ys-columns" }, ...years.map(([y, v], i) => el("div", { title: `${y}: ${says(v)}`, role: "img", "aria-label": `${y}: ${says(v)}` }, el("em", {}, v === most ? says(v) : ""), el("i", { style: `height: ${v ? Math.max(3, Math.round((v / most) * 84)) : 0}px` }), el("span", {}, years.length > 8 ? `’${String(y).slice(2)}` : String(y)))))];
}
