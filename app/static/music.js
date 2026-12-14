// Music: your songs (MUSIC_DIR in your storage), by song, album, artist and
// playlist (its .m3u8 files), your favorites (with Navidrome, its stars) and
// what you play most, with radio made from your own library (songs
// your playlists put together, the same artists, genre and years), a queue
// (play next, add to queue), shuffle and repeat, and lyrics that follow the
// song (an .lrc beside it, or its own). Closing the window stops it (on a
// phone it keeps playing, as an iPhone's music does: the lock screen pauses
// it); put away (another window over it, minimized) it keeps playing. A song or an
// .m3u8 opened from My Computer plays here. The keyboard's media keys work
// (the Media Session API), and the mouse's side buttons go back and forward.
// Uses el, svg, $, api, toast, openMenu, nameDialog, confirmDialog, fileUrl,
// openFiles, registerWindow, registerNav and winLoad/winSave.
"use strict";

const MUSIC_KEY = "adleros.music";
const muCollator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const MU_ICONS = {
  play: ["M7 4.5v15l12.5-7.5z"], pause: ["M8 5v14", "M16 5v14"], next: ["M5 5.5v13l9.5-6.5z", "M18.5 5v14"],
  prev: ["M19 5.5v13L9.5 12z", "M5.5 5v14"],
  shuffle: ["M16 3h5v5", "M4 20 21 3", "M21 16v5h-5", "m15 15 6 6", "m4 4 5 5"],
  repeat: ["m17 2 4 4-4 4", "M3 11V10a4 4 0 0 1 4-4h14", "m7 22-4-4 4-4", "M21 13v1a4 4 0 0 1-4 4H3"],
  volume: ["M11 5 6 9H2v6h4l5 4z", "M15.5 8.5a5 5 0 0 1 0 7", "M19 5a10 10 0 0 1 0 14"],
  muted: ["M11 5 6 9H2v6h4l5 4z", "m22 9-6 6", "m16 9 6 6"],
  queue: ["M3 6h13", "M3 12h13", "M3 18h8", "M18 14v7", "M14.5 17.5h7"],
  mini: ["M3 5h18v14H3z", "M12 11h6v5h-6z"], expand: ["M15 3h6v6", "M9 21H3v-6", "m21 3-7 7", "m3 21 7-7"],
  lyrics: ["M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z", "M8 9h8", "M8 13h5"],
  home: ["M3 10.5 12 3l9 7.5", "M5 9v11h14V9"],
  radio: ["M12 12h.01", "M16.2 7.8a6 6 0 0 1 0 8.4", "M7.8 16.2a6 6 0 0 1 0-8.4", "M19.1 4.9a10 10 0 0 1 0 14.2", "M4.9 19.1a10 10 0 0 1 0-14.2"],
  songs: ["M9 18V5l12-2v13", "M6 21a3 3 0 1 0 0-6 3 3 0 0 0 0 6z", "M18 19a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"],
  albums: ["M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20z", "M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z"],
  artists: ["M20 21a8 8 0 0 0-16 0", "M12 13a5 5 0 1 0 0-10 5 5 0 0 0 0 10z"],
  playlists: ["M21 15V6", "M18.5 18a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z", "M12 12H3", "M16 6H3", "M12 18H3"],
  search: ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"],
  heart: ["M20.8 4.6a5.5 5.5 0 0 0-7.8 0L12 5.7l-1-1.1a5.5 5.5 0 0 0-7.8 7.8L12 21.2l8.8-8.8a5.5 5.5 0 0 0 0-7.8z"],
  mostplayed: ["m22 7-8.5 8.5-5-5L2 17", "M16 7h6v6"],
  more: ["M12 12h.01", "M19 12h.01", "M5 12h.01"], plus: ["M12 5v14", "M5 12h14"], close: ["M18 6 6 18", "m6 6 12 12"],
};

const music = {
  built: false, loaded: false, loading: null, scanTimer: null,
  dir: null, found: true,
  songs: new Map(), // id → song (the library's; an id is its path in MUSIC_DIR)
  extra: new Map(), // songs from elsewhere (/user/…), played from My Computer or a playlist
  all: [], albums: new Map(), artists: new Map(), playlists: [], inLists: new Map(),
  plays: { counts: {}, recent: [] },
  favorites: new Map(), favPending: new Map(), // id → when it got its heart; hearts on their way to the server
  view: { kind: "home" }, back: [], fwd: [],
  sort: {}, selected: null, vdraw: null, menuAt: { x: 200, y: 200 },
  queue: [], at: -1, addedUntil: -1, original: null, from: "", radio: null,
  stations: [], // your stations from the internet (Klassik Radio…): in the queue as station:<id>
  logoTimer: null,
  shuffle: false, repeat: "off", counted: false, errors: 0,
  panel: null, lyrics: null, lyricsScrolled: 0, seeking: false,
  audio: new Audio(),
  hls: null, hlsFor: null, // an HLS station's hls.js player, and the station it was tried for
};
music.audio.preload = "auto";

const muSong = (id) => music.songs.get(id) || music.extra.get(id);
const muIsStation = (id) => typeof id === "string" && id.startsWith("station:");
const muNorm = (t) => String(t || "").normalize("NFKD").replace(/[̀-ͯ]/g, "").toLowerCase();
const muArtists = (s) => (s?.station ? s.now || "Live radio" : s?.artists?.length ? s.artists.join(", ") : "Unknown artist");
const muCurrent = () => (music.at >= 0 ? music.queue[music.at] : null);
const muUrl = (id) => (muIsStation(id) ? `/api/music/station/${encodeURIComponent(muSong(id).station)}/stream?t=${Date.now()}`
  : fileUrl(id.startsWith("/") ? id : `${music.dir}/${id}`, true));
const muCover = (id) => `/api/music/cover?id=${encodeURIComponent(id)}&v=${muSong(id)?.added || 0}`;

function muTime(seconds) {
  if (!Number.isFinite(seconds) || seconds < 0) return "–:––";
  const s = Math.round(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  return h ? `${h}:${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}` : `${m}:${String(s % 60).padStart(2, "0")}`;
}

function muLength(ids) {
  const total = ids.reduce((n, id) => n + (muSong(id)?.duration || 0), 0);
  const h = Math.floor(total / 3600);
  const m = Math.round((total % 3600) / 60);
  return h ? `${h} hr ${m} min` : `${m} min`;
}

const muCount = (n, one, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;

function muShuffled(list) {
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

// ------------------------------------------------------------ the library

async function musicLoad() {
  if (music.loading) return music.loading;
  music.loading = (async () => {
    const { status, body } = await api("/api/music/library").catch(() => ({ status: 0 }));
    if (status === 401) return showLock();
    if (status !== 200) {
      musicMessage(body?.error || "Can't reach your music right now.");
      return;
    }
    if (body.scanning && !body.songs) {
      // The first look round: how far it's got, then again.
      musicMessage(`Looking through your music… ${body.total ? `${body.done.toLocaleString()} of ${body.total.toLocaleString()} songs` : ""}`);
      clearTimeout(music.scanTimer);
      music.scanTimer = setTimeout(() => { music.loading = null; musicLoad(); }, 1500);
      return;
    }
    musicIndex(body);
    await musicLoadStations();
    const first = !music.loaded;
    music.loaded = true;
    music.sync = musicSync();
    if (first) musicRestore();
    musicRenderSide();
    musicRender();
  })();
  try { await music.loading; } finally { music.loading = null; }
}

function musicIndex(body) {
  music.dir = body.dir;
  music.found = body.found !== false;
  music.songs = new Map(body.songs.map((s) => [s.id, s]));
  music.all = body.songs;
  music.plays = { counts: body.plays?.counts || {}, recent: body.plays?.recent || [], lists: Array.isArray(body.plays?.lists) ? body.plays.lists : [] };
  musicListsFromDevice();
  musicSetFavorites(body.favorites);
  music.albums = new Map();
  music.artists = new Map();
  const artist = (name) => {
    const key = muNorm(name);
    if (!music.artists.has(key)) music.artists.set(key, { key, name, ids: [], albums: new Set() });
    return music.artists.get(key);
  };
  for (const s of body.songs) {
    s.key = muNorm(`${s.title} ${s.artists.join(" ")} ${s.album}`);
    const by = s.albumArtist || s.artists[0] || "";
    if (s.album) {
      const key = `${muNorm(by)}\u0001${muNorm(s.album)}`;
      let album = music.albums.get(key);
      if (!album) music.albums.set(key, album = { key, title: s.album, artist: by, year: s.year, ids: [], cover: null, added: 0 });
      album.ids.push(s.id);
      album.added = Math.max(album.added, s.added);
      if (!album.cover && s.cover) album.cover = s.id;
      if (!album.year && s.year) album.year = s.year;
      if (by) artist(by).albums.add(key);
    }
    for (const name of s.artists) artist(name).ids.push(s.id);
  }
  for (const album of music.albums.values()) {
    album.ids.sort((a, b) => {
      const x = music.songs.get(a);
      const y = music.songs.get(b);
      return (x.disc || 1) - (y.disc || 1) || (x.track || 999) - (y.track || 999) || muCollator.compare(x.title, y.title);
    });
  }
  music.playlists = (body.playlists || []).sort((a, b) => muCollator.compare(a.name, b.name));
  music.inLists = new Map();
  music.playlists.forEach((p, i) => {
    for (const id of p.items) {
      if (!music.inLists.has(id)) music.inLists.set(id, []);
      music.inLists.get(id).push(i);
    }
  });
}

function musicMessage(text) {
  if (!music.built) return;
  $("mu-main").replaceChildren(el("div", { class: "mu-empty" }, el("p", {}, text)));
}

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
  if (!music.found) {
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

// --------------------------------------------------------- the pieces

function musicArt(id, { round = false } = {}) {
  const s = id ? muSong(id) : null;
  if (s?.station) return musicStationArt(s.title, s.logo);
  const box = el("span", { class: `mu-art${round ? " round" : ""}` });
  if (s?.cover) {
    const img = el("img", { src: muCover(id), alt: "", loading: "lazy", decoding: "async", draggable: "false" });
    img.addEventListener("error", () => img.remove());
    box.append(img);
  } else box.append(svg(MU_ICONS.songs));
  return box;
}

function musicButton(label, icon, run, kind = "secondary") {
  const b = el("button", { type: "button", class: `mu-button ${kind}${icon === "play" ? " fill" : ""}` }, ...(icon ? [svg(MU_ICONS[icon])] : []), el("span", {}, label));
  b.addEventListener("click", run);
  return b;
}

function musicIconButton(label, icon, run, extra = "") {
  const b = el("button", { type: "button", class: `mu-icon ${extra}`, title: label, "aria-label": label }, svg(MU_ICONS[icon]));
  b.addEventListener("click", run);
  return b;
}

function musicHead(title, sub, ...buttons) {
  return el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, title), sub ? el("p", { class: "mu-head-sub" }, sub) : ""),
    el("div", { class: "mu-head-actions" }, ...buttons));
}

function musicPlayButtons(ids, from, radio) {
  return [
    musicButton("Play", "play", () => musicPlayList(ids, 0, { from, shuffle: false }), "primary"),
    musicButton("Shuffle", "shuffle", () => musicPlayList(ids, -1, { from, shuffle: true })),
    ...(radio ? [musicButton("Radio", "radio", () => musicRadio(radio))] : []),
  ];
}

// A card: an album, an artist, a playlist, a station.
function musicCard({ art, title, sub, open, play, menu, round = false, label }) {
  const playButton = play ? el("button", { type: "button", class: "mu-card-play", "aria-label": `Play ${title}` }, svg(MU_ICONS.play)) : null;
  playButton?.addEventListener("click", (e) => { e.stopPropagation(); play(); });
  const card = el("div", { class: `mu-card${round ? " round" : ""}`, role: "link", tabindex: "0", title: label || title },
    el("div", { class: "mu-card-art" }, art, ...(playButton ? [playButton] : [])),
    el("div", { class: "mu-card-title" }, title), sub ? el("div", { class: "mu-card-sub" }, sub) : "");
  card.addEventListener("click", open);
  card.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); open(); } });
  if (menu) card.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, menu()); });
  return card;
}

function musicAlbumCard(album) {
  return musicCard({
    art: musicArt(album.cover), title: album.title, sub: album.artist || "Unknown artist",
    open: () => musicGo("album", album.key), play: () => musicPlayList(album.ids, 0, { from: album.title, shuffle: false }),
    menu: () => musicIdsMenu(album.ids, { from: album.title, album }),
  });
}

function musicArtistCard(a) {
  const cover = a.ids.find((id) => muSong(id)?.cover);
  return musicCard({
    art: musicArt(cover, { round: true }), title: a.name, sub: muCount(a.ids.length, "song"), round: true,
    open: () => musicGo("artist", a.key), play: () => musicPlayList(a.ids, -1, { from: a.name, shuffle: true }),
    menu: () => musicIdsMenu(a.ids, { from: a.name, artist: a }),
  });
}

function musicListArt(p) {
  const covers = [...new Set(p.items.filter((id) => muSong(id)?.cover).map((id) => musicAlbumKey(muSong(id)) || id))]
    .slice(0, 4).map((key) => (music.albums.get(key)?.cover || key));
  if (covers.length < 4) return musicArt(covers[0]);
  return el("span", { class: "mu-art mu-collage" }, ...covers.map((id) => musicArt(id)));
}

function musicListCard(p) {
  return musicCard({
    art: musicListArt(p), title: p.name, sub: muCount(p.items.length, "song"),
    open: () => musicGo("playlist", p.id), play: () => musicPlayList(p.items, 0, { from: p.name, shuffle: false }), menu: () => musicListMenu(p),
  });
}

function musicShelf(title, cards, more = null) {
  if (!cards.length) return "";
  const head = el("div", { class: "mu-shelf-head" }, el("h2", {}, title));
  if (more) {
    const b = el("button", { type: "button", class: "mu-link" }, "See all");
    b.addEventListener("click", more);
    head.append(b);
  }
  return el("section", { class: "mu-shelf" }, head, el("div", { class: "mu-shelf-row" }, ...cards));
}

