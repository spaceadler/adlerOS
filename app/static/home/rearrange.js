// Rearranging apps on their page and along the dock.
"use strict";

// -------------------------------------------------------------- rearrange

// Drag an app to a new place in its collection's page, or a pinned app along
// the dock. With a mouse, just drag. On a touch screen, "Rearrange apps"
// (long-press menu) makes the icons wiggle; drag them, then tap Done.
const drag = { item: null, active: false, suppressClick: false };

function arranging() { return document.body.classList.contains("arranging"); }

function startArranging() {
  document.body.classList.add("arranging");
  $("arrange-done").hidden = false;
}
function stopArranging() {
  document.body.classList.remove("arranging");
  $("arrange-done").hidden = true;
}

// What a drag picks up: a pin along the dock, an app (or folder) on a page,
// an app in an open folder, or an app from All apps (to drop on the dock).
function sortable(target) {
  const pin = target.closest("#dock .dock-app");
  if (pin) return { item: pin, container: $("dock"), selector: ".dock-app", kind: "dock" };
  const inFolder = target.closest("#folder-apps .app");
  if (inFolder) return { item: inFolder, container: $("folder-apps"), selector: ".app", kind: "folder" };
  const fromDrawer = target.closest("#drawer [data-app]");
  if (fromDrawer) return { item: fromDrawer, container: fromDrawer.parentElement, selector: "[data-app]", kind: "drawer" };
  const app = target.closest("#pages .app");
  if (app) return { item: app, container: app.parentElement, selector: ".app", kind: "grid" };
  return null;
}

// Held over the middle of another app (or a folder) for a moment: dropping
// there makes (or adds to) a folder. Anywhere else on it: it moves there.
function mergeZone(over, e) {
  if (!drag.item.dataset.app || drag.kind !== "grid") return false;
  const icon = over.querySelector(".app-icon")?.getBoundingClientRect();
  if (!icon) return false;
  const inset = icon.width * 0.2;
  return e.clientX > icon.left + inset && e.clientX < icon.right - inset && e.clientY > icon.top + inset && e.clientY < icon.bottom - inset;
}

function holdOver(over) {
  if (drag.hover === over) return;
  clearMerge();
  drag.hover = over;
  drag.hoverTimer = setTimeout(() => {
    drag.merge = over;
    over.classList.add("merge-target");
  }, 450);
}

function clearMerge() {
  clearTimeout(drag.hoverTimer);
  drag.merge?.classList.remove("merge-target");
  drag.merge = drag.hover = null;
}

// From All apps onto the dock: pinned where it's dropped.
function overDock(e) {
  const r = $("dock").getBoundingClientRect();
  return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top - 24 && e.clientY <= r.bottom;
}

function dropOnDock(id, x) {
  const pins = [...$("dock").querySelectorAll(".dock-app")].filter((p) => p.dataset.app !== id);
  const at = pins.filter((p) => { const b = p.getBoundingClientRect(); return b.left + b.width / 2 < x; }).length;
  setPinned(id, true, at).then(() => { if (pinFor(id)) toast(`${pinFor(id).name || pinFor(id).builtin.name} is in the dock.`); });
}

function onSortDown(e) {
  if (e.button !== 0 || (e.pointerType !== "mouse" && !arranging())) return;
  const found = sortable(e.target);
  if (!found) return;
  Object.assign(drag, found, { active: false, pointerId: e.pointerId, startX: e.clientX, startY: e.clientY,
    from: found.container.dataset.collection, crossed: false, edge: 0 });
}

function onSortMove(e) {
  if (!drag.item || e.pointerId !== drag.pointerId) return;
  if (!drag.active) {
    if (Math.hypot(e.clientX - drag.startX, e.clientY - drag.startY) < 6) return;
    beginDrag(e);
  }
  e.preventDefault();
  drag.ghost.style.transform = `translate(${e.clientX - drag.offX}px, ${e.clientY - drag.offY}px) scale(1.08)`;
  drag.x = e.clientX;
  drag.y = e.clientY;
  if (drag.kind === "drawer") {
    $("dock").classList.toggle("dock-drop", overDock(e));
    return;
  }
  if (drag.kind === "folder") {
    // Out past the folder's edge: dropped there, it's back on the page.
    const r = $("folder").querySelector(".folder-panel").getBoundingClientRect();
    drag.out = e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    $("folder").classList.toggle("dragging-out", drag.out);
    if (drag.out) return;
  }
  if (drag.kind === "grid") edgeTurn(e);
  const over = [...drag.container.querySelectorAll(drag.selector)].find((it) => {
    if (it === drag.item) return false;
    const r = it.getBoundingClientRect();
    return e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom;
  });
  if (over && mergeZone(over, e)) return holdOver(over);
  clearMerge();
  if (over) moveBefore(over);
}

