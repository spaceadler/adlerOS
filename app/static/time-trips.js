// What a trip's page has besides the trip itself: tickets and passport, kept on
// this device for when there's no network (papers/store.js), its chat, the
// places and pages saved for it, and what's turned off at home while you're away
// (features/time_away.py). Papers, chats, places and pages are links, so they're
// under Linked too; what's offline is only on the device where you picked it.
// Uses tpButton, tpDay, lkGet, lkSend, lkDialog, lkTrip, lkEnd, lkOpen, lkRow, twAsk,
// twLine, twButton, cwAsk, chGoTo, chFace, chMark, cfPicker, ppCan, ppList, ppKeep,
// ppDelete, ppAddress, el, toast, openModal, closeModal, confirmDialog.
"use strict";

const tqFrom = (t) => (t.kind === "document" ? `/api/paperless/preview/${encodeURIComponent(t.key)}` : `/api/files/raw?path=${encodeURIComponent(t.key)}&inline=1`);
const tqPart = (title, ...inside) => el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, title), ...inside);
const tqNote = (words) => el("p", { class: "td-none" }, words);

function tqTrip(t) {
  const papers = tqPart("Tickets and passport"), chat = tqPart("Its chat"), saved = tqPart("Saved for it"), home = tqPart("At home while you're away"), over = t.to < tdYmd(new Date());
  const draw = async () => {
    let links;
    try { links = (await lkGet(`/api/links?${new URLSearchParams({ kind: "trip", key: t.id })}`)).links; } catch (e) { return papers.replaceChildren(papers.firstChild, tqNote(e.message)); }
    tqPapers(t, papers, links.filter((l) => l.kind === "document" || l.kind === "file" && l.at?.kind !== "folder"), draw);
    tqChat(t, chat, links.filter((l) => l.kind === "chat"), draw);
    const some = links.filter((l) => ["place", "page"].includes(l.kind));
    saved.replaceChildren(saved.firstChild, ...some.map((l) => lkRow(l, { run: () => lkOpen(l), remove: () => lkUnlink(l.id, lkTrip(t), l, draw) })), ...(some.length ? [] : [tqNote("Places and web pages for it. Their menus have “Save for a trip…” too.")]), twButton("Save a place or a page…", () => lkDialog(lkTrip(t), draw)));
  };
  draw();
  if (!over) tqAway(t, home);
  return el("div", { class: "td-parts tp-own tq-parts" }, papers, chat, saved, over ? "" : home);
}

// ------------------------------------------------------------- the papers

