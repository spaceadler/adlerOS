// Music's window, its side, and moving around in it.
"use strict";

// ------------------------------------------------------------- the window

async function openMusic() {
  musicBuild();
  openWindow("music");
  if (!music.loaded) await musicLoad();
  else musicLoad(); // anything new since
}

function toggleMusic() { toggleWindow("music", () => openMusic()); }

// Closing it stops it; putting it away (another window over it) doesn't.
// On a phone, in the car and on the TV, closing it is only putting it away:
// the song plays on.
function mediaKeepsPlaying() { return phoneLayout() || carOn() || tvOn(); }
function closeMusic() {
  if (!mediaKeepsPlaying()) music.audio.pause();
  musicSave();
  closeWindow("music");
}

function musicBuild() {
  if (music.built) return;
  music.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Music" }, svg(MU_ICONS.close));
  close.addEventListener("click", closeMusic);
  const section = el("section", { id: "music", class: "sheet music-app", "aria-label": "Music", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "mu-shell", id: "mu-shell" },
      el("aside", { class: "mu-side", id: "mu-side" }, musicSearchBox(), el("nav", { class: "mu-side-nav", id: "mu-side-nav", "aria-label": "Music" })),
      el("main", { class: "mu-main", id: "mu-main", tabindex: "-1" }),
      el("aside", { class: "mu-panel", id: "mu-panel" }),
      musicBar()),
    musicMiniView());
  document.body.insertBefore(section, $("modal"));
  $("mu-shell").append(sideToggle(section, "music"));
  // Left in the mini player at the last reload: the window's own size back.
  miniRestore("music", MU_MINI_KEY, false);
  registerWindow("music", { title: "Music", close: closeMusic, hide: () => closeWindow("music"), dock: "music", size: [1180, 760] });
  $("mu-main").addEventListener("scroll", () => music.vdraw?.(), { passive: true });
  new ResizeObserver(() => music.vdraw?.(true)).observe($("mu-main"));
  section.addEventListener("keydown", musicKeys);
  for (const type of ["contextmenu", "click"]) section.addEventListener(type, (e) => { if (e.clientX || e.clientY) music.menuAt = { x: e.clientX, y: e.clientY }; }, true);
  musicRenderSide();
  musicMessage("Opening your music…");
  musicBarUpdate();
}

function musicKeys(e) {
  const typing = e.target.closest("input, textarea, select, [contenteditable]");
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "f") {
    e.preventDefault();
    $("mu-search")?.focus();
    return;
  }
  if (typing || e.ctrlKey || e.metaKey || e.altKey) return;
  if (e.key === " " && !e.target.closest("button")) { e.preventDefault(); musicToggle(); }
  // L: a heart on the song that's picked, else the one playing.
  if (e.key.toLowerCase() === "l") { e.preventDefault(); musicToggleFavorite(e.target.closest(".mu-row[data-id]")?.dataset.id || muCurrent()); }
}

// ------------------------------------------------------------- the side

// The search box, once (typing in it shouldn't lose it).
function musicSearchBox() {
  const search = el("input", { class: "field-input mu-search", id: "mu-search", type: "search", placeholder: "Search", spellcheck: "false", autocomplete: "off" });
  let timer = null;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      const query = search.value;
      if (query.trim()) musicShow({ kind: "search", query }, music.view.kind !== "search");
      else if (music.view.kind === "search") musicNav(-1);
    }, 140);
  });
  search.addEventListener("keydown", (e) => { if (e.key === "Escape" && search.value) { e.stopPropagation(); search.value = ""; search.dispatchEvent(new Event("input")); } });
  return el("label", { class: "mu-search-box" }, svg(MU_ICONS.search), search);
}

