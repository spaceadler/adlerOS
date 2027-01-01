// Your Year: a year from January to December, as Your Month is for a month.
// Twelve small months to click, what repeats, then month by month what stands
// out: what's on (not what repeats), what's due, birthdays, and for the months
// that have been, what they sounded like and where you were. Under it, the
// year so far in numbers. Wrapped (year.js) is its button.
// Uses $, el, svg, api, tdTab, tdLine, tdYmd, tdSame, calGoTo, tkGoTo, lkZone,
// lbPlus, moMany, moStart, moDay, moOften, openMonth, openTime, openWrapped,
// openMusic, openGallery, openPlaces, openTasks, openJournal, openVideos,
// openPodcasts, openBooks, openTrips, the other apps' open…, cuSays, bytes, yrDid,
// yrShort, yrIsos, yrTimes, ytLong, ytName, LB_ICONS, CAL_FIRST.
"use strict";

const YV_FEW = 5; // lines of a month, before the rest is a button
const YV_OFTEN = 6; // times in a year: what repeats, not what stands out
const YV_PARTS = ["time", "music", "photos", "places", "trips", "people", "calls", "mood", "tasks", "journal", "notes", "code", "videos", "heard", "books", "tv", "news", "mail", "documents", "recipes", "memos", "calculator", "home", "synced", "torrents"];
const yv = { year: 0, ask: 0 };

// No year after this one: nothing is in it yet but birthdays.
function openYear(year) {
  const now = new Date().getFullYear();
  yv.year = Math.min(Number(year) || now, now);
  tdTab("year");
  yvLoad();
}

const yvMonth = (m, how = "long") => new Date(yv.year, m, 1).toLocaleDateString([], { month: how });

async function yvLoad() {
  const ask = ++yv.ask, year = yv.year, now = new Date(), going = year === now.getFullYear(), today = tdYmd(now), zone = lkZone(), from = `${year}-01-01`, to = `${year}-12-31`, main = $("yv-main");
  const nav = (label, icon, n, off) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => openYear(year + n)); return b; };
  const wrapped = el("button", { type: "button", class: "chip-button yv-wrapped" }, "Wrapped"), say = el("p", {}, "Looking…"), body = el("div", {}), was = el("div", { class: "td-parts" });
  wrapped.addEventListener("click", () => openWrapped(year));
  main.scrollTop = 0;
  main.replaceChildren(el("header", { class: "td-head" }, el("div", {}, say, el("h1", {}, String(year))), wrapped, nav("The year before", LB_ICONS.left, -1), nav("The year after", LB_ICONS.right, 1, going)), body);
  const get = async (path) => { const { status, body: got } = await api(path).catch(() => ({ status: 0 })); return status === 200 ? got : null; };
  const [cal, todo] = await Promise.all([get(`/api/calendar/events?${new URLSearchParams({ from, to, tz: zone })}`), get(`/api/tasks/due?${new URLSearchParams({ until: `${year + 1}-01-01`, tz: zone })}`)]);
  if (ask !== yv.ask) return;
  const all = (cal?.events || []).filter((e) => tdYmd(moStart(e)) >= from).sort((a, b) => moStart(a) - moStart(b)), born = (e) => (e.href || "").includes("/adleros-birthdays/"), birthdays = all.filter(born), events = all.filter((e) => !born(e));
  const tasks = (todo?.tasks || []).filter((t) => { const d = tdYmd(new Date(t.due)); return d >= from && d <= to; }).sort((a, b) => new Date(a.due) - new Date(b.due));
  const groups = tdSame(events), often = groups.filter((g) => g.length >= YV_OFTEN), once = groups.filter((g) => g.length < YV_OFTEN).flat();
  say.textContent = [moMany(events.length, "event"), tasks.length && moMany(tasks.length, "thing due", "things due"), birthdays.length && moMany(birthdays.length, "birthday")].filter(Boolean).join(", ");
  const cards = Array.from({ length: 12 }, () => ({ now: el("div", {}), was: el("div", {}) }));
  body.replaceChildren(...(cal ? [] : [el("p", { class: "td-none" }, "Your calendar isn't connected, or didn't answer.")]), yvGrid(events, tasks, birthdays, today),
    ...(often.length ? [el("div", { class: "td-parts yv-often" }, moOften(often))] : []),
    el("h2", { class: "lb-next" }, "Month by month"), el("div", { class: "td-parts lb-week" }, ...cards.map((c, m) => yvCard(m, c, once, tasks, birthdays, today))),
    el("h2", { class: "lb-next" }, going ? "So far" : "What it was"), was);
  // What your apps have from it comes as each answers: a card, and lines in its months.
  let any = false;
  await Promise.all(YV_PARTS.map(async (part) => {
    const got = (await get(`/api/year?${new URLSearchParams({ part, year, tz: zone })}`))?.found;
    if (ask !== yv.ask || !got) return;
    any = true;
    const [title, open, ...lines] = YV_CARDS[part](got), name = el("button", { type: "button", class: "td-name" }, title);
    name.addEventListener("click", open);
    was.append(el("section", { class: "td-part" }, el("h2", {}, name), ...lines.map(([a, sub = "", side = ""]) => tdLine({ title: a, sub, side, run: open }))));
    for (const [m, era] of Object.entries(got.eras || {})) { const line = YV_ERAS[part]?.(era, Number(m) - 1); if (line) { cards[m - 1].was.append(line); cards[m - 1].card.hidden = false; } }
  }));
  if (ask === yv.ask && !any) was.append(el("p", { class: "td-none" }, "Your apps have nothing from this year yet."));
}

