// Trips: the times you were away, from an afternoon out to a semester. You
// mark one with a name and two days (or take one that's offered, from Places),
// and its page is made from your other apps: the map and the towns, each day,
// photos, what was on, what you wrote, recorded, listened to and finished, and
// your flights if AirTrail is connected. One that's still to come has a
// countdown, a note and a list of what to bring. Places is where you were;
// Trips is what you call it.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, openModal, closeModal, confirmDialog, wrMap, wrFar, tdLine, tdYmd,
// tdEvents, tdTime, lbFill, lbPlus, lkGet, lkZone, lkTrip, lkSection, ytLong,
// calGoTo, openPlaces, openGallery, gaOpen, openJournalAt, moMany, YV_CARDS,
// LB_ICONS, WR_ICONS.
"use strict";

const TP_PARTS = ["people", "music", "heard", "videos", "books", "tasks", "journal", "mood", "calls", "recipes", "code", "mail", "documents", "time"]; // of Your Year's, as cards
const tp = { built: false, view: "list", id: "", all: null, ask: 0 };

// id: that trip's page. from, to: a new one with these days.
function openTrips({ id = "", from = "", to = "" } = {}) {
  tpBuild();
  Object.assign(tp, id ? { view: "trip", id } : { view: "list" });
  openWindow("trips");
  tpLoad();
  if (from) tpEdit({ title: "", from, to: to || from, note: "", list: [] });
}
function closeTrips() { closeWindow("trips"); }
function toggleTrips() { toggleWindow("trips", openTrips); }

function tpBuild() {
  if (tp.built) return;
  tp.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Trips" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeTrips);
  document.body.insertBefore(el("section", { id: "trips", class: "sheet music-app today-app places-app trips-app", "aria-label": "Trips", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "tp-main", tabindex: "-1" })), $("modal"));
  registerWindow("trips", { title: "Trips", close: closeTrips, hide: closeTrips, dock: "trips", size: [1040, 780] });
}

const tpAsk = (path, more = {}) => lkGet(`/api/trips${path}?${new URLSearchParams({ ...more, tz: lkZone() })}`);
async function tpChange(what) {
  const { status, body } = await api("/api/trips/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status !== 200) { toast(body?.error || "adlerOS's server didn't answer."); return null; }
  return body.trip || true;
}
const tpButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };
const tpDay = (ymd, how = { day: "numeric", month: "short" }) => new Date(`${ymd}T00:00`).toLocaleDateString([], how);
const tpLong = (t) => Math.round((new Date(`${t.to}T12:00`) - new Date(`${t.from}T12:00`)) / 864e5) + 1;
function tpDates(t) {
  const year = t.to.slice(0, 4) === String(new Date().getFullYear()) && t.from.slice(0, 4) === t.to.slice(0, 4) ? {} : { year: "numeric" };
  return t.from === t.to ? tpDay(t.from, { weekday: "long", day: "numeric", month: "long", ...year }) : `${tpDay(t.from)} to ${tpDay(t.to, { day: "numeric", month: "short", ...year })}`;
}
// "In 12 days", "Now, day 3 of 9", or nothing once it's over.
function tpWhen(t) {
  const today = tdYmd(new Date()), days = Math.round((new Date(`${t.from}T12:00`) - new Date(`${today}T12:00`)) / 864e5);
  return days > 1 ? `In ${days} days` : days === 1 ? "Tomorrow" : t.to < today ? "" : tpLong(t) === 1 ? "Today" : `Now, day ${1 - days} of ${tpLong(t)}`;
}

async function tpLoad() {
  const main = $("tp-main"), ask = ++tp.ask;
  if (!tp.all) main.replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  try {
    const all = await tpAsk("");
    if (ask !== tp.ask) return;
    tp.all = all;
    tpDraw();
  } catch (e) { if (ask === tp.ask) main.replaceChildren(el("p", { class: "td-none" }, e.message)); }
}
function tpDraw() {
  const t = tp.view === "trip" && tp.all.trips.find((x) => x.id === tp.id);
  $("tp-main").scrollTop = 0;
  if (t) tpTrip(t);
  else { tp.view = "list"; tpList(); }
}
function tpGo(id) { Object.assign(tp, { view: "trip", id }); tpDraw(); }

// ----------------------------------------------------------------- the list

