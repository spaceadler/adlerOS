// Wrapped: a year from your apps, a card at a time (features/year.py):
// its highlights, music (year-music.js), photos, places, people, what you
// finished and wrote, the chapters, and each month (year-months.js), and what
// your notes keep track of (notes-numbers.js), and what Calculator, Voice
// Memos, Live TV and Home counted (year-counted.js), and Code, Torrents,
// Sync, Recipes, Mood and Trips (year-made.js). Each app is asked by itself, and one with nothing has
// no card. The last card sums it up and can be saved as a picture, which is
// drawn here. In November a notification offers it; it opens at any time.
// Uses $, el, svg, api, toast, openWindow, closeWindow, registerWindow,
// registerNav, lkZone, ytLong, ytName, ytIcon, gaOpen, gaThumb, openGallery,
// openTime, nnLook, and year-music.js, year-months.js and year-counted.js for
// their cards.
"use strict";

const YR_ICONS = { close: ["M18 6 6 18", "M6 6l12 12"], left: ["m15 6-6 6 6 6"], right: ["m9 6 6 6-6 6"], sound: ["M11 5 6 9H3v6h3l5 4z", "M15.5 8.5a5 5 0 0 1 0 7", "M18.5 5.5a9 9 0 0 1 0 13"], quiet: ["M11 5 6 9H3v6h3l5 4z", "m16 9 5 6", "m21 9-5 6"] };
const YR_PARTS = ["time", "music", "heard", "photos", "places", "events", "tasks", "journal", "notes", "videos", "books", "news", "mail", "documents", "tv", "memos", "calculator", "home", "code", "torrents", "synced", "recipes", "mood", "trips", "people", "calls"];
const YR_NAMES = { time: "Your Time", music: "Music", heard: "Podcasts and radio", photos: "Gallery", places: "Places", events: "Calendar", tasks: "Tasks", journal: "Journal", notes: "Notes", videos: "Videos", books: "Books", news: "News", mail: "Mail", documents: "Documents", tv: "Live TV", memos: "Voice Memos", calculator: "Calculator", home: "Home", code: "Code", torrents: "Torrents", synced: "Sync", recipes: "Recipes", mood: "Mood", trips: "Trips", people: "Contacts", calls: "Phone", tracked: "Bases", chapters: "Links" };
const YR_TONES = [["#3a1c71", "#a4336f"], ["#0b4f6c", "#1a7f72"], ["#7a2048", "#c0532b"], ["#1d2b64", "#5b3fa8"], ["#0f5132", "#2f7f4f"], ["#5b2a86", "#2d6cb5"], ["#803a1d", "#a8751a"], ["#123c69", "#7a2f6b"]];
const yr = { built: false, year: 0, cards: [], months: {}, at: 0, ask: 0, got: {} };

const yrNumber = (n) => Number(n).toLocaleString();
const yrMany = (n, one, many = `${one}s`) => `${yrNumber(n)} ${n === 1 ? one : many}`;
const yrDate = (ymd) => new Date(`${ymd}T00:00`).toLocaleDateString([], { day: "numeric", month: "long" });
const yrMonth = (i, how = "long") => new Date(2026, i, 1).toLocaleDateString([], { month: how });

function openWrapped(year) {
  if (!yr.built) {
    yr.built = true;
    const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Wrapped" }, svg(YR_ICONS.close));
    close.addEventListener("click", yrClose);
    document.body.insertBefore(el("section", { id: "year", class: "sheet music-app year-app", "aria-label": "Wrapped", hidden: "" },
      el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "yr-main", id: "yr-main", tabindex: "-1" })), $("modal"));
    registerWindow("year", { title: "Wrapped", close: yrClose, hide: yrClose, icon: "today", size: [560, 820] });
    registerNav("year", (dir) => yrGo(dir));
    $("year").addEventListener("keydown", (e) => {
      const dir = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
      if (!dir || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
      e.preventDefault();
      e.stopPropagation();
      yrGo(dir);
    });
  }
  // In January it's still the year before that you look back on.
  const now = new Date();
  yr.year = year || (now.getMonth() ? now.getFullYear() : now.getFullYear() - 1);
  openWindow("year");
  yrLoad();
}

