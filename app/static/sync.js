// Sync: Syncthing's folders and devices (sync-folder.js has one of each, and
// the dialogs), what changed lately, and the conflicts (sync-conflicts.js).
// Taking a folder or device out leaves its files where they are.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, menuOn, copyText, confirmDialog, tdLine, tdAgo, lkGet, moMany, bytes, isOpen,
// storeHas, serviceApp, gtButton, gtDialog, gtLong, syFolder, syDevice, syAdd, syAccept,
// syFolderMenu, syDeviceMenu, syConflicts, syConflict, state, LB_ICONS, WR_ICONS.
"use strict";

const SY_VIEWS = [["folders", "Folders"], ["devices", "Devices"], ["changes", "Changes"], ["conflicts", "Conflicts"]];
const SY_LOOK_MS = 8000;
// What a state is called, and its colour: good, busy, wait or bad.
const SY_STATES = { ok: ["Up to date", "good"], behind: ["Something's missing", "wait"], paused: ["Paused", "off"], error: ["Stopped", "bad"], errors: ["Some files can't be synced", "bad"], scanning: ["Looking for changes", "busy"], syncing: ["Syncing", "busy"], "sync-preparing": ["Getting ready", "busy"], cleaning: ["Cleaning up old versions", "busy"], starting: ["Starting", "busy"] };
const sy = { built: false, at: { view: "folders" }, trail: [], status: null, all: null, before: null, speed: {}, drawn: "", ask: 0, asking: 0, timer: null };

function openSync({ view = "", folder = "" } = {}) {
  syBuild();
  sy.trail = [];
  sy.at = folder ? { view: "folder", id: folder } : { view: view || "folders" };
  openWindow("sync");
  syLoad();
  clearInterval(sy.timer);
  sy.timer = setInterval(sySoon, SY_LOOK_MS);
}
function closeSync() { clearInterval(sy.timer); closeWindow("sync"); }
function toggleSync() { toggleWindow("sync", openSync); }

function syBuild() {
  if (sy.built) return;
  sy.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Sync" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeSync);
  document.body.insertBefore(el("section", { id: "sync", class: "sheet music-app today-app sync-app", "aria-label": "Sync", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "sy-main", tabindex: "-1" })), $("modal"));
  registerWindow("sync", { title: "Sync", close: closeSync, hide: closeSync, dock: "sync", size: [1000, 780] });
}

// ------------------------------------------------------------ asking, going

