// Your Year's music: what you played in Music and, from Navidrome's log, in
// its other apps (features/year_music.py). A card each for the hours, your
// artists, songs, albums and genres, when you listened, and what from.
// And your song and each month's, playing while their card is up.
// Uses el, svg, yr… (year.js), ytLong, api, toast, music, musicLoad, musicPlayList, muUrl,
// pc, isOpen, closeWindow, winLoad, winSave.
"use strict";

const yrCover = (item, cls = "yr-cover") => { const i = el("img", { class: cls, src: `/api/music/cover?id=${encodeURIComponent(item)}`, alt: "", loading: "lazy" }); i.addEventListener("error", () => { i.style.visibility = "hidden"; }); return i; };
async function yrPlay(ids, from) {
  if (!music.loaded) { toast("Getting your music…"); await musicLoad(); }
  if (music.loaded) musicPlayList(ids, 0, { from, shuffle: false });
}
const yrSong = (s) => { const b = el("button", { type: "button", class: "yr-song", title: `Play ${s.title}` }, yrCover(s.item), el("b", { dir: "auto" }, s.title || "A song"), el("small", { dir: "auto" }, s.by)); b.addEventListener("click", () => yrPlay([s.item], "")); return b; };
const yrShare = (part, whole) => `${Math.round((part / (whole || 1)) * 100)}%`;
// Bars along the side, longest first: how much of it all each one is.
const yrBars = (rows) => el("ol", { class: "yr-bars" }, ...rows.map(([name, n, say]) => el("li", {}, el("b", { dir: "auto" }, name), el("span", {}, say), el("i", { style: `width: ${Math.max(2, (n / (rows[0][1] || 1)) * 100)}%` }))));

function yrHourly(hours) {
  const most = Math.max(...hours, 1), name = (h) => new Date(2026, 0, 1, h).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return el("div", { class: "yr-hours" }, ...hours.map((s, h) => el("div", { title: `${name(h)}: ${ytLong(s)}`, role: "img", "aria-label": `${name(h)}: ${ytLong(s)}` }, el("i", { style: `height: ${s ? Math.max(3, (s / most) * 90) : 0}px` }), el("span", {}, h % 6 ? "" : String(h).padStart(2, "0")))));
}

