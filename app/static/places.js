// Places: where everybody is now (Live, places-live.js), and where you've been, a day at a time and place by place, worked out by
// adlerOS from the points your phone sends to Dawarich. You name the places;
// what was in your calendar while you were there offers itself as the name.
// A place can be linked to anything, and Your Week, Your Month and Your Year
// show where you were from here.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, openModal, closeModal, winLoad, winSave, wrMap, tdLine, tdYmd,
// tdTime, tdDays, lkGet, lkZone, lkPlace, lkSection, lbPlus, lbFill, lbConnect,
// ytLong, ytBars, tpEdit, LB_ICONS, calGoTo, openGallery, gaOpen, wl, wlDraw, wlLeave,
// lkItem.
"use strict";

const WR_KINDS = { home: "Home", work: "Work", study: "Study", people: "People", food: "Food and drink", shop: "Shopping", sport: "Sport", travel: "Travel", other: "Other" };
const WR_ICONS = { more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
const wr = { built: false, view: "day", day: null, from: "", to: "", place: null, all: null, status: null, ask: 0 };

// place: that one's page. day: that day (YYYY-MM-DD). from, to: all of that time.
function openPlaces({ place = null, day = null, from = null, to = null } = {}) {
  wrBuild();
  if (place) { wr.view = "place"; wr.place = place; }
  else if (from && to) Object.assign(wr, { view: "range", from, to });
  else if (day) { wr.view = "day"; wr.day = day; }
  else { wr.view = null; wr.day = tdYmd(new Date()); } // Live, or without Home Assistant where you were the last time
  openWindow("places");
  wrLoad();
}
function closePlaces() { closeWindow("places"); }
function togglePlaces() { toggleWindow("places", openPlaces); }

function wrBuild() {
  if (wr.built) return;
  wr.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Places" }, svg(LB_ICONS.close));
  close.addEventListener("click", closePlaces);
  document.body.insertBefore(el("section", { id: "places", class: "sheet music-app today-app places-app", "aria-label": "Places", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "wr-main", tabindex: "-1" })), $("modal"));
  registerWindow("places", { title: "Places", close: closePlaces, hide: closePlaces, dock: "places", size: [1040, 760] });
}