// A list of songs that only draws the rows in view: thousands of them stay quick.
function musicVirtual(box, { count, height, render }) {
  const main = $("mu-main");
  box.style.height = `${count * height}px`;
  const rows = new Map();
  const draw = (fresh = false) => {
    if (!box.isConnected) return;
    if (fresh) { for (const n of rows.values()) n.remove(); rows.clear(); }
    const top = main.scrollTop - ((box.getBoundingClientRect().top - main.getBoundingClientRect().top) / drawnScale(main) + main.scrollTop);
    const first = Math.max(0, Math.floor(top / height) - 8);
    const last = Math.min(count - 1, Math.ceil((top + main.clientHeight) / height) + 8);
    for (const [i, n] of rows) if (i < first || i > last) { n.remove(); rows.delete(i); }
    for (let i = first; i <= last; i++) {
      if (rows.has(i)) continue;
      const n = render(i);
      n.style.top = `${i * height}px`;
      box.append(n);
      rows.set(i, n);
    }
    musicMarkPlaying(box);
  };
  return draw;
}

// ---------------------------------------------------------- the songs

const MU_SORTS = { title: "Title", artist: "Artist", album: "Album", added: "Recently added", plays: "Most played", time: "Time" };

function musicSorted(ids, by) {
  const get = (id) => muSong(id);
  const plays = music.plays.counts;
  const sorter = {
    title: (a, b) => muCollator.compare(get(a).title, get(b).title),
    artist: (a, b) => muCollator.compare(muArtists(get(a)), muArtists(get(b))) || muCollator.compare(get(a).album, get(b).album)
      || (get(a).track || 0) - (get(b).track || 0),
    album: (a, b) => muCollator.compare(get(a).album, get(b).album) || (get(a).disc || 1) - (get(b).disc || 1) || (get(a).track || 0) - (get(b).track || 0),
    added: (a, b) => get(b).added - get(a).added,
    plays: (a, b) => (plays[b] || 0) - (plays[a] || 0) || muCollator.compare(get(a).title, get(b).title),
    time: (a, b) => (get(a).duration || 0) - (get(b).duration || 0),
  }[by];
  return sorter ? [...ids].sort(sorter) : [...ids];
}

// A table of songs: a click picks one, a double click (or Enter, or a tap)
// plays from it; the heart makes it a favorite; right-click for the rest.
// ctx: {ids, from, playlist, number, plays (each one's, where the album goes)}.
function musicTable(ctx) {
  const { ids } = ctx;
  const head = el("div", { class: "mu-thead", role: "row" }, el("span", {}, ctx.number ? "#" : ""), el("span", {}, "Title"),
    el("span", { class: "mu-col-artist" }, "Artist"), el("span", { class: "mu-col-album" }, ctx.plays ? "Plays" : "Album"), el("span", {}),
    el("span", { class: "mu-col-time" }, "Time"));
  const box = el("div", { class: "mu-tbody", role: "rowgroup" });
  const row = (i) => musicRow(ids[i], i, ctx);
  if (ids.length > 300 && !ctx.playlist) music.vdraw = musicVirtual(box, { count: ids.length, height: 52, render: row });
  else box.append(...ids.map((_, i) => row(i)));
  musicTableEvents(box, ctx);
  return el("div", { class: `mu-table${ids.length > 300 && !ctx.playlist ? " virtual" : ""}`, role: "table" }, head, box);
}

function musicRow(id, i, ctx) {
  const s = muSong(id);
  if (!s) return el("div", { class: "mu-row missing" });
  const artist = el("span", { class: "mu-col-artist mu-cell" }, ...s.artists.flatMap((name, k) => [
    ...(k ? [", "] : []), el("span", { class: "mu-link-text", "data-artist": muNorm(name) }, name)]));
  const album = ctx.plays ? el("span", { class: "mu-col-album mu-cell mu-plays" }, muCount(music.plays.counts[id] || 0, "play"))
    : el("span", { class: "mu-col-album mu-cell" }, s.album ? el("span", { class: "mu-link-text", "data-album": musicAlbumKey(s) || "" }, s.album) : "");
  const n = ctx.number ? (ctx.number === "track" ? s.track || "" : i + 1) : null;
  const r = el("div", { class: "mu-row", role: "row", tabindex: "-1", "data-id": id, "data-i": String(i), draggable: "true" },
    n !== null ? el("span", { class: "mu-num" }, String(n), svg(MU_ICONS.play)) : musicArt(id),
    el("span", { class: "mu-cell mu-cell-title" }, el("span", { class: "mu-title" }, s.title), el("span", { class: "mu-sub" }, muArtists(s))),
    artist, album, musicFavButton(id), el("span", { class: "mu-col-time mu-cell" }, muTime(s.duration)));
  if (music.selected === id) r.classList.add("selected");
  return r;
}

function musicTableEvents(box, ctx) {
  const rowOf = (e) => e.target.closest(".mu-row[data-id]");
  const play = (r) => musicPlayList(ctx.ids, Number(r.dataset.i), { from: ctx.from, shuffle: null });
  const pick = (r) => {
    music.selected = r.dataset.id;
    box.querySelectorAll(".mu-row.selected").forEach((n) => n.classList.remove("selected"));
    r.classList.add("selected");
    r.focus({ preventScroll: true });
  };
  box.addEventListener("click", (e) => {
    const r = rowOf(e);
    if (!r) return;
    if (e.target.closest(".mu-fav")) return musicToggleFavorite(r.dataset.id);
    const link = e.target.closest("[data-artist], [data-album]");
    if (link?.dataset.artist) return musicGo("artist", link.dataset.artist);
    if (link?.dataset.album) return musicGo("album", link.dataset.album);
    if (e.target.closest(".mu-num") || matchMedia("(pointer: coarse)").matches) return play(r);
    pick(r);
  });
  box.addEventListener("dblclick", (e) => { const r = rowOf(e); if (r && !e.target.closest("[data-artist], [data-album], .mu-fav")) play(r); });
  box.addEventListener("keydown", (e) => {
    const r = rowOf(e);
    if (!r) return;
    if (e.key === "Enter") { e.preventDefault(); play(r); }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      e.stopPropagation();
      const i = Number(r.dataset.i) + (e.key === "ArrowDown" ? 1 : -1);
      if (i < 0 || i >= ctx.ids.length) return;
      const main = $("mu-main");
      let next = box.querySelector(`.mu-row[data-i="${i}"]`);
      if (!next) {
        main.scrollTop += e.key === "ArrowDown" ? 52 : -52;
        music.vdraw?.();
        next = box.querySelector(`.mu-row[data-i="${i}"]`);
      }
      if (next) { pick(next); next.scrollIntoView({ block: "nearest" }); }
    }
  });
  box.addEventListener("contextmenu", (e) => {
    const r = rowOf(e);
    if (!r) return;
    e.preventDefault();
    openMenu(e.clientX, e.clientY, musicIdsMenu([r.dataset.id], { ...ctx, index: Number(r.dataset.i) }));
  });
  box.addEventListener("dragstart", (e) => {
    const r = rowOf(e);
    if (!r) return;
    e.dataTransfer.effectAllowed = "copyMove";
    e.dataTransfer.setData("text/x-adleros-songs", JSON.stringify([r.dataset.id]));
  });
  if (ctx.playlist) musicReorder(box, ctx);
}

function musicSongsView() {
  const by = music.sort.songs || "title";
  const ids = musicSorted(music.all.map((s) => s.id), by);
  const sort = el("select", { class: "field-input mu-sort", "aria-label": "Sort songs by" },
    ...Object.entries(MU_SORTS).map(([k, label]) => el("option", { value: k, ...(k === by ? { selected: "" } : {}) }, label)));
  sort.addEventListener("change", () => { music.sort.songs = sort.value; musicSave(); musicRender(); });
  return el("div", { class: "mu-page" }, musicHead("Songs", `${muCount(ids.length, "song")}, ${muLength(ids)}`, sort, ...musicPlayButtons(ids, "Songs")),
    musicTable({ ids, from: "Songs" }));
}

// ------------------------------------------------- favorites, most played

// Favorites: the songs with a heart (id → when, in seconds). With Navidrome
// they're its stars: one starred in its app or on your phone is here, and a
// heart here stars it there.
function musicSetFavorites(favorites) {
  music.favorites = new Map(Object.entries(favorites || {}));
  for (const [id, on] of music.favPending) {
    if (on) music.favorites.set(id, music.favorites.get(id) || Math.floor(Date.now() / 1000)); else music.favorites.delete(id);
  }
}

function musicFavState(b, on) {
  b.classList.toggle("on", on);
  b.setAttribute("aria-pressed", String(on));
  b.setAttribute("aria-label", on ? "Remove from Favorites" : "Add to Favorites");
  b.title = on ? "Remove from Favorites (L)" : "Add to Favorites (L)";
}

// The heart beside a song (only your library's: Navidrome has no others).
function musicFavButton(id) {
  if (!music.songs.has(id)) return el("span", {});
  const b = el("button", { type: "button", class: "mu-fav", tabindex: "-1" }, svg(MU_ICONS.heart));
  musicFavState(b, music.favorites.has(id));
  return b;
}

// The hearts on show, and the bar's, after a favorite changed.
function musicMarkFavorites() {
  $("mu-main")?.querySelectorAll(".mu-row[data-id] .mu-fav").forEach((b) => musicFavState(b, music.favorites.has(b.closest(".mu-row").dataset.id)));
  musicBarUpdate();
  if (typeof bigNowUpdate === "function") bigNowUpdate();
}

// Every heart on show for a song: its rows, and the bar's and the TV's
// while it's the one playing.
function musicFavButtonsFor(id) {
  const out = [...document.querySelectorAll(`.mu-row[data-id="${CSS.escape(id)}"] .mu-fav`)];
  if (muCurrent() === id) out.push(...document.querySelectorAll(".mu-bar-fav, #big-now-fav"));
  return out;
}

// A heart put on (or taken off), as Apple Music's: it breathes while it's
// saved, then fills with a burst (favPress, home/lava.js). Taken off in
// Favorites, the song stays until you go.
async function musicToggleFavorite(id) {
  if (!id) return;
  if (!music.songs.has(id)) return toast("Only songs in your music folder can be favorites.");
  if (music.favPending.has(id)) return; // one at a time
  const on = !music.favorites.has(id);
  music.favPending.set(id, on);
  let reply = null;
  const ok = await favPress(() => musicFavButtonsFor(id), async () => {
    reply = await api("/api/music/favorite", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id, on }) })
      .catch(() => ({ status: 0 }));
    if (reply.status !== 200) return false;
    if (on) music.favorites.set(id, Math.floor(Date.now() / 1000)); else music.favorites.delete(id);
    musicMarkFavorites();
    return true;
  }, on);
  music.favPending.delete(id);
  if (ok) return toast(on ? `${muSong(id).title} is in your favorites.` : `${muSong(id).title} isn't a favorite any more.`);
  toast(reply?.body?.error || "Couldn't change your favorites.");
}

// The same page again where you were on it: something it shows changed.
function musicRefresh() {
  const main = $("mu-main");
  const top = main.scrollTop;
  musicRender();
  main.scrollTop = top;
  music.vdraw?.();
}

function musicFavoritesView() {
  const by = music.sort.favorites || "liked";
  const liked = [...music.favorites].filter(([id]) => music.songs.has(id)).sort((a, b) => b[1] - a[1]).map(([id]) => id);
  const ids = by === "liked" ? liked : musicSorted(liked, by);
  if (!ids.length) {
    return el("div", { class: "mu-page" }, musicHead("Favorites", ""),
      el("p", { class: "mu-empty-line" }, `None yet. The heart beside a song (or L) makes it one${music.navidrome?.ok ? ", and stars it in Navidrome; one you star there is here too" : ""}.`));
  }
  const sort = el("select", { class: "field-input mu-sort", "aria-label": "Sort favorites by" },
    ...[["liked", "Recently favorited"], ...Object.entries(MU_SORTS)].map(([k, label]) => el("option", { value: k, ...(k === by ? { selected: "" } : {}) }, label)));
  sort.addEventListener("change", () => { music.sort.favorites = sort.value; musicSave(); musicRender(); });
  return el("div", { class: "mu-page" },
    musicHead("Favorites", `${muCount(ids.length, "song")}, ${muLength(ids)}`, sort, ...musicPlayButtons(ids, "Favorites", { kind: "favorites", label: "Favorites" })),
    musicTable({ ids, from: "Favorites" }));
}

// What you play most: plays here, and with Navidrome the ones it counted
// (its app's, your phone's) where it has more.
function musicMostPlayedView() {
  const counts = music.plays.counts;
  const ids = music.all.filter((s) => counts[s.id] > 0).map((s) => s.id)
    .sort((a, b) => counts[b] - counts[a] || muCollator.compare(muSong(a).title, muSong(b).title)).slice(0, 100);
  if (!ids.length) {
    return el("div", { class: "mu-page" }, musicHead("Most played", ""),
      el("p", { class: "mu-empty-line" }, "Nothing yet: a song counts once you've listened for half a minute."));
  }
  return el("div", { class: "mu-page" },
    musicHead("Most played", `The ${muCount(ids.length, "song")} you play most${music.navidrome?.ok ? ", here and in Navidrome's apps" : ""}`,
      ...musicPlayButtons(ids, "Most played", { kind: "you", label: "Your station" })),
    musicTable({ ids, from: "Most played", number: "index", plays: true }));
}

// ---------------------------------------------------------- the albums

function musicGrid(items, card, { minWidth = 168 } = {}) {
  const box = el("div", { class: "mu-grid-box" });
  const main = $("mu-main");
  let cols = 0;
  let rowH = 0;
  let draw = null;
  const layout = () => {
    const w = box.clientWidth || main.clientWidth - 64;
    const c = Math.max(2, Math.floor((w + 20) / (minWidth + 20)));
    if (c === cols && draw) return draw(false);
    cols = c;
    const cardW = (w - 20 * (cols - 1)) / cols;
    rowH = Math.round(cardW + 64);
    box.style.setProperty("--cols", String(cols));
    draw = musicVirtual(box, {
      count: Math.ceil(items.length / cols), height: rowH,
      render: (r) => el("div", { class: "mu-grid-row" }, ...items.slice(r * cols, r * cols + cols).map(card)),
    });
    draw(true);
  };
  music.vdraw = (fresh) => (fresh || !draw ? layout() : draw());
  return box;
}