async function yrLoad() {
  const ask = ++yr.ask, year = yr.year;
  yr.got = {};
  yrHear("");
  const waiting = el("p", { class: "yr-say", role: "status" }), left = new Set([...YR_PARTS, "tracked", "chapters"]), took = (part) => { left.delete(part); if (ask === yr.ask) waiting.textContent = `Still asking ${[...left].slice(0, 4).map((p) => YR_NAMES[p]).join(", ")}${left.size > 4 ? " and more" : ""}…`; };
  $("yr-main").replaceChildren(el("div", { class: "yr-card", style: yrTone(0) }, el("div", { class: "yr-in" }, el("p", {}, "Looking through"), el("h1", { class: "yr-big" }, String(year)), waiting)));
  const own = async (part, look) => { const found = await look().catch(() => null); if (ask === yr.ask) yr.got[part] = found; took(part); };
  await Promise.all([...YR_PARTS.map(async (part) => {
    const { status, body } = await api(`/api/year?${new URLSearchParams({ part, year, tz: lkZone() })}`).catch(() => ({ status: 0 }));
    if (ask === yr.ask) yr.got[part] = status === 200 ? body.found : status === 409 || status === 0 ? null : { failed: true };
    took(part);
  }), own("tracked", async () => (await nnLook(year)).flatMap((v) => v.bases)), own("chapters", async () => (await mtOn("events") ? yrChapters() : null))]);
  if (ask !== yr.ask) return;
  const failed = YR_PARTS.filter((p) => yr.got[p]?.failed), got = yr.got;
  for (const p of failed) got[p] = null;
  music.dir ||= got.music?.dir; // a month's song plays before Music has its library
  const cards = (part) => YR_CARDS.map(([of, draw]) => of === part && got[of] && draw(got[of]));
  yr.cards = [() => yrFirst(failed), ...yrHighlightCards(), ...yrMusicCards(got.music), ...["heard", "photos", "places"].flatMap(cards), ...yrTripCards(got.trips), ...yrPeopleCards(got.people), ...yrCallCards(got.calls), ...cards("events"), ...(got.chapters || []).map(yrChapterCard), ...yrJournalCards(got.journal), ...yrMoodCards(got.mood),
    ...["tasks", "notes"].flatMap(cards), ...yrCodeCards(got.code), ...yrMemoCards(got.memos), ...(got.tracked || []).slice(0, 5).map(yrBaseCard), ...["books", "videos"].flatMap(cards), ...yrTvCards(got.tv), ...["news", "mail", "documents"].flatMap(cards), ...yrRecipeCards(got.recipes), ...yrHomeCards(got.home), ...yrSyncCards(got.synced), ...yrTorrentCards(got.torrents), ...cards("time"), ...yrCalculatorCards(got.calculator)].filter(Boolean);
  // The months come last, and a highlight can take you to one.
  yr.months = {};
  const months = yrWith();
  if (months.length > 1) { yr.months[0] = yr.cards.push(yrMonthsCard) - 1; for (const m of months) yr.months[m] = yr.cards.push(yrMonthCard(m)) - 1; }
  if (yr.cards.length > 1) yr.cards.push(yrLast);
  yr.at = 0;
  yrDraw();
}

const yrTone = (i) => `--yr-a: ${YR_TONES[i % YR_TONES.length][0]}; --yr-b: ${YR_TONES[i % YR_TONES.length][1]}`;
function yrGo(dir) {
  const to = yr.at + dir;
  if (to < 0 || to >= yr.cards.length) return;
  yr.at = to;
  yrDraw();
}