const wrAsk = (path, more = {}) => lkGet(`/api/places${path}?${new URLSearchParams({ ...more, tz: lkZone() })}`);
const wrFar = (m) => (m < 1000 ? `${Math.max(10, Math.round(m / 10) * 10)} m` : `${(m / 1000).toLocaleString([], { maximumFractionDigits: m < 10000 ? 1 : 0 })} km`);
const wrDate = (at, how = { weekday: "short", day: "numeric", month: "short" }) => new Date(at * 1000).toLocaleDateString([], { ...how, ...(new Date(at * 1000).getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
const wrTimes = (n) => `${n} ${n === 1 ? "visit" : "visits"}`;
const wrButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };
async function wrChange(what) {
  const { status, body } = await api("/api/places/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status !== 200) toast(body?.error || "adlerOS's server didn't answer.");
  return status === 200;
}

async function wrLoad() {
  const main = $("wr-main"), ask = ++wr.ask;
  if (!wr.view) {
    const live = await lkGet("/api/live/list").catch(() => null), kept = winLoad("adleros.places", {}).view;
    if (ask !== wr.ask) return;
    wr.view = live?.connected ? "live" : ["places", "range"].includes(kept) ? kept : "day";
    wl.page = "live";
  }
  if (wr.view === "live") {
    wrAsk("").then((all) => { wr.all ||= all; }, () => {}); // your own names for places
    return wlDraw();
  }
  if (!wr.all) main.replaceChildren(el("p", { class: "td-none" }, "Looking where you've been…"));
  try {
    const [all, status] = await Promise.all([wrAsk(""), wr.status || lkGet("/api/places/status")]);
    if (ask !== wr.ask) return;
    wr.all = all;
    wr.status = status.configured ? status : null; // asked again until it's connected
    if (!all.points) return wrEmpty(status);
    await wrDraw();
  } catch (e) { if (ask === wr.ask) main.replaceChildren(wrHead(wr.view === "places" ? "Places" : "Timeline", ""), el("p", { class: "td-none" }, e.message)); }
}

function wrEmpty(status) {
  $("wr-main").replaceChildren(wrHead(wr.view === "places" ? "Places" : "Timeline", ""), el("div", { class: "td-part wr-empty" },
    el("p", {}, status.error === "noapp" ? "Your phone tells Dawarich where it is, and adlerOS makes your days and places from that. " + (storeHas("dawarich") ? "Install Dawarich from the App Store, then its app on your phone." : "Install Dawarich, import it in the App Store, then put its app on your phone.")
      : status.configured ? "Dawarich is connected and has no points yet. Set its address and key in its app on your phone, and your first day shows up here."
        : "Dawarich is installed. With its API key adlerOS makes your days and places from what your phone sends it."),
    ...(status.error === "nokey" ? [wrButton("Connect Dawarich", lbConnect)] : [wrButton("Look again", wrLoad)])));
}

function wrHead(title, small, ...buttons) {
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...[["live", "Live"], ["day", "Timeline"], ["places", "Places"]].map(([id, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(wr.view === id || (id === "places" && wr.view === "place") || (id === "day" && wr.view === "range")) }, name);
    b.addEventListener("click", () => { wl.page = "live"; wrTo(id); });
    return b;
  }));
  return el("header", { class: "td-head" }, el("div", {}, el("p", {}, small), el("h1", { dir: "auto" }, title)), ...buttons, views);
}

function wrTo(view) {
  if (wr.view === "live" && view !== "live") wlLeave();
  wr.view = view;
  if (view !== "live") winSave("adleros.places", { view });
  wrDraw();
}
// Timeline is a day, or all from one day to another.
const wrSpan = () => (wr.view === "range" ? wrButton("One day", () => wrTo("day")) : wrButton("From, to", () => wrTo("range")));

async function wrDraw() {
  if (wr.view === "live" || !wr.all?.points) return wrLoad();
  try { await { day: wrDay, range: wrRange, places: wrPlaces, place: wrPlace }[wr.view](); }
  catch (e) { $("wr-main").replaceChildren(wrHead("Places", ""), el("p", { class: "td-none" }, e.message)); }
}

// ------------------------------------------------------------------ a day

const wrDot = (p, size, cls = "") => ({ lat: p.lat, lon: p.lon, label: p.says, size, cls: `${p.kind || ""} ${cls}`, run: () => wrGo(p.place || p.id) });
function wrGo(id) { wr.view = "place"; wr.place = id; wrDraw(); }

async function wrDay() {
  const ask = ++wr.ask, d = await wrAsk("/day", { day: wr.day }), date = new Date(`${wr.day}T00:00`), today = tdYmd(new Date());
  if (ask !== wr.ask) return;
  const go = (ymd) => { wr.day = ymd; wrDraw(); };
  const nav = (label, icon, to) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(to ? {} : { disabled: "" }) }, svg(icon)); if (to) b.addEventListener("click", () => go(to)); return b; };
  const pick = el("input", { type: "date", class: "field-input wr-date", value: wr.day, max: today, "aria-label": "Go to a day" });
  pick.addEventListener("change", () => { if (pick.value) go(pick.value); });
  const spots = new Map();
  for (const s of d.stays) spots.set(s.place, { ...s, seconds: (spots.get(s.place)?.seconds || 0) + s.stop - s.start });
  const line = el("div", { class: "td-part wr-line" });
  for (const s of d.stays) {
    if (s.way && (s.way.metres >= 300 || s.way.seconds >= 600)) line.append(el("p", { class: "wr-leg" }, [wrFar(s.way.metres), s.way.seconds >= 60 && ytLong(s.way.seconds)].filter(Boolean).join(", ")));
    const clock = (at) => tdTime(new Date(at * 1000)), whole = s.began <= s.start && s.ended >= s.stop && s.stop - s.start >= 86340;
    line.append(tdLine({ title: s.says, sub: [whole ? "All day" : s.here ? `Since ${s.began < s.start ? wrDate(s.began) : clock(s.start)}` : s.began < s.start ? `Until ${s.about ? "about " : ""}${clock(s.stop)}` : s.ended > s.stop ? `From ${clock(s.start)}` : `${clock(s.start)} to ${s.about ? "about " : ""}${clock(s.stop)}`, s.named && s.town].filter(Boolean).join(" · "),
      side: ytLong(s.stop - s.start), mark: el("i", { class: `wr-mark ${s.kind}` }), run: () => wrGo(s.place) }));
  }
  const none = !d.stays.length && !d.path.length, more = el("div", { class: "td-parts lb-week" });
  $("wr-main").replaceChildren(wrHead(wr.day === today ? "Today" : date.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }), wr.day === today ? date.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }) : String(date.getFullYear()),
    pick, nav("The day before", LB_ICONS.left, d.before && tdYmd(lbPlus(date, -1))), nav("The day after", LB_ICONS.right, wr.day < today && tdYmd(lbPlus(date, 1))), wrSpan()),
  ...(wr.all.behind ? [el("p", { class: "td-none" }, wr.all.behind)] : []),
  none ? el("div", { class: "td-part wr-empty" }, el("p", {}, "Your phone sent nothing on this day."), ...(d.before ? [wrButton(`Go to ${wrDate(d.before)}`, () => go(tdYmd(new Date(d.before * 1000))))] : []))
    : el("div", { class: "wr-two" }, el("div", {}, line, el("p", { class: "td-none" }, [`${spots.size} ${spots.size === 1 ? "place" : "places"}`, d.metres >= 300 && `${wrFar(d.metres)} on the way`].filter(Boolean).join(", "))), wrMap({ dots: [...spots.values()].sort((a, b) => b.seconds - a.seconds).map((s) => wrDot(s, s.seconds >= 7200 ? 20 : 14)), path: d.path })),
  more);
  if (!none) lbFill(more, wr.day, wr.day, false, " ", ["events", "photos", "tv", "memos", "calculator", "home"]);
}

