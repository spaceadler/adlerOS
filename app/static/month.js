// Your Month: a month from its first day to its last, to see what's in it
// before it starts: a small calendar, what repeats (said once), then week by
// week what's on, what's due and whose birthday it is, with what each event is
// linked to. A month that has begun also has what it was so far. The arrows
// go to other months, ahead too.
// Uses $, el, svg, api, openWindow, closeWindow, registerWindow, tdLine,
// tdSame, tdYmd, tdTime, calGoTo, tkGoTo, ctGoTo, lkZone,
// lkEvent, lbFill, lbMonday, lbPlus, LB_ICONS, LB_PARTS.
"use strict";

const MO_OFTEN = 3; // times in a month: what repeats, not what's special
const mo = { built: false, first: null, ask: 0 };

function openMonth() {
  if (!mo.built) {
    mo.built = true;
    const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Your Month" }, svg(LB_ICONS.close));
    close.addEventListener("click", () => closeWindow("month"));
    document.body.insertBefore(el("section", { id: "month", class: "sheet music-app today-app", "aria-label": "Your Month", hidden: "" },
      el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "mo-main", tabindex: "-1" })), $("modal"));
    registerWindow("month", { title: "Your Month", close: () => closeWindow("month"), hide: () => closeWindow("month"), icon: "today", size: [980, 780] });
  }
  const now = new Date();
  mo.first = new Date(now.getFullYear(), now.getMonth(), 1);
  openWindow("month");
  moLoad();
}

const moMany = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
const moStart = (e) => new Date(e.allDay ? `${e.start}T00:00` : e.start);
const moDay = (d) => d.toLocaleDateString([], { weekday: "short", day: "numeric" });

async function moLoad() {
  const ask = ++mo.ask, first = mo.first, last = new Date(first.getFullYear(), first.getMonth() + 1, 0), now = new Date(), from = tdYmd(first), to = tdYmd(last), today = tdYmd(now), zone = lkZone();
  const nav = (label, icon, n) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label }, svg(icon)); b.addEventListener("click", () => { mo.first = new Date(first.getFullYear(), first.getMonth() + n, 1); moLoad(); }); return b; };
  const say = el("p", {}, "Looking…"), body = el("div", {});
  $("mo-main").replaceChildren(el("header", { class: "td-head" }, el("div", {}, say, el("h1", {}, first.toLocaleDateString([], { month: "long", year: "numeric" }))), nav("The month before", LB_ICONS.left, -1), nav("The month after", LB_ICONS.right, 1)), body);
  const get = async (path) => { const { status, body: got } = await api(path).catch(() => ({ status: 0 })); return status === 200 ? got : null; };
  const [cal, todo, links] = await Promise.all([get(`/api/calendar/events?${new URLSearchParams({ from, to, tz: zone })}`), get(`/api/tasks/due?${new URLSearchParams({ until: tdYmd(lbPlus(last, 1)), tz: zone })}`), get("/api/links/all")]);
  if (ask !== mo.ask) return;
  const linked = new Map();
  for (const l of links?.links || []) for (const t of [l.a, l.b]) if (t.kind === "event") linked.set(t.key, (linked.get(t.key) || 0) + 1);
  const all = (cal?.events || []).sort((a, b) => moStart(a) - moStart(b)), isBirthday = (e) => (e.href || "").includes("/adleros-birthdays/"), birthdays = all.filter(isBirthday), events = all.filter((e) => !isBirthday(e));
  const tasks = (todo?.tasks || []).filter((t) => { const d = tdYmd(new Date(t.due)); return d >= from && d <= to; }).sort((a, b) => new Date(a.due) - new Date(b.due));
  const groups = tdSame(events), often = groups.filter((g) => g.length >= MO_OFTEN), once = groups.filter((g) => g.length < MO_OFTEN).flat();
  const free = Array.from({ length: last.getDate() }, (_, i) => tdYmd(lbPlus(first, i))).filter((d) => d >= today && !events.some((e) => moOn(e, d)));
  say.textContent = [moMany(events.length, "event"), moMany(tasks.length, "thing due", "things due"), birthdays.length && moMany(birthdays.length, "birthday"), to >= today && moMany(free.length, "day with nothing on", "days with nothing on")].filter(Boolean).join(", ");
  body.replaceChildren(...(cal ? [] : [el("p", { class: "td-none" }, "Your calendar isn't connected, or didn't answer.")]), el("div", { class: "td-parts lb-week" }, moGrid(first, last, events, tasks, birthdays, today), ...(often.length ? [moOften(often)] : [])));
  if (!once.length && !tasks.length && !birthdays.length) body.append(el("p", { class: "td-none mo-none" }, often.length ? "Besides what repeats, nothing's planned." : "Nothing's planned in this month yet."));
  else body.append(el("div", { class: "td-parts lb-week mo-weeks" }, ...moWeeks(first, last, once, tasks, birthdays, linked, today)));
  if (from > today) return;
  const was = el("div", { class: "td-parts lb-week" });
  body.append(el("h2", { class: "lb-next" }, to < today ? "What it was" : "So far"), was);
  lbFill(was, from, to < today ? to : today, true, "Your apps have nothing else from it.", Object.keys(LB_PARTS).filter((p) => p !== "events"));
}

