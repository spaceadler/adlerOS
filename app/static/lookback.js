// Looking back: beside a journal entry, a photo, a memo, a paper, a day in
// Calendar and when you met someone, what your apps have from that day
// (photos, places, events, tasks you finished, what you listened to and
// watched, voice memos, calculations, what your home did, your code, meals,
// torrents and the rest); and
// Your Week, the same for a week, with what's coming and still to plan. Only
// shown: nothing is written into your journal. A locked part of the journal
// doesn't show it.
// Uses $, el, svg, api, toast, openWindow, closeWindow, registerWindow,
// tdLine, tdEvents, tdYmd, tdTime, tdDays, tdSay, lkRow, lkZone, ytLong, ytLines,
// calGoTo, tkGoTo, plDialog, gaOpen, openGallery, rdMemo, cuAgain, cuSays, openHass,
// openIptv, openCode, winLoad, winSave, moMany, bytes, YR_DID, yrIsos, RP_MEALS
// and the apps' open….
"use strict";

const LB_KEY = "adleros.lookback"; // whether a day's look-back is open, on this device
const LB_ICONS = { left: ["m15 6-6 6 6 6"], right: ["m9 6 6 6-6 6"], close: ["M18 6 6 18", "M6 6l12 12"] };
const lb = { monday: null, ask: 0 };

// Your chats have an address of their own, since an AI may ask for the rest.
const lbPath = (part, from, to) => (part === "chats" ? `/api/chats/days?${new URLSearchParams({ from, to })}` : `/api/lookback?${new URLSearchParams({ part, from, to, tz: lkZone() })}`);
const lbAsk = async (part, from, to) => { const { status, body } = await api(lbPath(part, from, to)).catch(() => ({ status: 0 })); return status === 200 ? body : status === 409 ? null : undefined; };
const lbDay = (at) => new Date(at).toLocaleDateString([], { weekday: "short" });

const lbAt = (at, week) => { const d = new Date(at * 1000); return [week && lbDay(d), tdTime(d)].filter(Boolean).join(" "); };
const LB_DID = { door: "Opened", window: "Opened", cover: "Opened", valve: "Opened", lock: "Unlocked", media_player: "Played", vacuum: "Cleaned", lawn_mower: "Mowed" }; // the rest went on

