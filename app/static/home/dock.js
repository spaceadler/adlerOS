// The dock with its fixed, built-in and pinned apps, keeping apps in it,
// and how it magnifies.
"use strict";

// ------------------------------------------------------------------- dock

// The helper's systemd unit: its name differs between the two kinds of install.
function helperUnit() { return state.mode === "standalone" ? "adleros-agent.path" : "homelab-agent.path"; }

function appById(id) {
  return state.apps.find((a) => a.id === id);
}

// The dock, like a Mac's: what you pin (your apps and adlerOS's own, in any
// order), then what's open that isn't pinned, a divider, and All apps, which
// always stays. adlerOS's icons come from /api/dock-icon, so ./icons can
// replace them. Clicking one whose window is open puts it away again.
const DOCK_FIXED = [
  { id: "app-drawer", label: "All apps", run: () => toggleDrawer() },
];
const DOCK_MAX_PINS = 16;
// adlerOS's own windows: pinned (and unpinned, moved about, put on the
// desktop) like any app.
// My Computer, named after you: "Sam's Computer" (Settings → Name).
function computerName() {
  const first = (state.name || "").trim().split(/\s+/)[0];
  return first ? `${first}'s Computer` : "My Computer";
}
// The name changed (or came in): everything that shows it.
function nameChanged() {
  if (typeof retitleFiles === "function") retitleFiles();
  layout(true);
  buildDock();
}

const BUILTIN_PINS = {
  "adleros:app-store": { name: "App Store", icon: "app-store", dock: "app-store", open: () => toggleStore() },
  "adleros:settings": { name: "Settings", icon: "settings", dock: "settings", open: () => toggleWindow("settings", () => openSettings()) },
  "adleros:live-usage": { name: "Live Usage", icon: "live-usage", dock: "live-usage", open: () => toggleUsage() },
  "adleros:files": { get name() { return computerName(); }, icon: "files", dock: "files", open: () => toggleFiles() },
  "adleros:terminal": { name: "Terminal", icon: "terminal", dock: "terminal", open: () => toggleTerminal() },
  "adleros:notepad": { name: "Notepad", icon: "notepad", dock: "notepad", open: () => openNotepad() },
  "adleros:luna": { name: "Luna", icon: "luna", dock: "luna", open: () => toggleLuna() },
  "adleros:music": { name: "Music", icon: "music", dock: "music", open: () => toggleMusic() },
  "adleros:podcasts": { name: "Podcasts", icon: "podcasts", dock: "podcasts", open: () => togglePodcasts() },
  "adleros:books": { name: "Books", icon: "books", dock: "books", open: () => toggleBooks() },
  "adleros:videos": { name: "Videos", icon: "videos", dock: "videos", open: () => toggleVideos() },
  "adleros:gallery": { name: "Gallery", icon: "gallery", dock: "gallery", open: () => toggleGallery() },
  "adleros:documents": { name: "Documents", icon: "documents", dock: "documents", open: () => toggleDocuments() },
  "adleros:calendar": { name: "Calendar", icon: "calendar", dock: "calendar", open: () => toggleCalendar() },
  "adleros:tasks": { name: "Tasks", icon: "tasks", dock: "tasks", open: () => toggleTasks() },
  "adleros:contacts": { name: "Contacts", icon: "contacts", dock: "contacts", open: () => toggleContacts() },
  "adleros:calculator": { name: "Calculator", icon: "calculator", dock: "calculator", open: () => toggleCalculator() },
  "adleros:voice-memos": { name: "Voice Memos", icon: "voice-memos", dock: "voice-memos", open: () => toggleVoiceMemos() },
  "adleros:journal": { name: "Journal", icon: "journal", dock: "journal", open: () => toggleJournal() },
  "adleros:mail": { name: "Mail", icon: "mail", dock: "mail", open: () => toggleMail() },
  "adleros:news": { name: "News", icon: "news", dock: "news", open: () => toggleNews() },
  "adleros:hass": { name: "Home", icon: "hass", dock: "hass", open: () => toggleHass() },
  "adleros:iptv": { name: "Live TV", icon: "iptv", dock: "iptv", open: () => toggleIptv() },
  "adleros:clock": { name: "Clock", icon: "clock", dock: "clock", open: () => toggleClock() },
  "adleros:today": { name: "Overview", icon: "today", dock: "today", open: () => toggleToday() },
  "adleros:places": { name: "Places", icon: "places", dock: "places", open: () => togglePlaces() },
  "adleros:time": { name: "Your Time", icon: "time", dock: "time", open: () => toggleTime() },
  "adleros:phone": { name: "Phone", icon: "phone", dock: "phone", open: () => togglePhone() },
};
// A pin: an installed app, or one of those.
const pinFor = (id) => appById(id) || (BUILTIN_PINS[id] && { id, builtin: BUILTIN_PINS[id] });
const PHONE_DOCK = 4;

