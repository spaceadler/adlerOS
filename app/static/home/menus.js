// Copying, toasts, the menus (a right click or a long press) and opening apps.
"use strict";

// ------------------------------------------------------- toast and menus

// Text onto the clipboard, saying so. The Clipboard API only exists on a
// secure page (HTTPS), and adlerOS is often plain HTTP on its Tailscale
// address: there, the older way (the text picked in a hidden box, and the
// copy command), which a click allows. If neither works, the text is shown.
function copyText(text, done = "Copied.") {
  const old = () => {
    const was = document.activeElement;
    const box = el("textarea", { readonly: "", "aria-hidden": "true", style: "position: fixed; top: 0; left: 0; width: 1px; height: 1px; opacity: 0;" });
    box.value = text;
    document.body.append(box);
    box.select();
    box.setSelectionRange(0, text.length); // what Safari on an iPhone needs to pick it
    let ok = false;
    try { ok = document.execCommand("copy"); } catch { ok = false; }
    box.remove();
    was?.focus?.({ preventScroll: true });
    toast(ok ? done : `Couldn't copy it: ${text}`);
  };
  if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(() => toast(done), old);
  else old();
}

let toastTimer = null;
// act: {label, run}, a button in it (Undo); it stays longer then.
function toast(text, act = null) {
  const t = $("toast");
  t.textContent = text;
  if (act) {
    const b = el("button", { type: "button" }, act.label);
    b.addEventListener("click", () => { clearTimeout(toastTimer); t.hidden = true; act.run(); });
    t.append(b);
  }
  t.hidden = false;
  t.style.animation = "none";
  void t.offsetWidth;
  t.style.animation = "";
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { ghostOut(t, { to: { opacity: 0, transform: "translateY(8px)" }, ms: 220 }); t.hidden = true; }, act ? 8000 : 3200);
}

// A thing in an app, with a menu of its own: a right click, the Menu key or a
// long press. items: a function that lists them when it's asked for; what isn't
// there (false, "") is left out. A field keeps the browser's own (paste, spelling).
function menuOn(node, items) {
  node.addEventListener("contextmenu", (e) => {
    if (e.target.closest("input:not([type=checkbox]):not([type=range]), textarea, select")) return;
    const list = items().filter(Boolean);
    if (!list.length) return;
    e.preventDefault();
    e.stopPropagation();
    openMenu(e.clientX, e.clientY, list);
  });
  return node;
}

// An iPhone or iPad has no such event: a long press there makes one, for every
// app's menus (the home screen, the dock, All apps and folders have their own,
// below). The tap that ends the press then does nothing.
const NO_MENU_EVENT = /iP(hone|ad|od)/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
const hold = { timer: null, x: 0, y: 0, done: false };
function holdStart(e) {
  clearTimeout(hold.timer);
  hold.done = false;
  if (e.pointerType !== "touch" || !e.isPrimary || e.target.closest("#desktop, #dock, #drawer, #folder, #menu, input, textarea, select, [contenteditable]")) return;
  Object.assign(hold, { x: e.clientX, y: e.clientY });
  hold.timer = setTimeout(() => { hold.done = !e.target.dispatchEvent(new MouseEvent("contextmenu", { bubbles: true, cancelable: true, clientX: hold.x, clientY: hold.y })); }, 550);
}
function holdMove(e) { if (Math.hypot(e.clientX - hold.x, e.clientY - hold.y) > 10) clearTimeout(hold.timer); }
function holdClick(e) {
  if (!hold.done) return;
  hold.done = false;
  if ($("menu").contains(e.target)) return;
  e.preventDefault();
  e.stopPropagation();
}

// A context menu of {label, run, destructive} items at the pointer.
let menuOpener = null; // focus goes back here when the menu closes
// An item with items of its own opens them in its place (a finger can't
// hover over a side menu), with Back at the top.
function openMenu(x, y, items, up = null) {
  const menu = $("menu");
  if (menu.hidden) menuOpener = document.activeElement !== document.body ? document.activeElement : null;
  const rows = up ? [{ label: "Back", back: true }, ...items] : items;
  menu.replaceChildren(...rows.map((item) => {
    // muted: greyed (it can't be done yet), but a click still says why.
    const button = el("button", { type: "button", role: "menuitem", class: `${item.destructive ? "destructive" : ""}${item.muted ? " muted" : ""}${item.items ? " menu-sub" : ""}${item.checked ? " menu-on" : ""}${item.back ? " menu-back" : ""}` },
      ...(item.back ? [el("span", { class: "menu-chev", "aria-hidden": "true" }, "\u2039"), item.label] : item.items ? [item.label, el("span", { class: "menu-chev", "aria-hidden": "true" }, "\u203a")]
        : item.checked ? [item.label, el("span", { class: "menu-check", "aria-hidden": "true" }, "\u2713")] : [item.label]));
    if (item.checked) button.setAttribute("aria-checked", "true");
    button.addEventListener("click", () => {
      if (item.back) return openMenu(x, y, up.items, up.up);
      if (item.items) return openMenu(x, y, item.items, { items, up });
      closeMenu();
      item.run();
    });
    return button;
  }));
  menu.hidden = false;
  const w = menu.offsetWidth;
  const h = menu.offsetHeight;
  menu.style.left = `${Math.max(8, Math.min(x, window.innerWidth - w - 8))}px`;
  menu.style.top = `${Math.max(8, Math.min(y, window.innerHeight - h - 8))}px`;
  menu.querySelector("button").focus();
}
function closeMenu() {
  const menu = $("menu");
  if (menu.hidden) return;
  const hadFocus = menu.contains(document.activeElement);
  ghostOut(menu, { ms: 140 });
  menu.hidden = true;
  if (hadFocus && menuOpener?.isConnected) menuOpener.focus({ preventScroll: true });
}