// Collections are folders: drag an app to the left or right edge and the
// page turns; drop it on another collection's page to move it there.
function edgeTurn(e) {
  const r = $("grid-area").getBoundingClientRect();
  const dir = e.clientX < r.left + 48 ? -1 : e.clientX > r.right - 48 ? 1 : 0;
  if (dir === drag.edge) return;
  clearTimeout(drag.edgeTimer);
  drag.edge = dir;
  if (dir) drag.edgeTimer = setTimeout(() => turnWhileDragging(dir), 550);
}

function turnWhileDragging(dir) {
  const page = $("pages").children[state.page + dir];
  drag.edge = 0; // still at the edge: the next move turns again
  // A folder stays in its collection (its apps can move, one by one), and
  // adlerOS's own apps on their page: it's theirs alone.
  if (!drag.active || !page || drag.item.dataset.folder || drag.item.classList.contains("own-app")) return;
  goToPage(state.page + dir);
  const grid = page.querySelector(".app-grid");
  if (grid && grid !== drag.container && !isOwnPage(grid.dataset.collection)) {
    grid.append(drag.item);
    drag.container = grid;
    drag.crossed = true;
  }
}

// Dropped on another page: that collection's new order (and, if it's not
// where the app was, the app's new collection), from what's on screen.
async function dropAcrossPages(appId, collection) {
  const order = collectionOrder(collection);
  const app = appById(appId);
  await placeApp(app, collection === drag.from ? undefined : collection, order);
}

function beginDrag(e) {
  drag.active = true;
  clearTimeout(pressTimer);
  closeMenu();
  const rect = drag.item.getBoundingClientRect();
  drag.offX = e.clientX - rect.left;
  drag.offY = e.clientY - rect.top;
  drag.ghost = drag.item.cloneNode(true);
  drag.ghost.classList.add("drag-ghost");
  drag.ghost.removeAttribute("href");
  drag.ghost.style.width = `${rect.width}px`;
  drag.ghost.style.height = `${rect.height}px`;
  document.body.append(drag.ghost);
  drag.item.classList.add("drag-source");
  document.body.classList.add("dragging");
  try { drag.item.setPointerCapture(e.pointerId); } catch { /* not supported */ }
}

// Moves the dragged item to `over`'s place; the others slide over (FLIP).
function moveBefore(over) {
  const items = [...drag.container.querySelectorAll(drag.selector)];
  const from = items.indexOf(drag.item);
  const to = items.indexOf(over);
  const before = new Map(items.map((it) => [it, it.getBoundingClientRect()]));
  drag.container.insertBefore(drag.item, to > from ? over.nextSibling : over);
  for (const it of items) {
    if (it === drag.item) continue;
    const a = before.get(it);
    const b = it.getBoundingClientRect();
    if (a.left !== b.left || a.top !== b.top) {
      it.animate([{ transform: `translate(${a.left - b.left}px, ${a.top - b.top}px)` }, { transform: "none" }],
        { duration: 180, easing: "ease-out" });
    }
  }
}

function onSortUp(e) {
  if (!drag.item || e.pointerId !== drag.pointerId) return;
  if (drag.active) {
    drag.ghost.remove();
    drag.item.classList.remove("drag-source");
    document.body.classList.remove("dragging");
    // The click this pointerup is about to make shouldn't open the app.
    drag.suppressClick = true;
    setTimeout(() => { drag.suppressClick = false; }, 0);
    clearTimeout(drag.edgeTimer);
    const merge = drag.merge;
    clearMerge();
    $("dock").classList.remove("dock-drop");
    if (drag.kind === "grid" && merge) mergeOnto(merge, drag.item.dataset.app, drag.container.dataset.collection);
    else if (drag.kind === "drawer") { if (overDock({ clientX: drag.x, clientY: drag.y })) dropOnDock(drag.item.dataset.app, drag.x); }
    else if (drag.kind === "folder") folderDragEnd(drag.item.dataset.app, drag.out);
    else if (drag.kind === "grid" && drag.crossed) dropAcrossPages(drag.item.dataset.app, drag.container.dataset.collection);
    else saveArrangement(drag.kind, drag.container);
  }
  drag.item = null;
  drag.active = false;
  drag.out = false;
}