// Phones in portrait get the iPhone-style layout (phone.js, ios.css).
function phoneLayout() { return document.body.classList.contains("phone"); }

function bounce(item) {
  item.classList.remove("bounce");
  void item.offsetWidth;
  item.classList.add("bounce");
  // Off again once it's done: a class left on hops again whenever the
  // item is put back in the dock.
  clearTimeout(item.bounceTimer);
  item.bounceTimer = setTimeout(() => item.classList.remove("bounce"), 450);
}

function fixedDockItem(item) {
  const src = `/api/dock-icon/${item.id}`;
  const button = el("button", { class: `dock-item${item.soon ? " soon" : ""}`, type: "button",
    "aria-label": item.label, "data-dock": item.id },
  el("img", { class: "glow", src, alt: "", draggable: "false" }),
  el("img", { src, alt: "", draggable: "false" }),
  el("span", { class: "dock-label material" }, item.label));
  button.addEventListener("click", () => {
    bounce(button);
    if (item.run) item.run();
    else toast(item.soon);
  });
  return button;
}

function builtinDockItem(pin) {
  const b = pin.builtin;
  const src = `/api/dock-icon/${b.icon}`;
  // A pin like an app's (dock-app): dragged about among them.
  const button = el("button", { class: "dock-item dock-app dock-builtin", type: "button", "aria-label": b.name,
    "data-app": pin.id, "data-dock": b.dock },
  el("img", { class: "glow", src, alt: "", draggable: "false" }),
  el("img", { src, alt: "", draggable: "false" }),
  el("span", { class: "dock-label material" }, b.name));
  button.addEventListener("click", () => {
    bounce(button);
    b.open();
  });
  return button;
}

function pinnedDockItem(app) {
  if (app.builtin) return builtinDockItem(app);
  const link = el("a", { class: `dock-item dock-app${app.up ? "" : " offline"}`, href: app.url || "#store", target: "_blank",
    rel: "noopener noreferrer", draggable: "false", "data-app": app.id,
    "aria-label": app.up ? app.name : `${app.name} (offline)` },
  el("span", { class: "dock-plate" }, plateFor(app)),
  el("span", { class: "dock-label material" }, app.up ? app.name : `${app.name} · Offline`));
  link.addEventListener("click", (e) => {
    bounce(link);
    if (opensHere(e, app)) {
      e.preventDefault();
      openApp(app);
    }
  });
  return link;
}

let dockKey = null;
const dockKeyFor = (pinned) => pinned.map((a) => `${a.id}:${a.icon}:${a.up}`).join(",");
function buildDock() {
  // Your pins, in your order (winDock adds what's open after them); then the
  // divider and All apps. The terminal shows only in admin mode (its pin
  // waits until then).
  let pinned = state.dock.map(pinFor).filter((p) => p && (p.id !== "adleros:terminal" || state.admin));
  const fixed = DOCK_FIXED;
  // A phone's dock holds four, like an iPhone's: All apps always, and the
  // first three pins.
  if (phoneLayout()) pinned = pinned.slice(0, PHONE_DOCK - fixed.length);
  // Rebuilt only when the pins, their icons or their status change.
  const key = `${dockKeyFor(pinned)}|${fixed.map((f) => f.id).join(",")}|${state.admin}`;
  if (key === dockKey) return;
  dockKey = key;
  $("dock").replaceChildren(...pinned.map(pinnedDockItem),
    ...(pinned.length && fixed.length && !phoneLayout() ? [el("span", { class: "dock-divider", "aria-hidden": "true" })] : []),
    ...fixed.map(fixedDockItem));
  markDockOpen("settings", isOpen("settings"));
  markDockOpen("app-store", isOpen("store"));
  markDockOpen("live-usage", isOpen("usage"));
  markDockOpen("app-drawer", drawerOpen());
  markDockOpen("files", isOpen("files"));
  markDockOpen("terminal", isOpen("terminal"));
  markDockOpen("luna", isOpen("luna"));
  markDockOpen("music", isOpen("music"));
  markDockOpen("podcasts", isOpen("podcasts"));
  markDockOpen("books", isOpen("books"));
  markDockOpen("videos", isOpen("videos"));
  markDockOpen("gallery", isOpen("gallery"));
  markDockOpen("documents", isOpen("documents"));
  markDockOpen("calendar", isOpen("calendar"));
  markDockOpen("tasks", isOpen("tasks"));
  markDockOpen("contacts", isOpen("contacts"));
  markDockOpen("mail", isOpen("mail"));
  markDockOpen("news", isOpen("news"));
  markDockOpen("hass", isOpen("hass"));
  markDockOpen("voice-memos", isOpen("voice-memos"));
  markDockOpen("journal", isOpen("journal"));
  markDockOpen("calculator", isOpen("calculator"));
  markDockOpen("iptv", isOpen("iptv"));
  markDockOpen("clock", isOpen("clock"));
  markDockOpen("phone", isOpen("phone"));
  markDockOpen("today", isOpen("today"));
  markDockOpen("time", isOpen("time"));
  markDockOpen("places", isOpen("places"));
  markDockOpen("notepad", [...pads.keys()].some((id) => isOpen(id)));
  winDock();
}