function musicAlbumsView() {
  const by = music.sort.albums || "artist";
  const albums = [...music.albums.values()].sort({
    artist: (a, b) => muCollator.compare(a.artist, b.artist) || muCollator.compare(a.title, b.title),
    title: (a, b) => muCollator.compare(a.title, b.title),
    added: (a, b) => b.added - a.added,
    year: (a, b) => (b.year || 0) - (a.year || 0) || muCollator.compare(a.title, b.title),
  }[by]);
  const sort = el("select", { class: "field-input mu-sort", "aria-label": "Sort albums by" },
    ...[["artist", "Artist"], ["title", "Title"], ["added", "Recently added"], ["year", "Year"]]
      .map(([k, label]) => el("option", { value: k, ...(k === by ? { selected: "" } : {}) }, label)));
  sort.addEventListener("change", () => { music.sort.albums = sort.value; musicSave(); musicRender(); });
  return el("div", { class: "mu-page" }, musicHead("Albums", muCount(albums.length, "album"), sort), musicGrid(albums, musicAlbumCard));
}

function musicAlbumView(album) {
  if (!album) return el("div", { class: "mu-empty" }, el("p", {}, "That album isn't in your library any more."));
  const discs = new Set(album.ids.map((id) => muSong(id).disc || 1)).size > 1;
  const artist = el("button", { type: "button", class: "mu-link mu-hero-artist" }, album.artist || "Unknown artist");
  artist.addEventListener("click", () => musicGo("artist", muNorm(album.artist)));
  const more = musicIconButton("More", "more", (e) => openMenu(e.clientX, e.clientY, musicIdsMenu(album.ids, { from: album.title, album })));
  return el("div", { class: "mu-page" },
    el("header", { class: "mu-hero" }, musicArt(album.cover),
      el("div", { class: "mu-hero-text" }, el("p", { class: "mu-kicker" }, "Album"), el("h1", {}, album.title), artist,
        el("p", { class: "mu-head-sub" }, [album.year, muCount(album.ids.length, "song"), muLength(album.ids)].filter(Boolean).join(" · ")),
        el("div", { class: "mu-head-actions" }, ...musicPlayButtons(album.ids, album.title, { kind: "album", key: album.key, label: album.title }), more))),
    discs ? musicDiscs(album) : musicTable({ ids: album.ids, from: album.title, number: "track" }));
}

function musicDiscs(album) {
  const byDisc = new Map();
  for (const id of album.ids) {
    const d = muSong(id).disc || 1;
    if (!byDisc.has(d)) byDisc.set(d, []);
    byDisc.get(d).push(id);
  }
  return el("div", {}, ...[...byDisc].flatMap(([d, ids]) => [el("h3", { class: "mu-disc" }, `Disc ${d}`), musicTable({ ids, from: album.title, number: "track" })]));
}

// ---------------------------------------------------------- the artists

function musicArtistsView() {
  const artists = [...music.artists.values()].sort((a, b) => muCollator.compare(a.name.replace(/^the\s+/i, ""), b.name.replace(/^the\s+/i, "")));
  const box = el("div", { class: "mu-list" });
  music.vdraw = musicVirtual(box, {
    count: artists.length, height: 56,
    render: (i) => {
      const a = artists[i];
      const r = el("div", { class: "mu-list-row", role: "link", tabindex: "0", "data-artist": a.key },
        musicArt(a.ids.find((id) => muSong(id)?.cover), { round: true }), el("span", { class: "mu-title" }, a.name),
        el("span", { class: "mu-sub" }, muCount(a.ids.length, "song")));
      return r;
    },
  });
  box.addEventListener("click", (e) => { const r = e.target.closest("[data-artist]"); if (r) musicGo("artist", r.dataset.artist); });
  box.addEventListener("keydown", (e) => { const r = e.target.closest("[data-artist]"); if (r && e.key === "Enter") musicGo("artist", r.dataset.artist); });
  box.addEventListener("contextmenu", (e) => {
    const r = e.target.closest("[data-artist]");
    if (!r) return;
    e.preventDefault();
    const a = music.artists.get(r.dataset.artist);
    openMenu(e.clientX, e.clientY, musicIdsMenu(a.ids, { from: a.name, artist: a }));
  });
  return el("div", { class: "mu-page" }, musicHead("Artists", muCount(artists.length, "artist")), box);
}

function musicArtistView(a) {
  if (!a) return el("div", { class: "mu-empty" }, el("p", {}, "That artist isn't in your library any more."));
  const plays = music.plays.counts;
  const top = [...a.ids].sort((x, y) => (plays[y] || 0) - (plays[x] || 0) || (muSong(y).year || 0) - (muSong(x).year || 0)).slice(0, 10);
  const own = [...a.albums].map((k) => music.albums.get(k)).filter(Boolean).sort((x, y) => (y.year || 0) - (x.year || 0));
  const elsewhere = [...new Set(a.ids.map((id) => musicAlbumKey(muSong(id))).filter((k) => k && !a.albums.has(k)))]
    .map((k) => music.albums.get(k)).filter(Boolean);
  const all = musicSorted(a.ids, "album");
  const cover = a.ids.find((id) => muSong(id)?.cover);
  return el("div", { class: "mu-page" },
    el("header", { class: "mu-hero artist" }, musicArt(cover, { round: true }),
      el("div", { class: "mu-hero-text" }, el("p", { class: "mu-kicker" }, "Artist"), el("h1", {}, a.name),
        el("p", { class: "mu-head-sub" }, `${muCount(a.ids.length, "song")}${own.length ? `, ${muCount(own.length, "album")}` : ""}`),
        el("div", { class: "mu-head-actions" }, ...musicPlayButtons(all, a.name, { kind: "artist", key: a.key, label: a.name })))),
    el("h2", { class: "mu-section" }, a.ids.length > 10 ? "Top songs" : "Songs"), musicTable({ ids: top, from: a.name }),
    ...(a.ids.length > 10 ? [(() => {
      const b = el("button", { type: "button", class: "mu-link mu-all" }, `All ${a.ids.length} songs`);
      b.addEventListener("click", () => {
        const top = $("mu-main").scrollTop;
        music.view.allSongs = true;
        musicRender();
        $("mu-main").scrollTop = top;
      });
      return music.view.allSongs ? musicTable({ ids: all, from: a.name }) : b;
    })()] : []),
    ...(own.length ? [el("h2", { class: "mu-section" }, "Albums"), el("div", { class: "mu-wrap" }, ...own.map(musicAlbumCard))] : []),
    ...(elsewhere.length ? [el("h2", { class: "mu-section" }, "Appears on"), el("div", { class: "mu-wrap" }, ...elsewhere.slice(0, 40).map(musicAlbumCard))] : []));
}

// ------------------------------------------------------------ playlists

function musicPlaylistsView() {
  const make = musicButton("New playlist", "plus", () => musicNewList(), "primary");
  return el("div", { class: "mu-page" }, musicHead("Playlists", muCount(music.playlists.length, "playlist"), make),
    music.playlists.length ? el("div", { class: "mu-wrap" }, ...music.playlists.map(musicListCard))
      : el("p", { class: "mu-empty-line" }, "No playlists yet. A playlist is an .m3u8 file in your music folder, so spotdl's and other players' work here too."));
}

function musicPlaylistView(p) {
  if (!p) return el("div", { class: "mu-empty" }, el("p", {}, "That playlist isn't there any more."));
  const more = musicIconButton("More", "more", (e) => openMenu(e.clientX, e.clientY, musicListMenu(p)));
  const title = el("h1", { class: p.writable ? "mu-editable" : "", title: p.writable ? "Rename" : "" }, p.name);
  if (p.writable) title.addEventListener("click", () => musicRenameList(p));
  return el("div", { class: "mu-page" },
    el("header", { class: "mu-hero" }, musicListArt(p),
      el("div", { class: "mu-hero-text" }, el("p", { class: "mu-kicker" }, "Playlist"), title,
        el("p", { class: "mu-head-sub" }, [muCount(p.items.length, "song"), muLength(p.items), p.missing ? `${p.missing} not found` : ""].filter(Boolean).join(" · ")),
        el("div", { class: "mu-head-actions" }, ...musicPlayButtons(p.items, p.name, { kind: "playlist", key: p.id, label: p.name }), more))),
    p.items.length ? musicTable({ ids: p.items, from: p.name, playlist: p, number: "index" })
      : el("p", { class: "mu-empty-line" }, "Nothing in it yet: right-click a song, then Add to playlist."));
}

async function musicSaveList(p, items, name = p?.name) {
  const reply = await api("/api/music/playlists", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ save: { id: p?.id || null, name, items } }),
  }).catch(() => ({ status: 0 }));
  if (reply.status !== 200) { toast(reply.body?.error || "Couldn't save the playlist."); return null; }
  const saved = reply.body;
  const i = music.playlists.findIndex((x) => x.id === (p?.id || saved.id));
  if (i >= 0) music.playlists[i] = saved; else music.playlists.push(saved);
  music.playlists.sort((a, b) => muCollator.compare(a.name, b.name));
  music.inLists = new Map();
  music.playlists.forEach((x, k) => x.items.forEach((id) => { if (!music.inLists.has(id)) music.inLists.set(id, []); music.inLists.get(id).push(k); }));
  if (music.view.kind === "playlist" && music.view.key === p?.id) music.view.key = saved.id;
  musicRenderSide();
  return saved;
}

async function musicNewList(ids = []) {
  const name = await nameDialog({ title: "New playlist", button: "Create" });
  if (!name) return null;
  const made = await musicSaveList(null, ids, name);
  if (made && !ids.length) musicGo("playlist", made.id);
  else if (made) toast(`Added to ${made.name}.`);
  return made;
}

async function musicRenameList(p) {
  const name = await nameDialog({ title: "Rename playlist", value: p.name, button: "Rename" });
  if (!name || name === p.name) return;
  const saved = await musicSaveList(p, p.items, name);
  if (saved && music.view.kind === "playlist") { music.view.key = saved.id; musicRender(); }
}

async function musicDeleteList(p) {
  if (!(await confirmDialog({ title: `Delete ${p.name}?`, body: "Its .m3u8 file goes to the Trash; the songs stay.", button: "Delete", destructive: true }))) return;
  const reply = await api("/api/music/playlists", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ delete: p.id }) })
    .catch(() => ({ status: 0 }));
  if (reply.status !== 200) return toast(reply.body?.error || "Couldn't delete it.");
  music.playlists = music.playlists.filter((x) => x.id !== p.id);
  if (music.view.kind === "playlist" && music.view.key === p.id) musicShow({ kind: "playlists" });
  musicRenderSide();
}

async function musicAddTo(p, ids) {
  const fresh = ids.filter((id) => !p.items.includes(id));
  if (!fresh.length) return toast(`Already in ${p.name}.`);
  const saved = await musicSaveList(p, [...p.items, ...fresh]);
  if (saved) {
    toast(`Added to ${saved.name}.`);
    if (music.view.kind === "playlist" && music.view.key === saved.id) musicRender();
  }
}

function musicListMenu(p) {
  return [
    { label: "Play", run: () => musicPlayList(p.items, 0, { from: p.name, shuffle: false }) },
    { label: "Shuffle", run: () => musicPlayList(p.items, -1, { from: p.name, shuffle: true }) },
    { label: "Play next", run: () => musicPlayNext(p.items) }, { label: "Add to queue", run: () => musicAddToQueue(p.items) },
    { label: "Start radio", run: () => musicRadio({ kind: "playlist", key: p.id, label: p.name }) },
    ...(p.writable ? [{ label: "Rename…", run: () => musicRenameList(p) }, { label: "Delete", run: () => musicDeleteList(p), destructive: true }] : []),
    ...(p.path ? [{ label: `Show in ${computerName()}`, run: () => openFiles(p.path.split("/").slice(0, -1).join("/")) }] : []),
  ];
}

// Dragged onto a playlist in the side: added to it.
function musicDropOn(node, p) {
  node.addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("text/x-adleros-songs") && p.writable) { e.preventDefault(); node.classList.add("drop"); } });
  node.addEventListener("dragleave", () => node.classList.remove("drop"));
  node.addEventListener("drop", (e) => {
    e.preventDefault();
    node.classList.remove("drop");
    try { musicAddTo(p, JSON.parse(e.dataTransfer.getData("text/x-adleros-songs"))); } catch { /* not ours */ }
  });
}

// A playlist's songs: dragged into a new order (saved), or onto another
// playlist in the side.
function musicReorder(box, ctx) {
  let from = null;
  box.addEventListener("dragstart", (e) => {
    const r = e.target.closest(".mu-row[data-id]");
    if (!r) return;
    from = Number(r.dataset.i);
    r.classList.add("dragging");
  });
  box.addEventListener("dragend", () => { from = null; box.querySelectorAll(".dragging, .drop-above, .drop-below").forEach((n) => n.classList.remove("dragging", "drop-above", "drop-below")); });
  box.addEventListener("dragover", (e) => {
    const r = e.target.closest(".mu-row[data-id]");
    if (from === null || !r || !ctx.playlist.writable) return;
    e.preventDefault();
    box.querySelectorAll(".drop-above, .drop-below").forEach((n) => n.classList.remove("drop-above", "drop-below"));
    const rect = r.getBoundingClientRect();
    const below = e.clientY > rect.top + rect.height / 2;
    r.classList.add(below ? "drop-below" : "drop-above");
  });
  box.addEventListener("drop", async (e) => {
    const r = e.target.closest(".mu-row[data-id]");
    if (from === null || !r) return;
    e.preventDefault();
    const rect = r.getBoundingClientRect();
    let to = Number(r.dataset.i) + (e.clientY > rect.top + rect.height / 2 ? 1 : 0);
    const items = [...ctx.playlist.items];
    const [moved] = items.splice(from, 1);
    if (to > from) to--;
    items.splice(to, 0, moved);
    from = null;
    if (await musicSaveList(ctx.playlist, items)) musicRender();
  });
}

// -------------------------------------------------------------- menus

