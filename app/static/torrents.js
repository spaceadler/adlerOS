// Torrents: what's in qBittorrent. The list with how far each is, by state,
// category and tag, adding by a link or a .torrent file, and the speeds. One
// torrent's page and what can be done to it are in torrents-one.js.
// Uses $, el, svg, api, toast, bytes, duration, openWindow, closeWindow, toggleWindow,
// registerWindow, isOpen, openMenu, menuOn, confirmDialog, lkGet, storeHas, serviceApp,
// winLoad, winSave, computerName, gtButton, gtMore, gtDialog, LB_ICONS, qbMenu, qbOne.
"use strict";

const QB_SHOWN = [["all", "All", () => true], ["downloading", "Downloading", (t) => !t.done && !t.stopped], ["done", "Done", (t) => t.done], ["paused", "Paused", (t) => t.stopped]];
const QB_SORTS = [["added", "Newest first", (a, b) => b.added - a.added], ["name", "By name", (a, b) => a.name.localeCompare(b.name, undefined, { numeric: true })], ["progress", "Least done first", (a, b) => a.progress - b.progress], ["size", "Biggest first", (a, b) => b.size - a.size],
  ["speed", "Fastest first", (a, b) => b.down + b.up - a.down - a.up], ["eta", "Soonest done first", (a, b) => (a.eta ?? Infinity) - (b.eta ?? Infinity) || 0], ["ratio", "Highest ratio first", (a, b) => b.ratio - a.ratio], ["queue", "In the queue's order", (a, b) => (a.queue || Infinity) - (b.queue || Infinity) || 0]];
const QB_STATES = { downloading: "Downloading", metadata: "Looking for its details", stalled: "Waiting for someone who has it", queued: "In the queue", checking: "Checking its files", moving: "Moving its files", paused: "Paused", finished: "Done", seeding: "Done, sharing", error: "It ran into an error", missing: "Its files are missing", other: "Unknown" };
const QB_EVERY = 2500;
// at: the torrent whose page is open, "" for the list. fresh: what puts new numbers on the page there is.
const qb = { built: false, status: null, all: null, at: "", show: "all", category: null, tag: null, q: "", ask: 0, busy: false, fails: 0, fresh: null };

function openTorrents({ id = "" } = {}) {
  qbBuild();
  qb.at = id;
  openWindow("torrents");
  qbLoad();
}
function closeTorrents() { closeWindow("torrents"); }
function toggleTorrents() { toggleWindow("torrents", openTorrents); }

function qbBuild() {
  if (qb.built) return;
  qb.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Torrents" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeTorrents);
  const page = el("section", { id: "torrents", class: "sheet music-app today-app torrents-app", "aria-label": "Torrents", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "qb-main", tabindex: "-1" }));
  const fits = (e) => qb.status?.ok && ["Files", "text/uri-list"].some((t) => e.dataTransfer?.types.includes(t));
  page.addEventListener("dragover", (e) => { if (fits(e)) { e.preventDefault(); page.classList.add("qb-drop"); } });
  page.addEventListener("dragleave", (e) => { if (!page.contains(e.relatedTarget)) page.classList.remove("qb-drop"); });
  page.addEventListener("drop", (e) => {
    page.classList.remove("qb-drop");
    if (!fits(e)) return;
    e.preventDefault();
    const files = [...e.dataTransfer.files], torrents = files.filter((f) => /\.torrent$/i.test(f.name)), link = e.dataTransfer.getData("text/uri-list");
    if (torrents.length || link) qbAdd({ files: torrents, link: torrents.length ? "" : link }); else toast("Only .torrent files go in here.");
  });
  document.body.insertBefore(page, $("modal"));
  registerWindow("torrents", { title: "Torrents", close: closeTorrents, hide: closeTorrents, dock: "torrents", size: [1000, 780] });
  setInterval(() => { if (isOpen("torrents") && !document.hidden && qb.fresh) qbTick(); }, QB_EVERY);
}

// ------------------------------------------------------------ asking, going

