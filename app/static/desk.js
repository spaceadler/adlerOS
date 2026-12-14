// The desktop in desktop mode: your Desktop folder (a homelab's mailbox/) as
// icons, in columns from the top left like any desktop. Double-click (or
// Enter, or a tap) opens one; right-click (or m) has the rest. Drag one to
// put it somewhere else (each computer remembers where), onto a folder to
// move it in there, or onto the Files window to move it to the folder that
// shows. Drop files from your computer on it to put them there. It looks
// again every so often, so files that arrive another way (Syncthing) show up.
// A click picks an icon (Ctrl adds one, Shift those between), a box dragged
// across it picks those it touches; then Delete, Ctrl+C, Ctrl+X and a drag
// are for all of them.
// Uses $, el, svg, api, toast, desktopMode, openFiles, openEntry, editFile,
// downloadFile, shareFile, unshareFile, clip, paste, renamePath, deletePaths,
// newFolder, newTextFile, uploadFiles, openMenu, menuFor, FILE_ICONS, files,
// filesPost, watchTask, refreshFiles.
"use strict";

const desk = { entries: [], on: false, timer: null, at: 0, drag: null, sel: new Set(), anchor: null };
const DESK_REFRESH_MS = 15000;
// The desktop's grid: columns an icon wide, and rows half an icon tall, so
// an icon takes two of them and a widget (three columns wide) three: a row
// and a half. Places are [column, half row], the top left one an item takes.
const DESK_PLACES_KEY = "adleros.deskPlaces"; // {file name: [column, half row]}, this computer's
const DESK_CELL = { w: 96, h: 51, gapX: 10, gapY: 6 }; // as in css/windows.css
const ICON_ROWS = 2;
const DESK_WIDGETS_KEY = "adleros.deskWidgets"; // [{key, id, cell: [column, half row]}], this computer's
const DESK_WIDGET = { cols: 3, rows: 3 }; // unless its catalog entry says ("size": [columns, half rows])
function widgetSize(id) {
  const size = widgetDef(id)?.size;
  return Array.isArray(size) ? { cols: size[0], rows: size[1] } : DESK_WIDGET;
}
// From before the half rows: whole rows, once, into half ones.
try {
  if (localStorage.getItem("adleros.deskGrid") !== "half") {
    const half = (cell) => [cell[0], (cell[1] - 1) * 2 + 1];
    const places = JSON.parse(localStorage.getItem(DESK_PLACES_KEY) || "{}");
    for (const name of Object.keys(places)) places[name] = half(places[name]);
    localStorage.setItem(DESK_PLACES_KEY, JSON.stringify(places));
    const list = JSON.parse(localStorage.getItem(DESK_WIDGETS_KEY) || "[]");
    localStorage.setItem(DESK_WIDGETS_KEY, JSON.stringify(list.map((w) => ({ ...w, cell: half(w.cell) }))));
    localStorage.setItem("adleros.deskGrid", "half");
  }
} catch { /* nothing kept, nothing to change */ }
desk.widgets = new Map(); // key -> {node, update}, kept between redraws
// Apps put on the desktop (All apps → Add to desktop): their pin ids (an
// app's id, or adleros:files…), this computer's; placed like files, as "app:<id>".
const DESK_APPS_KEY = "adleros.deskApps";

function deskApps() {
  try {
    const list = JSON.parse(localStorage.getItem(DESK_APPS_KEY));
    return Array.isArray(list) ? list.filter((id) => typeof id === "string") : [];
  } catch {
    return [];
  }
}
function onDesk(id) { return deskApps().includes(id); }
function setOnDesk(id, on) {
  const list = deskApps().filter((x) => x !== id);
  try { localStorage.setItem(DESK_APPS_KEY, JSON.stringify(on ? [...list, id] : list)); } catch { /* not kept */ }
  if (!on) {
    const places = deskPlaces();
    delete places[`app:${id}`];
    saveDeskPlaces(places);
  }
  toast(on ? `${pinName(id)} is on the desktop.` : `${pinName(id)} is off the desktop.`);
  renderDesk();
}
const pinName = (id) => { const p = pinFor(id); return p?.builtin ? p.builtin.name : p?.name || id; };

// Your own folder, named after you (Settings → Name): User, in My Computer.
// Always on the desktop; it moves about like an app, but doesn't go.
const DESK_HOME = "adleros:home";
function deskHomeNode(places) {
  const name = state.name || "User";
  const icon = el("button", { type: "button", class: "desk-icon desk-app desk-home", "data-desk-app": DESK_HOME, title: `${name}: your files (User)` },
    el("span", { class: "desk-glyph file-icon folder" }, svg(FILE_ICONS.folder)), el("span", { class: "desk-name" }, name));
  const at = places[`app:${DESK_HOME}`];
  if (at && at[1] <= deskRows() - ICON_ROWS + 1) placeIcon(icon, at);
  icon.addEventListener("dblclick", () => openFiles("/user"));
  icon.addEventListener("click", () => { if (matchMedia("(pointer: coarse)").matches) openFiles("/user"); });
  icon.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); openFiles("/user"); } });
  return icon;
}