// ------------------------------------------------------- from a day to a day

// A semester, a summer, a trip: where you were, the towns one after the other,
// the places by time, and every day, by month. Kept on this device.
async function wrRange() {
  const kept = winLoad("adleros.places.range", {}), today = tdYmd(new Date()), last = lbPlus(new Date(), -90);
  wr.from ||= kept.from || tdYmd(last);
  wr.to ||= kept.to || today;
  const ask = ++wr.ask, set = (from, to) => { Object.assign(wr, from <= to ? { from, to } : { from: to, to: from }); winSave("adleros.places.range", { from: wr.from, to: wr.to }); wrDraw(); };
  const date = (ymd, how) => new Date(`${ymd}T00:00`).toLocaleDateString([], how || { day: "numeric", month: "short", ...(ymd.slice(0, 4) === today.slice(0, 4) ? {} : { year: "numeric" }) }), between = (a, b) => (a === b ? date(a) : `${date(a)} to ${date(b)}`);
  const pick = (label, value, change) => { const i = el("input", { type: "date", class: "field-input wr-date", value, max: today, "aria-label": label }); i.addEventListener("change", () => { if (i.value) change(i.value); }); return i; };
  const now = new Date(), quick = [["This month", tdYmd(new Date(now.getFullYear(), now.getMonth(), 1)), today], ["Last 3 months", tdYmd(last), today], ["This year", `${now.getFullYear()}-01-01`, today], ["Last year", `${now.getFullYear() - 1}-01-01`, `${now.getFullYear() - 1}-12-31`]];
  const chips = el("div", { class: "lp-chips wr-quick" }, ...quick.map(([name, a, b]) => { const c = wrButton(name, () => set(a, b), ""); c.setAttribute("aria-current", String(wr.from === a && wr.to === b)); return c; }));
  const head = (small) => wrHead(between(wr.from, wr.to), small, pick("From", wr.from, (v) => set(v, wr.to)), el("span", { class: "wr-to" }, "to"), pick("To", wr.to, (v) => set(wr.from, v)), wrSpan(), wrButton("Mark as a trip", () => tpEdit({ title: "", from: wr.from, to: wr.to, note: "", list: [] })));
  if (!$("wr-main").querySelector(".wr-quick")) $("wr-main").replaceChildren(head("Looking…"), chips);
  const d = await wrAsk("/range", { from: wr.from, to: wr.to });
  if (ask !== wr.ask) return;
  const by = new Map(d.places.map((p) => [p.place, p])), many = (n, one, more = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : more}`;
  if (!d.places.length && !d.seen.length) return $("wr-main").replaceChildren(head(""), chips, el("div", { class: "td-part wr-empty" }, el("p", {}, "Your phone sent nothing in this time, and no photo of it says where.")));
  const lands = new Set([...d.places, ...d.seen].map((p) => p.country).filter(Boolean)), top = d.places.slice(0, 12), rest = d.places.slice(12);
  const row = (p) => tdLine({ title: p.says, sub: [`${many(p.days, "day")}, ${wrTimes(p.visits)}`, p.named && p.town].filter(Boolean).join(" · "), side: ytLong(p.seconds), mark: el("i", { class: `wr-mark ${p.kind}` }), run: () => wrGo(p.place) });
  // Its days, by month, the newest month open.
  const months = new Map();
  for (const x of [...d.days, ...d.photoDays].sort((a, b) => a.day.localeCompare(b.day))) { const m = x.day.slice(0, 7); months.set(m, [...(months.get(m) || []), x]); }
  const days = [...months].reverse().map(([m, list], i) => el("details", { class: "td-part wr-fold", ...(i ? {} : { open: "" }) }, el("summary", {}, `${date(`${m}-01`, { month: "long", year: "numeric" })} (${many(list.length, "day")})`),
    ...list.map((x) => tdLine({ title: !x.places ? x.towns.join(", ") || "A place without a name" : x.places.map((n) => by.get(n).says).join(", ") + (x.more ? ` and ${x.more} more` : ""), sub: date(x.day, { weekday: "long", day: "numeric", month: "long" }), side: !x.places ? many(x.photos, "photo") : x.metres >= 300 ? wrFar(x.metres) : "", run: () => { if (!x.places) return wrPhoto(d.seen.find((s) => s.day === x.day)?.id); wr.view = "day"; wr.day = x.day; wrDraw(); } }))));
  const towns = d.towns.map((t) => tdLine({ title: t.town, sub: `${between(t.from, t.to)}${t.country && lands.size > 1 ? ` · ${t.country}` : ""}`, side: many(t.days, "day"), run: () => set(t.from, t.to) }));
  const more = el("div", { class: "td-parts lb-week" }), long = Math.round((new Date(wr.to) - new Date(wr.from)) / 864e5) + 1;
  $("wr-main").replaceChildren(head([many(d.days.length + d.photoDays.length, "day"), d.places.length && many(d.places.length, "place"), new Set(d.towns.map((t) => t.town)).size > 1 && many(new Set(d.towns.map((t) => t.town)).size, "town"), lands.size > 1 && many(lands.size, "country", "countries"), d.metres && wrFar(d.metres)].filter(Boolean).join(", ")), chips,
    el("div", { class: "wr-two" }, el("div", { class: "wr-stack" }, ...(towns.length > 1 ? [el("section", { class: "td-part wr-towns" }, el("h2", { class: "lb-title" }, "One after the other"), ...towns)] : []),
      wrFromPhotos(d), ...(top.length ? [el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Where you were"), ...top.map(row))] : []), ...(rest.length ? [el("details", { class: "td-part wr-fold" }, el("summary", {}, `${rest.length} more`), ...rest.map(row))] : [])),
    wrMap({ dots: d.places.slice(0, 300).map((p) => wrDot(p, p.seconds >= d.places[0].seconds / 4 ? 22 : p.seconds >= 7200 ? 16 : 11)).concat(wrSeen(d)), path: d.path })),
    el("h2", { class: "lb-next" }, "Day by day"), el("div", { class: "wr-stack" }, ...days), ...(long <= 31 ? [el("h2", { class: "lb-next" }, "From your other apps"), more] : []));
  if (long <= 31) lbFill(more, wr.from, wr.to, true, " ", ["events", "photos", "tasks", "heard", "tv", "memos", "calculator", "home"]);
}

// Days your phone sent nothing, from your photos: their dots on the map, and
// a line that says so.
const wrSeen = (d) => d.seen.map((p) => ({ lat: p.lat, lon: p.lon, label: p.town || "Photos", size: p.photos >= d.seen[0].photos / 4 ? 18 : 12, cls: "photo", run: () => wrPhoto(p.id) }));
const wrFromPhotos = (d) => (d.photoDays.length ? el("p", { class: "td-none" }, `${d.days.length ? `${d.photoDays.length} of the days are` : "This is"} from where your photos were taken. Your phone sent nothing then.`) : "");
async function wrPhoto(id) {
  if (!id) return;
  await openGallery();
  gaOpen({ list: [{ id }] }, id);
}

// -------------------------------------------------------------- every place

async function wrPlaces() {
  const shown = wr.all.places.filter((p) => !p.hidden), hidden = wr.all.places.filter((p) => p.hidden), named = shown.filter((p) => p.name), open = shown.filter((p) => !p.name && (p.visits > 1 || p.seconds >= 7200)), once = shown.filter((p) => !p.name && !open.includes(p));
  const row = (p) => tdLine({ title: p.says, sub: [p.guess ? "You're here most nights. Is this home?" : wrTimes(p.visits), p.name && p.town, `last ${wrDate(p.last)}`].filter(Boolean).join(" · "), side: ytLong(p.seconds), mark: el("i", { class: `wr-mark ${p.kind}` }), of: lkPlace(p), menu: () => wrMenu(p, async () => { wr.all = await wrAsk(""); wrDraw(); }), run: () => wrGo(p.id) });
  const part = (title, list, about = "") => (list.length ? [el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, title), ...(about ? [el("p", { class: "td-none" }, about)] : []), ...list.map(row))] : []);
  const fold = (title, list) => (list.length ? [el("details", { class: "td-part wr-fold" }, el("summary", {}, `${title} (${list.length})`), ...list.map(row))] : []);
  const towns = new Set(shown.map((p) => p.town).filter(Boolean)), most = shown[0]?.seconds || 1;
  $("wr-main").replaceChildren(wrHead("Places", [`${shown.length} places`, towns.size && `${towns.size} ${towns.size === 1 ? "town" : "towns"}`, `since ${wrDate(wr.all.since, { day: "numeric", month: "long" })}`].filter(Boolean).join(", ")),
    ...(wr.all.behind ? [el("p", { class: "td-none" }, wr.all.behind)] : []),
    el("div", { class: "wr-two" }, el("div", { class: "wr-lists" }, ...part("Your places", named), ...part("Which places are these?", open, "Click one to name it. A name counts for every visit, also the ones before."), ...fold("Stopped at once", once), ...fold("Hidden", hidden), ...tpxAll()),
      wrMap({ dots: shown.map((p) => wrDot(p, Math.round(10 + 16 * Math.sqrt(p.seconds / most)))) })));
}

// ---------------------------------------------------------------- one place

const wrMenu = (p, again) => [tqItem(lkPlace(p)), { label: "The same place as…", run: () => wrMerge(p, again) },
  { label: p.hidden ? "Show it again" : "Hide it everywhere", run: async () => { if (await wrChange({ id: p.id, hidden: !p.hidden })) { toast(p.hidden ? "It shows again." : "It's under Hidden now, and in no other app."); again(); } } }];

async function wrPlace() {
  const ask = ++wr.ask, p = await wrAsk("/one", { id: wr.place });
  if (ask !== wr.ask) return;
  const guess = wr.all.places.find((x) => x.id === p.id)?.guess, again = async () => { wr.all = await wrAsk(""); wrDraw(); };
  const name = el("input", { class: "field-input", value: p.name, placeholder: "What do you call it?", maxlength: "100", "aria-label": "Its name", dir: "auto" });
  const kind = el("select", { class: "field-input", "aria-label": "What kind of place" }, el("option", { value: "" }, "No kind"), ...Object.entries(WR_KINDS).map(([id, label]) => el("option", { value: id, ...(p.kind === id ? { selected: "" } : {}) }, label)));
  const save = el("button", { type: "submit", class: "button-primary" }, "Save"), form = el("form", { class: "wr-name" }, name, kind, save), tips = el("div", { class: "wr-tips" });
  form.addEventListener("submit", async (e) => { e.preventDefault(); if (await wrChange({ id: p.id, name: name.value, kind: kind.value })) { toast(name.value.trim() ? `Saved as ${name.value.trim()}.` : "Saved."); again(); } });
  const tip = (label, as = "") => { const b = wrButton(label, () => { name.value = label; if (as) kind.value = as; name.focus(); }); tips.append(b); };
  if (guess && !p.name) tip("Home", "home");
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(WR_ICONS.more));
  more.addEventListener("click", () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [lkItem(lkPlace(p)), ...wrMenu(p, again)]); });
  const back = wrButton("All places", () => { wr.view = "places"; wrDraw(); });
  const week = Array.from({ length: 7 }, (_, i) => new Date(2026, 0, 5 + i)), hours = p.hours, months = p.months.slice(-12);
  const card = (title, ...inside) => el("section", { class: "td-part yt-card" }, el("h2", {}, title), ...inside);
  const visits = el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, wrTimes(p.count))), draw = (n) => visits.replaceChildren(visits.firstChild, ...p.visits.slice(0, n).map((v) => tdLine({ title: wrDate(v.start), sub: `${tdTime(new Date(v.start * 1000))} to ${v.about ? "about " : ""}${tdTime(new Date(v.stop * 1000))}`, side: ytLong(v.stop - v.start), run: () => { wr.view = "day"; wr.day = tdYmd(new Date(v.start * 1000)); wrDraw(); } })), ...(p.visits.length > n ? [wrButton("Show more", () => draw(n + 40))] : []));
  draw(8);
  const events = el("section", { class: "td-part", hidden: "" }), peak = hours.indexOf(Math.max(...hours));
  $("wr-main").replaceChildren(wrHead(p.says, [p.name && p.town, p.country, `${ytLong(p.seconds)} in all`].filter(Boolean).join(", "), back, more), el("div", { class: "wr-two" },
    el("div", { class: "wr-lists" }, el("section", { class: "td-part wr-card" }, form, tips), visits, events, tpxPlace(p), el("section", { class: "td-part wr-card" }, lkSection(lkPlace(p)))),
    el("div", { class: "wr-lists" }, wrMap({ dots: [wrDot(p, 20)] }),
      ...(p.photoCount ? [el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, `Photos (${p.photoCount})`), el("div", { class: "ct-photos" }, ...p.photos.slice(0, 12).map((id) => { const b = el("button", { type: "button", "aria-label": "Open the photo" }, el("img", { src: `/api/gallery/thumb/${id}`, alt: "", loading: "lazy" })); b.addEventListener("click", async () => { await openGallery(); gaOpen({ list: p.photos.map((x) => ({ id: x, isImage: true })) }, id); }); return b; })))] : []),
      ...(p.count >= 3 ? [card("When you arrive", wrBars(p.weekdays, (i) => week[i].toLocaleDateString([], { weekday: "short" }), (i) => `${week[i].toLocaleDateString([], { weekday: "long" })}: ${wrTimes(p.weekdays[i])}`)),
        card(`Mostly around ${String(peak).padStart(2, "0")}:00`, wrBars(hours, (i) => (i % 6 ? "" : `${i}`), (i) => `${String(i).padStart(2, "0")}:00: here ${hours[i]} ${hours[i] === 1 ? "time" : "times"}`, true))] : []),
      ...(months.length > 1 ? [card("By month", wrBars(months.map(([, s]) => s), (i) => new Date(`${months[i][0]}-02T00:00`).toLocaleDateString([], { month: "short" }), (i) => `${new Date(`${months[i][0]}-02T00:00`).toLocaleDateString([], { month: "long", year: "numeric" })}: ${ytLong(months[i][1])}`))] : []))));
  // What was in the calendar while you were there, and the names in it.
  const got = await wrAsk("/events", { id: p.id }).catch(() => ({ events: [] }));
  if (ask !== wr.ask || !got.events.length) return;
  if (!p.name) for (const label of [...new Set([...got.events.map((e) => e.location.split(/[\n,]/)[0].trim()), ...got.events.map((e) => e.title)].filter((t) => t && t.length <= 60 && !t.includes("://")))].slice(0, 4)) tip(label);
  events.append(el("h2", { class: "lb-title" }, "In your calendar here"), ...tdSame(got.events).slice(0, 10).map((same) => tdLine({ title: same[0].title || "(No title)", sub: same.length > 1 ? `${same.length} times` : "", side: wrDate(Math.max(...same.map((e) => e.at))), of: lkEvent(same.at(-1)), run: () => calGoTo(same.at(-1)) })));
  events.hidden = false;
}

// Bars without a scale of time: each says its own number.
function wrBars(values, label, words, small = false) {
  const top = Math.max(...values, 1);
  return el("div", { class: `yt-bars${small ? " small" : ""}` }, el("div", { class: "yt-plot" }, ...values.map((v, i) => el("span", { class: "yt-col", title: words(i), "aria-label": words(i), role: "img" }, el("i", { style: `height: ${v ? Math.max(2, (v / top) * 100) : 0}%` })))),
    el("div", { class: "yt-under", "aria-hidden": "true" }, ...values.map((_, i) => el("span", {}, label(i)))));
}

function wrMerge(p, then) {
  const others = wr.all.places.filter((x) => x.id !== p.id && !x.hidden).map((x) => [x, Math.hypot(x.lat - p.lat, (x.lon - p.lon) * Math.cos((p.lat * Math.PI) / 180)) * 111320]).sort((a, b) => a[1] - b[1]).slice(0, 30);
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "The same place as" }, el("h2", {}, "The same place as"), el("p", {}, `The visits to ${p.says} go to the one you pick. This can't be undone.`),
    el("div", { class: "lk-results" }, ...others.map(([x, far]) => tdLine({ title: x.says, sub: wrTimes(x.visits), side: `${wrFar(far)} away`, run: async () => { if (!(await wrChange({ id: p.id, into: x.id }))) return; closeModal(); wr.place = x.id; then(); } }))), el("div", { class: "dialog-actions" }, cancel)));
}