// Twelve small months: the busier a day, the stronger. A month opens in Your Month.
function yvGrid(events, tasks, birthdays, today) {
  const count = new Map(), add = (d, n = 1) => count.set(d, (count.get(d) || 0) + n);
  for (const e of events) {
    const end = e.allDay ? new Date(`${e.end || e.start}T00:00`) : new Date(e.end || e.start), last = tdYmd(new Date(Math.max(moStart(e), end - 1)));
    for (let d = moStart(e), n = 0; tdYmd(d) <= last && n < 366; d = lbPlus(d, 1), n++) add(tdYmd(d));
  }
  for (const t of tasks) add(tdYmd(new Date(t.due)));
  const most = Math.max(3, ...count.values()), birthday = new Set(birthdays.map((e) => tdYmd(moStart(e))));
  return el("div", { class: "yv-months" }, ...Array.from({ length: 12 }, (_, m) => {
    const first = new Date(yv.year, m, 1), days = new Date(yv.year, m + 1, 0).getDate(), here = events.filter((e) => moStart(e).getMonth() === m).length;
    const b = el("button", { type: "button", class: `td-part yv-month${today.startsWith(`${yv.year}-${String(m + 1).padStart(2, "0")}`) ? " now" : ""}`, title: `${yvMonth(m)}: ${moMany(here, "event")}` }, el("b", {}, yvMonth(m)),
      el("span", { class: "yv-days", "aria-hidden": "true" }, ...Array.from({ length: (first.getDay() - CAL_FIRST + 7) % 7 }, () => el("i", { class: "none" })), ...Array.from({ length: days }, (_, i) => {
        const ymd = tdYmd(new Date(yv.year, m, i + 1)), n = count.get(ymd) || 0;
        return el("i", { class: [ymd === today ? "today" : "", birthday.has(ymd) ? "born" : ""].join(" ").trim(), ...(n ? { style: `--n: ${Math.round(25 + (n / most) * 75)}%` } : {}) });
      })));
    b.addEventListener("click", () => openMonth(first));
    return b;
  }));
}