function deskAppNodes() {
  const places = deskPlaces();
  return [deskHomeNode(places), ...deskApps().map(pinFor).filter(Boolean).map((p) => {
    const name = p.builtin ? p.builtin.name : p.name;
    const glyph = p.builtin
      ? el("span", { class: "desk-glyph desk-app-glyph builtin" }, el("img", { src: `/api/dock-icon/${p.builtin.icon}`, alt: "" }))
      : el("span", { class: "desk-glyph desk-app-glyph" }, plateFor(p));
    const icon = el("button", { type: "button", class: `desk-icon desk-app${p.up === false ? " offline" : ""}`, "data-desk-app": p.id, title: name },
      glyph, el("span", { class: "desk-name" }, name));
    const at = places[`app:${p.id}`];
    if (at && at[1] <= deskRows() - ICON_ROWS + 1) placeIcon(icon, at);
    const open = () => (p.builtin ? p.builtin.open() : openApp(p));
    icon.addEventListener("dblclick", open);
    icon.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); open(); } });
    return icon;
  })];
}

function deskWidgetList() {
  try {
    const list = JSON.parse(localStorage.getItem(DESK_WIDGETS_KEY));
    return Array.isArray(list) ? list.filter((w) => w && typeof w.key === "string" && Array.isArray(w.cell)) : [];
  } catch {
    return [];
  }
}
function saveDeskWidgets(list) {
  try { localStorage.setItem(DESK_WIDGETS_KEY, JSON.stringify(list)); } catch { /* not kept */ }
}
function deskCols() {
  return Math.max(DESK_WIDGET.cols, Math.floor(($("desk").clientWidth + DESK_CELL.gapX) / (DESK_CELL.w + DESK_CELL.gapX)));
}
// Whether a cell is under one of the desktop's widgets (but `except`).
function underWidget(cell, except) {
  return deskWidgetList().some((w) => {
    const z = widgetSize(w.id);
    return w.key !== except && cell[0] >= w.cell[0] && cell[0] < w.cell[0] + z.cols && cell[1] >= w.cell[1] && cell[1] < w.cell[1] + z.rows;
  });
}
function fitsWidget(cell, except, size = DESK_WIDGET) {
  if (cell[0] < 1 || cell[1] < 1 || cell[1] + size.rows - 1 > deskRows()) return false;
  for (let c = 0; c < size.cols; c++) for (let r = 0; r < size.rows; r++) {
    if (underWidget([cell[0] + c, cell[1] + r], except)) return false;
  }
  return true;
}
// The nearest place a widget fits, starting from where you wanted it: up or
// down that column before another column (a column is wider than a half row).
function widgetSpot(want, except, size = DESK_WIDGET) {
  const rows = deskRows();
  const start = [Math.max(1, want[0]), Math.min(Math.max(1, want[1]), Math.max(1, rows - size.rows + 1))];
  let best = null;
  for (let col = 1; col <= deskCols() + size.cols; col++) {
    for (let row = 1; row <= rows; row++) {
      const cost = Math.abs(col - start[0]) * 4 + Math.abs(row - start[1]);
      if ((!best || cost < best.cost) && fitsWidget([col, row], except, size)) best = { cell: [col, row], cost };
    }
  }
  return best ? best.cell : start;
}
// Whether an icon there would be (partly) under a widget.
function iconUnderWidget(cell) {
  return underWidget(cell) || underWidget([cell[0], cell[1] + ICON_ROWS - 1]);
}
// Icons you'd put where a widget now is go back in with the rest.
// Two widgets on top of each other (one grew: the search bar got wider):
// the later one moves to the nearest place that's free.
function separateWidgets() {
  const list = deskWidgetList();
  list.forEach((w, i) => {
    const z = widgetSize(w.id);
    const hit = list.slice(0, i).some((o) => {
      const y = widgetSize(o.id);
      return w.cell[0] < o.cell[0] + y.cols && o.cell[0] < w.cell[0] + z.cols && w.cell[1] < o.cell[1] + y.rows && o.cell[1] < w.cell[1] + z.rows;
    });
    if (!hit) return;
    w.cell = widgetSpot(w.cell, w.key, z);
    saveDeskWidgets(list);
  });
}

// (Icons a widget now covers: deskLayout moves each to the nearest free cell.)
function clearUnderWidgets() {
  separateWidgets();
}

function addDeskWidget(id, cell) {
  const list = deskWidgetList();
  const size = widgetSize(id);
  const want = cell || [Math.max(1, deskCols() - size.cols + 1), 1];
  list.push({ key: Math.random().toString(36).slice(2, 10), id, cell: widgetSpot(want, undefined, size) });
  saveDeskWidgets(list);
  clearUnderWidgets();
  renderDesk();
}

function removeDeskWidget(key) {
  saveDeskWidgets(deskWidgetList().filter((w) => w.key !== key));
  desk.widgets.delete(key);
  renderDesk();
}

