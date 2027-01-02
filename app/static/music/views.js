// Music's pages for songs, favorites, most played, albums, artists and
// playlists, and their menus.
"use strict";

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
    discs ? musicDiscs(album) : musicTable({ ids: album.ids, from: album.title, number: "track" }), lkSection(LK_MAKE.album(album), { seen: true }));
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
      : el("p", { class: "mu-empty-line" }, "Nothing in it yet: right-click a song, then Add to playlist."), lkSection(LK_MAKE.playlist(p), { seen: true }));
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
    { label: "Start radio", run: () => musicRadio({ kind: "playlist", key: p.id, label: p.name }) }, ...lkItems(LK_MAKE.playlist(p)),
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
  if (ctx.album) items.push(...lkItems(LK_MAKE.album(ctx.album)));
  else if (s && music.songs.has(ids[0])) items.push(...lkItems(LK_MAKE.song(s)));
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
