// Journal's "In numbers": how often you wrote and how much, the days of a
// year to click, your parts and tags (features/journal_numbers.py). Drawn
// where an entry is read. A locked part is encrypted and isn't in it.
// Uses $, el, svg, jr… (journal.js), tdYmd.
"use strict";

const jn = { on: false, data: null, year: 0 };

function jnButton() {
  const b = el("button", { type: "button", class: `mu-nav${jn.on && !jr.open ? " on" : ""}`, id: "jn-open" }, svg(["M4 20V10", "M10 20V4", "M16 20v-7", "M22 20H2"]), el("span", {}, "In numbers"));
  b.addEventListener("click", jnShow);
  return b;
}
async function jnShow() {
  if (!(await jrSave())) return;
  Object.assign(jr, { open: null });
  Object.assign(jn, { on: true, data: null, year: new Date().getFullYear() });
  jrSide();
  jrRows();
  jrRead();
  const { status, body } = await jrQuery(`/api/journal/numbers?today=${tdYmd(new Date())}`);
  if (!jn.on || jr.open) return;
  jn.data = status === 200 ? body : { failed: body?.error || "It can't be counted right now." };
  jrRead();
}

const jnMany = (n, one, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
// Columns of one colour, with the count over each.
const jnBars = (values, names, say) => el("div", { class: "jn-bars" }, ...values.map((v, i) => el("div", { title: `${names[i]}: ${say(v)}`, role: "img", "aria-label": `${names[i]}: ${say(v)}` }, el("em", {}, v ? v.toLocaleString() : ""), el("i", { style: `height: ${v ? Math.max(3, (v / Math.max(...values)) * 80) : 0}px` }), el("span", {}, names[i]))));

function jnDraw(box) {
  const d = jn.data, back = el("button", { type: "button", class: "mu-button secondary ml-back" }, svg(JR_ICONS.back), "Entries");
  back.addEventListener("click", () => { jn.on = false; jrSide(); jrRead(); });
  const bar = el("div", { class: "ml-bar" }, back), head = el("header", { class: "ml-head" }, el("h1", {}, "In numbers"));
  if (!d || d.failed || !d.entries) return box.replaceChildren(bar, head, el("p", { class: "ml-note" }, !d ? "Counting…" : d.failed || "There's nothing to count yet."), ...(d?.locked?.length ? [jnLocked(d.locked)] : []));
  const tile = (value, name) => el("div", {}, el("b", {}, value), el("span", {}, name));
  const section = (name, ...inside) => el("section", { class: "jn-part" }, el("h2", {}, name), ...inside);
  const line = (name, side, run) => { const b = el(run ? "button" : "div", { class: "jn-line", ...(run ? { type: "button" } : {}) }, el("b", { dir: "auto" }, name), el("span", {}, side)); if (run) b.addEventListener("click", run); return b; };
  const week = Array.from({ length: 7 }, (_, i) => new Date(2026, 0, 5 + i).toLocaleDateString([], { weekday: "short" })), months = Array.from({ length: 12 }, (_, i) => new Date(2026, i, 1).toLocaleDateString([], { month: "narrow" }));
  const open = (path) => { const e = jrAll().find((x) => x.path === path); if (e) jrOpen(e); };
  box.replaceChildren(bar, head, el("div", { class: "jn" },
    el("div", { class: "jn-tiles" }, tile(d.entries.toLocaleString(), d.entries === 1 ? "entry" : "entries"), tile(d.words.toLocaleString(), "words"), tile(String(d.now), d.now === 1 ? "day in a row now" : "days in a row now"), tile(String(d.streak), "in a row at best")),
    ...(d.days ? [jnYear(d.written)] : []),
    section("By part", ...d.parts.map((p) => line(p.name, `${jnMany(p.entries, "entry", "entries")}, ${jnMany(p.words, "word")}`))),
    ...(d.days > 2 ? [section("Days of the week", jnBars(d.week, week, (v) => jnMany(v, "day"))), section("Months", jnBars(d.months, months, (v) => jnMany(v, "day")))] : []),
    ...(d.tags.length ? [section("Tags", el("div", { class: "jn-tags" }, ...d.tags.map(([t, n]) => el("span", {}, t, el("em", {}, String(n))))))] : []),
    ...(d.says.length ? [section("What your properties say", ...d.says.map(([k, v]) => line(k, v.map(([x, n]) => `${x} ${n}`).join(", "))))] : []),
    ...(d.longest ? [section("Your longest", line(`${d.longest.name}, ${d.longest.part}`, jnMany(d.longest.words, "word"), () => open(d.longest.path)))] : []),
    ...(d.locked.length ? [jnLocked(d.locked)] : [])));
}
const jnLocked = (names) => el("p", { class: "ml-note" }, `${names.join(", ")} ${names.length === 1 ? "is" : "are"} locked, so not counted.`);

// A year of squares, a column a week: stronger the more you wrote that day.
function jnYear(written) {
  const years = Object.keys(written).map((d) => Number(d.slice(0, 4))), low = Math.min(...years), high = new Date().getFullYear(), start = new Date(jn.year, 0, 1), most = Math.max(...Object.values(written), 1);
  const turn = (label, icon, to, off) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => { jn.year = to; jrRead(); }); return b; };
  const grid = el("div", { class: "jn-year" });
  for (let i = 0; i < (start.getDay() - CAL_FIRST + 7) % 7; i++) grid.append(el("i", { class: "none" }));
  let days = 0;
  for (const d = new Date(start); d.getFullYear() === jn.year; d.setDate(d.getDate() + 1)) {
    const ymd = tdYmd(d), words = written[ymd], name = d.toLocaleDateString([], { day: "numeric", month: "long" });
    if (words === undefined) { grid.append(el("i", {})); continue; }
    days++;
    const b = el("button", { type: "button", title: `${name}: ${jnMany(words, "word")}`, "aria-label": `${name}: ${jnMany(words, "word")}`, style: `--much: ${Math.round(35 + 65 * Math.sqrt(words / most))}%` });
    b.addEventListener("click", () => { const e = jrAll().find((x) => x.date === ymd && !x.locked); if (e) jrOpen(e); });
    grid.append(b);
  }
  return el("section", { class: "jn-part" }, el("div", { class: "jn-head" }, el("h2", {}, String(jn.year)), el("span", {}, jnMany(days, "day")), turn("The year before", JR_ICONS.back, jn.year - 1, jn.year <= low), turn("The year after", JR_ICONS.on, jn.year + 1, jn.year >= high)), el("div", { class: "jn-scroll" }, grid));
}