function deskWidgetNodes() {
  const list = deskWidgetList();
  for (const key of desk.widgets.keys()) if (!list.some((w) => w.key === key)) desk.widgets.delete(key);
  return list.map((w) => {
    const def = widgetDef(w.id);
    if (!def) return null;
    let made = desk.widgets.get(w.key);
    if (!made) {
      const widget = widgetNode(def);
      if (!widget) return null;
      made = { node: el("div", { class: `desk-widget${def.type === "search" ? " desk-search" : ""}`, "data-desk-widget": w.key }, widget.node), update: widget.update };
      desk.widgets.set(w.key, made);
    }
    const z = widgetSize(w.id);
    const row = Math.min(w.cell[1], Math.max(1, deskRows() - z.rows + 1));
    made.node.style.gridColumn = `${w.cell[0]} / span ${z.cols}`;
    made.node.style.gridRow = `${row} / span ${z.rows}`;
    if (widgets.data) made.update(widgets.data);
    return made.node;
  }).filter(Boolean);
}

function updateDeskWidgets(data) {
  if (!desktopMode()) return;
  for (const made of desk.widgets.values()) made.update(data);
}

// Right-click → Add widget…: the same widgets as the home screen's.
async function deskWidgetPicker(cell) {
  await loadWidgetCatalog();
  if (!widgets.data) await refreshWidgets();
  const grid = el("div", { class: "picker-grid" }, ...widgets.catalog.widgets.map((w) => {
    const made = widgetNode(w, { preview: true });
    if (!made) return "";
    const option = el("button", { type: "button", class: "picker-option", title: w.description || w.label }, made.node);
    option.addEventListener("click", () => {
      closeModal();
      addDeskWidget(w.id, cell);
    });
    return option;
  }));
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material widget-picker", role: "dialog", "aria-modal": "true", "aria-label": "Add a widget" },
    el("div", { class: "picker-head" }, el("h2", {}, "Add a widget")),
    el("p", { class: "picker-note" }, "It goes on the desktop, three icons wide and a row and a half tall: drag it where you want it."),
    grid, el("div", { class: "dialog-actions" }, cancel)));
  grid.querySelector("button")?.focus();
}

function deskPlaces() {
  try { return JSON.parse(localStorage.getItem(DESK_PLACES_KEY)) || {}; } catch { return {}; }
}
function saveDeskPlaces(places) {
  try { localStorage.setItem(DESK_PLACES_KEY, JSON.stringify(places)); } catch { /* private window: not kept */ }
}
function deskRows() {
  return Math.max(ICON_ROWS, Math.floor(($("desk").clientHeight + DESK_CELL.gapY) / (DESK_CELL.h + DESK_CELL.gapY)));
}
function placeIcon(icon, at) {
  icon.style.gridColumn = at ? String(at[0]) : "";
  icon.style.gridRow = at ? `${at[1]} / span ${ICON_ROWS}` : "";
}
// An icon on the desktop by its place's name (a file's, or app:<id>).
function deskNode(name) {
  return $("desk").querySelector(name.startsWith("app:") ? `[data-desk-app="${CSS.escape(name.slice(4))}"]`
    : `[data-file="${CSS.escape(`/desktop/${name}`)}"]`);
}
const iconsOverlap = (a, b) => a[0] === b[0] && Math.abs(a[1] - b[1]) < ICON_ROWS;