async function qbPost(path, what) {
  return api(`/api/torrents/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
}
// True once it's done. error: where to say why not, in a dialog.
async function qbChange(what, error = null) {
  const { status, body } = await qbPost("change", what);
  if (status !== 200) {
    const why = body?.error || "adlerOS's server didn't answer.";
    if (error) error.textContent = why; else toast(why);
    return false;
  }
  qbTick();
  setTimeout(qbTick, 900); // qBittorrent takes a moment to act on some
  return true;
}
function qbGo(id) { qb.at = id; qbLoad(); }
const qbSpeed = (n) => `${bytes(n)}/s`;
const qbLeft = (s) => (s < 60 ? "under a minute" : duration(s));

// New numbers on the page that's there, which stays as it is otherwise.
async function qbTick() {
  if (qb.busy || !qb.fresh) return;
  const { fresh, ask } = qb;
  qb.busy = true;
  try {
    const got = await qbAsk();
    qb.fails = 0;
    if (qb.fresh === fresh && ask === qb.ask) fresh(got);
  } catch {
    if (ask === qb.ask && (qb.at || ++qb.fails > 2)) { qb.fails = 0; qbLoad(); } // one missed answer in the list isn't worth a word
  } finally { qb.busy = false; }
}
const qbAsk = () => lkGet(qb.at ? `/api/torrents/one?id=${qb.at}` : "/api/torrents");

async function qbLoad() {
  const main = $("qb-main"), ask = ++qb.ask;
  qb.fresh = null;
  if (!main.childElementCount) main.replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  try {
    if (!qb.status?.ok) qb.status = await lkGet("/api/torrents/status");
    if (ask !== qb.ask) return;
    if (!qb.status.ok) return main.replaceChildren(...qbEmpty());
    if (qb.at) qb.all ||= await lkGet("/api/torrents"); // its categories and tags
    const got = await qbAsk();
    if (ask !== qb.ask) return;
    const [nodes, fresh] = qb.at ? qbOne(got) : qbList();
    main.replaceChildren(...nodes);
    main.scrollTop = 0;
    qb.fresh = fresh;
    fresh(got);
  } catch (e) {
    if (ask !== qb.ask) return;
    const gone = qb.at;
    Object.assign(qb, { status: null, at: "" });
    main.replaceChildren(qbTop("Torrents", ""), el("p", { class: "td-none" }, e.message), gtButton(gone ? "All torrents" : "Try again", qbLoad));
  }
}

const qbTop = (title, small, ...buttons) => el("header", { class: "td-head" }, el("div", {}, small instanceof Node ? small : el("p", {}, small), el("h1", { dir: "auto" }, title)), ...buttons);

function qbEmpty() {
  const { error, url } = qb.status, absent = error === "noapp";
  const says = { noapp: `Torrents shows what's in qBittorrent.${storeHas("qbittorrent") ? " Install it from the App Store, or connect one that's somewhere else." : " It isn't among your apps here, so connect it with its address."}`,
    nologin: "qBittorrent is installed. With your login there, Torrents shows your downloads and adds new ones.",
    refused: "qBittorrent refused the login. adlerOS won't try it again by itself, since qBittorrent locks out whoever gets it wrong a few times.",
    banned: "qBittorrent has locked adlerOS out for a while, after too many wrong passwords. It lets it in again after an hour, or once qBittorrent is restarted.",
    unreachable: `Nothing answers at ${url}. Is qBittorrent running?` }[error] || `qBittorrent isn't working as it should. ${error}.`;
  const retry = async () => { if (["refused", "banned"].includes(error)) await qbPost("again", {}); qb.status = null; qbLoad(); };
  return [qbTop("Torrents", ""), el("div", { class: "td-part wr-empty" }, el("p", {}, says), gtButton(["refused", "banned"].includes(error) ? "Give the login again" : "Connect qBittorrent", qbConnect), error === "nologin" ? "" : gtButton(absent ? "Look again" : "Try again", retry))];
}

// ---------------------------------------------------------------- the list