const syAsk = (path, more) => lkGet(`/api/sync/${path}${more ? `?${new URLSearchParams(more)}` : ""}`);
// Gives whether it worked, after saying why not. error: where to say it, in a dialog.
async function syPost(path, what, error = null) {
  const { status, body } = await api(`/api/sync/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 200) return body;
  const why = body?.error || "adlerOS's server didn't answer.";
  if (error) error.textContent = why; else toast(why);
  return null;
}
async function syDo(what, says = "", error = null) {
  const done = await syPost("change", what, error);
  if (done && says) toast(says);
  if (done) syLoad();
  return done;
}

function syGo(at) { sy.trail.push(sy.at); sy.at = at; syLoad(); }
function syBack() { sy.at = sy.trail.pop() || { view: "folders" }; syLoad(); }
const SY_LIVE = ["folders", "devices", "folder", "device"];
// Every few seconds, while it's looked at and nothing is open over it.
function sySoon() {
  if (!isOpen("sync")) return clearInterval(sy.timer);
  if (document.hidden || !SY_LIVE.includes(sy.at.view) || !sy.status?.configured || !$("modal").hidden || !$("menu").hidden) return;
  syLoad(true);
}

// soon: the same page again, drawn only if something's different.
async function syLoad(soon = false) {
  if (soon && sy.asking) return; // a slow answer is still on its way: another question would throw it away
  sy.asking++;
  const main = $("sy-main"), ask = ++sy.ask, at = sy.at;
  if (!soon) { main.setAttribute("aria-busy", "true"); if (!main.childElementCount) main.replaceChildren(el("p", { class: "td-none" }, "Looking…")); }
  try {
    if (!sy.status?.ok) sy.status = await syAsk("status");
    let made, key = "";
    if (!sy.status.configured) made = syEmpty;
    else if (SY_LIVE.includes(at.view)) {
      const all = await syAsk("all"), one = at.view === "folder" ? await syAsk("folder", { id: at.id }) : null;
      if (ask !== sy.ask) return;
      sySpeeds(all);
      sy.all = all;
      // Counters that always move aren't a difference.
      key = JSON.stringify([at, all.folders, all.asking, one, Math.floor(Date.now() / 60000), all.devices.map((d) => ({ ...d, at: 0, inBytes: 0, outBytes: 0, seen: d.connected ? "" : d.seen, speed: sySpeed(d) }))]);
      made = { folders: syFolders, devices: syDevices, folder: () => syFolder(one), device: () => syDevice(all.devices.find((d) => d.id === at.id)) }[at.view];
    } else { const got = await { changes: syChanges, conflicts: syConflicts, conflict: syConflict }[at.view](at); made = () => got; }
    if (ask !== sy.ask || (soon && key === sy.drawn)) return;
    sy.drawn = key;
    const top = soon ? main.scrollTop : 0, on = soon && main.contains(document.activeElement) ? document.activeElement.dataset.k : "";
    main.replaceChildren(...made());
    main.scrollTop = top;
    if (on) [...main.querySelectorAll("[data-k]")].find((x) => x.dataset.k === on)?.focus({ preventScroll: true });
  } catch (e) {
    if (ask !== sy.ask) return;
    sy.status = null; // asked again next time
    sy.drawn = "";
    main.replaceChildren(syHead("Sync", ""), el("p", { class: "td-none" }, e.message), gtButton("Try again", () => syLoad()));
  }
  finally { sy.asking--; }
  if (ask === sy.ask) main.removeAttribute("aria-busy");
}

function syEmpty() {
  const absent = sy.status.error === "noapp";
  return [el("header", { class: "td-head" }, el("div", {}, el("h1", {}, "Sync"))), el("div", { class: "td-part wr-empty" },
    el("p", {}, absent ? `Sync shows what Syncthing does, which keeps folders the same on all your devices.${storeHas("syncthing") ? " Install it from the App Store, or connect one that's somewhere else." : " It isn't among your apps here, so connect it with its address."}` : "Syncthing is installed. With its API key, Sync shows your folders and devices, and settles conflicts."),
    gtButton("Connect Syncthing", syConnect), ...(absent ? [gtButton("Look again", () => syLoad())] : []))];
}

function syHead(title, small, ...buttons) {
  const inside = !SY_VIEWS.some(([id]) => id === sy.at.view), before = sy.trail.at(-1);
  const views = inside ? "" : el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...SY_VIEWS.map(([id, name]) => { const b = gtButton(name, () => { sy.trail = []; sy.at = { view: id }; syLoad(); }, ""); b.setAttribute("aria-pressed", String(sy.at.view === id)); b.dataset.k = `view-${id}`; return b; }));
  const says = SY_VIEWS.find(([id]) => id === before?.view)?.[1] || (before?.view === "folder" ? "Folder" : before?.view === "device" ? "Device" : "Folders");
  return el("header", { class: "td-head" }, inside ? gtButton(`‹ ${says}`, syBack) : "", el("div", {}, el("p", { dir: "auto" }, small), el("h1", { dir: "auto" }, title)), ...buttons, views);
}
function syMore(items) {
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More", "data-k": "more" }, svg(WR_ICONS.more));
  more.addEventListener("click", () => { const b = more.getBoundingClientRect(); openMenu(b.left, b.bottom + 4, items().filter(Boolean)); });
  return more;
}

// --------------------------------------------------------------- pieces

const sySay = (f) => (f.state.endsWith("-waiting") ? ["Waiting its turn", "busy"] : SY_STATES[f.state] || [f.state, "busy"]);
function syChip(f) { const [says, kind] = sySay(f); return el("span", { class: `sy-chip ${kind}` }, says); }
const syPercent = (n) => `${n >= 100 ? 100 : Math.min(99.9, Math.floor(n * 10) / 10)}%`;
function syBar(part, label) { return el("div", { class: "sy-bar", role: "progressbar", "aria-label": label, "aria-valuemin": "0", "aria-valuemax": "100", "aria-valuenow": String(Math.floor(part)) }, el("i", { style: `width: ${Math.max(0, Math.min(100, part))}%` })); }
const syShare = (f) => (f.bytes ? (100 * f.done) / f.bytes : f.need ? 0 : 100);
const syNeeds = (x) => (x.need ? `${moMany(x.need, "file")} missing${x.needBytes ? `, ${bytes(x.needBytes)}` : ""}` : "");

// Bytes a second, from two looks at a connection's counters.
function sySpeeds(all) {
  for (const d of all.devices) {
    const b = sy.before?.devices.find((x) => x.id === d.id), s = b && (new Date(d.at) - new Date(b.at)) / 1000;
    if (!d.connected || !b?.connected || d.inBytes < b.inBytes || d.outBytes < b.outBytes) delete sy.speed[d.id];
    else if (s >= 1) sy.speed[d.id] = { in: (d.inBytes - b.inBytes) / s, out: (d.outBytes - b.outBytes) / s };
    else if (b) Object.assign(d, { at: b.at, inBytes: b.inBytes, outBytes: b.outBytes }); // too soon to tell: measured from the first one
  }
  sy.before = all;
}
function sySpeed(d) { // under 1 KB a second it's only saying hello
  const s = sy.speed[d.id];
  return s ? [s.in >= 1000 && `↓ ${bytes(Math.round(s.in))}/s`, s.out >= 1000 && `↑ ${bytes(Math.round(s.out))}/s`].filter(Boolean).join("  ") : "";
}

// ------------------------------------------------------- folders, devices

function syAsking() {
  const { devices, folders } = sy.all.asking, row = (title, sub, yes, no, menu) => menuOn(el("div", { class: "sy-ask" }, el("div", { class: "td-words" }, el("b", { dir: "auto" }, title), el("small", { dir: "auto" }, sub)), gtButton("Ignore", no), gtButton("Accept…", yes, "chip-button primary")), menu);
  const named = (id) => sy.all.devices.find((d) => d.id === id)?.name || id.slice(0, 7);
  const rows = [...devices.map((d) => { const yes = () => syAdd(d), no = () => syIgnoreDevice(d); return row(`${d.name} wants to connect`, `${d.id.slice(0, 15)}… from ${d.address}, ${tdAgo(d.at)}`, yes, no, () => [{ label: "Accept…", run: yes }, { label: "Ignore", run: no }, { label: "Copy its ID", run: () => copyText(d.id) }]); }),
    ...folders.map((f) => { const yes = () => syAccept(f), no = () => syIgnoreFolder(f, named(f.device)); return row(`${named(f.device)} shares ${f.name}`, `${sy.all.folders.some((x) => x.id === f.id) ? "You have this folder already" : "A folder you don't have yet"}${f.encrypted ? ", encrypted" : ""}, ${tdAgo(f.at)}`, yes, no, () => [{ label: "Accept…", run: yes }, { label: "Ignore", run: no }]); })];
  return rows.length ? [el("section", { class: "td-part sy-asking" }, el("h2", { class: "lb-title" }, "Asking to be let in"), ...rows)] : [];
}
async function syIgnoreDevice(d) {
  if (await confirmDialog({ title: `Ignore ${d.name}?`, body: "adlerOS doesn't show it or tell you about it again. Under Devices, in the menu at the top, you can take that back. Syncthing's own page may still show it.", button: "Ignore" })) syDo({ do: "ignore-device", device: d.id, name: d.name });
}
async function syIgnoreFolder(f, from) {
  if (await confirmDialog({ title: `Ignore ${f.name}?`, body: `Syncthing doesn't offer you this folder from ${from} again. Its settings for that device can take it back.`, button: "Ignore" })) syDo({ do: "ignore-folder", folder: f.id, device: f.device });
}

// Pausing everything pauses the devices, so nothing goes in or out.
function syAllMenu() {
  const { devices, asking, me } = sy.all, page = serviceApp("syncthing")?.url;
  return [{ label: "Look for changes everywhere", run: () => syDo({ do: "scan" }, "Looking through all folders.") },
    devices.some((d) => !d.paused) && { label: "Pause everything", run: () => syDo({ do: "pause" }, "Every device is paused.") }, devices.some((d) => d.paused) && { label: "Resume everything", run: () => syDo({ do: "resume" }, "Every device goes on.") },
    { label: "Add a device…", run: () => syAdd() }, { label: "Copy this device's ID", run: () => copyText(me.id) },
    ...asking.ignored.map((d) => ({ label: `Stop ignoring ${d.name}`, run: () => syDo({ do: "unignore-device", device: d.id }, "It shows again the next time it asks.") })),
    page && { label: "Open Syncthing", run: () => window.open(page, "_blank", "noopener,noreferrer") }];
}
function syTop(title, small) {
  const { devices } = sy.all, off = devices.length > 0 && devices.every((d) => d.paused);
  return syHead(title, small, ...(devices.length ? [gtButton(off ? "Resume everything" : "Pause everything", () => syDo({ do: off ? "resume" : "pause" }, off ? "Every device goes on." : "Every device is paused."))] : []), syMore(syAllMenu));
}

function syFolders() {
  const { folders, devices, me } = sy.all, on = devices.filter((d) => d.connected).length;
  const cards = folders.map((f) => {
    const go = () => syGo({ view: "folder", id: f.id }), b = gtButton("", go, "gt-card sy-card");
    b.dataset.k = `folder-${f.id}`;
    b.append(el("span", { class: "gt-card-top" }, el("b", { dir: "auto" }, f.name), syChip(f)), el("small", {}, f.paused ? "Not looked at while it's paused" : `${moMany(f.files, "file")}, ${bytes(f.bytes)}`));
    if (f.need && !f.paused) b.append(syBar(syShare(f), `${f.name}, how much is here`));
    b.append(el("p", { dir: "auto", class: f.error ? "sy-wrong" : "" }, f.error || [syNeeds(f), f.errors && `${moMany(f.errors, "file")} can't be synced`, f.changed && `${moMany(f.changed, "change")} only here`].filter(Boolean).join(". ") || (f.last.file ? `${f.last.gone ? "Deleted " : ""}${f.last.file.split("/").pop()}, ${tdAgo(f.last.at)}` : "")),
      el("small", { dir: "auto" }, f.devices.length ? `With ${f.devices.map((d) => d.name).join(", ")}` : "Not shared with a device"));
    return menuOn(b, () => [{ label: "Open", run: go }, ...syFolderMenu(f)]);
  });
  return [syTop("Sync", [me.name, devices.length ? `${on} of ${moMany(devices.length, "device")} connected` : ""].filter(Boolean).join(" · ")), ...syAsking(), cards.length ? el("div", { class: "gt-grid" }, ...cards) : el("p", { class: "td-none" }, "No folders yet. Add one in Syncthing, or accept one that another device shares, and it's here.")];
}

function syDevices() {
  const { devices, me } = sy.all;
  const rows = devices.map((d) => {
    const go = () => syGo({ view: "device", id: d.id });
    const line = tdLine({ title: d.name, sub: [d.paused ? "Paused" : d.connected ? d.way : d.seen ? `Last seen ${tdAgo(d.seen)}` : "Never seen", d.folders.length ? moMany(d.folders.length, "folder") : "No folders", d.connected && sySpeed(d)].filter(Boolean).join(" · "), side: d.folders.length ? (d.has === null ? "Counting…" : d.need ? `${syPercent(d.has)}, ${bytes(d.needBytes)} to go` : "Has everything") : "",
      mark: el("i", { class: `sy-dot ${d.paused ? "off" : d.connected ? "good" : ""}`, title: d.paused ? "Paused" : d.connected ? "Connected" : "Not connected" }), run: go, menu: () => [{ label: "Open", run: go }, ...syDeviceMenu(d)] });
    line.dataset.k = `device-${d.id}`;
    return line;
  });
  const mine = menuOn(el("div", { class: "td-part sy-me" }, el("div", { class: "td-words" }, el("b", { dir: "auto" }, me.name || "This device"), el("small", {}, "This device's ID, to add it on another one"), el("code", {}, me.id)), gtButton("Copy", () => copyText(me.id))), () => [{ label: "Copy its ID", run: () => copyText(me.id) }]);
  return [syTop("Devices", devices.length ? `${devices.filter((d) => d.connected).length} connected` : ""), ...syAsking(), mine, rows.length ? el("div", { class: "td-part gt-rows" }, ...rows) : el("p", { class: "td-none" }, "No other devices yet."), gtButton("Add a device…", () => syAdd())];
}

async function syChanges() {
  const { changes } = await syAsk("changes");
  const rows = changes.map((c) => {
    const go = () => syGo({ view: "folder", id: c.folder });
    return tdLine({ title: c.path, sub: [`${c.did === "deleted" ? "Deleted" : "Changed"} ${c.by ? `by ${c.by}` : "here"}`, c.name].join(" · "), side: tdAgo(c.at), mark: el("i", { class: `sy-dot ${c.did === "deleted" ? "bad" : c.by ? "busy" : "good"}` }), run: go, menu: () => [{ label: "Open the folder", run: go }, { label: "Copy its path", run: () => copyText(c.path) }] });
  });
  return [syHead("Changes", "Since Syncthing started"), rows.length ? el("div", { class: "td-part gt-rows" }, ...rows) : el("p", { class: "td-none" }, "Nothing has changed since Syncthing started.")];
}

async function syConnect() {
  const now = await syAsk("status").catch(() => ({}));
  const key = el("input", { class: "field-input wide-input", type: "password", placeholder: "API key", "aria-label": "Syncthing's API key", autocomplete: "off", spellcheck: "false" });
  const url = el("input", { class: "field-input wide-input", type: "url", placeholder: "http://100.64.0.1:8384", "aria-label": "Syncthing's address", spellcheck: "false" });
  gtDialog("Connect Syncthing", "Its API key is in Syncthing, under Actions, Settings, General. The key may do everything in Syncthing, so adlerOS keeps it on your server and doesn't show it again.", now.url ? [key] : [key, url], "Connect", async (error) => {
    if (!key.value.trim()) { key.focus(); return false; }
    if (!await syPost("connect", { key: key.value.trim(), url: url.value.trim() }, error)) return false;
    toast("Syncthing is connected.");
    sy.status = null;
    if (isOpen("sync")) syLoad();
    return true;
  });
}
