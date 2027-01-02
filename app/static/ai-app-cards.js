// AI: what a model looked up, and the card of each change it wants. A card is
// drawn from what adlerOS's server kept (the tool and its exact arguments) and
// what the server read itself, never from the model's words. The server also
// decides what a yes may do: the waiting here only shows it.
// Uses $, el, svg, ownIcon, toast, openModal, closeModal; ai-app-text.js and
// ai-app.js.
"use strict";

const AC_MOMENT = 2300; // a level 3 card is read for this long first (the server wants 2 seconds)
// Apps of the AI's that go by another name among adlerOS's own.
const AC_ICONS = { media: "videos", tv: "iptv", home: "hass", photos: "gallery", machine: "live-usage", you: "places", notes: "luna" };

const acButton = (label, run, cls = "chip-button", more = {}) => { const b = el("button", { type: "button", class: cls, ...more }, label); b.addEventListener("click", run); return b; };
const acWord = (name) => { const s = String(name).replaceAll("_", " "); return s.charAt(0).toUpperCase() + s.slice(1); };
function acAppIcon(app) {
  const id = AC_ICONS[app] || app, known = id && OWN_APPS.some((a) => a.id === id);
  return known ? el("img", { class: "ac-icon", src: ownIcon(id), alt: "" }) : el("span", { class: "ac-icon" }, svg(AC_SVG.look));
}
const acAppName = (app) => ac.apps.find((a) => a.id === app)?.name || "";

// A value in full, whatever it is, with what can't be seen made visible.
function acValue(value) {
  if (value === true || value === false) return [value ? "Yes" : "No"];
  if (Array.isArray(value)) return value.length ? value.flatMap((v, n) => [...(n ? [el("br")] : []), ...acPlain(v)]) : ["nothing"];
  if (value === null || value === undefined || value === "") return [el("i", {}, "nothing")];
  return acPlain(typeof value === "object" ? JSON.stringify(value) : value);
}
// says: what an id stands for, as adlerOS looked it up.
function acFields(fields) {
  if (!fields?.length) return el("p", { class: "ac-note" }, "Without anything more.");
  return el("dl", { class: "ac-fields" }, ...fields.flatMap((f) => {
    const says = Array.isArray(f.says) ? f.says : f.says ? [f.says] : [];
    return [el("dt", { title: f.about || "" }, acWord(f.name)),
      el("dd", { dir: "auto" }, ...(says.length ? [el("b", { class: "ac-says" }, ...says.flatMap((s, n) => [...(n ? [el("br")] : []), ...acPlain(s)])), el("span", { class: "ac-id" }, ...acValue(f.value))] : acValue(f.value)))];
  }));
}

// ------------------------------------------------------ what it looked up

function acLook(x) {
  const node = el("details", { class: "ac-look" }, el("summary", {}, acAppIcon(x.app), el("span", {}, x.title, ...(x.app ? [el("small", {}, ` ${acAppName(x.app)}`)] : [])), el("em")), acFields(x.fields));
  x.node = node;
  acLookState(x);
  return node;
}
function acLookState(x) {
  const say = x.node?.querySelector("summary em");
  if (!say) return;
  say.textContent = x.ok === undefined || x.ok === null ? "Looking…" : x.ok ? "" : "Didn't work";
  x.node.classList.toggle("bad", x.ok === false);
  if (x.error && !x.node.querySelector(".ac-wrong")) x.node.append(el("p", { class: "ac-wrong" }, ...acPlain(x.error)));
}

// ---------------------------------------------------------------- a card

const AC_ENDED = { running: "It's being done…", done: "Done", failed: "It didn't work", refused: "You said no. Nothing was done", unclear: "It isn't known whether this was done. Look before you do it again",
  outdated: "It changed in the meantime, so nothing was done", undoing: "It's being put back…", undone: "Undone" };
const AC_KINDS = { chat: "A chat", event: "An event", task: "A task", person: "A person", note: "A note", file: "A file", mail: "A mail", document: "A document", photo: "A photo", place: "A place", trip: "A trip", page: "A web page", repo: "A repository", issue: "An issue", torrent: "A torrent" };

