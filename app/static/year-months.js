// Your Year to remember it by: its highlights, the chapters (what you've
// linked things to), and each month with its song, photos, what was on, what
// you finished and what you wrote. All from the parts year.js has asked for.
// Uses el, yr… (year.js, year-music.js), ytLong, ytName, openTime, gaThumb, gaOpen, openGallery,
// calGoTo, openJournalAt, lp… (links-page.js), lkGet, lkZone, lkOpen.
"use strict";

const YR_LATE = [23, 0, 1, 2, 3, 4];
const yrNumbers = (of) => Array.from({ length: 12 }, (_, i) => Number(of(i + 1)) || 0);
const yrEra = (part, m) => yr.got[part]?.eras?.[m];
// The one that stands out: [month, value], of at least three with something.
function yrMost(values) {
  if (values.filter(Boolean).length < 3) return null;
  const high = Math.max(...values);
  return values.filter((v) => v === high).length === 1 ? [values.indexOf(high) + 1, high] : null;
}
// What each month has. done: tasks, and what you ticked off in your notes.
const yrDone = () => yrNumbers((m) => (yrEra("tasks", m)?.total || 0) + (yrEra("notes", m)?.total || 0));
const yrOn = () => yrNumbers((m) => yrEra("events", m)?.total);

// What a month was the most of: {month: [a line, …]}.
function yrMarks() {
  const marks = {}, add = (found, say) => { if (found) (marks[found[0]] ??= []).push(say(found[1])); };
  const done = yrDone(), on = yrOn(), top = (v) => Math.max(...v, 1), busy = done.map((n, i) => (n ? n / top(done) + on[i] / top(on) / 2 : 0)), productive = yrMost(busy);
  if (productive) add(productive, () => `Your most productive month: ${yrMany(done[productive[0] - 1], "thing")} finished${on[productive[0] - 1] ? `, ${yrMany(on[productive[0] - 1], "event")}` : ""}`);
  const full = yrMost(on);
  if (full && full[0] !== productive?.[0]) add(full, (n) => `Your fullest calendar: ${yrMany(n, "event")}`);
  add(yrMost(yrNumbers((m) => yrEra("music", m)?.seconds)), (s) => `The most music: ${ytLong(s)}`);
  add(yrMost(yrNumbers((m) => yrEra("photos", m)?.total)), (n) => `The most photos: ${yrNumber(n)}`);
  add(yrMost(yrNumbers((m) => yr.got.journal?.monthWords?.[m - 1])), (n) => `You wrote the most: ${yrMany(n, "word")}`);
  add(yrMost(yrNumbers((m) => yrEra("places", m)?.places)), (n) => `The most places: ${n}`);
  add(yrMost(yrNumbers((m) => yrEra("calculator", m)?.total)), (n) => `The most sums: ${yrMany(n, "calculation")}`);
  add(yrMost(yrNumbers((m) => yrEra("code", m)?.total)), (n) => `The most commits: ${yrNumber(n)}`);
  add(yrMost(yrNumbers((m) => yrEra("tv", m)?.seconds)), (s) => `The most Live TV: ${ytLong(s)}`);
  // The quietest one, among those that are over.
  const now = new Date(), over = yr.year < now.getFullYear() ? 12 : now.getMonth(), all = done.map((n, i) => n + on[i]).slice(0, over).filter(Boolean);
  if (all.length > 3) { const low = Math.min(...all), at = done.map((n, i) => n + on[i]).indexOf(low) + 1; if (all.filter((n) => n === low).length === 1) add([at, low], () => "Your quietest month"); }
  return marks;
}

// -------------------------------------------------------- its highlights