// What a right-click on songs (or an album, an artist) offers.
function musicIdsMenu(ids, ctx = {}) {
  const s = ids.length === 1 ? muSong(ids[0]) : null;
  const items = [
    { label: "Play next", run: () => musicPlayNext(ids) },
    { label: "Add to queue", run: () => musicAddToQueue(ids) },
    { label: "Start radio", run: () => musicRadio(ctx.artist ? { kind: "artist", key: ctx.artist.key, label: ctx.artist.name }
      : ctx.album ? { kind: "album", key: ctx.album.key, label: ctx.album.title } : { kind: "song", key: ids[0], label: s?.title || "Song" }) },
    { label: "Add to playlist…", run: () => musicPickList(ids) },
  ];
  if (s && music.songs.has(ids[0])) {
    items.push({ label: music.favorites.has(ids[0]) ? "Remove from Favorites" : "Add to Favorites", run: () => musicToggleFavorite(ids[0]) });
  }
  if (ctx.playlist?.writable && ctx.index !== undefined) {
    items.push({ label: `Remove from ${ctx.playlist.name}`, run: async () => {
      const left = ctx.playlist.items.filter((_, i) => i !== ctx.index);
      if (await musicSaveList(ctx.playlist, left)) musicRender();
    } });
  }
  if (s) {
    const key = musicAlbumKey(s);
    if (key && music.albums.has(key) && !ctx.album) items.push({ label: "Go to album", run: () => musicGo("album", key) });
    for (const name of s.artists.slice(0, 3)) {
      if (music.artists.has(muNorm(name))) items.push({ label: `Go to ${name}`, run: () => musicGo("artist", muNorm(name)) });
    }
    const path = ids[0].startsWith("/") ? ids[0] : `${music.dir}/${ids[0]}`;
    items.push({ label: `Show in ${computerName()}`, run: () => openFiles(path.split("/").slice(0, -1).join("/")) });
  }
  return items;
}

function musicPickList(ids) {
  const lists = music.playlists.filter((p) => p.writable).sort((a, b) => b.mtime - a.mtime);
  setTimeout(() => openMenu(music.menuAt.x, music.menuAt.y, [
    { label: "New playlist…", run: () => musicNewList(ids) },
    ...lists.slice(0, 30).map((p) => ({ label: p.name, run: () => musicAddTo(p, ids) })),
  ]), 0);
}

// ---------------------------------------------------- home, radio, search

// Recently played, the same on every device and in every mode (Music's
// Home, the TV, the car): the albums, playlists and stations you started,
// newest first (kept on the server), then the albums of the other songs
// you played.
function musicRecent(limit) {
  const out = [], seen = new Set();
  const add = (kind, item, key) => { if (item && !seen.has(`${kind}|${key}`)) { seen.add(`${kind}|${key}`); out.push({ kind, item }); } };
  for (const r of music.plays.lists) {
    if (out.length >= limit) break;
    if (r.kind === "album") add("album", music.albums.get(r.key), r.key);
    else if (r.kind === "playlist") add("playlist", music.playlists.find((p) => p.id === r.key), r.key);
    else if (r.kind === "station") add("station", music.stations.find((x) => x.id === r.key), r.key);
  }
  for (const id of music.plays.recent) {
    if (out.length >= limit) break;
    const key = musicAlbumKey(muSong(id));
    if (key) add("album", music.albums.get(key), key);
  }
  return out;
}

// What musicPlayList was given, if it's a whole album or playlist: first in
// Recently Played, here and on the server.
function musicNoteList(ids, from) {
  if (!from) return;
  const p = music.playlists.find((x) => x.name === from && x.items.filter((id) => muSong(id)).length === ids.length);
  let entry = p ? { kind: "playlist", key: p.id } : null;
  if (!entry) for (const a of music.albums.values()) if (a.title === from && a.ids.length === ids.length) { entry = { kind: "album", key: a.key }; break; }
  if (!entry) return;
  musicSendList(entry);
}
function musicSendList(entry) {
  music.plays.lists = [{ ...entry, at: Math.floor(Date.now() / 1000) }, ...music.plays.lists.filter((r) => !(r.kind === entry.kind && r.key === entry.key))].slice(0, 50);
  api("/api/music/played-list", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(entry) }).catch(() => {});
}
// The TV and the car once kept their own list, on each device: it joins
// the shared one, once.
function musicListsFromDevice() {
  const old = winLoad("adleros.bigRecent", null);
  if (!Array.isArray(old)) return;
  winSave("adleros.bigRecent", null);
  try { localStorage.removeItem("adleros.bigRecent"); } catch { /* not kept anyway */ }
  for (const r of [...old].reverse()) if ((r?.kind === "album" || r?.kind === "playlist") && typeof r.key === "string") musicSendList({ kind: r.kind, key: r.key });
}

function musicHomeView() {
  const added = [...music.albums.values()].sort((a, b) => b.added - a.added).slice(0, 18);
  const lists = [...music.playlists].sort((a, b) => b.mtime - a.mtime).slice(0, 18);
  const stations = musicStations().slice(0, 8);
  const hour = new Date().getHours();
  const hello = hour < 5 ? "Good night" : hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  return el("div", { class: "mu-page" }, musicHead(hello, `${muCount(music.all.length, "song")} in your library`,
    musicButton("Shuffle all", "shuffle", () => musicRadio({ kind: "all", label: "Your library" }), "primary")),
  musicNavidromeNote(),
  musicShelf("Recently played", musicRecent(18).map((r) => (r.kind === "album" ? musicAlbumCard(r.item) : r.kind === "station" ? musicNetCard(r.item) : musicListCard(r.item)))),
  musicShelf("Your stations", music.stations.map(musicNetCard), () => musicShow({ kind: "radio" })),
  musicShelf("Stations for you", stations.map(musicStationCard), () => musicShow({ kind: "radio" })),
  musicShelf("Recently added", added.map(musicAlbumCard), () => { music.sort.albums = "added"; musicShow({ kind: "albums" }); }),
  musicShelf("Your playlists", lists.map(musicListCard), () => musicShow({ kind: "playlists" })));
}

// Navidrome (same music folder): whether Music is connected. Music plays
// your files on its own; connected, what you play is Navidrome's too (now
// playing, then played: in its app, and the ones on your phone), your
// favorites are its stars, and its plays count here.
function musicNavidromeNote() {
  const box = el("div", { class: "mu-connect" });
  const draw = (st) => {
    if (st?.ok) return box.replaceChildren(el("span", { class: "mu-connect-dot ok" }), el("span", {}, "Connected to Navidrome: your favorites are its stars, and what you play there counts here too."));
    const why = !st ? "" : !st.configured
      ? "Music plays your files on its own. Connected to Navidrome, what you play shows there too (now playing, then played), in its app and the Subsonic apps on your phone; your favorites are its stars, and what you play there counts here."
      : `Navidrome isn't answering${st.url ? ` at ${st.url}` : ""}, so plays and favorites stay here for now.`;
    if (!why) return box.replaceChildren();
    const how = el("button", { type: "button", class: "mu-link mu-connect-how" }, st.configured ? "Is it running?" : "How");
    how.addEventListener("click", () => toast(st.configured ? "The App Store starts Navidrome; then plays and favorites go to it again."
      : `Put your Navidrome login in ${settingsFile()}, as NAVIDROME_USER and NAVIDROME_PASSWORD${settingsThen()}.`));
    box.replaceChildren(el("span", { class: "mu-connect-dot" }), el("span", {}, why, " "), how);
  };
  if (music.navidrome !== undefined) draw(music.navidrome);
  else (music.sync || musicSync()).then(() => draw(music.navidrome)).catch(() => {});
  return box;
}

// After the library: Navidrome's stars and plays brought over (the server
// asks it, every half a minute at most), and whether it's answering. What
// changed shows where you are; Favorites and Most played draw again.
async function musicSync() {
  const { status, body } = await api("/api/music/navidrome").catch(() => ({ status: 0 }));
  music.navidrome = status === 200 ? body : null;
  if (status !== 200 || !body || !music.loaded) return;
  const before = music.favorites;
  musicSetFavorites(body.favorites);
  let changed = before.size !== music.favorites.size || [...music.favorites.keys()].some((id) => !before.has(id));
  for (const [id, n] of Object.entries(body.counts || {})) {
    if (n > (music.plays.counts[id] || 0)) { music.plays.counts[id] = n; changed = true; }
  }
  if (!changed) return;
  if (music.view.kind === "favorites" || music.view.kind === "mostplayed") musicRefresh();
  else musicMarkFavorites();
}

// Stations: yours (what you play), your library shuffled, your artists,
// genres and playlists.
function musicStations() {
  const counts = music.plays.counts;
  const byArtist = [...music.artists.values()].map((a) => ({ a, score: a.ids.reduce((n, id) => n + (counts[id] || 0), 0) * 3 + a.ids.length }))
    .sort((x, y) => y.score - x.score).slice(0, 12).map(({ a }) => ({ kind: "artist", key: a.key, label: a.name, sub: "Artist radio", art: a.ids.find((id) => muSong(id)?.cover), round: true }));
  const genres = new Map();
  for (const s of music.all) if (s.genre) genres.set(s.genre, (genres.get(s.genre) || 0) + 1);
  const byGenre = [...genres].filter(([, n]) => n >= 10).sort((a, b) => b[1] - a[1]).slice(0, 10)
    .map(([g, n]) => ({ kind: "genre", key: g, label: g, sub: `${n} songs`, art: music.all.find((s) => s.genre === g && s.cover)?.id }));
  const lists = [...music.playlists].filter((p) => p.items.length >= 8).sort((a, b) => b.items.length - a.items.length).slice(0, 10)
    .map((p) => ({ kind: "playlist", key: p.id, label: p.name, sub: "From your playlist", list: p }));
  return [
    ...(music.plays.recent.length ? [{ kind: "you", label: "Your station", sub: "From what you play", art: music.plays.recent.find((id) => muSong(id)?.cover) }] : []),
    { kind: "all", label: "Your library", sub: "Everything, shuffled", art: music.all.find((s) => s.cover)?.id },
    ...byArtist.slice(0, 4), ...lists.slice(0, 3), ...byGenre.slice(0, 3), ...byArtist.slice(4), ...lists.slice(3), ...byGenre.slice(3),
  ];
}

function musicStationCard(st) {
  return musicCard({
    art: st.list ? musicListArt(st.list) : musicArt(st.art, { round: st.round }), title: st.label, sub: st.sub, round: st.round,
    open: () => musicRadio(st), play: () => musicRadio(st), label: `${st.label} radio`,
  });
}

function musicRadioView() {
  const stations = musicStations();
  const add = musicButton("Add stations…", "plus", musicStationDialog);
  return el("div", { class: "mu-page" }, musicHead("Radio", "Your stations from the internet, and ones made from your library.", add),
    el("h2", { class: "mu-section" }, "Your stations"),
    music.stations.length ? el("div", { class: "mu-wrap" }, ...music.stations.map(musicNetCard))
      : el("p", { class: "mu-empty-line mu-net-none" }, "Add a station from its playlist file (.m3u, .m3u8, .pls, or Kodi's .strm) or its web address: Add stations…"),
    el("h2", { class: "mu-section" }, "Made from your library"),
    el("p", { class: "mu-head-sub mu-net-sub" }, "Songs that go together in your playlists, the same artists, genres and years. They don't run out."),
    el("div", { class: "mu-wrap" }, ...stations.map(musicStationCard)));
}

function musicSearchView() {
  const query = music.view.query || "";
  const words = muNorm(query).split(/\s+/).filter(Boolean);
  if (!words.length) return musicHomeView();
  const hit = (key) => words.every((w) => key.includes(w));
  const songs = music.all.filter((s) => hit(s.key));
  const starts = (t) => muNorm(t).startsWith(words.join(" "));
  songs.sort((a, b) => (starts(b.title) - starts(a.title)) || ((music.plays.counts[b.id] || 0) - (music.plays.counts[a.id] || 0)));
  const artists = [...music.artists.values()].filter((a) => hit(muNorm(a.name))).sort((a, b) => (starts(b.name) - starts(a.name)) || b.ids.length - a.ids.length);
  const albums = [...music.albums.values()].filter((a) => hit(muNorm(`${a.title} ${a.artist}`))).slice(0, 24);
  const lists = music.playlists.filter((p) => hit(muNorm(p.name)));
  const nets = music.stations.filter((x) => hit(muNorm(x.name)));
  if (!songs.length && !artists.length && !albums.length && !lists.length && !nets.length) {
    return el("div", { class: "mu-page" }, musicHead(`“${query.trim()}”`, "Nothing in your library matches."));
  }
  return el("div", { class: "mu-page" }, musicHead(`“${query.trim()}”`, muCount(songs.length, "song")),
    ...(artists.length ? [musicShelf("Artists", artists.slice(0, 12).map(musicArtistCard))] : []),
    ...(albums.length ? [musicShelf("Albums", albums.map(musicAlbumCard))] : []),
    ...(lists.length ? [musicShelf("Playlists", lists.map(musicListCard))] : []),
    ...(nets.length ? [musicShelf("Stations", nets.map(musicNetCard))] : []),
    ...(songs.length ? [el("h2", { class: "mu-section" }, "Songs"), musicTable({ ids: songs.slice(0, 200).map((s) => s.id), from: `“${query.trim()}”` })] : []));
}

// ---------------------------------------------------------------- radio

// Songs for a station (seed: {kind: song | artist | album | genre | playlist
// | favorites | you | all, key}): the ones most like it, picked at random by how alike
// (and no artist over and over), never one of `skip`.
function musicRadioPick(seed, n, skip) {
  const pool = music.all.filter((s) => !skip.has(s.id));
  if (!pool.length) return [];
  if (seed.kind === "all") return muShuffled(pool).slice(0, n).map((s) => s.id);
  const counts = music.plays.counts;
  const seeds = seed.kind === "song" ? [seed.key]
    : seed.kind === "artist" ? music.artists.get(seed.key)?.ids || []
      : seed.kind === "album" ? music.albums.get(seed.key)?.ids || []
        : seed.kind === "genre" ? music.all.filter((s) => s.genre === seed.key).map((s) => s.id)
          : seed.kind === "playlist" ? music.playlists.find((p) => p.id === seed.key)?.items || []
            : seed.kind === "favorites" ? [...music.favorites.keys()]
              : [...Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 40).map(([id]) => id), ...music.plays.recent.slice(0, 30)];
  const artistW = new Map();
  const genreW = new Map();
  const listW = new Map();
  const years = [];
  for (const id of seeds) {
    const s = muSong(id);
    if (!s) continue;
    for (const a of s.artists) artistW.set(muNorm(a), (artistW.get(muNorm(a)) || 0) + 1);
    if (s.genre) genreW.set(s.genre, (genreW.get(s.genre) || 0) + 1);
    if (s.year) years.push(s.year);
    for (const p of music.inLists.get(id) || []) listW.set(p, (listW.get(p) || 0) + 1);
  }
  const year = years.length ? years.sort((a, b) => a - b)[Math.floor(years.length / 2)] : null;
  const most = (m) => Math.max(1, ...m.values());
  const [aMax, gMax, lMax] = [most(artistW), most(genreW), most(listW)];
  const scored = [];
  for (const s of pool) {
    let score = 0;
    for (const p of music.inLists.get(s.id) || []) score += 3 * (listW.get(p) || 0) / lMax;
    for (const a of s.artists) score += 4 * (artistW.get(muNorm(a)) || 0) / aMax;
    if (s.genre && genreW.has(s.genre)) score += 2 * genreW.get(s.genre) / gMax;
    if (year && s.year && Math.abs(s.year - year) <= 4) score += 0.7;
    if (score > 0) scored.push([s.id, score + 0.3 * Math.log1p(counts[s.id] || 0)]);
  }
  scored.sort((a, b) => b[1] - a[1]);
  const top = scored.slice(0, 400);
  const out = [];
  const perArtist = new Map();
  if (seed.kind === "song" && !skip.has(seed.key) && muSong(seed.key)) out.push(seed.key);
  while (out.length < n && top.length) {
    const total = top.reduce((t, [, w]) => t + w * w, 0);
    let r = Math.random() * total;
    let k = 0;
    while (k < top.length - 1 && (r -= top[k][1] ** 2) > 0) k++;
    const [id] = top.splice(k, 1)[0];
    if (out.includes(id)) continue;
    const lead = muNorm(muSong(id).artists[0] || "");
    if ((perArtist.get(lead) || 0) >= 2 && top.length > n) continue;
    perArtist.set(lead, (perArtist.get(lead) || 0) + 1);
    out.push(id);
  }
  // Not enough alike: the rest at random.
  if (out.length < n) out.push(...muShuffled(pool.filter((s) => !out.includes(s.id))).slice(0, n - out.length).map((s) => s.id));
  return out;
}

