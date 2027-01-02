// Live TV with ViniPlay: what's on now and next, the TV guide (a line a
// channel, along the hours) and recordings, and connecting it. Without it,
// Guide and Recordings say what they need, and the channels of your own
// playlists play as ever.
// Uses $, el, svg, api, toast, openModal, closeModal, confirmDialog, bytes,
// ytLong, iptv, ltGet, ltPost, ltShow, ltSide, ltPlay, ltLoad, ltGroups,
// ltStage, LT_ICONS, LT_WONT, lkItems, LK_MAKE.
"use strict";

const LG_MINUTE = 5; // how wide a minute of the guide is, in pixels
const LG_ROWS = 40; // channels in the guide at a time

const lgTime = (s) => new Date(s * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const lgSpan = (p) => `${lgTime(p[0])} to ${lgTime(p[1])}`;
const lgSeconds = () => Math.floor(Date.now() / 1000);
// Midnight, `n` days from today.
function lgMidnight(n = 0) {
  const d = new Date();
  return Math.floor(new Date(d.getFullYear(), d.getMonth(), d.getDate() + n).getTime() / 1000);
}
function lgDay(s) {
  const n = [0, 1, -1].find((x) => s >= lgMidnight(x) && s < lgMidnight(x + 1));
  return n === 0 ? "Today" : n === 1 ? "Tomorrow" : n === -1 ? "Yesterday" : new Date(s * 1000).toLocaleDateString("en", { weekday: "long", day: "numeric", month: "long" });
}

// ------------------------------------------------------------- on now

// What's on a channel, and what's next: [start, stop, title], or nothing.
function lgOn(c) {
  const now = lgSeconds(), known = (iptv.on[c.id] || []).filter((p) => p[1] > now);
  return known[0]?.[0] <= now ? { now: known[0], next: known[1] } : { next: known[0] };
}
const lgLine = (c) => lgOn(c).now?.[2] || "";

async function lgNow() {
  if (!iptv.vini) return;
  try {
    iptv.on = (await ltGet("now")).on;
    iptv.onAt = Date.now();
  } catch { /* the channels play without it */ }
}

// Every half minute while the window is open: the lines under the channels and
// the line in the guide move on, and the guide is read again now and then.
async function lgTick() {
  if (!iptv.vini || document.hidden || !isOpen("iptv")) return;
  if (Date.now() - (iptv.onAt || 0) > 600000) await lgNow();
  for (const n of document.querySelectorAll("#lt-list .lt-on[data-id]")) n.textContent = lgLine({ id: n.dataset.id });
  const line = $("lg-line");
  if (line) line.style.left = `${(lgSeconds() - iptv.guide.from) / 60 * LG_MINUTE}px`;
  lgStage();
  if (iptv.view.kind === "recordings" && iptv.recs?.waiting.some((r) => r.on || Date.parse(r.start) < Date.now())) lgRecordings($("lt-list"));
}

// Under the channel that plays: what's on, how far it is, what's next, and
// Record.
function lgStage() {
  const box = $("lt-on-now"), c = iptv.playing?.c;
  if (!box || !c) return;
  if (!c.guide) return box.replaceChildren();
  const { now, next } = lgOn(c), s = lgSeconds();
  const rec = el("button", { type: "button", class: "mu-button secondary lg-rec" }, el("span", { class: "lg-dot" }), "Record");
  rec.addEventListener("click", () => (now ? lgShow(c, now) : lgRecordFor(c)));
  box.replaceChildren(el("div", { class: "lg-now-text" }, ...(now ? [el("strong", { dir: "auto" }, now[2] || "No name"), el("span", { class: "lg-bar" }, el("i", { style: `width:${Math.round((s - now[0]) / (now[1] - now[0]) * 100)}%` })),
    el("span", { class: "vd-dim" }, lgSpan(now))] : [el("span", { class: "vd-dim" }, "The guide doesn't say what's on.")]),
  ...(next ? [el("span", { class: "vd-dim", dir: "auto" }, `Next at ${lgTime(next[0])}, ${next[2]}`)] : [])), rec);
}

// --------------------------------------------------------- the TV guide

// The channels in it: your favorites to begin with, else all, or a group.
function lgChannels() {
  const g = iptv.guide, all = iptv.channels.filter((c) => c.guide);
  const some = g.group === "*" ? all.filter((c) => iptv.favorites.has(c.id)) : g.group ? all.filter((c) => c.group === g.group) : all;
  return iptv.q ? some.filter((c) => c.name.toLowerCase().includes(iptv.q)) : some;
}

async function lgGuide(box) {
  if (!iptv.vini) return box.replaceChildren(lgHead("TV guide"), lgCard("The TV guide comes from ViniPlay."));
  const g = iptv.guide;
  g.group ??= iptv.channels.some((c) => c.guide && iptv.favorites.has(c.id)) ? "*" : "";
  const from = g.day ? lgMidnight(g.day) : lgSeconds() - lgSeconds() % 1800 - 1800, to = g.day ? lgMidnight(g.day + 1) : lgMidnight(1) + 4 * 3600;
  const turn = g.turn = (g.turn || 0) + 1, list = lgChannels(), shown = list.slice(0, g.rows || LG_ROWS);
  let shows, found = [];
  try {
    [{ shows }, { found }] = await Promise.all([shown.length ? ltGet(`guide?ids=${shown.map((c) => c.id).join()}&from=${from}&to=${to}`) : { shows: {} }, iptv.q ? ltGet(`guide/search?q=${encodeURIComponent(iptv.q)}`) : { found: [] }]);
  } catch (e) {
    return turn === g.turn && box.replaceChildren(lgHead("TV guide"), el("p", { class: "ga-note" }, e.message));
  }
  if (turn !== g.turn || iptv.view.kind !== "guide") return; // another one was asked for meanwhile
  const old = $("lg-grid"), at = old && g.from === from ? old.scrollLeft : null;
  Object.assign(g, { from, to });
  const groups = el("select", { class: "field-input lg-group", "aria-label": "Which channels" }, ...[["", "All channels"], ["*", "Favorites"], ...ltGroups().filter(([n]) => iptv.channels.some((c) => c.guide && c.group === n)).map(([n]) => [n, n])]
    .map(([v, n]) => el("option", { value: v, ...(v === g.group ? { selected: "" } : {}) }, n)));
  groups.addEventListener("change", () => { g.group = groups.value; g.rows = LG_ROWS; lgGuide(box); });
  const days = el("div", { class: "lg-days", role: "group", "aria-label": "Day" }, ...Array.from({ length: 7 }, (_, n) => {
    const b = el("button", { type: "button", class: `lg-day${n === (g.day || 0) ? " on" : ""}`, "aria-pressed": String(n === (g.day || 0)) }, n === 0 ? "Now" : n === 1 ? "Tomorrow" : new Date(lgMidnight(n) * 1000).toLocaleDateString("en", { weekday: "short", day: "numeric" }));
    b.addEventListener("click", () => { g.day = n; lgGuide(box); });
    return b;
  }));
  const px = (s) => (s - from) / 60 * LG_MINUTE, width = px(to), hours = [];
  for (let s = from; s < to; s += 1800) hours.push(el("span", { style: `left:${px(s)}px` }, lgTime(s)));
  const rows = shown.map((c) => {
    const name = el("button", { type: "button", class: "lg-name", "aria-label": `Watch ${c.name}` }, c.logo ? el("img", { src: c.logo, alt: "", loading: "lazy" }) : "", el("span", { dir: "auto" }, c.name));
    name.addEventListener("click", () => ltPlay(c, shown));
    return el("div", { class: "lg-row" }, name, el("div", { class: "lg-shows", style: `width:${width}px` }, ...(shows[c.id] || []).map((p) => {
      const left = Math.max(0, px(p[0])), w = Math.min(width, px(p[1])) - left, s = lgSeconds();
      const b = el("button", { type: "button", class: `lg-show${p[1] <= s ? " past" : p[0] <= s ? " on" : ""}`, style: `left:${left}px;width:${Math.max(4, w - 2)}px`, title: `${p[2]}, ${lgSpan(p)}` }, el("span", { dir: "auto" }, p[2] || "No name"), el("small", {}, lgTime(p[0])));
      b.addEventListener("click", () => lgShow(c, p));
      return b;
    })));
  });
  const grid = el("div", { class: "lg-grid", id: "lg-grid", tabindex: "0", role: "region", "aria-label": "TV guide" }, el("div", { class: "lg-row lg-hours" }, el("span", { class: "lg-name" }), el("div", { class: "lg-shows", style: `width:${width}px` }, ...hours, ...(g.day ? [] : [el("i", { class: "lg-line", id: "lg-line", style: `left:${px(lgSeconds())}px` })]))), ...rows);
  const more = list.length > shown.length ? el("button", { type: "button", class: "mu-button secondary lt-more" }, `Show more (${list.length - shown.length})`) : "";
  if (more) more.addEventListener("click", () => { g.rows = shown.length + LG_ROWS; lgGuide(box); });
  const bare = shown.length && !Object.values(shows).some((s) => s.length);
  box.replaceChildren(lgHead("TV guide", groups), days,
    ...(found.length ? [el("div", { class: "lg-found" }, ...found.slice(0, 12).map((f) => {
      const c = iptv.channels.find((x) => x.id === f.id), b = el("button", { type: "button", class: "lg-hit" }, el("strong", { dir: "auto" }, f.show[2]), el("span", { class: "vd-dim" }, `${f.channel}, ${lgDay(f.show[0])}, ${lgSpan(f.show)}`));
      b.addEventListener("click", () => c && lgShow(c, f.show));
      return b;
    }))] : []),
    shown.length ? grid : el("p", { class: "vd-dim" }, iptv.q ? found.length ? "" : "No channel or program by that name." : g.group === "*" ? "No favorites with a guide yet. Pick All channels above." : "ViniPlay has no channels yet. Add your playlist and a guide, or move the ones you have, under Playlists."),
    bare ? el("p", { class: "vd-dim" }, "Nothing is known about this day. Under Playlists you can add another TV guide, or have ViniPlay read yours again.") : "", more);
  if (at != null) grid.scrollLeft = at;
}

const lgHead = (title, ...more) => el("header", { class: "mu-head lg-head" }, el("div", {}, el("h1", {}, title)), ...more);

// One program: what it is, to watch it or record it.
function lgShow(c, p) {
  const now = lgSeconds(), on = p[0] <= now && p[1] > now;
  const about = p[3] ?? Object.values(iptv.on[c.id] || []).find((x) => x[0] === p[0])?.[3];
  const said = el("p", { class: "lg-about", dir: "auto" }, about || "");
  if (about == null) ltGet(`guide?ids=${c.id}&from=${p[0]}&to=${p[1]}`).then((g) => { said.textContent = g.shows[c.id]?.find((x) => x[0] === p[0])?.[3] || ""; }, () => {});
  lgDialog(p[2] || "No name", `${c.name}. ${lgDay(p[0])}, ${lgSpan(p)}`, [said], [
    ...(on ? [["Watch", () => { closeModal(); ltPlay(c); }]] : []),
    ...(p[1] > now ? [[on ? "Record the rest" : "Record", async (error) => { if (await lgRecord(c, p[0], p[1], error)) closeModal(); }]] : []),
  ]);
}

// Without a program: for so long from now.
function lgRecordFor(c) {
  const long = el("select", { class: "field-input wide-input", "aria-label": "For how long" }, ...[[30, "Half an hour"], [60, "An hour"], [120, "Two hours"], [180, "Three hours"]].map(([m, n]) => el("option", { value: String(m), ...(m === 60 ? { selected: "" } : {}) }, n)));
  lgDialog(`Record ${c.name}`, "From now on, for", [long], [["Record", async (error) => { const now = lgSeconds(); if (await lgRecord(c, now, now + long.value * 60, error)) closeModal(); }]]);
}

async function lgRecord(c, start, stop, error) {
  const got = await ltPost("record", { id: c.id, start, stop });
  if (!got?.ok) { error.textContent = got?.error || "That didn't work."; return false; }
  toast(start <= lgSeconds() ? `Recording ${got.title}.` : `${got.title} will be recorded.`);
  if (iptv.view.kind === "recordings") lgRecordings($("lt-list"));
  return true;
}

function lgDialog(title, about, content, actions) {
  const error = el("p", { class: "error", role: "alert" }), cancel = el("button", { type: "button", class: "button-secondary" }, "Close");
  cancel.addEventListener("click", closeModal);
  const buttons = actions.map(([label, run]) => {
    const b = el("button", { type: "button", class: "button-primary" }, label);
    b.addEventListener("click", async () => { b.disabled = true; error.textContent = ""; await run(error); b.disabled = false; });
    return b;
  });
  openModal(el("div", { class: "dialog material lg-dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", { dir: "auto" }, title), el("p", {}, about), ...content, error, el("div", { class: "dialog-actions" }, cancel, ...buttons)));
  (buttons[0] || cancel).focus();
}

// ---------------------------------------------------------- recordings

const lgRecordingMenu = (r) => [r.plays && { label: "Watch", run: () => lgWatch(r) }, ...lkItems(LK_MAKE.recording(r))];
async function lgRecordings(box) {
  if (!iptv.vini) return box.replaceChildren(lgHead("Recordings"), lgCard("Recordings are made by ViniPlay, also while adlerOS is closed."));
  let got;
  try { got = iptv.recs = await ltGet("recordings"); } catch (e) { return iptv.view.kind === "recordings" && box.replaceChildren(lgHead("Recordings"), el("p", { class: "ga-note" }, e.message)); }
  if (iptv.view.kind !== "recordings") return;
  const when = (r) => { const s = Date.parse(r.start) / 1000; return `${lgDay(s)}, ${lgTime(s)}`; };
  const act = (label, what, r, ask) => {
    const b = el("button", { type: "button", class: "mu-button secondary" }, label);
    b.addEventListener("click", async () => {
      if (ask && !await confirmDialog({ title: ask, body: "It's gone from ViniPlay too.", button: "Delete", destructive: true })) return;
      b.disabled = true;
      const done = await ltPost("recordings/change", { do: what, id: r.id });
      if (!done?.ok) { b.disabled = false; return toast(done?.error || "That didn't work."); }
      lgRecordings(box);
    });
    return b;
  };
  const row = (r, sub, ...buttons) => el("div", { class: "lg-rec-row" }, el("div", { class: "lg-now-text" }, el("strong", { dir: "auto" }, r.title), el("span", { class: "vd-dim", dir: "auto" }, sub)), ...buttons);
  const part = (title, rows) => (rows.length ? [el("h2", { class: "lg-part" }, title), ...rows] : []);
  const q = iptv.q, by = (list) => (q ? list.filter((r) => `${r.title} ${r.channel}`.toLowerCase().includes(q)) : list);
  const parts = [...part("Recording now", by(got.waiting.filter((r) => r.on)).map((r) => row(r, `${r.channel}, until ${lgTime(Date.parse(r.stop) / 1000)}`, act("Stop and keep", "stop", r)))),
    ...part("Coming up", by(got.waiting.filter((r) => !r.on)).map((r) => row(r, `${r.channel}, ${when(r)} to ${lgTime(Date.parse(r.stop) / 1000)}`, act("Don't record", "cancel", r)))),
    ...part("Recorded", by(got.done).map((r) => {
      const watch = el("button", { type: "button", class: "mu-button primary" }, "Watch");
      watch.addEventListener("click", () => lgWatch(r));
      return menuOn(row(r, [r.channel, when(r), r.seconds ? ytLong(r.seconds) : "", r.bytes ? bytes(r.bytes) : ""].filter(Boolean).join(", "), r.plays ? watch : act("Make it playable", "convert", r), act("Delete", "delete", r, `Delete ${r.title}?`)), () => lgRecordingMenu(r));
    })),
    ...part("Didn't work", by(got.failed).map((r) => row(r, `${r.channel}, ${when(r)}${r.why ? `. ${r.why}` : ""}`, act("Clear", "forget", r))))];
  box.replaceChildren(lgHead("Recordings", got.space.total ? el("span", { class: "vd-dim" }, `${bytes(got.space.free)} free`) : ""),
    ...(parts.length ? parts : [el("p", { class: "vd-dim" }, q ? "No recording by that name." : "None yet. Click a program in the TV guide, or Record under a channel that plays.")]));
}

// A recording plays where a channel does, and can be wound back and forth.
function lgWatch(r) {
  const c = { id: `rec-${r.id}`, name: r.title, group: `${r.channel}, recorded` };
  const { video, say } = ltStage(c, [c]);
  video.addEventListener("error", () => { if (iptv.playing?.c === c) say.textContent = `${c.name} won't play here.`; });
  video.src = `/api/iptv/recording?id=${r.id}`;
}

// ---------------------------------------------------------- connecting it

function lgCard(about) {
  const go = el("button", { type: "button", class: "mu-button primary" }, "Connect ViniPlay");
  go.addEventListener("click", () => ltConnect());
  return el("div", { class: "vd-connect" }, el("p", {}, `${about} It's in the App Store. Make your account there, connect it here with that login, and then add your playlists and TV guides here. Until then, Live TV plays your own playlists.`), el("div", { class: "ct-add-row" }, go));
}

function ltConnect() {
  const user = el("input", { class: "field-input wide-input", type: "text", placeholder: "User name", autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": "User name in ViniPlay" });
  const password = el("input", { class: "field-input wide-input", type: "password", placeholder: "Password", autocomplete: "off", "aria-label": "Password in ViniPlay" });
  const connect = async (error) => {
    const got = await ltPost("viniplay", { user: user.value.trim(), password: password.value });
    if (!got?.ok) { error.textContent = got?.error || "That didn't work."; return; }
    closeModal();
    toast("ViniPlay is connected.");
    iptv.guide = {};
    if (iptv.built) { iptv.view = { kind: iptv.view.kind === "playlists" ? "all" : iptv.view.kind }; ltLoad(true); }
  };
  lgDialog("Connect ViniPlay", "Your login there. It stays on this machine. ViniPlay itself keeps passwords readable, so take one you use nowhere else.", [user, password], [["Connect", connect]]);
  password.addEventListener("keydown", (e) => { if (e.key === "Enter") password.closest(".dialog").querySelector(".button-primary").click(); });
  user.focus();
}

// On the Playlists page: its state, and connecting or disconnecting it.
function lgConnection() {
  if (!iptv.vini) return lgCard("With ViniPlay, Live TV has a TV guide and recordings.");
  const off = el("button", { type: "button", class: "mu-button secondary" }, "Disconnect");
  off.addEventListener("click", async () => { const got = await ltPost("viniplay", {}); if (got?.error && got.configured) return toast(got.error); iptv.on = {}; iptv.guide = {}; ltLoad(true); });
  return el("div", { class: "vd-connect" }, el("p", {}, "ViniPlay is connected. What you add and remove here is kept in it."), el("div", { class: "ct-add-row" }, off));
}
