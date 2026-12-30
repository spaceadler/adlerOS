// Settings: a window over the desktop, after umbrelOS's settings sheet.
// The rows come from settings-catalog.json; anything that changes the
// machine is an action from scripts/agent/actions.json, carried out by the
// homelab helper on the host while this page shows its progress.
// Uses $, el, svg, api, toast and state from home/.
"use strict";

// Line icons for rows, by the names settings-catalog.json uses.
const ICONS = {
  bell: ["M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9", "M10.3 21a1.94 1.94 0 0 0 3.4 0"],
  music: ["M9 18V5l12-2v13", "M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6z", "M18 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"],
  user: ["M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2", "M12 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8z"],
  key: ["M2.6 18.4 9 12", "M7.5 21.5a4.5 4.5 0 1 1 0-9 4.5 4.5 0 0 1 0 9z", "m21 2-9.6 9.6", "m15.5 7.5 3 3L22 7l-3-3"],
  image: ["M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z", "m21 15-5-5L5 21", "M9 10a2 2 0 1 0 0-4 2 2 0 0 0 0 4z"],
  windows: ["M3 4h11v9H3z", "M3 7h11", "M10 11h11v9H10z", "M10 14h11"],
  keyboard: ["M3 6h18v12H3z", "M7 10h.01", "M11 10h.01", "M15 10h.01", "M8 14h8"],
  compass: ["M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18z", "m15.5 8.5-2 5-5 2 2-5z"],
  globe: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M2 12h20", "M12 2a15 15 0 0 1 0 20 15 15 0 0 1 0-20z"],
  clock: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 6v6l4 2"],
  lock: ["M7 11h10a2 2 0 0 1 2 2v6a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2v-6a2 2 0 0 1 2-2z", "M8 11V7a4 4 0 0 1 8 0v4"],
  network: ["M5 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "M19 7a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "M12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "M5 21a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "M19 21a2 2 0 1 0 0-4 2 2 0 0 0 0 4z", "m6.5 6.5 4 4", "m17.5 6.5-4 4", "m6.5 17.5 4-4", "m17.5 17.5-4-4"],
  drive: ["M22 12H2", "M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z", "M6 16h.01", "M10 16h.01"],
  archive: ["M3 4h18v4H3z", "M5 8v11a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8", "M10 12h4"],
  download: ["M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4", "m7 10 5 5 5-5", "M12 15V3"],
  cpu: ["M7 5h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z", "M9 9h6v6H9z", "M9 2v3", "M15 2v3", "M9 19v3", "M15 19v3", "M2 9h3", "M2 15h3", "M19 9h3", "M19 15h3"],
  restart: ["M3 12a9 9 0 1 0 3-6.7L3 8", "M3 3v5h5"],
  power: ["M12 2v10", "M18.4 6.6a9 9 0 1 1-12.8 0"],
  search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"],
  shield: ["M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", "m9 12 2 2 4-4"],
  terminal: ["m4 17 6-6-6-6", "M12 19h8"],
  link: ["M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1", "M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"],
  monitor: ["M3 4h18v12H3z", "M8 20h8", "M12 16v4"],
};

// What an "open" row opens.
// What turning a device-switch row on or off does, beyond keeping it.
const SWITCHES = { "adleros.osNotes": (on) => setOsNotes(on), "adleros.menuLyrics": (on) => setMenuLyrics(on), "adleros.dockHide": (on) => setDockHide(on) };
const CHOICES = { "adleros.landStyle": (v) => setLandStyle(v) };
const OPENERS = { terminal: () => openTerminal(), welcome: () => { closeSettings(); openWelcome(); }, keyboard: () => keyboardHelp() };

// Named read-only values for "info" rows.
const FORMATTERS = {
  https: (d) => (d.config.URL_SCHEME === "https" ? "On for every app" : "Vaultwarden only, via Tailscale"),
  device: (d) => [d.device.model, d.device.os].filter(Boolean).join("\n") || d.device.hostname, // a line each
  processor: (d) => [d.device.model, d.device.cpus && `${d.device.cpus} cores`, d.device.arch].filter(Boolean).join(" · ") || "–",
  system: (d) => [d.device.os, d.device.kernel && `Linux ${d.device.kernel}`].filter(Boolean).join("\n") || "–", // a line each
  hostname: (d) => d.device.hostname || "–",
  uptime: (d) => duration(d.device.uptime),
  load: (d) => (d.device.load == null ? "–" : `${d.device.load.toFixed(2)} (1 min)${d.device.cpus ? `, ${Math.round((100 * d.device.load) / d.device.cpus)}% of the cores` : ""}`),
  memory: (d) => (d.device.memory ? `${bytes(d.device.memory.used)} of ${bytes(d.device.memory.total)} (${Math.round((100 * d.device.memory.used) / d.device.memory.total)}%)` : "–"),
  disk: (d) => (d.device.disk ? `${bytes(d.device.disk.total - d.device.disk.used)} free of ${bytes(d.device.disk.total)}` : "–"),
  temperature: (d) => (d.device.temperature == null ? "–" : `${Math.round(d.device.temperature)} °C`),
  source: (d) => (d.device.source === "beszel" ? "Beszel" : d.device.beszel?.error === "nologin" ? "adlerOS (Beszel needs its login)" : d.device.beszel?.error ? `adlerOS (Beszel: ${d.device.beszel.error})` : "adlerOS"),
};

// ------------------------------------------------------------ notifications

// What each app may tell you (features/alerts.py's list), on or off, and how
// long before an event.
function alertsRow(textBlock) {
  const a = settings.data.alerts;
  const save = async (change) => {
    const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ alerts: change }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { toast(body?.error || "Couldn't save that."); return false; }
    Object.assign(a, change);
    return true;
  };
  textBlock.append(el("div", { class: "alert-list" }, ...a.apps.map((app) => {
    const sw = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(!a.off.includes(app.id)), "aria-label": app.name }, el("span"));
    sw.addEventListener("click", async () => { if (await save({ off: a.off.includes(app.id) ? a.off.filter((x) => x !== app.id) : [...a.off, app.id] })) sw.setAttribute("aria-checked", String(!a.off.includes(app.id))); });
    const words = el("div", { class: "alert-words" }, el("div", {}, app.name), el("div", { class: "row-detail" }, app.tells));
    if (app.id === "calendar") {
      const lead = el("select", { class: "field-input", "aria-label": "How long before an event" }, ...a.leads.map((m) => el("option", { value: m }, m ? `${m} minutes before` : "When it starts")));
      lead.value = String(a.lead);
      lead.addEventListener("change", async () => { if (!(await save({ lead: Number(lead.value) }))) lead.value = String(a.lead); });
      words.append(lead);
    }
    return el("div", { class: "alert-row" }, words, sw);
  })), alertsMail(a, save));
}

