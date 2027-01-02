// Notifications: the bell at the top right of the desktop. adlerOS's server
// writes them: the machine's (an app went offline or came back, a backup or
// update finished or failed, the disk is filling up, it's running hot, Cup
// found updates) and your apps' (features/alerts.py: an event about to start,
// a task that's due, new mail…). This shows them, and pops new ones up at the
// top right; on a device that's allowed to (Settings), as the system's own
// while adlerOS is open in the background.
// Uses $, el, svg, api, toast, showLock, openStore, openSettings, openUsage,
// winLoad, winSave, desktopMode, and from menubar.js dndOn, mbUpdate, ncOpen,
// ncRender.
"use strict";

const NOTES_POLL_MS = 30000;

const notes = { items: [], seen: null, timer: null, opener: null };

const NOTE_ICONS = {
  offline: ["M12 9v4", "M12 17h.01", "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"],
  online: ["M20 6 9 17l-5-5"],
  "job-done": ["M20 6 9 17l-5-5"],
  "job-failed": ["M18 6 6 18", "m6 6 12 12"],
  disk: ["M22 12H2", "M5.5 5.1 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.5-6.9A2 2 0 0 0 16.8 4H7.2a2 2 0 0 0-1.7 1.1z"],
  heat: ["M14 14.8V4a2 2 0 1 0-4 0v10.8a4 4 0 1 0 4 0z"],
  updates: ["M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4", "m7 10 5 5 5-5", "M12 15V3"],
};

// Your apps' kinds: the app's name, its icon (static/dock) and what opens it.
const NOTE_APPS = {
  calendar: ["Calendar", () => openCalendar()], clock: ["Clock", () => openClock("alarms")], tasks: ["Tasks", () => openTasks()], mail: ["Mail", () => openMail()], contacts: ["Contacts", () => openContacts()],
  podcasts: ["Podcasts", () => openPodcasts()], videos: ["Videos", () => openVideos()], news: ["News", () => openNews()], sync: ["Sync", () => openSync()], chats: ["Chats", () => openChats()], hass: ["Home", () => openHass()], today: ["Overview", () => openToday()], documents: ["Documents", () => openDocuments()], week: ["Your Week", () => openWeek()], year: ["Wrapped", () => openWrapped()], automations: ["Automations", () => openAutomations()],
};
const noteApp = (kind) => (kind === "home" || kind === "home-alarm" ? "hass" : kind === "week" || kind === "year" ? "today" : NOTE_APPS[kind] ? kind : "");
const noteIcon = (n) => (noteApp(n.kind) ? el("img", { src: ownIcon(noteApp(n.kind)), alt: "", draggable: "false" }) : svg(NOTE_ICONS[n.kind] || NOTE_ICONS.online));

const OS_NOTES_KEY = "adleros.osNotes";
const BANNER_MS = 9000, BANNERS = 3;
const osNotesOn = () => winLoad(OS_NOTES_KEY, false) === true && window.Notification?.permission === "granted";

// Settings' switch: the browser asks you, once.
async function setOsNotes(on) {
  if (on && (!window.Notification || !window.isSecureContext)) { toast("This browser only allows it on an https address, and iPhones not at all."); on = false; }
  if (on && (await Notification.requestPermission()) !== "granted") { toast("The browser said no. Allow notifications for this page in its settings."); on = false; }
  winSave(OS_NOTES_KEY, on);
  return on;
}

// New ones, popped up. A danger at home stays until you close it.
function noteBanners(fresh) {
  if (osNotesOn() && (document.hidden || !document.hasFocus())) {
    for (const n of fresh.slice(0, BANNERS)) {
      try {
        const note = new Notification(n.title, { body: n.body, tag: n.id, icon: noteApp(n.kind) ? ownIcon(noteApp(n.kind)) : undefined, requireInteraction: n.kind === "home-alarm" });
        note.addEventListener("click", () => { window.focus(); note.close(); openTarget(n.open); });
      } catch { break; } // Android's Chrome has it, and refuses it to a page
    }
  }
  let box = $("note-banners");
  if (!box) document.body.append(box = el("div", { id: "note-banners", class: "note-banners", role: "status" }));
  for (const n of fresh.slice(0, BANNERS).reverse()) {
    const open = el("button", { type: "button", class: `note ${n.kind}` }, el("span", { class: `note-icon${noteApp(n.kind) ? " own" : ""}` }, noteIcon(n)),
      el("span", { class: "note-text" }, el("span", { class: "note-title", dir: "auto" }, n.title), n.body ? el("span", { class: "note-body", dir: "auto" }, n.body) : ""));
    const shut = el("button", { type: "button", class: "note-shut", "aria-label": "Close" }, svg(["M18 6 6 18", "m6 6 12 12"]));
    const banner = el("div", { class: "note-banner material" }, open, shut), away = () => banner.remove();
    let timer = 0;
    const wait = () => { clearTimeout(timer); if (n.kind !== "home-alarm") timer = setTimeout(away, BANNER_MS); };
    banner.addEventListener("pointerenter", () => clearTimeout(timer)); // reading it
    banner.addEventListener("pointerleave", wait);
    open.addEventListener("click", () => { away(); openTarget(n.open); });
    shut.addEventListener("click", away);
    box.prepend(banner);
    wait();
  }
  if (fresh.length > BANNERS) toast(`${fresh.length - BANNERS} more, under the bell.`);
}

