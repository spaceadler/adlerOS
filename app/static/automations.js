// Automations: when something happens, if this is so, do that, over all your
// apps. This is the window: the ones there are, what they did, and the warning
// before one may do something serious. Making one is in automations-form.js.
// What may be done, and what may be filled in where, is decided by adlerOS's
// server (app/features/automations*.py); the page shows it.
// Uses $, el, svg, api, toast, showLock, openWindow, closeWindow,
// registerWindow, registerNav, confirmDialog, openMenu, menuOn, openModal,
// closeModal, ownIcon; acButton, acFields, acWide, acAppIcon (ai-app-cards.js)
// and acPlain (ai-app-text.js), which shows what can't be seen.
"use strict";

const AU_SVG = { close: ["M18 6 6 18", "M6 6l12 12"], back: ["m15 18-6-6 6-6"], more: ["M5 12h.01", "M12 12h.01", "M19 12h.01"] };
const AU_STATES = { running: "It's running", done: "Done", failed: "Didn't work", unclear: "Not known", skipped: "Left out", stopped: "Turned off", undone: "Undone" };
const au = { built: false, view: "list", all: { on: true, why: "" }, list: [], parts: null, draft: null, step: 0 };

// Gives what it says, or null after saying why not. A 409 with asks is given
// as it is: something needs a yes.
async function auAsk(path, body, say = null) {
  const got = await api(`/api/automations${path}`, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (got.status === 401) showLock();
  if (got.status === 200 || got.status === 409 && got.body?.asks) return got.body;
  const why = got.body?.error || "adlerOS's server didn't answer.";
  if (say) say.replaceChildren(...acPlain(why)); else toast(why);
  return null;
}

// ------------------------------------------------------------- the window

async function openAutomations() {
  auBuild();
  openWindow("automations");
  if (au.view === "form") return; // what you were making is still there
  await auLoad();
}
function closeAutomations() { closeWindow("automations"); }

function auBuild() {
  if (au.built) return;
  au.built = true;
  document.body.insertBefore(el("section", { id: "automations", class: "sheet music-app today-app automations-app", "aria-label": "Automations", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    acButton(svg(AU_SVG.close), closeAutomations, "sheet-close mu-close", { "aria-label": "Close Automations" }), el("main", { class: "td-main", id: "au-main", tabindex: "-1" })), $("modal"));
  registerWindow("automations", { title: "Automations", close: closeAutomations, hide: closeAutomations, dock: "automations", size: [960, 760] });
  registerNav("automations", (dir) => { if (dir < 0 && au.view !== "list") auBack(); });
}
function auTake(got) { Object.assign(au, { all: got.all, list: got.automations }); }
async function auLoad() {
  au.view = "list";
  if (!au.parts) $("au-main").replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  const [got, parts] = await Promise.all([auAsk(""), au.parts || auAsk("/parts")]);
  au.parts = parts;
  if (got) auTake(got);
  if (au.view !== "list") return;
  if (!got || !parts) return $("au-main").replaceChildren(el("p", { class: "td-none" }, "adlerOS's server didn't answer."), acButton("Try again", auLoad, "mu-button secondary"));
  auList();
}
// Leaving a form you changed asks first.
async function auBack() {
  if (au.view === "form" && au.draft?.touched && !await confirmDialog({ title: "Leave without saving?", body: "What you changed here is gone then.", button: "Leave", destructive: true })) return;
  au.draft = null;
  auLoad();
}

function auHead(title, line, ...more) {
  return el("header", { class: "td-head" }, ...(au.view === "list" ? [] : [acButton(svg(AU_SVG.back), auBack, "mu-icon", { title: "Back", "aria-label": "Back" })]), el("div", {}, el("p", {}, line), el("h1", { id: "au-title", tabindex: "-1" }, title)), ...more);
}
function auSwitch(on, label, run) {
  const b = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(on), "aria-label": label }, el("span"));
  b.addEventListener("click", async () => { b.disabled = true; await run(!on); b.disabled = false; });
  return b;
}
const auWhen = (at) => new Date(at * 1000).toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

