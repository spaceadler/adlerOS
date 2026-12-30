// Live TV's playlists and TV guides, once ViniPlay is connected: they go into
// ViniPlay from here (features/iptv_sources.py), with how each one is doing, so
// its own page isn't needed. Without it, iptv.js keeps your playlists itself.
// Uses el, svg, api, toast, confirmDialog, isOpen, iptv, ltGet, ltPost, ltLoad,
// lgConnection, moMany, LT_FREE, LT_ICONS.
"use strict";

const LS_KINDS = { link: "Playlist", xtream: "Xtream login", epg: "TV guide" };
const ls = { kind: "link", ask: 0, guide: "", busy: false }; // guide: one a playlist named, to offer

async function lsPage(box) {
  const ask = ++ls.ask, body = el("div", {}, el("p", { class: "vd-dim" }, "Asking ViniPlay…"));
  box.replaceChildren(el("header", { class: "mu-head" }, el("div", {}, el("h1", {}, "Playlists and guides"))), body, lgConnection());
  const here = () => ask === ls.ask && body.isConnected && iptv.view.kind === "playlists";
  const draw = (got) => { if (here()) { body.replaceChildren(...lsDraw(got, draw)); if (got.working) setTimeout(look, 3000); } };
  // While ViniPlay reads them: how far it is, and the new channels once it's done.
  const look = async () => {
    if (!here()) return;
    const typing = body.contains(document.activeElement) && document.activeElement.matches("input"), got = await ltGet("sources").catch((e) => ({ failed: e.message }));
    if (!here()) return;
    if (got.failed) return void body.replaceChildren(el("p", { class: "vd-dim" }, got.failed));
    if (got.working && typing) return void setTimeout(look, 3000); // not under your fingers
    if (!got.working && ls.busy) { ls.busy = false; iptv.guide = {}; toast(got.error || `${moMany(got.channels, "channel")}, ${got.guided.toLocaleString()} with a guide.`); await ltLoad(); return; }
    draw(got);
  };
  await look();
}

function lsDraw(got, draw) {
  if (got.working) ls.busy = true;
  const send = async (what, button) => {
    button.disabled = true;
    const said = await ltPost("sources", what);
    button.disabled = false;
    if (!said?.sources) { toast(said?.error || "That didn't work."); return null; }
    if (said.guide) ls.guide = said.guide;
    if (said.failed?.length) toast(said.failed.join(" "));
    draw(said);
    return said;
  };
  const row = (s) => {
    const x = el("button", { type: "button", class: "ct-x", "aria-label": `Remove ${s.name}` }, svg(LT_ICONS.close));
    x.addEventListener("click", async () => { if (await confirmDialog({ title: `Remove ${s.name}?`, body: s.kind === "m3u" ? "Its channels go from Live TV and from ViniPlay." : "Its programs go from the TV guide.", button: "Remove", destructive: true })) send({ do: "remove", kind: s.kind, id: s.id }, x); });
    return el("div", { class: `lt-source${s.failed ? " failed" : ""}` }, el("div", {}, el("b", { dir: "auto" }, s.name), el("small", {}, s.where), el("small", { class: "says" }, s.with ? "Comes with your Xtream login" : s.failed || s.ok ? s.says : "Not read yet")), s.with ? "" : x);
  };
  const list = (kind, none) => { const some = got.sources.filter((s) => s.kind === kind); return some.length ? some.map(row) : [el("p", { class: "vd-dim" }, none)]; };
  const again = el("button", { type: "button", class: "mu-button secondary", ...(got.working ? { disabled: "" } : {}) }, "Read them again");
  again.addEventListener("click", () => send({ do: "again" }, again));
  const state = got.working ? `ViniPlay is reading them. With a big guide that takes a few minutes, and you can close this.${got.waiting.length ? ` Next: ${got.waiting.filter(Boolean).join(", ") || "what you removed"}.` : ""}` : got.error || (got.channels ? `${moMany(got.channels, "channel")}, ${got.guided ? `${got.guided.toLocaleString()} of them with a guide` : "none with a guide yet"}.` : "Nothing in ViniPlay yet.");
  const move = el("button", { type: "button", class: "mu-button primary" }, "Move them to ViniPlay"), use = el("button", { type: "button", class: "mu-button secondary" }, "Add that guide");
  move.addEventListener("click", () => send({ do: "move" }, move));
  use.addEventListener("click", async () => { if (await send({ do: "add", kind: "epg", url: ls.guide }, use)) ls.guide = ""; });
  return [
    ...(got.own ? [el("div", { class: "vd-connect" }, el("p", {}, `${moMany(got.own, "playlist")} of yours ${got.own === 1 ? "is" : "are"} only in Live TV, where channels have no guide and can't be recorded. In ViniPlay they can. Your favorites stay.`), el("div", { class: "ct-add-row" }, move))] : []),
    el("div", { class: "vd-connect" }, el("p", { role: "status" }, state), el("h2", {}, "Playlists"), ...list("m3u", "None yet."), el("h2", {}, "TV guides"), ...list("epg", "None yet. Without one, channels play but the TV guide stays empty."),
      ls.guide ? el("div", { class: "ct-add-row" }, el("span", { class: "vd-dim" }, `Your playlist names a guide, at ${new URL(ls.guide).hostname}. It may know only some of the channels.`), use) : "", el("div", { class: "ct-add-row" }, again)),
    lsAdd(send)];
}

