// The wallpaper, the app tiles, and the grid's size and layout.
"use strict";

// ------------------------------------------------------------- wallpaper

// `id` picks a specific wallpaper (and makes a new URL, so no stale cache).
function loadWallpaper(id) {
  const url = id ? `/api/wallpaper?id=${encodeURIComponent(id)}` : "/api/wallpaper";
  const img = new Image();
  img.onload = () => {
    // The first fades in (.loaded); another fades over the one before.
    if ($("wallpaper").classList.contains("loaded")) fadeBackground($("wallpaper"), url, 1000);
    else $("wallpaper").style.backgroundImage = `url("${url}")`;
    $("wallpaper").classList.add("loaded");
    // Behind every window too, blurred (.sheet-wallpaper).
    document.documentElement.style.setProperty("--wallpaper", `url("${url}")`);
  };
  img.src = url;
}

// ------------------------------------------------------------- app tiles

// A stable colour per app, for apps without an icon.
function hue(text) {
  let h = 0;
  for (const ch of text) h = (h * 31 + ch.codePointAt(0)) % 360;
  return h;
}

function initials(name) {
  const words = name.replace(/[^\p{L}\p{N} ]/gu, " ").split(/\s+/).filter(Boolean);
  if (words.length > 1) return (words[0][0] + words[1][0]).toUpperCase();
  return (words[0] || "?").slice(0, 2).replace(/^./, (c) => c.toUpperCase());
}

function monogram(plate, app) {
  plate.classList.add("mono");
  const h = hue(app.id);
  plate.style.background = `linear-gradient(160deg, hsl(${h} 72% 60%), hsl(${(h + 35) % 360} 68% 42%))`;
  plate.replaceChildren(initials(app.name));
}

function plateFor(app) {
  const plate = el("span", { class: "plate" });
  if (app.hasIcon) {
    // r: icons served differently (white-only ones made legible), so a week's cache doesn't keep the old.
    const src = `/api/icon/${encodeURIComponent(app.id)}?v=${encodeURIComponent(app.icon || "")}&r=2`;
    const img = el("img", { src, alt: "", draggable: "false" });
    img.addEventListener("error", () => monogram(plate, app));
    plate.append(img);
  } else {
    monogram(plate, app);
  }
  return plate;
}

function tile(app, index) {
  if (app.builtin) return ownTile(app, index);
  const plate = plateFor(app);
  const warning = el("span", { class: "warning", hidden: "" },
    svg(["M12 9v4", "M12 17h.01", "M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"]));
  const label = el("span", { class: "app-label" }, app.name);
  const link = el("a", {
    class: "app",
    href: app.url || "#store",
    target: "_blank",
    rel: "noopener noreferrer",
    title: app.about,
    draggable: "false",
    "data-app": app.id,
  }, el("span", { class: "app-icon" }, plate, warning), label);
  if (!app.url) link.removeAttribute("target");
  link.addEventListener("click", (e) => {
    if (e.defaultPrevented || !opensHere(e, app)) return;
    e.preventDefault();
    openApp(app);
  });
  link.style.animationDelay = `${index * 10}ms`;
  // Once only: dragging a tile moves it in the page, which would replay it.
  link.addEventListener("animationend", () => { link.style.animation = "none"; }, { once: true });
  state.tiles.set(app.id, { link, label, plate, warning, app });
  setStatus(app);
  return link;
}

// One of adlerOS's own apps on the home screen: its own icon (the dock's),
// opening its window. Its menu is the dock's for it (pin, Add to desktop).
function ownTile(app, index) {
  const plate = el("img", { src: `/api/dock-icon/${app.icon}`, alt: "", draggable: "false" });
  const warning = el("span", { class: "warning", hidden: "" });
  const label = el("span", { class: "app-label" }, app.name);
  const link = el("a", { class: "app own-app", href: "#", title: app.about || app.name, draggable: "false", "data-app": app.id },
    el("span", { class: "app-icon builtin-icon" }, plate, warning), label);
  link.addEventListener("click", (e) => {
    e.preventDefault();
    app.builtin.open();
  });
  link.style.animationDelay = `${index * 10}ms`;
  link.addEventListener("animationend", () => { link.style.animation = "none"; }, { once: true });
  state.tiles.set(app.id, { link, label, plate, warning, app });
  return link;
}

function setStatus(app) {
  const t = state.tiles.get(app.id);
  if (!t) return;
  t.app = app;
  t.link.classList.toggle("offline", !app.up);
  t.warning.hidden = app.up;
  // Like umbrelOS, an app that doesn't answer says so in place of its name.
  t.label.textContent = app.up ? app.name : "Offline";
  t.link.setAttribute("aria-label", app.up ? app.name : `${app.name} (offline)`);
}

