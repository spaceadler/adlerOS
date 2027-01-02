// Mood: how you are, and whatever else you keep track of, on Nomie's own data
// (or its own, without Nomie). Today asks and shows what you've entered, History
// goes back through the days, and Numbers has each thing over a week, a month or
// a year, and what your better days have in common.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, openModal, closeModal, confirmDialog, winLoad, winSave, tdYmd, tdTime,
// tdLine, lbPlus, lbMonday, lbThatDay, lkGet, lkZone, ytLong, moMany, LB_ICONS, WR_ICONS,
// lkItems, LK_MAKE.
"use strict";

const FE_VIEWS = [["today", "Today"], ["history", "History"], ["numbers", "Numbers"]];
const fe = { built: false, view: "today", asks: "", set: {}, text: "", trackers: [], entries: [], from: "", to: "", span: "month", at: new Date(), ask: 0, status: null };

// day: the history from that day back.
function openMood({ day = "" } = {}) {
  feBuild();
  fe.at = day ? new Date(`${day}T12:00`) : new Date();
  fe.view = day ? "history" : "today";
  openWindow("mood");
  feLoad();
}
function closeMood() { closeWindow("mood"); }
function toggleMood() { toggleWindow("mood", openMood); }

function feBuild() {
  if (fe.built) return;
  fe.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Mood" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeMood);
  document.body.insertBefore(el("section", { id: "mood", class: "sheet music-app today-app mood-app", "aria-label": "Mood", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "fe-main", tabindex: "-1" })), $("modal"));
  registerWindow("mood", { title: "Mood", close: closeMood, hide: closeMood, dock: "mood", size: [900, 760] });
}