// Each part: its title and rows, or null when there's nothing. week: with
// the day beside each.
const LB_WITH = { photos: "in photos", events: "at an event", calls: "on the phone", together: "together" };
const LB_PARTS = {
  trips: (got) => got.items.length && ["On a trip", ...got.items.map((t) => tdLine({ title: t.title, sub: tpDates(t), run: () => openTrips({ id: t.id }) }))],
  people: (got, week) => got.total && [`Who you were with (${got.total})`, ...got.items.slice(0, 10).map((p) => tdLine({ title: p.name, sub: p.how.map((h) => LB_WITH[h]).join(", ").replace(/^./, (c) => c.toUpperCase()), side: week ? moMany(p.days, "day") : "", run: () => (p.id == null ? openGallery() : ctGoTo(p.id)) }))],
  photos: (got) => got.items.length && [`Photos (${got.total})`, el("div", { class: "ct-photos" }, ...got.items.map((a) => {
    const b = el("button", { type: "button", "aria-label": `Photo, ${new Date(a.localDateTime || a.fileCreatedAt).toLocaleString([], { weekday: "long", hour: "2-digit", minute: "2-digit" })}` }, el("img", { src: `/api/gallery/thumb/${a.id}`, alt: "", loading: "lazy" }));
    b.addEventListener("click", async () => { await openGallery(); gaOpen({ list: got.items }, a.id); });
    return b;
  }))],
  places: (got) => got.items.length && ["Places", ...got.items.slice(0, 12).map((p) => tdLine({ title: p.name, sub: p.name.includes(p.town) ? "" : p.town, side: ytLong(p.minutes * 60), run: () => openPlaces({ place: p.id }) }))],
  events: (got, week) => got.items.length && ["Events", ...tdEvents(got.items, (e) => tdLine({ title: e.title || "(No title)", sub: e.location || "", side: [week && lbDay(e.allDay ? `${e.start}T00:00` : e.start), e.allDay ? !week && "All day" : tdTime(new Date(e.start))].filter(Boolean).join(" "), of: lkEvent(e), run: () => calGoTo(e) }), week ? 40 : 20)],
  tasks: (got, week) => got.items.length && [`Finished (${got.items.length})`, ...got.items.slice(0, 40).map((t) => tdLine({ title: t.title, side: week ? lbDay(t.doneAt) : "", mark: el("i", { class: "lb-tick", "aria-hidden": "true" }, "✓"), of: lkTask(t), run: () => tkGoTo(t) }))],
  heard: (got) => got.items.length && ["Listened and watched", ...(got.songs > 3 ? [el("p", { class: "lb-words" }, `${got.songs} songs${got.artist ? `, mostly ${got.artist}` : ""}. ${ytLong(got.seconds)} in all.`)] : []),
    ...got.items.slice(0, 6).map((p) => tdLine({ title: p.kind === "podcast" && p.of ? p.of : p.title, sub: p.by || (p.kind === "video" ? p.of : ""), side: ytLong(p.seconds), run: { song: () => openMusic(), station: () => openMusic(), podcast: () => openPodcasts(), book: () => openBooks(), video: () => openVideos() }[p.kind] }))],
  calls: (got, week) => got.total && [`Calls (${got.total})`, ...got.items.slice(-10).map((c) => tdLine({ title: c.name, sub: [c.them ? "Called you" : "You called", c.text].filter(Boolean).join(" · "), side: c.at ? lbAt(c.at, week) : week ? lbDay(`${c.day}T00:00`) : "", run: () => (c.person == null ? openPhone("recents") : ctGoTo(c.person)) }))],
  chats: (got) => got.total && [`Messages (${got.total.toLocaleString()})`, ...got.items.slice(0, 10).map(cwLine)],
  videos: (got) => got.items.length && ["Watched", ...got.items.slice(0, 8).map((v) => tdLine({ title: v.title, sub: v.kind === "series" ? moMany(v.times, "episode") : "", run: () => openVideos() }))],
  tv: (got) => got.items.length && ["Live TV", ...got.items.slice(0, 6).map((c) => tdLine({ title: c.title, sub: c.times > 1 ? `${c.times} times` : "", side: ytLong(c.seconds), run: () => openIptv() }))],
  memos: (got, week) => got.items.length && [`Voice memos (${got.total})`, ...got.items.slice(0, 12).map((m) => tdLine({ title: m.name, side: lbAt(m.at, week), run: () => rdMemo(m.path) }))],
  calculator: (got, week) => got.items.length && [`Calculated (${got.total})`, ...got.items.slice(0, 8).map((c) => tdLine({ title: cuSays(c.text, c.said), sub: c.times > 1 ? `${c.times} times` : "", side: lbAt(c.at, week), run: () => cuAgain(c) }))],
  home: (got) => got.items.length && ["At home", ...got.items.slice(0, 6).map((d) => tdLine({ title: d.name, sub: `${LB_DID[d.kind] || "On"} ${d.times === 1 ? "once" : `${d.times} times`}`, side: d.seconds >= 60 ? ytLong(d.seconds) : "", run: () => openHass() }))],
  code: (got, week) => (got.items.length || got.did.length) && [got.total ? `Code (${moMany(got.total, "commit")})` : "Code",
    ...got.did.slice(-8).map((d) => tdLine({ title: d.kind === "repo" ? d.repo : d.title || d.repo, sub: d.kind === "repo" ? YR_DID.repo[0] : `${YR_DID[d.kind][0]}, ${d.repo}`, side: lbAt(new Date(d.at) / 1000, week), run: () => openCode({ repo: d.repo, n: d.n || 0 }) })),
    ...got.items.slice(0, 12).map((c) => tdLine({ title: c.title, sub: c.repo, side: lbAt(new Date(c.at) / 1000, week), run: () => openCode({ repo: c.repo, sha: c.sha }) }))],
  journal: (got, week) => got.entries && ["Journal", tdLine({ title: week ? `${moMany(got.entries, "entry", "entries")} on ${moMany(got.days, "day")}` : moMany(got.entries, "entry", "entries"), sub: got.parts.map(([name]) => name).join(", "), side: moMany(got.words, "word"), run: () => openJournal() })],
  notes: (got, week) => got.total && [`Ticked off in your notes (${got.total})`, ...got.items.slice(-12).map((t) => tdLine({ title: t.title, side: week ? lbDay(`${t.day}T00:00`) : "", mark: el("i", { class: "lb-tick", "aria-hidden": "true" }, "✓"), run: () => openLuna() }))],
  recipes: (got, week) => (got.items.length || got.plan.length) && ["Cooked and planned", ...got.items.map((r) => tdLine({ title: r.title, sub: "Cooked", side: week ? lbDay(`${r.day}T00:00`) : "", run: () => openRecipes({ slug: r.slug }) })),
    ...got.plan.filter((p) => !got.items.some((r) => r.slug === p.slug && r.day === p.day)).slice(0, 14).map((p) => tdLine({ title: p.title, sub: RP_MEALS[p.meal] || "Planned", side: week ? lbDay(`${p.day}T00:00`) : "", run: () => openRecipes(p.slug ? { slug: p.slug } : { view: "week" }) }))],
  books: (got) => got.total && ["Books you finished", ...got.books.map(([title, by]) => tdLine({ title, sub: by, run: () => openBooks() }))],
  mail: (got) => (got.sent || got.got) && ["Mail", tdLine({ title: `${moMany(got.sent, "email")} written`, sub: got.to.length ? `Mostly to ${got.to.slice(0, 2).map(([who]) => who).join(" and ")}` : "", side: `${got.got.toLocaleString()} came in`, run: () => openMail() })],
  news: (got) => got.total && [`News (${got.total} read)`, ...got.feeds.slice(0, 4).map(([name, n]) => tdLine({ title: name, side: String(n), run: () => openNews() }))],
  documents: (got) => got.total && ["Documents", tdLine({ title: `${moMany(got.total, "document")} came in`, sub: got.from.slice(0, 3).map(([who]) => who).join(", "), run: () => openDocuments() })],
  torrents: (got) => got.total && ["Torrents", tdLine({ title: yrIsos(got.total), sub: bytes(got.size), run: () => openTorrents() })],
  synced: (got) => got.total && ["Synced", ...got.folders.slice(0, 4).map(([name, n]) => tdLine({ title: name, side: moMany(n, "file"), run: () => openSync() })), ...(got.devices.length > 1 ? [el("p", { class: "lb-words" }, `Most came from ${got.devices[0][0]}.`)] : [])],
  mood: (got) => got.total && ["Mood", ...got.values.map(([name, emoji, n, uom, math, max]) => tdLine({ title: `${emoji} ${name}`.trim(), side: feSays({ type: uom === "timer" ? "timer" : math === "mean" && max ? "range" : "value", uom, max }, n), run: () => openMood() })), ...got.items.slice(0, 4).map((e) => el("p", { class: "lb-words", dir: "auto" }, e.text))],
  time: (got, week, from) => got.seconds >= 300 && [`In adlerOS (${ytLong(got.seconds)})`, ...ytLines(got.apps, week ? 5 : 3, { span: !week ? "day" : got.days > 7 ? "month" : "week", at: from })],
};