function musicRadio(seed) {
  const picks = musicRadioPick(seed, 25, new Set());
  if (!picks.length) return toast("Nothing to play.");
  musicPlayList(picks, 0, { from: seed.kind === "all" ? "Your library, shuffled" : `${seed.label} radio`, shuffle: false, radio: seed });
}

// A station keeps going: more, before it runs out.
function musicRadioMore() {
  if (!music.radio || music.queue.length - music.at > 5) return;
  const recent = new Set(music.queue.slice(-200));
  music.queue.push(...musicRadioPick(music.radio, 20, recent));
  musicRenderPanel();
}

// ---------------------------------------------------------------- playing

function musicPlayList(ids, start = 0, { from = "", shuffle = null, radio = null } = {}) {
  ids = ids.filter((id) => muSong(id));
  if (!ids.length) return toast("Nothing to play.");
  const on = shuffle ?? music.shuffle;
  music.radio = radio;
  music.from = from;
  if (on && !radio) {
    const first = start >= 0 ? ids[start] : null;
    const rest = muShuffled(ids.filter((_, i) => i !== start));
    music.original = [...ids];
    music.queue = first ? [first, ...rest] : rest;
    music.at = 0;
    music.shuffle = true;
  } else {
    music.queue = [...ids];
    music.at = Math.max(0, start);
    music.original = null;
    if (shuffle === false || radio) music.shuffle = false;
  }
  music.addedUntil = music.at;
  if (!radio) musicNoteList(ids, from); // a whole album or playlist: Recently Played, everywhere
  musicStart(true);
}

function musicStart(play = true, at = 0) {
  const id = muCurrent();
  const audio = music.audio;
  musicHlsStop();
  if (!id || !muSong(id)) { audio.pause(); musicNowPlaying(); return; }
  // Where the last song was to start is not where this one does (a song
  // opened from My Computer used to jump to that place, often its end).
  if (music.seekTo) audio.removeEventListener("loadedmetadata", music.seekTo);
  music.seekTo = null;
  const url = muUrl(id);
  // Already on (playSong starts it before anything else): left playing.
  if (!(play && at <= 0 && audio.src === new URL(url, location.href).href)) audio.src = url;
  if (at > 0) {
    music.seekTo = () => { music.seekTo = null; audio.currentTime = Math.min(at, (audio.duration || at) - 1); };
    audio.addEventListener("loadedmetadata", music.seekTo, { once: true });
  }
  music.counted = false;
  music.retries = 0;
  if (play) {
    audio.play().catch(() => {}); // the browser may want a click first
    // A station: first in Recently Played, everywhere (however it was
    // started: its card, next and previous, the car). Songs: now playing
    // (to Navidrome, if it's set up).
    if (muIsStation(id)) musicSendList({ kind: "station", key: muSong(id).station });
    else api("/api/music/playing", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id }) }).catch(() => {});
  }
  musicStationWatch();
  musicNowPlaying();
  musicRadioMore();
  musicSaveSoon();
}

function musicToggle() {
  const audio = music.audio;
  if (!muCurrent()) {
    if (music.loaded && music.all.length) musicRadio({ kind: "all", label: "Your library" });
    return;
  }
  // A station paused a while: what's on now, not where it stopped.
  if (audio.paused && muIsStation(muCurrent()) && Date.now() - (music.pausedAt || 0) > 10000) return musicStart(true);
  if (audio.paused) audio.play().catch(() => {}); else audio.pause();
}

function musicNext(auto = false) {
  if (music.at < music.queue.length - 1) {
    music.at++;
    if (music.addedUntil < music.at) music.addedUntil = music.at;
    return musicStart(true);
  }
  if (music.repeat === "all" && music.queue.length) { music.at = 0; music.addedUntil = 0; return musicStart(true); }
  if (music.radio) { musicRadioMore(); if (music.at < music.queue.length - 1) return musicNext(auto); }
  if (auto) { music.audio.pause(); music.audio.currentTime = 0; musicBarUpdate(); }
}

function musicPrev() {
  const audio = music.audio;
  if (audio.currentTime > 3 || music.at <= 0) { audio.currentTime = 0; return; }
  music.at--;
  musicStart(true);
}

function musicPlayNext(ids) {
  ids = ids.filter((id) => muSong(id));
  if (!ids.length) return;
  if (!muCurrent()) return musicPlayList(ids, 0, { from: "Your queue", shuffle: false });
  music.queue.splice(music.at + 1, 0, ...ids);
  music.addedUntil = Math.max(music.addedUntil, music.at) + ids.length;
  if (music.original) music.original.push(...ids);
  toast(ids.length === 1 ? `${muSong(ids[0]).title} plays next.` : `${ids.length} songs play next.`);
  musicRenderPanel();
  musicSaveSoon();
}

function musicAddToQueue(ids) {
  ids = ids.filter((id) => muSong(id));
  if (!ids.length) return;
  if (!muCurrent()) return musicPlayList(ids, 0, { from: "Your queue", shuffle: false });
  const at = Math.max(music.addedUntil, music.at) + 1;
  music.queue.splice(at, 0, ...ids);
  music.addedUntil = at + ids.length - 1;
  if (music.original) music.original.push(...ids);
  toast(ids.length === 1 ? `${muSong(ids[0]).title} is in the queue.` : `${ids.length} songs are in the queue.`);
  musicRenderPanel();
  musicSaveSoon();
}

function musicSetShuffle(on) {
  if (on === music.shuffle) return;
  music.shuffle = on;
  const current = muCurrent();
  if (on && current) {
    music.original = [...music.queue];
    music.queue = [...music.queue.slice(0, music.at + 1), ...muShuffled(music.queue.slice(music.at + 1))];
  } else if (!on && music.original && current) {
    const i = music.original.indexOf(current);
    music.queue = music.original;
    music.at = i >= 0 ? i : 0;
    music.original = null;
  }
  music.addedUntil = music.at;
  musicBarUpdate();
  musicRenderPanel();
  musicSaveSoon();
}

function musicCycleRepeat() {
  music.repeat = { off: "all", all: "one", one: "off" }[music.repeat];
  musicMediaNext();
  musicBarUpdate();
  musicSaveSoon();
}

// A song started: the bar, the rows, the queue, the lyrics, the keyboard's media keys.
function musicNowPlaying() {
  const id = muCurrent();
  const s = id ? muSong(id) : null;
  musicBarUpdate();
  musicMarkPlaying();
  musicRenderPanel();
  musicMediaNext();
  if (music.panel === "lyrics" || music.mini) musicLyricsLoad(id);
  if ("mediaSession" in navigator && s) {
    navigator.mediaSession.metadata = new MediaMetadata({
      title: s.station && s.now ? s.now : s.title, artist: s.station ? (s.now ? s.title : "Live radio") : muArtists(s), album: s.album || "",
      artwork: s.cover ? [{ src: new URL(muCover(id), location.href).href, sizes: "640x640", type: "image/jpeg" }]
        : s.logo ? [{ src: new URL(s.logo, location.href).href }] : [],
    });
  }
}

function musicMarkPlaying(root = $("mu-main")) {
  if (!root) return;
  const id = muCurrent();
  root.querySelectorAll(".mu-row.playing").forEach((n) => n.classList.remove("playing"));
  if (id) root.querySelectorAll(`.mu-row[data-id="${CSS.escape(id)}"]`).forEach((n) => n.classList.add("playing"));
}

// ---------------------------------------------------------------- the bar

function musicBar() {
  const seek = el("input", { type: "range", class: "mu-seek", id: "mu-seek", min: "0", max: "1000", value: "0", step: "1", "aria-label": "Where in the song" });
  seek.addEventListener("input", () => {
    music.seeking = true;
    const d = music.audio.duration;
    $("mu-now-time").textContent = muTime((seek.value / 1000) * d);
  });
  seek.addEventListener("change", () => {
    const d = music.audio.duration;
    if (Number.isFinite(d)) music.audio.currentTime = (seek.value / 1000) * d;
    music.seeking = false;
  });
  const volume = el("input", { type: "range", class: "mu-volume", id: "mu-volume", min: "0", max: "1", step: "0.01", value: String(music.audio.volume), "aria-label": "Volume" });
  volume.addEventListener("input", () => { music.audio.volume = Number(volume.value); music.audio.muted = false; musicSaveSoon(); });
  const artist = el("button", { type: "button", class: "mu-bar-artist mu-link", id: "mu-bar-artist" });
  artist.addEventListener("click", () => {
    const s = muSong(muCurrent());
    if (s?.artists[0] && music.artists.has(muNorm(s.artists[0]))) musicGo("artist", muNorm(s.artists[0]));
  });
  const title = el("button", { type: "button", class: "mu-bar-title mu-link", id: "mu-bar-title" });
  title.addEventListener("click", () => {
    const key = musicAlbumKey(muSong(muCurrent()));
    if (key && music.albums.has(key)) musicGo("album", key);
  });
  const art = el("span", { class: "mu-bar-art", id: "mu-bar-art" });
  art.addEventListener("click", () => musicSetPanel(music.panel === "lyrics" ? null : "lyrics"));
  const fav = musicIconButton("Add to Favorites", "heart", () => musicToggleFavorite(muCurrent()), "mu-bar-fav");
  return el("footer", { class: "mu-bar" },
    el("div", { class: "mu-bar-now" }, art, el("div", { class: "mu-bar-text" }, title, artist), fav),
    el("div", { class: "mu-bar-controls" },
      musicIconButton("Shuffle", "shuffle", () => musicSetShuffle(!music.shuffle), "mu-shuffle"),
      musicIconButton("Previous", "prev", musicPrev, "mu-fill"),
      musicIconButton("Play", "play", musicToggle, "mu-play mu-fill"),
      musicIconButton("Next", "next", () => musicNext(), "mu-fill"),
      musicIconButton("Repeat", "repeat", musicCycleRepeat, "mu-repeat")),
    el("div", { class: "mu-bar-seek" }, el("span", { class: "mu-bar-time", id: "mu-now-time" }, "0:00"), seek, el("span", { class: "mu-bar-time", id: "mu-total-time" }, "–:––")),
    el("div", { class: "mu-bar-tools" },
      musicIconButton("Mute", "volume", () => { music.audio.muted = !music.audio.muted; musicBarUpdate(); }, "mu-mute"), volume,
      musicIconButton("Lyrics", "lyrics", () => musicSetPanel(music.panel === "lyrics" ? null : "lyrics"), "mu-lyrics-button"),
      musicIconButton("Up next", "queue", () => musicSetPanel(music.panel === "queue" ? null : "queue"), "mu-queue-button"),
      musicIconButton("Mini player", "mini", () => musicMini(true), "mu-mini-button")));
}

function musicBarUpdate() {
  if (!music.built) return;
  const id = muCurrent();
  const s = id ? muSong(id) : null;
  const audio = music.audio;
  $("mu-bar-title").textContent = s?.title || "Not playing";
  $("music").querySelector(".mu-bar").classList.toggle("live", Boolean(s?.station));
  $("mu-seek").disabled = Boolean(s?.station);
  $("mu-bar-artist").textContent = s ? muArtists(s) : "";
  $("mu-bar-art").replaceChildren(musicArt(id));
  const fav = $("music").querySelector(".mu-bar-fav");
  fav.hidden = !id || !music.songs.has(id);
  musicFavState(fav, Boolean(id) && music.favorites.has(id));
  const play = $("music").querySelector(".mu-play");
  play.replaceChildren(svg(audio.paused ? MU_ICONS.play : MU_ICONS.pause));
  play.classList.toggle("mu-fill", audio.paused);
  play.setAttribute("aria-label", audio.paused ? "Play" : "Pause");
  play.title = audio.paused ? "Play (Space)" : "Pause (Space)";
  $("music").querySelector(".mu-shuffle").classList.toggle("on", music.shuffle);
  const rep = $("music").querySelector(".mu-repeat");
  rep.classList.toggle("on", music.repeat !== "off");
  rep.classList.toggle("one", music.repeat === "one");
  rep.title = { off: "Repeat", all: "Repeat: all", one: "Repeat: this song" }[music.repeat];
  const mute = $("music").querySelector(".mu-mute");
  mute.replaceChildren(svg(audio.muted || audio.volume === 0 ? MU_ICONS.muted : MU_ICONS.volume));
  $("mu-volume").value = String(audio.muted ? 0 : audio.volume);
  $("mu-volume").style.setProperty("--done", `${(audio.muted ? 0 : audio.volume) * 100}%`);
  $("music").querySelector(".mu-lyrics-button").classList.toggle("on", music.panel === "lyrics");
  $("music").querySelector(".mu-queue-button").classList.toggle("on", music.panel === "queue");
  musicBarTime();
  musicMiniUpdate();
  if ("mediaSession" in navigator) navigator.mediaSession.playbackState = s ? (audio.paused ? "paused" : "playing") : "none";
}