function qbSays(t) {
  const part = !t.done && t.state !== "metadata" ? `${Math.floor(t.progress * 100)}% of ${bytes(t.size)}` : t.size ? bytes(t.size) : "";
  return [QB_STATES[t.state], part, t.eta !== null && t.state === "downloading" && `${qbLeft(t.eta)} left`, t.category, ...t.tags].filter(Boolean).join(" · ");
}
const qbRates = (t) => [t.down && `↓ ${qbSpeed(t.down)}`, t.up && `↑ ${qbSpeed(t.up)}`].filter(Boolean).join("  ");
function qbBar() {
  const fill = el("i"), bar = el("span", { class: "qb-bar", "aria-hidden": "true" }, fill);
  return [bar, (t) => { fill.style.width = `${t.progress * 100}%`; bar.dataset.state = ["error", "missing"].includes(t.state) ? "bad" : t.stopped && !t.done ? "paused" : t.done ? "done" : ""; }];
}
function qbRow(first) {
  let t = first;
  const name = el("b", { dir: "auto" }), says = el("small", { dir: "auto" }), side = el("span", { class: "td-side" }), [bar, fill] = qbBar();
  const node = el("button", { type: "button", class: "td-line qb-row" }, el("span", { class: "td-words" }, name, bar, says), side);
  node.addEventListener("click", () => qbGo(t.id));
  menuOn(node, () => [{ label: "Open", run: () => qbGo(t.id) }, ...qbMenu(t)]);
  const set = (now) => {
    t = now;
    fill(t);
    for (const [part, text] of [[name, t.name], [says, qbSays(t)], [side, qbRates(t)]]) if (part.textContent !== text) part.textContent = text;
  };
  return { node, set };
}

const qbSorted = () => QB_SORTS.find(([id]) => id === winLoad("adleros.torrents", {}).sort) || QB_SORTS[0];
function qbList() {
  const rows = new Map(), box = el("div", { class: "td-part gt-rows" }), none = el("p", { class: "td-none" }), rate = el("p", { class: "qb-rate" }), groups = el("div", { class: "lp-chips qb-groups" });
  const draw = () => {
    const { torrents, categories, tags } = qb.all, word = qb.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
    if (qb.category && !categories.some((c) => c.name === qb.category)) qb.category = null;
    if (qb.tag && !tags.includes(qb.tag)) qb.tag = null;
    const mine = torrents.filter((t) => (qb.category === null || t.category === qb.category) && (!qb.tag || t.tags.includes(qb.tag)) && word.every((w) => t.name.toLowerCase().includes(w)));
    for (const b of shown.children) {
      const [id, label, fits] = QB_SHOWN.find(([x]) => x === b.dataset.id);
      b.textContent = `${label} ${mine.filter(fits).length}`;
      b.setAttribute("aria-pressed", String(id === qb.show));
    }
    const found = mine.filter(QB_SHOWN.find(([id]) => id === qb.show)[2]).sort(qbSorted()[2]), ids = new Set(found.map((t) => t.id));
    for (const [id, r] of rows) if (!ids.has(id)) { r.node.remove(); rows.delete(id); }
    found.forEach((t, i) => {
      if (!rows.has(t.id)) rows.set(t.id, qbRow(t));
      const r = rows.get(t.id);
      r.set(t);
      if (box.children[i] !== r.node) box.insertBefore(r.node, box.children[i] || null);
    });
    box.hidden = !found.length;
    none.hidden = Boolean(found.length);
    none.textContent = torrents.length ? "None like that." : "Nothing here yet. Add a magnet link or a .torrent file, or drop one in.";
    qbGroups(groups, draw);
  };
  const shown = el("div", { class: "lp-views gt-states", role: "group", "aria-label": "Show" }, ...QB_SHOWN.map(([id]) => { const b = gtButton("", () => { qb.show = id; draw(); }, ""); b.dataset.id = id; return b; }));
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: "Search your torrents", "aria-label": "Search your torrents", spellcheck: "false", value: qb.q });
  find.addEventListener("input", () => { qb.q = find.value; draw(); });
  const sort = el("select", { class: "field-input gt-branch", "aria-label": "Sort" }, ...QB_SORTS.map(([id, label]) => el("option", { value: id, ...(id === qbSorted()[0] ? { selected: "" } : {}) }, label)));
  sort.addEventListener("change", () => { winSave("adleros.torrents", { sort: sort.value }); draw(); });
  const slow = gtButton("Slow mode", () => qbChange({ do: "slow", on: !qb.all.speed.slow }), "chip-button gt-only");
  slow.title = "Uses the lower speed limits set in qBittorrent";
  const fresh = (got) => {
    qb.all = got;
    const s = got.speed;
    rate.textContent = [`↓ ${qbSpeed(s.down)}${s.downLimit ? ` of ${qbSpeed(s.downLimit)}` : ""}`, `↑ ${qbSpeed(s.up)}${s.upLimit ? ` of ${qbSpeed(s.upLimit)}` : ""}`, Number.isFinite(s.free) && `${bytes(s.free)} free`].filter(Boolean).join("  ·  ");
    slow.setAttribute("aria-pressed", String(s.slow));
    draw();
  };
  const head = qbTop("Torrents", rate, gtButton("Add", () => qbAdd()), slow, gtMore(qbMore));
  return [[head, el("div", { class: "gt-find" }, find, sort, shown), groups, box, none], fresh];
}