// The same by email (features/notes_mail.py): from which account, to whom,
// which of them, and a test.
function alertsMail(a, save) {
  const m = a.mail, box = el("div", { class: "alert-list alert-mail" });
  const set = async (change) => { const ok = await save({ mail: change }); a.mail = ok ? Object.assign(m, change) : m; return ok; };
  const sw = (name, tells, on, run) => {
    const b = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(on()), "aria-label": name }, el("span"));
    b.addEventListener("click", async () => { if (await run(!on())) b.setAttribute("aria-checked", String(on())); });
    return el("div", { class: "alert-row" }, el("div", { class: "alert-words" }, el("div", {}, name), el("div", { class: "row-detail" }, tells)), b);
  };
  const draw = () => {
    if (!m.accounts.length) {
      const add = el("button", { type: "button", class: "chip-button" }, "Open Mail");
      add.addEventListener("click", () => openMail());
      box.replaceChildren(el("div", { class: "alert-row" }, el("div", { class: "alert-words" }, el("div", {}, "Also by email"), el("div", { class: "row-detail" }, "Add an account in Mail first. They're sent from it.")), add));
      return;
    }
    const top = sw("Also by email", "For when adlerOS isn't in front of you. What comes together is one email.", () => m.on, async (on) => { const ok = await set({ on }); if (ok) draw(); return ok; });
    if (!m.on) return box.replaceChildren(top);
    // Every address you write from: each account's own, then its aliases.
    const all = m.accounts.flatMap((x) => x.addresses.map((address) => ({ account: x.id, address, main: x.email })));
    const from = el("select", { class: "field-input", "aria-label": "Send from" }, ...all.map((x, i) => el("option", { value: i }, x.address)));
    const mine = m.accounts.find((x) => x.id === m.account) || m.accounts[0], at = all.findIndex((x) => x.account === mine.id && x.address.toLowerCase() === m.from.toLowerCase());
    from.value = String(at >= 0 ? at : all.findIndex((x) => x.account === mine.id));
    const own = () => all[from.value].main;
    const to = el("input", { class: "field-input", type: "email", "aria-label": "Send to", placeholder: own(), value: m.to, spellcheck: "false", autocomplete: "off" });
    from.addEventListener("change", async () => { if (await set({ account: all[from.value].account, from: all[from.value].address })) to.placeholder = own(); });
    to.addEventListener("change", () => set({ to: to.value.trim() }));
    const test = el("button", { type: "button", class: "chip-button" }, "Send a test"), said = el("div", { class: "row-detail", role: "status" }, m.error ? `The last one didn't go. ${m.error}` : "");
    test.addEventListener("click", async () => {
      test.disabled = true;
      said.textContent = "Sending…";
      const { status, body } = await api("/api/settings/alert-mail", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" }).catch(() => ({ status: 0 }));
      test.disabled = false;
      said.textContent = status === 200 ? `Sent to ${m.to || own()}.` : body?.error || "It couldn't be sent.";
    });
    const field = (name, input) => el("label", { class: "alert-field" }, el("span", {}, name), input);
    box.replaceChildren(top, field("From", from), field("To", to), el("div", { class: "alert-row" }, said, test),
      sw("Only when adlerOS is closed", "Nothing by email while it's open on any device", () => m.away, (away) => set({ away })),
      ...m.tells.map((t) => sw(t.name, t.tells, () => m.apps.includes(t.id), (on) => set({ apps: on ? [...m.apps, t.id] : m.apps.filter((x) => x !== t.id) }))));
  };
  draw();
  return box;
}

// ------------------------------------------------------------ connections

// The services adlerOS's own apps sit on: each one's state, asked when the
// row is drawn, and what to do about it. Most read a key from the settings
// file (settingsFile()); Videos, Books, Podcasts, Contacts and Mail take theirs
// pasted in the app.
const CONNECTIONS = {
  navidrome: { path: "/api/music/navidrome", app: "Music", open: () => openMusic(), key: "NAVIDROME_USER and NAVIDROME_PASSWORD (your login)" },
  immich: { path: "/api/gallery/status", app: "Gallery", open: () => openGallery(), key: "IMMICH_API_KEY (Immich: Account Settings, API Keys)" },
  carto: { path: "/api/gallery/status", app: "Gallery's map", open: () => openGallery(), key: "CARTO_API_KEY (free: carto.com/basemaps/apikey)",
    state: (b) => (b.mapKey ? { ok: true, label: "Key set" } : { label: "No key", why: "The map's tiles say \"API key required\" until there's one." }) },
  paperless: { path: "/api/paperless/status", app: "Documents", open: () => openDocuments(), key: "PAPERLESS_TOKEN (Paperless: My Profile, API Auth Token)" },
  radicale: { path: "/api/calendar/status", app: "Calendar", open: () => openCalendar(), key: "CALDAV_USER and CALDAV_PASSWORD (your login)" },
  vikunja: { path: "/api/tasks/status", app: "Tasks", open: () => openTasks(), key: "VIKUNJA_TOKEN, or VIKUNJA_USER and VIKUNJA_PASSWORD" },
  jellyfin: { path: "/api/videos/status", app: "Videos", open: () => openVideos(), paste: "Videos: Connect Jellyfin (a key from its Dashboard, API Keys)" },
  audiobookshelf: { path: "/api/books/status", app: "Books and Podcasts", open: () => openBooks(), paste: "Books or Podcasts: Connect Audiobookshelf (a key from its Settings, API Keys)" },
  monica: { path: "/api/contacts/status", app: "Contacts", open: () => openContacts(), paste: "Contacts: a token from Monica's Settings, API" },
  dawarich: { path: "/api/places/status", app: "Places", open: () => lbConnect(), paste: "Open here: paste its API key (Dawarich: Account)" },
  mail: { path: "/api/mail/accounts", app: "Mail", open: () => openMail(), paste: "Mail: Add an account",
    state: (b) => (b.accounts?.length ? { ok: true, label: `${b.accounts.length} account${b.accounts.length === 1 ? "" : "s"}` } : { label: "No accounts" }) },
  beszel: { path: "/api/widgets", app: "Machine numbers", open: () => toggleUsage(), key: "BESZEL_EMAIL and BESZEL_PASSWORD (your Beszel login)",
    state: (b) => { const s = b.data?.system || {}; return s.source === "beszel" ? { ok: true, label: "Connected" } : { label: { nologin: "Needs your login", refused: "Login refused", unreachable: "Not answering", nobeszel: "No Beszel", nosystem: "Not watching this machine" }[s.beszel?.error] || "Not connected", why: "CPU, memory, storage and temperature are measured by adlerOS meanwhile." }; } },
  iptv: { path: "/api/iptv/settings", app: "Live TV", open: () => openIptv(), paste: "Live TV: Playlists (an M3U address, a .m3u file, or free channels)",
    state: (b) => (b.playlists?.length ? { ok: true, label: `${b.playlists.length} playlist${b.playlists.length === 1 ? "" : "s"}` } : { label: "No playlists" }) },
};

// What most status answers say, in words.
function connectionState(svc, b) {
  if (svc.state) return svc.state(b || {});
  if (!b) return { label: "No answer" };
  if (typeof b.local === "string") return { label: "Files in your storage", why: "It works without a server. With one, your phone has the same." };
  if (b.ok) return { ok: true, label: b.user ? `Connected as ${b.user}` : "Connected" };
  const e = String(b.error || "");
  if (/^no(app|navidrome|immich|paperless|server|vikunja|jellyfin|abs|monica)$/.test(e)) return { label: "Not installed", why: "Install it from the App Store (or give its address in the settings file)." };
  if (/^no(key|token)$/.test(e) || (!b.configured && !e)) return { label: "Not connected" };
  if (e === "refused") return { label: "Refused", why: "The key or login it has was refused: make a new one." };
  if (e === "nocalendars") return { label: "No calendars", why: "Make one (your phone's calendar app can)." };
  return { label: "Not answering", why: b.url ? `Nothing at ${b.url}: is it running?` : "Is it running?" };
}

function connectionRow(c, textBlock, control) {
  const svc = CONNECTIONS[c.service];
  const chip = el("span", { class: "conn-state" }, "Asking…");
  const detail = el("div", { class: "row-detail" });
  const open = el("button", { type: "button", class: "chip-button" }, "Open");
  open.addEventListener("click", () => { closeSettings(); svc.open(); });
  textBlock.append(detail);
  control.append(chip, open);
  api(svc.path).then(({ status, body }) => (status === 200 ? body : null), () => null).then((b) => {
    const st = connectionState(svc, b);
    chip.textContent = st.label;
    chip.classList.toggle("ok", Boolean(st.ok));
    detail.textContent = st.ok ? "" : [st.why, svc.paste ? (svc.paste.startsWith("Open ") ? `${svc.paste}.` : `Connect it in ${svc.paste}.`) : `In ${settingsFile()}: ${svc.key}.`].filter(Boolean).join(" ");
  });
}

const settings = {
  catalog: null,
  data: null,
  filter: "all",
  query: "",
  pending: {}, // homelab.env key -> new value, not applied yet
  live: [], // functions that refresh the parts of rows that change on their own
  timer: null,
  back: [], // the categories you looked at before (the mouse's back button), and after
  fwd: [],
};

// ------------------------------------------------------------- helpers

function icon(name) {
  return svg(ICONS[name] || ICONS.cpu);
}

// A size the way a file manager says it: bytes, KB, MB (one decimal below
// 10), GB, TB, so nothing small shows as 0 MB.
function bytes(n) {
  if (n == null) return "–";
  const gb = n / 1e9;
  if (gb >= 1000) return `${(gb / 1000).toFixed(1)} TB`;
  if (gb >= 100) return `${Math.round(gb)} GB`;
  if (n >= 999.5e6) return `${gb.toFixed(1)} GB`;
  if (n >= 9.95e6) return `${Math.round(n / 1e6)} MB`;
  if (n >= 999.5e3) return `${(n / 1e6).toFixed(1)} MB`;
  if (n >= 1000) return `${Math.round(n / 1e3)} KB`;
  return `${n} ${n === 1 ? "byte" : "bytes"}`;
}