// Every icon has a cell of its own, as on Windows: where you put it, or, new,
// the first free one (down the first column, then the next): your folder
// first, then the files, then the apps. Nothing moves because something
// else did: a drop on a taken cell puts what you dropped in the nearest
// free one. Rows go by an icon's height (two half rows), so icons never
// half-overlap; widgets take what they cover.
const placeKey = (icon) => (icon.dataset.file ? icon.dataset.file.slice("/desktop/".length) : `app:${icon.dataset.deskApp}`);
const slotRow = (r) => Math.max(1, r % 2 ? r : r - 1);
function deskOrder() {
  const icons = deskIcons();
  return [...icons.filter((i) => i.dataset.deskApp === DESK_HOME), ...icons.filter((i) => i.dataset.file),
    ...icons.filter((i) => i.dataset.deskApp && i.dataset.deskApp !== DESK_HOME)];
}
// What's taken (half-row cells, "col,row"): the widgets, and the icons kept
// in `places` (but those in `except`).
function deskTaken(places, except = new Set()) {
  const taken = new Set();
  for (const w of deskWidgetList()) {
    const z = widgetSize(w.id);
    for (let c = 0; c < z.cols; c++) for (let r = 0; r < z.rows; r++) taken.add(`${w.cell[0] + c},${w.cell[1] + r}`);
  }
  for (const icon of deskIcons()) {
    const key = placeKey(icon);
    const at = places[key];
    if (at && !except.has(key)) for (let r = 0; r < ICON_ROWS; r++) taken.add(`${at[0]},${at[1] + r}`);
  }
  return taken;
}
function cellFree(taken, at) {
  if (at[0] < 1 || at[1] < 1 || at[1] + ICON_ROWS - 1 > deskRows()) return false;
  for (let r = 0; r < ICON_ROWS; r++) if (taken.has(`${at[0]},${at[1] + r}`)) return false;
  return true;
}
// The free cell nearest `want`: up and down its column before the next one.
function nearestFree(taken, want) {
  const rows = deskRows();
  let best = null;
  for (let c = 1; c <= deskCols() + 30; c++) {
    if (best && (c - want[0]) * 4 > best.cost) break;
    for (let r = 1; r + ICON_ROWS - 1 <= rows; r += ICON_ROWS) {
      const cost = Math.abs(c - want[0]) * 4 + Math.abs(r - want[1]);
      if ((!best || cost < best.cost) && cellFree(taken, [c, r])) best = { at: [c, r], cost };
    }
  }
  return best ? best.at : want;
}
// The first free cell: down the first column, then the next.
function firstFree(taken) {
  for (let c = 1; c <= deskCols() + 30; c++) {
    for (let r = 1; r + ICON_ROWS - 1 <= deskRows(); r += ICON_ROWS) if (cellFree(taken, [c, r])) return [c, r];
  }
  return [1, 1];
}
// Each icon to its cell, and every cell kept (a new icon's too, so it
// stays). First every icon whose cell is its own (in order: your folder,
// files, apps), then the rest (new ones, two kept on one cell, one under a
// widget) each to a free one.
function deskLayout() {
  // Not on screen yet (no size to go by): nothing placed, nothing kept.
  if (!desktopMode() || !$("desk").clientHeight) return;
  const places = deskPlaces();
  const taken = deskTaken({});
  let save = false;
  const mark = (at) => { for (let r = 0; r < ICON_ROWS; r++) taken.add(`${at[0]},${at[1] + r}`); };
  const later = [];
  for (const icon of deskOrder()) {
    const key = placeKey(icon);
    const at = places[key] && [places[key][0], slotRow(places[key][1])];
    if (at && at[1] + ICON_ROWS - 1 > deskRows()) { later.push([icon, key, at, true]); continue; } // below the bottom
    if (!at || !cellFree(taken, at)) { later.push([icon, key, at, false]); continue; }
    if (at[1] !== places[key][1]) save = true;
    places[key] = at;
    mark(at);
    placeIcon(icon, at);
  }
  for (const [icon, key, at, below] of later) {
    if (below) {
      // The window's shorter now: shown nearby, its own cell kept for later.
      const shown = nearestFree(taken, [at[0], Math.max(1, deskRows() - ICON_ROWS + 1)]);
      mark(shown);
      placeIcon(icon, shown);
      continue;
    }
    places[key] = at ? nearestFree(taken, at) : firstFree(taken);
    save = true;
    mark(places[key]);
    placeIcon(icon, places[key]);
  }
  if (desk.on) {
    // Only what's on the desktop now is remembered.
    const names = new Set(deskIcons().map(placeKey));
    for (const k of Object.keys(places)) if (!names.has(k)) { delete places[k]; save = true; }
  }
  if (save) saveDeskPlaces(places);
}
// key to the free cell nearest `want`; nothing else moves.
function deskPut(key, want, places = deskPlaces(), except = new Set([key])) {
  const at = [Math.max(1, want[0]), slotRow(Math.max(1, want[1]))];
  const taken = deskTaken(places, except);
  places[key] = cellFree(taken, at) ? at : nearestFree(taken, at);
  return places;
}

async function refreshDesk() {
  if (!desktopMode()) return;
  const { status, body } = await api("/api/files?path=/desktop").catch(() => ({ status: 0 }));
  desk.at = Date.now();
  if (status === 401) return;
  desk.on = status === 200;
  if (desk.on) filesHosts(body.places);
  // Hidden files (.gitkeep, .stignore) stay in Files, off the desktop.
  desk.entries = desk.on ? body.entries.filter((e) => !e.name.startsWith(".")) : [];
  renderDesk();
}

