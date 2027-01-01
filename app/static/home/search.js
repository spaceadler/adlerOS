// Search, for apps and actions, files and the web.
"use strict";

// ----------------------------------------------------------------- search

// What isn't an app (adlerOS's own are drawer.js's BUILT_IN).
const ACTIONS = [
  { id: "drawer", name: "All apps", keywords: "all apps drawer launchpad list every app alphabetical", run: () => openDrawer() },
  { id: "desktop-mode", name: "Desktop mode or home screen", keywords: "desktop mode windows window manager floating side by side home screen switch", run: () => setDesktopMode(!desktopMode()) },
  { id: "week", name: "Your Week", keywords: "your week weekly review look back sunday plan", run: () => openWeek() },
  { id: "month", name: "Your Month", keywords: "your month monthly plan planned ahead overview calendar deadlines", run: () => openMonth() },
  { id: "links", name: "Links", keywords: "links connections connected related linked subjects course project", run: () => openLinks() },
  { id: "years", name: "This Day in other years", keywords: "on this day every year ago years memories look back growth grew", run: () => openYears() },
  { id: "year", name: "Your Year", keywords: "your year yearly months ahead plan look back", run: () => openYear() },
  { id: "wrapped", name: "Wrapped", keywords: "your year wrapped yearly review look back statistics top songs artists cards", run: () => openWrapped() },
  { id: "time", name: "Your Time", keywords: "your time screen time app usage statistics hours limits limit habits focus daily weekly monthly yearly", run: () => openTime() },
  { id: "welcome", name: "Welcome tour", keywords: "welcome tour intro introduction start first help guide find apps compose folders", run: () => openWelcome() },
  { id: "getting-started", name: "Getting started", keywords: "getting started checklist first steps todo try learn tour help guide", run: () => openGettingStarted() },
  { id: "logout", name: "Log out", keywords: "log out sign out lock exit", run: () => confirmLogout() },
];
let results = [];
let selected = 0;

function openSearch() {
  if ($("desktop").hidden) return;
  $("search").hidden = false;
  $("search-input").value = "";
  renderResults(true);
  $("search-input").focus();
}
function closeSearch() { $("search").hidden = true; }
function toggleSearch() { $("search").hidden ? openSearch() : closeSearch(); }

// Files whose names have every word you typed (the server's index of every
// place), and what's inside your apps, each asked by itself a moment after
// you stop typing. found: what each said of `q`.
const INSIDE = {
  events: { min: 2, wait: 250, icon: "calendar", kind: "Event", failed: "Calendar" }, tasks: { min: 2, wait: 250, icon: "tasks", kind: "Task", failed: "Tasks" },
  people: { min: 2, wait: 250, icon: "contacts", kind: "Contact", failed: "Contacts" }, notes: { min: 3, wait: 350, icon: "luna", kind: "Note", failed: "Luna" },
  trips: { min: 2, wait: 250, icon: "trips", kind: "Trip", failed: "Trips" }, places: { min: 3, wait: 350, icon: "places", kind: "Place", failed: "Places" },
  recipes: { min: 3, wait: 450, icon: "recipes", kind: "Recipe", failed: "Recipes" }, documents: { min: 3, wait: 600, icon: "documents", kind: "Document", failed: "Documents" },
  code: { min: 3, wait: 500, icon: "code", kind: "Repository", failed: "Code" }, torrents: { min: 3, wait: 500, icon: "torrents", kind: "Torrent", failed: "Torrents" },
  mail: { min: 3, wait: 700, icon: "mail", kind: "Email", failed: "Mail" }, // your mail servers do the looking: once you've really stopped
};
const looking = { q: "", found: {}, timers: [] };

function lookSoon(q) {
  looking.timers.forEach(clearTimeout);
  Object.assign(looking, { q, found: {}, timers: [] });
  const ask = (name, min, wait, path) => {
    if (q.length < min) return;
    looking.timers.push(setTimeout(async () => {
      const { status, body } = await api(path).catch(() => ({ status: 0 }));
      if (looking.q !== q || $("search").hidden) return;
      looking.found[name] = status === 200 ? body : { items: [], failed: status !== 404 };
      renderResults();
    }, wait));
  };
  const words = encodeURIComponent(q);
  ask("files", 2, 180, `/api/files/search?q=${words}`);
  const zone = encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC");
  for (const [name, { min, wait }] of Object.entries(INSIDE)) ask(name, min, wait, `/api/search/inside?in=${name}&q=${words}&tz=${zone}`);
}