function duration(seconds) {
  if (seconds == null) return "–";
  const d = Math.floor(seconds / 86400);
  const h = Math.floor((seconds % 86400) / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  if (d) return `${d} day${d === 1 ? "" : "s"}, ${h} h`;
  if (h) return `${h} h ${m} min`;
  return `${m} min`;
}

function lookup(path, data) {
  if (FORMATTERS[path]) return FORMATTERS[path](data);
  return path.split(".").reduce((o, k) => (o == null ? o : o[k]), data) ?? "–";
}

async function loadCatalog() {
  if (!settings.catalog) {
    const response = await fetch("/static/settings-catalog.json", { credentials: "same-origin" });
    settings.catalog = await response.json();
  }
  return settings.catalog;
}

// --------------------------------------------------------- open / close

async function openSettings(rowId) {
  await loadCatalog();
  if (!isOpen("settings")) Object.assign(settings, { back: [], fwd: [] });
  openWindow("settings");
  // #settings in the address: a reload comes back here, and it can be linked.
  history.replaceState(null, "", rowId ? `#settings/${rowId}` : "#settings");
  if (!(await loadSettings())) return;
  settings.query = "";
  $("settings-search").value = "";
  if (rowId) settingsFilter("all");
  renderFilters();
  renderRows();
  clearInterval(settings.timer);
  settings.timer = setInterval(() => { if (!document.hidden) refreshLive(); }, 5000);
  if (rowId) {
    const row = $(`row-${rowId}`);
    row?.scrollIntoView({ block: "center", behavior: "smooth" });
    row?.classList.add("flash");
  }
}

function closeSettings() {
  if (!isOpen("settings")) return;
  clearInterval(settings.timer);
  closeWindow("settings");
  history.replaceState(null, "", location.pathname);
}

// The little line under a dock item whose window is open.
function markDockOpen(id, open) {
  const item = $("dock").querySelector(`[data-dock="${id}"]`);
  item?.classList.toggle("open", open);
  dockOpened(`own:${id}`, open, item);
}

// An app's window opening (however it was opened): its icon in the dock
// gives a hop, once, as a Mac's does. Kept by app, not by dock item: the
// dock is drawn again now and then, and that's no opening.
const dockOpen = new Set();
function dockOpened(key, open, item) {
  if (!open) { dockOpen.delete(key); return; }
  if (dockOpen.has(key)) return;
  dockOpen.add(key);
  if (performance.now() < 4000) return; // the windows the page opens with: no hops
  if (item && motionOK() && typeof bounce === "function") bounce(item);
}

async function loadSettings() {
  let result;
  try {
    result = await api("/api/settings");
  } catch {
    toast("Can't reach your homelab right now.");
    return false;
  }
  if (result.status === 401) {
    closeSettings();
    showLock();
    return false;
  }
  if (result.status !== 200) return false;
  settings.data = result.body;
  renderSide();
  return true;
}

async function refreshLive() {
  if ($("settings").hidden) return;
  if (await loadSettings()) settings.live.forEach((update) => update(settings.data));
}

// --------------------------------------------------------- owner column

// The preview in desktop mode: the menu bar, then the desktop as it is,
// scaled down: its icons and widgets and the windows
// open on it (but this one), where they are, the front one last; the dock
// unless it hides.
function previewDesktop(dock) {
  const frame = { x: 0, y: 0, w: innerWidth, h: innerHeight };
  const sx = 263 / frame.w, sy = 154 / frame.h; // css/settings.css .preview
  const box = (r, cls) => {
    const n = el("div", { class: cls });
    Object.assign(n.style, { left: `${(r.left - frame.x) * sx}px`, top: `${(r.top - frame.y) * sy}px`, width: `${r.width * sx}px`, height: `${r.height * sy}px` });
    return n;
  };
  const shows = (r) => r.width > 0 && r.height > 0 && r.right > frame.x && r.left < frame.x + frame.w && r.bottom > frame.y && r.top < frame.y + frame.h;
  const desk = [...document.querySelectorAll("#desk :is(.desk-glyph, .desk-app-glyph), #desk .desk-widget")]
    .map((n) => [n.getBoundingClientRect(), n.classList.contains("desk-widget")]).filter(([r]) => shows(r)).slice(0, 80)
    .map(([r, widget]) => box(r, widget ? "preview-desk-widget" : "preview-desk-icon"));
  const open = [...document.querySelectorAll(".sheet")]
    .filter((s) => s.id !== "settings" && !s.hidden && !s.classList.contains("minimized") && !s.classList.contains("closing") && getComputedStyle(s).display !== "none")
    .map((s) => [s.getBoundingClientRect(), Number(s.style.zIndex) || 0]).filter(([r]) => shows(r))
    .sort((a, b) => a[1] - b[1]).map(([r]) => box(r, "preview-window"));
  return [el("div", { class: "preview-menubar" }), ...desk, ...open, dockHides() ? "" : dock()];
}

// TV: the top shelf, the row of apps on its glass, the grid under it.
function previewTv(icon) {
  return [el("div", { class: "preview-tv-clock" }), el("div", { class: "preview-tv-shelf" }, el("i"), el("i")),
    el("div", { class: "preview-tv-row" }, ...["videos", "iptv", "music", "podcasts", "gallery"].map((n) => icon(`/api/dock-icon/${n}`))),
    el("div", { class: "preview-tv-grid" }, ...Array.from({ length: 5 }, () => el("span")))];
}

// Car: what's playing, big, then the time and the apps (car.js).
function previewCar(icon) {
  return [el("div", { class: "preview-car-now" }, el("span", { class: "preview-car-art" }), el("i"), el("i"), el("b", {}, el("span"), el("span"), el("span"))),
    el("div", { class: "preview-car-clock" }, new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })),
    el("div", { class: "preview-car-apps" }, ...["navigate", "music", "podcasts", "phone"].map((n) => icon(`/api/dock-icon/${n}`)))];
}


function renderSide() {
  const d = settings.data;
  const wallpaperUrl = `url("/api/wallpaper?id=${encodeURIComponent(d.wallpaper.selected)}")`;
  document.documentElement.style.setProperty("--wallpaper", wallpaperUrl);

  // A small picture of this device's screen as it is, in the mode it's in.
  const preview = $("settings-preview");
  preview.style.backgroundImage = wallpaperUrl;
  const icon = (src, cls) => {
    const s = el("span", cls ? { class: cls } : {});
    if (src) s.style.backgroundImage = `url("${src}")`;
    return s;
  };
  // adlerOS's own: their own icon; another app: its icon on a plate.
  const iconOf = (app) => (app.builtin ? icon(`/api/dock-icon/${app.builtin.icon}`)
    : icon(app.hasIcon ? `/api/icon/${encodeURIComponent(app.id)}?v=${encodeURIComponent(app.icon || "")}` : "", "pin"));
  // The dock: your pins, adlerOS's among them, then All apps.
  const dock = () => el("div", { class: "preview-dock" }, ...state.dock.map(pinFor).filter(Boolean).map(iconOf), el("i"),
    ...DOCK_FIXED.map((item) => icon(`/api/dock-icon/${item.id}`)));
  // StandBy goes over a mode, and Settings opens from the mode under it.
  const mode = tvOn() ? "tv" : carOn() ? "car" : desktopMode() ? "desktop" : "home";
  preview.dataset.mode = mode;
  const widgetCount = mode === "home" && typeof widgets !== "undefined" && widgets.selected
    ? Math.min(3, widgets.selected.map(widgetDef).filter((w) => w && !w.desk).length) : 0;
  preview.classList.toggle("has-widgets", widgetCount > 0);
  if (mode === "desktop") preview.replaceChildren(...previewDesktop(dock));
  else if (mode === "tv") preview.replaceChildren(...previewTv(icon));
  else if (mode === "car") preview.replaceChildren(...previewCar(icon));
  // The home screen's first page: the search bar, your widgets (if you have
  // any), the adlerOS page's apps and the dock.
  else preview.replaceChildren(
    el("div", { class: "preview-search" }),
    widgetCount ? el("div", { class: "preview-widgets" }, ...Array.from({ length: widgetCount }, () => el("span"))) : "",
    el("div", { class: "preview-apps" }, ...ownApps(OWN_PAGES[0]).slice(0, 18).map(iconOf)),
    dock());

  const first = (d.name || "").split(/\s+/)[0];
  $("owner-name").textContent = first ? `${first}’s` : "";
  // Restart and Shut down are only offered in admin mode.
  document.querySelectorAll(".side-buttons [data-row]").forEach((b) => { b.hidden = !d.admin; });

  // A homelab: its domain and Tailscale address; on its own: its address.
  const summary = [
    ...(d.mode === "standalone"
      ? [["Address", d.config.ADLEROS_HOST || location.hostname]]
      : [["Domain", d.config.DOMAIN || "–"], ["Tailscale", d.config.TS_IP || "–"]]),
    ["Uptime", duration(d.device.uptime)],
    ["Apps", String(d.appCount)],
    ...(d.version ? [["Version", d.version]] : []),
  ];
  $("settings-summary").replaceChildren(...summary.flatMap(([k, v]) => [el("dt", {}, k), el("dd", { title: v }, v)]));

  const dev = d.device;
  const pct = (used, total) => (total ? Math.round((100 * used) / total) : 0);
  const card = (label, value, small, percent) => {
    const bar = el("div", { class: `bar${percent >= 90 ? " high" : percent >= 75 ? " warn" : ""}` }, el("span"));
    bar.firstChild.style.width = `${Math.min(100, percent || 0)}%`;
    return el("div", { class: "usage-card" }, el("div", { class: "label" }, label),
      el("div", { class: "value" }, value, " ", el("small", {}, small)), percent == null ? "" : bar);
  };
  const cards = [];
  if (dev.disk) cards.push(card("Storage", bytes(dev.disk.used), `of ${bytes(dev.disk.total)}`, pct(dev.disk.used, dev.disk.total)));
  if (dev.memory) cards.push(card("Memory", bytes(dev.memory.used), `of ${bytes(dev.memory.total)}`, pct(dev.memory.used, dev.memory.total)));
  if (dev.cpu != null) cards.push(card("CPU", `${Math.round(dev.cpu)}%`, `${dev.cpus} cores`, dev.cpu));
  if (dev.temperature != null) cards.push(card("Temperature", `${Math.round(dev.temperature)} °C`, dev.temperature >= 75 ? "hot" : "normal", null));
  $("usage-cards").replaceChildren(...cards);
}

