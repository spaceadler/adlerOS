// Playing a song, and the player bar along the bottom.
"use strict";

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
