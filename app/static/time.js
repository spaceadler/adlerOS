// Your Time, a page of Overview: how long each app is in front of you, by
// day, week, month and year, like an iPhone's Screen Time, with something to
// do about it. Counted here: every few seconds, the
// app of the window in front, when the page is on screen and you've touched
// it lately or a film is on; and what's playing. Told to adlerOS every
// minute (features/time_spent.py), which keeps it on your own machine.
// A limit you set shows a page over the app once the day's time is up.
// Uses $, el, svg, api, toast, wm, isOpen, openWindow, closeWindow,
// registerWindow, lbMonday, lbPlus, openMenu, confirmDialog, nameDialog's look,
// openModal, closeModal, phoneLayout, bigOn, carOn, music, pc, vd, iptv, big.
"use strict";

const YT_TICK = 5000, YT_TELL = 60000, YT_AWAY = 120000; // away: this long without a touch
const YT_LIMITS = [15, 30, 45, 60, 90, 120, 180, 240];
const YT_ICONS = { close: ["M18 6 6 18", "M6 6l12 12"], left: ["m15 6-6 6 6 6"], right: ["m9 6 6 6-6 6"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
const yt = { built: false, on: true, apps: {}, plays: new Map(), front: "", last: 0, told: 0, touched: Date.now(), limits: {}, today: {}, more: {}, warned: {}, span: "week", at: null, data: null };

// ---------------------------------------------------------- counting

// The app in front: "music", "luna", or an installed app's id. "" at home.
function ytFront() {
  if (typeof carOn === "function" && carOn()) return "car";
  if (typeof bigOn === "function" && bigOn()) return "tv";
  const id = desktopMode() ? wm.active : [...wm.order].reverse().find((o) => isOpen(o) && !$(o)?.classList.contains("minimized"));
  if (!id || !isOpen(id)) return "";
  const w = wm.windows.get(id);
  return w?.app ? w.app.id : w?.dock || w?.icon || (id === "ga-photo" ? "gallery" : id === "viewer" ? "files" : /^pad/.test(id) ? "notepad" : id);
}

// What's playing: [{kind, item, title, by, of, list}] (list: the playlist a song is from).
function ytPlaying() {
  const on = [];
  const id = typeof music !== "undefined" && !music.audio.paused && muCurrent(), s = id && muSong(id);
  if (s) on.push(s.station ? { kind: "station", item: String(s.station), title: s.title, by: "", of: "" } : { kind: "song", item: id, title: s.title, by: (s.artists || []).join(", "), of: s.album || "", list: music.playlists.some((p) => p.name === music.from) ? music.from : "" });
  if (pc.np && !pc.audio.paused) on.push({ kind: pc.np.ep ? "podcast" : "book", item: `${pc.np.id}/${pc.np.ep || ""}`, title: pc.np.title, by: pc.np.author, of: pc.np.ep ? pc.np.show : "" });
  const v = vd.player;
  if (v && !v.video.paused) on.push({ kind: "video", item: String(v.item.id), title: v.item.name, by: "", of: v.item.series || "" });
  // Live TV in its window, and over the whole screen on a TV or in the car (bigui.js).
  for (const [c, box] of [[iptv.playing?.c, "iptv"], [big.live?.list[big.live.i], "big-live"]]) {
    const tv = c && document.querySelector(`#${box} video`);
    if (tv && !tv.paused) on.push({ kind: "channel", item: String(c.id), title: c.name, by: "", of: "" });
  }
  return on;
}

function ytTick() {
  const now = Date.now(), since = Math.min((now - (yt.last || now)) / 1000, 75);
  yt.last = now;
  if (!yt.on || !state.apps) return;
  const playing = ytPlaying();
  for (const p of playing) {
    const key = `${p.kind}|${p.item}`, one = yt.plays.get(key) || { ...p, at: Math.round(now / 1000), seconds: 0, seen: now };
    // The same one again after a stop of ten minutes is another time.
    if (now - one.seen > 600000) { one.at = Math.round(now / 1000); one.seconds = 0; }
    one.seconds += since;
    one.seen = now;
    yt.plays.set(key, one);
  }
  const watching = playing.some((p) => ["video", "channel"].includes(p.kind));
  const app = !document.hidden && $("lock").hidden && (now - yt.touched < YT_AWAY || watching) ? ytFront() : "";
  if (app) {
    const n = (yt.apps[app] ??= [0, 0]);
    n[0] += Math.min(since, 20); // the machine slept: not all of it
    if (app !== yt.front) n[1]++;
    if (yt.limits[app]) yt.today[app] = (yt.today[app] || 0) + Math.min(since, 20);
    ytLimit(app);
  }
  yt.front = app;
  if (now - yt.told > YT_TELL) ytTell();
}

function ytBeat() {
  const now = new Date(), apps = {}, plays = [];
  for (const [app, [s, n]] of Object.entries(yt.apps)) if (Math.round(s) || n) apps[app] = [Math.round(s), n];
  for (const [key, p] of yt.plays) {
    if (Math.round(p.seconds)) { const { seen, seconds, ...rest } = p; plays.push({ ...rest, seconds: Math.round(seconds) }); }
    if (+now - p.seen > 600000) yt.plays.delete(key); else p.seconds = 0;
  }
  yt.apps = {};
  yt.told = +now;
  const device = typeof carOn === "function" && carOn() ? "car" : typeof bigOn === "function" && bigOn() ? "tv" : phoneLayout() ? "phone" : matchMedia("(pointer: coarse)").matches ? "tablet" : "computer";
  return Object.keys(apps).length || plays.length ? { day: tdYmd(now), hour: now.getHours(), device, apps, plays } : null;
}

async function ytTell() {
  const beat = ytBeat();
  if (!beat) return;
  const { status, body } = await api("/api/time/beat", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(beat) }).catch(() => ({ status: 0 }));
  if (status === 200) ytKnow(body);
  else if (status !== 400) { // the server's away: told with the next one
    for (const [app, [s, n]] of Object.entries(beat.apps)) { const m = (yt.apps[app] ??= [0, 0]); m[0] += s; m[1] += n; }
    for (const p of beat.plays) { const one = yt.plays.get(`${p.kind}|${p.item}`); if (one) one.seconds += p.seconds; else yt.plays.set(`${p.kind}|${p.item}`, { ...p, seen: Date.now() }); }
  }
}
function ytKnow({ on, limits = yt.limits, today = {} }) { yt.on = on; yt.limits = limits; Object.assign(yt.today, today); }

// Told on the way out too, and what's limited asked for at the start.
addEventListener("pagehide", () => {
  const beat = yt.on && ytBeat();
  if (beat) navigator.sendBeacon?.("/api/time/beat", new Blob([JSON.stringify(beat)], { type: "application/json" }));
});
for (const type of ["pointerdown", "pointermove", "keydown", "wheel", "touchstart"]) addEventListener(type, () => { yt.touched = Date.now(); }, { capture: true, passive: true });
// A click inside an app's frame isn't seen from here; its frame having the focus is.
setInterval(() => { if (document.activeElement?.tagName === "IFRAME" && document.hasFocus()) yt.touched = Math.max(yt.touched, Date.now() - YT_AWAY / 2); ytTick(); }, YT_TICK);
document.addEventListener("visibilitychange", ytTick);

async function ytStart() {
  const day = tdYmd(new Date()), { status, body } = await api(`/api/time?from=${day}&to=${day}`).catch(() => ({ status: 0 }));
  if (status !== 200) return;
  const today = {};
  for (const [, , app, s] of body.rows) today[app] = (today[app] || 0) + s;
  ytKnow({ ...body, today });
}

// ------------------------------------------------------------ a limit

const ytDay = () => tdYmd(new Date());
function ytLimit(app) {
  if (yt.countedDay && yt.countedDay !== ytDay()) { yt.today = {}; yt.warned = {}; } // midnight
  yt.countedDay = ytDay();
  const limit = yt.limits[app];
  if (!limit) return;
  const kept = winLoad("adleros.timeMore", {}), more = kept.day === ytDay() ? kept.apps?.[app] : 0;
  if (more === "all") return;
  const left = (limit + (more || 0)) * 60 - (yt.today[app] || 0);
  if (left <= 0) ytStop(app, limit);
  else if (left <= 300 && !yt.warned[app]) { yt.warned[app] = true; toast(`${ytName(app)}: ${Math.max(1, Math.ceil(left / 60))} minutes left for today.`); }
}

// Over the app's window: its time's up. You can always have more.
function ytStop(app, limit) {
  const id = desktopMode() ? wm.active : [...wm.order].reverse().find((o) => isOpen(o));
  const sheet = id && $(id);
  if (!sheet || sheet.querySelector(".yt-stop")) return;
  for (const m of sheet.querySelectorAll("video, audio")) m.pause();
  const b = (label, cls, run) => { const x = el("button", { type: "button", class: cls }, label); x.addEventListener("click", () => { cover.remove(); run(); }); return x; };
  const more = (n) => { const kept = winLoad("adleros.timeMore", {}), apps = kept.day === ytDay() ? kept.apps || {} : {}; apps[app] = n === "all" ? n : (apps[app] || 0) + Math.max(0, Math.ceil((yt.today[app] || 0) / 60) - limit - (apps[app] || 0)) + n; winSave("adleros.timeMore", { day: ytDay(), apps }); yt.warned[app] = false; };
  const cover = el("div", { class: "yt-stop", role: "alertdialog", "aria-label": "Time's up" }, el("h2", {}, "That's it for today"), el("p", {}, `You gave ${ytName(app)} ${ytLong(limit * 60)} a day.`),
    b("Close it", "button-primary", () => { const w = wm.windows.get(id); (w?.close || (() => closeWindow(id)))(); }), b("15 more minutes", "button-secondary", () => more(15)), b("No limit today", "yt-plain", () => more("all")));
  sheet.append(cover);
  cover.querySelector("button").focus();
}

// --------------------------------------------------------- the window

// o: { span: "day", "week", "month" or "year", at: a day in it }.
function openTime(o = {}) {
  ytBuild();
  Object.assign(yt, { span: YT_SPANS[o.span] ? o.span : "week", at: ytMidnight(o.at) });
  openWindow("time");
  ytTell().then(ytLoad);
}
function closeTime() { closeWindow("time"); }

const ytName = (app) => ({ tv: "TV", car: "Car", time: "Your Time" })[app] || (BUILT_IN.find((b) => ownWindow(b) === app) || ownApp(app))?.name || appById(app)?.name || app;
const ytLong = (s) => { const m = Math.round(s / 60); return m < 1 ? (s ? "under a minute" : "0 min") : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; };
const ytIcon = (app) => { const a = appById(app); return a ? el("span", { class: "app-icon yt-icon" }, plateFor(a)) : el("img", { class: "yt-icon", src: ownIcon((BUILT_IN.find((b) => ownWindow(b) === app) || ownApp(app))?.id || "time"), alt: "" }); };

function ytBuild() {
  if (yt.built) return;
  yt.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Your Time" }, svg(YT_ICONS.close));
  close.addEventListener("click", closeTime);
  document.body.insertBefore(el("section", { id: "time", class: "sheet music-app time-app", "aria-label": "Your Time", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("main", { class: "td-main yt-main", id: "yt-main", tabindex: "-1" })), $("modal"));
  registerWindow("time", { title: "Your Time", close: closeTime, hide: closeTime, icon: "today", size: [820, 760] });
}

const ytMidnight = (day) => { const d = day ? new Date(`${day}T00:00`) : new Date(); return new Date(d.getFullYear(), d.getMonth(), d.getDate()); };
const ytSay = (d, how) => d.toLocaleDateString([], how);
const ytSpans = (a, b) => `${ytSay(a, a.getFullYear() === b.getFullYear() ? { day: "numeric", month: "short" } : { day: "numeric", month: "short", year: "numeric" })} to ${ytSay(b, { day: "numeric", month: "short", year: "numeric" })}`;

// Each span: the first day of the one a day is in, the same some spans on,
// what it's called, and what it's cut into: the days, or for a year its months.
const YT_SPANS = {
  day: { name: "Day", first: (d) => d, on: (d, n) => lbPlus(d, n), title: (a) => ytSay(a, { weekday: "long", day: "numeric", month: "long", year: "numeric" }), now: "Today" },
  week: { name: "Week", first: (d) => lbMonday(d), on: (d, n) => lbPlus(d, n * 7), title: (a, z) => ytSpans(a, z), now: "This week", each: "Each day", label: (d) => ytSay(d, { weekday: "short" }), into: "day" },
  month: { name: "Month", first: (d) => new Date(d.getFullYear(), d.getMonth(), 1), on: (d, n) => new Date(d.getFullYear(), d.getMonth() + n, 1), title: (a) => ytSay(a, { month: "long", year: "numeric" }), now: "This month", each: "Each day", label: (d) => (d.getDate() % 7 === 1 ? String(d.getDate()) : ""), into: "day" },
  year: { name: "Year", first: (d) => new Date(d.getFullYear(), 0, 1), on: (d, n) => new Date(d.getFullYear() + n, 0, 1), title: (a) => String(a.getFullYear()), now: "This year", each: "Each month", label: (d) => ytSay(d, { month: "narrow" }), into: "month" },
};

async function ytLoad() {
  const s = YT_SPANS[yt.span], first = s.first(yt.at), last = lbPlus(s.on(first, 1), -1), before = s.on(first, -1), ask = (yt.asked = (yt.asked || 0) + 1), current = yt.span === "week" && tdYmd(first) <= ytDay() && ytDay() <= tdYmd(last);
  const [a, tips] = await Promise.all([api(`/api/time?${new URLSearchParams({ from: tdYmd(before), to: tdYmd(last), ...(yt.span === "year" ? { by: "month" } : {}) })}`), current ? api(`/api/time/advice?day=${ytDay()}`) : null]).catch(() => [{ status: 0 }]);
  if (ask !== yt.asked) return;
  if (a.status !== 200) return $("yt-main").replaceChildren(el("p", { class: "td-none" }, a.body?.error || "adlerOS can't be reached."));
  yt.data = { first, last, before, rows: a.body.rows, since: a.body.since, tips: tips?.body?.advice || [] };
  yt.on = a.body.on;
  yt.limits = a.body.limits;
  ytDraw();
}

const ytSum = (rows) => rows.reduce((n, r) => n + r[3], 0);
// The days of a span that were counted: from the first there is, until today.
const ytCounted = (first, last, since) => { const a = tdYmd(first) > since ? first : ytMidnight(since), b = tdYmd(last) < ytDay() ? last : ytMidnight(); return since ? Math.max(1, Math.round((b - a) / 86400000) + 1) : 1; };
// By app: [[app, [seconds, times opened]]], the most first.
function ytApps(rows) {
  const apps = new Map();
  for (const [, , app, s, n] of rows) { const one = apps.get(app) || [0, 0]; one[0] += s; one[1] += n; apps.set(app, one); }
  return [...apps].sort((a, b) => b[1][0] - a[1][0]);
}

function ytDraw() {
  const { first, last, before, rows, since, tips } = yt.data, main = $("yt-main"), scroll = main.scrollTop, s = YT_SPANS[yt.span], day = yt.span === "day", key = (d) => tdYmd(d).slice(0, yt.span === "year" ? 7 : 10);
  const mine = rows.filter((r) => r[0] >= key(first)), then = rows.filter((r) => r[0] < key(first)), counted = ytCounted(first, last, since), now = tdYmd(first) <= ytDay() && ytDay() <= tdYmd(last);
  const go = (span, at) => { Object.assign(yt, { span, at }); main.scrollTop = 0; ytLoad(); };
  const nav = (label, icon, off, run) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", run); return b; };
  const menu = nav("More", YT_ICONS.more, false, (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [{ label: "Your Year", run: () => openYear() }, { label: yt.on ? "Stop counting" : "Start counting", run: ytSwitch }, { label: "Clear everything counted…", destructive: true, run: ytForget }]); });
  const total = ytSum(mine), avg = total / counted, was = ytSum(then) / ytCounted(before, lbPlus(first, -1), since), change = !day && was && since <= tdYmd(before) ? Math.round((avg / was - 1) * 100) : null;
  const spans = el("div", { class: "yt-spans", role: "group", "aria-label": "How long" }, ...Object.entries(YT_SPANS).map(([id, x]) => { const b = el("button", { type: "button", "aria-pressed": String(id === yt.span) }, x.name); b.addEventListener("click", () => go(id, now ? ytMidnight() : first)); return b; }));
  const head = el("header", { class: "td-head" }, el("div", {}, el("p", {}, now ? `${s.now}, ${s.title(first, last)}` : s.title(first, last)), el("h1", {}, day ? ytLong(total) : `${ytLong(avg)} a day`),
    day || !total ? "" : el("p", {}, `${ytLong(total)} in all${change !== null && Math.abs(change) > 2 ? `, ${Math.abs(change)}% ${change > 0 ? "more" : "less"} a day than the ${yt.span} before` : ""}`)),
    menu, el("div", { class: "yt-turn" }, spans, nav(`The ${yt.span} before`, YT_ICONS.left, !since || tdYmd(first) <= since, () => go(yt.span, before)), nav(`The ${yt.span} after`, YT_ICONS.right, tdYmd(last) >= ytDay(), () => go(yt.span, s.on(first, 1)))));
  if (!yt.on) return main.replaceChildren(head, el("div", { class: "td-part yt-card" }, el("p", {}, "Nothing is being counted."), ytButton("Start counting", ytSwitch)));
  if (!since) return main.replaceChildren(head, el("p", { class: "td-none" }, "Use adlerOS for a few minutes, and it shows here which apps your time goes to. It's kept on your own machine and goes nowhere else."));
  // Its days or months, a click for one by itself. One colour, since it's one thing that's measured.
  const parts = []; if (!day) for (let d = first; d <= last; d = YT_SPANS[s.into].on(d, 1)) parts.push(d);
  const each = parts.map((d) => ytSum(mine.filter((r) => r[0] === key(d)))), how = yt.span === "year" ? { month: "long" } : { weekday: "long", day: "numeric", month: "long" };
  const bars = day ? "" : el("section", { class: "td-part yt-card" }, el("h2", {}, s.each), ytBars(each, (i) => s.label(parts[i]), (i) => `${ytSay(parts[i], how)}: ${ytLong(each[i])}`, { pick: (i) => go(s.into, parts[i]) }));
  const hours = Array.from({ length: 24 }, (_, h) => ytSum(mine.filter((r) => r[1] === h)) / (day ? 1 : counted));
  const strip = ytBars(hours, (h) => (h % 6 ? "" : `${h}`), (h) => `${String(h).padStart(2, "0")}:00 to ${String(h + 1).padStart(2, "0")}:00: ${ytLong(hours[h])}${day ? "" : " a day"}`, { small: true });
  const list = ytApps(mine), most = list[0]?.[1][0] || 1;
  main.replaceChildren(head, ...tips.map(ytTip), bars, el("section", { class: "td-part yt-card" }, el("h2", {}, day ? "Through the day" : "Through a usual day"), strip),
    el("section", { class: "td-part yt-card yt-apps" }, el("h2", {}, "Apps"), ...list.map(([app, [secs, n]]) => {
      const limit = yt.limits[app];
      const row = el("button", { type: "button", class: "yt-app", title: "Set a limit" }, ytIcon(app), el("span", { class: "yt-words" }, el("b", {}, ytName(app)),
        el("span", { class: "yt-line" }, el("i", { style: `width: ${Math.max(1, (secs / most) * 100)}%` })), el("small", {}, `Opened ${n} ${n === 1 ? "time" : "times"}${limit ? `, limit ${ytLong(limit * 60)} a day` : ""}`)), el("span", { class: "td-side" }, ytLong(secs)));
      row.addEventListener("click", (e) => ytLimitMenu(app, e));
      return row;
    }), list.length ? "" : el("p", { class: "td-none" }, "Nothing was counted then.")));
  if (yt.span !== "year") ytWhere(main, tdYmd(first), now ? ytDay() : tdYmd(last));
  main.scrollTop = scroll;
}

// The apps you used most in it, as lines: for Overview and the look-backs
// (lookback.js). apps: [[app, seconds]], the most first.
const ytLines = (apps, most, o) => apps.slice(0, most).map(([app, s]) => tdLine({ title: ytName(app), side: ytLong(s), mark: ytIcon(app), run: () => openTime(o) }));

// And where you were in that time, from Places, if it has anything.
async function ytWhere(main, from, to) {
  const ask = yt.asked, { status, body } = await api(`/api/lookback?${new URLSearchParams({ part: "places", from, to, tz: lkZone() })}`).catch(() => ({ status: 0 }));
  if (status !== 200 || !body.items.length || ask !== yt.asked) return;
  const list = [...body.items].sort((a, b) => b.minutes - a.minutes).slice(0, 8);
  main.querySelector(".yt-where")?.remove();
  main.append(el("section", { class: "td-part yt-card yt-where" }, el("h2", {}, "Where you were"), ...list.map((p) => tdLine({ title: p.name, sub: p.name.includes(p.town) ? "" : p.town, side: ytLong(p.minutes * 60), run: () => openPlaces({ place: p.id }) }))));
}

const ytButton = (label, run) => { const b = el("button", { type: "button", class: "chip-button" }, label); b.addEventListener("click", run); return b; };

// Columns from one line, a click on one for it by itself. What each is, in words,
// for the mouse and for a screen reader.
function ytBars(values, label, words, { small = false, pick = null } = {}) {
  const top = Math.max(...values, 60), step = [600, 900, 1800, 3600, 7200, 14400, 28800].find((s) => top / s <= 3) || 28800, max = Math.ceil(top / step) * step;
  const lines = []; for (let s = step; s <= max; s += step) lines.push(el("span", { class: "yt-grid", style: `bottom: ${(s / max) * 100}%`, "aria-hidden": "true" }, el("em", {}, s >= 3600 ? `${s / 3600} h` : `${s / 60} min`)));
  return el("div", { class: `yt-bars${small ? " small" : ""}` }, el("div", { class: "yt-plot" }, ...lines, ...values.map((v, i) => {
    const col = el(pick ? "button" : "span", { class: "yt-col", title: words(i), "aria-label": words(i), ...(pick ? { type: "button" } : { role: "img" }) }, el("i", { style: `height: ${v ? Math.max(1.5, (v / max) * 100) : 0}%` }));
    if (pick) col.addEventListener("click", () => pick(i));
    return col;
  })), el("div", { class: "yt-under", "aria-hidden": "true" }, ...values.map((_, i) => el("span", {}, label(i)))));
}

// What stands out, and the one thing to do about it.
function ytTip(t) {
  const name = ytName(t.app), set = () => ytButton("Set a limit", (e) => ytLimitMenu(t.app, e));
  const [words, button] = t.kind === "late" ? [`${ytLong(t.minutes * 60)} of ${name} after 23:00 this week.`, set()]
    : t.kind === "more" ? [`${name} took ${ytLong(t.minutes * 60)} this week, up from ${ytLong(t.before * 60)}.`, set()]
      : [`You look into ${name} ${t.times} times a day, for ${t.seconds} seconds. Overview has what's new from all your apps at once.`, ytButton("Open Overview", () => openToday())];
  return el("div", { class: "td-part yt-tip" }, el("p", {}, words), button);
}

function ytLimitMenu(app, e) {
  const r = e.currentTarget.getBoundingClientRect(), now = yt.limits[app];
  const set = async (minutes) => {
    const { status, body } = await api("/api/time/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ app, minutes }) }).catch(() => ({ status: 0 }));
    if (status !== 200) return toast(body?.error || "That didn't work.");
    yt.limits = body.limits;
    ytStart();
    ytDraw();
    toast(minutes ? `${ytName(app)}: ${ytLong(minutes * 60)} a day.` : `${ytName(app)}: no limit.`);
  };
  openMenu(e.clientX || r.left, e.clientY || r.bottom, [...YT_LIMITS.map((m) => ({ label: `${ytLong(m * 60)} a day`, checked: now === m, run: () => set(m) })), ...(now ? [{ label: "No limit", run: () => set(0) }] : [])]);
}

async function ytSwitch() {
  const { status, body } = await api("/api/time/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ on: !yt.on }) }).catch(() => ({ status: 0 }));
  if (status !== 200) return toast("That didn't work.");
  Object.assign(yt, { on: body.on, apps: {}, plays: new Map() });
  if (isOpen("time")) ytLoad();
}
async function ytForget() {
  if (!await confirmDialog({ title: "Clear everything counted?", body: "The time in your apps and what you listened to and watched, on every device. The files and apps themselves aren't touched.", button: "Clear", destructive: true })) return;
  const { status } = await api("/api/time/forget", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => ({ status: 0 }));
  toast(status === 200 ? "Cleared." : "That didn't work.");
  Object.assign(yt, { apps: {}, plays: new Map(), today: {} });
  ytLoad();
}