async function tqPapers(t, box, papers, again) {
  const can = ppCan(), here = new Map((await ppList().catch(() => [])).map((p) => [p.url, p])), over = t.to < tdYmd(new Date());
  const row = (p) => {
    const at = ppAddress(t.id, p), kept = here.has(at);
    here.delete(at);
    const button = twButton(kept ? "Delete from this device" : "Keep on this device", async () => {
      button.disabled = true;
      try {
        if (kept) { await ppDelete(at); toast(`${p.title} isn't on this device any more.`); } else if (await tqWarned()) { await ppKeep(t, p, tqFrom(p)); toast(`${p.title} is on this device now.`); }
      } catch (e) { toast(e.message); }
      again();
    });
    return el("div", { class: "tq-paper" }, lkRow(p, { side: kept ? "On this device, opens with no network" : "Needs adlerOS to open", run: () => lkOpen(p) }), kept ? el("i", { class: "tq-here", title: "On this device", "aria-hidden": "true" }, "✓") : "", can ? button : "");
  };
  const rows = papers.map(row), left = [...here.values()].filter((p) => p.url.startsWith(`${PP_AT}${encodeURIComponent(t.id)}/`)); // kept, but not linked any more
  box.replaceChildren(box.firstChild, ...rows, ...left.map((p) => el("div", { class: "tq-paper" }, el("span", { class: "tw-words" }, el("b", { dir: "auto" }, p.title), el("small", {}, "On this device")), twButton("Delete from this device", async () => { await ppDelete(p.url); again(); }))),
    ...(papers.length || left.length ? [] : [tqNote("Connect a ticket or your passport, from Documents or Files.")]),
    el("div", { class: "tq-buttons" }, twButton("Add one…", () => lkDialog(lkTrip(t), again)), can && (left.length || rows.some((r) => r.querySelector(".tq-here"))) ? twButton("The page that works offline", () => window.open("/static/papers/index.html", "_blank", "noopener")) : ""),
    ...(can ? [] : [tqNote("To have them on this device with no network, open adlerOS over https. Here it isn't, so the browser doesn't allow it.")]),
    ...(over && (left.length || rows.some((r) => r.querySelector(".tq-here"))) ? [tqNote("The trip is over. Delete them from this device if you don't need them there.")] : []));
}
// Said before the first one on each device.
async function tqWarned() {
  if (winLoad("adleros.papersKnown", false)) return true;
  const ok = await confirmDialog({ title: "Keep it on this device?", body: "It's stored in this browser, on this device only, so it opens with no network. Whoever can unlock this device can see it, also when you're logged out of adlerOS. Bookmark the page that works offline. A browser may clear it when space runs out, so look before you leave.", button: "Keep it here" });
  if (ok) winSave("adleros.papersKnown", true);
  return ok;
}

// ------------------------------------------------------------- its chat

function tqChat(t, box, chats, again) {
  box.replaceChildren(box.firstChild, ...chats.map((c) => lkRow(c, { side: "Open it in Chats", run: () => chGoTo(c.key), remove: () => lkUnlink(c.id, lkTrip(t), c, again) })), twButton(chats.length ? "Another chat…" : "Pick its chat…", async () => {
    const got = await cwAsk("list"), have = new Set(chats.map((c) => c.key)), some = [...(got?.chats || []), ...(got?.archive || [])].filter((c) => !have.has(c.id) && !c.bot);
    if (!some.length) return toast(got ? "There's no other chat." : "Chats didn't answer. Try again.");
    cfPicker({ title: "Which chat is about it?", say: "A group's or one person's.", people: some.map((c) => ({ ...c, face: el("span", { class: "ga-face cf-none" }, chFace(c.name, c.picture, c.app ? chMark(c.app, c.app_name) : "")) })), run: (c) => lkLink(lkTrip(t), lkChat(c), again) });
  }));
}

// A place's and a page's menu: saved for one of the trips to come.
const tqItem = (of) => ({ label: "Save for a trip…", run: () => tqSave(of) });
async function tqSave(of) {
  let trips;
  try { trips = (await lkGet(`/api/trips?${new URLSearchParams({ tz: lkZone() })}`)).trips.filter((t) => t.to >= tdYmd(new Date())).reverse(); } catch (e) { return toast(e.message); }
  if (!trips.length) return toast("There's no trip to come. Make one in Trips first.");
  if (trips.length === 1) return lkLink(lkTrip(trips[0]), of);
  const cancel = twButton("Cancel", closeModal, "button-secondary");
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "Save for a trip" }, el("h2", {}, "For which trip?"), el("div", { class: "tq-trips" }, ...trips.map((t) => twButton(`${t.title}, ${tpDates(t)}`, () => { closeModal(); lkLink(lkTrip(t), of); }))), el("div", { class: "dialog-actions" }, cancel)));
}

// ------------------------------------------------------------- away at home

