// Overview: your day on one page, gathered from your apps, with your week,
// month and year, your time and your links as its other tabs. What's on, what's
// due, whose birthday it is, new mail and news, how the house is, this day in
// other years, and what you were in the middle of. Each part is asked for by
// itself and drawn as it comes; one whose app isn't set up isn't there, and
// one that doesn't answer says so. A line opens that very thing in its app.
// Uses $, el, svg, api, toast, state, openWindow, closeWindow, isOpen,
// registerWindow, toggleWindow, bigEvents, tvVideoList, bigPodsReady,
// bigPodContinue, bigBookItem, and each app's own way in (calGoTo, tkGoTo…).
"use strict";

const TD_EVERY = 5 * 60 * 1000; // looked at again this often while it's open
const TD_ICONS = { close: ["M18 6 6 18", "M6 6l12 12"], refresh: ["M20 11a8 8 0 1 0-2.3 6.3", "M20 5v6h-6"] };
const td = { built: false, tab: "day", ask: 0, at: 0, day: "" };

// Its tabs, each a page of its own that draws into its own part of the window
// (id): Your Day here, Your Week (lookback.js), Your Month (month.js), Your
// Year (year-view.js), This Day in every year (years.js), Your Time (time.js),
// Links (links-page.js) and Suggestions (suggest.js).
const TD_TABS = {
  day: { name: "Your Day", id: "td-main", open: () => openToday() },
  week: { name: "Your Week", id: "lb-main", open: () => openWeek() },
  month: { name: "Your Month", id: "mo-main", open: () => openMonth() },
  year: { name: "Your Year", id: "yv-main", open: () => openYear() },
  years: { name: "This Day", id: "ys-main", open: () => openYears() },
  time: { name: "Your Time", id: "yt-main", cls: "yt-main time-app", open: () => openTime() },
  links: { name: "Links", id: "lp-main", cls: "lp-main links-app", open: () => openLinks() },
  suggest: { name: "Suggestions", id: "sg-main", cls: "sg-main", open: () => openSuggestions() },
  metrics: { name: "Metrics", id: "mt-main", cls: "mt-main", open: () => openMetrics() },
};
const tdOn = (tab) => isOpen("today") && td.tab === tab;

function openToday() {
  tdTab("day");
  tdLoad();
}
function toggleToday() { toggleWindow("today", () => openToday()); }
function closeToday() { closeWindow("today"); }

// The window, on one of its tabs. Filling it is the page's own work.
function tdTab(tab) {
  tdBuild();
  td.tab = tab;
  for (const [id, t] of Object.entries(TD_TABS)) {
    $(t.id).hidden = id !== tab;
    const b = $("td-tabs").querySelector(`[data-tab="${id}"]`);
    b.setAttribute("aria-selected", String(id === tab));
    b.tabIndex = id === tab ? 0 : -1;
    if (id === tab) b.scrollIntoView?.({ block: "nearest", inline: "nearest" });
  }
  openWindow("today");
}