// Categories and tags to look at, each with a menu. Only drawn again when they changed.
function qbGroups(box, draw) {
  const { torrents, categories, tags } = qb.all, key = JSON.stringify([categories, tags, qb.category, qb.tag, torrents.map((t) => [t.category, t.tags])]);
  if (box.dataset.key === key) return;
  box.dataset.key = key;
  const chip = (label, on, turn, n, drop) => {
    const b = gtButton(`${label} ${n}`, () => { turn(!on); draw(); }, "");
    b.setAttribute("aria-current", String(on));
    return drop ? menuOn(b, () => [{ label: on ? "Show all" : "Show only these", run: () => { turn(!on); draw(); } }, drop]) : b;
  };
  const gone = (what, name) => ({ label: `Delete the ${what}…`, destructive: true, run: async () => { if (await confirmDialog({ title: `Delete the ${what} ${name}?`, body: "The torrents that have it stay, without it.", button: "Delete", destructive: true })) qbChange({ do: `drop-${what}`, name }); } });
  const loose = torrents.filter((t) => !t.category).length;
  box.replaceChildren(...categories.map((c) => chip(c.name, qb.category === c.name, (on) => { qb.category = on ? c.name : null; }, torrents.filter((t) => t.category === c.name).length, gone("category", c.name))),
    ...(categories.length && loose ? [chip("No category", qb.category === "", (on) => { qb.category = on ? "" : null; }, loose)] : []),
    ...tags.map((x) => chip(`#${x}`, qb.tag === x, (on) => { qb.tag = on ? x : null; }, torrents.filter((t) => t.tags.includes(x)).length, gone("tag", x))));
  box.hidden = !box.childElementCount;
}

function qbMore() {
  const at = serviceApp("qbittorrent")?.url || qb.status?.url;
  return [{ label: "Pause all", run: () => qbChange({ do: "pause", all: true }) }, { label: "Resume all", run: () => qbChange({ do: "resume", all: true }) }, { label: "Speed limits…", run: qbSpeedDialog }, { label: "Where the downloads are…", run: qbPlaceDialog },
    /^https?:/.test(at || "") && { label: "Open qBittorrent", run: () => window.open(at, "_blank", "noopener,noreferrer") },
    { label: "Disconnect qBittorrent…", run: async () => { if (await confirmDialog({ title: "Disconnect qBittorrent?", body: "adlerOS forgets your login there. qBittorrent goes on as it is.", button: "Disconnect" })) { await qbPost("connect", {}); Object.assign(qb, { status: null, at: "" }); qbLoad(); } } }];
}

// ---------------------------------------------------------------- dialogs

const qbField = (label, input) => el("label", { class: "qb-field" }, el("span", {}, label), input);
const qbInput = (more) => el("input", { class: "field-input wide-input", type: "text", autocomplete: "off", spellcheck: "false", ...more });
// Speeds are written in KB/s, and empty is no limit.
const qbLimit = (n, label) => qbInput({ type: "number", min: "0", max: "2000000", step: "1", placeholder: "No limit", value: n ? String(Math.round(n / 1024)) : "", "aria-label": label });
const qbLimitOf = (input) => Math.max(0, Math.round(Number(input.value) || 0)) * 1024;
const qbNames = (id, names) => el("datalist", { id }, ...[...new Set(names.filter(Boolean))].map((n) => el("option", { value: n })));

function qbSpeedDialog() {
  const s = qb.all.speed, down = qbLimit(s.downLimit, "Download, in KB/s"), up = qbLimit(s.upLimit, "Upload, in KB/s");
  gtDialog("Speed limits", s.slow ? "For all torrents together. Slow mode is on, so these are slow mode's own limits." : "For all torrents together.", [qbField("Download, in KB/s", down), qbField("Upload, in KB/s", up)], "Save", (error) => qbChange({ do: "speed", down: qbLimitOf(down), up: qbLimitOf(up) }, error));
  down.focus();
}

function qbPlaceDialog() {
  const folder = qbInput({ placeholder: "/user/Downloads", "aria-label": "Folder", value: qb.status.place || "" });
  gtDialog("Where the downloads are", `qBittorrent keeps them in ${qb.status.folder}, as it sees it. Say which folder of ${computerName()} that is, so a finished one can be opened there. Left empty, adlerOS looks for a folder of the same name.`, [folder], "Save", async (error) => {
    if (!await qbChange({ do: "place", folder: folder.value.trim() }, error)) return false;
    qb.status.place = folder.value.trim();
    return true;
  });
}