async function tqAway(t, box) {
  const draw = () => tqAway(t, box), got = await twAsk(`away?${new URLSearchParams({ trip: t.id })}`).catch((e) => ({ wrong: e.message }));
  if (got.wrong) return box.replaceChildren(box.firstChild, tqNote(got.wrong));
  const w = got.away;
  box.replaceChildren(box.firstChild, ...(w ? [twLine(w, draw)] : [tqNote("Nothing. You can have lights, switches, fans and speakers turned off when this trip begins.")]), ...(w?.state === "away" ? [] : [twButton(w ? "Change…" : "Set it up…", () => tqAwayEdit(t, w, draw))]));
}
async function tqAwayEdit(t, was, then) {
  let choices;
  try { choices = (await twAsk(`away?${new URLSearchParams({ trip: t.id, choices: "1" })}`)).choices; } catch (e) { return toast(/^That app/.test(e.message) ? "Home Assistant didn't answer." : "Connect Home Assistant in Home first."); }
  if (!choices.length) return toast("Home has no lights, switches, fans or speakers that can be part of it.");
  const old = new Map((was?.things || []).map((x) => [x.id, x.do])), time = (value, label) => el("input", { class: "field-input", type: "time", value, "aria-label": label });
  const at = time(was?.at || "10:00", "When it begins"), back = time(was?.back || "18:00", "When it goes back"), goes = el("input", { type: "checkbox", ...(was?.back ? { checked: "" } : {}) });
  const rows = choices.map((c) => { const pick = el("select", { class: "field-input", "aria-label": c.name }, ...[["", "Leave it"], ["off", "Off"], ["on", "On"]].map(([v, n]) => el("option", { value: v, ...(v === (old.get(c.id) || "") ? { selected: "" } : {}) }, n))); return { c, pick, node: el("label", { class: "tq-thing" }, el("span", { dir: "auto" }, c.name), pick) }; });
  const says = el("p", { class: "ml-found", "aria-live": "polite" }), error = el("p", { class: "error", role: "alert" }), go = el("button", { type: "submit", class: "button-primary wide" }, "Turn it on for this trip");
  const picked = () => rows.filter((r) => r.pick.value).map((r) => ({ id: r.c.id, do: r.pick.value, name: r.c.name }));
  const draw = () => {
    const some = picked();
    back.disabled = !goes.checked;
    says.textContent = some.length ? `On ${tpDay(t.from, { weekday: "long", day: "numeric", month: "long" })} at ${at.value}, once: ${some.map((x) => `${x.name} ${x.do}`).join(", ")}.${goes.checked ? ` On ${tpDay(t.to, { weekday: "long", day: "numeric", month: "long" })} at ${back.value}, what that changed goes back.` : ""}` : "Nothing is picked yet.";
  };
  const form = el("form", {}, el("label", { class: "pl-length" }, "On the first day at", at), el("div", { class: "tq-things" }, ...rows.map((r) => r.node)), el("label", { class: "pl-length" }, goes, "Back on the last day at", back), says, el("p", { class: "ml-found" }, "Locks, doors, heating and alarms can't be part of it, nor scenes and scripts, since a lock could be in one."), error, el("div", { class: "dialog-actions" }, twButton("Cancel", closeModal, "button-secondary"), go));
  form.addEventListener("input", draw);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const things = picked().map(({ id, do: how }) => ({ id, do: how }));
    if (!things.length) { error.textContent = "Pick what happens."; return; }
    go.disabled = true;
    try { await twAsk("away", { trip: t.id, things, at: at.value, back: goes.checked ? back.value : "" }); closeModal(); toast("It's on for this trip."); then(); } catch (x) { go.disabled = false; error.textContent = x.message; }
  });
  draw();
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "At home while you're away" }, el("h2", { dir: "auto" }, `At home during “${t.title}”`), form));
}
// In Home, under "With your calendar": the trips it's on for.
function tqHouse() {
  const box = el("div", {});
  const draw = async () => {
    const mine = ((await twAsk("later").catch(() => null))?.items || []).filter((w) => w.kind === "away" && w.state !== "done");
    box.replaceChildren(...(mine.length ? [el("h2", {}, "While you're on a trip"), ...mine.map((w) => twLine(w, draw))] : []));
  };
  draw();
  return box;
}