// What a level 3 card says beside the arguments.
function acWide(x) {
  const now = x.present, on = x.depends, part = (title, ...what) => el("section", {}, el("h4", {}, title), ...what), out = [];
  if (!now?.known) out.push(part("How it is now", el("p", {}, "Not known. adlerOS couldn't read it.")));
  else if (now.new) out.push(part("How it is now", el("p", {}, "Something new comes in. Nothing that's there changes.")));
  else out.push(part("Now, and after it", ...now.rows.map((r) => el("div", { class: "ac-turn" }, el("b", {}, ...acPlain(acWord(r.name))),
    el("div", { dir: "auto" }, el("small", {}, "Now"), el("span", {}, ...acValue(r.now))), el("div", { dir: "auto" }, el("small", {}, "After"), el("span", {}, ...acValue(r.then))))), ...(now.note ? [el("p", {}, ...acPlain(now.note))] : [])));
  out.push(part("What depends on it", ...(on?.known && on.links.length
    ? [el("ul", {}, ...on.links.map((l) => el("li", { dir: "auto" }, `${AC_KINDS[l.kind] || "Something"}: `, ...acPlain(l.title || "without a name")))), el("p", {}, "That's what it's linked to in adlerOS. Whether anything else depends on it isn't known.")]
    : [el("p", {}, on?.known ? "It isn't linked to anything in adlerOS. Whether anything else depends on it isn't known." : "Not known.")])));
  return out;
}

function acCard(c, x) {
  const node = el("article", { class: `ac-card level-${x.level}${x.state === "waiting" ? " waiting" : ""}`, "aria-label": `${x.search ? "A search" : "A change"}: ${x.title}` });
  const kind = x.search ? "Wants to search outside" : x.level >= 3 ? "Wants to change something. Look closely" : x.auto ? "Done in auto mode" : "Wants to add something";
  node.append(el("header", {}, acAppIcon(x.app), el("div", {}, el("strong", {}, x.title), el("small", {}, x.state === "waiting" || x.auto ? kind : acAppName(x.app)))), acFields(x.fields));
  if (x.search) node.append(el("p", { class: "ac-note" }, "Nothing changes, but this chat can read things of yours, and these words go out to the internet."));
  else if (x.out) node.append(el("p", { class: "ac-note" }, "This also goes out to the internet."));
  if (x.level >= 3 && (x.state === "waiting" || x.state === "outdated")) node.append(...acWide(x));
  if (!x.search && x.state === "waiting") node.append(el("p", { class: "ac-note" }, x.undoable ? "You can undo it here afterwards, as long as nobody changed it since." : "It can't be undone here."));
  if (x.state === "waiting") node.append(acAnswer(c, x));
  else {
    const end = el("footer", {}, el("span", { class: `ac-end ${x.state}` }, AC_ENDED[x.state] || x.state));
    if (x.undo && x.state === "done") end.append(acButton("Undo", () => acUndo(c, x)));
    node.append(end);
    if (x.error) node.append(el("p", { class: "ac-wrong" }, ...acPlain(x.error)));
  }
  return node;
}

// Every card that waits in a chat, the oldest first.
const acWaiting = (c) => c.messages.flatMap((m) => m.changes || []).filter((x) => x.state === "waiting");

function acAnswer(c, x) {
  const first = acWaiting(c).find((o) => o.level >= 3), behind = x.level >= 3 && first !== x;
  const no = acButton("No", () => acSettle(c, x, false), "button-secondary"), yes = acButton(x.search ? "Yes, search" : "Yes, do it", () => acSettle(c, x, true), "button-primary");
  const say = el("span", { class: "ac-wait", role: "status" });
  no.disabled = Boolean(c.run);
  yes.disabled = Boolean(c.run) || behind;
  if (behind) say.textContent = "Answer the one before it first.";
  else if (x.level >= 3 && !c.run) {
    // Its moment begins when it can first be answered.
    x.since ||= Date.now();
    const left = x.since + AC_MOMENT - Date.now();
    if (left > 0) {
      yes.disabled = true;
      say.textContent = "Read it first.";
      setTimeout(() => { if (!c.run && x.state === "waiting") { yes.disabled = false; say.textContent = ""; } }, left);
    }
  }
  return el("footer", {}, say, no, yes);
}