// A month's card: what stands out in it, and later what it was.
function yvCard(m, slot, once, tasks, birthdays, today) {
  const on = (d) => d.getFullYear() === yv.year && d.getMonth() === m, key = `${yv.year}-${String(m + 1).padStart(2, "0")}`;
  const rows = [...once.filter((e) => on(moStart(e))).map((e) => ({ at: moStart(e), line: () => tdLine({ title: e.title || "(No title)", sub: e.location || "", side: moDay(moStart(e)), mark: el("i", { class: "td-bar", ...(e.color ? { style: `background: ${e.color}` } : {}) }), of: lkEvent(e), run: () => calGoTo(e) }) })),
    ...tasks.filter((t) => on(new Date(t.due))).map((t) => ({ at: new Date(t.due), line: () => tdLine({ title: t.title, sub: "Due", side: moDay(new Date(t.due)), cls: tdYmd(new Date(t.due)) < today ? "late" : "", mark: el("i", { class: "mo-dot due" }), of: lkTask(t), run: () => tkGoTo(t) }) })),
    ...birthdays.filter((e) => on(moStart(e))).map((e) => ({ at: moStart(e), line: () => tdLine({ title: e.title, side: moDay(moStart(e)), mark: el("i", { class: "mo-dot born" }), of: lkEvent(e), run: () => calGoTo(e) }) }))].sort((a, b) => a.at - b.at);
  const name = el("button", { type: "button", class: "td-name" }, `${yvMonth(m)}${today.startsWith(key) ? ", this month" : ""}`), more = el("button", { type: "button", class: "chip-button yv-more" }, `${rows.length - YV_FEW} more`);
  for (const b of [name, more]) b.addEventListener("click", () => openMonth(new Date(yv.year, m, 1)));
  slot.card = el("section", { class: `td-part${`${key}-31` < today ? " yv-past" : ""}`, ...(rows.length ? {} : { hidden: "" }) }, el("h2", {}, name), ...rows.slice(0, YV_FEW).map((r) => r.line()), rows.length > YV_FEW ? more : "", slot.was);
  return slot.card;
}

