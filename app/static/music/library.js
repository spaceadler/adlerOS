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