// ------------------------------------------------------------------ rows

// Rows for the other kind of install (homelab or standalone) aren't shown.
function forMode(row) {
  const mode = settings.data?.mode || state.mode || "homelab";
  // "device": "computer": not on a phone (desktop mode). "admin": "hide":
  // only there in admin mode (the terminal).
  const admin = settings.data?.admin ?? state.admin;
  return (!row.mode || row.mode === mode) && (row.device !== "computer" || computerScreen()) && (row.admin !== "hide" || admin);
}

function categoryLabel(c) {
  return (settings.data?.mode || state.mode) === "standalone" && c.labelStandalone ? c.labelStandalone : c.label;
}

function renderFilters() {
  const tabs = [{ id: "all", label: "All" }, ...settings.catalog.categories.map((c) => ({ ...c, label: categoryLabel(c) }))];
  $("settings-filters").replaceChildren(...tabs.map((t) => {
    const b = el("button", { type: "button", class: "filter", role: "tab", "aria-selected": String(settings.filter === t.id) }, t.label);
    b.addEventListener("click", () => {
      settingsFilter(t.id);
      renderFilters();
      renderRows();
    });
    return b;
  }));
}

// A category, and back and forward through the ones you've looked at (the
// mouse's side buttons).
function settingsFilter(id) {
  if (id === settings.filter) return;
  settings.back = [...settings.back, settings.filter].slice(-50);
  settings.fwd = [];
  settings.filter = id;
}
registerNav("settings", (dir) => {
  const to = (dir < 0 ? settings.back : settings.fwd).pop();
  if (to === undefined) return;
  (dir < 0 ? settings.fwd : settings.back).push(settings.filter);
  settings.filter = to;
  renderFilters();
  renderRows();
});

function matches(row) {
  if (!forMode(row)) return false;
  if (settings.filter !== "all" && row.category !== settings.filter) return false;
  const q = settings.query.trim().toLowerCase();
  if (!q) return true;
  return [row.title, row.description, row.keywords || ""].join(" ").toLowerCase().includes(q);
}

function renderRows() {
  settings.live = [];
  const container = $("settings-rows");
  const nodes = [];
  for (const category of settings.catalog.categories) {
    const rows = settings.catalog.rows.filter((r) => r.category === category.id && matches(r));
    if (!rows.length) continue;
    nodes.push(el("h3", { class: "group-title" }, categoryLabel(category)));
    nodes.push(el("div", { class: "group" }, ...rows.map(buildRow)));
  }
  if (!nodes.length) nodes.push(el("p", { class: "no-results" }, "No settings match."));
  container.replaceChildren(...nodes);
  updateApplyBar();
}