function renderDesk() {
  const grid = $("desk");
  if (!desk.on) {
    // No files to show, but the apps you put here (and your folder, the widgets) still.
    grid.replaceChildren(el("p", { class: "desk-empty" }, "No Desktop folder yet: set DESKTOP_DIR (in adlerOS's .env) and run ./install.sh again."),
      ...deskAppNodes(), ...deskWidgetNodes());
    deskLayout();
    return;
  }
  const had = document.activeElement?.closest?.("#desk") ? document.activeElement.dataset.file : null;
  grid.replaceChildren(...desk.entries.map((entry) => {
    const path = `/desktop/${entry.name}`;
    const icon = el("button", { type: "button", class: `desk-icon${entry.outside ? " outside" : ""}`, "data-file": path, title: entry.name },
      el("span", { class: `desk-glyph file-icon ${entry.kind}` }, svg(FILE_ICONS[entry.kind] || FILE_ICONS.file)),
      el("span", { class: "desk-name" }, entry.name));
    const at = deskPlaces()[entry.name];
    if (at && at[1] <= deskRows() - ICON_ROWS + 1) placeIcon(icon, at);
    icon.addEventListener("dblclick", () => openEntry(entry, path));
    icon.addEventListener("click", () => { if (matchMedia("(pointer: coarse)").matches) openEntry(entry, path); });
    icon.addEventListener("keydown", (e) => {
      const many = icon.classList.contains("selected") ? deskPickedFiles() : [];
      const these = many.length > 1 ? many : [path];
      if (e.key === "Enter") { e.preventDefault(); openEntry(entry, path); }
      else if (e.key === "Delete") { e.preventDefault(); deletePaths(these); }
      else if (e.key === "F2") { e.preventDefault(); renamePath(entry, path); }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "c") { e.preventDefault(); these.length > 1 ? clipPaths(these, true) : clip(entry, path, true); }
      else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "x") { e.preventDefault(); these.length > 1 ? clipPaths(these, false) : clip(entry, path, false); }
    });
    return icon;
  }));
  grid.append(...deskAppNodes(), ...deskWidgetNodes());
  deskLayout();
  for (const icon of deskIcons()) {
    icon.addEventListener("click", (e) => { if (!matchMedia("(pointer: coarse)").matches && e.detail !== 0) deskPick(icon, e); });
    icon.classList.toggle("selected", desk.sel.has(deskKey(icon)));
  }
  if (had) grid.querySelector(`[data-file="${CSS.escape(had)}"]`)?.focus({ preventScroll: true });
}

// ------------------------------------------------------------ picking

const deskIcons = () => [...$("desk").querySelectorAll(".desk-icon")];
const deskKey = (icon) => icon.dataset.file || `app:${icon.dataset.deskApp}`;
const deskPickedFiles = () => deskIcons().filter((i) => i.classList.contains("selected") && i.dataset.file).map((i) => i.dataset.file);

function deskSetPicked(keys) {
  desk.sel = new Set(keys);
  for (const icon of deskIcons()) icon.classList.toggle("selected", desk.sel.has(deskKey(icon)));
}

function deskPick(icon, e) {
  const key = deskKey(icon);
  const icons = deskIcons();
  if (e.shiftKey && desk.anchor && icons.some((i) => deskKey(i) === desk.anchor)) {
    // Those between, the way they read: by place, column after column.
    const pos = (i) => { const r = i.getBoundingClientRect(); return [Math.round(r.left), Math.round(r.top)]; };
    const order = [...icons].sort((a, b) => pos(a)[0] - pos(b)[0] || pos(a)[1] - pos(b)[1]);
    const a = order.findIndex((i) => deskKey(i) === desk.anchor), b = order.indexOf(icon);
    const span = order.slice(Math.min(a, b), Math.max(a, b) + 1).map(deskKey);
    return deskSetPicked(e.ctrlKey || e.metaKey ? [...new Set([...desk.sel, ...span])] : span);
  }
  if (e.ctrlKey || e.metaKey) {
    const now = new Set(desk.sel);
    if (now.has(key)) now.delete(key); else now.add(key);
    deskSetPicked([...now]);
  } else deskSetPicked([key]);
  desk.anchor = key;
}

// ------------------------------------------------------------ dragging

function deskDown(e) {
  if (e.target === $("desk") && desktopMode() && e.pointerType === "mouse") {
    return dragBox(e, $("desk"), deskIcons, (icons) => deskSetPicked(icons.map(deskKey)), () => deskIcons().filter((i) => i.classList.contains("selected")),
      { under: true }); // on the desktop, under the windows
  }
  const icon = e.target.closest(".desk-icon, .desk-widget");
  // Pressing in the search bar's box is for typing; its edge moves it.
  // A mouse, or a finger (a phone in desktop mode): touch one and move it.
  if (!icon || e.button !== 0 || !["mouse", "touch", "pen"].includes(e.pointerType) || !desktopMode() || e.target.closest("input")) return;
  desk.drag = { icon, widget: icon.dataset.deskWidget || null, pointerId: e.pointerId, x: e.clientX, y: e.clientY, active: false, over: null };
}

// What's under the pointer: a folder on the desktop, the Files window's
// folder, or a free place on the desktop.
function deskTarget(e, d = desk.drag) {
  const under = document.elementFromPoint(e.clientX, e.clientY);
  const icon = under?.closest(".desk-icon");
  const entry = icon && desk.entries.find((x) => `/desktop/${x.name}` === icon.dataset.file);
  if (icon && icon !== d?.icon && !icon.classList.contains("drag-source") && entry?.dir) return { folder: icon };
  // A My Computer window's list: into the folder it's showing.
  const w = under?.closest(".files-list") && fileWinOf(under);
  if (w && w.view === "folder" && w.writable && w.path !== "/desktop" && w.path !== "/") return { files: w };
  if (under?.closest("#desk")) return { cell: true };
  // A window that takes files (Documents, Luna).
  const files = d?.group?.length ? [d.icon, ...d.group] : d ? [d.icon] : [];
  const app = appDropTarget(e, files.map((i) => i.dataset.file).filter(Boolean));
  return app ? { node: app.node, app: app.app } : {};
}