// Each only when it's true and says something: { title, sub, run }.
function yrHighlights() {
  const { music: m, photos: p, events: e, journal: j, mail, places: w, tasks: t, notes: n } = yr.got, out = [], name = (i) => yrMonth(i - 1);
  const add = (title, sub, run) => out.push({ title, sub, run }), to = (month) => () => yrTo(month);
  for (const [month, lines] of Object.entries(yrMarks())) for (const line of lines) { const [what, how] = line.split(": "); add(name(month), how ? `${what}: ${how}` : what, to(month)); }
  if (p) add(yrDate(p.busiest[0]), `The day with the most photos, ${yrNumber(p.busiest[1])}`, to(Number(p.busiest[0].slice(5, 7))));
  if (e && e.busiest[1] > 3) add(yrDate(e.busiest[0]), `Your fullest day, with ${e.busiest[1]} events`, () => calGoTo({ id: "", start: e.busiest[0] }));
  const best = [t, n].filter(Boolean).sort((a, b) => b.busiest[1] - a.busiest[1])[0];
  if (best?.busiest[1] > 4) add(yrDate(best.busiest[0]), `You finished ${best.busiest[1]} things that day`, to(Number(best.busiest[0].slice(5, 7))));
  if (m) {
    if (m.again) add(`“${m.again.title}”`, `On ${yrDate(m.again.day)} you played it ${m.again.times} times`, to(Number(m.again.day.slice(5, 7))));
    const eras = Object.entries(m.eras).filter(([, x]) => x.seconds > 7200), own = eras.sort((a, b) => b[1].artistSeconds / b[1].seconds - a[1].artistSeconds / a[1].seconds)[0];
    if (own && own[1].artistSeconds / own[1].seconds > 0.25) add(`${name(own[0])} was ${own[1].artist}`, `${yrShare(own[1].artistSeconds, own[1].seconds)} of what you heard that month`, to(own[0]));
    const late = YR_LATE.reduce((s, h) => s + m.hours[h], 0) / (m.seconds || 1);
    if (late > 0.2) add("A night listener", `${yrShare(late, 1)} of your music was after 23:00`);
    const told = Object.entries(m.eras).filter(([, x]) => x.genre), [a, b] = [told[0], told.at(-1)];
    if (told.length > 3 && a[1].genre !== b[1].genre) add(`From ${a[1].genre} to ${b[1].genre}`, `How your music moved from ${name(a[0])} to ${name(b[0])}`);
    if (m.streak > 6) add(`${m.streak} days in a row`, "Your longest run with music");
  }
  if (j) {
    if (j.streak > 2) add(`${j.streak} days in a row`, "Your longest run in the journal");
    const high = Math.max(...j.week);
    if (j.days > 9 && high / j.days > 0.2) add(`${new Date(2026, 0, 5 + j.week.indexOf(high)).toLocaleDateString([], { weekday: "long" })}s`, `When you wrote the most, ${high} of ${j.days} days`);
  }
  for (const { title, sub, run } of [...yrCountedHighlights(), ...yrMadeHighlights()]) add(title, sub, run);
  if (e?.often?.length) add(e.often[0][0], `In your calendar ${yrMany(e.often[0][1], "time")}`);
  if (w?.top.length && w.places > 1) add(w.top[0][0], `Where you spent the most time, ${ytLong(w.top[0][1] * 60)}`);
  if (mail?.to.length) add(mail.to[0][0], `You wrote to them the most, ${yrMany(mail.to[0][1], "email")}`);
  return out;
}
const yrRow = ({ title, sub, side = "", mark = "", run }) => {
  const row = el(run ? "button" : "div", { class: "yr-row", ...(run ? { type: "button" } : {}) }, mark, el("span", {}, el("b", { dir: "auto" }, title), sub ? el("small", { dir: "auto" }, sub) : ""), side ? el("em", {}, side) : "");
  if (run) row.addEventListener("click", run);
  return row;
};
function yrHighlightCards() {
  const all = yrHighlights(), cards = [];
  if (all.length < 2) return [];
  // Spread out: not three about the same month one after another.
  const size = 5, many = Math.min(3, Math.ceil(all.length / size));
  for (let c = 0; c < many; c++) { const own = all.filter((_, i) => i % many === c).slice(0, size + 1); cards.push(() => [yrSay(c ? "And" : "What stood out"), yrBig(["Highlights", "More of them", "And the last ones"][c]), el("div", { class: "yr-rows" }, ...own.map(yrRow))]); }
  return cards;
}

// ---------------------------------------------------------- its chapters