function buildRow(row) {
  const description = el("div", { class: "row-description" }, row.description || "");
  const textBlock = el("div", {}, el("div", { class: "row-title" }, row.title), description);
  const control = el("div", { class: "row-control" });
  const c = row.control || {};
  const d = settings.data;

  if (c.type === "setting-text") {
    const input = el("input", { class: "field-input", type: "text", value: d[c.key] || "", placeholder: c.placeholder || "", maxlength: String(c.maxLength || 60), "aria-label": row.title });
    const tick = el("span", { class: "saved-tick", "aria-live": "polite" }, "Saved");
    const save = async () => {
      if (input.value.trim() === (settings.data[c.key] || "")) return;
      const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ [c.key]: input.value.trim() }) });
      if (status !== 200) return toast(body?.error || "Couldn't save that.");
      settings.data[c.key] = input.value.trim();
      tick.classList.add("show");
      setTimeout(() => tick.classList.remove("show"), 1500);
      if (c.key === "name") { state.name = settings.data.name; renderSide(); nameChanged(); }
      if (c.key === "searchUrl") state.searchUrl = settings.data.searchUrl;
    };
    input.addEventListener("change", save);
    input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
    control.append(tick, input);
  } else if (c.type === "password") {
    const b = el("button", { type: "button", class: "chip-button" }, "Change…");
    b.addEventListener("click", passwordDialog);
    control.append(b);
  } else if (c.type === "wallpaper") {
    control.append(wallpaperPicker());
  } else if (c.type === "config") {
    control.append(configInput(row, c));
  } else if (c.type === "admin") {
    control.append(adminSwitch());
  } else if (c.type === "desktop-mode") {
    // Kept in this browser, not on the server: each device picks.
    const select = el("select", { class: "field-input", "aria-label": row.title }, ...modeItems().map((m, i) =>
      el("option", { value: MODES[i][0], ...(m.muted ? { disabled: "" } : {}) }, MODES_SOON.has(MODES[i][0]) ? `${m.label} (coming)` : m.label)));
    select.value = currentMode();
    select.addEventListener("change", () => { setMode(select.value).then(() => { select.value = currentMode(); }); });
    control.append(select);
  } else if (c.type === "glass") {
    // This device's, like desktop mode.
    const value = el("span", { class: "glass-value" }, glassLevel().toFixed(2));
    const range = el("input", { type: "range", class: "glass-range", min: "0", max: "1", step: "0.05", value: String(glassLevel()), "aria-label": row.title });
    range.addEventListener("input", () => {
      setGlass(Number(range.value));
      value.textContent = Number(range.value).toFixed(2);
    });
    control.append(range, value);
  } else if (c.type === "device-choice") {
    // A choice kept in this browser (c.key; c.options: [value, label]); CHOICES says what changing it does.
    const select = el("select", { class: "field-input", "aria-label": row.title }, ...c.options.map(([v, label]) => el("option", { value: v }, label)));
    select.value = winLoad(c.key, c.options[0][0]);
    select.addEventListener("change", () => (CHOICES[c.key] || ((v) => winSave(c.key, v)))(select.value));
    control.append(select);
  } else if (c.type === "setting-switch") {
    // One of adlerOS's own settings, on or off, the same on every device.
    const sw = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(Boolean(d[c.key])), "aria-label": row.title }, el("span"));
    sw.addEventListener("click", async () => {
      const on = !settings.data[c.key];
      const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ [c.key]: on }) }).catch(() => ({ status: 0 }));
      if (status !== 200) return toast(body?.error || "Couldn't save that.");
      settings.data[c.key] = on;
      sw.setAttribute("aria-checked", String(on));
    });
    control.append(sw);
  } else if (c.type === "setting-choice") {
    // One of a few, the same on every device.
    const pick = el("select", { class: "field-input", "aria-label": row.title }, ...c.options.map(([v, name]) => el("option", { value: v }, name)));
    pick.value = d[c.key] || "";
    pick.addEventListener("change", async () => {
      const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ [c.key]: pick.value }) }).catch(() => ({ status: 0 }));
      if (status !== 200) { pick.value = settings.data[c.key] || ""; return toast(body?.error || "Couldn't save that."); }
      settings.data[c.key] = pick.value;
    });
    control.append(pick);
  } else if (c.type === "device-switch") {
    // A switch kept in this browser (c.key), on unless c.off; SWITCHES says what changing it does.
    const on = () => winLoad(c.key, !c.off) !== false;
    const sw = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(on()), "aria-label": row.title }, el("span"));
    sw.addEventListener("click", async () => {
      await (SWITCHES[c.key] || ((v) => winSave(c.key, v)))(!on());
      sw.setAttribute("aria-checked", String(on()));
    });
    control.append(sw);
  } else if (c.type === "ai") {
    aiRow(textBlock, control);
  } else if (c.type === "alerts") {
    alertsRow(textBlock);
  } else if (c.type === "liquid") {
    // This device's, like the transparency: Off, or how much glass.
    const say = (v) => (v <= 0 ? "Off" : v >= 1 ? "Max" : `${Math.round(v * 100)}%`);
    const value = el("span", { class: "glass-value" }, say(liquidLevel()));
    const range = el("input", { type: "range", class: "glass-range", min: "0", max: "1", step: "0.05", value: String(liquidLevel()), "aria-label": row.title });
    range.addEventListener("input", () => {
      setLiquid(Number(range.value));
      value.textContent = say(Number(range.value));
    });
    control.append(range, value);
  } else if (c.type === "tiling") {
    // This computer's, like desktop mode.
    const select = el("select", { class: "field-input", "aria-label": row.title },
      el("option", { value: "floating" }, "Floating"), el("option", { value: "tiling" }, "Tiling"));
    select.value = windowLayout();
    select.addEventListener("change", () => setWindowLayout(select.value));
    control.append(select);
  } else if (c.type === "open-apps") {
    const select = el("select", { class: "field-input", "aria-label": row.title },
      el("option", { value: "here" }, "In a window here"), el("option", { value: "tab" }, "In a new tab"));
    select.value = appsInTabs() ? "tab" : "here";
    select.addEventListener("change", () => winSave(OPEN_APPS_KEY, select.value));
    control.append(select);
  } else if (c.type === "open") {
    // Opens one of adlerOS's windows (the terminal, say).
    const b = el("button", { type: "button", class: "chip-button" }, c.label || "Open");
    b.addEventListener("click", () => OPENERS[c.target]?.());
    if (row.admin && !d.admin) {
      b.disabled = true;
      textBlock.append(el("div", { class: "row-detail locked" }, "Turn on admin mode (above) to use this."));
    }
    control.append(b);
  } else if (c.type === "connection") {
    connectionRow(c, textBlock, control);
  } else if (c.type === "maint-setup") {
    maintSetupRow(textBlock, control);
  } else if (c.type === "maint") {
    maintTaskRow(row, c, textBlock, control);
  } else if (c.type === "action") {
    const b = el("button", { type: "button", class: `chip-button${c.destructive ? " destructive" : ""}` }, c.label || row.title);
    b.addEventListener("click", () => runAction(row));
    if (row.admin && !d.admin) {
      b.disabled = true;
      textBlock.append(el("div", { class: "row-detail locked" }, "Turn on admin mode (above) to use this."));
    }
    control.append(b);
    if (c.detail === "backups") {
      const detail = el("div", { class: "row-detail" });
      const update = (data) => {
        const b2 = data.backups;
        detail.textContent = !b2.readable ? "Last backup: not readable (run a backup first)"
          : b2.last ? `Last backup: ${b2.last} · ${b2.count} kept` : "No backups yet";
      };
      update(d);
      settings.live.push(update);
      textBlock.append(detail);
    }
  } else if (c.type === "info") {
    const value = el("span", { class: "row-value" });
    const update = (data) => {
      value.textContent = String(lookup(c.value, data));
      value.title = value.textContent;
    };
    update(d);
    settings.live.push(update);
    control.append(value);
  }
  return el("div", { class: "row", id: `row-${row.id}` },
    el("div", { class: "row-text" }, el("span", { class: "row-icon" }, icon(row.icon)), textBlock), control);
}

function wallpaperPicker() {
  const strip = el("div", { class: "wallpapers", role: "group", "aria-label": "Wallpapers" });
  const draw = () => {
    strip.replaceChildren(...settings.data.wallpaper.options.map((w) => {
      // Only the ones scrolled into view load (a folder can hold hundreds).
      const b = el("button", { type: "button", class: "wallpaper-option", title: w.name, "aria-label": w.name, "aria-pressed": String(w.id === settings.data.wallpaper.selected) },
        el("img", { src: `/api/wallpaper?id=${encodeURIComponent(w.id)}`, alt: "", loading: "lazy", decoding: "async", draggable: "false" }));
      b.addEventListener("click", async () => {
        const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ wallpaper: w.id }) });
        if (status !== 200) return toast(body?.error || "Couldn't change the wallpaper.");
        settings.data.wallpaper.selected = w.id;
        draw();
        renderSide();
        loadWallpaper(w.id);
      });
      return b;
    }));
  };
  draw();
  requestAnimationFrame(() => strip.querySelector('[aria-pressed="true"]')?.scrollIntoView({ block: "nearest" }));
  return strip;
}

function configInput(row, c) {
  const current = settings.data.config[c.key] || "";
  let input;
  if (c.input === "timezone" && typeof Intl.supportedValuesOf === "function") {
    const zones = Intl.supportedValuesOf("timeZone");
    if (current && !zones.includes(current)) zones.unshift(current);
    input = el("select", { class: "field-input", "aria-label": row.title }, ...zones.map((z) => el("option", { value: z }, z.replaceAll("_", " "))));
  } else {
    input = el("input", { class: "field-input", type: "text", spellcheck: "false", autocapitalize: "off", "aria-label": row.title });
  }
  input.value = settings.pending[c.key] ?? current;
  input.classList.toggle("changed", c.key in settings.pending);
  const rule = settings.data.actions[c.action]?.params?.[c.key];
  input.addEventListener("input", () => {
    const value = input.value.trim();
    const valid = !rule || (new RegExp(rule.pattern).test(value) && value.length <= (rule.maxLength || 256));
    input.classList.toggle("invalid", !valid);
    if (value === current) delete settings.pending[c.key];
    else settings.pending[c.key] = value;
    input.classList.toggle("changed", c.key in settings.pending);
    updateApplyBar();
  });
  return input;
}

// ------------------------------------------------------- apply homelab.env

function configRows() {
  return settings.catalog.rows.filter((r) => r.control?.type === "config");
}

function updateApplyBar() {
  const changed = configRows().filter((r) => r.control.key in settings.pending);
  $("apply-bar").hidden = !changed.length;
  if (changed.length) $("apply-text").textContent = `${changed.map((r) => r.title).join(" and ")} changed`;
}

function discardPending() {
  settings.pending = {};
  renderRows();
}

async function applyPending() {
  const changed = configRows().filter((r) => r.control.key in settings.pending);
  if (!changed.length) return;
  const action = changed[0].control.action;
  const params = {};
  for (const r of changed) {
    const rule = settings.data.actions[action]?.params?.[r.control.key];
    const value = settings.pending[r.control.key];
    if (rule && !new RegExp(rule.pattern).test(value)) return toast(`${r.title}: that doesn't look right.`);
    params[r.control.key] = value;
  }
  const newDomain = params.DOMAIN;
  const ok = await confirmDialog({
    title: "Apply these changes?",
    body: "install.sh runs again and restarts the apps that use these settings. It takes a few minutes."
      + (newDomain ? ` Afterwards your home screen is at os.${newDomain}.` : ""),
    button: "Apply",
  });
  if (!ok) return;
  startAction(action, params, {
    onDone: () => {
      settings.pending = {};
      renderRows();
      if (newDomain) {
        const scheme = settings.data.config.URL_SCHEME || "http";
        return `Done. Your home screen is now at ${scheme}://os.${newDomain} (this address keeps working until you leave it).`;
      }
      return "Done. Every app has the new settings.";
    },
  });
}

// --------------------------------------------------------------- actions

// ------------------------------------------------------------ maintenance