// How well a name fits: it starts with what you typed, a word of it does, it
// has it, its description or keywords do. null: not at all.
function searchFit(q, name, more = "") {
  const n = name.toLowerCase();
  if (n.startsWith(q)) return 0;
  if (n.split(/[^\p{L}\p{N}]+/u).some((w) => w.startsWith(q))) return 1;
  if (n.includes(q)) return 2;
  return ` ${more.toLowerCase()}`.includes(` ${q}`) ? 3 : null;
}

// Every app, adlerOS's own and the installed ones, the best fit first.
function searchApps(q) {
  const own = builtIns().map((b) => ({ type: "own", key: `own:${b.id}`, name: b.name, own: b, fit: q ? searchFit(q, b.name, b.keywords) : 0 }));
  const apps = state.apps.filter((a) => a.genre !== "background")
    .map((app) => ({ type: "app", key: `app:${app.id}`, name: app.name, app, fit: q ? searchFit(q, app.name, app.about) ?? (app.about.toLowerCase().includes(q) ? 4 : null) : 0 }));
  return [...own, ...apps].filter((r) => r.fit !== null).sort((a, b) => a.fit - b.fit);
}

const searchDay = (iso) => {
  const d = new Date(iso.length === 10 ? `${iso}T00:00` : iso);
  return d.toLocaleDateString([], { weekday: "short", day: "numeric", month: "short", ...(d.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) });
};

// A line for each thing found inside an app: its name, and what tells it apart.
function searchInside(name) {
  const got = looking.found[name];
  if (!got) return [];
  if (got.failed) return [{ type: "note", key: `note:${name}`, text: `${INSIDE[name].failed} couldn't be searched right now`, from: INSIDE[name].failed }];
  const time = (e) => (e.allDay ? "" : `, ${new Date(e.start).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`);
  const says = {
    events: (e) => [e.title || "(No title)", [`${searchDay(e.start)}${time(e)}`, e.location].filter(Boolean).join(" · "), e.id],
    tasks: (t) => [t.title, t.due ? `Due ${searchDay(t.due)}` : "", t.id],
    people: (p) => [p.name, p.about, p.id],
    notes: (n) => [n.path.split("/").pop().replace(/\.md$/i, ""), n.line, n.path],
    mail: (m) => [m.subject || "(no subject)", `${m.kind === "sent" ? `To ${m.to[0]?.name || m.to[0]?.email || "?"}` : m.from[0]?.name || m.from[0]?.email || "?"}${m.date ? ` · ${searchDay(new Date(m.date * 1000).toISOString())}` : ""}`, `${m.account} ${m.folder} ${m.uid}`],
  }[name] || ((t) => [t.title, name === "trips" ? tpDates({ from: t.sub.slice(0, 10), to: t.sub.slice(-10) }) : t.sub, t.key]);
  return got.items.map((item) => { const [title, sub, id] = says(item); return { type: "inside", in: name, key: `${name}:${id}`, name: title, sub, item }; });
}

