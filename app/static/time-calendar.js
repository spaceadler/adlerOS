// What Calendar has from your other apps. Among the events: trips as one bar
// over their days, planned meals and planned recordings, each to show or hide
// beside your calendars. They aren't events: a click opens them where they're
// kept, and none of them can be dragged or changed here. And on an event's own
// card: who's coming and a way to write to them, photos once it's over, how
// often you were at its place and how long the way took, and a voice memo
// recorded during it, offered to be linked. Each part comes when it's there, and
// one whose app is away leaves nothing behind.
// Uses calendar.js, el, lkGet, lkSend, lkZone, lkEvent, lkOpen, twAsk, twButton,
// chGoTo, openMail, mlCompose, openTrips, openRecipes, openIptv, gaOpen.
"use strict";

const TC_BARS = { trips: ["Trips", "#34c759"], meals: ["Planned meals", "#ff9f0a"], recordings: ["Planned recordings", "#ff453a"] };
const TC_MEALS = { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner", side: "Side" };
const TC_FRESH = 5 * 60000;
const tc = { kept: new Map(), asking: new Set(), set: {} };

const tcShown = (what) => cal.prefs.bars?.[what] !== false;
const tcBar = (what, x, more) => ({ id: `${what}-${x.id}`, title: x.title, location: "", description: "", calendar: "", color: TC_BARS[what][1], ...more });
const TC_AS = {
  trips: (t) => tcBar("trips", t, { allDay: true, s: calFromYmd(t.from), e: calAdd(calFromYmd(t.to), 1), run: () => openTrips({ id: t.id }) }),
  meals: (m) => tcBar("meals", m, { title: `${TC_MEALS[m.meal] || "Meal"}: ${m.title}`, allDay: true, s: calFromYmd(m.day), e: calAdd(calFromYmd(m.day), 1), run: () => openRecipes(m.recipe ? { slug: m.recipe } : { view: "week" }) }),
  recordings: (r) => tcBar("recordings", r, { title: `Records: ${r.title}`, location: r.channel, allDay: false, s: new Date(r.start * 1000), e: new Date(r.stop * 1000), run: () => openIptv() }),
};

// The bars for the days on screen that are known. What isn't, or is old, is
// asked for, and the calendar is drawn again once it's there.
function tcBars() {
  const [a, b] = calRange(), from = calYmd(a), to = calYmd(b), out = [];
  for (const what of Object.keys(TC_BARS)) {
    if (!tcShown(what)) continue;
    const key = `${what}|${from}|${to}`, kept = tc.kept.get(key);
    if (kept) out.push(...kept.items);
    if (!kept || Date.now() - kept.at > TC_FRESH) tcAsk(what, key, from, to);
  }
  return out;
}
async function tcAsk(what, key, from, to) {
  if (tc.asking.has(key)) return;
  tc.asking.add(key);
  const got = await twAsk(`bars?${new URLSearchParams({ from, to, what, tz: calZone() })}`).catch(() => null), was = tc.kept.get(key);
  tc.asking.delete(key);
  const items = got ? got.items.map(TC_AS[what]) : was?.items || [];
  const same = JSON.stringify(items.map((x) => [x.id, x.title, +x.s, +x.e])) === JSON.stringify((was?.items || []).map((x) => [x.id, x.title, +x.s, +x.e]));
  tc.kept.set(key, { at: Date.now(), items });
  if (tc.kept.size > 40) tc.kept.delete(tc.kept.keys().next().value);
  const set = got ? got.set : tc.set[what], new_ = tc.set[what] !== set;
  tc.set[what] = set;
  if (!isOpen("calendar")) return;
  if (new_) calRenderSide();
  if (!same && !cal.popEvent) calDraw();
}

// Under the calendars in the side: which of these show. Only the apps you have.
function tcLists() {
  const some = Object.entries(TC_BARS).filter(([what]) => tc.set[what] || what === "trips" && !(what in tc.set));
  if (!some.length) return "";
  return el("div", { class: "cal-lists tc-lists" }, el("h3", { class: "cal-side-title" }, "From your other apps"), ...some.map(([what, [name, color]]) => {
    const on = tcShown(what), b = el("button", { type: "button", class: `cal-list${on ? " on" : ""}`, role: "checkbox", "aria-checked": String(on) }, el("span", { class: "cal-check" }), el("span", { class: "cal-list-name" }, name));
    b.style.setProperty("--c", color);
    b.addEventListener("click", () => {
      cal.prefs.bars = { ...cal.prefs.bars, [what]: !on };
      calSave();
      calRenderSide();
      calDraw();
      const pop = $("cal-pop");
      if (pop?.classList.contains("cal-pop-lists")) pop.replaceChildren(calListsBox(), tcLists());
    });
    return b;
  }));
}

// ------------------------------------------------------- on an event's card

function tcAround(ev) {
  const box = el("div", { class: "tc-around" }), slots = [0, 1, 2, 3].map(() => el("div", {}));
  box.append(...slots);
  const fill = (i, asked, draw) => asked.then((got) => { const made = draw(got); if (made) slots[i].append(...made); }).catch(() => {}); // away: its part is missing, and that's all
  const over = ev.e < new Date(), ends = (x) => (ev.allDay ? calYmd(x) : x.toISOString()), when = { start: ends(ev.s), end: ends(ev.e), tz: lkZone() };
  fill(0, twAsk(`event/people?${new URLSearchParams({ uid: ev.uid, tz: lkZone() })}`), (got) => tcPeople(ev, got));
  if (ev.location) fill(1, twAsk("event/place", { location: ev.location, tz: lkZone() }), ({ place }) => place && tcPlace(place));
  if (over) fill(2, twAsk(`event/photos?${new URLSearchParams(when)}`), (got) => got.photos.length && tcPhotos(got));
  if (ev.s < new Date() && !ev.allDay) fill(3, twAsk(`event/memos?${new URLSearchParams({ uid: ev.uid, ...when })}`), (got) => tcMemos(ev, got.memos));
  return box;
}

// Who's in it that is certainly one of your contacts. A chat opens, or a new
// mail does: what's in it and sending it is up to you.
function tcPeople(ev, { people, names }) {
  if (!people.length && !names.length) return null;
  const row = (p) => {
    const name = el("button", { type: "button", class: "tc-name", dir: "auto" }, p.name);
    name.addEventListener("click", () => { calPopClose(); lkOpen({ kind: "person", key: p.id, title: p.name, at: /^\d{1,12}$/.test(p.id) ? { number: "1" } : {} }); });
    return el("div", { class: "tc-person" }, name, p.chat ? twButton(p.chat.app, () => { calPopClose(); chGoTo(p.chat.room); }) : "", p.email ? twButton("Mail", () => { calPopClose(); tcMail(p.email, ev.title); }) : "");
  };
  const rest = `${names.slice(0, 6).join(", ")}${names.length > 6 ? ` and ${names.length - 6} more` : ""}`;
  return [el("h3", { class: "lk-title" }, "With"), ...people.map(row), names.length ? el("p", { class: "lk-none", dir: "auto" }, people.length ? `And ${rest}` : rest) : ""];
}
async function tcMail(to, subject) {
  await openMail();
  if (!ml.accounts?.length) return; // Mail says itself what it needs
  mlCompose({ to, subject: subject || "" });
}

const tcTimes = (n) => `${n} ${n === 1 ? "time" : "times"}`;
function tcPlace(p) {
  const words = [p.visits ? `You were at ${p.name} ${tcTimes(p.visits)}, last on ${new Date(p.last * 1000).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })}.` : "", ...p.ways.map((w) => `The way from ${w.from} took about ${calMinutes(w.minutes)}${w.times > 1 ? `, going by ${w.times} times` : ", the one time"}.`)].filter(Boolean);
  return words.length ? [...words.map((w) => el("p", { class: "lk-none", dir: "auto" }, w)), twButton("Open the place", () => { calPopClose(); openPlaces({ place: p.id }); })] : null;
}

function tcPhotos({ photos, total, more }) {
  return [el("h3", { class: "lk-title" }, `Photos from then (${total}${more ? " or more" : ""})`), el("div", { class: "tc-photos" }, ...photos.slice(0, 8).map((a) => {
    const b = el("button", { type: "button", "aria-label": "Open the photo" }, el("img", { src: `/api/gallery/thumb/${encodeURIComponent(a.id)}`, alt: "", loading: "lazy" }));
    b.addEventListener("click", async () => { calPopClose(); await openGallery(); gaOpen({ list: photos }, a.id); });
    return b;
  }))];
}

function tcMemos(ev, memos) {
  return memos.length ? [el("h3", { class: "lk-title" }, "Recorded during it"), ...memos.map((m) => {
    const thing = { kind: "memo", key: m.path, title: m.name, at: {} }, row = el("div", { class: "tc-person" }), name = el("button", { type: "button", class: "tc-name", dir: "auto" }, m.name);
    name.addEventListener("click", () => lkOpen(thing));
    const link = twButton("Link it", async () => {
      const made = await lkSend({ do: "add", a: lkEnd(lkEvent(ev)), b: thing });
      if (!made) return;
      row.remove();
      toast(`${m.name} is linked to ${ev.title || "the event"}.`, { label: "Undo", run: () => lkSend({ do: "remove", id: made.id }) });
    });
    row.append(name, link);
    return row;
  })] : null;
}