function musicBarTime() {
  if (!music.built) return;
  const audio = music.audio;
  const d = Number.isFinite(audio.duration) ? audio.duration : muSong(muCurrent())?.duration;
  if (!music.seeking) {
    $("mu-now-time").textContent = muTime(audio.currentTime || 0);
    $("mu-seek").value = d ? String(Math.round(((audio.currentTime || 0) / d) * 1000)) : "0";
  }
  $("mu-total-time").textContent = muIsStation(muCurrent()) ? "Live" : muTime(d);
  $("mu-seek").style.setProperty("--done", `${d ? Math.min(100, ((audio.currentTime || 0) / d) * 100) : 0}%`);
  musicMiniTime();
}

// ------------------------------------------------------- the mini player

// Like Apple Music's MiniPlayer: only the cover, the line being sung, where
// in the song (to drag), the buttons and the volume, in the window as it is.
const MU_MINI_KEY = "adleros.musicMiniBefore";

function musicMiniView() {
  const seek = el("input", { type: "range", class: "mu-seek mu-mini-seek", id: "mu-mini-seek", min: "0", max: "1000", value: "0", step: "1", "aria-label": "Where in the song" });
  seek.addEventListener("input", () => {
    music.seeking = true;
    $("mu-mini-at").textContent = muTime((seek.value / 1000) * music.audio.duration);
    seek.style.setProperty("--done", `${seek.value / 10}%`);
  });
  seek.addEventListener("change", () => {
    const d = music.audio.duration;
    if (Number.isFinite(d)) music.audio.currentTime = (seek.value / 1000) * d;
    music.seeking = false;
  });
  const back = musicIconButton("Back to Music", "expand", () => musicMini(false), "mu-mini-back");
  const nextLine = el("div", { class: "mu-mini-line next", title: "Go to this line" });
  const art = el("button", { type: "button", class: "mu-mini-art", id: "mu-mini-art", "aria-label": "Back to Music" });
  art.addEventListener("click", () => musicMini(false));
  const volume = el("input", { type: "range", class: "mu-volume mu-mini-volume", id: "mu-mini-volume", min: "0", max: "1", step: "0.01", value: String(music.audio.volume), "aria-label": "Volume" });
  volume.addEventListener("input", () => { music.audio.volume = Number(volume.value); music.audio.muted = false; musicSaveSoon(); });
  const view = el("div", { class: "mu-mini", id: "mu-mini", hidden: "" },
    el("div", { class: "mu-mini-bg", id: "mu-mini-bg", "aria-hidden": "true" }),
    back,
    el("div", { class: "mu-mini-body" },
      art,
      // The heart on the right, an empty space as wide on the left, so the song stays centred.
      el("div", { class: "mu-mini-info" },
        el("span", { "aria-hidden": "true" }),
        el("div", { class: "mu-mini-text" }, el("div", { class: "mu-mini-title", id: "mu-mini-title" }), el("div", { class: "mu-mini-artist", id: "mu-mini-artist" })),
        musicIconButton("Add to Favorites", "heart", () => musicToggleFavorite(muCurrent()), "mu-bar-fav mu-mini-fav")),
      el("div", { class: "mu-mini-lyric", id: "mu-mini-lyric", "aria-live": "off" }, el("div", { class: "mu-mini-line now" }), nextLine),
      el("div", { class: "mu-mini-seekrow" }, seek, el("div", { class: "mu-mini-times" }, el("span", { id: "mu-mini-at" }, "0:00"), el("span", { id: "mu-mini-left" }, "–:––"))),
      // The buttons and the volume: one row in a wide enough desktop window
      // (shuffle and repeat, the modes, left; volume right), else the modes
      // either side of the buttons and the volume under them (css/music.css, by
      // the deck's width). Podcasts' is the same, with speed and sleep.
      el("div", { class: "mu-mini-deck" }, el("div", { class: "mu-mini-ctls" },
        el("span", { class: "mu-mini-modes" },
          musicIconButton("Shuffle", "shuffle", () => musicSetShuffle(!music.shuffle), "mu-mini-shuffle"),
          musicIconButton("Repeat", "repeat", musicCycleRepeat, "mu-mini-repeat")),
        musicIconButton("Previous", "prev", musicPrev, "mu-fill mu-mini-prev"),
        musicIconButton("Play", "play", musicToggle, "mu-fill mu-mini-play"),
        musicIconButton("Next", "next", () => musicNext(), "mu-fill mu-mini-next"),
        // An iPhone's volume is its buttons' alone (a page can't set it): no slider there.
        muVolumeSettable() ? el("div", { class: "mu-mini-volrow" },
          musicIconButton("Mute", "volume", () => { music.audio.muted = !music.audio.muted; musicBarUpdate(); }, "mu-mini-mute"), volume) : ""))));
  view.addEventListener("keydown", (e) => { if (e.key === "Escape") { e.stopPropagation(); musicMini(false); } });
  miniLook(view, "adleros.musicMiniGlass");
  // The next line, tapped (or clicked): there, as a line of the full lyrics is.
  nextLine.addEventListener("click", () => {
    const l = music.lyrics;
    const line = l?.synced && l.id === muCurrent() ? l.lines[Number($("mu-mini-lyric").dataset.i) + 1] : null;
    if (!line) return;
    music.audio.currentTime = Math.max(0, line.t);
    musicMiniUpdate();
  });
  return view;
}

function muVolumeSettable() {
  const a = new Audio();
  a.volume = 0.5;
  return a.volume === 0.5;
}

// The window keeps its size: the mini player fills it, whatever it is.
function musicMini(on) {
  if (!music.built || Boolean(music.mini) === on) return;
  music.mini = on;
  miniSwitch("music", $("mu-mini"), on, music, MU_MINI_KEY);
  if (on) { musicLyricsLoad(muCurrent()); musicMiniUpdate(); $("mu-mini").querySelector(".mu-mini-play").focus({ preventScroll: true }); }
  else setTimeout(() => music.vdraw?.(true), 50);
}

// Shared with Podcasts' mini player. In: the cover rises and grows, the rest
// after it; out: the other way, the library coming back behind it. The
// window keeps its size (it once shrank to a column: `key` still holds the
// size from then, given back once).
function miniSwitch(id, view, on, holder, key) {
  const section = $(id);
  clearTimeout(holder.miniTimer);
  section.classList.toggle("is-mini", on);
  section.classList.toggle("mini-back", !on);
  view.classList.remove("opening", "closing");
  void view.offsetWidth;
  view.classList.add(on ? "opening" : "closing");
  if (on) view.hidden = false;
  holder.miniTimer = setTimeout(() => {
    view.classList.remove("opening", "closing");
    section.classList.remove("mini-back");
    if (!holder.mini) view.hidden = true;
  }, on ? 600 : 380);
  // (A phone on its side: the whole screen, a cinema, css/last.css.)
  if (!on) miniRestore(id, key);
}

// The window's size from before, when the mini player shrank it (kept, so a
// reload got it back).
function miniRestore(id, key, apply = true) {
  const before = winLoad(key, null);
  if (!before) return;
  winSave(key, null);
  if (!wm.geometry[id] && apply) return;
  wm.geometry[id] = before;
  if (apply) winApply(id);
  winRemember();
}

// Shared with Podcasts': the mini player's look, in desktop mode. Behind it
// the cover's colours (the lava lamp), or, with this button, the window's
// own glass like every other window, the cover alone keeping its colours
// (css/music.css .mu-mini.glass). Kept per app, on this device. The button goes
// after the modes (shuffle and repeat; speed and sleep) when the buttons
// are one row, else in the top corner, across from the way back.
const MINI_GLASS_ICON = ["M9 16a7 7 0 1 0 0-14 7 7 0 0 0 0 14z", "M15 22a7 7 0 1 0 0-14 7 7 0 0 0 0 14z"];
function miniLook(view, key) {
  const label = "Glass background";
  const b = el("button", { type: "button", class: "mu-icon mu-mini-look", title: label, "aria-label": label }, svg(MINI_GLASS_ICON));
  const set = (on) => {
    view.classList.toggle("glass", on);
    b.classList.toggle("on", on);
    b.setAttribute("aria-pressed", String(on));
  };
  set(winLoad(key, false) === true);
  b.addEventListener("click", () => {
    const on = !view.classList.contains("glass");
    winSave(key, on);
    set(on);
  });
  // One row is css/music.css's call (the deck's width): asked, not worked out again.
  const modes = view.querySelector(".mu-mini-modes");
  const ctls = view.querySelector(".mu-mini-ctls");
  const place = () => {
    const row = getComputedStyle(ctls).display === "grid";
    const where = row ? modes : view;
    if (b.parentNode === where) return;
    const had = document.activeElement === b;
    where.append(b);
    b.classList.toggle("corner", !row);
    if (had) b.focus({ preventScroll: true });
  };
  place();
  new ResizeObserver(place).observe(view.querySelector(".mu-mini-deck"));
}

function musicMiniUpdate() {
  if (!music.mini || !$("mu-mini")) return;
  const id = muCurrent();
  const s = id ? muSong(id) : null;
  const key = id || "none";
  if ($("mu-mini-art").dataset.key !== key) {
    $("mu-mini-art").dataset.key = key;
    $("mu-mini-art").replaceChildren(musicArt(id));
    const cover = s?.cover ? muCover(id) : s?.logo || "";
    fadeBackground($("mu-mini-bg"), cover || "");
  }
  $("mu-mini-title").textContent = s ? (s.station && s.now ? s.now : s.title) : "Not playing";
  $("mu-mini-artist").textContent = s ? (s.station ? s.title : muArtists(s)) : "";
  const play = $("mu-mini").querySelector(".mu-mini-play");
  play.replaceChildren(svg(music.audio.paused ? MU_ICONS.play : MU_ICONS.pause));
  play.setAttribute("aria-label", music.audio.paused ? "Play" : "Pause");
  $("mu-mini-seek").disabled = Boolean(s?.station);
  const view = $("mu-mini");
  const fav = view.querySelector(".mu-mini-fav");
  fav.style.visibility = id && music.songs.has(id) ? "" : "hidden";
  musicFavState(fav, Boolean(id) && music.favorites.has(id));
  view.querySelector(".mu-mini-shuffle").classList.toggle("on", music.shuffle);
  const rep = view.querySelector(".mu-mini-repeat");
  rep.classList.toggle("on", music.repeat !== "off");
  rep.classList.toggle("one", music.repeat === "one");
  rep.title = { off: "Repeat", all: "Repeat: all", one: "Repeat: this song" }[music.repeat];
  const mute = view.querySelector(".mu-mini-mute");
  if (mute) {
    const v = music.audio.muted ? 0 : music.audio.volume;
    mute.replaceChildren(svg(v === 0 ? MU_ICONS.muted : MU_ICONS.volume));
    $("mu-mini-volume").value = String(v);
    $("mu-mini-volume").style.setProperty("--done", `${v * 100}%`);
  }
  musicMiniTime();
}

function musicMiniTime() {
  if (!music.mini || !$("mu-mini")) return;
  const audio = music.audio;
  const id = muCurrent();
  const d = Number.isFinite(audio.duration) ? audio.duration : muSong(id)?.duration;
  const at = audio.currentTime || 0;
  if (!music.seeking) {
    $("mu-mini-at").textContent = muTime(at);
    $("mu-mini-seek").value = d ? String(Math.round((at / d) * 1000)) : "0";
    $("mu-mini-seek").style.setProperty("--done", `${d ? Math.min(100, (at / d) * 100) : 0}%`);
  }
  $("mu-mini-left").textContent = muIsStation(id) ? "Live" : d ? `-${muTime(Math.max(0, d - at))}` : "–:––";
  // The line being sung and the one after it (synced lyrics only).
  const l = music.lyrics;
  const box = $("mu-mini-lyric");
  const synced = Boolean(l?.synced && l.id === id && l.lines.length);
  box.hidden = !synced;
  if (!synced) return;
  const t = at + 0.2;
  let i = -1;
  for (let k = 0; k < l.lines.length && l.lines[k].t <= t; k++) i = k;
  if (box.dataset.i === String(i)) return;
  box.dataset.i = String(i);
  const [now, next] = box.children;
  now.textContent = i >= 0 ? l.lines[i].text || "♪" : "♪";
  next.textContent = l.lines[i + 1]?.text || "";
  // Too long for one line: it takes the second line too, in the next one's place.
  box.classList.remove("long");
  box.classList.toggle("long", now.offsetHeight > parseFloat(getComputedStyle(now).lineHeight) * 1.5);
  box.classList.remove("step");
  void box.offsetWidth;
  box.classList.add("step");
}

// --------------------------------------------------------- queue, lyrics

function musicSetPanel(panel) {
  music.panel = panel;
  $("mu-shell").classList.toggle("with-panel", Boolean(panel));
  musicRenderPanel();
  if (panel === "lyrics") musicLyricsLoad(muCurrent());
  musicBarUpdate();
  musicSaveSoon();
  setTimeout(() => music.vdraw?.(true), 50);
}

function musicRenderPanel() {
  musicMediaNext();
  const box = $("mu-panel");
  if (!box || !music.panel) return box?.replaceChildren();
  const close = musicIconButton("Close", "close", () => musicSetPanel(null), "mu-panel-close");
  const tab = (name, label) => {
    const b = el("button", { type: "button", class: `mu-tab${music.panel === name ? " on" : ""}` }, label);
    b.addEventListener("click", () => musicSetPanel(name));
    return b;
  };
  const head = el("div", { class: "mu-panel-head" }, tab("queue", "Up next"), tab("lyrics", "Lyrics"), close);
  box.replaceChildren(head, music.panel === "queue" ? musicQueueBody() : musicLyricsBody());
  if (music.panel === "lyrics") musicLyricsFollow(true);
}

