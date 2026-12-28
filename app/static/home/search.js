// Search, for apps and actions, files and the web.
"use strict";

// ----------------------------------------------------------------- search

const ACTIONS = [
  { id: "settings", name: "Settings", keywords: "settings preferences options configure" },
  { id: "store", name: "App Store", keywords: "app store apps containers docker start stop restart delete install import manage" },
  { id: "usage", name: "Live Usage", keywords: "live usage cpu memory ram storage disk temperature stats monitor" },
  { id: "drawer", name: "All apps", keywords: "all apps drawer launchpad list every app alphabetical" },
  { id: "terminal", name: "Terminal", keywords: "terminal shell console ssh bash command line admin" },
  { id: "files", get name() { return computerName(); }, keywords: "files folders storage documents upload download trash desktop mailbox root computer finder explorer" },
  { id: "notepad", name: "Notepad", keywords: "notepad text editor edit write txt plain" },
  { id: "luna", name: "Luna", keywords: "luna notes markdown md obsidian vault wiki journal daily graph" },
  { id: "music", name: "Music", keywords: "music songs albums artists playlists radio player play listen lyrics spotify mp3" },
  { id: "gallery", name: "Gallery", keywords: "gallery photos pictures images videos albums people faces memories camera immich" },
  { id: "documents", name: "Documents", keywords: "documents papers paperless pdf scans letters bills invoices receipts contracts tags ocr" },
  { id: "calendar", name: "Calendar", keywords: "calendar events schedule agenda day week month meetings appointments radicale caldav" },
  { id: "tasks", name: "Tasks", keywords: "tasks todo to-do list kanban board projects vikunja due reminders checklist" },
  { id: "podcasts", name: "Podcasts", keywords: "podcasts audiobooks listen episodes chapters audiobookshelf abs" },
  { id: "books", name: "Books", keywords: "books read reading pdf epub ebook library novel" },
  { id: "videos", name: "Videos", keywords: "videos films movies shows series tv documentaries episodes watch jellyfin" },
  { id: "iptv", name: "Live TV", keywords: "live tv iptv channels television news sports m3u playlist watch stream" },
  { id: "phone", name: "Phone", keywords: "phone call dial keypad favorites recents number ring" },
  { id: "clock", name: "Clock", keywords: "clock alarm alarms timer timers stopwatch world clock time zone wake up" },
  { id: "contacts", name: "Contacts", keywords: "contacts people friends family address book phone email birthday crm monica" },
  { id: "calculator", name: "Calculator", keywords: "calculator calc maths math scientific graph casio fx-991ex fx-cg50 equation matrix" },
  { id: "voice-memos", name: "Voice Memos", keywords: "voice memos record recording recorder microphone audio dictaphone" },
  { id: "journal", name: "Journal", keywords: "journal diary dreams thoughts daily notes entry write day" },
  { id: "mail", name: "Mail", keywords: "mail email inbox messages letters imap purelymail icloud gmail" },
  { id: "news", name: "News", keywords: "news rss feeds feed reader articles miniflux blogs atom sites" },
  { id: "hass", name: "Home", keywords: "home smart home assistant lights rooms devices heating switches sensors camera" },
  { id: "desktop-mode", name: "Desktop mode or home screen", keywords: "desktop mode windows window manager floating side by side home screen switch" },
  { id: "welcome", name: "Welcome tour", keywords: "welcome tour intro introduction start first help guide find apps compose folders" },
  { id: "logout", name: "Log out", keywords: "log out sign out lock exit" },
];
let results = [];
let selected = 0;

function openSearch() {
  if ($("desktop").hidden) return;
  $("search").hidden = false;
  $("search-input").value = "";
  renderResults();
  $("search-input").focus();
}
function closeSearch() { $("search").hidden = true; }
function toggleSearch() { $("search").hidden ? openSearch() : closeSearch(); }

// Files whose names have every word you typed (the server's index of every
// place), asked for a moment after you stop typing.
const fileSearch = { q: "", items: [], timer: null };
function searchFilesSoon(q) {
  clearTimeout(fileSearch.timer);
  if (q.length < 2) return;
  fileSearch.timer = setTimeout(async () => {
    const { status, body } = await api(`/api/files/search?q=${encodeURIComponent(q)}`).catch(() => ({ status: 0 }));
    if (status !== 200 || $("search-input").value.trim().toLowerCase() !== q) return;
    Object.assign(fileSearch, { q, items: body.items || [], ready: body.ready !== false });
    renderResults(true);
  }, 180);
}