function ago(seconds) {
  const s = Math.max(0, Math.round(Date.now() / 1000 - seconds));
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  const d = Math.floor(s / 86400);
  return d === 1 ? "yesterday" : `${d} days ago`;
}

function notesOpen() { return !$("notes").hidden; }

async function loadNotes() {
  const { status, body } = await api(`/api/notifications?tz=${encodeURIComponent(Intl.DateTimeFormat().resolvedOptions().timeZone || "")}`).catch(() => ({ status: 0 }));
  if (status === 401) return showLock();
  if (status !== 200 || !body) return;
  const fresh = notes.seen ? body.items.filter((n) => !n.read && !notes.seen.has(n.id)) : [];
  notes.seen = new Set(body.items.map((n) => n.id));
  notes.items = body.items;
  // New since the last look: say so, once.
  // (Do Not Disturb, in desktop mode's Control Center: no pop-up.)
  if (fresh.length && !$("desktop").hidden && !(desktopMode() && typeof dndOn === "function" && dndOn())) noteBanners(fresh);
  const badge = $("bell-count");
  badge.textContent = body.unread > 9 ? "9+" : String(body.unread);
  badge.hidden = !body.unread;
  $("bell").setAttribute("aria-label", body.unread ? `Notifications, ${body.unread} new` : "Notifications");
  if (notesOpen()) renderNotes();
  if (typeof mbUpdate === "function") {
    mbUpdate();
    if (ncOpen()) ncRender();
  }
}

function startNotes() {
  stopNotes();
  loadNotes();
  notes.timer = setInterval(() => { if (!document.hidden || osNotesOn()) loadNotes(); }, NOTES_POLL_MS);
}

function stopNotes() {
  clearInterval(notes.timer);
  notes.timer = null;
  closeNotes();
  $("note-banners")?.replaceChildren(); // locked: nothing of yours stays on show
}

function openTarget(target) {
  if (target?.startsWith("app:")) return NOTE_APPS[target.slice(4)]?.[1]();
  if (target === "app-store") return openStore();
  if (target === "live-usage") return openUsage();
  if (target === "settings") return openSettings();
  if (target?.startsWith("settings:")) return openSettings(target.slice("settings:".length));
}

function renderNotes() {
  const list = $("notes-list");
  if (!notes.items.length) {
    list.replaceChildren(el("p", { class: "notes-empty" }, "Nothing new. Events about to start, tasks that are due, new mail and the like show up here, and so does an app that goes offline or a disk that fills up."));
    return;
  }
  list.replaceChildren(...notes.items.map((n) => {
    const item = el("button", { type: "button", class: `note ${n.kind}${n.read ? "" : " unread"}` },
      el("span", { class: `note-icon${noteApp(n.kind) ? " own" : ""}` }, noteIcon(n)),
      el("span", { class: "note-text" }, el("span", { class: "note-title" }, n.title),
        n.body ? el("span", { class: "note-body" }, n.body) : "",
        el("span", { class: "note-time" }, ago(n.time))));
    item.addEventListener("click", () => {
      closeNotes();
      openTarget(n.open);
    });
    return menuOn(item, () => [{ label: "Open", run: () => item.click() }, { label: "Copy", run: () => copyText([n.title, n.body].filter(Boolean).join("\n")) }]);
  }));
}

async function openNotes() {
  closeMenu();
  notes.opener = document.activeElement;
  $("notes").hidden = false;
  renderNotes();
  ($("notes-list").querySelector("button") || $("notes-clear")).focus();
  if (notes.items.some((n) => !n.read)) {
    await api("/api/notifications", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ read: "all" }) }).catch(() => {});
    loadNotes();
  }
}

function closeNotes() {
  if (!notesOpen()) return;
  $("notes").hidden = true;
  if (notes.opener?.isConnected) notes.opener.focus({ preventScroll: true });
}

$("bell").addEventListener("click", () => (notesOpen() ? closeNotes() : openNotes()));
$("notes-clear").addEventListener("click", async () => {
  await api("/api/notifications", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ clear: true }) }).catch(() => {});
  notes.items = [];
  renderNotes();
  loadNotes();
});
document.addEventListener("pointerdown", (e) => {
  if (notesOpen() && !$("notes").contains(e.target) && !$("bell").contains(e.target)) closeNotes();
});
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !notesOpen() || !$("modal").hidden) return;
  e.stopImmediatePropagation();
  closeNotes();
}, true);