// --------------------------------------------------------------- the list

function auList() {
  au.view = "list";
  const on = au.list.filter((a) => a.on).length, starts = au.parts.starts;
  $("au-main").replaceChildren(
    auHead("Automations", !au.list.length ? "" : !au.all.on ? "All of them are off" : `${on} of ${au.list.length} on`, acButton("History", () => auHistory(), "mu-button secondary"), acButton("New", () => auForm(), "mu-button primary")),
    ...(au.list.length ? [el("div", { class: "td-part au-all" }, el("div", {}, el("b", {}, "All automations"), el("small", {}, ...acPlain(au.all.on ? "Turn this off and nothing runs, whatever is on below." : au.all.why || "Nothing runs until you turn this on. What happened meanwhile isn't made up for."))),
      auSwitch(au.all.on, "All automations", (to) => auTurn({ on: to }))), el("div", { class: "au-list" }, ...au.list.map(auRow))]
      : [el("div", { class: "td-part au-empty" }, el("p", {}, "When something happens in one of your apps, adlerOS can do something in another by itself. Every one is made by you, can be tried on last week first, and can be turned off."),
        el("p", {}, "Nothing here deletes, and words from outside, like a mail's, never decide what's done. Your house's own automations stay in Home Assistant."))]),
    ...(starts.length ? [el("h2", { class: "lb-next" }, "To start from"), el("div", { class: "au-starts" }, ...starts.map((s) => acButton(el("span", {}, s.name), () => auForm({ ...s, id: undefined }), "au-start")))] : []), twList());
}

function auRow(a) {
  const menu = () => [{ label: "Change…", run: () => auForm(a) }, { label: "Try it on last week", run: () => auForm(a, 3) }, { label: "What it did", run: () => auHistory(a) }, { label: "Delete…", destructive: true, run: () => auDelete(a) }];
  const more = acButton(svg(AU_SVG.more), () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, menu()); }, "mu-icon", { title: "More", "aria-label": `More for ${a.name}`, "aria-haspopup": "menu" });
  const last = a.last ? `${AU_STATES[a.last.state] || a.last.state}, ${auWhen(a.last.at)}` : "It hasn't run yet";
  const wrong = a.problem || !a.on && a.why;
  const row = el("article", { class: `td-part au-row${a.on && au.all.on ? "" : " off"}` }, auSwitch(a.on, a.name, (on) => auTurn({ id: a.id, on })),
    acButton(el("span", { class: "au-words" }, el("b", { dir: "auto" }, ...acPlain(a.name)), ...(a.sentence && a.sentence !== a.name ? [el("span", { dir: "auto" }, ...acPlain(a.sentence))] : []), el("small", {}, last),
      ...(wrong ? [el("small", { class: "au-wrong" }, ...acPlain(wrong))] : [])), () => auForm(a), "au-open"), more);
  return menuOn(row, menu);
}

async function auTurn(what) {
  const got = await auAsk("/turn", what);
  if (got?.asks) { toast("It needs your yes again. Look through it and save it."); const a = au.list.find((x) => x.id === what.id); return a && auForm(a, 3); }
  if (got) auTake(got);
  auList();
}
async function auDelete(a) {
  if (!await confirmDialog({ title: `Delete “${a.name}”?`, body: "It won't run any more. What it did stays, and so do its lines in the history.", button: "Delete", destructive: true })) return;
  const got = await auAsk("/remove", { id: a.id });
  if (!got) return;
  auTake(got);
  auList();
}

// -------------------------------------------------------------- the history