// Whether an event is on that day, also one of several days.
function moOn(e, ymd) {
  const start = tdYmd(moStart(e));
  if (start >= ymd) return start === ymd;
  // An all-day event's end is the day after it; one until midnight isn't on the next.
  const end = e.allDay ? new Date(`${e.end}T00:00`) : new Date(e.end || e.start);
  return ymd <= tdYmd(new Date(end - 1));
}

// The month small: each day with a mark for what it has, a click for the Calendar.
function moGrid(first, last, events, tasks, birthdays, today) {
  const grid = el("div", { class: "mo-grid" }, ...Array.from({ length: 7 }, (_, i) => el("b", {}, new Date(2026, 0, 4 + CAL_FIRST + i).toLocaleDateString([], { weekday: "narrow" }))), ...Array.from({ length: (first.getDay() - CAL_FIRST + 7) % 7 }, () => el("i", {})));
  for (let d = first; d <= last; d = lbPlus(d, 1)) {
    const ymd = tdYmd(d), on = events.filter((e) => moOn(e, ymd)), due = tasks.filter((t) => tdYmd(new Date(t.due)) === ymd), born = birthdays.filter((e) => moOn(e, ymd));
    const what = [on.length && moMany(on.length, "event"), due.length && moMany(due.length, "thing due", "things due"), born.length && moMany(born.length, "birthday")].filter(Boolean).join(", ") || "Nothing on", name = `${d.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" })}: ${what}`;
    const b = el("button", { type: "button", class: ymd === today ? "today" : ymd < today ? "past" : "", title: name, "aria-label": name }, String(d.getDate()), el("span", {}, ...(on.length ? [el("i", { class: "on" }, on.length > 1 ? String(on.length) : "")] : []), ...(due.length ? [el("i", { class: "due" })] : []), ...(born.length ? [el("i", { class: "born" })] : [])));
    b.addEventListener("click", () => calGoTo({ id: "", start: ymd }));
    grid.append(b);
  }
  return el("section", { class: "td-part" }, grid, el("p", { class: "mo-key" }, el("i", { class: "on" }), "Events", el("i", { class: "due" }), "Due", el("i", { class: "born" }), "Birthdays"));
}

// What's on again and again: its weekdays, not every date.
function moOften(groups) {
  const when = (same) => {
    const days = [...new Set(same.map((e) => (moStart(e).getDay() + 6) % 7))].sort(), hours = new Set(same.map((e) => (e.allDay ? "" : tdTime(moStart(e))))), name = (i) => new Date(2026, 0, 5 + i).toLocaleDateString([], { weekday: "short" });
    const row = days.length > 2 && days.at(-1) - days[0] === days.length - 1;
    return [row ? `${name(days[0])} to ${name(days.at(-1))}` : days.map(name).join(", "), hours.size === 1 ? [...hours][0] : ""].filter(Boolean).join(", ");
  };
  return el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "What repeats"), ...groups.sort((a, b) => b.length - a.length).slice(0, 12).map((same) => tdLine({ title: same[0].title || "(No title)", sub: when(same), side: `${same.length} times`, run: () => calGoTo(same[0]) })));
}

// Each week with something in it: its events, what's due, birthdays, by day.
function moWeeks(first, last, events, tasks, birthdays, linked, today) {
  const rows = [...events.map((e) => ({ at: moStart(e), line: () => { const n = linked.get(lkEvent(e).key); return tdLine({ title: e.title || "(No title)", sub: [e.location, n && `${n} linked`].filter(Boolean).join(" · "), side: `${moDay(moStart(e))}${e.allDay ? "" : `, ${tdTime(moStart(e))}`}`,
    mark: el("i", { class: "td-bar", ...(e.color ? { style: `background: ${e.color}` } : {}) }), run: () => calGoTo(e) }); } })),
  ...tasks.map((t) => ({ at: new Date(t.due), line: () => tdLine({ title: t.title, sub: "Due", side: moDay(new Date(t.due)), cls: tdYmd(new Date(t.due)) < today ? "late" : "", mark: el("i", { class: "mo-dot due" }), run: () => tkGoTo(t) }) })),
  ...birthdays.map((e) => ({ at: moStart(e), line: () => tdLine({ title: e.title, side: moDay(moStart(e)), mark: el("i", { class: "mo-dot born" }), run: () => calGoTo(e) }) }))].sort((a, b) => a.at - b.at);
  const weeks = [];
  for (let monday = lbMonday(first); monday <= last; monday = lbPlus(monday, 7)) {
    const next = lbPlus(monday, 7), own = rows.filter((r) => (r.at >= monday || monday <= first) && r.at < next); // one that began before the month: in its first week
    if (!own.length) continue;
    const a = monday < first ? first : monday, b = lbPlus(next, -1) > last ? last : lbPlus(next, -1), here = tdYmd(a) <= today && today <= tdYmd(b), past = tdYmd(b) < today;
    rows.splice(0, rows.length, ...rows.filter((r) => !own.includes(r)));
    weeks.push(el("section", { class: `td-part${past ? " mo-past" : ""}` }, el("h2", { class: "lb-title" }, `${a.getDate()} to ${b.toLocaleDateString([], { day: "numeric", month: "long" })}${here ? ", this week" : ""}`), ...own.map((r) => r.line())));
  }
  return weeks;
}