function tpMenu(t) {
  const today = tdYmd(new Date());
  return [{ label: "Change its name or days", run: () => tpEdit(t) }, ...(t.from <= today ? [{ label: "Open these days in Places", run: () => openPlaces({ from: t.from, to: t.to < today ? t.to : today }) }] : []), lkItem(lkTrip(t)),
    { label: "Remove this trip", destructive: true, run: async () => {
      if (!await confirmDialog({ title: `Remove "${t.title}"?`, body: "Its name, note and list go. Nothing in your other apps changes.", button: "Remove", destructive: true }) || !await tpChange({ do: "remove", id: t.id })) return;
      tp.view = "list";
      tpLoad();
    } }];
}

function tpCard(t) {
  const card = el("button", { type: "button", class: "tp-card" }, el("span", { class: "tp-photo", "aria-hidden": "true" }), el("span", { class: "tp-words" }, el("small", {}, tpWhen(t) || tpDates(t)), el("b", { dir: "auto" }, t.title),
    el("small", { dir: "auto" }, [tpWhen(t) && tpDates(t), t.towns.filter((x) => !t.title.includes(x)).join(", "), moMany(tpLong(t), "day")].filter(Boolean).join(" · "))));
  card.addEventListener("click", () => tpGo(t.id));
  if (t.from <= tdYmd(new Date())) tpAsk("/cover", { id: t.id }).then(({ id }) => { if (id) card.firstChild.style.backgroundImage = `url("/api/gallery/thumb/${encodeURIComponent(id)}")`; }).catch(() => {});
  return menuOn(card, () => [{ label: "Open", run: () => tpGo(t.id) }, ...tpMenu(t)]);
}

function tpList() {
  const today = tdYmd(new Date()), { trips, maybe } = tp.all, ahead = trips.filter((t) => t.to >= today).reverse(), been = trips.filter((t) => t.to < today), years = new Map();
  for (const t of been) { const y = t.from.slice(0, 4); years.set(y, [...(years.get(y) || []), t]); }
  const lands = new Set(been.flatMap((t) => t.countries)), away = been.reduce((n, t) => n + tpLong(t), 0);
  const part = (title, small, list) => [el("h2", { class: "lb-next" }, title, small ? el("small", { class: "tp-small" }, small) : ""), el("div", { class: "tp-cards" }, ...list.map(tpCard))];
  const idea = (m) => {
    const name = m.towns.slice(0, 2).join(" and ");
    return el("div", { class: "tp-idea" }, el("span", { class: "td-words" }, el("b", { dir: "auto" }, name), el("small", {}, `${tpDates(m)} · ${moMany(tpLong(m), "day")}`)),
      tpButton("See it", () => openPlaces({ from: m.from, to: m.to })), tpButton("It was a trip", () => tpEdit({ title: m.towns[0], from: m.from, to: m.to, note: "", list: [] })),
      tpButton("Not one", async () => { if (await tpChange({ do: "no", from: m.from, to: m.to })) tpLoad(); }));
  };
  $("tp-main").replaceChildren(el("header", { class: "td-head" }, el("div", {}, el("p", {}, been.length ? [moMany(been.length, "trip"), moMany(away, "day"), lands.size > 1 && moMany(lands.size, "country", "countries")].filter(Boolean).join(", ") : ""), el("h1", {}, "Trips")),
    tpButton("New trip", () => tpEdit({ title: "", from: today, to: today, note: "", list: [] }), "button-primary")),
  sgLine("trips"), ...(trips.length ? [] : [el("div", { class: "td-part wr-empty" }, el("p", {}, "Give a time you were away a name, and everything your apps have from it comes together on one page: where you were, photos, what you wrote and what you listened to. A day out counts too, and so does one that's still to come."))]),
  ...(ahead.length ? part("Now and next", "", ahead) : []),
  ...(maybe.length ? [el("h2", { class: "lb-next" }, "Were these trips?"), el("div", { class: "td-part" }, ...maybe.map(idea))] : []),
  ...[...years].flatMap(([y, list]) => part(y, `${moMany(list.length, "trip")}, ${moMany(list.reduce((n, t) => n + tpLong(t), 0), "day")}`, list)));
}