// Whether a click on an app's link opens it here (a window, openApp) rather
// than letting the link make a tab: unless you asked for a tab (Ctrl, ⌘,
// Shift, the middle button) or this device wants tabs on the home screen.
function opensHere(e, app) {
  if (!app.url) return true;
  if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return false;
  return desktopMode() || !appsInTabs();
}

// An app with no web page (a game server, a bot) opens its App Store card.
function openApp(app) {
  if (!app.url) {
    toast(`${app.name} has no web page; here it is in the App Store.`);
    return openStore();
  }
  // Where you asked this one to open (a site you log in to: a tab, Firefox).
  const how = openInFor(app);
  if (how === "tab") return openOwnWindow(app);
  if (how === "firefox") return void openInFirefox(app.url, app.name).then((ok) => ok || window.open(app.url, "_blank", "noopener,noreferrer"));
  // In a window, unless this device wants tabs (on the home screen) or the
  // app won't be shown inside another page.
  if (desktopMode() || !appsInTabs()) return openAppWindow(app);
  window.open(app.url, "_blank", "noopener,noreferrer");
}

// My Computer and the terminal open as many windows as you like (desktop
// mode): another, whether or not one's open.
const NEW_WINDOW = { "adleros:files": () => newFilesWindow(), "adleros:terminal": () => newTerminalWindow(), "adleros:notepad": () => newNotepadWindow() };
const newWindowItem = (id) => (desktopMode() && NEW_WINDOW[id] ? [{ label: "New window", run: NEW_WINDOW[id] }] : []);
// Which of those a window is (its NEW_WINDOW key), or null.
const windowKind = (id) => (fileWins.has(id) ? "adleros:files" : terms.has(id) ? "adleros:terminal"
  : pads.has(id) && !pads.get(id).markdown ? "adleros:notepad" : null);

// What a right-click (or a long press) on `target` offers.
// The window a dock item opens, if it's open: its id, for Close.
const DOCK_WINDOWS = Object.fromEntries(BUILT_IN.map((a) => [a.id, ownWindow(a)]));
function openWindowFor(item) {
  // Notepad has one a file: the last one opened.
  const id = item?.dataset.window || (item?.dataset.dock === "notepad" ? [...pads.keys()].reverse().find((p) => isOpen(p)) : DOCK_WINDOWS[item?.dataset.dock]) || (item?.dataset.app && !BUILTIN_PINS[item.dataset.app] ? `app-${item.dataset.app}` : null);
  return id && wm.windows.has(id) && isOpen(id) ? id : null;
}
const closeItem = (id) => ({ label: "Close", run: () => wm.windows.get(id)?.close() });

function menuFor(target) {
  if (desktopMode() && target.closest("#desktop") && !target.closest("[data-app]")) return deskMenu(target);
  // An item in the dock whose window is open: Close, at the end of its menu.
  const docked = target.closest("#dock .dock-item");
  const open = docked && openWindowFor(docked);
  if (open && docked.dataset.window) {
    // Open, not in the dock otherwise; My Computer, the terminal and Notepad: another of it too.
    return [{ label: "Show", run: () => raiseWindow(open, true) }, ...newWindowItem(windowKind(open)), closeItem(open)];
  }
  const items = menuForItem(target);
  return open && items ? [...items, closeItem(open)] : items;
}