function musicQueueBody() {
  const body = el("div", { class: "mu-panel-body mu-queue" });
  const current = muCurrent();
  if (!current) return el("div", { class: "mu-panel-body" }, el("p", { class: "mu-empty-line" }, "Nothing playing. Pick a song, or Shuffle all on Home."));
  const row = (i, label) => {
    const id = music.queue[i];
    const s = muSong(id);
    const r = el("div", { class: `mu-qrow${i === music.at ? " now" : ""}`, draggable: i > music.at ? "true" : "false", "data-i": String(i) },
      musicArt(id), el("div", { class: "mu-qtext" }, el("span", { class: "mu-title" }, s?.title || id), el("span", { class: "mu-sub" }, muArtists(s))),
      ...(i > music.at ? [musicIconButton("Remove", "close", (e) => { e.stopPropagation(); musicQueueRemove(i); }, "mu-qremove")] : []));
    r.addEventListener("click", () => { if (i !== music.at) { music.at = i; if (music.addedUntil < i) music.addedUntil = i; musicStart(true); } });
    if (label) r.setAttribute("aria-label", label);
    return r;
  };
  const added = music.addedUntil > music.at ? music.queue.slice(music.at + 1, music.addedUntil + 1).map((_, k) => music.at + 1 + k) : [];
  const rest = [];
  for (let i = Math.max(music.addedUntil, music.at) + 1; i < music.queue.length && rest.length < 150; i++) rest.push(i);
  const clear = el("button", { type: "button", class: "mu-link" }, "Clear");
  clear.addEventListener("click", () => { music.queue = music.queue.slice(0, music.at + 1); music.addedUntil = music.at; music.radio = null; musicRenderPanel(); musicSaveSoon(); });
  body.append(el("h3", { class: "mu-panel-title" }, "Now playing"), row(music.at),
    ...(added.length ? [el("h3", { class: "mu-panel-title" }, "Added by you"), ...added.map((i) => row(i))] : []),
    ...(rest.length ? [el("div", { class: "mu-panel-title" }, el("h3", {}, music.from ? `From ${music.from}` : "Up next"), clear), ...rest.map((i) => row(i))] : []),
    ...(music.queue.length - 1 - Math.max(music.addedUntil, music.at) > rest.length
      ? [el("p", { class: "mu-empty-line" }, `and ${(music.queue.length - 1 - Math.max(music.addedUntil, music.at) - rest.length).toLocaleString()} more`)] : []),
    ...(music.radio ? [el("p", { class: "mu-empty-line" }, "A station: it keeps going.")] : []));
  // Dragged into a new place in what's to come.
  let from = null;
  body.addEventListener("dragstart", (e) => { const r = e.target.closest(".mu-qrow"); if (r) { from = Number(r.dataset.i); e.dataTransfer.effectAllowed = "move"; e.dataTransfer.setData("text/plain", ""); } });
  body.addEventListener("dragover", (e) => { const r = e.target.closest(".mu-qrow"); if (from !== null && r && Number(r.dataset.i) > music.at) e.preventDefault(); });
  body.addEventListener("drop", (e) => {
    const r = e.target.closest(".mu-qrow");
    if (from === null || !r) return;
    e.preventDefault();
    let to = Number(r.dataset.i);
    const [id] = music.queue.splice(from, 1);
    if (from <= music.addedUntil) music.addedUntil--;
    if (to > from) to--;
    music.queue.splice(Math.max(music.at + 1, to), 0, id);
    if (to <= music.addedUntil) music.addedUntil++;
    from = null;
    musicRenderPanel();
    musicSaveSoon();
  });
  return body;
}

function musicQueueRemove(i) {
  music.queue.splice(i, 1);
  if (i <= music.addedUntil) music.addedUntil--;
  musicRenderPanel();
  musicSaveSoon();
}

// An LRC's lines: [{t: seconds, text}], times or not.
function musicParseLyrics(text) {
  let offset = 0;
  const timed = [];
  const plain = [];
  for (const raw of String(text || "").split(/\r?\n/)) {
    const off = raw.match(/^\s*\[offset:\s*([+-]?\d+)\s*\]/i);
    if (off) { offset = Number(off[1]) / 1000; continue; }
    if (/^\s*\[(ar|ti|al|by|re|ve|length|au):/i.test(raw)) continue;
    const stamps = [...raw.matchAll(/\[(\d+):(\d+(?:[.:]\d+)?)\]/g)];
    const words = raw.replace(/\[[^\]]*\]/g, "").trim();
    if (stamps.length) for (const m of stamps) timed.push({ t: Number(m[1]) * 60 + Number(m[2].replace(":", ".")), text: words });
    else plain.push(words);
  }
  if (timed.length) return { synced: true, lines: timed.map((l) => ({ ...l, t: l.t - offset })).sort((a, b) => a.t - b.t) };
  while (plain.length && !plain[0]) plain.shift();
  return { synced: false, lines: plain.map((t) => ({ t: null, text: t })) };
}

async function musicLyricsLoad(id) {
  if (!id || music.lyrics?.id === id) return musicRenderPanel();
  music.lyrics = { id, loading: true };
  musicRenderPanel();
  const s = muSong(id);
  const { status, body } = s?.lyrics ? await api(`/api/music/lyrics?id=${encodeURIComponent(id)}`).catch(() => ({ status: 0 })) : { status: 200, body: { text: null } };
  if (music.lyrics?.id !== id) return;
  music.lyrics = status === 200 && body?.text ? { id, ...musicParseLyrics(body.text) } : { id, lines: [] };
  musicRenderPanel();
  musicMiniTime();
}

function musicLyricsBody() {
  const l = music.lyrics;
  const id = muCurrent();
  const body = el("div", { class: "mu-panel-body mu-lyrics", id: "mu-lyrics" });
  if (!id) return el("div", { class: "mu-panel-body" }, el("p", { class: "mu-empty-line" }, "Nothing playing."));
  if (!l || l.id !== id || l.loading) return el("div", { class: "mu-panel-body" }, el("p", { class: "mu-empty-line" }, "…"));
  if (!l.lines.length) {
    if (muIsStation(id)) return el("div", { class: "mu-panel-body" }, el("p", { class: "mu-empty-line" }, `${muSong(id).title}, live: no lyrics. ${muSong(id).now ? `On now: ${muSong(id).now}.` : ""}`));
    return el("div", { class: "mu-panel-body" }, el("p", { class: "mu-empty-line" }, "No lyrics for this song. An .lrc file with its name, beside it, gives it some (spotdl makes them)."));
  }
  body.classList.toggle("synced", l.synced);
  l.lines.forEach((line, i) => {
    const p = el("p", { class: "mu-line", "data-i": String(i) }, line.text || "♪");
    if (l.synced) p.addEventListener("click", () => { music.audio.currentTime = Math.max(0, line.t); music.lyricsScrolled = 0; });
    body.append(p);
  });
  body.addEventListener("wheel", () => { music.lyricsScrolled = Date.now(); }, { passive: true });
  body.addEventListener("touchmove", () => { music.lyricsScrolled = Date.now(); }, { passive: true });
  return body;
}

// The line being sung: lit, and in the middle (unless you've just scrolled).
function musicLyricsFollow(jump = false) {
  const l = music.lyrics;
  const box = $("mu-lyrics");
  if (!box || !l?.synced || l.id !== muCurrent()) return;
  const t = music.audio.currentTime + 0.2;
  let i = -1;
  for (let k = 0; k < l.lines.length && l.lines[k].t <= t; k++) i = k;
  if (i === l.at && !jump) return;
  l.at = i;
  box.querySelectorAll(".mu-line.now, .mu-line.past").forEach((n) => n.classList.remove("now", "past"));
  box.querySelectorAll(".mu-line").forEach((n, k) => { if (k < i) n.classList.add("past"); });
  const line = box.querySelector(`.mu-line[data-i="${i}"]`);
  line?.classList.add("now");
  // In the middle of the lyrics' space (measured on screen: the line's
  // offsetTop counts from the window, not from the lyrics).
  if (line && Date.now() - music.lyricsScrolled > 3000) {
    const at = box.scrollTop + line.getBoundingClientRect().top - box.getBoundingClientRect().top;
    box.scrollTo({ top: at - box.clientHeight / 2 + line.offsetHeight / 2, behavior: jump ? "auto" : "smooth" });
  }
}

// ---------------------------------------------------------- the audio

// Where in the song, for the phone's lock screen: its bar, to drag along.
function musicPosition() {
  const a = music.audio;
  music.posAt = Date.now();
  if (!("mediaSession" in navigator) || !Number.isFinite(a.duration) || a.duration <= 0) return;
  try { navigator.mediaSession.setPositionState({ duration: a.duration, position: Math.min(a.currentTime, a.duration), playbackRate: a.playbackRate || 1 }); } catch { /* not this browser */ }
}

music.audio.addEventListener("play", () => { musicBarUpdate(); musicPosition(); musicMediaNext(); });
music.audio.addEventListener("pause", () => { music.pausedAt = Date.now(); musicBarUpdate(); musicPosition(); musicSave(); });
music.audio.addEventListener("loadedmetadata", () => { musicBarTime(); musicPosition(); });
for (const type of ["seeked", "durationchange", "ratechange"]) music.audio.addEventListener(type, musicPosition);
music.audio.addEventListener("timeupdate", () => {
  musicBarTime();
  if (music.panel === "lyrics") musicLyricsFollow();
  const a = music.audio;
  // A play, once it's been listened to for a while.
  if (!music.counted && !muIsStation(muCurrent()) && a.currentTime >= Math.min(30, (a.duration || 60) / 2)) {
    music.counted = true;
    const id = muCurrent();
    music.errors = 0;
    music.plays.counts[id] = (music.plays.counts[id] || 0) + 1;
    music.plays.recent = [id, ...music.plays.recent.filter((r) => r !== id)].slice(0, 300);
    api("/api/music/played", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id }) }).catch(() => {});
  }
  if (Date.now() - (music.posAt || 0) > 4000) musicPosition();
  if (Date.now() - (music.savedAt || 0) > 5000) musicSave();
});
music.audio.addEventListener("ended", () => {
  // A station that stopped sending (its connection dropped): again, a few times.
  if (muIsStation(muCurrent())) { if (++music.retries <= 3) setTimeout(() => { const n = music.retries; musicStart(true); music.retries = n; }, 1500); return; }
  if (music.repeat === "one") { music.audio.currentTime = 0; music.audio.play().catch(() => {}); return; }
  musicNext(true);
});
music.audio.addEventListener("error", () => {
  const s = muSong(muCurrent());
  if (!music.audio.getAttribute("src")) return;
  if (s?.station) return musicStationError(s);
  toast(`Can't play ${s?.title || "that song"}.`);
  // A few in a row that won't play: stop, rather than run through them all.
  if (++music.errors < 4) setTimeout(() => musicNext(true), 800); else music.errors = 0;
});
music.audio.addEventListener("volumechange", () => { if (music.built) musicBarUpdate(); });

// The phone's lock screen and the keyboard's media keys: previous and next
// song, like a phone's own player (no ±10 s buttons: with them, a phone
// shows those instead), and dragging along the song.
const muAction = (action, run) => { try { navigator.mediaSession.setActionHandler(action, run); } catch { /* not this browser */ } };

// The lock screen's previous: the song before, straight away (the bar's
// button starts this one again first, once it's past 3 seconds; there that's
// what you'd expect, on a lock screen it just looks like nothing happened).
function musicPrevSong() {
  if (music.at > 0) { music.at--; return musicStart(true); }
  if (music.repeat === "all" && music.queue.length > 1) { music.at = music.queue.length - 1; return musicStart(true); }
  music.audio.currentTime = 0;
}

// Told again with each song (and when the queue changes): an iPhone keeps
// only what it was told once something plays, so the buttons said at the
// start were greyed out there. Next only when there's a next one.
function musicMediaNext() {
  if (!("mediaSession" in navigator)) return;
  muAction("play", () => music.audio.play().catch(() => {}));
  muAction("pause", () => music.audio.pause());
  muAction("previoustrack", musicPrevSong);
  muAction("seekto", (d) => { if (Number.isFinite(d.seekTime)) music.audio.currentTime = d.seekTime; });
  const more = music.at < music.queue.length - 1 || (music.repeat === "all" && music.queue.length > 1) || Boolean(music.radio);
  muAction("nexttrack", more ? () => musicNext() : null);
}

// ------------------------------------------------- stations from the internet

// Your stations (Klassik Radio, Deutschlandfunk…), from their playlist files
// or addresses: kept on the server (data/radio-stations.json), played through
// it (a playlist's address followed to its stream; an http:// one plays on an
// https:// page), in the queue like songs (station:<id>), next and previous
// going from one to the next. What's on now comes from the stream itself.
async function musicLoadStations() {
  const { status, body } = await api("/api/music/stations").catch(() => ({ status: 0 }));
  if (status === 200 && body) { musicSetStations(body.stations); musicLogosWatch(body.looking); }
}

function musicSetStations(list) {
  music.stations = list || [];
  for (const x of music.stations) {
    const id = `station:${x.id}`;
    const logo = x.logo ? `/api/music/station/${encodeURIComponent(x.id)}/logo?v=${x.logo}` : null;
    music.extra.set(id, { ...(music.extra.get(id) || {}), id, station: x.id, title: x.name, url: x.url, logo, artists: [], album: "", cover: false, duration: null });
  }
}

// The server looks for stations' logos in the background (a station just
// added, or Music's first look): asked again every few seconds while it
// does, and shown as they turn up.
function musicLogosWatch(looking) {
  clearTimeout(music.logoTimer);
  if (!looking) return;
  music.logoTimer = setTimeout(async () => {
    const { status, body } = await api("/api/music/stations").catch(() => ({ status: 0 }));
    if (status !== 200 || !body) return;
    const had = music.stations.map((x) => x.logo || 0).join();
    musicSetStations(body.stations);
    if (music.stations.map((x) => x.logo || 0).join() !== had) {
      if (["radio", "home"].includes(music.view.kind)) musicRender();
      if (muIsStation(muCurrent())) musicNowPlaying();
    }
    musicLogosWatch(body.looking);
  }, 5000);
}

const muStationIds = () => music.stations.map((x) => `station:${x.id}`);

function musicPlayStation(x) {
  const ids = muStationIds();
  musicPlayList(ids, Math.max(0, ids.indexOf(`station:${x.id}`)), { from: "Your stations", shuffle: false });
}

// A station's picture: its logo, kept by adlerOS; or (until that's loaded,
// if there's none, or if it won't load) its first letters, on a color of its own.
function musicStationArt(name, logo) {
  const words = String(name || "?").split(/\s+/).filter(Boolean);
  const letters = (words.length > 1 ? words[0][0] + words[1][0] : (words[0] || "?").slice(0, 2)).toUpperCase();
  let h = 0;
  for (const c of String(name)) h = (h * 31 + c.charCodeAt(0)) % 360;
  const box = el("span", { class: "mu-art mu-station-art" }, el("span", { class: "mu-station-letters" }, letters), svg(MU_ICONS.radio));
  box.style.setProperty("--hue", String(h));
  if (logo) {
    const img = el("img", { src: logo, alt: "", decoding: "async", draggable: "false" });
    img.addEventListener("load", () => box.classList.add("logo", ...(musicLogoFull(img) ? ["full"] : [])));
    img.addEventListener("error", () => img.remove());
    box.append(img);
  }
  return box;
}