function lsAdd(send) {
  const input = (placeholder, more = {}) => el("input", { class: "field-input", type: "text", placeholder, "aria-label": placeholder, spellcheck: "false", autocapitalize: "off", autocomplete: "off", ...more });
  const fields = el("form", { class: "lt-add" }), says = el("p", { class: "vd-dim" });
  const kinds = el("div", { class: "lp-views", role: "group", "aria-label": "What to add" }, ...Object.entries(LS_KINDS).map(([id, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(id === ls.kind) }, name);
    b.addEventListener("click", () => { ls.kind = id; for (const x of kinds.children) x.setAttribute("aria-pressed", String(x === b)); draw(); });
    return b;
  }));
  const name = input("Name (optional)", { maxlength: "60" }), url = input("", { inputmode: "url" });
  const server = input("Server, http://…", { inputmode: "url" }), user = input("User name"), password = input("Password", { type: "password", autocomplete: "new-password" }), go = el("button", { type: "submit", class: "mu-button primary" }, svg(LT_ICONS.plus), "Add");
  const draw = () => {
    url.placeholder = ls.kind === "epg" ? "https://… .xml or .xml.gz, or /user/… in your storage" : "https://… .m3u, or /user/… .m3u in your storage";
    url.setAttribute("aria-label", ls.kind === "epg" ? "The guide's address" : "The playlist's address");
    fields.replaceChildren(name, ...(ls.kind === "xtream" ? [server, user, password] : [url]), go);
    says.textContent = { link: "The M3U address your provider gives you, or a .m3u file in your storage.", xtream: "The server, user name and password your provider gives you. The TV guide comes with it.", epg: "An XMLTV address, which providers often call EPG. It has to name the channels the way your playlist does. ViniPlay reads it again every day." }[ls.kind];
  };
  fields.addEventListener("submit", (e) => {
    e.preventDefault();
    const empty = (ls.kind === "xtream" ? [server, user, password] : [url]).find((i) => !i.value.trim());
    if (empty) return empty.focus();
    send(ls.kind === "xtream" ? { do: "add", kind: "xtream", name: name.value, server: server.value, user: user.value, password: password.value } : { do: "add", kind: ls.kind === "epg" ? "epg" : "m3u", name: name.value, url: url.value }, go);
  });
  const country = input("ch", { class: "field-input lt-cc", maxlength: "2", "aria-label": "Country code (two letters)" }), free = el("button", { type: "button", class: "mu-button secondary" }, "Add free channels");
  free.addEventListener("click", () => {
    const cc = country.value.trim().toLowerCase();
    if (!/^[a-z]{2}$/.test(cc)) return toast("A country's two letters: ch, de, us…");
    send({ do: "add", kind: "m3u", name: `Free (${cc.toUpperCase()})`, url: `${LT_FREE}${cc}.m3u` }, free);
  });
  draw();
  return el("div", { class: "vd-connect" }, el("h2", {}, "Add"), kinds, fields, says, el("p", { class: "vd-dim" }, "Or iptv-org's free, legal channels for a country (its two letters). They come without a guide:"), el("div", { class: "ct-add" }, country, free));
}