const qbRead = (file) => new Promise((done) => { const r = new FileReader(); r.onload = () => done(String(r.result).split(",")[1] || ""); r.onerror = () => done(""); r.readAsDataURL(file); });
// files: .torrent files to begin with. link: one that was dropped.
function qbAdd({ files = [], link = "" } = {}) {
  let chosen = files;
  const links = el("textarea", { class: "field-input gt-words", rows: "3", placeholder: "Magnet links or addresses, one a line", "aria-label": "Magnet links or addresses", spellcheck: "false" }), pick = el("input", { type: "file", accept: ".torrent,application/x-bittorrent", multiple: "", hidden: "" }), names = el("p", { class: "gt-note", dir: "auto" });
  links.value = link;
  const show = () => { names.textContent = chosen.map((f) => f.name).join(", "); };
  pick.addEventListener("change", () => { chosen = [...pick.files]; show(); });
  show();
  const folder = qbInput({ placeholder: qb.status.folder, "aria-label": "Folder, as qBittorrent sees it", list: "qb-folders" }), category = qbInput({ placeholder: "None", "aria-label": "Category", list: "qb-categories", maxlength: "100", value: qb.category || "" }), paused = el("input", { type: "checkbox" });
  gtDialog("Add torrents", "", [links, el("div", { class: "qb-pick" }, gtButton("Choose .torrent files", () => pick.click()), pick, names), qbField("Folder", folder), qbField("Category", category), el("label", { class: "qb-check" }, paused, "Add it paused"),
    qbNames("qb-folders", [qb.status.folder, ...qb.all.categories.map((c) => c.folder), ...qb.all.torrents.map((t) => t.folder)]), qbNames("qb-categories", qb.all.categories.map((c) => c.name))], "Add", async (error) => {
    const each = [...links.value.split(/\s+/).filter(Boolean).map((x) => ({ link: x })), ...chosen.map((f) => ({ f }))], more = { folder: folder.value.trim(), category: category.value.trim(), paused: paused.checked };
    if (!each.length) { error.textContent = "Give it a link or a file first."; return false; }
    let had = 0;
    const failed = [];
    for (const x of each) {
      const { status, body } = x.f?.size > 10 * 1024 * 1024 ? { body: { error: "That's too big for a .torrent file." } } : await qbPost("add", { ...more, ...(x.f ? { file: await qbRead(x.f) || "-" } : { link: x.link }) });
      if (status === 200) had += body.had; else failed.push([x, body?.error || "adlerOS's server didn't answer."]);
    }
    const added = each.length - failed.length - had;
    if (added) toast(added === 1 ? "Added." : `${added} added.`); else if (had) toast(had === 1 ? "It's in your list already." : "They're in your list already.");
    qbTick();
    setTimeout(qbTick, 900);
    if (!failed.length) return true;
    // Only what didn't work stays, to be put right.
    links.value = failed.filter(([x]) => x.link).map(([x]) => x.link).join("\n");
    chosen = failed.filter(([x]) => x.f).map(([x]) => x.f);
    show();
    error.textContent = [...new Set(failed.map(([, why]) => why))].join(" ");
    return false;
  });
}

async function qbConnect() {
  const now = await lkGet("/api/torrents/status").catch(() => ({}));
  const url = qbInput({ type: "url", placeholder: "http://…:8080", "aria-label": "qBittorrent's address", value: now.given ? now.url : "" }), user = qbInput({ placeholder: "User", "aria-label": "User" }), password = qbInput({ type: "password", placeholder: "Password", "aria-label": "Password" });
  gtDialog("Connect qBittorrent", "Your login for qBittorrent's own page. A new one is called admin, and its first password is in its logs. adlerOS keeps it on your server and doesn't show it again.", now.url && !now.given ? [user, password] : [url, user, password], "Connect", async (error) => {
    if (!user.value.trim() || !password.value) { error.textContent = "It takes both, the user and the password."; return false; }
    const { status, body } = await qbPost("connect", { url: url.value.trim(), user: user.value.trim(), password: password.value });
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return false; }
    toast("qBittorrent is connected.");
    qb.status = null;
    if (isOpen("torrents")) qbLoad();
    return true;
  });
}