function deskMove(e) {
  const d = desk.drag;
  if (!d || e.pointerId !== d.pointerId) return;
  if (!d.active) {
    if (Math.hypot(e.clientX - d.x, e.clientY - d.y) < 5) return;
    d.active = true;
    const r = d.icon.getBoundingClientRect();
    d.offX = d.x - r.left;
    d.offY = d.y - r.top;
    // A picked one: the others picked go with it.
    d.group = d.icon.classList.contains("selected") && !d.widget ? deskIcons().filter((i) => i.classList.contains("selected") && i !== d.icon) : [];
    d.group.forEach((i) => i.classList.add("drag-source"));
    d.ghost = d.icon.cloneNode(true);
    d.ghost.classList.add("desk-ghost");
    if (d.group.length) d.ghost.append(el("span", { class: "desk-ghost-count" }, String(d.group.length + 1)));
    Object.assign(d.ghost.style, { width: `${r.width}px`, height: `${r.height}px`, gridColumn: "", gridRow: "" });
    document.body.append(d.ghost);
    d.icon.classList.add("drag-source");
    try { d.icon.setPointerCapture(e.pointerId); } catch { /* not supported */ }
  }
  d.ghost.style.transform = `translate(${e.clientX - d.offX}px, ${e.clientY - d.offY}px)`;
  if (d.widget || d.icon.dataset.deskApp) return; // these only move about
  const t = deskTarget(e);
  d.over?.classList.remove("drop-target");
  for (const w of fileWins.values()) w.part("list").classList.remove("drop-here");
  d.over = t.folder || t.node || null; // a folder, or a window that takes files
  d.over?.classList.add("drop-target");
  if (t.files) t.files.part("list").classList.add("drop-here");
}

function deskUp(e) {
  const d = desk.drag;
  if (!d || e.pointerId !== d.pointerId) return;
  desk.drag = null;
  if (!d.active) return;
  d.ghost.remove();
  d.icon.classList.remove("drag-source");
  (d.group || []).forEach((i) => i.classList.remove("drag-source"));
  d.over?.classList.remove("drop-target");
  for (const w of fileWins.values()) w.part("list").classList.remove("drop-here");
  desk.justDragged = true; // its click (a widget opens what it's about) doesn't count
  setTimeout(() => { desk.justDragged = false; }, 0);
  if (d.widget) return moveDeskWidget(d, e);
  if (d.group?.length) return deskGroupUp(d, e);
  // An app on the desktop only moves about on it.
  if (d.icon.dataset.deskApp) return deskPlace(d.icon, `app:${d.icon.dataset.deskApp}`, e, d);
  const name = d.icon.dataset.file.slice("/desktop/".length);
  const t = deskTarget(e, d);
  if (t.app) return t.app.drop([d.icon.dataset.file], e);
  if (t.folder) return deskMoveTo(name, t.folder.dataset.file);
  if (t.files) return deskMoveTo(name, t.files.path);
  if (t.cell) deskPlace(d.icon, name, e, d);
}

// Several dropped: files into a folder (or a My Computer window's), or all
// of them about the desktop, as far as the one you held went.
async function deskGroupUp(d, e) {
  const all = [d.icon, ...d.group];
  const t = deskTarget(e, d);
  const fileIcons = all.filter((i) => i.dataset.file && i.dataset.file !== t.folder?.dataset.file);
  if (t.app) return t.app.drop(fileIcons.map((i) => i.dataset.file), e);
  if (t.folder || t.files) {
    const to = t.folder ? t.folder.dataset.file : t.files.path;
    const paths = fileIcons.map((i) => i.dataset.file);
    if (!paths.length) return;
    const reply = await filesPost("move", { paths, to });
    if (!reply) return;
    const places = deskPlaces();
    for (const p of paths) delete places[p.slice("/desktop/".length)];
    saveDeskPlaces(places);
    if (reply.task) watchTask(reply.task); else toast(`Moved ${paths.length} items.`);
    return refreshFiles();
  }
  if (!t.cell) return;
  const cellOf = (i) => { const r = i.getBoundingClientRect(); return deskCellAt(r.left + 4, r.top + 4); };
  const from = cellOf(d.icon), to = iconCell(deskCellAt(e.clientX - d.offX + 4, e.clientY - d.offY + 4));
  const dc = to[0] - from[0], dr = to[1] - from[1];
  if (!dc && !dr) return;
  // Each as far as the one you held went; one landing on a taken cell (an
  // icon that stayed, a widget, one of these placed already) takes the
  // nearest free one. Nothing else moves.
  const places = deskPlaces();
  const keys = all.map(placeKey);
  const waiting = new Set(keys);
  all.forEach((i, n) => {
    const c = cellOf(i);
    deskPut(keys[n], iconCell([Math.max(1, c[0] + dc), Math.max(1, c[1] + dr)]), places, new Set(waiting));
    waiting.delete(keys[n]);
  });
  saveDeskPlaces(places);
  deskLayout();
}