// Fills a box with the parts as they come. Gives how many had something.
// quiet: says nothing when none had.
async function lbFill(box, from, to, week, none = "", parts = Object.keys(LB_PARTS), quiet = false) {
  const slots = Object.fromEntries(parts.map((p) => [p, el("section", { class: "td-part", hidden: "" })]));
  box.replaceChildren(...Object.values(slots));
  const got = await Promise.all(parts.map(async (part) => {
    const body = await lbAsk(part, from, to), made = body && LB_PARTS[part](body, week, from);
    if (made) { slots[part].append(el("h2", { class: "lb-title" }, made[0]), ...made.slice(1)); slots[part].hidden = false; }
    return [part, body, Boolean(made)];
  }));
  const many = got.filter(([, , any]) => any).length;
  if (quiet) return many;
  if (!many) box.append(el("p", { class: "td-none" }, none || (week ? "Your apps have nothing from that week." : "Your apps have nothing from that day.")));
  if (got.some(([part, body]) => part === "places" && body === null)) lbOfferPlaces(box);
  return many;
}

// ------------------------------------------------- beside a journal entry

// o: the open entry (journal.js). Null for a locked part's, and a month's.
function lbBeside(o) {
  if (o.locked || o.sealed || o.part.lock || o.part.monthly) return null;
  return lbThatDay(o.date, { title: o.date === tdYmd(new Date()) ? "What today was, from your apps" : "What this day was, from your apps", skip: ["journal"], keep: "open" });
}