// A trip's name and days, in a dialog: a new one, or one to change.
function tpEdit(t) {
  const title = el("input", { class: "field-input wide-input", type: "text", maxlength: "200", placeholder: "Its name, like a town or an occasion", value: t.title, "aria-label": "Name" });
  const date = (label, value) => el("input", { type: "date", class: "field-input wr-date", value, required: "", "aria-label": label }), from = date("From", t.from), to = date("To", t.to);
  from.addEventListener("change", () => { if (to.value < from.value) to.value = from.value; });
  const go = el("button", { type: "submit", class: "button-primary wide" }, t.id ? "Save" : "Mark it"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel"), error = el("p", { class: "error", role: "alert" });
  cancel.addEventListener("click", closeModal);
  const form = el("form", {}, title, el("div", { class: "tp-dates" }, from, el("span", {}, "to"), to), error, el("div", { class: "dialog-actions" }, cancel, go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled) return;
    if (!title.value.trim()) { error.textContent = "Give it a name."; return title.focus(); }
    if (!from.value || !to.value || to.value < from.value) { error.textContent = "The last day is before the first."; return; }
    go.disabled = true;
    const made = await tpChange({ do: t.id ? "edit" : "add", ...(t.id ? { id: t.id } : {}), title: title.value, from: from.value, to: to.value });
    go.disabled = false;
    if (!made) return;
    closeModal();
    Object.assign(tp, { view: "trip", id: made.id });
    if (!isOpen("trips")) return openTrips({ id: made.id });
    tpLoad();
  });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Trip" }, el("h2", {}, t.id ? "Change this trip" : "A trip"), form));
  title.focus();
}

// --------------------------------------------------------------- one of them