function yrDraw() {
  const nav = (label, icon, off, dir) => { const b = el("button", { type: "button", class: "mu-icon yr-turn", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => yrGo(dir)); return b; };
  const next = nav("The next card", YR_ICONS.right, yr.at === yr.cards.length - 1, 1);
  const card = el("div", { class: "yr-card", style: yrTone(yr.at) },
    el("div", { class: "yr-steps", role: "img", "aria-label": `Card ${yr.at + 1} of ${yr.cards.length}` }, ...yr.cards.map((_, i) => el("i", { class: i <= yr.at ? "on" : "" }))),
    el("div", { class: "yr-in" }, ...yr.cards[yr.at]().filter(Boolean)), el("div", { class: "yr-nav" }, nav("The card before", YR_ICONS.left, !yr.at, -1), yrSound(), next));
  // A tap beside the buttons turns the card too: the left third goes back.
  card.addEventListener("click", (e) => {
    if (e.target.closest("button, a") || String(getSelection())) return;
    const box = card.getBoundingClientRect();
    yrGo(e.clientX - box.left < box.width / 3 ? -1 : 1);
  });
  $("yr-main").replaceChildren(card);
  (next.disabled ? $("yr-main") : next).focus({ preventScroll: true });
  yrHear(yrTune());
}

// ------------------------------------------------------------ its cards

const yrButton = (label, run) => { const b = el("button", { type: "button", class: "yr-button" }, label); b.addEventListener("click", run); return b; };
const yrSay = (text) => el("p", { class: "yr-say", dir: "auto" }, text);
const yrBig = (text) => el("h1", { class: "yr-big", dir: "auto" }, text);
const yrTop = (rows) => el("ol", { class: "yr-top" }, ...rows.map(([name, side, mark]) => el("li", {}, mark || "", el("b", { dir: "auto" }, name), el("span", {}, side))));

// Twelve columns in one colour; the highest one says how many it is.
function yrMonths(values, word) {
  const most = Math.max(...values, 1), high = values.indexOf(most);
  return el("div", { class: "yr-months" }, ...values.map((v, i) => el("div", { class: "yr-month", title: `${yrMonth(i)}: ${word(v)}`, role: "img", "aria-label": `${yrMonth(i)}: ${word(v)}` },
    el("em", {}, i === high && v ? yrNumber(v) : ""), el("i", { style: `height: ${v ? Math.max(3, (v / most) * 100) : 0}px` }), el("span", {}, yrMonth(i, "narrow")))));
}

function yrFirst(failed) {
  const now = new Date(), going = yr.year === now.getFullYear(), other = (y) => yrButton(String(y), () => openWrapped(y));
  return [yrSay(going ? "So far" : "Looking back"), yrBig(`Your ${yr.year}`),
    yrSay(yr.cards.length > 1 ? "What your apps have from it. It's put together on your own machine and goes nowhere." : "Your apps have nothing from this year."),
    failed.length ? yrSay(`Didn't answer: ${failed.map((p) => YR_NAMES[p]).join(", ")}.`) : null,
    el("div", { class: "yr-years" }, other(yr.year - 1), ...(yr.year < now.getFullYear() ? [other(yr.year + 1)] : []))];
}

// When most of it was, in words: the hours of the day in four parts.
function yrHours(hours) {
  const sum = (from, to) => hours.reduce((n, s, h) => n + ((from < to ? h >= from && h < to : h >= from || h < to) ? s : 0), 0);
  return [["mornings", sum(5, 12)], ["afternoons", sum(12, 17)], ["evenings", sum(17, 22)], ["nights", sum(22, 5)]].sort((a, b) => b[1] - a[1])[0][0];
}

function yrPhoto(a, items) {
  const b = el("button", { type: "button", "aria-label": `Photo from ${yrDate(String(a.localDateTime || a.fileCreatedAt).slice(0, 10))}` }, el("img", { src: gaThumb(a.id), alt: "", loading: "lazy" }));
  b.addEventListener("click", async () => { await openGallery(); gaOpen({ list: items }, a.id); });
  return b;
}

const YR_CARDS = [
  ["time", (t) => () => [yrSay("You spent"), yrBig(ytLong(t.seconds)), yrSay(`here, mostly in the ${yrHours(t.hours)}.${t.since > `${yr.year}-01-01` ? ` Counted since ${yrDate(t.since)}.` : ""}`),
    yrTop(t.apps.map(([app, s]) => [ytName(app), ytLong(s), ytIcon(app)])), t.months.filter(Boolean).length > 1 ? yrMonths(t.months, (v) => ytLong(v)) : null, yrSay(`${t.opened.length ? `You opened ${ytName(t.opened[0][0])} the most, ${yrMany(t.opened[0][1], "time")}. ` : ""}Your longest day was ${yrDate(t.busiest[0])}, with ${ytLong(t.busiest[1])}.`), yrButton("All of it in Your Time", () => openTime({ span: "year", at: `${yr.year}-01-01` }))]],
  ["heard", (h) => {
    const rows = [["podcast", "Podcast"], ["book", "Book"], ["video", "Film or series"]].filter(([k]) => h[k]?.length);
    return rows.length > 0 && (() => [yrSay("And besides songs"), yrBig(ytLong(rows.reduce((n, [k]) => n + (h.seconds[k] || 0), 0))), yrTop(rows.map(([k, name]) => [h[k][0][0], `${name}, ${ytLong(h[k][0][1])}`]))]);
  }],
  ["photos", (p) => () => [yrSay("You took"), yrBig(yrMany(p.total - p.videos, "photo")), p.videos ? yrSay(`and ${yrMany(p.videos, "video")}.`) : null,
    el("div", { class: "yr-photos" }, ...p.items.map((a) => yrPhoto(a, p.items))),
    yrMonths(p.months, (v) => yrMany(v, "photo or video", "photos and videos")), yrSay(`${yrDate(p.busiest[0])} was the day with the most, ${yrNumber(p.busiest[1])}.${p.towns.length > 1 ? ` Most were in ${p.towns.slice(0, 3).map(([t]) => t).join(", ")}.` : ""}`)]],
  ["places", (p) => () => [yrSay("You were in"), yrBig(p.towns ? yrMany(p.towns, "town") : yrMany(p.places, "place")), p.countries.length > 1 ? yrSay(`in ${yrMany(p.countries.length, "country", "countries")}: ${p.countries.join(", ")}.`) : null,
    p.top.length ? yrTop(p.top.map(([name, m]) => [name, ytLong(m * 60)])) : null]],
  ["events", (e) => () => [yrSay("Your calendar had"), yrBig(yrMany(e.total, "event")), yrMonths(e.months, (v) => yrMany(v, "event")), yrSay(`The fullest day was ${yrDate(e.busiest[0])}, with ${e.busiest[1]}.`),
    e.people.length ? yrSay("You met most with") : null, e.people.length ? yrTop(e.people.map(([name, n]) => [name, yrMany(n, "time")])) : null]],
  ["tasks", (t) => () => [yrSay("You finished"), yrBig(yrMany(t.total, "task")), yrMonths(t.months, (v) => yrMany(v, "task")), yrSay(`Your best day was ${yrDate(t.busiest[0])}, with ${t.busiest[1]}.`)]],
  ["notes", (n) => () => [yrSay("In your notes you ticked off"), yrBig(yrMany(n.total, "thing")), yrMonths(n.months, (v) => yrMany(v, "thing")), yrSay("The last of them"), el("div", { class: "yr-rows" }, ...(n.eras[Math.max(...Object.keys(n.eras))]?.some || []).map((t) => yrRow({ title: t })))]],
  ["books", (b) => () => [yrSay("You finished"), yrBig(yrMany(b.total, "book")), yrTop(b.books.map(([title, by, day]) => [by ? `${title}, ${by}` : title, yrDate(day)]))]],
  ["videos", (v) => () => [yrSay("You watched"), yrBig([v.films && yrMany(v.films, "film"), v.episodes && yrMany(v.episodes, "episode")].filter(Boolean).join(", ")), yrSay(`${ytLong(v.seconds)} in all.`), v.series.length ? yrTop(v.series.map(([n, x]) => [n, yrMany(x, "episode")])) : null, v.some.length ? yrSay(`Among the films: ${v.some.join(", ")}.`) : null]],
  ["news", (n) => () => [yrSay("You went through"), yrBig(yrMany(n.total, "article")), n.feeds.length ? yrTop(n.feeds.map(([f, x]) => [f, yrNumber(x)])) : null]],
  ["mail", (m) => () => [yrSay("You wrote"), yrBig(yrMany(m.sent, "email")), yrSay(`and ${yrNumber(m.got)} came in.`), m.to.length ? yrSay("Mostly to") : null, m.to.length ? yrTop(m.to.map(([who, n]) => [who, yrNumber(n)])) : null]],
  ["documents", (d) => () => [yrSay("You kept"), yrBig(yrMany(d.total, "document")), yrMonths(d.months, (v) => yrMany(v, "document")), d.from.length ? yrTop(d.from.map(([who, n]) => [who, yrNumber(n)])) : null]],
];

async function yrPlaylist(button, items) {
  button.disabled = true;
  const name = `Your ${yr.year}`;
  const { status, body } = await api("/api/music/playlists", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ save: { name, items } }) }).catch(() => ({ status: 0 }));
  if (status === 200) { button.textContent = "It's in Music"; return toast(`“${name}” is in Music's playlists.`); }
  if (status === 409) return toast(`There's a playlist called “${name}” already.`);
  button.disabled = false;
  toast(body?.error || "Couldn't make it.");
}

