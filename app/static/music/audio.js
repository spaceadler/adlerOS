// The audio element itself, and the media keys.
"use strict";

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
