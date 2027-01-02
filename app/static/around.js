// "Around this": what in your other apps shares a thing's day, its place or its
// people (app/features/around.py), and with a click the two are linked. It's
// asked for when somebody opens it, and nothing of it is kept.
//
// For another part of adlerOS:
//   arItem(of)          a line for a menu, which opens it in a dialog
//   arFold(of, then)    the closed part for a page (lkSection has it already)
//   arAsk(thing, more)  what the server says: {has, items, more, away}, each
//                       item a thing with says ("Same day, near Lakeville"),
//                       shares (day, place, people) and linked
// of: a thing as links.js has it, or a function that finds it out. Titles are
// text, whoever wrote them.
// Uses el, openModal, closeModal, OWN_APPS, LK_KINDS, lkGet, lkRow, lkOpen,
// lkLink, lkZone, moMany.
"use strict";

// These never have a day, a place or people of their own, as the register has them.
const AR_NONE = ["page", "file", "alarm", "syncfolder", "syncdevice", "feed", "playlist"];
const AR_DAY = ["repo", "recipe"]; // only on a day something was done with them
const AR_YEAR = 366, AR_ALL = 50;
const arCan = (t) => Boolean(t) && !AR_NONE.includes(t.kind) && !(AR_DAY.includes(t.kind) && !t.day) && (t.kind !== "device" || t.key.startsWith("person."));
const arAsk = (t, more = {}) => lkGet(`/api/around?${new URLSearchParams({ kind: t.kind, key: t.key, tz: lkZone(), ...(t.day ? { day: t.day } : {}), ...more })}`);

const arApp = (id) => OWN_APPS.find((a) => a.id === id)?.name || id;
const arList = (names) => (names.length < 2 ? names.join("") : `${names.slice(0, -1).join(", ")} and ${names.at(-1)}`);
const arApps = (ids) => `${arList([...new Set(ids)].map(arApp))} didn't answer.`;
const arLower = (says) => (says ? says[0].toLowerCase() + says.slice(1) : "");
// Its day as it says it itself: a photo's is the one where you were.
const arDay = (start) => { if (!start) return ""; const d = new Date(`${start.slice(0, 10)}T00:00`); return d.toLocaleDateString([], { day: "numeric", month: "short", ...(d.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) }); };

const arItem = (of) => ({ label: "Around this…", run: async () => arDialog(typeof of === "function" ? await of() : of) });
function arDialog(thing) {
  if (!thing) return;
  const box = el("div", { class: "ar-list lk-results" }), done = el("button", { type: "button", class: "button-secondary" }, "Done");
  done.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Around this" }, el("h2", { dir: "auto" }, `Around “${thing.title}”`), box, el("div", { class: "dialog-actions" }, done)));
  arFill(box, thing);
}

function arFold(of, then = null) {
  const box = el("div", { class: "ar-list" }), fold = el("details", { class: "ar" }, el("summary", {}, "Around this"), box);
  let asked = false;
  fold.addEventListener("toggle", async () => {
    if (!fold.open || asked) return;
    asked = true;
    const thing = typeof of === "function" ? await of() : of;
    asked = Boolean(thing) && await arFill(box, thing, then); // what didn't come is asked for again the next time
  });
  // Enter and Space are its own, not the app's around it (a player, a photo's keys).
  fold.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") e.stopPropagation(); });
  return fold;
}

// Asks and draws. true when there was an answer.
async function arFill(box, thing, then = null, back = 0) {
  const note = (words) => el("p", { class: "lk-none", role: "status" }, words), button = (label, run) => { const b = el("button", { type: "button", class: "lk-add" }, label); b.addEventListener("click", () => { b.disabled = true; run(b); }); return b; };
  box.replaceChildren(note("Looking in your other apps…"));
  let got;
  try { got = await arAsk(thing, back ? { back } : {}); } catch (e) { box.replaceChildren(note(e.message)); return false; }
  const row = (t) => arRow(thing, t, then), named = got.has.place || got.has.people;
  const more = Object.entries(got.more).map(([app, n]) => button(`${n} more from ${arApp(app)}`, async (b) => {
    const all = await arAsk(thing, { apps: app, each: AR_ALL, ...(back ? { back } : {}) }).catch((e) => { toast(e.message); return null; });
    if (!all) { b.disabled = false; return; }
    const shown = new Set(got.items.map(lkId));
    b.replaceWith(...all.items.filter((t) => t.app === app && !shown.has(lkId(t))).map(row), ...(all.more[app] ? [note(`And ${all.more[app]} more.`)] : []));
  }));
  const nothing = !Object.values(got.has).some(Boolean) ? "It has no day, no place and no people, so nothing can be found around it." : !got.items.length ? "Nothing in your other apps shares its day, its place or its people." : "";
  box.replaceChildren(...(nothing ? [note(nothing)] : got.items.map(row)), ...more, ...(named && !back ? [button("Look back a year", () => arFill(box, thing, then, AR_YEAR))] : []),
    ...(got.cut ? [note(`It's long, so only its first ${moMany(got.cut, "day")} were looked at.`)] : []), ...(got.away.length ? [note(arApps(got.away))] : []));
  return true;
}

// One of them: a click opens it, and its button links the two.
function arRow(thing, t, then) {
  const row = lkRow(t, { side: `${LK_KINDS[t.kind].name}, ${arLower(t.says)}`, run: () => { closeModal(); lkOpen(t); } });
  const link = el("button", { type: "button", class: "ar-link" });
  const say = (linked) => { link.disabled = linked; link.textContent = linked ? "Linked" : "Link"; link.setAttribute("aria-label", linked ? `Linked to ${t.title}` : `Link it to ${t.title}`); };
  say(t.linked);
  link.addEventListener("click", async () => {
    link.disabled = true;
    let on = false; // Undo turns it back
    say(await lkLink(thing, t, () => { on = !on; say(on); then?.(); }));
  });
  row.append(link);
  return row;
}
