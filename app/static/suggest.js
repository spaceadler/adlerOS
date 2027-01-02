// Suggestions: what you might want to do next, each with its reason. A few are
// in Your Day, one in the app it belongs to, and all of them with the switches
// on Overview's own tab. What there is, is the server's to say
// (features/suggest.py). A button only ever opens a place with things filled
// in: nothing is made, sent or changed until you say so there.
// Uses $, el, svg, api, toast, openMenu, menuOn, openModal, closeModal, tdTab, tdLine,
// tdGet, tdShow, TD_PARTS, lkOpen, lkDialog, lkEnd, lkSend, mkTask, plDialog, openTrips,
// tpEdit, openGallery, gaAtDay, openRecipes, rpPlan, openMood, ctGoTo, cwId.
"use strict";

const SG_MORE = ["M5 12h.01", "M12 12h.01", "M19 12h.01"];
const SG_KEEP = 5 * 60 * 1000; // an app's line isn't asked for again each time the app draws itself
const sg = { lines: {}, page: null, gone: null, ask: 0 };

const SG_DO = {
  open: (s) => lkOpen(s.about[0]),
  task: (s) => mkTask({ heading: "Make a task", title: s.fill.title, due: s.fill.due, other: lkEnd(s.about[0]) }),
  plan: (s) => plDialog({ id: Number(s.fill.id), title: s.fill.title }),
  trip: (s) => { openTrips(); tpEdit({ title: s.fill.title, from: s.fill.from, to: s.fill.to, note: "", list: [] }); },
  photos: async (s) => { await openGallery(); gaAtDay(s.fill.day); },
  links: (s) => lkDialog(lkEnd(s.about[0])),
  link: (s) => sgLink(...s.about),
  meal: (s) => { openRecipes({ view: "week" }); rpPlan({ day: s.fill.day, recipe: { id: s.fill.id, slug: s.fill.slug, name: s.fill.name } }); },
  mood: () => openMood(),
};

// Two things side by side, and a button that links them.
function sgLink(a, b) {
  const end = (t) => { const see = el("button", { type: "button", class: "chip-button" }, "See it"); see.addEventListener("click", () => { closeModal(); lkOpen(t); }); return el("div", { class: "sg-end" }, el("b", { dir: "auto" }, t.title), see); };
  const go = el("button", { type: "button", class: "button-primary wide" }, "Link them"), no = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  no.addEventListener("click", closeModal);
  go.addEventListener("click", async () => {
    go.disabled = true;
    const made = await lkSend({ do: "add", a: lkEnd(a), b: lkEnd(b) });
    go.disabled = false;
    if (!made) return;
    closeModal();
    toast("Linked.", { label: "Undo", run: () => lkSend({ do: "remove", id: made.id }) });
  });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Link them" }, el("h2", {}, "Do these belong together?"), end(a), end(b), el("div", { class: "dialog-actions" }, no, go)));
}

// ------------------------------------------------------------- saying no