// A widget dropped: its top left corner where the part you held lands.
function moveDeskWidget(d, e) {
  const under = document.elementFromPoint(e.clientX, e.clientY);
  if (!under?.closest("#desk")) return;
  const at = deskCellAt(e.clientX, e.clientY);
  const held = [Math.floor(d.offX / (DESK_CELL.w + DESK_CELL.gapX)), Math.floor(d.offY / (DESK_CELL.h + DESK_CELL.gapY))];
  const list = deskWidgetList();
  const w = list.find((x) => x.key === d.widget);
  if (!w) return;
  w.cell = widgetSpot([at[0] - held[0], at[1] - held[1]], w.key, widgetSize(w.id));
  saveDeskWidgets(list);
  clearUnderWidgets();
  renderDesk();
}

// Into a folder: moved there (the desktop and Files look again).
async function deskMoveTo(name, folder) {
  const reply = await filesPost("move", { paths: [`/desktop/${name}`], to: folder });
  if (!reply) return;
  const places = deskPlaces();
  delete places[name];
  saveDeskPlaces(places);
  if (reply.task) watchTask(reply.task);
  else toast(`Moved ${name}.`);
  refreshFiles();
}

// The cell of the desktop's grid under a point: [column, half row].
function deskCellAt(x, y) {
  const r = $("desk").getBoundingClientRect();
  return [Math.max(1, Math.floor((x - r.left) / (DESK_CELL.w + DESK_CELL.gapX)) + 1),
    Math.min(deskRows(), Math.max(1, Math.floor((y - r.top) / (DESK_CELL.h + DESK_CELL.gapY)) + 1))];
}
// Where an icon whose top you'd put at that cell fits (it's two half rows tall).
const iconCell = (cell) => [cell[0], Math.min(cell[1], deskRows() - ICON_ROWS + 1)];

// A file arriving on the desktop (dragged from Files): the free cell
// nearest where it was dropped, from now on. Nothing else moves.
function rememberDeskPlace(name, cell) {
  saveDeskPlaces(deskPut(name, iconCell(cell)));
}

// Somewhere else on the desktop: the free cell nearest where its top left
// landed (taken: the nearest free one). Nothing else moves.
function deskPlace(icon, name, e, d = null) {
  const want = iconCell(d ? deskCellAt(e.clientX - d.offX + 4, e.clientY - d.offY + 4) : deskCellAt(e.clientX, e.clientY));
  saveDeskPlaces(deskPut(name, want));
  deskLayout();
}

// The right-click menu on the desktop, in desktop mode.
function deskMenu(target) {
  const deskApp = target.closest(".desk-app")?.dataset.deskApp;
  if (deskApp === DESK_HOME) return [{ label: "Open", run: () => openFiles("/user") }];
  if (deskApp && pinFor(deskApp)) {
    const p = pinFor(deskApp);
    return [{ label: "Open", run: () => (p.builtin ? p.builtin.open() : openApp(p)) }, ...newWindowItem(deskApp),
      isPinned(deskApp) ? { label: "Remove from Dock", run: () => setPinned(deskApp, false) } : { label: "Keep in Dock", run: () => setPinned(deskApp, true) },
      { label: "Remove from desktop", run: () => setOnDesk(deskApp, false), destructive: true }];
  }
  const widget = target.closest(".desk-widget");
  if (widget) {
    const w = deskWidgetList().find((x) => x.key === widget.dataset.deskWidget);
    const def = w && widgetDef(w.id);
    return [...(def?.open ? [{ label: "Open", run: () => openWidget(def) }] : []),
      { label: "Remove widget", run: () => removeDeskWidget(widget.dataset.deskWidget), destructive: true }];
  }
  const icon = target.closest(".desk-icon");
  if (icon && !icon.classList.contains("selected")) deskSetPicked([deskKey(icon)]);
  const many = icon ? deskPickedFiles() : [];
  if (icon && many.length > 1) {
    const entries = many.map((p) => desk.entries.find((x) => `/desktop/${x.name}` === p) || { dir: true });
    return [...downloadManyItem(many, entries),
      ...(docSendable(many) ? [{ label: `Upload ${many.length} items to Documents`, run: () => docUploadPaths(many) }] : []),
      ...(tsSendable(entries) ? tsSendItem(many) : []),
      { label: `Copy ${many.length} items`, run: () => clipPaths(many, true) },
      { label: `Cut ${many.length} items`, run: () => clipPaths(many, false) },
      { label: `Delete ${many.length} items`, run: () => deletePaths(many), destructive: true }];
  }
  if (icon) {
    const entry = desk.entries.find((e) => `/desktop/${e.name}` === icon.dataset.file);
    if (!entry) return null;
    const path = icon.dataset.file;
    const items = [{ label: "Open", run: () => openEntry(entry, path) }];
    if (entry.kind === "text" || (!entry.dir && entry.size < 2 * 1024 * 1024 && entry.kind === "file")) items.push({ label: "Edit as text", run: () => editFile(path) });
    if (!entry.dir) items.push({ label: "Download", run: () => downloadFile(path) });
    if (!entry.dir) items.push({ label: "Copy share link…", run: () => shareFile(entry, path) });
    if (entry.shared) items.push({ label: "Stop sharing", run: () => unshareFile(entry, path) });
    if (!entry.dir && docSendable([path])) items.push({ label: "Upload to Documents", run: () => docUploadPaths([path]) });
    if (tsSendable([entry])) items.push(...tsSendItem([path]));
    items.push({ label: "Copy", run: () => clip(entry, path, true) }, copyLocationItem(path),
      { label: "Cut", run: () => clip(entry, path, false) },
      { label: "Rename…", run: () => renamePath(entry, path) },
      { label: "Delete", run: () => deletePaths([path]), destructive: true });
    return items;
  }
  const items = [];
  if (desk.on) {
    items.push({ label: "New folder", run: () => newFolder("/desktop") },
      { label: "New text file", run: () => newTextFile("/desktop") });
    if (files.clip) items.push({ label: `Paste ${files.clip.label}`, run: () => paste("/desktop") });
    items.push({ label: "Upload…", run: () => uploadFrom(() => { files.uploadTo = "/desktop"; mainFiles().part("picker").click(); }, (paths) => copyInto(paths, "/desktop")) },
      ...tsItem("/desktop", true), { label: `Open in ${computerName()}`, run: () => openFiles("/desktop") });
  }
  const cell = desk.menuAt && deskCellAt(desk.menuAt[0], desk.menuAt[1]);
  items.push({ label: "Add widget…", run: () => deskWidgetPicker(cell) },
    { label: "Change wallpaper", run: () => openSettings("wallpaper") },
    { label: "Mode", items: modeItems() },
    { label: "Log out", run: confirmLogout, destructive: true });
  return items;
}