// ------------------------------------------------- the last card, a picture

function yrSums() {
  const { time: t, music: h, photos: p, places: w, events: e, tasks: k, journal: j, calculator: c, code: g, torrents: iso, recipes: r, trips: away } = yr.got;
  return [h && ["Most heard", h.artists[0][0]], h && ["Your song", h.songs[0].title], h && ["Music", ytLong(h.seconds)], h?.genres.length && ["Genre", h.genres[0][0]], p && ["Photos and videos", yrNumber(p.total)],
    w && (w.towns ? ["Towns", yrNumber(w.towns)] : ["Places", yrNumber(w.places)]), e && ["Events", yrNumber(e.total)], k && ["Tasks finished", yrNumber(k.total)], j && ["Days in the journal", yrNumber(j.days)], g?.total && ["Commits", yrNumber(g.total)], away && ["Trips", yrNumber(away.total)], r?.made && ["Recipes cooked", yrNumber(r.made)], iso && ["Linux ISO's", yrNumber(iso.total)], c?.total && ["Calculations", yrNumber(c.total)], t && ["Top app", ytName(t.apps[0][0])]].filter(Boolean);
}
function yrLast() {
  const sums = yrSums();
  return [yrSay("That was"), yrBig(`Your ${yr.year}`), el("dl", { class: "yr-sums" }, ...sums.map(([name, value]) => el("div", {}, el("dt", {}, name), el("dd", { dir: "auto" }, value)))), yrButton("Save as a picture", () => yrPicture(sums))];
}