// What you've linked things to (Links' subjects: a course, a job, an
// application), with what of it was in this year.
async function yrChapters() {
  lpTake((await lkGet("/api/links/all")).links);
  const hubs = lpHubs().slice(0, 12);
  if (!hubs.length) return null;
  const now = new Date(), last = yr.year === now.getFullYear() ? tdYmd(now) : `${yr.year}-12-31`, by = new Map();
  for (const [from, to] of [["01-01", "06-30"], ["07-01", "12-31"]]) {
    if (`${yr.year}-${from}` > last) continue;
    const { events } = await lkGet(`/api/calendar/events?${new URLSearchParams({ from: `${yr.year}-${from}`, to: `${yr.year}-${to}` < last ? `${yr.year}-${to}` : last, tz: lkZone() })}`);
    for (const e of events) { const k = lkEvent(e).key; if (!by.has(k)) by.set(k, []); by.get(k).push(e); }
  }
  const found = hubs.map((t) => {
    const things = lpAbout(t), days = things.filter((o) => o.kind === "event").flatMap((o) => (by.get(o.key) || []).map((e) => ({ o, e, day: e.start.slice(0, 10) }))).sort((a, b) => a.day.localeCompare(b.day));
    const count = (kind) => things.filter((o) => o.kind === kind).length;
    return { t, days, photos: things.filter((o) => o.kind === "photo").slice(0, 4), count: [["photo", "photo"], ["note", "note"], ["document", "paper"], ["mail", "email"], ["person", "person", "people"]].map(([k, ...say]) => count(k) && yrMany(count(k), ...say)).filter(Boolean) };
  }).filter((c) => c.days.length > 1).sort((a, b) => b.days.length + b.photos.length * 3 - a.days.length - a.photos.length * 3);
  return found.length ? found.slice(0, 4) : null;
}
const yrChapterCard = (c) => () => {
  const once = [...new Map(c.days.map((d) => [d.e.title, d])).values()], first = c.days[0].day, last = c.days.at(-1).day;
  return [yrSay("A chapter"), yrBig(c.t.title), yrSay(`${first === last ? yrDate(first) : `From ${yrDate(first)} to ${yrDate(last)}`}: ${[yrMany(c.days.length, "event"), ...c.count].join(", ")}.`),
    c.photos.length ? el("div", { class: "yr-photos" }, ...c.photos.map((o) => { const b = el("button", { type: "button", "aria-label": o.title || "Photo" }, el("img", { src: gaThumb(o.key), alt: "", loading: "lazy" })); b.addEventListener("click", () => lkOpen(o)); return b; })) : null,
    el("div", { class: "yr-rows" }, ...once.slice(0, 5).map((d) => yrRow({ title: d.e.title || "(No title)", sub: yrDate(d.day), run: () => calGoTo(d.e) }))),
    yrButton("Everything linked to it", () => { lp.view = "subjects"; lp.subject = lpKey(c.t); openLinks(); })];
};

// ----------------------------------------------------------- the journal

const YR_WHY = { first: "The first thing you wrote", longest: "One of your longest" };
function yrEntry(e, why = "") {
  const b = el("button", { type: "button", class: "yr-entry" }, el("small", {}, [why, yrDate(e.date), e.part].filter(Boolean).join(" · ")), el("p", { dir: "auto" }, e.text));
  b.addEventListener("click", () => openJournalAt(e.path));
  return b;
}
const yrJournalCards = (j) => (j ? [
  () => [yrSay("You wrote in your journal on"), yrBig(yrMany(j.days, "day")), yrMonths(j.months, (v) => yrMany(v, "day")), yrSay(`${yrMany(j.words, "word")} in ${yrMany(j.entries, "entry", "entries")}, and ${yrMany(j.streak, "day")} in a row at best.`),
    yrTop(j.parts.slice(0, 4).map((p) => [p.name, `${yrMany(p.entries, "entry", "entries")}, ${yrMany(p.words, "word")}`])), j.tags.length ? yrSay(`Mostly about ${j.tags.slice(0, 5).map(([t]) => t).join(", ")}.`) : null,
    ...j.says.map(([k, v]) => yrSay(`${k[0].toUpperCase()}${k.slice(1)}: ${v.map(([x, n]) => `${x} (${n})`).join(", ")}.`))],
  ...j.memories.map((e, i) => () => [yrSay(i ? "And this one" : "Do you remember this?"), yrEntry(e, YR_WHY[e.why] || `You wrote about ${e.why}`), yrSay(`${yrMany(e.words, "word")}. Click it to read on.`)]),
] : []);

// ------------------------------------------------------- month by month