// ------------------------------------------------------------- paged grid

function geometry() {
  const i = window.innerWidth >= 640 ? 1 : 0;
  const g = Object.fromEntries(Object.entries(GEOMETRY).map(([k, v]) => [k, v[i]]));
  g.appsMaxW = (g.appW + g.appXGap) * g.appsPerRowMax - g.appXGap + g.paddingX * 2;
  g.widgetW = g.appW * 2 + g.appXGap;
  g.widgetH ??= g.widgetW;
  return g;
}

function layout(force = false) {
  const area = $("grid-area");
  const stage = $("stage");
  if ($("desktop").hidden || !stage.clientHeight) return;
  const g = geometry();
  const root = document.documentElement.style;
  root.setProperty("--app-w", `${g.appW}px`);
  root.setProperty("--app-h", `${g.appH}px`);
  root.setProperty("--app-x-gap", `${g.appXGap}px`);
  root.setProperty("--app-y-gap", `${g.appYGap}px`);
  root.setProperty("--apps-padding-x", `${g.paddingX}px`);
  root.setProperty("--apps-max-w", `${g.appsMaxW}px`);
  root.setProperty("--widget-w", `${g.widgetW}px`);
  root.setProperty("--widget-h", `${g.widgetH}px`);

  const pageW = Math.min(stage.clientWidth, g.appsMaxW) - g.paddingX * 2;
  root.setProperty("--page-w", `${pageW}px`);
  const perRow = Math.max(1, Math.floor((pageW + g.appXGap) / (g.appW + g.appXGap)));

  // Rows that fit under the widgets, capped at rowsMax. Short screens drop
  // the widgets before they drop to a single row of apps.
  // The collection title takes the place of the page's 8px top padding.
  // A phone's page dots sit over the dock (phone.js), not under the apps.
  const pillsH = (phoneLayout() ? 0 : 32) + PAGE_TITLE_H - 8;
  const rowsIn = (h) => Math.floor((h - 8 + g.appYGap) / (g.appH + g.appYGap));
  const stageH = stage.clientHeight - parseFloat(getComputedStyle(stage).paddingTop);
  const widgetsH = g.widgetH + 8 + 20 + 20; // panel, gap, label, margin
  // The web search bar: a quarter of a widget tall (a phone has none on the
  // page: its search is the pill over the dock).
  const searchH = Math.max(38, Math.round(g.widgetH / 4));
  const searchBlockH = phoneLayout() ? 0 : searchH + 18;
  // No widgets picked: their place goes to apps ("Edit widgets" in the
  // long-press or right-click menu brings them back).
  const showWidgets = homeWidgetsChosen() && rowsIn(stageH - pillsH - searchBlockH - widgetsH) >= Math.min(2, g.rowsMax);
  // Without widgets, a wide screen's page takes up to two more rows of apps.
  const rowsMax = g.rowsMax + (!homeWidgetsChosen() && window.innerWidth >= 640 ? 2 : 0);
  const perCol = Math.max(1, Math.min(rowsMax, rowsIn(stageH - pillsH - searchBlockH - (showWidgets ? widgetsH : 0))));
  const widgetsFit = Math.max(1, Math.floor((pageW + g.appXGap) / (g.widgetW + g.appXGap)));
  const widgetCols = Math.min(widgetsFit, WIDGET_SLOTS);
  drawWidgets(showWidgets ? widgetCols : 0);
  // As wide as the widget row (or the app grid, when the widgets don't fit).
  const searchW = showWidgets ? widgetCols * g.widgetW + (widgetCols - 1) * g.appXGap
    : perRow * g.appW + (perRow - 1) * g.appXGap;
  root.setProperty("--web-search-w", `${searchW}px`);
  root.setProperty("--web-search-h", `${searchH}px`);
  area.style.height = `${PAGE_TITLE_H + perCol * g.appH + (perCol - 1) * g.appYGap}px`;

  const groups = homeGroups();
  state.grid = { perRow, perCol };
  const key = gridKey(groups);
  if (!force && key === state.layoutKey) return;
  state.layoutKey = key;
  draw(groups, perRow, perRow * perCol);
}

function gridKey(groups) {
  const { perRow, perCol } = state.grid || {};
  const folders = Object.entries(state.folders || {}).map(([id, f]) => `${id}:${f.name}:${f.apps.join("+")}`).join(";");
  return `${perRow}x${perCol}:${groups.map((c) => `${c.id}=${c.items.map((i) => i.key).join(",")}`).join("|")}#${folders}`;
}