function isPinned(id) { return state.dock.includes(id); }

// Pins (or unpins) an app; `at`: where in the dock (dropped there), else the end.
async function setPinned(id, pinned, at) {
  const rest = state.dock.filter((a) => a !== id);
  let next = rest;
  if (pinned) next = at === undefined ? [...rest, id] : [...rest.slice(0, at), id, ...rest.slice(at)];
  if (next.length > DOCK_MAX_PINS) return toast(`The dock holds up to ${DOCK_MAX_PINS} apps.`);
  let result;
  try {
    result = await api("/api/settings", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ dock: next }),
    });
  } catch {
    return toast("Can't reach your homelab right now.");
  }
  if (result.status === 401) return showLock();
  if (result.status !== 200) return toast(result.body?.error || "Couldn't change the dock.");
  state.dock = next;
  buildDock();
  if (!$("settings").hidden) renderSide();
}

function dockDims() {
  // A phone's: four icons, the size of the apps above them, no magnifying.
  if (phoneLayout()) return { size: 60, zoomed: 60, pad: 14, gap: 0 };
  const base = window.innerWidth < 768 ? DOCK.mobile : DOCK.desktop;
  // Many pins on a narrow screen: shrink every icon so the dock still fits.
  const items = $("dock").querySelectorAll(".dock-item:not(.dock-leaving)").length;
  const gap = window.innerWidth < 768 ? 8 : 10;
  const divider = $("dock").querySelector(".dock-divider") ? 5 + gap : 0;
  // (A phone on its side: beside the bars down the left, windows.js LAND.)
  const rail = typeof landOn === "function" && landOn() ? LAND.rail + LAND.gap * 2 : 0;
  const room = window.innerWidth - rail - 16 - 24 - divider - gap * Math.max(0, items - 1);
  const size = Math.max(24, Math.min(base.size, Math.floor(room / Math.max(1, items))));
  return { size, zoomed: size + (base.zoomed - base.size) * (size / base.size), pad: base.pad, gap };
}

function sizeDock() {
  const d = dockDims();
  const root = document.documentElement.style;
  root.setProperty("--dock-h", `${d.size + d.pad * 2}px`);
  root.setProperty("--dock-pad", `${d.pad}px`);
  root.setProperty("--dock-base", `${d.size}px`);
  $("dock").style.gap = `${d.gap}px`;
  for (const item of $("dock").querySelectorAll(".dock-item")) item.style.setProperty("--size", `${d.size}px`);
}

// macOS-style magnification: each icon grows with the pointer's closeness.
function magnify(event) {
  if (event.pointerType !== "mouse" || phoneLayout()) return;
  const d = dockDims();
  for (const item of $("dock").querySelectorAll(".dock-item")) {
    const rect = item.getBoundingClientRect();
    const distance = Math.abs(event.clientX - (rect.left + rect.width / 2));
    const t = Math.max(0, 1 - distance / 150);
    item.style.setProperty("--size", `${d.size + (d.zoomed - d.size) * t}px`);
  }
}