function musicRenderSide() {
  const side = $("mu-side-nav");
  if (!side) return;
  const item = (kind, label, icon) => {
    const on = music.view.kind === kind || (kind === "albums" && music.view.kind === "album") || (kind === "artists" && music.view.kind === "artist");
    const b = el("button", { type: "button", class: `mu-nav${on ? " on" : ""}` }, svg(MU_ICONS[icon]), el("span", {}, label));
    b.addEventListener("click", () => musicShow({ kind }));
    return b;
  };
  const lists = music.playlists.map((p) => {
    const b = el("button", { type: "button", class: `mu-nav mu-nav-list${music.view.kind === "playlist" && music.view.key === p.id ? " on" : ""}`, title: p.name }, el("span", {}, p.name));
    b.addEventListener("click", () => musicShow({ kind: "playlist", key: p.id }));
    b.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, musicListMenu(p)); });
    musicDropOn(b, p);
    return b;
  });
  const add = el("button", { type: "button", class: "mu-nav mu-nav-new" }, svg(MU_ICONS.plus), el("span", {}, "New playlist"));
  add.addEventListener("click", () => musicNewList());
  side.replaceChildren(
    item("home", "Home", "home"), item("radio", "Radio", "radio"),
    el("h3", { class: "mu-side-title" }, "Library"),
    item("songs", "Songs", "songs"), item("favorites", "Favorites", "heart"), item("mostplayed", "Most played", "mostplayed"),
    item("albums", "Albums", "albums"), item("artists", "Artists", "artists"), item("playlists", "Playlists", "playlists"),
    el("h3", { class: "mu-side-title" }, "Playlists"), ...lists, add);
}

// ------------------------------------------------------- moving around

// view: {kind: home | radio | songs | favorites | mostplayed | albums |
// artists | playlists | album | artist | playlist | search, key}. Back and
// forward: the mouse's side buttons.
function musicShow(view, push = true) {
  if (push && (view.kind !== music.view.kind || view.key !== music.view.key)) {
    music.back = [...music.back, { ...music.view, scroll: $("mu-main").scrollTop }].slice(-50);
    music.fwd = [];
  }
  const moved = view.kind !== music.view.kind || view.key !== music.view.key;
  music.view = { ...view };
  if (moved) viewIn($("mu-main"));
  // Up next or the lyrics in the list's place (a narrow window): out of the way.
  if (music.panel && getComputedStyle($("mu-main")).visibility === "hidden") musicSetPanel(null);
  musicRender();
  musicRenderSide();
}

function musicNav(dir) {
  const to = (dir < 0 ? music.back : music.fwd).pop();
  if (!to) return;
  (dir < 0 ? music.fwd : music.back).push({ ...music.view, scroll: $("mu-main").scrollTop });
  music.view = to;
  $("mu-search").value = to.kind === "search" ? to.query || "" : "";
  (dir < 0 ? viewBack : viewFwd)($("mu-main"));
  musicRender();
  musicRenderSide();
  $("mu-main").scrollTop = to.scroll || 0;
  music.vdraw?.();
}
registerNav("music", (dir) => musicNav(dir));

function musicRender() {
  const main = $("mu-main");
  if (!main || !music.loaded) return;
  music.vdraw = null;
  if (!music.found && music.view.kind !== "radio") { // stations need no folder
    return main.replaceChildren(el("div", { class: "mu-empty" }, el("h2", {}, "No music folder"),
      el("p", {}, `adlerOS looks for your music in ${music.dir} (MUSIC_DIR in the settings file, in your storage).`)));
  }
  const v = music.view;
  const views = {
    songs: musicSongsView, favorites: musicFavoritesView, mostplayed: musicMostPlayedView, albums: musicAlbumsView,
    artists: musicArtistsView, playlists: musicPlaylistsView, radio: musicRadioView, search: musicSearchView,
    album: () => musicAlbumView(music.albums.get(v.key)), artist: () => musicArtistView(music.artists.get(v.key)),
    playlist: () => musicPlaylistView(music.playlists.find((p) => p.id === v.key)),
  };
  const page = (views[v.kind] || musicHomeView)();
  main.replaceChildren(page);
  main.scrollTop = 0;
  music.vdraw?.();
  musicMarkPlaying();
}

const musicGo = (kind, key) => musicShow({ kind, key });
const musicAlbumKey = (s) => (s?.album ? `${muNorm(s.albumArtist || s.artists[0] || "")}\u0001${muNorm(s.album)}` : null);