async function tpTrip(t) {
  const ask = ++tp.ask, main = $("tp-main"), today = tdYmd(new Date()), begun = t.from <= today, last = t.to < today ? t.to : today, days = tpLong({ from: t.from, to: last }), still = () => ask === tp.ask;
  const back = tpButton("‹ Trips", () => { tp.view = "list"; tpDraw(); }), more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(WR_ICONS.more)), say = el("p", {}, tpDates(t));
  more.addEventListener("click", () => {
    const r = more.getBoundingClientRect();
    openMenu(r.left, r.bottom + 4, tpMenu(t));
  });
  const where = el("div", {}), photos = el("div", {}), flights = el("div", {}), day = el("div", {}), was = el("div", { class: "td-parts lb-week tp-was" }), rest = el("div", { class: "td-parts lb-week tp-was" });
  main.replaceChildren(el("header", { class: "td-head" }, back, el("div", {}, say, el("h1", { dir: "auto" }, t.title)), el("span", { class: "td-weather" }, tpWhen(t)), more),
    photos, where, flights, tpOwn(t), tqTrip(t), mbTrip(t), day, ...(begun ? [el("h2", { class: "lb-next tp-its", hidden: "" }, "What it was"), was, rest] : []));
  const some = (n) => { if (still() && n) main.querySelector(".tp-its").hidden = false; };
  tpAsk("/flights", { id: t.id }).then((got) => { if (still() && got.flights.length) flights.append(tpFlights(got.flights)); }).catch(() => {}); // not connected: nothing said
  tpDays(t, last, begun, still).then((made) => { if (still() && made) day.append(made); });
  if (!begun) return;
  tpAsk("/part", { id: t.id, part: "photos" }).then(({ found }) => {
    if (!still() || !found) return;
    say.textContent += `, ${moMany(found.total, "photo")}`;
    photos.append(el("div", { class: "tp-strip" }, ...found.items.map((a) => { const b = el("button", { type: "button", "aria-label": `Photo, ${new Date(a.localDateTime || a.fileCreatedAt).toLocaleDateString([], { day: "numeric", month: "long" })}` }, el("img", { src: `/api/gallery/thumb/${a.id}`, alt: "", loading: "lazy" })); b.addEventListener("click", async () => { await openGallery(); gaOpen({ list: found.items }, a.id); gaAtDay(t.from); }); return b; })));
  }).catch(() => {});
  tpAsk("/where", { id: t.id }).then((d) => {
    if (!still() || !d.places.length && !d.seen.length) return;
    if (d.metres) say.textContent += `, ${wrFar(d.metres)}`;
    const names = new Map(d.places.map((p) => [p.place, p])), by = (p) => tdLine({ title: p.says, sub: moMany(p.days, "day"), side: ytLong(p.seconds), mark: el("i", { class: `wr-mark ${p.kind}` }), run: () => openPlaces({ place: p.place }) });
    const towns = d.towns.map((x) => tdLine({ title: x.town, sub: [x.from === x.to ? tpDay(x.from) : `${tpDay(x.from)} to ${tpDay(x.to)}`, x.country].filter(Boolean).join(" · "), side: moMany(x.days, "day"), run: () => openPlaces({ from: x.from, to: x.to }) }));
    where.append(el("div", { class: "wr-two" }, el("div", { class: "wr-stack" }, ...(towns.length > 1 || !d.places.length && towns.length ? [el("section", { class: "td-part wr-towns" }, el("h2", { class: "lb-title" }, "One after the other"), ...towns)] : []), ...(d.places.length ? [el("section", { class: "td-part wr-towns" }, el("h2", { class: "lb-title" }, "Where you were"), ...d.places.slice(0, 25).map(by))] : []), wrFromPhotos(d)),
      wrMap({ dots: d.places.slice(0, 200).map((p) => ({ lat: p.lat, lon: p.lon, label: p.says, size: p.seconds >= d.places[0].seconds / 4 ? 22 : 14, cls: p.kind, run: () => openPlaces({ place: p.place }) })).concat(wrSeen(d)), path: d.path })));
    // Each day's line in the list below says where it was.
    tpWhere(day, d, names);
  }).catch(() => {});
  if (days <= 31) lbFill(rest, t.from, last, true, " ", ["memos", "tv", "calculator", "home"]).then(() => some(rest.querySelector(".td-part:not([hidden])")));
  else tpAsk("/part", { id: t.id, part: "memos" }).then(({ found }) => { if (still() && found) { rest.append(el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Voice memos"), tdLine({ title: moMany(found.total, "recording"), run: () => openVoiceMemos() }))); some(true); } }).catch(() => {});
  ckTrip(t).then((part) => { if (still() && part) { was.append(part); some(true); } });
  // The parts Your Year has, for these days.
  await Promise.all(TP_PARTS.map(async (part) => {
    const got = await tpAsk("/part", { id: t.id, part }).catch(() => null);
    if (!still() || !got?.found) return;
    const [title, open, ...lines] = YV_CARDS[part](got.found);
    was.append(el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, title), ...lines.map(([a, sub = "", side = ""]) => tdLine({ title: a, sub, side, run: part === "time" ? () => openTime() : open }))));
    some(true);
  }));
}

// Your own of it: a note, a list to tick off, and what it's linked to.
function tpOwn(t) {
  const note = el("textarea", { class: "field-input tp-note", rows: "3", maxlength: "20000", placeholder: "A note: the address, the booking number, what it was like", dir: "auto", "aria-label": "Note" });
  note.value = t.note;
  const keep = async (what) => { const made = await tpChange({ do: "edit", id: t.id, ...what }); if (made) Object.assign(t, { note: made.note, list: made.list }); return made; };
  note.addEventListener("change", () => keep({ note: note.value }));
  const lines = el("div", {}), add = el("input", { class: "field-input", type: "text", maxlength: "300", placeholder: "Add to the list", "aria-label": "Add to the list" });
  const draw = () => lines.replaceChildren(...t.list.map((x, i) => {
    const tick = el("input", { type: "checkbox", "aria-label": x.text }), off = el("button", { type: "button", class: "lk-x", title: "Take it off", "aria-label": `Take ${x.text} off the list` }, svg(LB_ICONS.close));
    tick.checked = x.done;
    tick.addEventListener("change", async () => { await keep({ list: t.list.map((y, j) => (j === i ? { ...y, done: tick.checked } : y)) }); draw(); });
    off.addEventListener("click", async () => { await keep({ list: t.list.filter((_, j) => j !== i) }); draw(); });
    return el("div", { class: `tp-todo${x.done ? " done" : ""}` }, el("label", {}, tick, el("span", { dir: "auto" }, x.text)), off);
  }));
  const form = el("form", { class: "tp-add" }, add);
  form.addEventListener("submit", async (e) => { e.preventDefault(); const text = add.value.trim(); if (!text) return; if (await keep({ list: [...t.list, { text, done: false }] })) { add.value = ""; draw(); } });
  draw();
  return el("div", { class: "td-parts tp-own" }, el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Note"), note), el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "To bring and to do"), lines, form), el("section", { class: "td-part" }, lkSection(lkTrip(t))));
}

function tpFlights(list) {
  return el("section", { class: "td-part tp-flights" }, el("h2", { class: "lb-title" }, "Flights"), ...list.map((f) => tdLine({ title: `${f.from.code || f.from.name} to ${f.to.code || f.to.name}`, sub: [tpDay(f.day), f.airline, f.number].filter(Boolean).join(" · "), side: [f.metres && wrFar(f.metres), f.seconds && ytLong(f.seconds)].filter(Boolean).join(", "), run: () => { const app = serviceApp("airtrail"); if (app) openApp(app); } })));
}

// Its days in order: what was on, what you wrote. Where you were joins in.
async function tpDays(t, last, begun, still) {
  if (tpLong(t) > 62) return null; // a semester's days are in Places, by month
  const get = async (path) => { const { status, body } = await api(path).catch(() => ({ status: 0 })); return status === 200 ? body : null; };
  const [cal, wrote] = await Promise.all([get(`/api/calendar/events?${new URLSearchParams({ from: t.from, to: t.to, tz: lkZone() })}`), begun ? get("/api/journal") : null]);
  if (!still()) return null;
  const events = (cal?.events || []).filter((e) => !(e.href || "").includes("/adleros-birthdays/")), entries = (wrote?.parts || []).filter((p) => p.lock === null).flatMap((p) => p.entries.filter((e) => e.date && !e.locked).map((e) => ({ ...e, part: p.name })));
  const rows = [];
  for (let d = new Date(`${t.from}T00:00`); tdYmd(d) <= t.to; d = lbPlus(d, 1)) {
    const ymd = tdYmd(d), on = events.filter((e) => (e.allDay ? e.start <= ymd && (e.end > ymd || e.start === ymd) : tdYmd(new Date(e.start)) === ymd)), wrote = entries.filter((e) => e.date === ymd), line = el("small", { class: "tp-at", dir: "auto", "data-day": ymd });
    if (!on.length && !wrote.length && !begun) continue;
    const name = tpButton(tpDay(ymd, { weekday: "long", day: "numeric", month: "long" }), () => (ymd <= last ? openPlaces({ day: ymd }) : openCalendar()), "td-name");
    rows.push(el("div", { class: "tp-day", ...(on.length || wrote.length ? {} : { hidden: "" }) }, el("div", {}, name, line), el("div", {}, ...on.map((e) => tdLine({ title: e.title || "(No title)", sub: e.location || "", side: e.allDay ? "All day" : tdTime(new Date(e.start)), mark: el("i", { class: "td-bar", ...(e.color ? { style: `background: ${e.color}` } : {}) }), of: lkEvent(e), run: () => calGoTo(e) })),
      ...wrote.map((e) => tdLine({ title: e.line || e.name, sub: e.part, side: moMany(e.words, "word"), mark: el("i", { class: "tp-pen", "aria-hidden": "true" }, "✎"), run: () => openJournalAt(e.path) })))));
  }
  if (!rows.length) return null;
  const box = el("div", { class: "tp-list" }, el("h2", { class: "lb-next" }, "Day by day"), el("section", { class: "td-part tp-days" }, ...rows));
  box.hidden = rows.every((r) => r.hidden);
  if (tp.where?.ask === tp.ask) tpWhere(box, tp.where.d, tp.where.names);
  return box;
}
// Both come by themselves, whichever is first: the days, and where they were.
function tpWhere(box, d, names) {
  tp.where = { ask: tp.ask, d, names };
  const by = new Map(d.days.map((x) => [x.day, x])), photos = new Map(d.photoDays.map((x) => [x.day, x]));
  for (const at of box?.querySelectorAll(".tp-at") || []) {
    const x = by.get(at.dataset.day), y = photos.get(at.dataset.day);
    if (!x && !y?.towns.length) continue;
    at.textContent = !x ? y.towns.slice(0, 3).join(", ") : x.places.slice(0, 3).map((n) => names.get(n).says).join(", ") + (x.places.length > 3 || x.more ? " and more" : "");
    at.closest(".tp-day").hidden = false;
    at.closest(".tp-list").hidden = false;
  }
}

// AirTrail's key, asked for once (Settings, Connections).
function tpConnect() {
  const input = el("input", { class: "field-input wide-input", type: "password", placeholder: "API key", autocomplete: "off", spellcheck: "false", "aria-label": "AirTrail's API key" });
  const go = el("button", { type: "submit", class: "button-primary wide" }, "Connect"), error = el("p", { class: "error", role: "alert" });
  const form = el("form", {}, input, error, el("div", { class: "dialog-actions" }, tpButton("Cancel", closeModal, "button-secondary"), go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled || !input.value.trim()) return input.focus();
    go.disabled = true;
    const { status, body } = await api("/api/airtrail/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: input.value.trim() }) }).catch(() => ({ status: 0 }));
    go.disabled = false;
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return; }
    closeModal();
    toast("AirTrail is connected.");
  });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Connect AirTrail" }, el("h2", {}, "Connect AirTrail"), el("p", {}, "AirTrail logs your flights, on your own machine. Make a key in its Settings, under Security. Trips then shows each trip's flights."), form));
  input.focus();
}
