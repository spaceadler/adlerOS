// Music's Home, Radio and Search pages.
"use strict";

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
    music.stations.length ? musicStationOrder(el("div", { class: "mu-wrap mu-net-order" }, ...music.stations.map(musicNetCard)))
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