// A day from your other apps, folded away until you open it: beside a journal
// entry, a photo, a memo, a paper, a day in Calendar, and when you met someone.
// skip: the parts the page has already. keep: the name it's remembered by, open
// or not, on this device. Null for a day that's still to come.
function lbThatDay(day, { title = "That day, from your apps", skip = [], keep = "" } = {}) {
  if (!/^\d{4}-\d\d-\d\d$/.test(day || "") || day > tdYmd(new Date())) return null;
  const inside = el("div", { class: "lb-parts" }), box = el("details", { class: "lb-day" }, el("summary", {}, title), inside);
  let asked = false;
  const fill = () => { if (box.open && !asked) { asked = true; lbFill(inside, day, day, false, skip.length ? "Your other apps have nothing from that day." : "", Object.keys(LB_PARTS).filter((p) => !skip.includes(p))); } };
  box.addEventListener("toggle", () => { if (keep) winSave(LB_KEY, { ...winLoad(LB_KEY, {}), [keep]: box.open }); fill(); });
  // Enter and Space are its own, not the app's around it (a player, a photo's keys).
  box.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") e.stopPropagation(); });
  if (keep && winLoad(LB_KEY, {})[keep]) { box.open = true; fill(); }
  return box;
}

// --------------------------------------------------------- your week

const lbMonday = (d) => { const m = new Date(d.getFullYear(), d.getMonth(), d.getDate()); m.setDate(m.getDate() - ((m.getDay() - CAL_FIRST + 7) % 7)); return m; }; // the first day of its week, as Calendar has it
const lbPlus = (d, n) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);

function openWeek() {
  lb.monday = lbMonday(new Date()); // the week you're in
  tdTab("week");
  lbWeek();
}

async function lbWeek() {
  const ask = ++lb.ask, from = lb.monday, to = lbPlus(from, 6), now = new Date(), day = (d) => d.toLocaleDateString([], { day: "numeric", month: "long" });
  const nav = (label, icon, off, n) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label, ...(off ? { disabled: "" } : {}) }, svg(icon)); b.addEventListener("click", () => { lb.monday = lbPlus(lb.monday, n); lbWeek(); }); return b; };
  const was = el("div", { class: "td-parts lb-week" }), next = el("div", { class: "td-parts lb-week" }), latest = lbPlus(from, 7) > now;
  $("lb-main").replaceChildren(el("header", { class: "td-head" }, el("div", {}, el("p", {}, `${day(from)} – ${day(to)}`), el("h1", {}, "Your Week")), nav("The week before", LB_ICONS.left, false, -7), nav("The week after", LB_ICONS.right, latest, 7)),
    ...(latest ? [el("h2", { class: "lb-next" }, "So far")] : []), was, ...(latest ? [el("h2", { class: "lb-next" }, "What's coming"), next] : []));
  // This week up to today: from tomorrow on it's in what's coming.
  lbFill(was, tdYmd(from), tdYmd(latest ? now : to), true, latest ? "Your apps have nothing from this week yet." : "");
  if (latest) lbComing(next, ask);
}

