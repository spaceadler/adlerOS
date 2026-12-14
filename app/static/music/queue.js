// Up next and the lyrics.
"use strict";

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