const YR_ERAS = ["music", "photos", "events", "tasks", "notes", "journal", "places", "videos", "books", "code", "recipes", "mood", "torrents", "people", "calls"];
const yrWith = () => Array.from({ length: 12 }, (_, i) => i + 1).filter((m) => YR_ERAS.some((p) => yrEra(p, m)));
function yrTo(month) { const at = yr.months[month]; if (at) { yr.at = at; yrDraw(); } }

function yrMonthsCard() {
  const marks = yrMarks();
  return [yrSay("Month by month"), yrBig("Your eras"), el("div", { class: "yr-eras" }, ...yrWith().map((m) => {
    const photo = yrEra("photos", m)?.items[0], song = yrEra("music", m);
    const b = el("button", { type: "button", "aria-label": yrMonth(m - 1) }, photo ? el("img", { src: gaThumb(photo.id), alt: "", loading: "lazy" }) : song ? yrCover(song.item, "") : "", el("span", {}, el("b", {}, yrMonth(m - 1)), el("small", { dir: "auto" }, song?.artist || marks[m]?.[0].split(":")[0] || "")));
    b.addEventListener("click", () => yrTo(m));
    return b;
  }))];
}
const yrMonthCard = (m) => () => {
  const song = yrEra("music", m), photos = yrEra("photos", m), on = yrEra("events", m), places = yrEra("places", m), used = yrEra("time", m), entry = yrEra("journal", m), marks = yrMarks()[m] || [];
  const did = [...(yrEra("tasks", m)?.some || []), ...(yrEra("notes", m)?.some || [])].slice(-3), count = yrDone()[m - 1], saw = [...(yrEra("videos", m)?.some || []), ...(yrEra("books", m)?.some || [])];
  return [yrSay(marks.length ? `${marks.join(". ")}.` : String(yr.year)), yrBig(yrMonth(m - 1)),
    photos ? el("div", { class: "yr-photos" }, ...photos.items.map((a) => yrPhoto(a, photos.items))) : null,
    song ? el("div", { class: "yr-sound" }, yrSong({ title: song.title, by: song.by, item: song.item }), el("p", {}, [song.artist && song.artist !== song.by ? `Mostly ${song.artist}` : "", song.genre, ytLong(song.seconds)].filter(Boolean).join(" · ")), yrButton("Play the month", () => yrPlay(song.songs, `${yrMonth(m - 1)} ${yr.year}`))) : null,
    entry ? yrEntry(entry, "You wrote") : null,
    el("div", { class: "yr-rows" }, ...(on?.once || []).map(([title, day]) => yrRow({ title: title || "(No title)", sub: yrDate(day), run: () => calGoTo({ id: "", start: day }) })), ...(on?.often?.length ? [yrRow({ title: on.often[0][0], sub: yrMany(on.often[0][1], "time") })] : []),
      ...(count ? [yrRow({ title: `You finished ${yrMany(count, "thing")}`, sub: did.join(", ") })] : []), ...(places?.top.length || photos?.town ? [yrRow({ title: places?.top.join(", ") || photos.town, sub: "Where you were" })] : []), ...(saw.length ? [yrRow({ title: saw.join(", "), sub: "Watched and read" })] : []), ...yrMadeRows(m), ...yrCountedRows(m),
      ...(used?.app.length && used.seconds >= 3600 ? [yrRow({ title: ytName(used.app[0][0]), sub: "The app you used most", side: ytLong(used.app[0][1]), run: () => openTime({ span: "month", at: `${yr.year}-${String(m).padStart(2, "0")}-01` }) })] : [])),
    yrButton("All the months", () => yrTo(0))];
};

// ----------------------------------------------------- what notes track

const yrBaseCard = (b) => () => [yrSay(b.dated ? `In ${b.name} this year` : `Your notes keep track of ${b.name}`), yrBig(yrMany(b.count, "note")), b.facts.length ? yrTop(b.facts.map((f) => [f.label, f.say])) : null,
  b.best ? yrSay(`Highest ${b.best.label.toLowerCase()}, ${b.best.value}`) : yrSay(b.last[0].day ? "The last ones" : "Among them"), el("div", { class: "yr-rows" }, ...(b.best ? b.best.notes : b.last).slice(0, 4).map((n) => yrRow({ title: n.title, sub: n.day ? yrDate(n.day) : "", run: () => openLuna(`${b.vault}/${n.path}`) }))),
  b.dated ? null : yrSay("As they are now: these notes have no dates.")];