// Whether a logo is a whole square picture (an app icon's kind: its corners
// painted), to fill the box; or a mark on nothing (corners clear or white),
// to sit on white with room round it. Worked out once a logo.
const muLogoFull = new Map();
function musicLogoFull(img) {
  if (muLogoFull.has(img.src)) return muLogoFull.get(img.src);
  let full = false;
  try {
    const c = document.createElement("canvas");
    c.width = c.height = 16;
    const g = c.getContext("2d", { willReadFrequently: true });
    g.drawImage(img, 0, 0, 16, 16);
    const px = g.getImageData(0, 0, 16, 16).data;
    full = [0, 15, 240, 255].every((i) => {
      const [r, gr, b, a] = px.slice(i * 4, i * 4 + 4);
      return a > 240 && Math.min(r, gr, b) < 235;
    });
  } catch { /* can't tell: on white, then */ }
  muLogoFull.set(img.src, full);
  return full;
}

function musicNetCard(x) {
  const playing = muCurrent() === `station:${x.id}`;
  return musicCard({
    art: musicStationArt(x.name, muSong(`station:${x.id}`)?.logo), title: x.name, sub: playing && muSong(`station:${x.id}`)?.now ? muSong(`station:${x.id}`).now : "Live radio",
    open: () => musicPlayStation(x), play: () => musicPlayStation(x), label: `${x.name}: ${x.url}`, menu: () => musicNetMenu(x),
  });
}

function musicNetMenu(x) {
  return [
    { label: "Play", run: () => musicPlayStation(x) },
    { label: "Rename…", run: () => musicStationRename(x) },
    { label: "Copy its address", run: () => copyText(x.url) },
    { label: "Remove", run: () => musicStationRemove(x), destructive: true },
  ];
}

async function musicStationsPost(body) {
  const { status, body: got } = await api("/api/music/stations", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
    .catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); return null; }
  if (status === 200 && got?.stations) {
    musicSetStations(got.stations);
    if (["radio", "home"].includes(music.view.kind)) musicRender();
    musicLogosWatch(got.looking);
  }
  return { status, body: got };
}

function musicStationRename(x) {
  const input = el("input", { class: "field-input", type: "text", value: x.name, maxlength: "80", "aria-label": "Its name" });
  const save = el("button", { type: "button", class: "button-primary wide" }, "Rename");
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const go = async () => {
    const name = input.value.trim();
    if (!name) return;
    closeModal();
    await musicStationsPost({ rename: x.id, name });
    if (muCurrent() === `station:${x.id}`) musicNowPlaying();
  };
  save.addEventListener("click", go);
  cancel.addEventListener("click", closeModal);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true" }, el("h2", {}, "Rename station"), input, el("div", { class: "dialog-actions" }, cancel, save)));
  input.select();
}

async function musicStationRemove(x) {
  const ok = await confirmDialog({ title: `Remove ${x.name}?`, body: "It's only taken off your stations; add it again any time.", button: "Remove", destructive: true });
  if (!ok) return;
  const id = `station:${x.id}`;
  if (muCurrent() === id) { musicHlsStop(); music.audio.pause(); music.audio.removeAttribute("src"); }
  const i = music.queue.indexOf(id);
  if (i >= 0) { music.queue.splice(i, 1); if (i <= music.at) music.at--; if (i <= music.addedUntil) music.addedUntil--; }
  music.extra.delete(id);
  await musicStationsPost({ remove: x.id });
  musicNowPlaying();
  musicSaveSoon();
}

// Add stations: their playlist files (picked here, from this device), or an address.
function musicStationDialog() {
  const picker = el("input", { type: "file", multiple: "", accept: ".m3u,.m3u8,.pls,.strm,.txt,audio/x-mpegurl,audio/x-scpls", hidden: "" });
  const pick = el("button", { type: "button", class: "button-secondary wide" }, "Choose station files…");
  const picked = el("p", { class: "mu-dim mu-net-picked" });
  const url = el("input", { class: "field-input", type: "text", inputmode: "url", placeholder: "Or its address: https://…", spellcheck: "false", autocapitalize: "off" });
  const name = el("input", { class: "field-input", type: "text", placeholder: "Name (for an address)", maxlength: "80" });
  const error = el("p", { class: "error", role: "alert" });
  const add = el("button", { type: "button", class: "button-primary wide" }, "Add");
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  let files = [];
  pick.addEventListener("click", () => picker.click());
  picker.addEventListener("change", () => {
    files = [...picker.files].slice(0, 200);
    picked.textContent = files.length ? files.map((f) => f.name).join(", ") : "";
  });
  cancel.addEventListener("click", closeModal);
  const go = async () => {
    error.textContent = "";
    const address = url.value.trim();
    if (!files.length && !address) return (error.textContent = "Choose a station's file, or give its address.");
    add.disabled = true;
    const texts = await Promise.all(files.filter((f) => f.size < 256 * 1024).map(async (f) => ({ name: f.name, text: await f.text() })));
    const body = { files: texts, ...(address ? { url: /^https?:\/\//i.test(address) ? address : `https://${address}`, name: name.value.trim() } : {}) };
    const got = await musicStationsPost(body);
    add.disabled = false;
    if (!got) return;
    if (got.status !== 200) return (error.textContent = got.body?.error || "That didn't work.");
    closeModal();
    const n = got.body.added.length;
    toast(n ? `${n === 1 ? got.body.added[0].name : `${n} stations`} added${got.body.already ? ` (${got.body.already} you had already)` : ""}.`
      : "You had those already.");
    if (got.body.problems?.length) setTimeout(() => toast(got.body.problems[0]), 2500);
    musicShow({ kind: "radio" });
  };
  add.addEventListener("click", go);
  url.addEventListener("keydown", (e) => { if (e.key === "Enter") go(); });
  openModal(el("div", { class: "dialog material mu-net-dialog", role: "dialog", "aria-modal": "true" },
    el("h2", {}, "Add stations"),
    el("p", {}, "A station's playlist file (.m3u, .m3u8, .pls, or Kodi's .strm: one file, one station; an .m3u can hold several), or the address of its stream."),
    picker, pick, picked, url, name, error, el("div", { class: "dialog-actions" }, cancel, add)));
}

// A station's file from My Computer (.pls, .strm, or an .m3u of addresses):
// added, and played. quiet: only if there are stations in it (an .m3u8 of songs that weren't found).
async function musicStationFile(path, quiet = false) {
  musicBuild();
  openWindow("music");
  if (!music.loaded) await musicLoad();
  const got = await musicStationsPost({ path });
  if (!got) return false;
  if (got.status !== 200) { if (!quiet) toast(got.body?.error || "No station in that file."); return false; }
  const first = got.body.named?.[0];
  if (first) musicPlayStation(first);
  if (got.body.added.length > 1) toast(`${got.body.added.length} stations added.`);
  else if (got.body.added.length) toast(`${got.body.added[0].name} is in your stations.`);
  return true;
}

// Playing a station: what's on now, asked every 15 seconds.
function musicStationWatch() {
  clearInterval(music.nowTimer);
  const id = muCurrent();
  if (!muIsStation(id)) return;
  const ask = async () => {
    if (muCurrent() !== id) return clearInterval(music.nowTimer);
    if (music.audio.paused) return;
    const s = muSong(id);
    const { status, body } = await api(`/api/music/station/${encodeURIComponent(s.station)}/now`).catch(() => ({ status: 0 }));
    if (status !== 200 || muCurrent() !== id) return;
    const now = body.title && body.title.trim() && body.title.trim() !== "-" ? body.title.trim() : null;
    if (now !== s.now) { s.now = now; musicNowPlaying(); }
  };
  setTimeout(ask, 4000);
  music.nowTimer = setInterval(ask, 15000);
}

// One that won't play: why (an HLS stream, played as one; the station
// not answering), not on to the next.
async function musicStationError(s) {
  const id = `station:${s.station}`;
  const { body } = await api(`/api/music/station/${encodeURIComponent(s.station)}/check`).catch(() => ({ body: null }));
  if (muCurrent() !== id) return;
  if (body?.hls && music.hlsFor !== id) return musicStationHls(s, id, body.hls);
  toast(body?.ok ? `${s.title} didn't play. Try it again in a moment.` : `Can't play ${s.title}: ${body?.error || "it isn't answering"}.`);
  musicBarUpdate();
}

// An HLS station (SRF's, say), from `at`, adlerOS's relay of it: natively
// where the browser plays HLS, else with hls.js (Live TV's, iptv.js). Once
// per start: if that fails too, musicStationError says why.
async function musicStationHls(s, id, at) {
  const audio = music.audio;
  musicHlsStop();
  music.hlsFor = id;
  if (audio.canPlayType("application/vnd.apple.mpegurl")) { audio.src = at; return audio.play().catch(() => {}); }
  let Hls;
  try {
    Hls = await ltHls();
  } catch (e) {
    return toast(`Can't play ${s.title}: ${e.message}.`);
  }
  if (muCurrent() !== id || music.hlsFor !== id) return;
  if (!Hls?.isSupported()) return toast(`${s.title} is an HLS stream: this browser can't play those.`);
  const hls = new Hls({ enableWorker: false, lowLatencyMode: false, backBufferLength: 30 });
  hls.on(Hls.Events.ERROR, (_, d) => {
    if (!d.fatal || music.hls !== hls) return;
    if (d.type === Hls.ErrorTypes.MEDIA_ERROR) return hls.recoverMediaError();
    musicHlsStop();
    toast(`Can't play ${s.title}: its stream isn't answering.`);
    musicBarUpdate();
  });
  music.hls = hls;
  hls.loadSource(at);
  hls.attachMedia(audio);
  audio.play().catch(() => {});
}

function musicHlsStop() {
  const hls = music.hls;
  music.hls = null;
  music.hlsFor = null;
  hls?.destroy();
}

// --------------------------------------------------- kept on this device

function musicSave() {
  music.savedAt = Date.now();
  const extra = {};
  for (const id of music.queue) if ((id.startsWith("/") || muIsStation(id)) && music.extra.has(id)) extra[id] = music.extra.get(id);
  winSave(MUSIC_KEY, {
    queue: music.queue.slice(0, 3000), at: music.at, addedUntil: music.addedUntil, time: Math.floor(music.audio.currentTime || 0),
    original: music.original?.slice(0, 3000) || null, from: music.from, radio: music.radio, shuffle: music.shuffle, repeat: music.repeat,
    volume: music.audio.volume, sort: music.sort, panel: music.panel, extra,
  });
}

function musicSaveSoon() {
  clearTimeout(music.saveTimer);
  music.saveTimer = setTimeout(musicSave, 800);
}

// Where you were: the queue and the song (paused), shuffle, repeat, volume.
function musicRestore() {
  const saved = winLoad(MUSIC_KEY, null);
  if (!saved || typeof saved !== "object") return;
  // A station's logo as the server has it now, not as it was saved.
  for (const [id, s] of Object.entries(saved.extra || {})) if (s && (id.startsWith("/") || (muIsStation(id) && music.extra.has(id)))) music.extra.set(id, { ...s, now: null, ...(muIsStation(id) ? { logo: music.extra.get(id).logo } : {}) });
  const ok = (id) => typeof id === "string" && muSong(id);
  Object.assign(music, {
    repeat: ["off", "all", "one"].includes(saved.repeat) ? saved.repeat : "off", sort: saved.sort && typeof saved.sort === "object" ? saved.sort : {},
  });
  if (Number.isFinite(saved.volume)) music.audio.volume = Math.min(1, Math.max(0, saved.volume));
  if (saved.panel) musicSetPanel(saved.panel);
  // Something's on already (a song opened from My Computer): that stays.
  if (music.audio.getAttribute("src")) return musicBarUpdate();
  Object.assign(music, { shuffle: Boolean(saved.shuffle), from: saved.from || "", radio: saved.radio || null });
  const queue = Array.isArray(saved.queue) ? saved.queue : [];
  const current = queue[saved.at];
  music.queue = queue.filter(ok);
  music.original = Array.isArray(saved.original) ? saved.original.filter(ok) : null;
  music.at = ok(current) ? music.queue.indexOf(current) : -1;
  music.addedUntil = Math.max(music.at, Math.min(Number(saved.addedUntil) || -1, music.queue.length - 1));
  if (music.at >= 0) musicStart(false, saved.time || 0);
  musicBarUpdate();
}

// ------------------------------------------------- from My Computer

// A song from My Computer: plays here (in your library or not). The sound
// first, while it's still your tap (a phone won't start it once the library
// has taken its time loading), then its tags, then the rest of Music.
async function playSong(entry, path) {
  musicBuild();
  openWindow("music");
  const audio = music.audio;
  if (music.seekTo) audio.removeEventListener("loadedmetadata", music.seekTo);
  music.seekTo = null;
  musicHlsStop();
  audio.src = fileUrl(path, true);
  audio.play().catch(() => {});
  const { status, body } = await api(`/api/music/track?id=${encodeURIComponent(path)}`).catch(() => ({ status: 0 }));
  if (status !== 200) {
    if (!muCurrent()) { audio.pause(); audio.removeAttribute("src"); }
    toast(body?.error || `Can't play ${entry.name}.`);
  } else {
    if (!music.dir && body.dir) music.dir = body.dir;
    if (!music.songs.has(body.id)) music.extra.set(body.id, body);
    musicPlayList([body.id], 0, { from: computerName(), shuffle: false });
  }
  musicLoad();
}

// An .m3u8 (.m3u) from My Computer: its songs, in the queue.
async function musicPlayListFile(path) {
  musicBuild();
  openWindow("music");
  if (!music.loaded) await musicLoad();
  const { status, body } = await api(`/api/music/playlist?path=${encodeURIComponent(path)}`).catch(() => ({ status: 0 }));
  if (status !== 200) return toast(body?.error || "Can't open that playlist.");
  for (const [id, s] of Object.entries(body.songs || {})) music.extra.set(id, s);
  if (!body.items.length) {
    // Only web addresses in it: stations, then.
    if (body.missing && await musicStationFile(path, true)) return;
    return toast(`Nothing in ${body.name} plays${body.missing ? ` (${body.missing} not found)` : ""}.`);
  }
  const own = music.playlists.find((p) => p.id === body.id);
  if (own) musicShow({ kind: "playlist", key: own.id });
  musicPlayList(body.items, 0, { from: body.name, shuffle: false });
  if (body.missing) toast(`${body.missing} of its songs aren't there.`);
}