function yrPicture(sums) {
  const W = 1080, H = 1350, c = el("canvas", { width: String(W), height: String(H) }), g = c.getContext("2d"), font = getComputedStyle(document.body).fontFamily;
  const [a, b] = YR_TONES[yr.at % YR_TONES.length], back = g.createLinearGradient(0, 0, W, H);
  back.addColorStop(0, a); back.addColorStop(1, b);
  g.fillStyle = back; g.fillRect(0, 0, W, H);
  // One line, shortened until it fits.
  const line = (text, x, y, size, weight, colour, room) => {
    g.font = `${weight} ${size}px ${font}`; g.fillStyle = colour;
    let said = String(text);
    while (said.length > 1 && g.measureText(said).width > room) said = `${said.replace(/…$/, "").slice(0, -1)}…`;
    g.fillText(said, x, y);
  };
  line(`My ${yr.year}`, 90, 200, 120, 800, "#fff", W - 180);
  const step = Math.min(118, (H - 330) / Math.max(1, sums.length));
  sums.forEach(([name, value], i) => { const y = 310 + i * step; line(name, 90, y, 28, 500, "rgb(255 255 255 / 0.75)", W - 180); line(value, 90, y + 50, 46, 700, "#fff", W - 180); });
  c.toBlob((blob) => {
    if (!blob) return toast("This browser couldn't make the picture.");
    const link = el("a", { href: URL.createObjectURL(blob), download: `My ${yr.year}.png` });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 60000);
  }, "image/png");
}