function tdBuild() {
  if (td.built) return;
  td.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Overview" }, svg(TD_ICONS.close));
  close.addEventListener("click", closeToday);
  const again = el("button", { type: "button", class: "mu-icon", title: "Look again", "aria-label": "Look again" }, svg(TD_ICONS.refresh));
  again.addEventListener("click", () => tdLoad());
  const tabs = el("div", { class: "td-tabs", id: "td-tabs", role: "tablist", "aria-label": "Overview" }, ...Object.entries(TD_TABS).map(([id, t]) => {
    const b = el("button", { type: "button", role: "tab", "data-tab": id, "aria-controls": t.id }, t.name);
    b.addEventListener("click", () => t.open());
    return b;
  }));
  tabs.addEventListener("keydown", (e) => {
    const dir = { ArrowLeft: -1, ArrowRight: 1 }[e.key], ids = Object.keys(TD_TABS), to = ids[ids.indexOf(td.tab) + dir];
    if (!dir || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    e.preventDefault();
    e.stopPropagation();
    if (to) { TD_TABS[to].open(); tabs.querySelector(`[data-tab="${to}"]`).focus(); }
  });
  const pages = Object.entries(TD_TABS).map(([id, t]) => el("main", { class: `td-main ${t.cls || ""}`.trim(), id: t.id, role: "tabpanel", "aria-label": t.name, tabindex: "-1", hidden: "" },
    ...(id === "day" ? [el("header", { class: "td-head" }, el("div", {}, el("p", { id: "td-date" }), el("h1", { id: "td-hello" })), el("p", { id: "td-weather", class: "td-weather" }), again), el("div", { class: "td-parts", id: "td-parts" })] : [])));
  document.body.insertBefore(el("section", { id: "today", class: "sheet music-app today-app", "aria-label": "Overview", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("div", { class: "td-pages" }, tabs, ...pages)), $("modal"));
  registerWindow("today", { title: "Overview", close: closeToday, hide: () => closeWindow("today"), dock: "today", size: [1060, 780] });
  setInterval(() => { if (tdOn("day") && !document.hidden && Date.now() - td.at > TD_EVERY) tdLoad(); }, 30000);
}

// ------------------------------------------------------------ its parts

const tdZone = () => Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
const tdYmd = (d) => d.toLocaleDateString("sv-SE");
const tdTime = (d) => d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const tdDays = (n) => { const d = new Date(); d.setDate(d.getDate() + n); return d; };
const tdCount = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

// What an address answers; null for an app that isn't set up.
async function tdGet(path) {
  const { status, body } = await api(path);
  if (status === 401) { showLock(); throw new Error("Log in again."); }
  if (status === 409) return null;
  if (status !== 200) throw new Error("no answer");
  return body;
}

// A line: what it is, what tells more, and what it opens. mark: at its start.
// Right click on a line or a tile: open it, copy its words, and with of (a thing,
// links.js) its links. menu: what else can be done to it.
const tdMenu = (node, { title, of, menu }) => menuOn(node, () => [{ label: "Open", run: () => node.click() }, ...(menu?.() || []).filter((i) => i && !i.destructive), of && lkItem(of), title && { label: "Copy", run: () => copyText(title) }, ...(menu?.() || []).filter((i) => i?.destructive)]);
function tdLine({ title, sub = "", side = "", mark = "", cls = "", run, of = null, menu = null }) {
  const line = el("button", { type: "button", class: `td-line ${cls}` }, mark, el("span", { class: "td-words" }, el("b", { dir: "auto" }, title), sub ? el("small", { dir: "auto" }, sub) : ""), side ? el("span", { class: "td-side" }, side) : "");
  line.addEventListener("click", run);
  return tdMenu(line, { title, of, menu });
}
// Events of the same name as one: [[the first, …the rest], …], by when the
// first is. A class or a shift that's on all week takes one line, not five.
function tdSame(events) {
  const by = new Map();
  const at = (e) => +new Date(e.allDay ? `${e.start}T00:00` : e.start); // the server lists them by calendar
  for (const e of [...events].sort((a, b) => at(a) - at(b))) { const k = (e.title || "").trim().toLowerCase() || e.id; if (!by.has(k)) by.set(k, []); by.get(k).push(e); }
  return [...by.values()];
}
// When those are: "Mon to Fri, 09:00", "Mon 09:00, Wed 11:00", or on one day "10:00, 14:00".
function tdTimes(same) {
  const at = same.map((e) => new Date(e.allDay ? `${e.start}T00:00` : e.start)), hour = (i) => (same[i].allDay ? "" : tdTime(at[i]));
  const days = [...new Map(at.map((d) => [tdYmd(d), d])).values()], name = (d) => d.toLocaleDateString([], { weekday: "short" });
  if (days.length === 1) return same.map((_, i) => hour(i) || "All day").join(", ");
  if (new Set(at.map((_, i) => hour(i))).size > 1) return at.map((d, i) => `${name(d)} ${hour(i)}`.trim()).join(", ");
  const row = days.length > 2 && days.every((d, i) => !i || Math.round((new Date(d).setHours(12) - new Date(days[i - 1]).setHours(12)) / 86400000) === 1);
  return `${row ? `${name(days[0])} to ${name(days.at(-1))}` : days.map(name).join(", ")}${hour(0) ? `, ${hour(0)}` : ""}`;
}
// One line for them: one as line() has it, several with how often and when.
function tdEvents(events, line, most) {
  return tdSame(events).slice(0, most).map((same) => (same.length === 1 ? line(same[0]) : tdLine({ title: same[0].title || "(No title)", side: `${same.length} times`,
    sub: [tdTimes(same), new Set(same.map((e) => e.location || "")).size === 1 && same[0].location].filter(Boolean).join(" · "),
    mark: same[0].color ? el("i", { class: "td-bar", style: `background: ${same[0].color}` }) : "", run: () => calGoTo(same[0]) })));
}
// Pictures in a row: what was on this day, what you were in the middle of.
function tdTile({ art, title, sub = "", progress = 0, run, of = null, menu = null }) {
  const tile = el("button", { type: "button", class: "td-tile", title }, el("span", { class: "td-art" }, art(), progress ? el("span", { class: "td-progress" }, el("i", { style: `width: ${Math.min(100, Math.round(progress * 100))}%` })) : ""),
    el("b", { dir: "auto" }, title), sub ? el("small", { dir: "auto" }, sub) : "");
  tile.addEventListener("click", run);
  return tdMenu(tile, { title, of, menu });
}
const tdSay = (text) => el("p", { class: "td-none" }, text);

// What you did today in an app, as a look back on the day has it (lookback.js).
async function tdDone(part) {
  const today = tdYmd(new Date()), got = await tdGet(lbPath(part, today, today));
  const [, ...rows] = (got && LB_PARTS[part](got)) || [];
  return rows.length ? [...rows.slice(0, 5), ...(got.items?.length > 5 && got.total && part !== "photos" ? [tdSay(`${part === "code" ? moMany(got.total, "commit") : got.total} in all today.`)] : [])] : null;
}

// Each: its name, the icon and the opener of its app, and what's in it: a
// list of nodes; null when there's nothing to have it for. wide: across.
const tdUntil = (at) => { const m = Math.max(1, Math.round((at - new Date()) / 60000)); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ""}`; };
const TD_PARTS = [
  { id: "calendar", title: "Calendar", open: () => openCalendar(), async load() {
    const is = await tdGet("/api/calendar/status");
    if (!is?.configured || is.error === "nocalendars" || is.empty) return null;
    if (!is.ok) throw new Error("no answer");
    const events = (await bigEvents(1)).filter((e) => !(e.href || "").includes("/adleros-birthdays/")), today = tdYmd(new Date());
    const day = (e) => (tdYmd(e.at) <= today ? "today" : "tomorrow"); // one that began earlier and goes on is today's
    const line = (e) => tdLine({ title: e.title || "(No title)", sub: e.location || "", side: e.allDay ? "All day" : e.at < new Date() ? "Now" : tdTime(e.at),
      mark: el("i", { class: "td-bar", style: e.color ? `background: ${e.color}` : "" }), run: () => calGoTo(e) });
    const [now, next] = ["today", "tomorrow"].map((d) => events.filter((e) => day(e) === d));
    const soon = events.find((e) => !e.allDay && e.at > new Date() && e.at - new Date() < 3 * 3600000);
    return [...(soon ? [tdLine({ title: `Get ready for ${soon.title || "it"}`, sub: `In ${tdUntil(soon.at)}`, cls: "td-plan", run: () => rdOpen(soon) })] : []), ...(now.length ? tdEvents(now, line, 8) : [tdSay("Nothing more today.")]), ...(next.length ? [el("h3", {}, "Tomorrow"), ...tdEvents(next, line, 4)] : [])];
  } },
  { id: "trips", title: "Trips", open: () => openTrips(), async load() {
    const got = await tdGet(`/api/trips?${new URLSearchParams({ tz: tdZone() })}`), today = tdYmd(new Date()), soon = tdYmd(tdDays(60));
    const next = (got?.trips || []).filter((t) => t.to >= today && t.from <= soon).reverse().slice(0, 3);
    return next.length ? next.map((t) => { const left = t.list.filter((x) => !x.done).length; return tdLine({ title: t.title, sub: [tpDates(t), left && `${left} to do`].filter(Boolean).join(" · "), side: tpWhen(t), run: () => openTrips({ id: t.id }) }); }) : null;
  } },
  { id: "recipes", title: "Recipes", open: () => openRecipes({ view: "week" }), async load() { // what's planned for today
    const got = await tdGet(`/api/recipes/plan?${new URLSearchParams({ from: tdYmd(new Date()), to: tdYmd(new Date()) })}`);
    return got?.plan.length ? got.plan.map((p) => tdLine({ title: p.title, sub: RP_MEALS[p.meal] || "", run: () => openRecipes(p.recipe ? { slug: p.recipe.slug } : { view: "week" }) })) : null;
  } },
  { id: "code", title: "Code", open: () => openCode({ view: "lately" }), load: () => tdDone("code") },
  { id: "mood", title: "Mood", open: () => openMood(), async load() { // once you use it
    if (!winLoad("adleros.moodUsed", false)) return null;
    const got = await tdGet(`/api/mood?${new URLSearchParams({ from: tdYmd(new Date()), to: tdYmd(new Date()), tz: tdZone() })}`);
    if (!got) return null;
    const last = got.entries.at(-1);
    return [tdLine({ title: last ? "How you've been today" : "How are you?", sub: last ? last.values.slice(0, 4).map(([tag, n]) => { const t = got.trackers.find((x) => x.tag === tag); return t && t.type !== "note" ? `${t.label} ${feSays(t, n, true)}` : ""; }).filter(Boolean).join(", ") || last.text : "Nothing entered yet", side: last ? tdTime(new Date(last.at)) : "", run: () => openMood() })];
  } },
  { id: "tasks", title: "Tasks", open: () => openTasks(), async load() {
    const got = await tdGet(`/api/tasks/due?${new URLSearchParams({ until: tdYmd(tdDays(1)), tz: tdZone() })}`);
    if (!got) return null;
    if (!got.tasks.length) return [tdSay("Nothing due today.")];
    const more = got.tasks.length - 8, free = await plToday().catch(() => "");
    return [...(free ? [tdLine({ title: free, sub: "Plan what's due", cls: "td-plan", run: () => openCalendar() })] : []), ...got.tasks.slice(0, 8).map(tdTask), ...(more > 0 ? [tdSay(`And ${more} more.`)] : [])];
  } },
  { id: "birthdays", title: "Birthdays", icon: "contacts", open: () => openContacts(), async load() {
    const got = await tdGet(`/api/today/birthdays?tz=${encodeURIComponent(tdZone())}`);
    if (!got?.items.length) return null;
    const when = (day) => (day === tdYmd(new Date()) ? "Today" : day === tdYmd(tdDays(1)) ? "Tomorrow" : new Date(`${day}T00:00`).toLocaleDateString([], { weekday: "long" }));
    return got.items.map((b) => tdLine({ title: b.name, sub: b.age ? `Turning ${b.age}` : "", side: when(b.day), cls: when(b.day) === "Today" ? "now" : "", of: lkPerson(b), run: () => ctGoTo(b.id) }));
  } },
  { id: "people", title: "Reminders", icon: "contacts", open: () => openContacts(), async load() { // Monica's, about people
    const got = await tdGet(`/api/today/people?tz=${encodeURIComponent(tdZone())}`), today = tdYmd(new Date());
    if (!got?.items.length) return null;
    return got.items.slice(0, 6).map((r) => tdLine({ title: r.title, sub: r.person.name, side: r.day === today ? "Today" : r.day === tdYmd(tdDays(1)) ? "Tomorrow" : new Date(`${r.day}T00:00`).toLocaleDateString([], { weekday: "long" }),
      cls: r.day === today ? "now" : "", of: r.person.in ? lkPerson({ id: r.person.in, name: r.person.name }) : null, run: r.person.in ? () => ctGoTo(r.person.in) : cmGoTo(r.person) || (() => openContacts()) }));
  } },
  { id: "mail", title: "Mail", open: () => openMail(), async load() {
    const got = await tdGet(`/api/today/mail?tz=${encodeURIComponent(tdZone())}`);
    if (!got) return null;
    const lost = got.missing.map((a) => tdSay(`${a} didn't answer.`));
    if (!got.total) return [tdSay("No unread mail."), ...lost];
    return [...got.items.map((m) => tdLine({ title: m.from[0]?.name || m.from[0]?.email || "?", sub: m.subject || "(no subject)", side: m.date ? tdAgo(m.date * 1000) : "", of: () => lkMail(m), run: () => mlGoTo(m) })),
      ...(got.total > got.items.length ? [tdSay(`${got.total} unread in all.`)] : []), ...lost];
  } },
  { id: "waiting", title: "Who's waiting for you", icon: "chats", open: () => openChats(), load: () => cwWaiting() },
  { id: "suggestions", title: "Suggestions", icon: "", wide: true, open: () => openSuggestions(), load: () => sgDay() },
  { id: "journal", title: "Journal", open: () => openJournal(), async load() {
    const got = await tdGet("/api/journal");
    if (!got?.folder) return null;
    const there = got.parts.some((p) => p.entries.some((e) => e.date === tdYmd(new Date()))); // that there's one, never what it says
    return [tdLine({ title: there ? "Go on with today's entry" : "Write today's entry", sub: there ? "You've written today." : "Nothing written yet today.", run: (e) => jrToday(e) })];
  } },
  { id: "hass", title: "Home", open: () => openHass(), async load() {
    const got = await tdGet("/api/hass/status");
    if (!got?.connected) { $("td-weather").textContent = ""; return null; }
    const { devices } = await tdGet("/api/hass/home");
    const sky = devices.find((d) => d.kind === "weather" && !haDead(d));
    $("td-weather").textContent = sky ? haSaid(sky).replace("Partlycloudy", "Partly cloudy").replace("Clear-night", "Clear").replace("-", ", ") : "";
    const on = (kind) => devices.filter((d) => d.kind === kind && d.state === "on");
    const lights = on("light").length;
    const open = devices.filter((d) => (d.kind === "lock" && d.state === "unlocked") || (d.kind === "cover" && d.state === "open" && ["door", "garage", "gate", "window"].includes(d.device_class))
      || (d.kind === "binary_sensor" && d.state === "on" && ["door", "garage_door", "window", "opening", "smoke", "gas", "moisture", "problem", "battery"].includes(d.device_class)));
    if (!devices.length) return null;
    return [...open.slice(0, 6).map((d) => tdLine({ title: d.name, side: haSaid(d), cls: "now", run: () => openHass() })),
      ...(lights ? [tdLine({ title: `${tdCount(lights, "light")} on`, run: () => openHass() })] : []), ...(open.length || lights ? [] : [tdSay("All quiet.")])];
  } },
  { id: "finished", title: "Finished today", icon: "tasks", open: () => openTasks(), load: () => tdDone("tasks") },
  { id: "luna", title: "Ticked off in your notes", open: () => openLuna(), load: () => tdDone("notes") },
  { id: "gallery", title: "Photos from today", open: () => openGallery(), load: () => tdDone("photos") },
  { id: "places", title: "Where you were", open: () => openPlaces(), load: () => tdDone("places") },
  { id: "heard", title: "Listened and watched", icon: "music", open: () => openMusic(), load: () => tdDone("heard") },
  { id: "videos", title: "Watched", open: () => openVideos(), load: () => tdDone("videos") },
  { id: "company", title: "Who you were with", icon: "contacts", open: () => openContacts(), load: () => tdDone("people") },
  { id: "phone", title: "Calls", open: () => openPhone("recents"), load: () => tdDone("calls") },
  { id: "chats", title: "Messages", open: () => openChats(), load: () => tdDone("chats") },
  { id: "iptv", title: "Live TV", open: () => openIptv(), load: () => tdDone("tv") },
  { id: "documents", title: "Documents", open: () => openDocuments(), load: () => tdDone("documents") },
  { id: "torrents", title: "Torrents", open: () => openTorrents(), load: () => tdDone("torrents") },
  { id: "sync", title: "Sync", open: () => openSync(), load: () => tdDone("synced") },
  { id: "at-home", title: "What your home did", icon: "hass", open: () => openHass(), load: () => tdDone("home") },
  { id: "calculator", title: "Calculator", open: () => openCalculator(), load: () => tdDone("calculator") },
  { id: "voice-memos", title: "Voice Memos", open: () => openVoiceMemos(), load: () => tdDone("memos") },
  { id: "news", title: "News", open: () => openNews(), async load() {
    const is = await tdGet("/api/news/status");
    if (!is?.connected || is.empty) return null;
    const got = await tdGet("/api/news/entries?view=unread");
    if (!got) return null;
    if (!got.entries.length) return [tdSay("You've read it all.")];
    return [...got.entries.slice(0, 6).map((e) => tdLine({ title: e.title || "Untitled", sub: e.from, side: e.date ? tdAgo(new Date(e.date)) : "", run: () => nwGoTo(e) })), ...(got.total > 6 ? [tdSay(`${got.total} unread in all.`)] : [])];
  } },
  { id: "time", title: "Your time", open: () => openTime({ span: "day" }), async load() {
    const day = tdYmd(new Date()), got = await tdGet(`/api/time?${new URLSearchParams({ from: day, to: day })}`), all = got ? ytSum(got.rows) : 0;
    if (!got?.on || all < 300) return null;
    return [tdSay(`${ytLong(all)} in adlerOS today.`), ...ytLines(ytApps(got.rows).map(([app, [s]]) => [app, s]), 5, { span: "day" })];
  } },
  { id: "memories", title: "On this day", icon: "gallery", wide: true, open: () => openYears(), async load() {
    const list = ((await tdGet("/api/gallery/memories")) || []).filter((m) => m.assets?.length);
    if (!list.length) return null;
    const year = new Date().getFullYear();
    return [el("div", { class: "td-tiles photos" }, ...list.flatMap((m, i) => m.assets.slice(0, 6).map((a) => tdTile({ art: () => el("img", { src: gaThumb(a.id, "preview"), alt: "", loading: "lazy", draggable: "false" }),
      title: m.data?.year ? `${tdCount(year - m.data.year, "year")} ago` : "A memory", run: async () => { await openGallery(); gallery.memories = list; gaOpen(gaMemorySource(i), a.id); } }))).slice(0, 18))];
  } },
  { id: "go-on", title: "Go on with", icon: "", wide: true, async load() {
    const [videos, podcasts, books] = await Promise.all([tdVideos, tdPodcasts, tdBooks].map((f) => f().catch(() => [])));
    const tiles = [...videos, ...podcasts, ...books];
    return tiles.length ? [el("div", { class: "td-tiles" }, ...tiles.map(tdTile))] : null;
  } },
];

