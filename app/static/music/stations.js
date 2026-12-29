// Radio stations from the internet, what Music keeps on this device (the
// queue, where you were), and songs and stations opened from My Computer.
"use strict";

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

// Your stations in the order you like: dragged on the Radio page, or moved
// from their menu (a touch screen, a keyboard). Next and previous follow it.
async function musicStationMove(id, to) {
  const order = music.stations.map((s) => s.id), from = order.indexOf(id);
  to = Math.max(0, Math.min(order.length - 1, to));
  if (from < 0 || from === to) return;
  order.splice(to, 0, ...order.splice(from, 1));
  const got = await musicStationsPost({ order });
  if (got?.status !== 200) return toast(got?.body?.error || "The order couldn't be saved.");
  if (music.queue.length && music.queue.every(muIsStation)) {
    const now = muCurrent(), ids = muStationIds();
    music.queue.sort((a, b) => ids.indexOf(a) - ids.indexOf(b));
    music.at = music.queue.indexOf(now);
    musicSaveSoon();
  }
  document.querySelector(`#mu-main .mu-net-order [data-station="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
}

function musicStationOrder(box) {
  let from = null;
  const clear = () => box.querySelectorAll(".dragging, .drop-before, .drop-after").forEach((n) => n.classList.remove("dragging", "drop-before", "drop-after"));
  const after = (card, e) => { const r = card.getBoundingClientRect(); return e.clientX > r.left + r.width / 2; };
  [...box.children].forEach((card, i) => { card.draggable = true; card.dataset.station = music.stations[i].id; });
  box.addEventListener("dragstart", (e) => {
    from = e.target.closest("[data-station]");
    if (!from) return;
    e.dataTransfer.effectAllowed = "move";
    e.dataTransfer.setData("text/plain", from.title);
    from.classList.add("dragging");
  });
  box.addEventListener("dragover", (e) => {
    const card = e.target.closest("[data-station]");
    if (!from || !card) return;
    e.preventDefault();
    box.querySelectorAll(".drop-before, .drop-after").forEach((n) => n.classList.remove("drop-before", "drop-after"));
    if (card !== from) card.classList.add(after(card, e) ? "drop-after" : "drop-before");
  });
  box.addEventListener("drop", (e) => {
    const card = e.target.closest("[data-station]");
    if (!from || !card) return;
    e.preventDefault();
    const cards = [...box.children], was = cards.indexOf(from);
    let to = cards.indexOf(card) + (after(card, e) ? 1 : 0);
    if (to > was) to--;
    musicStationMove(from.dataset.station, to);
  });
  box.addEventListener("dragend", () => { from = null; clear(); });
  return box;
}

function musicNetMenu(x) {
  const at = music.stations.findIndex((s) => s.id === x.id), last = music.stations.length - 1;
  const move = (label, to) => ({ label, run: () => musicStationMove(x.id, to) });
  return [
    { label: "Play", run: () => musicPlayStation(x) },
    ...(last > 0 ? [{ label: "Move", items: [...(at > 0 ? [move("To the start", 0), move("One earlier", at - 1)] : []), ...(at < last ? [move("One later", at + 1), move("To the end", last)] : [])] }] : []),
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