function renderResults(keepSelection = false) {
  const q = $("search-input").value.trim().toLowerCase();
  if (!keepSelection) searchFilesSoon(q);
  const apps = state.apps.filter((a) => a.genre !== "background" && (!q || a.name.toLowerCase().includes(q) || a.about.toLowerCase().includes(q)));
  const actions = q ? ACTIONS.filter((a) => (a.name.toLowerCase().includes(q) || a.keywords.includes(q))
    && (a.id !== "desktop-mode" || computerScreen()) && (a.id !== "terminal" || state.admin)) : [];
  const found = q.length >= 2 && fileSearch.q === q ? fileSearch.items : [];
  results = [...apps.map((app) => ({ type: "app", app })), ...settingsSearchResults(q),
    ...actions.map((action) => ({ type: "action", action })),
    ...found.map((file) => ({ type: "file", file })),
    // Just after adlerOS starts, its list of your files isn't made yet: say so.
    ...(q.length >= 2 && fileSearch.q === q && !fileSearch.ready ? [{ type: "note", text: "Still looking through your files (a few minutes after adlerOS starts)" }] : []),
    // Last: the web, for anything else (a phone has no search bar of its own).
    ...(q ? [{ type: "web", query: $("search-input").value.trim() }] : [])];
  const before = selected;
  selected = 0;
  const list = $("search-results");
  list.replaceChildren(...results.map((r, i) => {
    // Settings rows and the Settings / App Store actions wear their dock icons.
    const glyph = r.type === "setting" ? "settings"
      : { settings: "settings", store: "app-store", usage: "live-usage", drawer: "app-drawer" }[r.action?.id] || null;
    const icon = r.type === "app"
      ? el("span", { class: "result-icon" }, plateFor(r.app))
      : r.type === "file"
        ? el("span", { class: `result-icon action file-icon ${r.file.kind}` }, svg(FILE_ICONS[r.file.kind] || FILE_ICONS.file))
      : r.type === "web" || r.type === "note"
        ? el("span", { class: "result-icon action web" }, svg(["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"]))
      : glyph
        ? el("span", { class: "result-icon dock-glyph" }, el("img", { src: `/api/dock-icon/${glyph}`, alt: "" }))
        : el("span", { class: "result-icon action" }, svg(r.action?.id === "terminal" ? ["m4 17 6-6-6-6", "M12 19h8"]
          : r.action?.id === "files" ? ["M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"]
          : ["M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4", "m16 17 5-5-5-5", "M21 12H9"]));
    const name = r.type === "app" ? r.app.name : r.type === "setting" ? r.row.title : r.type === "file" ? r.file.name
      : r.type === "web" ? `Search the web for “${r.query}”` : r.type === "note" ? r.text : r.action.name;
    // A file: where it is (its folder, from its place's name).
    const hint = r.type === "app" ? (r.app.up ? "Open" : "Offline") : r.type === "setting" ? "Settings"
      : r.type === "file" ? fromLabel(r.file.path) || computerName()
      : r.type === "web" ? "Web" : r.type === "note" ? "Files" : "Action";
    const li = el("li", { role: "option", id: `result-${i}` }, icon, el("span", {}, name), el("span", { class: "hint" }, hint));
    li.addEventListener("pointermove", () => select(i));
    li.addEventListener("click", () => runResult(i));
    return li;
  }));
  select(keepSelection ? Math.min(before, results.length - 1) : 0);
}

function select(i) {
  selected = i;
  [...$("search-results").children].forEach((li, j) => li.setAttribute("aria-selected", String(j === i)));
  $("search-input").setAttribute("aria-activedescendant", results.length ? `result-${i}` : "");
  $(`result-${i}`)?.scrollIntoView({ block: "nearest" }); // the list scrolls: every app, then files
}

function runResult(i) {
  const r = results[i];
  if (!r || r.type === "note") return;
  closeSearch();
  if (r.type === "app") openApp(r.app);
  else if (r.type === "setting") openSettings(r.row.id);
  else if (r.type === "file") openEntry({ name: r.file.name, dir: r.file.dir, kind: r.file.kind, size: 0 }, r.file.path);
  else if (r.type === "web") webSearch(r.query);
  else if (r.action.id === "settings") openSettings();
  else if (r.action.id === "store") openStore();
  else if (r.action.id === "usage") openUsage();
  else if (r.action.id === "drawer") openDrawer();
  else if (r.action.id === "terminal") openTerminal();
  else if (r.action.id === "files") openFiles(filesHome());
  else if (r.action.id === "notepad") openNotepad();
  else if (r.action.id === "luna") openLuna();
  else if (r.action.id === "music") openMusic();
  else if (r.action.id === "gallery") openGallery();
  else if (r.action.id === "documents") openDocuments();
  else if (r.action.id === "calendar") openCalendar();
  else if (r.action.id === "tasks") openTasks();
  else if (r.action.id === "podcasts") openPodcasts();
  else if (r.action.id === "books") openBooks();
  else if (r.action.id === "videos") openVideos();
  else if (r.action.id === "contacts") openContacts();
  else if (r.action.id === "mail") openMail();
  else if (r.action.id === "news") openNews();
  else if (r.action.id === "hass") openHass();
  else if (r.action.id === "voice-memos") openVoiceMemos();
  else if (r.action.id === "journal") openJournal();
  else if (r.action.id === "calculator") openCalculator();
  else if (r.action.id === "iptv") openIptv();
  else if (r.action.id === "clock") openClock();
  else if (r.action.id === "phone") openPhone();
  else if (r.action.id === "desktop-mode") setDesktopMode(!desktopMode());
  else if (r.action.id === "welcome") openWelcome();
  else if (r.action.id === "logout") confirmLogout();
}

// Every web search (search's last result, the search bar, the widget) goes
// to the same address: Settings → Web search.
async function webSearch(query) {
  const url = state.searchUrl.replaceAll("{QUERY}", encodeURIComponent(query));
  if (!(await openInFirefox(url, "the search"))) window.open(url, "_blank", "noopener,noreferrer");
}