function tdAgo(at) {
  const d = new Date(at), minutes = Math.round((Date.now() - d) / 60000);
  if (minutes < 60) return minutes < 1 ? "Now" : `${minutes} min`;
  return tdYmd(d) === tdYmd(new Date()) ? tdTime(d) : d.toLocaleDateString([], { day: "numeric", month: "short" });
}

// A task, with its circle: ticked here, it's done in Tasks.
function tdTask(t) {
  const due = new Date(t.due), late = tdYmd(due) < tdYmd(new Date()), hour = !(due.getHours() === 23 && due.getMinutes() === 59) && (due.getHours() || due.getMinutes());
  const check = el("button", { type: "button", class: "tk-check", role: "checkbox", "aria-checked": "false", "aria-label": `Done: ${t.title}` });
  const row = el("div", { class: "td-task" }, check, tdLine({ title: t.title, side: late ? due.toLocaleDateString([], { day: "numeric", month: "short" }) : hour ? tdTime(due) : "Today", cls: late ? "late" : "", of: lkTask(t), run: () => tkGoTo(t) }));
  check.addEventListener("click", async () => {
    const done = !check.classList.contains("on");
    const show = (on) => { check.classList.toggle("on", on); check.setAttribute("aria-checked", String(on)); row.classList.toggle("done", on); };
    show(done);
    const { status, body } = await api("/api/tasks/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "task-update", id: t.id, task: { done } }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { show(!done); toast(body?.error || "Tasks didn't answer. Try again."); }
  });
  return row;
}

async function tdVideos() {
  return (await tvVideoList()).filter((i) => i.pos || i.kicker === "Up Next").slice(0, 6).map((i) => ({ art: () => vdArt(i, { wide: true }), title: i.type === "episode" ? i.series || i.name : i.name, sub: vdSub(i),
    progress: i.runtime && i.pos ? i.pos / i.runtime : 0, run: async () => { vdBuild(); openWindow("videos"); vdPlay(i); vdLoad(); } }));
}
async function tdPodcasts() {
  await bigPodsReady();
  return pcContinueList().slice(0, 6).map((x) => {
    const item = pc.byId.get(x.id), d = x.p.d || item.duration || 0;
    return { art: () => pcArt(item, 300), title: x.ep ? pcEpisodeTitle(x.id, x.ep) || item.title : item.title, sub: x.ep ? item.title : item.author || "", progress: d ? x.p.t / d : 0,
      run: async () => { await openPodcasts(); pcPlay(x.id, x.ep); } };
  });
}
async function tdBooks() {
  bkBuild();
  if (!bk.loaded) await bkLoad();
  return bk.books.filter((b) => b.at && b.pct < 0.995).sort((a, b) => b.at - a.at).slice(0, 6).map((b) => ({ art: () => bkCover(b), title: b.title, sub: b.author || "", progress: b.pct, run: async () => { await openBooks(); bkOpenBook(b.id); } }));
}

// ------------------------------------------------------------- the page

function tdHead() {
  const now = new Date(), h = now.getHours(), first = (state.name || "").trim().split(/\s+/)[0];
  $("td-date").textContent = now.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" });
  $("td-hello").textContent = `${h < 5 ? "Good night" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening"}${first ? `, ${first}` : ""}`;
}

function tdLoad() {
  const ask = ++td.ask;
  td.at = Date.now();
  tdHead();
  const day = tdYmd(new Date());
  if (td.day !== day) { td.day = day; $("td-parts").replaceChildren(); } // a new day: nothing of yesterday's stays
  return Promise.all(TD_PARTS.map(async (part) => {
    let nodes;
    try { nodes = await part.load(); } catch { nodes = [tdSay(`${part.title} didn't answer.`)]; }
    if (ask !== td.ask) return;
    tdShow(part, nodes);
  })).then(() => {
    if (ask !== td.ask) return;
    const none = !$("td-parts").querySelector(".td-part");
    $("td-parts").querySelector(".td-empty")?.remove();
    if (none) $("td-parts").append(el("p", { class: "td-empty" }, "Nothing to show yet. Calendar, Tasks, Mail, Contacts, Journal and the rest show up here once you use them."));
  });
}

// A part in its place, whatever order they come in.
function tdShow(part, nodes) {
  const box = $("td-parts"), old = box.querySelector(`[data-part="${part.id}"]`);
  if (!nodes) return old?.remove();
  const icon = part.icon ?? part.id;
  const name = el("button", { type: "button", class: "td-name", ...(part.open ? {} : { disabled: "" }) }, icon ? el("img", { src: `/api/dock-icon/${icon}`, alt: "" }) : "", part.title);
  if (part.open) name.addEventListener("click", part.open);
  const card = el("section", { class: `td-part${part.wide ? " wide" : ""}`, "data-part": part.id, "aria-label": part.title }, el("h2", {}, name), ...nodes);
  if (old) return old.replaceWith(card);
  const after = TD_PARTS.slice(TD_PARTS.indexOf(part) + 1).map((p) => box.querySelector(`[data-part="${p.id}"]`)).find(Boolean);
  box.insertBefore(card, after || null);
}
