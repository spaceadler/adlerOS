// Links: everything you've linked across your apps (links.js), on one page.
// Map: things as dots, joined by their links. List: each thing with what it's
// linked to. Numbers: how much there is, what goes with what, what most is
// linked to, and events coming up that nothing is linked to yet.
// Uses $, el, svg, api, toast, openMenu, confirmDialog, openModal, closeModal,
// links.js, mdGraph, bigEvents, calGoTo, tdLine, winLoad, winSave,
// registerWindow, openWindow, closeWindow, toggleWindow.
"use strict";

const LP_ICONS = { close: ["M18 6 6 18", "M6 6l12 12"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
// One colour a kind, always the same one. The chips say which is which.
const LP_COLOURS = { event: "#338ced", person: "#e76624", photo: "#00a888", document: "#d28e05", file: "#e24d8b", task: "#0aac23", note: "#9887ef", mail: "#eb6263" };
const LP_MANY = { event: "Events", person: "Contacts", photo: "Photos", document: "Documents", file: "Files", task: "Tasks", note: "Notes", mail: "Emails" };
const LP_VIEWS = { map: "Map", list: "List", numbers: "Numbers" };
const lp = { links: [], things: new Map(), off: new Set(), view: "map", q: "", graph: null, built: false };
const lpKey = (t) => `${t.kind}|${t.key}`;

function openLinks() {
  lpBuild();
  openWindow("links");
  lpLoad();
}
function toggleLinks() { toggleWindow("links", openLinks); }
function closeLinks() { lp.graph?.stop(); lp.graph = null; closeWindow("links"); }

function lpBuild() {
  if (lp.built) return;
  lp.built = true;
  const kept = winLoad("adleros.links", {});
  lp.view = LP_VIEWS[kept.view] ? kept.view : "map";
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Links" }, svg(LP_ICONS.close));
  close.addEventListener("click", closeLinks);
  document.body.insertBefore(el("section", { id: "links", class: "sheet music-app links-app", "aria-label": "Links", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("main", { class: "td-main lp-main", id: "lp-main", tabindex: "-1" })), $("modal"));
  registerWindow("links", { title: "Links", close: closeLinks, hide: closeLinks, dock: "links", size: [980, 720] });
}

async function lpLoad() {
  try { lp.links = (await lkGet("/api/links/all")).links; }
  catch (e) { $("lp-main").replaceChildren(el("p", { class: "td-none" }, e.message)); return; }
  lp.things = new Map();
  for (const l of lp.links) for (const [me, other] of [[l.a, l.b], [l.b, l.a]]) {
    const at = lp.things.get(lpKey(me)) || { ...me, to: [] };
    at.to.push({ ...other, link: l.id });
    lp.things.set(lpKey(me), at);
  }
  lpDraw();
}

const lpShown = () => [...lp.things.values()].filter((t) => !lp.off.has(t.kind));

function lpDraw() {
  lp.graph?.stop();
  lp.graph = null;
  const main = $("lp-main"), body = el("div", { class: `lp-body ${lp.view}` });
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(LP_ICONS.more));
  const matched = lp.links.filter((l) => l.role === "matched").length;
  more.addEventListener("click", () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 6, [{ label: "Look again", run: lpLoad }, ...(matched ? [{ label: `Remove the ${matched} matched for you…`, destructive: true, run: () => lpUnmatch(matched) }] : [])]); });
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show as" }, ...Object.entries(LP_VIEWS).map(([id, name]) => {
    const b = el("button", { type: "button", "aria-pressed": String(lp.view === id) }, name);
    b.addEventListener("click", () => { lp.view = id; winSave("adleros.links", { view: id }); lpDraw(); });
    return b;
  }));
  const s = (n, one, many = `${one}s`) => `${n.toLocaleString()} ${n === 1 ? one : many}`;
  main.replaceChildren(el("header", { class: "td-head" }, el("div", {}, el("p", {}, `${s(lp.links.length, "link")} between ${s(lp.things.size, "thing")}`), el("h1", {}, "Links")), views, more), body);
  if (!lp.links.length) return body.replaceChildren(el("p", { class: "td-none" }, "Nothing's linked yet. Use Linked on an event, a contact, a task or a document, or Links… in the menu of a note, a file, a photo or an email."));
  if (lp.view !== "numbers") body.before(lpChips());
  ({ map: lpMap, list: lpList, numbers: lpNumbers })[lp.view](body);
}

