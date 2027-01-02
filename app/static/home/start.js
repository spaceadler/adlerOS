// Loading the apps every so often, and starting the home screen. This runs last.
"use strict";

// ------------------------------------------------------------------ data

async function refresh() {
  let result;
  try {
    result = await api("/api/apps");
  } catch {
    return;
  }
  if (result.status === 401) return showLock();
  if (result.status !== 200 || !result.body) return;
  state.name = result.body.name || "";
  if (typeof retitleFiles === "function") retitleFiles();
  state.searchUrl = result.body.searchUrl || state.searchUrl;
  state.webHere = Boolean(result.body.webHere);
  // Alphabetical, like the umbrelOS desktop.
  state.apps = result.body.apps.slice().sort((a, b) => a.name.localeCompare(b.name));
  state.dock = result.body.dock || [];
  state.folders = result.body.folders || {};
  state.collections = result.body.collections || [];
  state.choices = result.body.choices || state.collections;
  state.host = result.body.host || {};
  state.available = result.body.available || [];
  state.builtOn = result.body.builtOn || {};
  noteAdmin(Boolean(result.body.admin), result.body.adminLeft);
  state.mode = result.body.mode || "homelab";
  state.welcomed = Boolean(result.body.welcomed);
  state.order = result.body.order || {};
  state.homePages = result.body.homePages || "kind";
  state.homeBefore = Boolean(result.body.homeBefore);
  keysSet(result.body.keys);
  layout();
  for (const app of state.apps) setStatus(app);
  buildDock();
}

let refreshTimer = null;
function startRefresh() {
  stopRefresh();
  refreshTimer = setInterval(() => { if (!document.hidden) refresh(); }, REFRESH_MS);
}
function stopRefresh() {
  clearInterval(refreshTimer);
  refreshTimer = null;
}

// ------------------------------------------------------------------ start

function platformKey() {
  const mac = /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent);
  const touch = matchMedia("(pointer: coarse)").matches;
  return touch ? "" : mac ? "⌥ Space" : "Alt Space";
}

let resizeTimer = null;
window.addEventListener("resize", () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => { layout(); sizeDock(); setPageCount(state.pageTitles || [""]); }, 100);
});
document.addEventListener("visibilitychange", () => {
  if (!document.hidden && refreshTimer) refresh();
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeMenu();
    closeSearch();
    stopArranging();
    $("confirm").hidden = true;
  }
  if (!$("search").hidden) {
    if (e.key === "ArrowDown") { e.preventDefault(); select(Math.min(selected + 1, results.length - 1), true); }
    if (e.key === "ArrowUp") { e.preventDefault(); select(Math.max(selected - 1, 0), true); }
    if (e.key === "Enter") { e.preventDefault(); runResult(selected); }
  }
});
document.addEventListener("pointerdown", (e) => {
  if (!$("menu").hidden && !$("menu").contains(e.target)) closeMenu();
});
// Long-press (and right-click) menus, and long-press-to-drag, wherever
// apps are: the pages, the dock, All apps, an open folder.
for (const area of [$("desktop"), $("dock"), $("drawer"), $("folder")]) {
  if (area !== $("drawer") && area !== $("folder")) area.addEventListener("contextmenu", onContextMenu);
  area.addEventListener("pointerdown", onPressStart);
  area.addEventListener("pointermove", onPressMove, { passive: true });
  area.addEventListener("pointerup", onPressEnd);
  area.addEventListener("pointercancel", onPressEnd);
  area.addEventListener("click", onPressClick, true);
}
$("search").addEventListener("pointerdown", (e) => { if (e.target === $("search")) closeSearch(); });
$("search-input").addEventListener("input", () => renderResults(true)); // true: what's typed changed, so look again
$("search-open").addEventListener("click", openSearch);
$("confirm-cancel").addEventListener("click", () => { $("confirm").hidden = true; });
$("confirm-ok").addEventListener("click", logout);
$("confirm").addEventListener("pointerdown", (e) => { if (e.target === $("confirm")) $("confirm").hidden = true; });
$("pages").addEventListener("scroll", onPagesScroll, { passive: true });
$("pages").addEventListener("wheel", onPagesWheel, { passive: false });
$("pages").addEventListener("pointerdown", onPagesDown);
$("pages").addEventListener("pointermove", onPagesMove);
$("pages").addEventListener("pointerup", onPagesUp);
$("pages").addEventListener("pointercancel", onPagesUp);
$("pages").addEventListener("click", (e) => {
  if (!pageTurn.suppress) return;
  e.preventDefault();
  e.stopPropagation();
}, true);
$("prev").addEventListener("click", () => goToPage(state.page - 1));
$("next").addEventListener("click", () => goToPage(state.page + 1));
if (NO_MENU_EVENT) {
  document.addEventListener("pointerdown", holdStart);
  document.addEventListener("pointermove", holdMove, { passive: true });
  for (const type of ["pointerup", "pointercancel"]) document.addEventListener(type, () => clearTimeout(hold.timer));
  document.addEventListener("click", holdClick, true);
}
document.addEventListener("pointerdown", onSortDown);
// Held (or being dragged): the page mustn't scroll under the finger. A new
// touch, anywhere, is a new start.
document.addEventListener("pointerdown", () => { pressed = false; }, true);
document.addEventListener("touchmove", (e) => { if (pressed || drag.active) e.preventDefault(); }, { passive: false });
document.addEventListener("pointermove", onSortMove);
document.addEventListener("pointerup", onSortUp);
document.addEventListener("pointercancel", onSortUp);
document.addEventListener("click", onSortClick, true);
$("arrange-done").addEventListener("click", stopArranging);
$("dock").addEventListener("pointermove", magnify);
$("dock").addEventListener("pointerleave", sizeDock);
$("login").addEventListener("submit", unlock);
// Web search: at the search address, {QUERY} filled in (webSearch).
$("web-search").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("web-search-input");
  const query = input.value.trim();
  if (!query) return;
  webSearch(query);
  input.value = "";
});

$("kbd").textContent = platformKey();
loadWallpaper();
// After every script has run (the desktop needs the windows, Files, the dock…).
// Opened afresh, it asks for the password (and doesn't even ask the server,
// so an old login isn't kept going); a reload of a tab that's in goes back in.
document.addEventListener("DOMContentLoaded", () => {
  if (!tabIsIn()) return showLock();
  api("/api/session")
    .then(({ body }) => (body?.authenticated ? showDesktop() : showLock()))
    .catch(showLock);
});