// Your maintenance scripts (Settings → Maintenance): run by the helper as root
// through install-maint.sh's launcher. GET /api/maintenance: how each last
// went (from its logs) and your copies' checksums; the quiet maint-check
// action: what's installed (or the command that installs it).
// Each on its own (the check goes through the helper, which takes longer).
const maint = { status: null, check: null, statusP: null, checkP: null };
function maintLoad(again = false) {
  if (!maint.statusP || again) {
    maint.statusP = api("/api/maintenance").then((r) => (maint.status = r.status === 200 ? r.body : null)).catch(() => null);
  }
  if (!maint.checkP || again) {
    maint.checkP = actionDone("maint-check")
      .then((job) => (maint.check = job?.result || null)).catch(() => null);
  }
  return maint.statusP;
}
const MAINT_RESULT = { ok: "Done", warnings: "Done, with warnings", failed: "Failed", unfinished: "Didn't finish (or is running)", unknown: "Unknown" };
function maintWhen(t) {
  return new Date(t * 1000).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
}

function maintSetupRow(textBlock, control) {
  const detail = el("div", { class: "row-detail" }, "Checking…");
  textBlock.append(detail);
  maintLoad();
  Promise.all([maint.statusP, maint.checkP]).then(([status, check]) => {
    if (!check?.ok) {
      const command = check?.installer || "sudo <adlerOS folder>/agent/install-maint.sh";
      const copy = el("button", { type: "button", class: "chip-button" }, "Copy command");
      copy.addEventListener("click", () => copyText(command));
      detail.replaceChildren("Not set up yet. Run this once on the machine (over SSH, or adlerOS's terminal), then come back: ",
        el("code", { class: "maint-command" }, command));
      control.append(copy);
      return;
    }
    // Installed: are those your scripts as they are now?
    const changed = Object.entries(status?.scripts || {}).filter(([name, sum]) => check.scripts?.[name] && check.scripts[name] !== sum).map(([n]) => n);
    // A task added since (its script isn't installed: the launcher doesn't know it yet)
    const added = Object.keys(status?.scripts || {}).filter((name) => !check.scripts?.[name]);
    const why = [changed.length ? `you've changed ${changed.join(", ")}` : "", added.length ? `${added.join(", ")} ${added.length === 1 ? "is" : "are"} new` : ""].filter(Boolean);
    detail.textContent = why.length
      ? `Set up, but ${why.join(" and ")} since: run install-maint.sh again (with sudo) for adlerOS to run ${added.length ? "them" : `the new ${changed.length === 1 ? "version" : "versions"}`}.`
      : "Set up: the scripts adlerOS runs are your current ones.";
  });
}

function maintTaskRow(row, c, textBlock, control) {
  const detail = el("div", { class: "row-detail" }, "…");
  const planned = el("div", { class: "row-detail maint-planned", hidden: "" });
  textBlock.append(detail, planned);
  const plan = el("button", { type: "button", class: "chip-button secondary" }, "Schedule");
  const logs = el("button", { type: "button", class: "chip-button secondary" }, "Logs");
  const start = el("button", { type: "button", class: "chip-button" }, "Start");
  plan.addEventListener("click", () => maintScheduleDialog(row, c));
  logs.addEventListener("click", () => maintLogs(row.title, c.task));
  start.addEventListener("click", () => maintRun(row, c));
  if (!settings.data.admin) {
    start.disabled = plan.disabled = true;
    textBlock.append(el("div", { class: "row-detail locked" }, "Turn on admin mode (Settings → System) to run it or schedule it."));
  }
  control.append(plan, logs, start);
  maintLoad().then((status) => {
    const t = status?.tasks.find((x) => x.task === c.task);
    const last = t?.last;
    detail.textContent = last ? `Last run ${maintWhen(last.time)}: ${MAINT_RESULT[last.result]}${last.line && last.result !== "ok" ? ` (${last.line})` : ""}` : "Not run yet.";
    detail.classList.toggle("maint-bad", last?.result === "failed");
    logs.disabled = !t?.logs.length;
    const sc = t?.schedule;
    planned.hidden = !sc;
    if (sc) planned.textContent = `Runs ${maintScheduleText(sc)}${sc.volumes ? ", unused volumes too" : ""}${sc.next ? `; next ${maintWhenThere(sc.next)}` : ""}.`;
  });
  Promise.all([maint.statusP, maint.checkP]).then(([status, check]) => {
    const script = status?.tasks.find((x) => x.task === c.task)?.script;
    if (!check?.ok) { start.disabled = plan.disabled = true; start.title = plan.title = "Set it up first (Maintenance scripts, above)"; }
    else if (script && !check.scripts?.[script]) { start.disabled = plan.disabled = true; start.title = plan.title = `New: run install-maint.sh again (Maintenance scripts, above) for ${script}`; }
  });
}

// ------------------------------------------------------ schedules

// A task on its own, every day, week, month or year at a time on the
// machine's clock (server.py: maint_schedule_tick). Weekdays count from
// Monday (0), as Python does.
const MAINT_WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const MAINT_MONTHS = Array.from({ length: 12 }, (_, i) => new Date(2024, i, 1).toLocaleString([], { month: "long" }));
function ordinal(n) {
  const tens = n % 100;
  return `${n}${tens >= 11 && tens <= 13 ? "th" : { 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th"}`;
}
function maintScheduleText(sc) {
  if (sc.repeat === "day") return `every day at ${sc.time}`;
  if (sc.repeat === "week") return `every ${MAINT_WEEKDAYS[sc.weekday]} at ${sc.time}`;
  if (sc.repeat === "month") return `on the ${ordinal(sc.day)} of every month at ${sc.time}`;
  return `every year on ${sc.day} ${MAINT_MONTHS[sc.month - 1]} at ${sc.time}`;
}
// A time as the machine's clock shows it (the schedule's), not this device's.
function maintWhenThere(t) {
  const options = { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23" };
  try {
    return new Date(t * 1000).toLocaleString([], { ...options, ...(maint.status?.timezone ? { timeZone: maint.status.timezone } : {}) });
  } catch {
    return new Date(t * 1000).toLocaleString([], options); // a timezone this browser doesn't know
  }
}

function maintScheduleDialog(row, c) {
  if (!settings.data.admin) return toast("Turn on admin mode in Settings → System first.");
  const now = maint.status?.tasks.find((x) => x.task === c.task)?.schedule || {};
  const pick = (label, options, value) => {
    const select = el("select", { class: "field-input", "aria-label": label }, ...options.map(([v, text]) => el("option", { value: String(v) }, text)));
    select.value = String(value);
    return select;
  };
  const repeat = pick("Repeat", [["", "Never"], ["day", "Every day"], ["week", "Every week"], ["month", "Every month"], ["year", "Every year"]], now.repeat || "");
  const weekday = pick("Day of the week", MAINT_WEEKDAYS.map((d, i) => [i, d]), now.weekday ?? 6);
  const month = pick("Month", MAINT_MONTHS.map((m, i) => [i + 1, m]), now.month ?? 1);
  const day = pick("Day", Array.from({ length: 31 }, (_, i) => [i + 1, ordinal(i + 1)]), now.day ?? 1);
  const at = el("input", { class: "field-input", type: "time", value: now.time || "03:00", step: "60", "aria-label": "At" });
  const volumes = el("input", { type: "checkbox", ...(now.volumes ? { checked: "" } : {}) });
  const line = (label, ...control) => el("label", { class: "maint-plan-row" }, el("span", {}, label), ...control);
  const rows = {
    weekday: line("On", weekday), month: line("In", month), day: line("On the", day),
    at: line("At", at), volumes: el("label", { class: "maint-plan-check" }, volumes, el("span", {}, "Also delete unused volumes (for good: there's no Trash for them)")),
  };
  const hint = el("p", { class: "dialog-text maint-plan-hint" });
  const tz = maint.status?.timezone;
  const show = () => {
    const r = repeat.value;
    rows.weekday.hidden = r !== "week";
    rows.month.hidden = r !== "year";
    rows.day.hidden = r !== "month" && r !== "year";
    rows.at.hidden = !r;
    rows.volumes.hidden = !r || !c.volumes;
    // A year's day: only the days that month has (29 February counts; the 28th in other years).
    const most = r === "year" ? new Date(2024, Number(month.value), 0).getDate() : 31;
    for (const o of day.options) o.disabled = Number(o.value) > most;
    if (Number(day.value) > most) day.value = String(most);
    hint.textContent = !r ? "It runs only when you press Start."
      : `On the machine's clock${tz ? ` (${tz})` : ""}. It runs as if you'd pressed Start, with admin mode on or off. If adlerOS is off then, or another job is running, it runs within 3 hours; after that it waits for the next time.${r === "month" && Number(day.value) > 28 ? " A month without that day: its last day." : ""}`;
  };
  for (const x of [repeat, month, day]) x.addEventListener("change", show);
  show();
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const save = el("button", { type: "button", class: "button-primary" }, "Save");
  cancel.addEventListener("click", closeModal);
  save.addEventListener("click", async () => {
    const r = repeat.value;
    if (r && !/^([01]\d|2[0-3]):[0-5]\d$/.test(at.value)) return toast("Pick a time.");
    const schedule = !r ? null : {
      repeat: r, time: at.value,
      ...(r === "week" ? { weekday: Number(weekday.value) } : {}),
      ...(r === "month" || r === "year" ? { day: Number(day.value) } : {}),
      ...(r === "year" ? { month: Number(month.value) } : {}),
      ...(c.volumes && volumes.checked ? { volumes: true } : {}),
    };
    closeModal();
    if (schedule?.volumes && !now.volumes && !(await confirmDialog({ title: "Delete unused volumes each time?", body: "Each scheduled run deletes the volumes no compose file declares, for good: there's no Trash for them.", button: "Schedule it", destructive: true }))) return;
    const { status, body } = await api("/api/maintenance/schedule", {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ task: c.task, schedule }),
    }).catch(() => ({ status: 0 }));
    if (status === 401) return showLock();
    if (status !== 200) return toast(body?.error || "Couldn't save the schedule.");
    maint.status = body;
    maint.statusP = Promise.resolve(body);
    toast(schedule ? `${row.title}: ${maintScheduleText(schedule)}.` : `${row.title}: not scheduled.`);
    renderRows();
  });
  openModal(el("div", { class: "dialog material maint-plan", role: "dialog", "aria-modal": "true", "aria-label": `Schedule ${row.title}` },
    el("h2", {}, `Schedule: ${row.title}`), line("Repeat", repeat), rows.weekday, rows.month, rows.day, rows.at, rows.volumes, hint,
    el("div", { class: "dialog-actions" }, cancel, save)));
  repeat.focus();
}