// A year from an app in a few lines: [its name, what opens it, [line, under it, at the end], …].
const yvDay = (day) => new Date(`${day}T00:00`).toLocaleDateString([], { day: "numeric", month: "long" });
const yvTop = (list, side) => (list || []).slice(0, 3).map(([name, n]) => [name, "", side(n)]);
const YV_CARDS = {
  time: (g) => ["Your Time", () => openTime({ span: "year", at: `${yv.year}-01-01` }), [ytLong(g.seconds), `In adlerOS, on ${moMany(g.days, "day")}`], ...g.apps.slice(0, 3).map(([app, s]) => [ytName(app), "", ytLong(s)])],
  music: (g) => ["Music", () => openMusic(), [ytLong(g.seconds), `${moMany(g.plays, "play")} of ${moMany(g.different, "song")}`], ...yvTop(g.artists, ytLong)],
  photos: (g) => ["Gallery", () => openGallery(), [moMany(g.total, "photo and video", "photos and videos")], ...yvTop(g.towns, (n) => String(n))],
  places: (g) => ["Places", () => openPlaces(), [moMany(g.places, "place"), g.countries.join(", ")], ...yvTop(g.top, (n) => ytLong(n * 60))],
  trips: (g) => ["Trips", () => openTrips(), [moMany(g.total, "trip"), `${moMany(g.days, "day")} away`], ...g.longest.slice(0, 3).map(([title, n]) => [title, "", moMany(n, "day")])],
  people: (g) => ["Who you were with", () => openContacts(), [moMany(g.total, "person", "people"), `On ${moMany(g.days, "day")}`], ...yvTop(g.people, (n) => moMany(n, "day"))],
  calls: (g) => ["Calls", () => openPhone("recents"), [moMany(g.total, "call"), g.them ? `${g.them} of them to you` : ""], ...yvTop(g.people, (n) => yrTimes(n))],
  mood: (g) => ["Mood", () => openMood(), [g.usual == null ? moMany(g.total, "entry", "entries") : `${g.main} ${feSays({ type: "range", max: g.of }, g.usual)}`, `On average, on ${moMany(g.days, "day")}`], ...(g.best ? [[yvMonth(g.best - 1), "The best month"]] : [])],
  tasks: (g) => ["Tasks", () => openTasks(), [`${moMany(g.total, "thing")} finished`, g.busiest ? `Most on ${new Date(`${g.busiest[0]}T00:00`).toLocaleDateString([], { day: "numeric", month: "long" })}` : ""]],
  journal: (g) => ["Journal", () => openJournal(), [`${moMany(g.words || 0, "word")}`, moMany((g.parts || []).reduce((n, p) => n + p.entries, 0), "entry", "entries")]],
  videos: (g) => ["Videos", () => openVideos(), [[g.films && moMany(g.films, "film"), g.episodes && moMany(g.episodes, "episode")].filter(Boolean).join(", ") || "Watched", ytLong(g.seconds)], ...yvTop(g.series, (n) => String(n))],
  heard: (g) => ["Podcasts and radio", () => openPodcasts(), [ytLong(Object.values(g.seconds).reduce((a, b) => a + b, 0)), "Podcasts, audiobooks, radio and videos"], ...yvTop([...(g.podcast || []), ...(g.book || []), ...(g.station || [])].sort((a, b) => b[1] - a[1]), ytLong)],
  books: (g) => ["Books", () => openBooks(), [`${moMany(g.total, "book")} finished`], ...g.books.slice(-3).map(([title, by]) => [title, by])],
  notes: (g) => ["Notes", () => openLuna(), [`${moMany(g.total, "thing")} ticked off`, `Most on ${yvDay(g.busiest[0])}`]],
  code: (g) => ["Code", () => openCode({ view: "lately" }), [moMany(g.total, "commit"), g.total ? `On ${moMany(g.days, "day")}, in ${moMany(g.repos, "repository", "repositories")}` : ""], ...yrDid(g.did).map((line) => [line]), ...g.top.slice(0, 3).map(([repo, n]) => [yrShort(repo), "", moMany(n, "commit")]), ...(g.languages.length ? [[g.languages.map(([l]) => l).join(", "), "Written in"]] : [])],
  tv: (g) => ["Live TV", () => openIptv(), [ytLong(g.seconds), `On ${moMany(g.different, "channel")}`], ...g.channels.slice(0, 3).map((c) => [c.title, "", ytLong(c.seconds)])],
  news: (g) => ["News", () => openNews(), [`${moMany(g.total, "article")} read`], ...yvTop(g.feeds, (n) => String(n))],
  mail: (g) => ["Mail", () => openMail(), [`${moMany(g.sent, "email")} written`, `${g.got.toLocaleString()} came in`], ...yvTop(g.to, (n) => String(n))],
  documents: (g) => ["Documents", () => openDocuments(), [`${moMany(g.total, "document")} kept`], ...yvTop(g.from, (n) => String(n))],
  recipes: (g) => ["Recipes", () => openRecipes(), [g.made ? `${moMany(g.made, "recipe")} cooked` : `${moMany(g.planned, "meal")} planned`, g.made && g.planned ? `${moMany(g.planned, "meal")} planned` : ""], ...(g.often.length ? yvTop(g.often, (n) => `${n} times`) : g.some.slice(-3).map(([name]) => [name]))],
  memos: (g) => ["Voice Memos", () => openVoiceMemos(), [moMany(g.total, "memo"), `The last one: ${g.last.name}`]],
  calculator: (g) => ["Calculator", () => openCalculator(), [moMany(g.total || g.older.length, "calculation")], ...g.top.slice(0, 2).map(([text, said, n]) => [cuSays(text, said), "", yrTimes(n)])],
  home: (g) => ["Home", () => openHass(), [`On, off and open ${yrTimes(g.times)}`, `Since ${yvDay(g.since)}`], ...g.top.slice(0, 3).map((d) => [d.name, "", yrTimes(d.times)])],
  synced: (g) => ["Sync", () => openSync(), [`${moMany(g.total, "file")} synced`, `Counted since ${yvDay(g.since)}`], ...yvTop(g.folders, (n) => n.toLocaleString())],
  torrents: (g) => ["Torrents", () => openTorrents(), [yrIsos(g.total), `${bytes(g.size)}${g.up ? `, and ${bytes(g.up)} shared` : ""}`]],
};
// A line in a month's card, from what an app has of that month.
const YV_ERAS = {
  code: (g) => tdLine({ title: moMany(g.total, "commit"), sub: `Mostly in ${yrShort(g.repo)}`, mark: el("i", { class: "yv-mark" }, "⌥"), run: () => openCode({ repo: g.repo }) }),
  recipes: (g) => tdLine({ title: g.some.join(", "), sub: "Cooked or planned", mark: el("i", { class: "yv-mark" }, "♨"), run: () => openRecipes() }),
  music: (g) => tdLine({ title: g.title, sub: `${g.by} · the song of the month`, side: ytLong(g.seconds), mark: el("i", { class: "yv-mark" }, "♪"), run: () => openMusic() }),
  places: (g) => (g.top.length ? tdLine({ title: g.top.join(", "), sub: "Where you were", mark: el("i", { class: "yv-mark" }, "⌖"), run: () => openPlaces() }) : null),
};