function menuForItem(target) {
  const appId = target.closest("[data-app]")?.dataset.app;
  const app = appId && appById(appId);
  const arrange = { label: "Rearrange apps", run: startArranging };
  const pin = (id) => (isPinned(id)
    ? { label: "Remove from Dock", run: () => setPinned(id, false) }
    : { label: "Keep in Dock", run: () => setPinned(id, true) });
  // Files and the terminal: pinned or not, like an app.
  // In desktop mode, any app (or Files, the terminal) can go on the desktop too.
  // On the desktop itself, its own icon: Remove from desktop.
  const onDesktop = (id) => (!desktopMode() ? []
    : [onDesk(id) || target.closest("#desk") ? { label: "Remove from desktop", run: () => setOnDesk(id, false) } : { label: "Add to desktop", run: () => setOnDesk(id, true) }]);
  const builtin = appId && BUILTIN_PINS[appId];
  if (builtin) return [{ label: "Open", run: builtin.open }, ...newWindowItem(appId), pin(appId), ...onDesktop(appId)];
  if (app) {
    const inFolder = target.closest("#folder");
    return [{ label: "Open", run: () => openApp(app) }, ...(app.url ? [{ label: "Opens in", items: openInItems(app) }] : []), pin(app.id), ...onDesktop(app.id),
      ...(inFolder ? [{ label: "Remove from folder", run: () => removeFromFolder(folderView.id, app.id) }]
        : target.closest("#pages") ? [{ label: "Add to a folder…", run: () => folderDialog(app) }] : []),
      { label: app.genre === "extras" ? "Put in a collection…" : "Move to another collection…", run: () => collectionDialog(app) },
      ...(inFolder ? [] : [arrange])];
  }
  const folderId = target.closest("#pages [data-folder]")?.dataset.folder;
  if (folderId && state.folders?.[folderId]) {
    return [{ label: "Open", run: () => openFolder(folderId) },
      { label: "Rename…", run: async () => {
        const name = await nameDialog({ title: "Rename the folder", value: state.folders[folderId].name, button: "Rename" });
        if (name) renameFolder(folderId, name);
      } },
      { label: "Remove folder (its apps stay)", run: () => dissolveFolder(folderId) },
      arrange];
  }
  const fixed = DOCK_FIXED.find((item) => item.id === target.closest("[data-dock]")?.dataset.dock);
  if (fixed) return [{ label: "Open", run: () => (fixed.run ? fixed.run() : toast(fixed.soon)) }];
  if (target.closest("#dock")) return null;
  const widget = target.closest("[data-widget]")?.dataset.widget;
  if (widget) {
    return [{ label: "Edit widgets", run: editWidgets },
      { label: "Remove widget", run: () => removeWidget(widget), destructive: true }];
  }
  return [{ label: "Edit widgets", run: editWidgets },
    arrange,
    { label: "Arrange by kind…", run: arrangeByKind },
    // Desktop mode's own menu (desk.js) has the way back.
    { label: "Mode", items: modeItems() },
    { label: "Change wallpaper", run: () => openSettings("wallpaper") },
    { label: "Log out", run: confirmLogout, destructive: true }];
}

function onContextMenu(event) {
  // Typing somewhere keeps the browser's own menu (paste, spelling).
  if (event.target.closest("input, textarea")) return;
  event.preventDefault();
  const items = menuFor(event.target);
  if (items) openMenu(event.clientX, event.clientY, items);
}

// Touch screens without a contextmenu event (iOS) get the menu on a long press.
let pressTimer = null;
let pressStart = null;
let pressed = false;
function onPressStart(event) {
  pressed = false;
  if (event.pointerType !== "touch" || event.target.closest("input, textarea") || arranging()) return;
  pressStart = { x: event.clientX, y: event.clientY, target: event.target };
  clearTimeout(pressTimer);
  pressTimer = setTimeout(() => {
    const items = menuFor(pressStart.target);
    if (!items) return;
    pressed = true;
    navigator.vibrate?.(8); // a tap you feel, where the phone can
    openMenu(pressStart.x, pressStart.y, items);
  }, 550);
}
function onPressMove(event) {
  if (!pressStart) return;
  const moved = Math.hypot(event.clientX - pressStart.x, event.clientY - pressStart.y) > 10;
  if (!pressed) {
    if (moved) clearTimeout(pressTimer);
    return;
  }
  // Held, then moved: it's picked up (the menu goes), like on an iPhone.
  if (moved && !drag.item) {
    const found = sortable(pressStart.target);
    if (!found) return;
    closeMenu();
    if (found.kind === "grid" || found.kind === "dock") startArranging();
    Object.assign(drag, found, { active: false, pointerId: event.pointerId, startX: pressStart.x, startY: pressStart.y,
      from: found.container.dataset.collection, crossed: false, edge: 0 });
    beginDrag(event);
  }
}
function onPressEnd() { clearTimeout(pressTimer); }
// The click that ends a long press shouldn't also open the app.
function onPressClick(event) {
  if (!pressed) return;
  pressed = false;
  event.preventDefault();
  event.stopPropagation();
}

function confirmLogout() {
  $("confirm").hidden = false;
  $("confirm-ok").focus();
}