// ---------------------------------------------------------------- wiring

const deskGrid = $("desk");
deskGrid.addEventListener("pointerdown", deskDown);
// Where you right-clicked: a widget added from there goes there.
deskGrid.addEventListener("contextmenu", (e) => { desk.menuAt = [e.clientX, e.clientY]; }, true);
$("desktop").addEventListener("keydown", () => { desk.menuAt = null; }, true);
deskGrid.addEventListener("click", (e) => {
  if (!desk.justDragged) return;
  e.preventDefault();
  e.stopPropagation();
}, true);
window.addEventListener("resize", () => { if (desktopMode() && desk.on) renderDesk(); });
// Its size known (first shown, or changed): every icon to its cell.
new ResizeObserver(() => deskLayout()).observe($("desk"));
document.addEventListener("pointermove", deskMove);
document.addEventListener("pointerup", deskUp);
document.addEventListener("pointercancel", deskUp);
deskGrid.addEventListener("dragover", (e) => {
  if (!desktopMode() || !desk.on || !e.dataTransfer?.types.includes("Files")) return;
  e.preventDefault();
  deskGrid.classList.add("dropping");
});
deskGrid.addEventListener("dragleave", (e) => { if (!deskGrid.contains(e.relatedTarget)) deskGrid.classList.remove("dropping"); });
deskGrid.addEventListener("drop", (e) => {
  deskGrid.classList.remove("dropping");
  if (!desktopMode() || !e.dataTransfer?.files.length) return;
  e.preventDefault();
  uploadFiles(e.dataTransfer.files, "/desktop");
});
// Ctrl+V on the desktop pastes onto it.
deskGrid.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "v" && files.clip) {
    e.preventDefault();
    paste("/desktop");
  }
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a" && !e.target.closest("input, textarea")) {
    e.preventDefault();
    deskSetPicked(deskIcons().map(deskKey));
  }
  // Delete, Ctrl+C, Ctrl+X with the desktop itself focused (after a box): the picked files.
  if (e.defaultPrevented || e.target.closest(".desk-icon, input, textarea")) return;
  const picked = deskPickedFiles();
  if (!picked.length) return;
  const mod = e.ctrlKey || e.metaKey;
  if (e.key === "Delete") { e.preventDefault(); deletePaths(picked); }
  else if (mod && e.key.toLowerCase() === "c") { e.preventDefault(); clipPaths(picked, true); }
  else if (mod && e.key.toLowerCase() === "x") { e.preventDefault(); clipPaths(picked, false); }
});
desk.timer = setInterval(() => {
  if (desktopMode() && !document.hidden && !$("desktop").hidden && Date.now() - desk.at > DESK_REFRESH_MS - 500) refreshDesk();
}, DESK_REFRESH_MS);
document.addEventListener("visibilitychange", () => { if (!document.hidden && desktopMode() && !$("desktop").hidden) refreshDesk(); });