// The next seven days: what's on, whose birthday it is, and what's due with
// no time for it yet, each with a button to find some.
async function lbComing(box, ask) {
  const zone = lkZone(), get = async (path) => { const { status, body } = await api(path).catch(() => ({ status: 0 })); return status === 200 ? body : null; };
  const [events, todo, tasks, birthdays] = await Promise.all([get(`/api/calendar/events?${new URLSearchParams({ from: tdYmd(tdDays(1)), to: tdYmd(tdDays(7)), tz: zone })}`), get(`/api/calendar/todo?${new URLSearchParams({ until: tdYmd(tdDays(8)), tz: zone })}`),
    get(`/api/tasks/due?${new URLSearchParams({ until: tdYmd(tdDays(8)), tz: zone })}`), get(`/api/today/birthdays?tz=${encodeURIComponent(zone)}`)]);
  if (ask !== lb.ask) return;
  const card = (title, rows) => (rows.length ? [el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, title), ...rows)] : []);
  const on = (events?.events || []).filter((e) => !(e.href || "").includes("/adleros-birthdays/"));
  const due = (todo?.tasks || tasks?.tasks || []), now = new Date(), open = due.filter((t) => !(t.planned && new Date(t.planned) > now));
  const row = (t) => {
    const plan = el("button", { type: "button", class: "chip-button" }, "Plan it"), late = tdYmd(new Date(t.due)) < tdYmd(now);
    plan.addEventListener("click", () => plDialog(t));
    return el("div", { class: "lb-plan" }, tdLine({ title: t.title, sub: `${late ? "Was due" : "Due"} ${new Date(t.due).toLocaleDateString([], { weekday: "long", ...(late ? { day: "numeric", month: "short" } : {}) })}`, cls: late ? "late" : "", of: lkTask(t), run: () => tkGoTo(t) }), plan);
  };
  const cards = [...card(`No time for it yet (${open.length})`, open.slice(0, 12).map(row)),
    ...card("Calendar", tdEvents(on, (e) => tdLine({ title: e.title || "(No title)", sub: e.location || "", side: `${lbDay(e.allDay ? `${e.start}T00:00` : e.start)}${e.allDay ? "" : ` ${tdTime(new Date(e.start))}`}`, of: lkEvent(e), run: () => calGoTo(e) }), 20)),
    ...card("Birthdays", (birthdays?.items || []).map((b) => tdLine({ title: b.name, sub: b.age ? `Turning ${b.age}` : "", side: lbDay(`${b.day}T00:00`), of: lkPerson(b), run: () => ctGoTo(b.id) })))];
  box.replaceChildren(...(cards.length ? cards : [el("p", { class: "td-none" }, "Nothing planned and nothing due in the next seven days.")]));
}

// ------------------------------------------------------- Dawarich's key

async function lbOfferPlaces(box) {
  const { body } = await api("/api/places/status").catch(() => ({}));
  if (body?.error !== "nokey") return; // not installed: nothing to say
  const b = el("button", { type: "button", class: "lk-add" }, "Connect Dawarich to see where you were");
  b.addEventListener("click", lbConnect);
  box.append(b);
}

function lbConnect() {
  const input = el("input", { class: "field-input wide-input", type: "password", placeholder: "API key", autocomplete: "off", spellcheck: "false", "aria-label": "Dawarich's API key" });
  const go = el("button", { type: "submit", class: "button-primary wide" }, "Connect"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel"), error = el("p", { class: "error", role: "alert" });
  cancel.addEventListener("click", closeModal);
  const form = el("form", {}, input, error, el("div", { class: "dialog-actions" }, cancel, go));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (go.disabled || !input.value.trim()) return input.focus();
    go.disabled = true;
    const { status, body } = await api("/api/places/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: input.value.trim() }) }).catch(() => ({ status: 0 }));
    go.disabled = false;
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return; }
    closeModal();
    toast("Dawarich is connected.");
    if (tdOn("week")) lbWeek();
    if (isOpen("places")) wrLoad();
  });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Connect Dawarich" }, el("h2", {}, "Connect Dawarich"), el("p", {}, "Dawarich keeps where you've been, on your own machine. Its API key is in Dawarich under Account. adlerOS makes your days and places from it, and uses where you are for when to leave for an event."), form));
  input.focus();
}