// Which kinds are shown: a click hides one or brings it back.
function lpChips() {
  const count = {};
  for (const t of lp.things.values()) count[t.kind] = (count[t.kind] || 0) + 1;
  return el("div", { class: "lp-chips", role: "group", "aria-label": "Kinds" }, ...Object.keys(LP_COLOURS).filter((k) => count[k]).map((k) => {
    const b = el("button", { type: "button", "aria-pressed": String(!lp.off.has(k)) }, el("i", { style: `background: ${LP_COLOURS[k]}` }), `${LP_MANY[k]} ${count[k]}`);
    b.addEventListener("click", () => { if (!lp.off.delete(k)) lp.off.add(k); lpDraw(); });
    return b;
  }));
}

function lpMap(body) {
  const shown = new Set(lpShown().map(lpKey)), links = lp.links.map((l) => ({ source: lpKey(l.a), target: lpKey(l.b) })).filter((l) => shown.has(l.source) && shown.has(l.target));
  const degree = {};
  for (const l of links) for (const id of [l.source, l.target]) degree[id] = (degree[id] || 0) + 1;
  const nodes = [...shown].filter((id) => degree[id]).map((id) => ({ id, kind: lp.things.get(id).kind, label: lp.things.get(id).title || LK_KINDS[lp.things.get(id).kind].name, degree: degree[id] }));
  if (!nodes.length) return body.replaceChildren(el("p", { class: "td-none" }, "Nothing here is linked to each other. Show more kinds above."));
  const box = el("div", { class: "md-graph" });
  body.append(box);
  lp.graph = mdGraph(box, { nodes, links }, { settings: { linkDistance: 160 }, colours: LP_COLOURS, say: "Click a dot for its links", open: (id) => lpThing(lp.things.get(id)) });
}

// One thing: what it's linked to, and the way to it.
function lpThing(t) {
  if (!t) return;
  const done = el("button", { type: "button", class: "button-secondary" }, "Done"), go = el("button", { type: "button", class: "button-primary" }, "Open it");
  // The map keeps its shape, unless a link was made or taken away here.
  done.addEventListener("click", async () => { closeModal(); const now = await lkGet("/api/links/all").catch(() => null); if (now && now.links.length !== lp.links.length) lpLoad(); });
  go.addEventListener("click", () => { closeModal(); lkOpen(t); });
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Links" }, el("h2", { dir: "auto" }, t.title || LK_KINDS[t.kind].name), el("p", {}, LK_KINDS[t.kind].name),
    el("div", { class: "lp-of" }, lkSection({ kind: t.kind, key: t.key, title: t.title, at: t.at })), el("div", { class: "dialog-actions" }, done, go)));
}

function lpList(body) {
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: "Search your links", "aria-label": "Search your links", spellcheck: "false", value: lp.q });
  const list = el("div", { class: "lp-things" });
  const draw = () => {
    const words = lp.q.toLowerCase().split(/\s+/).filter(Boolean), says = (t) => words.every((w) => (t.title || "").toLowerCase().includes(w));
    const found = lpShown().map((t) => ({ t, to: t.to.filter((o) => !lp.off.has(o.kind) && (says(t) || says(o))) })).filter((x) => x.to.length)
      .sort((a, b) => says(b.t) - says(a.t) || b.to.length - a.to.length || (a.t.title || "").localeCompare(b.t.title || ""));
    list.replaceChildren(...found.slice(0, 150).map(({ t, to }) => {
      const box = el("details", { class: "td-part lp-thing", ...(words.length && found.length < 6 ? { open: "" } : {}) },
        el("summary", {}, el("img", { src: `/api/dock-icon/${LK_KINDS[t.kind].icon}`, alt: "" }), el("span", { class: "lk-words" }, el("b", { dir: "auto" }, t.title || LK_KINDS[t.kind].name), el("small", {}, LK_KINDS[t.kind].name)), el("span", { class: "td-side" }, String(to.length))));
      const fill = () => {
        if (!box.open || box.querySelector(".lk-row, .lp-open")) return;
        const open = el("button", { type: "button", class: "lk-add lp-open" }, "Open it");
        open.addEventListener("click", () => lkOpen(t));
        box.append(...to.map((o) => lkRow(o, { run: () => lkOpen(o), remove: async () => { if (await lkSend({ do: "remove", id: o.link })) lpLoad(); } })), open);
      };
      box.addEventListener("toggle", fill);
      fill();
      return box;
    }), found.length > 150 ? el("p", { class: "td-none" }, `And ${found.length - 150} more. Search to narrow it down.`) : found.length ? "" : el("p", { class: "td-none" }, "Nothing found."));
  };
  find.addEventListener("input", () => { lp.q = find.value.trim(); draw(); });
  body.append(find, list);
  draw();
}