async function auHistory(a = null) {
  au.view = "history";
  const rows = el("ol", { class: "au-runs" }), older = acButton("Older ones", () => load(), "mu-button secondary"), note = el("p", { class: "td-none" }, "Looking…");
  let last = 0;
  older.hidden = true;
  $("au-main").replaceChildren(auHead("What they did", a ? a.name : "All automations"), note, rows, older);
  async function load() {
    older.disabled = true;
    const got = await auAsk(`/history?${new URLSearchParams({ ...(a ? { id: a.id } : {}), ...(last ? { before: last } : {}) })}`, null, note);
    older.disabled = false;
    if (!got || !rows.isConnected) return;
    last = got.runs.at(-1)?.id || last;
    rows.append(...got.runs.map(auRun));
    note.textContent = rows.childElementCount ? `The newest first. Lines go after ${got.days} days.` : "Nothing yet. Each run is kept here, with why it ran and how it ended.";
    older.hidden = !got.more;
  }
  await load();
}
function auRun(r) {
  const steps = r.did.map((d, n) => {
    const end = el("span", { class: `au-state ${d.state}` }, AU_STATES[d.state] || d.state);
    const back = d.undo ? [acButton("Undo", async (e) => {
      e.currentTarget.disabled = true;
      const got = await auAsk("/undo", { run: r.id, which: n });
      if (got) { toast("It's as it was before."); node.replaceWith(auRun(got)); } else e.target.disabled = false;
    })] : [];
    return el("details", { class: "au-did" }, el("summary", {}, acAppIcon(d.app || "automations"), el("span", {}, d.title), end), acFields(d.fields), ...(d.error ? [el("p", { class: "au-wrong" }, ...acPlain(d.error))] : []), ...back);
  });
  const node = el("li", { class: "td-part" }, el("div", { class: "au-run" }, el("b", { dir: "auto" }, ...acPlain(r.name)), el("span", { class: `au-state ${r.state}` }, AU_STATES[r.state] || r.state)),
    el("small", {}, auWhen(r.at), r.depth > 1 ? ", begun by another automation" : ""), el("p", { class: "au-because", dir: "auto" }, ...acPlain(r.because)), ...(r.said ? [el("p", { class: "au-wrong" }, ...acPlain(r.said))] : []), ...steps);
  return node;
}

// -------------------------------------------- the yes that serious ones need

// Gives the yeses, or null. Each thing has a tick of its own.
function auWarn(asks) {
  return new Promise((resolve) => {
    let answered = false;
    const finish = (v) => { answered = true; closeModal(); resolve(v); };
    const ticks = asks.map(() => el("input", { type: "checkbox" })), yes = acButton("Allow it", () => { if (ticks.every((t) => t.checked)) finish(asks.map((a) => a.yes)); }, "button-destructive wide");
    yes.disabled = true;
    for (const t of ticks) t.addEventListener("change", () => { yes.disabled = !ticks.every((x) => x.checked); });
    openModal(el("div", { class: "dialog material ac-dialog au-warn", role: "alertdialog", "aria-modal": "true", "aria-label": "This needs your yes" }, el("h2", {}, "Look closely at this"),
      el("p", {}, "It will do this by itself, without asking you again, each time it runs."),
      ...asks.map((a, n) => el("article", { class: "ac-card level-3 waiting" }, el("header", {}, acAppIcon(a.app || "automations"), el("div", {}, el("strong", {}, a.title), el("small", {}, ...acPlain(a.why)))),
        ...(a.mail.length ? [el("p", {}, `It sends a mail to ${a.mail.length === 1 ? "this address" : `these ${a.mail.length} addresses`}, without showing it to you first:`), el("ul", {}, ...a.mail.map((x) => el("li", {}, ...acPlain(x))))] : []),
        acFields(a.fields), ...(a.mail.length ? [] : acWide(a)), ...(a.out && !a.mail.length ? [el("p", { class: "ac-note" }, "This also goes out to the internet.")] : []),
        ...(a.anyone ? [el("p", { class: "au-wrong" }, "Somebody else can set this off: what begins it comes from outside. They can't change what's done.")] : []),
        el("p", { class: "ac-note" }, a.undoable ? "You can undo it in the history, as long as nobody changed it since." : "It can't be undone here."), el("label", { class: "ac-check" }, ticks[n], "Yes, it may do this by itself"))),
      el("div", { class: "dialog-actions" }, acButton("Cancel", () => finish(null), "button-secondary"), yes)), { onClose: () => { if (!answered) resolve(null); } });
  });
}