async function acSettle(c, x, yes) {
  if (c.run || x.state !== "waiting") return;
  await acStream(c, "change", { chat: c.id, id: x.id, yes }, () => { x.state = yes ? "running" : "refused"; }, (why) => { x.state = "waiting"; toast(why); });
}
async function acUndo(c, x) {
  if (c.run) return toast("It's still answering.");
  const got = await acPost("undo", { chat: c.id, id: x.id });
  if (got) { acFill(c, got); toast("It's as it was before."); acPaint(c); }
}

// -------------------------------------------------------------- auto mode

function acAutoDialog(c) {
  const typed = el("input", { class: "field-input wide-input", type: "text", placeholder: "AUTO", "aria-label": "Type AUTO to turn it on", autocomplete: "off", autocapitalize: "characters", spellcheck: "false" });
  const wrong = el("p", { class: "error", role: "alert" }), on = el("button", { type: "submit", class: "button-destructive wide" }, "Turn it on"), form = el("form", {}, typed, wrong);
  on.disabled = true;
  typed.addEventListener("input", () => { on.disabled = typed.value !== "AUTO"; });
  on.addEventListener("click", () => form.requestSubmit());
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (typed.value !== "AUTO") return;
    on.disabled = true;
    const got = await acPost("chat/auto", { chat: c.id, on: true, typed: typed.value }, wrong);
    on.disabled = false;
    if (!got) return;
    closeModal();
    acAuto(c, got);
  });
  const say = (...lines) => el("ul", {}, ...lines.map((l) => el("li", {}, l)));
  openModal(el("div", { class: "dialog material ac-warn", role: "alertdialog", "aria-modal": "true", "aria-label": "Turn on auto mode" }, el("h2", {}, "Let it work without asking?"),
    el("p", {}, "In this chat, for 15 minutes or 20 changes, it adds things without showing you first."),
    el("h3", {}, "It will do by itself"), say("Add tasks, events, notes, alarms and mail drafts", "Add to a person, a meal plan, a shopping list or your playlists", "Link things, and mark new trips"),
    el("h3", {}, "It still asks"), say("Before it changes anything that's there", "For files, devices, downloads and whatever others can see", "Before it searches outside in a chat that can read things of yours"),
    el("h3", {}, "What can go wrong"), say("It can misunderstand you, and do that up to 20 times", "Not everything can be undone here. What can't, you clean up by hand in its app", "A wrong event or note can look like one of yours later"),
    el("p", {}, "It ends by itself when a change doesn't work, when you leave this chat or switch the connection, and as soon as words from outside come in, like a mail or an event."),
    el("p", {}, "Type AUTO to turn it on."), form, el("div", { class: "dialog-actions" }, acButton("Cancel", closeModal, "button-secondary"), on)));
  typed.focus();
}

function acAuto(c, got) {
  const was = c.auto?.on;
  c.auto = { ...got, until: Date.now() + (got.seconds || 0) * 1000 };
  if (was && !got.on && got.ended && c === ac.chat) toast(got.ended);
  acPaintAuto(c);
}
async function acAutoOff(c, quietly) {
  if (!c?.auto?.on) return;
  c.auto = { on: false };
  acPaintAuto(c);
  const got = await acPost("chat/auto", { chat: c.id, on: false }, quietly ? el("p") : null);
  if (got && !quietly) acAuto(c, got);
  else if (!got && !quietly) toast("adlerOS's server didn't answer. Auto mode ends by itself within a minute.");
}
function acPaintAuto(c) {
  const bar = $("ac-auto");
  if (!bar || c !== ac.chat) return;
  bar.hidden = !c.auto?.on;
  if (bar.hidden) return bar.replaceChildren();
  if (!bar.childElementCount) bar.append(el("strong", {}, "Auto mode is on"), el("span", { id: "ac-auto-left" }), acButton("Stop it", () => acAutoOff(ac.chat), "ac-auto-stop"));
  const left = Math.max(0, Math.round((c.auto.until - Date.now()) / 1000));
  $("ac-auto-left").textContent = `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")} and ${c.auto.left} change${c.auto.left === 1 ? "" : "s"} left`;
}
// Every second the bar, and every ten the server, which ends it when nobody asks.
function acAutoTick() {
  const c = ac.chat;
  if (!c?.auto?.on) return;
  acPaintAuto(c);
  if (++ac.ticks % 10 && c.auto.until > Date.now()) return;
  acGet(`chat/auto?id=${encodeURIComponent(c.id)}`).then((got) => { if (c.auto?.on) acAuto(c, got); }, () => {});
}