function lpNumbers(body) {
  const card = (title, ...inside) => el("section", { class: "td-part lp-card" }, el("h2", {}, title), ...inside);
  const things = [...lp.things.values()], pairs = {};
  for (const l of lp.links) { const [a, b] = [l.a.kind, l.b.kind].sort((x, y) => Object.keys(LP_COLOURS).indexOf(x) - Object.keys(LP_COLOURS).indexOf(y)); pairs[`${a} ${b}`] = (pairs[`${a} ${b}`] || 0) + 1; }
  const week = Date.now() / 1000 - 7 * 86400, made = (l) => new Date(String(l.made).replace(/(\d\d)(\d\d)$/, "$1:$2")).getTime() / 1000;
  const tile = (n, about) => el("div", { class: "lp-tile" }, el("b", {}, n.toLocaleString()), el("span", {}, about));
  // Bars: one measure, so one colour, with its number beside it.
  const bars = (rows) => { const top = Math.max(...rows.map((r) => r[1])); return el("div", { class: "lp-bars" }, ...rows.map(([name, n, run]) => { const row = el(run ? "button" : "div", { class: "lp-bar", ...(run ? { type: "button" } : {}) }, el("span", { dir: "auto" }, name), el("i", {}, el("i", { style: `width: ${(n / top) * 100}%` })), el("b", {}, String(n))); if (run) row.addEventListener("click", run); return row; })); };
  const most = things.sort((a, b) => b.to.length - a.to.length).slice(0, 10), kinds = Object.entries(pairs).sort((a, b) => b[1] - a[1]).slice(0, 10);
  const soon = card("Coming up, with nothing linked", el("p", { class: "td-none" }, "Looking…"));
  body.append(el("div", { class: "lp-tiles" }, tile(lp.links.length, "links"), tile(things.length, "things linked"), tile(lp.links.filter((l) => made(l) > week).length, "new in 7 days"), tile(lp.links.filter((l) => l.role === "matched").length, "matched for you")),
    el("div", { class: "lp-cards" }, card("Linked the most", bars(most.map((t) => [t.title || LK_KINDS[t.kind].name, t.to.length, () => lpThing(t)]))), card("What goes with what", bars(kinds.map(([k, n]) => { const [a, b] = k.split(" "); return [a === b ? `${LP_MANY[a]} together` : `${LP_MANY[a]} and ${LP_MANY[b].toLowerCase()}`, n]; }))), soon));
  lpSoon(soon);
}

// Events in the next two weeks that have no link yet, to give them one.
async function lpSoon(card) {
  const say = (t) => card.replaceChildren(card.firstChild, el("p", { class: "td-none" }, t));
  let events;
  try { events = await bigEvents(14); } catch { return say("Your calendar didn't answer."); }
  const seen = new Set(), bare = events.filter((e) => e.uid && !(e.href || "").includes("/adleros-birthdays/") && !lp.things.has(`event|${e.uid}`) && !seen.has(e.uid) && seen.add(e.uid)).slice(0, 12);
  if (!bare.length) return say(events.length ? "Everything in the next two weeks is linked to something." : "Nothing's on in the next two weeks.");
  card.replaceChildren(card.firstChild, ...bare.map((e) => tdLine({ title: e.title || "(No title)", sub: e.at.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" }), side: "Link…", run: () => lkPick(lkEvent(e), lpLoad) })));
}

async function lpUnmatch(n) {
  if (!(await confirmDialog({ title: `Remove ${n} ${n === 1 ? "link" : "links"}?`, body: "Only what was matched for you. The links you made stay, and nothing in your apps changes.", button: "Remove", destructive: true }))) return;
  if (await lkSend({ do: "unmatch" })) lpLoad();
}