async function feSend(path, what) {
  const { status, body } = await api(`/api/mood/${path}?${new URLSearchParams({ tz: lkZone() })}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status !== 200) { toast(body?.error || "adlerOS's server didn't answer."); return null; }
  return body;
}
const feButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };
const feOf = (tag) => fe.trackers.find((t) => t.tag === tag) || { tag, label: tag, emoji: "", type: "value", uom: "num", math: "sum" };
// A value in words: 6.5 h, 300 ml, 4 of 5, 40 min.
function feSays(t, n, usual = false) {
  const round = (x) => (Math.round(x * 10) / 10).toLocaleString();
  if (t.type === "timer") return ytLong(n);
  if (t.uom === "percent") return `${Math.round(n)}%`;
  if (t.type === "range") return `${round(n)} of ${t.max ?? 10}`;
  const unit = { hour: " h", minute: " min", milliliter: " ml", liter: " l", gram: " g", kilogram: " kg", kilometer: " km", num: "" }[t.uom] ?? ` ${t.uom}`;
  return t.type === "tick" && !usual ? `${round(n)} ${n === 1 ? "time" : "times"}` : `${round(n)}${unit}`;
}

function feRange() {
  const d = fe.at, day = (x) => tdYmd(x);
  if (fe.view === "today") return [day(new Date()), day(new Date())];
  if (fe.view === "history") return [day(new Date(d.getFullYear(), d.getMonth(), 1)), day(new Date(d.getFullYear(), d.getMonth() + 1, 0))];
  if (fe.span === "week") { const m = lbMonday(d); return [day(m), day(lbPlus(m, 6))]; }
  return fe.span === "year" ? [`${d.getFullYear()}-01-01`, `${d.getFullYear()}-12-31`] : [day(new Date(d.getFullYear(), d.getMonth(), 1)), day(new Date(d.getFullYear(), d.getMonth() + 1, 0))];
}

async function feLoad() {
  const ask = ++fe.ask, [from, to] = feRange();
  if (!fe.trackers.length) $("fe-main").replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  try {
    const [got, status] = await Promise.all([lkGet(`/api/mood?${new URLSearchParams({ from, to, tz: lkZone() })}`), fe.status || lkGet("/api/mood/status")]);
    if (ask !== fe.ask) return;
    Object.assign(fe, { trackers: got.trackers, entries: got.entries, from, to, status });
    ({ today: feToday, history: feHistory, numbers: feNumbers })[fe.view]();
  } catch (e) { if (ask === fe.ask) $("fe-main").replaceChildren(feHead("Mood", ""), el("p", { class: "td-none" }, e.message)); }
}

function feHead(title, small, ...buttons) {
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...FE_VIEWS.map(([id, name]) => { const b = el("button", { type: "button", "aria-pressed": String(fe.view === id) }, name); b.addEventListener("click", () => { fe.view = id; feLoad(); }); return b; }));
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(WR_ICONS.more));
  more.addEventListener("click", () => {
    const r = more.getBoundingClientRect(), hidden = fe.trackers.filter((t) => t.hidden), change = async (what) => { if (await feSend("tracker", what)) feLoad(); };
    openMenu(r.left, r.bottom + 4, [{ label: "Track something new…", run: feNew }, { label: "Leave out", items: fe.trackers.filter((t) => !t.hidden).map((t) => ({ label: `${t.emoji} ${t.label}`.trim(), run: () => change({ do: "hide", tag: t.tag }) })) },
      ...(hidden.length ? [{ label: "Bring back", items: hidden.map((t) => ({ label: `${t.emoji} ${t.label}`.trim(), run: () => change({ do: "show", tag: t.tag }) })) }] : []),
      ...(fe.status?.local ? [{ label: "Connect Nomie…", run: feConnect }] : [{ label: "Disconnect Nomie", run: async () => { if (await confirmDialog({ title: "Disconnect Nomie?", body: "What's in Nomie stays there. Mood then goes on with entries of its own.", button: "Disconnect" }) && await feSend("connect", {})) { fe.status = null; feLoad(); } } }])]);
  });
  return el("header", { class: "td-head" }, el("div", {}, el("p", {}, small), el("h1", {}, title)), ...buttons, views, more);
}
function feTurn(label) {
  const step = (n) => { const d = fe.at; fe.at = fe.view === "numbers" && fe.span === "week" ? lbPlus(d, 7 * n) : fe.view === "numbers" && fe.span === "year" ? new Date(d.getFullYear() + n, 0, 1) : new Date(d.getFullYear(), d.getMonth() + n, 1); feLoad(); };
  const nav = (name, icon, n, off) => { const b = el("button", { type: "button", class: "mu-icon", title: name, "aria-label": name, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => step(n)); return b; };
  return [nav(`The ${label} before`, LB_ICONS.left, -1), nav(`The ${label} after`, LB_ICONS.right, 1, fe.to >= tdYmd(new Date()))];
}

// ------------------------------------------------------------------- today

function feToday() {
  const now = new Date(), sets = fe.trackers.filter((t) => t.asks?.length && !t.hidden), chosen = sets.find((s) => s.tag === fe.asks), shown = fe.trackers.filter((t) => (chosen ? chosen.asks.includes(t.tag) : !t.hidden) && t.type !== "note");
  const chips = el("div", { class: "lp-chips fe-sets" }, ...[{ tag: "", label: "All" }, ...sets].map((s) => { const b = feButton(`${s.emoji || ""} ${s.label}`.trim(), () => { fe.asks = s.tag; feToday(); }, ""); b.setAttribute("aria-current", String(fe.asks === s.tag)); return b; }));
  const words = el("textarea", { class: "field-input fe-words", rows: "2", maxlength: "5000", placeholder: "Anything to say about it", dir: "auto", "aria-label": "Words" }), save = feButton("Save", async () => {
    if (save.disabled || (!Object.keys(fe.set).length && !words.value.trim())) return toast("Set something first.");
    save.disabled = true;
    const done = await feSend("add", { values: fe.set, text: words.value });
    save.disabled = false;
    if (!done) return;
    Object.assign(fe, { set: {}, text: "" });
    winSave("adleros.moodUsed", true); // Your Day asks too, from now on
    feLoad();
  }, "button-primary");
  words.value = fe.text;
  words.addEventListener("input", () => { fe.text = words.value; });
  $("fe-main").replaceChildren(feHead(now.getHours() < 5 || now.getHours() >= 18 ? "How was it?" : "How are you?", now.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" })),
    ...(sets.length ? [chips] : []), el("div", { class: "td-part fe-card" }, ...shown.map(feAsk), words, el("div", { class: "fe-save" }, el("span", {}, "Only what you set is kept."), save)),
    ...(fe.entries.length ? [el("h2", { class: "lb-next" }, "Today so far"), el("div", { class: "td-part" }, ...[...fe.entries].reverse().map(feEntry))] : []),
    ...(fe.status?.local ? [el("p", { class: "td-none fe-from" }, fe.status.found ? "Nomie runs here. Connect it from the menu, and what you've entered there is here too." : "Kept in adlerOS, on your own machine.")] : []));
}

// One thing to set: a scale, a number, minutes, or that it happened.
function feAsk(t) {
  const has = () => t.tag in fe.set, said = el("output", {}, ""), clear = el("button", { type: "button", class: "lk-x", title: "Leave it out", "aria-label": `Leave ${t.label} out` }, svg(LB_ICONS.close)), row = el("div", { class: "fe-ask" });
  const say = () => { row.classList.toggle("set", has()); clear.hidden = !has(); said.textContent = has() ? (fe.set[t.tag] === null ? "Yes" : feSays(t, fe.set[t.tag], true)) : ""; };
  let input;
  if (t.type === "range") {
    const low = t.min ?? 0, high = t.max ?? 10;
    input = el("input", { type: "range", min: low, max: high, step: t.step || 1, "aria-label": t.label });
    input.value = fe.set[t.tag] ?? Math.round((low + high) / 2);
    const take = () => { fe.set[t.tag] = Number(input.value); say(); };
    input.addEventListener("input", take);
    input.addEventListener("click", take); // the middle, too, where it already stands
  } else if (t.type === "tick") {
    input = feButton("It happened", () => { if (has()) delete fe.set[t.tag]; else fe.set[t.tag] = null; input.setAttribute("aria-pressed", String(has())); say(); });
    input.setAttribute("aria-pressed", String(has()));
  } else {
    const minutes = t.type === "timer";
    input = el("input", { type: "number", class: "field-input", min: "0", step: "any", inputmode: "decimal", placeholder: minutes ? "minutes" : t.default != null ? String(Math.round(t.default)) : "", "aria-label": minutes ? `${t.label}, minutes` : t.label });
    input.value = has() ? fe.set[t.tag] / (minutes ? 60 : 1) : "";
    input.addEventListener("input", () => { const n = Number(input.value); if (input.value === "" || !Number.isFinite(n)) delete fe.set[t.tag]; else fe.set[t.tag] = n * (minutes ? 60 : 1); say(); });
  }
  clear.addEventListener("click", () => { delete fe.set[t.tag]; row.replaceWith(feAsk(t)); });
  row.append(el("span", { class: "fe-emoji", "aria-hidden": "true" }, t.emoji), el("b", { dir: "auto" }, t.label), el("span", { class: "fe-in" }, ...(t.type === "range" && t.minLabel ? [el("small", {}, t.minLabel), input, el("small", {}, t.maxLabel)] : [input])), said, clear);
  say();
  return row;
}

function feEntry(e) {
  const off = el("button", { type: "button", class: "lk-x", title: "Remove", "aria-label": "Remove this entry" }, svg(LB_ICONS.close));
  off.addEventListener("click", async () => { if (await confirmDialog({ title: "Remove this entry?", body: fe.status?.local ? "" : "It goes from Nomie too.", button: "Remove", destructive: true }) && await feSend("remove", { id: e.id })) feLoad(); });
  const values = e.values.map(([tag, n]) => { const t = feOf(tag); return t.type === "note" ? "" : el("span", { title: t.label }, `${t.emoji} ${t.type === "tick" ? t.label : `${t.label} ${feSays(t, n, true)}`}`.trim()); }).filter(Boolean);
  return menuOn(el("div", { class: "fe-entry" }, el("time", {}, tdTime(new Date(e.at))), el("div", {}, values.length ? el("p", { class: "fe-values" }, ...values) : "", e.text ? el("p", { dir: "auto" }, e.text) : "", e.people.length ? el("small", {}, `With ${e.people.join(", ")}`) : ""), off), () => [...(e.id ? lkItems(LK_MAKE.mood(e)) : []), { label: "Copy", run: () => copyText([values.map((v) => v.textContent).join(", "), e.text].filter(Boolean).join("\n")) }, { label: "Remove", destructive: true, run: () => off.click() }]);
}

// ----------------------------------------------------------------- history

function feHistory() {
  const by = new Map();
  for (const e of [...fe.entries].reverse()) by.set(e.day, [...(by.get(e.day) || []), e]);
  const month = fe.at.toLocaleDateString([], { month: "long", year: "numeric" });
  $("fe-main").replaceChildren(feHead(month, moMany(fe.entries.length, "entry", "entries"), ...feTurn("month")),
    ...(by.size ? [...by].map(([day, list]) => el("section", { class: "td-part fe-day" }, el("h2", { class: "lb-title" }, new Date(`${day}T00:00`).toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" })), ...list.map(feEntry), lbThatDay(day, { skip: ["mood"] }) || "")) : [el("p", { class: "td-none" }, "Nothing entered in this month.")]));
}

// ----------------------------------------------------------------- numbers

const feMean = (list) => list.reduce((a, b) => a + b, 0) / list.length;
// A tracker's value for each day it has one: the day's mean, or its sum.
function feDays(t) {
  const by = new Map();
  for (const e of fe.entries) for (const [tag, n] of e.values) if (tag === t.tag) by.set(e.day, [...(by.get(e.day) || []), n]);
  return new Map([...by].map(([d, l]) => [d, t.math === "mean" ? feMean(l) : l.reduce((a, b) => a + b, 0)]));
}
// Thin columns from one line, each with what it is for the mouse and a screen reader.
function feBars(values, top, words, under) {
  return el("div", { class: "fe-bars" }, el("div", { class: "fe-plot" }, ...values.map((v, i) => el("span", { class: "fe-col", role: "img", title: words(i, v), "aria-label": words(i, v) }, el("i", { style: `height: ${v == null ? 0 : Math.max(3, (v / (top || 1)) * 100)}%` })))), el("div", { class: "fe-under", "aria-hidden": "true" }, ...values.map((_, i) => el("span", {}, under(i)))));
}

function feNumbers() {
  const first = new Date(`${fe.from}T00:00`), year = fe.span === "year", days = Math.round((new Date(`${fe.to}T12:00`) - new Date(`${fe.from}T12:00`)) / 864e5) + 1;
  const slots = year ? Array.from({ length: 12 }, (_, m) => new Date(first.getFullYear(), m, 1)) : Array.from({ length: days }, (_, i) => lbPlus(first, i));
  const title = year ? String(first.getFullYear()) : fe.span === "week" ? `${first.toLocaleDateString([], { day: "numeric", month: "short" })} to ${lbPlus(first, 6).toLocaleDateString([], { day: "numeric", month: "short" })}` : first.toLocaleDateString([], { month: "long", year: "numeric" });
  const spans = el("div", { class: "lp-views", role: "group", "aria-label": "How long" }, ...["week", "month", "year"].map((s) => { const b = el("button", { type: "button", "aria-pressed": String(fe.span === s) }, s[0].toUpperCase() + s.slice(1)); b.addEventListener("click", () => { fe.span = s; feLoad(); }); return b; }));
  const cards = fe.trackers.filter((t) => t.type !== "note").map((t) => [t, feDays(t)]).filter(([, by]) => by.size).sort((a, b) => b[1].size - a[1].size).map(([t, by]) => {
    const values = slots.map((d) => { if (!year) return by.get(tdYmd(d)) ?? null; const of = [...by].filter(([k]) => Number(k.slice(5, 7)) === d.getMonth() + 1).map(([, n]) => n); return of.length ? (t.math === "mean" ? feMean(of) : of.reduce((a, b) => a + b, 0)) : null; });
    const all = [...by.values()], mean = t.math === "mean", top = t.type === "range" ? t.max ?? 10 : Math.max(...values.filter((v) => v != null)), main = mean ? feMean(all) : all.reduce((a, b) => a + b, 0);
    const day = (i) => slots[i].toLocaleDateString([], year ? { month: "long" } : { weekday: "short", day: "numeric", month: "short" });
    return el("section", { class: "td-part fe-stat" }, el("h2", {}, `${t.emoji} ${t.label}`.trim()), el("p", {}, el("b", {}, feSays(t, main)), ` ${mean ? "on average, " : "in all, "}on ${moMany(by.size, "day")}`), feBars(values, top, (i, v) => `${day(i)}: ${v == null ? "nothing" : feSays(t, v)}`,
      (i) => (year ? slots[i].toLocaleDateString([], { month: "narrow" }) : fe.span === "week" ? slots[i].toLocaleDateString([], { weekday: "narrow" }) : (i + 1) % 5 === 0 ? String(i + 1) : "")));
  });
  const told = el("div");
  // Worked out only while it's on in Metrics.
  mtOn("mood-tells").then((on) => { const says = on ? feTells() : []; if (says.length) told.replaceWith(el("section", { class: "td-part fe-tells" }, el("h2", { class: "lb-title" }, "What goes together"), ...says.map((w) => el("p", {}, w)), el("small", {}, "It says what happened on the same days, not what caused what."))); });
  $("fe-main").replaceChildren(feHead(title, moMany(fe.entries.length, "entry", "entries"), spans, ...feTurn(fe.span)),
    told, cards.length ? el("div", { class: "fe-stats" }, ...cards) : el("p", { class: "td-none" }, "Nothing entered in this time."));
}

// Your mood on the days with something against the days without it, or with more
// of it than usual against less. Said only with four days on each side and a
// difference that shows.
function feTells() {
  const main = fe.trackers.find((t) => t.tag === "mood") || fe.trackers.find((t) => t.type === "range"), mood = main ? feDays(main) : new Map(), found = [];
  if (mood.size < 8) return [];
  const size = (main.max ?? 10) - (main.min ?? 0), n = (x) => (Math.round(x * 10) / 10).toLocaleString();
  for (const t of fe.trackers) {
    if (t === main || t.type === "note") continue;
    const by = feDays(t), both = [...mood].map(([d, m]) => [by.get(d), m]), some = both.filter(([v]) => v != null), middle = some.map(([v]) => v).sort((a, b) => a - b)[Math.floor(some.length / 2)];
    const often = some.length < both.length - 3, [up, rest] = often ? [some, both.filter(([v]) => v == null)] : [some.filter(([v]) => v > middle), some.filter(([v]) => v <= middle)];
    if (up.length < 4 || rest.length < 4) continue;
    const a = feMean(up.map((x) => x[1])), b = feMean(rest.map((x) => x[1]));
    if (Math.abs(a - b) < size * 0.08) continue;
    found.push([Math.abs(a - b), often ? `${main.label} is ${n(a)} on days with ${t.label.toLowerCase()}, and ${n(b)} on the others (${up.length} and ${rest.length} days).` : `${main.label} is ${n(a)} on days with ${t.label.toLowerCase()} over ${feSays(t, middle, true)}, and ${n(b)} below that (${up.length} and ${rest.length} days).`]);
  }
  return found.sort((x, y) => y[0] - x[0]).slice(0, 4).map((x) => x[1]);
}

// ----------------------------------------------------------- a new thing, Nomie

function feNew() {
  const label = el("input", { class: "field-input wide-input", type: "text", maxlength: "60", placeholder: "Its name, like Headache", "aria-label": "Name" }), emoji = el("input", { class: "field-input", type: "text", maxlength: "8", placeholder: "An emoji", "aria-label": "Emoji" });
  const kind = el("select", { class: "field-input", "aria-label": "What kind" }, ...[["range", "A scale"], ["value", "A number"], ["timer", "How long"], ["tick", "That it happened"]].map(([v, n]) => el("option", { value: v }, n)));
  const min = el("input", { class: "field-input", type: "number", value: "0", "aria-label": "From" }), max = el("input", { class: "field-input", type: "number", value: "5", "aria-label": "To" }), scale = el("div", { class: "tp-dates" }, min, el("span", {}, "to"), max);
  kind.addEventListener("change", () => { scale.hidden = kind.value !== "range"; });
  feDialog("Track something new", "", [label, el("div", { class: "tp-dates" }, emoji, kind), scale], "Add", async (error) => {
    const { status, body } = await api("/api/mood/tracker", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ do: "add", label: label.value, emoji: emoji.value.trim(), type: kind.value, min: Number(min.value), max: Number(max.value) }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return false; }
    feLoad();
    return true;
  });
}

function feConnect() {
  const url = el("input", { class: "field-input wide-input", type: "url", value: fe.status?.url || "", placeholder: "http://…:5984", "aria-label": "CouchDB's address" }), user = el("input", { class: "field-input wide-input", type: "text", autocomplete: "off", placeholder: "User", "aria-label": "User" }), password = el("input", { class: "field-input wide-input", type: "password", autocomplete: "off", placeholder: "Password", "aria-label": "Password" }), database = el("input", { class: "field-input wide-input", type: "text", value: "nomie", "aria-label": "Database" });
  feDialog("Connect Nomie", "Nomie keeps your entries in a CouchDB. These are the same address, login and database you gave Nomie. adlerOS then reads them and adds yours to them.", [url, user, password, database], "Connect", async (error) => {
    const { status, body } = await api("/api/mood/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ url: url.value, user: user.value, password: password.value, database: database.value }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return false; }
    toast("Nomie is connected.");
    fe.status = null;
    if (isOpen("mood")) feLoad();
    return true;
  });
}

function feDialog(title, about, fields, button, done) {
  const go = el("button", { type: "submit", class: "button-primary wide" }, button), error = el("p", { class: "error", role: "alert" }), form = el("form", { class: "fe-form" }, ...fields, error, el("div", { class: "dialog-actions" }, feButton("Cancel", closeModal, "button-secondary"), go));
  form.addEventListener("submit", async (e) => { e.preventDefault(); if (go.disabled) return; go.disabled = true; if (await done(error)) closeModal(); go.disabled = false; });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", {}, title), about ? el("p", {}, about) : "", form));
  fields[0].focus();
}
