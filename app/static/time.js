// Your Time: how long each app is in front of you, like an iPhone's Screen
// Time, with something to do about it. Counted here: every few seconds, the
// app of the window in front, when the page is on screen and you've touched
// it lately or a film is on; and what's playing. Told to adlerOS every
// minute (features/time_spent.py), which keeps it on your own machine.
// A limit you set shows a page over the app once the day's time is up.
// Uses $, el, svg, api, toast, wm, isOpen, openWindow, closeWindow,
// registerWindow, toggleWindow, openMenu, confirmDialog, nameDialog's look,
// openModal, closeModal, phoneLayout, bigOn, carOn, music, pc, vd, iptv.
"use strict";

const YT_TICK = 5000, YT_TELL = 60000, YT_AWAY = 120000; // away: this long without a touch
const YT_LIMITS = [15, 30, 45, 60, 90, 120, 180, 240];
const YT_ICONS = { close: ["M18 6 6 18", "M6 6l12 12"], left: ["m15 6-6 6 6 6"], right: ["m9 6 6 6-6 6"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
const yt = { built: false, on: true, apps: {}, plays: new Map(), front: "", last: 0, told: 0, touched: Date.now(), limits: {}, today: {}, more: {}, warned: {}, week: 0, day: null, data: null };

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
  const tv = iptv.playing && document.querySelector("#iptv video");
  if (tv && !tv.paused) on.push({ kind: "channel", item: String(iptv.playing.c.id), title: iptv.playing.c.name, by: "", of: "" });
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

function openTime() {
  ytBuild();
  openWindow("time");
  ytTell().then(ytLoad);
}
function toggleTime() { toggleWindow("time", openTime); }
function closeTime() { closeWindow("time"); }

const ytName = (app) => ({ tv: "TV", car: "Car", time: "Your Time", store: "App Store", usage: "Live Usage" })[app] || BUILT_IN.find((b) => b.id === app)?.name || appById(app)?.name || app;
const ytLong = (s) => { const m = Math.round(s / 60); return m < 1 ? (s ? "under a minute" : "0 min") : m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; };
const ytIcon = (app) => { const a = appById(app); return a ? el("span", { class: "app-icon yt-icon" }, plateFor(a)) : el("img", { class: "yt-icon", src: BUILT_IN.some((b) => b.id === app) ? `/api/dock-icon/${app}` : "/static/dock/time.svg", alt: "" }); };

function ytBuild() {
  if (yt.built) return;
  yt.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Your Time" }, svg(YT_ICONS.close));
  close.addEventListener("click", closeTime);
  document.body.insertBefore(el("section", { id: "time", class: "sheet music-app time-app", "aria-label": "Your Time", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("main", { class: "td-main yt-main", id: "yt-main", tabindex: "-1" })), $("modal"));
  registerWindow("time", { title: "Your Time", close: closeTime, hide: closeTime, dock: "time", size: [820, 760] });
}

// The seven days ending today, or weeks before.
const ytDays = (weeks) => Array.from({ length: 7 }, (_, i) => tdDays(i - 6 - weeks * 7));

async function ytLoad() {
  const days = ytDays(yt.week), before = ytDays(yt.week + 1), ask = (yt.asked = (yt.asked || 0) + 1);
  const [a, tips] = await Promise.all([api(`/api/time?from=${tdYmd(before[0])}&to=${tdYmd(days[6])}`), yt.week ? null : api(`/api/time/advice?day=${ytDay()}`)]).catch(() => [{ status: 0 }]);
  if (ask !== yt.asked) return;
  if (a.status !== 200) return $("yt-main").replaceChildren(el("p", { class: "td-none" }, a.body?.error || "adlerOS can't be reached."));
  yt.data = { days: days.map(tdYmd), before: before.map(tdYmd), rows: a.body.rows, since: a.body.since, tips: tips?.body?.advice || [] };
  yt.on = a.body.on;
  yt.limits = a.body.limits;
  if (!yt.data.days.includes(yt.day)) yt.day = null;
  ytDraw();
}

const ytSum = (rows) => rows.reduce((n, r) => n + r[3], 0);

function ytDraw() {
  const { days, before, rows, since, tips } = yt.data, main = $("yt-main"), scroll = main.scrollTop;
  const mine = rows.filter((r) => (yt.day ? r[0] === yt.day : days.includes(r[0]))), week = rows.filter((r) => days.includes(r[0])), then = rows.filter((r) => before.includes(r[0]));
  const perDay = days.map((d) => ytSum(week.filter((r) => r[0] === d))), counted = days.filter((d) => since && d >= since && d <= ytDay()).length || 1;
  const nav = (label, icon, off, run) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", run); return b; };
  const turn = (n) => () => { yt.week += n; yt.day = null; ytLoad(); };
  const menu = nav("More", YT_ICONS.more, false, (e) => { const r = e.currentTarget.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [{ label: "Your Year", run: () => openYear() }, { label: yt.on ? "Stop counting" : "Start counting", run: ytSwitch }, { label: "Clear everything counted…", destructive: true, run: ytForget }]); });
  const d = (ymd, how) => new Date(`${ymd}T00:00`).toLocaleDateString([], how);
  const total = ytSum(mine), avg = ytSum(week) / counted, was = ytSum(then) / 7, change = was && since <= before[0] ? Math.round((avg / was - 1) * 100) : null;
  const head = el("header", { class: "td-head" }, el("div", {}, el("p", {}, yt.day ? d(yt.day, { weekday: "long", day: "numeric", month: "long" }) : yt.week ? `${d(days[0], { day: "numeric", month: "short" })} – ${d(days[6], { day: "numeric", month: "short" })}` : "The last seven days"),
    el("h1", {}, yt.day ? ytLong(total) : `${ytLong(avg)} a day`), !yt.day && change !== null && Math.abs(change) > 2 ? el("p", {}, `${Math.abs(change)}% ${change > 0 ? "more" : "less"} than the week before`) : ""),
    menu, el("div", { class: "yt-turn" }, nav("The week before", YT_ICONS.left, !since || days[0] <= since, turn(1)), nav("The week after", YT_ICONS.right, !yt.week, turn(-1))));
  if (!yt.on) return main.replaceChildren(head, el("div", { class: "td-part yt-card" }, el("p", {}, "Nothing is being counted."), ytButton("Start counting", ytSwitch)));
  if (!since) return main.replaceChildren(head, el("p", { class: "td-none" }, "Use adlerOS for a few minutes, and it shows here which apps your time goes to. It's kept on your own machine and goes nowhere else."));
  // The days: one colour, since it's one thing that's measured.
  const bars = ytBars(perDay, (i) => d(days[i], { weekday: "short" }), (i) => `${d(days[i], { weekday: "long", day: "numeric", month: "long" })}: ${ytLong(perDay[i])}`, { pick: (i) => { yt.day = yt.day === days[i] ? null : days[i]; ytDraw(); }, on: yt.day ? days.indexOf(yt.day) : -1 });
  const hours = Array.from({ length: 24 }, (_, h) => ytSum(mine.filter((r) => r[1] === h)) / (yt.day ? 1 : counted));
  const strip = ytBars(hours, (h) => (h % 6 ? "" : `${h}`), (h) => `${String(h).padStart(2, "0")}:00 to ${String(h + 1).padStart(2, "0")}:00: ${ytLong(hours[h])}${yt.day ? "" : " a day"}`, { small: true });
  const apps = new Map();
  for (const [, , app, s, n] of mine) { const one = apps.get(app) || [0, 0]; one[0] += s; one[1] += n; apps.set(app, one); }
  const list = [...apps].sort((a, b) => b[1][0] - a[1][0]), most = list[0]?.[1][0] || 1;
  main.replaceChildren(head, ...tips.map(ytTip),
    el("section", { class: "td-part yt-card" }, el("h2", {}, "Each day"), bars), el("section", { class: "td-part yt-card" }, el("h2", {}, yt.day ? "Through the day" : "Through a usual day"), strip),
    el("section", { class: "td-part yt-card" }, el("h2", {}, "Apps"), ...(list.length ? list : [["", [0, 0]]]).filter(([a]) => a).map(([app, [s, n]]) => {
      const limit = yt.limits[app];
      const row = el("button", { type: "button", class: "yt-app", title: "Set a limit" }, ytIcon(app), el("span", { class: "yt-words" }, el("b", {}, ytName(app)),
        el("span", { class: "yt-line" }, el("i", { style: `width: ${Math.max(1, (s / most) * 100)}%` })), el("small", {}, `Opened ${n} ${n === 1 ? "time" : "times"}${limit ? `, limit ${ytLong(limit * 60)} a day` : ""}`)), el("span", { class: "td-side" }, ytLong(s)));
      row.addEventListener("click", (e) => ytLimitMenu(app, e));
      return row;
    }), list.length ? "" : el("p", { class: "td-none" }, "Nothing that day.")));
  ytWhere(main, yt.day || days[0], yt.day || days[6]);
  main.scrollTop = scroll;
}

// And where you were in that time, from Places, if it has anything.
async function ytWhere(main, from, to) {
  const ask = yt.asked, day = yt.day, { status, body } = await api(`/api/lookback?${new URLSearchParams({ part: "places", from, to, tz: lkZone() })}`).catch(() => ({ status: 0 }));
  if (status !== 200 || !body.items.length || ask !== yt.asked || day !== yt.day) return;
  const list = [...body.items].sort((a, b) => b.minutes - a.minutes).slice(0, 8);
  main.querySelector(".yt-where")?.remove();
  main.append(el("section", { class: "td-part yt-card yt-where" }, el("h2", {}, "Where you were"), ...list.map((p) => tdLine({ title: p.name, sub: p.name.includes(p.town) ? "" : p.town, side: ytLong(p.minutes * 60), run: () => openPlaces({ place: p.id }) }))));
}

const ytButton = (label, run) => { const b = el("button", { type: "button", class: "chip-button" }, label); b.addEventListener("click", run); return b; };

// Columns from one line, a click on one for its day. What each is, in words,
// for the mouse and for a screen reader.
function ytBars(values, label, words, { small = false, pick = null, on = -1 } = {}) {
  const top = Math.max(...values, 60), step = [600, 900, 1800, 3600, 7200, 14400, 28800].find((s) => top / s <= 3) || 28800, max = Math.ceil(top / step) * step;
  const lines = []; for (let s = step; s <= max; s += step) lines.push(el("span", { class: "yt-grid", style: `bottom: ${(s / max) * 100}%`, "aria-hidden": "true" }, el("em", {}, s >= 3600 ? `${s / 3600} h` : `${s / 60} min`)));
  return el("div", { class: `yt-bars${small ? " small" : ""}` }, el("div", { class: "yt-plot" }, ...lines, ...values.map((v, i) => {
    const col = el(pick ? "button" : "span", { class: `yt-col${on >= 0 && on !== i ? " off" : ""}`, title: words(i), "aria-label": words(i), ...(pick ? { type: "button", "aria-pressed": String(on === i) } : { role: "img" }) }, el("i", { style: `height: ${v ? Math.max(1.5, (v / max) * 100) : 0}%` }));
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