async function maintRun(row, c) {
  if (!settings.data.admin) return toast("Turn on admin mode in Settings → System first.");
  const body = `${row.description}${c.down ? " The page reconnects when adlerOS is back; the job carries on meanwhile." : ""}`;
  const choices = [{ label: "Cancel", value: null }];
  if (c.volumes) choices.push({ label: "Also delete unused volumes", value: "volumes", kind: "destructive" });
  choices.push({ label: "Start", value: "run", kind: "primary" });
  const how = await choiceDialog({ title: `${row.title}?`, body, choices });
  if (!how) return;
  if (how === "volumes" && !(await confirmDialog({ title: "Delete unused volumes too?", body: "Volumes no compose file declares are deleted for good: there's no Trash for them.", button: "Delete them", destructive: true }))) return;
  startAction(`maint-${c.task}${how === "volumes" ? "-volumes" : ""}`, {}, { onDone: () => { maintLoad(true).then(() => renderRows()); } });
}

async function maintLogs(title, task) {
  await maintLoad();
  const pre = el("pre", { class: "job-log maint-log" }, "Loading…");
  const pick = el("select", { class: "field-input", "aria-label": "Which run" });
  const state2 = maint.status?.tasks.find((x) => x.task === task);
  for (const name of state2?.logs || []) {
    const m = name.match(/(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})/);
    pick.append(el("option", { value: name }, m ? `${m[1]} ${m[2]}:${m[3]}` : name));
  }
  const show = async () => {
    const { status, body } = await api(`/api/maintenance/log?task=${encodeURIComponent(task)}&file=${encodeURIComponent(pick.value)}`).catch(() => ({ status: 0 }));
    pre.textContent = status === 200 ? `${body.cut ? "(only its last part)\n" : ""}${body.text}` : body?.error || "Can't read it.";
    pre.scrollTop = pre.scrollHeight;
  };
  pick.addEventListener("change", show);
  const refresh = el("button", { type: "button", class: "button-secondary" }, "Refresh");
  refresh.addEventListener("click", show);
  const close = el("button", { type: "button", class: "button-primary" }, "Close");
  close.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material maint-logs", role: "dialog", "aria-modal": "true", "aria-label": `${title}: logs` },
    el("h2", {}, `${title}: logs`), pick, pre, el("div", { class: "dialog-actions" }, refresh, close)));
  show();
}

async function runAction(row) {
  const c = row.control;
  if (row.admin && !settings.data.admin) return toast("Turn on admin mode in Settings → System first.");
  if (c.confirm) {
    const ok = await confirmDialog({ ...c.confirm, destructive: c.destructive });
    if (!ok) return;
  }
  startAction(c.action, {}, {});
}

async function startAction(action, params, opts) {
  let result;
  try {
    result = await api("/api/actions", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action, params }) });
  } catch {
    return toast("Can't reach your homelab right now.");
  }
  if (result.status === 409 && result.body?.job) {
    toast("Something else is still running; here it is.");
    return jobDialog(result.body.job, {});
  }
  if (result.status === 403 && result.body?.admin) return toast("That needs admin mode: Settings → System → Admin mode.");
  if (result.status !== 202) return toast(result.body?.error || "That didn't work.");
  jobDialog(result.body, opts);
}

// ------------------------------------------------------------ admin mode

function adminSwitch() {
  const on = Boolean(settings.data.admin);
  const sw = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(on), "aria-label": "Admin mode" }, el("span"));
  sw.addEventListener("click", () => (settings.data.admin ? setAdmin(false) : adminDialog()));
  return sw;
}

async function setAdmin(on, password) {
  const { status, body } = await api("/api/admin", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(on ? { on, password } : { on }),
  }).catch(() => ({ status: 0 }));
  if (status === 200) {
    if (!on) closeTerminal(); // you turned it off: the shells this page shows go too
    showAdmin(on);
    armAdmin(body.adminLeft);
    toast(on ? "Admin mode is on in this browser for 12 hours. Turn it off when you're done." : "Admin mode is off.");
  }
  return { status, body };
}

// What only admin mode shows: the terminal, hidden files, the Restart and
// Shut down buttons.
function showAdmin(on) {
  state.admin = on;
  if (settings.data) {
    settings.data.admin = on;
    renderRows();
    renderSide();
  }
  if (!on) hideTerminal();
  dockKey = null;
  buildDock();
  layout(true); // Core's page, the Terminal's tile
  if (drawerOpen()) renderDrawer();
  refreshFiles(); // hidden files, Root's note
}

// Admin mode turns itself off 12 hours after it's turned on (adlerOS keeps
// the time, for each login), or when adlerOS restarts: the page goes along
// then, or when it next hears it's off. A shell it timed out on keeps
// running, for when it's back on.
let adminTimer = null;
function armAdmin(left) {
  clearTimeout(adminTimer);
  if (left > 0) adminTimer = setTimeout(() => noteAdmin(false, 0), left * 1000 + 500);
}
function noteAdmin(on, left) {
  armAdmin(on ? left : 0);
  if (on === Boolean(state.admin)) return;
  const was = state.admin;
  showAdmin(on);
  if (was && !on) toast("Admin mode is off now: it turns itself off 12 hours after you turn it on, and when adlerOS restarts. A terminal you had keeps running for when it's back on.");
}

function adminDialog() {
  const password = el("input", { class: "field-input", type: "password", placeholder: "Your adlerOS password", autocomplete: "current-password", required: "" });
  const error = el("p", { class: "error", role: "alert" });
  const ok = el("button", { type: "submit", class: "button-destructive wide" }, "Turn on");
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const form = el("form", {}, password, error);
  const dialog = el("div", { class: "dialog material", role: "dialog", "aria-modal": "true" },
    el("h2", {}, "Turn on admin mode?"),
    el("p", {}, "You'll be able to restart and shut down this machine, delete apps, stop or change the ones your network needs (Pi-hole, Nginx Proxy Manager…), and use the terminal. It's on in this browser only (another device turns it on for itself) until you turn it off or log out, or for 12 hours."),
    form, el("div", { class: "dialog-actions" }, cancel, ok));
  cancel.addEventListener("click", closeModal);
  const submit = async (e) => {
    e.preventDefault();
    error.textContent = "";
    ok.disabled = true;
    const { status, body } = await setAdmin(true, password.value);
    ok.disabled = false;
    if (status === 200) return closeModal();
    error.textContent = status === 401 ? "That password is wrong."
      : status === 429 ? "Too many attempts. Try again in a few minutes." : body?.error || "That didn't work.";
    password.select();
  };
  form.addEventListener("submit", submit);
  ok.addEventListener("click", submit);
  openModal(dialog);
}