const YR_MUSIC = [
  (m) => () => [yrSay("You listened to music for"), yrBig(ytLong(m.seconds)), yrSay(`That's ${yrMany(m.plays, "play")} on ${yrMany(m.days, "day")}: ${yrMany(m.different, "different song")} by ${yrMany(m.artistsAll, "artist")}.${m.streak > 2 ? ` At best, ${m.streak} days in a row.` : ""}`),
    yrMonths(Array.from({ length: 12 }, (_, i) => Math.round((m.eras[i + 1]?.seconds || 0) / 3600)), (v) => yrMany(v, "hour")), yrSay(`The year began with “${m.firstSong.title}” by ${m.firstSong.by}, on ${yrDate(m.firstSong.day)}.`),
    m.since > `${yr.year}-01-07` ? yrSay(`Counted since ${yrDate(m.since)}.`) : null],
  (m) => () => { const [top, ...rest] = m.artists; return [yrSay("You couldn't stop playing"), el("div", { class: "yr-hero" }, yrCover(top[2], "yr-face"), yrBig(top[0])), yrSay(`${ytLong(top[1])} of it, ${yrShare(top[1], m.seconds)} of all your music.${m.new ? ` You heard ${yrMany(m.new.artists, "artist")} for the first time.` : ""}`),
    yrTop(rest.slice(0, 5).map(([a, s, item]) => [a, ytLong(s), yrCover(item)]))]; },
  (m) => () => { const [top, ...rest] = m.songs; return [yrSay("Your song was"), el("div", { class: "yr-hero" }, yrCover(top.item, "yr-face"), yrBig(top.title || "A song")), yrSay([top.by, `played ${yrMany(top.times, "time")}`].filter(Boolean).join(", ")),
    yrTop(rest.slice(0, 5).map((s) => [s.by ? `${s.title}, ${s.by}` : s.title, yrMany(s.times, "time"), yrCover(s.item)])),
    el("div", { class: "yr-years" }, yrButton("Play them", () => yrPlay(m.mix, `Your ${yr.year}`)), m.mix.length > 1 ? yrButton(`Make a playlist of your ${m.mix.length} most played`, (e) => yrPlaylist(e.currentTarget, m.mix)) : null)]; },
  (m) => m.albums.length > 0 && (() => [yrSay("The albums you lived in"), yrBig(m.albums[0].title), yrSay(`${m.albums[0].by}, ${ytLong(m.albums[0].seconds)}.`),
    el("div", { class: "yr-albums" }, ...m.albums.slice(0, 8).map((a) => el("div", { title: `${a.title}, ${a.by}: ${ytLong(a.seconds)}` }, yrCover(a.item), el("b", { dir: "auto" }, a.title), el("small", { dir: "auto" }, a.by))))]),
  (m) => m.genres.length > 1 && (() => [yrSay("It sounded like"), yrBig(m.genres[0][0]), yrBars(m.genres.slice(0, 6).map(([g, s]) => [g, s, ytLong(s)])),
    yrSay(`${yrMany(m.genresAll, "genre")} in all.${m.tagged < 0.9 ? ` Only ${yrShare(m.tagged, 1)} of what you played says its genre, so that's what this is from.` : ""}`)]),
  (m) => () => [yrSay("You mostly listened in the"), yrBig(yrHours(m.hours)), yrHourly(m.hours), yrSay(`Your biggest day was ${yrDate(m.busiest[0])}, with ${ytLong(m.busiest[1])}.`),
    m.decades.length > 1 ? yrBars(m.decades.map(([d, s]) => [`The ${d}s`, s, yrShare(s, m.decades.reduce((n, x) => n + x[1], 0))])) : null],
  (m) => { const radio = yr.got.heard?.station || []; return (m.playlists.length || radio.length) && (() => [yrSay("You kept going back to"), yrBig(m.playlists[0]?.[0] || radio[0][0]),
    m.playlists.length ? yrSay(m.playlistsBy === "time" ? "Your playlists, by how long you played them." : "Your playlists, by how often you played the songs on them.") : null, m.playlists.length ? yrTop(m.playlists.map(([n, v]) => [n, m.playlistsBy === "time" ? ytLong(v) : yrMany(v, "play")])) : null,
    radio.length ? yrSay("And on the radio") : null, radio.length ? yrTop(radio.slice(0, 3).map(([n, s]) => [n, ytLong(s)])) : null]); },
];
function yrMusicCards(m) {
  if (!m) return [];
  const cards = YR_MUSIC.map((draw) => draw(m));
  cards[2].tune = m.songs[0].item; // "Your song was"
  return cards;
}

// -------------------------------------------- a card's song, playing

// On a player of its own: Music's queue stays as it was, and looking back
// isn't counted as listening. What was playing waits, and goes on after.
const YR_FADE = 900; // ms
const yrTuned = { audio: null, item: "", waiting: null, fade: null };
const yrTune = () => { const m = Object.keys(yr.months).find((k) => Number(k) && yr.months[k] === yr.at); return (m ? yrEra("music", m)?.item : yr.cards[yr.at]?.tune) || ""; };
const yrQuiet = () => Boolean(winLoad("adleros.wrapped", {}).quiet);

function yrFade(to, then) {
  const a = yrTuned.audio, from = a.volume, start = performance.now();
  clearInterval(yrTuned.fade);
  yrTuned.fade = setInterval(() => {
    const at = Math.min(1, (performance.now() - start) / YR_FADE);
    a.volume = from + (to - from) * at;
    if (at === 1) { clearInterval(yrTuned.fade); then?.(); }
  }, 50);
}

function yrPlayer() {
  const a = yrTuned.audio = new Audio(), done = () => yrHear("");
  a.addEventListener("ended", done);
  a.addEventListener("error", () => { if (a.getAttribute("src")) done(); }); // its file is gone: silent
  a.addEventListener("timeupdate", () => { if (yrTuned.item && !isOpen("year")) done(); });
  // Something started in Music or Podcasts takes over.
  for (const other of [music.audio, pc.audio]) other.addEventListener("play", () => { yrTuned.waiting = null; if (yrTuned.item) yrHear(""); });
}

// This song, or none.
function yrHear(item) {
  if (yrQuiet()) item = "";
  if (item === yrTuned.item) return;
  if (!yrTuned.audio) yrPlayer();
  const a = yrTuned.audio;
  yrTuned.item = item;
  if (!item) {
    const waiting = yrTuned.waiting;
    yrTuned.waiting = null;
    yrFade(0, () => a.pause());
    waiting?.play().catch(() => {});
    return;
  }
  const on = [music.audio, pc.audio].find((x) => !x.paused);
  if (on) { yrTuned.waiting = on; on.pause(); }
  a.src = muUrl(item);
  a.volume = 0;
  a.play().catch(() => {}); // the browser may want a click first
  yrFade(music.audio.muted ? 0 : music.audio.volume);
}

// The button for it, on a card that has a song.
function yrSound() {
  if (!yrTune()) return "";
  const quiet = yrQuiet(), label = quiet ? "Play the songs" : "Silence";
  const b = el("button", { type: "button", class: "mu-icon yr-turn", title: label, "aria-label": label }, svg(YR_ICONS[quiet ? "quiet" : "sound"]));
  b.addEventListener("click", () => { winSave("adleros.wrapped", { quiet: !quiet }); if (!quiet) yrHear(""); yrDraw(); });
  return b;
}

function yrClose() { yrHear(""); return closeWindow("year"); }