function onSortClick(e) {
  if (drag.suppressClick || (arranging() && e.target.closest("#pages .app, #dock .dock-app"))) {
    e.preventDefault();
    e.stopPropagation();
  }
}

// Puts an app in another collection (null: back in its own), optionally with
// that collection's new order; then shows it there.
async function placeApp(app, collection, order) {
  if (!app) return;
  // The order belongs to where it ends up: where it is now, a new collection,
  // or (null) its own again.
  const lands = collection === undefined ? app.genre : collection ?? app.home ?? app.genre;
  const body = {
    ...(collection !== undefined ? { place: { app: app.id, collection } } : {}),
    ...(order ? { order: { [lands]: order } } : {}),
  };
  const { status, body: reply } = await api("/api/settings", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }).catch(() => ({ status: 0 }));
  if (status === 401) return showLock();
  if (status !== 200) {
    toast(reply?.error || "Couldn't move it.");
    return layout(true);
  }
  await refresh();
  const moved = appById(app.id);
  const where = (state.choices || []).find((c) => c.id === moved?.genre)?.name;
  if (collection !== undefined && where) toast(`${app.name} is in ${where} now.`);
  const page = state.pageTitles?.indexOf(where);
  if (page >= 0) goToPage(page);
}

function collectionDialog(app) {
  const here = app.genre;
  const choices = (state.choices || []).map((c) => {
    const b = el("button", { type: "button", class: `chip-button collection-choice${c.id === here ? " current" : ""}` },
      c.name, c.id === here ? el("span", { class: "faint" }, " · here") : "");
    b.disabled = c.id === here;
    b.addEventListener("click", () => { closeModal(); placeApp(app, c.id); });
    return b;
  });
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  const actions = [cancel];
  if (app.home) {
    const home = (state.choices || []).find((c) => c.id === app.home)?.name || app.home;
    const back = el("button", { type: "button", class: "button-secondary" }, `Back to ${home}`);
    back.addEventListener("click", () => { closeModal(); placeApp(app, null); });
    actions.push(back);
  }
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": `Move ${app.name}` },
    el("h2", {}, app.genre === "extras" ? `Put ${app.name} in a collection` : `Move ${app.name} to…`),
    el("p", { class: "dialog-text" }, "Like moving it to another folder: only where adlerOS shows it changes. You can also drag it to the edge of the page, onto another collection."),
    el("div", { class: "collection-choices" }, ...choices),
    el("div", { class: "dialog-actions" }, ...actions)));
  (choices.find((b) => !b.disabled) || cancel).focus();
}

// A collection's order as the screen shows it, across its pages: apps by
// id, folders as "folder:<id>".
function collectionOrder(collection) {
  return [...document.querySelectorAll(`#pages .app-grid[data-collection="${CSS.escape(collection)}"] > .app`)]
    .map((a) => (a.dataset.folder ? `folder:${a.dataset.folder}` : a.dataset.app));
}

async function saveArrangement(kind, container) {
  let body;
  if (kind === "dock") {
    // A phone's dock shows four: the pins it doesn't show keep their order, after.
    const shown = [...container.querySelectorAll(".dock-app")].map((a) => a.dataset.app);
    const ids = [...shown, ...state.dock.filter((id) => !shown.includes(id))];
    if (ids.join() === state.dock.join()) return;
    body = { dock: ids };
  } else {
    const collection = container.dataset.collection;
    const next = collectionOrder(collection);
    if (next.join() === (state.order[collection] || []).join()) return;
    body = { order: { [collection]: next } };
  }
  const { status, body: reply } = await api("/api/settings", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  }).catch(() => ({ status: 0 }));
  if (status === 401) return showLock();
  if (status !== 200) {
    toast(reply?.error || "Couldn't save the new arrangement.");
    dockKey = null;
    buildDock();
    return layout(true);
  }
  // The page already shows the new order: record it without redrawing.
  if (body.dock) {
    state.dock = body.dock;
    dockKey = null;
    buildDock();
  } else {
    Object.assign(state.order, body.order);
    state.layoutKey = gridKey(homeGroups());
  }
  if (!$("settings").hidden) renderSide();
}