async function sgSend(what, body) {
  const { status, body: got } = await api(`/api/suggest/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (status !== 200) toast(got?.error || "That didn't work. Try again.");
  return status === 200;
}
// then: draws the place it was said in again.
async function sgSay(what, body, undo, said, then) {
  if (!await sgSend(what, body)) return;
  sg.lines = {};
  toast(said, { label: "Undo", run: async () => { if (await sgSend(...undo)) { sg.lines = {}; then(); } } });
  then();
}
const sgNo = (s, then) => sgSay("no", { kind: s.kind, key: s.key }, ["back", { kind: s.kind, key: s.key }], "It won't be suggested again.", then);
const sgOff = (k, then) => sgSay("kind", { kind: k.kind, on: false }, ["kind", { kind: k.kind, on: true }], `Off: ${k.name}. Its switch is in Suggestions.`, then);
const sgNever = (s, then) => sgSay("never", { person: s.person, on: true }, ["never", { person: s.person, on: false }], "They won't be suggested any more.", then);

// One suggestion, as a line with its button and a menu.
function sgRow(s, then) {
  const run = () => SG_DO[s.do]?.(s);
  const menu = () => [{ label: s.say, run }, { label: "Not this one", run: () => sgNo(s, then) }, { label: "Not this kind", run: () => sgOff(s, then) },
    s.person && { label: "Never suggest this person", run: () => sgNever(s, then) }, { label: "All suggestions", run: openSuggestions }].filter(Boolean);
  const go = el("button", { type: "button", class: "chip-button" }, s.say), more = el("button", { type: "button", class: "mu-icon sg-more", title: "Not this one, and more", "aria-label": `More about ${s.what}`, "aria-haspopup": "menu" }, svg(SG_MORE));
  go.addEventListener("click", run);
  more.addEventListener("click", () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, menu()); });
  return menuOn(el("div", { class: "sg-row", title: s.name }, el("span", { class: "td-words" }, el("b", { dir: "auto" }, s.what), el("small", { dir: "auto" }, s.why)), go, more), menu);
}

// ------------------------------------------------------------- where they show

// In Your Day: [its lines], null for none.
async function sgDay() {
  const got = await tdGet("/api/suggest?for=day");
  const again = () => sgDay().then((nodes) => { if ($("td-parts")) tdShow(TD_PARTS.find((x) => x.id === "suggestions"), nodes); }, () => {});
  return got?.items.length ? got.items.map((s) => sgRow(s, again)) : null;
}

// In an app: a slot that fills itself, and stays empty when there's nothing.
function sgLine(app) {
  const slot = el("div", { class: "sg-line" });
  const draw = async () => {
    const kept = sg.lines[app];
    if (!kept || Date.now() - kept.at > SG_KEEP) sg.lines[app] = { at: Date.now(), items: api(`/api/suggest?for=${app}`).then(({ status, body }) => (status === 200 && body?.items) || [], () => []) };
    slot.replaceChildren(...(await sg.lines[app].items).map((s) => sgRow(s, draw)));
  };
  draw();
  return slot;
}

// The page: all of them, every kind with its switch, and what you said no to.
function openSuggestions() {
  tdTab("suggest");
  if (!sg.page) $("sg-main").replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  return sgLoad();
}

async function sgLoad() {
  const ask = ++sg.ask;
  try {
    const [page, gone] = await Promise.all([tdGet("/api/suggest/all"), tdGet("/api/suggest/dismissed").catch(() => null)]);
    if (ask !== sg.ask) return;
    Object.assign(sg, { page, gone });
    sgDraw();
  } catch (e) {
    if (ask === sg.ask) $("sg-main").replaceChildren(el("p", { class: "td-none" }, e.message === "no answer" ? "It didn't answer. Try again in a moment." : e.message));
  }
}

function sgDraw() {
  const { items, kinds, at, looking } = sg.page;
  const look = el("button", { type: "button", class: "chip-button" }, "Look again");
  look.addEventListener("click", async () => { if (await sgSend("look", {})) toast("Looking. What's new is here in a minute or two."); });
  const when = looking ? "Looking right now." : at ? `Looked at ${new Date(at * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}.` : "It looks a few minutes after a start.";
  $("sg-main").replaceChildren(
    el("header", { class: "td-head" }, el("div", {}, el("p", {}, when), el("h1", {}, "Suggestions")), look),
    el("section", { class: "td-part" }, ...(items.length ? items.map((s) => sgRow(s, sgLoad)) : [el("p", { class: "td-none" }, "Nothing right now.")])),
    el("h2", { class: "lb-next" }, "Kinds"), el("section", { class: "td-part" }, ...kinds.map(sgKind)),
    ...sgGone());
}

function sgKind(k) {
  const b = el("button", { class: "switch", type: "button", role: "switch", "aria-checked": String(k.on), "aria-label": k.name }, el("span"));
  b.addEventListener("click", async () => {
    const on = b.getAttribute("aria-checked") !== "true";
    b.setAttribute("aria-checked", String(on));
    sg.lines = {};
    if (await sgSend("kind", { kind: k.id, on })) sgLoad(); else b.setAttribute("aria-checked", String(!on));
  });
  return el("div", { class: "sg-kind" }, el("span", { class: "td-words" }, el("b", {}, k.name), el("small", {}, `${k.about}.`), el("small", {}, `Looks at ${k.reads.join(", ")}.${k.page_only ? " Only shown on this page." : ""}`),
    k.why ? el("small", { class: "sg-why" }, k.why) : ""), b);
}

function sgGone() {
  const { items = [], never = [], more = 0 } = sg.gone || {};
  const row = (title, sub, label, send) => {
    const b = el("button", { type: "button", class: "chip-button" }, label);
    b.addEventListener("click", async () => { if (await sgSend(...send)) { sg.lines = {}; sgLoad(); } });
    return el("div", { class: "sg-row" }, el("span", { class: "td-words" }, el("b", { dir: "auto" }, title), sub ? el("small", {}, sub) : ""), b);
  };
  return [...(items.length ? [el("h2", { class: "lb-next" }, "You said no to"), el("section", { class: "td-part" }, ...items.map((x) => row(x.what, `${x.name}, ${new Date(x.at * 1000).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })}`, "Bring it back", ["back", { kind: x.kind, key: x.key }])),
    more ? el("p", { class: "td-none" }, `And ${more} more from before.`) : "")] : []),
  ...(never.length ? [el("h2", { class: "lb-next" }, "People who are never suggested"), el("section", { class: "td-part" }, ...never.map((p) => row(p.name, "", "Allow again", ["never", { person: p.person, on: false }])))] : [])];
}