// --------------------------------------------------------------- dialogs

let modalCleanup = null;

function openModal(dialog, { dismissable = true, onClose } = {}) {
  closeModal();
  const modal = $("modal");
  modal.replaceChildren(dialog);
  modal.hidden = false;
  modal.onpointerdown = (e) => { if (dismissable && e.target === modal) closeModal(); };
  modalCleanup = onClose || null;
  dialog.querySelector("input, button.button-primary, button.button-destructive, button")?.focus();
}

function closeModal() {
  const modal = $("modal");
  if (modal.hidden) return;
  ghostOut(modal, { to: { opacity: 0 }, ms: 180 });
  modal.hidden = true;
  modal.replaceChildren();
  const cleanup = modalCleanup;
  modalCleanup = null;
  cleanup?.();
}

function confirmDialog({ title, body, button = "OK", destructive = false }) {
  return new Promise((resolve) => {
    let answered = false;
    const finish = (value) => { answered = true; closeModal(); resolve(value); };
    const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
    const ok = el("button", { type: "button", class: destructive ? "button-destructive wide" : "button-primary wide" }, button);
    cancel.addEventListener("click", () => finish(false));
    ok.addEventListener("click", () => finish(true));
    const dialog = el("div", { class: "dialog material", role: "alertdialog", "aria-modal": "true" },
      el("h2", {}, title), body ? el("p", {}, body) : "", el("div", { class: "dialog-actions" }, cancel, ok));
    openModal(dialog, { onClose: () => { if (!answered) resolve(false); } });
    ok.focus();
  });
}

function passwordDialog() {
  const current = el("input", { class: "field-input", type: "password", placeholder: "Current password", autocomplete: "current-password", required: "" });
  const next = el("input", { class: "field-input", type: "password", placeholder: "New password (8 or more characters)", autocomplete: "new-password", minlength: "8", required: "" });
  const again = el("input", { class: "field-input", type: "password", placeholder: "New password again", autocomplete: "new-password", required: "" });
  const error = el("p", { class: "error", role: "alert" });
  const save = el("button", { type: "submit", class: "button-primary wide" }, "Change password");
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const form = el("form", {}, current, next, again, error);
  const dialog = el("div", { class: "dialog material", role: "dialog", "aria-modal": "true" },
    el("h2", {}, "Change password"), el("p", {}, "Other browsers are logged out when it changes."),
    form, el("div", { class: "dialog-actions" }, cancel, save));
  cancel.addEventListener("click", closeModal);
  const submit = async (e) => {
    e.preventDefault();
    error.textContent = "";
    if (next.value.length < 8) return (error.textContent = "Use 8 or more characters.");
    if (next.value !== again.value) return (error.textContent = "The new passwords don't match.");
    save.disabled = true;
    const { status, body } = await api("/api/password", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ current: current.value, new: next.value }) });
    save.disabled = false;
    if (status === 200) {
      closeModal();
      toast("Password changed.");
      return;
    }
    error.textContent = status === 401 ? "The current password is wrong."
      : status === 429 ? "Too many attempts. Try again in a few minutes." : body?.error || "That didn't work.";
  };
  form.addEventListener("submit", submit);
  save.addEventListener("click", submit);
  openModal(dialog);
}

const STATUS_TEXT = { queued: "Waiting", running: "Running", done: "Done", failed: "Failed" };

// Actions that bring adlerOS back afresh: the page reloads after them, for
// the new version (its job is only done once the container is back).
const UPDATED = "Updated. Reloading adlerOS to show the new version…";
const RESTARTED = "Restarted. Reloading adlerOS…";
const RELOAD_AFTER = { update: UPDATED, "update-adleros": UPDATED, "restart-adleros": RESTARTED, "restart-adleros-homelab": RESTARTED };

function jobDialog(job, { onDone } = {}) {
  const title = el("h2", {}, job.label || job.action);
  const status = el("span", { class: "job-status" });
  const note = el("p", { class: "job-note" });
  const log = el("pre", { class: "job-log" });
  const close = el("button", { type: "button", class: "button-secondary" }, "Close");
  const dialog = el("div", { class: "dialog material job", role: "dialog", "aria-modal": "true" },
    el("div", { class: "job-head" }, title, status), note, log, el("div", { class: "dialog-actions" }, close));
  let timer = null;
  let finished = false;
  const since = Date.now();
  close.addEventListener("click", closeModal);

  const show = (j) => {
    status.className = `job-status ${j.status}`;
    status.textContent = STATUS_TEXT[j.status] || j.status;
    const atBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 30;
    log.textContent = (j.log || []).join("\n") || " ";
    if (atBottom) log.scrollTop = log.scrollHeight;
    if (j.status === "queued") {
      note.textContent = Date.now() - since > 15000
        ? `Still waiting for the helper. It's set up by ./install.sh (without --no-host); check it with: systemctl status ${helperUnit()}`
        : "Waiting for the helper to pick this up…";
    } else if (j.status === "running") {
      note.textContent = "You can close this; it keeps going in the background.";
    } else if (j.status === "failed") {
      note.textContent = j.error ? `It stopped: ${j.error}.` : "It stopped with an error; the log below says why.";
    }
    if (j.status === "done" && !finished) {
      finished = true;
      if (j.action === "reboot") return waitForRestart(note);
      if (j.action === "shutdown") return (note.textContent = "Shutting down. Your homelab is offline until it's switched back on.");
      if (RELOAD_AFTER[j.action]) {
        note.textContent = RELOAD_AFTER[j.action];
        return setTimeout(() => location.reload(), 2500);
      }
      note.textContent = (onDone && onDone(j)) || "Done.";
      loadSettings().then(() => settings.live.forEach((u) => u(settings.data)));
    }
    if (j.status === "failed") finished = true;
  };

  const poll = async () => {
    try {
      const { status: code, body } = await api(`/api/jobs/${job.id}`);
      if (code === 200 && body) show(body);
    } catch { /* the home screen may be restarting; keep trying */ }
    if (!finished) timer = setTimeout(poll, 1000);
  };
  show(job);
  openModal(dialog, { onClose: () => clearTimeout(timer) });
  poll();
}

// After a restart: wait for the home screen to go away, then come back.
function waitForRestart(note) {
  note.textContent = "Restarting. This page reloads when your homelab is back.";
  let wentDown = false;
  const check = async () => {
    try {
      const r = await fetch("/healthz", { cache: "no-store" });
      if (r.ok && wentDown) return location.reload();
      if (!r.ok) wentDown = true;
    } catch {
      wentDown = true;
    }
    setTimeout(check, 3000);
  };
  setTimeout(check, 3000);
}

// ------------------------------------------------------------- for search

// Settings rows as search results, so search finds "timezone" or "back up".
function settingsSearchResults(query) {
  if (!settings.catalog || !query) return [];
  const q = query.toLowerCase();
  return settings.catalog.rows
    .filter((r) => forMode(r) && [r.title, r.description, r.keywords || ""].join(" ").toLowerCase().includes(q))
    .slice(0, 4)
    .map((r) => ({ type: "setting", row: r }));
}

// ------------------------------------------------------------- wiring

$("settings-close").addEventListener("click", closeSettings);
$("settings-search").addEventListener("input", (e) => {
  settings.query = e.target.value;
  renderRows();
});
$("side-logout").addEventListener("click", confirmLogout);
document.querySelectorAll(".side-buttons [data-row]").forEach((b) => {
  b.addEventListener("click", () => {
    const row = settings.catalog?.rows.find((r) => r.id === b.dataset.row);
    if (row) runAction(row);
  });
});
$("apply-discard").addEventListener("click", discardPending);
$("apply-ok").addEventListener("click", applyPending);
// Escape closes the topmost thing: a dialog, then the settings window.
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (!$("modal").hidden) {
    e.stopImmediatePropagation();
    closeModal();
  } else if (isActive("settings") && $("search").hidden && $("menu").hidden && $("confirm").hidden) {
    e.stopImmediatePropagation();
    closeSettings();
  }
}, true);
registerWindow("settings", { title: "Settings", close: closeSettings, dock: "settings", size: [1100, 780] });
loadCatalog().catch(() => {});
