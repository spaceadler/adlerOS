// The mini player, and its look (the cover's colours or glass).
"use strict";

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