const SEARCH_ICONS = { web: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"], action: ["M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4", "m16 17 5-5-5-5", "M21 12H9"] };

// How each kind of result looks: its icon, and the word at its end.
function searchLooks(r) {
  const drawn = (id) => el("span", { class: "result-icon dock-glyph" }, el("img", { src: `/api/dock-icon/${id}`, alt: "" }));
  const line = (cls, paths) => el("span", { class: `result-icon action ${cls}` }, svg(paths));
  switch (r.type) {
    case "own": return [drawn(r.own.id), "adlerOS"];
    case "app": return [el("span", { class: "result-icon" }, plateFor(r.app)), r.app.up ? "Open" : "Offline"];
    case "setting": return [drawn("settings"), "Settings"];
    case "action": return [r.action.id === "drawer" ? drawn("app-drawer") : line("", SEARCH_ICONS.action), "Action"];
    case "inside": return [drawn(INSIDE[r.in].icon), INSIDE[r.in].kind];
    // A file: where it is (its folder, from its place's name).
    case "file": return [line(`file-icon ${r.file.kind}`, FILE_ICONS[r.file.kind] || FILE_ICONS.file), fromLabel(r.file.path) || computerName()];
    case "web": return [line("web", SEARCH_ICONS.web), "Web"];
    default: return [line("web", SEARCH_ICONS.web), r.from];
  }
}

// typed: what's in the box changed (else more of the answers came in, and
// the one you're on stays picked).
function renderResults(typed = false) {
  const said = $("search-input").value.trim(), q = said.toLowerCase();
  if (typed) lookSoon(q);
  const files = looking.found.files;
  const notes = searchInside("notes");
  const known = new Set(notes.map((n) => n.item?.path)); // a note once, not as a file too
  results = [...searchApps(q),
    ...(q ? ACTIONS.filter((a) => searchFit(q, a.name, a.keywords) !== null && (a.id !== "desktop-mode" || computerScreen())) : [])
      .map((action) => ({ type: "action", key: `action:${action.id}`, name: action.name, action })),
    ...settingsSearchResults(q).map((r) => ({ ...r, key: `setting:${r.row.id}`, name: r.row.title })),
    ...["people", "events", "tasks"].flatMap(searchInside), ...["trips", "places"].flatMap(searchInside), ...notes, ...["recipes", "documents", "code", "torrents", "mail"].flatMap(searchInside),
    ...(files?.items || []).filter((f) => !known.has(f.path)).map((file) => ({ type: "file", key: `file:${file.path}`, name: file.name, file })),
    // Just after adlerOS starts, its list of your files isn't made yet: say so.
    ...(files?.ready === false ? [{ type: "note", key: "note:files", text: "Still looking through your files (a few minutes after adlerOS starts)", from: "Files" }] : []),
    // Last: the web, for anything else (a phone has no search bar of its own).
    ...(q ? [{ type: "web", key: "web", name: `Search the web for “${said}”`, query: said }] : [])];
  const on = typed ? null : selectedKey;
  $("search-results").replaceChildren(...results.map((r, i) => {
    const [icon, hint] = searchLooks(r);
    const li = el("li", { role: "option", id: `result-${i}` }, icon,
      el("span", { class: "result-name", dir: "auto" }, r.name || r.text, r.sub ? el("small", { dir: "auto" }, r.sub) : ""), el("span", { class: "hint" }, hint));
    li.addEventListener("pointermove", () => { if (selected !== i) select(i, true); });
    li.addEventListener("click", () => runResult(i));
    return li;
  }));
  const at = results.findIndex((r) => r.key === on);
  // Only one you moved to is held on to: else the best one stays picked.
  select(at > 0 && selectedByYou ? at : 0, at > 0 && selectedByYou);
}

let selectedKey = null, selectedByYou = false;
function select(i, byYou = false) {
  selected = i;
  selectedKey = results[i]?.key || null;
  selectedByYou = byYou;
  [...$("search-results").children].forEach((li, j) => li.setAttribute("aria-selected", String(j === i)));
  $("search-input").setAttribute("aria-activedescendant", results.length ? `result-${i}` : "");
  $(`result-${i}`)?.scrollIntoView({ block: "nearest" }); // the list scrolls: every app, then files
}

function runResult(i) {
  const r = results[i];
  if (!r || r.type === "note") return;
  closeSearch();
  if (r.type === "app") openApp(r.app);
  else if (r.type === "own") r.own.open();
  else if (r.type === "setting") openSettings(r.row.id);
  else if (r.type === "file") openEntry({ name: r.file.name, dir: r.file.dir, kind: r.file.kind, size: 0 }, r.file.path);
  else if (r.type === "web") webSearch(r.query);
  else if (r.type === "action") r.action.run();
  else openInside(r.in, r.item);
}

// The very thing, in its app.
function openInside(where, item) {
  if (where === "events") calGoTo(item);
  else if (where === "tasks") tkGoTo(item);
  else if (where === "people") ctGoTo(item.id);
  else if (where === "notes") openLuna(item.path);
  else if (where === "mail") mlGoTo(item);
  else if (where === "recipes") openRecipes({ slug: item.key });
  else lkOpen(item);
}

// Every web search (search's last result, the search bar, the widget) goes
// to the same address: Settings → Web search. Or to Web, once you say so.
async function webSearch(query) {
  if (state.webHere) return openWeb({ q: query });
  const url = state.searchUrl.replaceAll("{QUERY}", encodeURIComponent(query));
  if (!(await openInFirefox(url, "the search"))) window.open(url, "_blank", "noopener,noreferrer");
}
