// Automations: making one, in three steps (When, If, Do) and a try on last
// week. The steps are built from what the apps and tools say of themselves
// (/api/automations/parts), so a new app is in them by itself. Nothing is
// saved, and nothing runs, before you press a button at the end.
// Uses $, el, toast, openModal, closeModal; automations.js, acButton, acFields,
// acAppIcon, acPlain, acWord.
"use strict";

const AU_STEPS = ["When", "If", "Do", "Try it"];
const AU_DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const AU_HOW = { has: ["has the word", "doesn't have the word"], is: ["is", "isn't"], one_of: ["is one of", "isn't one of"], before: ["is before", "isn't before"], after: ["is after", "isn't after"] };
const AU_LONG = ["text", "description", "notes", "note"]; // these get more than a line

const auPart = (list, id) => au.parts[list].find((x) => x.id === id);

function auForm(from = null, step = 0) {
  const copy = JSON.parse(JSON.stringify(from || {}));
  au.view = "form";
  au.step = step;
  au.draft = { id: copy.id, name: copy.name && copy.name !== copy.sentence ? copy.name : "", on: Boolean(copy.on), when: copy.when || { kind: "event", app: "", event: "" }, if: copy.if || [], do: copy.do || [], touched: false };
  auStep();
}
const auTouched = () => { au.draft.touched = true; };
const auHappens = () => au.draft.when.kind === "event";

// A step's page. Each draws itself from the draft and writes into it.
function auStep(step = au.step) {
  au.step = step;
  const d = au.draft, go = (n) => { auStep(n); $("au-title")?.focus(); };
  const steps = el("nav", { class: "au-steps", "aria-label": "Steps" }, ...AU_STEPS.map((name, n) => acButton(name, () => go(n), n === step ? "on" : "", n === step ? { "aria-current": "step" } : {})));
  const body = el("div", { class: "au-step" });
  [auWhenStep, auIfStep, auDoStep, auTryStep][step](body);
  $("au-main").replaceChildren(auHead(["When does it begin?", "Only if…", "What should it do?", "Try it, then save"][step], d.id ? "Change an automation" : "A new automation"), steps, body,
    ...(step < 3 ? [el("footer", { class: "au-foot" }, ...(step ? [acButton("Back", () => go(step - 1), "mu-button secondary")] : []), acButton("Next", () => go(step + 1), "mu-button primary"))] : []));
  $("au-main").scrollTop = 0;
}

// A select: [value, name] or [group's name, [[value, name], …]].
function auSelect(label, options, value, run, more = {}) {
  const one = ([v, name]) => el("option", { value: v, ...(String(v) === String(value) ? { selected: "" } : {}) }, name);
  const s = el("select", { class: "field-input", "aria-label": label, ...more }, ...options.map((o) => (Array.isArray(o[1]) ? el("optgroup", { label: o[0] }, ...o[1].map(one)) : one(o))));
  s.value = value ?? "";
  s.addEventListener("change", () => { auTouched(); run(s.value); });
  return s;
}
function auInput(label, type, value, run, more = {}) {
  const i = el("input", { class: "field-input", type, "aria-label": label, autocomplete: "off", ...more });
  i.value = value ?? "";
  i.addEventListener("input", () => { auTouched(); run(i.value); });
  return i;
}
// The days of the week, each pressed or not. on: [0 for Monday, …].
function auDays(on, run) {
  const box = el("div", { class: "au-days", role: "group", "aria-label": "Days" });
  const draw = () => box.replaceChildren(...AU_DAYS.map((name, n) => acButton(name, () => { on = on.includes(n) ? on.filter((x) => x !== n) : [...on, n].sort(); auTouched(); run(on); draw(); box.children[n].focus(); }, "chip-button", { "aria-pressed": String(on.includes(n)) })));
  draw();
  return box;
}
const auField = (label, input, ...more) => el("div", { class: "au-field" }, el("span", { "aria-hidden": "true" }, label), input, ...more);

// -------------------------------------------------------------------- when

function auWhenStep(body) {
  const d = au.draft, again = () => auStep(0);
  const daily = { kind: "time", how: "daily", at: "08:00", days: [0, 1, 2, 3, 4] };
  const kind = (k, name) => acButton(name, () => { if (d.when.kind === k) return; auTouched(); d.when = k === "event" ? { kind: "event", app: "", event: "" } : daily; again(); }, "chip-button", { "aria-pressed": String(d.when.kind === k) });
  body.append(el("div", { class: "au-kinds", role: "group", "aria-label": "What begins it" }, kind("event", "Something happens"), kind("time", "It's a time")));
  const w = d.when;
  if (w.kind === "event") {
    const apps = au.parts.apps.filter((a) => Object.keys(a.events).length), app = auPart("apps", w.app);
    body.append(auField("What happens", auSelect("What happens", [["", "Pick one"], ...apps.map((a) => [a.name, Object.entries(a.events).map(([id, says]) => [`${a.id} ${id}`, says])])], w.app ? `${w.app} ${w.event}` : "", (v) => { const [a, e] = v.split(" "); Object.assign(w, { app: a, event: e || "" }); again(); })));
    if (app?.outside) body.append(el("p", { class: "au-note" }, `What's in ${app.name} is written by others. Their words can fill in a title or a note, and they never decide what's done.`));
    if (app) body.append(el("p", { class: "au-note" }, "It counts from the moment you turn it on, not what was there before."));
    return;
  }
  body.append(auField("How often", auSelect("How often", [["daily", "On days of the week"], ["hours", "Every few hours"], ["date", "Once, on a date"]], w.how, (how) => {
    d.when = how === "daily" ? daily : how === "hours" ? { kind: "time", how, every: 6 } : { kind: "time", how, day: "", at: "08:00" };
    again();
  })));
  if (w.how === "hours") body.append(auField("Every", auSelect("Every", au.parts.hours.map((h) => [h, h === 1 ? "hour" : `${h} hours`]), w.every, (v) => { w.every = Number(v); })));
  if (w.how === "date") body.append(auField("Day", auInput("Day", "date", w.day, (v) => { w.day = v; })));
  if (w.how === "daily") body.append(auField("Days", auDays(w.days, (days) => { w.days = days; })));
  if (w.how !== "hours") body.append(auField("At", auInput("At", "time", w.at, (v) => { w.at = v; })));
  body.append(el("p", { class: "au-note" }, "A time that passes while adlerOS is off isn't made up for."));
}

// ---------------------------------------------------------------------- if

function auIfStep(body) {
  const d = au.draft, facts = au.parts.facts.filter((f) => auHappens() || f.always);
  const fresh = (f) => ({ what: f.id, how: f.kind === "weekday" ? "one_of" : f.how.includes("has") ? "has" : f.how[0], to: { yes: true, now: true, weekday: [] }[f.kind] ?? "", ...(f.kind === "now" ? { app: "calendar" } : {}) });
  body.append(el("p", { class: "au-note" }, d.if.length ? "All of these have to be so." : "Without a condition it runs every time."),
    ...d.if.map((c, n) => {
      const f = auPart("facts", c.what), row = el("div", { class: "td-part au-if", role: "group", "aria-label": `Condition ${n + 1}` });
      row.append(auSelect("What", facts.map((x) => [x.id, acWord(x.says)]), c.what, (v) => { d.if[n] = fresh(auPart("facts", v)); auStep(1); }), ...auCompare(c, f),
        acButton("Remove", () => { auTouched(); d.if.splice(n, 1); auStep(1); }, "chip-button", { "aria-label": `Remove condition ${n + 1}` }));
      return row;
    }), acButton("Add a condition", () => { auTouched(); d.if.push(fresh(facts[0])); auStep(1); }, "mu-button secondary"));
}
function auCompare(c, f) {
  const not = (v) => { if (v) c.not = true; else delete c.not; };
  if (f.kind === "yes") return [auSelect("Is it", [["1", "yes"], ["", "no"]], c.to !== Boolean(c.not) ? "1" : "", (v) => { delete c.not; c.to = Boolean(v); })];
  if (f.kind === "now") return [auSelect("There is", [["1", "there's something"], ["", "there's nothing"]], c.to !== Boolean(c.not) ? "1" : "", (v) => { delete c.not; c.to = Boolean(v); }), auSelect("In", au.parts.apps.filter((a) => a.between).map((a) => [a.id, `in ${a.name}`]), c.app, (v) => { c.app = v; }),
    auInput("With the word", "text", c.word, (v) => { if (v.trim()) c.word = v; else delete c.word; }, { placeholder: "with any word, or this one", maxlength: "200" })];
  const how = auSelect("How", (f.kind === "weekday" ? ["one_of"] : f.how).flatMap((h) => AU_HOW[h].map((name, i) => [`${h}${i ? " not" : ""}`, name])), `${c.how}${c.not ? " not" : ""}`, (v) => {
    const [h, n] = v.split(" "), turned = (h === "one_of") !== (c.how === "one_of");
    c.how = h;
    not(n);
    if (turned) { c.to = h === "one_of" ? [c.to].filter(Boolean) : c.to[0] || ""; auStep(1); }
  });
  if (f.kind === "weekday") return [how, auDays([c.to].flat(), (days) => { c.to = days; })];
  if (c.how === "one_of") return [how, auInput("These, with commas between", "text", c.to.join(", "), (v) => { c.to = v.split(",").map((x) => x.trim()).filter(Boolean); }, { placeholder: "these, with commas between" })];
  return [how, auInput("Compared with", { day: "date", time: "time" }[f.kind] || "text", c.to, (v) => { c.to = v; }, { maxlength: "200" })];
}

// ---------------------------------------------------------------------- do

function auDoStep(body) {
  const d = au.draft, groups = new Map();
  for (const t of au.parts.tools) { const g = t.appName || "adlerOS"; groups.set(g, [...(groups.get(g) || []), [t.id, t.level > 2 ? `${t.title} (needs your yes)` : t.title]]); }
  const pick = (value, run) => auSelect("What it does", [["", "Pick one"], ...groups], value, run);
  body.append(...d.do.map((one, n) => {
    const tool = auPart("tools", one.tool), box = el("section", { class: `td-part au-do${tool?.level > 2 ? " wide" : ""}`, "aria-label": `Action ${n + 1}` });
    box.append(el("div", { class: "au-if" }, pick(one.tool, (v) => { d.do[n] = { tool: v, args: {} }; auStep(2); }), acButton("Remove", () => { auTouched(); d.do.splice(n, 1); auStep(2); }, "chip-button", { "aria-label": `Remove action ${n + 1}` })));
    if (!tool) return box;
    box.append(el("p", { class: "au-note" }, tool.about), ...(tool.level > 2 ? [el("p", { class: "au-serious" }, "This is a serious one. You're shown what it touches and asked before it's saved.")] : []), ...tool.takes.map((t) => auArg(one.args, t)));
    return box;
  }));
  if (!d.do.length) body.append(auField("First", pick("", (v) => { d.do.push({ tool: v, args: {} }); auStep(2); })));
  else if (d.do.length < 5) body.append(acButton("And then…", () => { auTouched(); d.do.push({ tool: "", args: {} }); auStep(2); }, "mu-button secondary"));
}

function auArg(args, t) {
  const label = acWord(t.name), put = (v) => { if (v === "" || v === null) delete args[t.name]; else args[t.name] = v; };
  const words = (v) => v.split(",").map((x) => x.trim()).filter(Boolean);
  if (t.kind === "yes") return auField(label, auSelect(label, [["", t.needed ? "Pick one" : "As it is"], ["1", "Yes"], ["0", "No"]], args[t.name] === undefined ? "" : args[t.name] ? "1" : "0", (v) => put(v === "" ? "" : v === "1")), el("small", {}, t.about));
  const more = { ...(t.needed ? { required: "" } : {}), ...(t.kind === "day" || t.kind === "time" ? { placeholder: t.kind === "day" ? "2027-01-31" : "2027-01-31T15:00" } : {}) };
  let input;
  if (t.kind === "text" && AU_LONG.includes(t.name)) {
    input = el("textarea", { class: "field-input", rows: "3", "aria-label": label, ...more });
    input.value = args[t.name] || "";
    input.addEventListener("input", () => { auTouched(); put(input.value); });
  } else input = auInput(label, t.kind === "number" ? "number" : "text", Array.isArray(args[t.name]) ? args[t.name].join(", ") : args[t.name], (v) => put(t.kind === "number" ? (v === "" ? "" : Number(v)) : t.kind === "words" ? (words(v).length ? words(v) : "") : v), more);
  const extra = [];
  const into = (text) => { const at = input.selectionStart ?? input.value.length; input.value = input.value.slice(0, at) + text + input.value.slice(input.selectionEnd ?? at); auTouched(); put(input.value); input.focus(); };
  const fields = t.fields.map((id) => auPart("fields", id)).filter((f) => auHappens() || f.always);
  if (fields.length) extra.push(el("div", { class: "au-chips", role: "group", "aria-label": `Fill in ${label}` }, ...fields.map((f) => acButton(f.says, () => into(`{${f.id}}`), `chip-button${f.outside ? " outside" : ""}`, { title: f.outside ? `{${f.id}}: these can be somebody else's words` : `{${f.id}}` }))));
  if (fields.some((f) => f.outside)) extra.push(el("small", { class: "au-outside" }, "The marked ones can be words from outside. Here they're only text."));
  if (t.hints.length) extra.push(el("div", { class: "au-chips", role: "group", "aria-label": label }, ...t.hints.map((h) => acButton(h, () => { input.value = h; auTouched(); put(h); }))));
  if (t.pick) {
    const name = el("small", { class: "au-picked", dir: "auto" });
    if (args[t.name]) auAsk(`/things?${new URLSearchParams({ kind: t.pick, key: args[t.name] })}`, null, name).then((got) => { if (got?.things[0]) name.replaceChildren(...acPlain(got.things[0].title)); });
    extra.push(acButton("Find it…", () => auFind(t, (x) => { const v = t.kind === "number" ? Number(x.key) : x.key; input.value = v; auTouched(); put(v); name.replaceChildren(...acPlain(x.title)); })), name);
  }
  return auField(t.needed ? label : `${label} (if you want)`, input, el("small", {}, t.about), ...extra);
}

// Finding the thing an action is about, by its name.
function auFind(t, take) {
  const words = el("input", { class: "field-input wide-input", type: "search", placeholder: "Its name", "aria-label": "Its name" }), list = el("div", { class: "au-found" }), say = el("p", { class: "au-note", role: "status" }), form = el("form", {}, words);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!words.value.trim()) return;
    say.textContent = "Looking…";
    const got = await auAsk(`/things?${new URLSearchParams({ kind: t.pick, q: words.value })}`, null, say);
    if (!got) return;
    say.textContent = got.things.length ? "" : "Nothing by that name.";
    list.replaceChildren(...got.things.map((x) => acButton(el("span", { dir: "auto" }, el("b", {}, ...acPlain(x.title)), el("small", {}, ...acPlain([x.about, x.starts].filter(Boolean).join(", ")))), () => { closeModal(); take(x); }, "au-open")));
  });
  openModal(el("div", { class: "dialog material ac-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Find it" }, el("h2", {}, "Which one?"), form, say, list, el("div", { class: "dialog-actions" }, acButton("Cancel", closeModal, "button-secondary"))));
  words.focus();
}

// ------------------------------------------------------------ try, and save

const auGiven = () => { const { id, name, when, if: ifs, do: does } = au.draft; return { ...(id ? { id } : {}), name, when, if: ifs, do: does.filter((x) => x.tool) }; };

function auTryStep(body) {
  const d = au.draft, out = el("div", { class: "au-tried", role: "status" }, el("p", { class: "au-note" }, "Looking at last week…")), say = el("p", { class: "au-wrong", role: "alert" });
  const save = (label, on, cls) => { const b = acButton(label, async () => { b.disabled = true; await auSave(on, say); b.disabled = false; }, `mu-button ${cls}`); return b; };
  body.append(el("p", { class: "au-note" }, "This is what it would have done in the last seven days. Nothing is done here."), out, auField("Name", auInput("Name", "text", d.name, (v) => { d.name = v; }, { maxlength: "120", placeholder: "Its sentence, when left empty" })), say,
    el("footer", { class: "au-foot" }, acButton("Back", () => auStep(2), "mu-button secondary"), save("Save, leave it off", false, "secondary"), save("Save and turn it on", true, "primary")));
  auAsk("/test", auGiven(), out).then((got) => { if (got && out.isConnected) auTried(out, got); });
}
function auTried(out, got) {
  const many = (n, one) => `${n} ${n === 1 ? one : `${one}s`}`;
  out.replaceChildren(el("p", { dir: "auto" }, el("b", {}, ...acPlain(got.sentence))), el("p", {}, `It would have run ${many(got.would, "time")}, out of ${many(got.looked, "time")} it began.`),
    ...(got.often ? [el("p", { class: "au-wrong" }, "That's more than 20 times within an hour, so it would have turned itself off.")] : []),
    ...(got.unknown ? [el("p", { class: "au-wrong" }, `${many(got.unknown, "time")} it couldn't be said, because an app didn't answer.`)] : []), ...(got.own ? [el("p", {}, `${many(got.own, "time")} it was its own doing, which never begins it.`)] : []),
    ...(got.full ? [el("p", {}, "So much happened there that only the newest part was looked at.")] : []),
    el("ol", { class: "au-runs" }, ...got.rows.map((r) => el("li", { class: "td-part" }, el("small", {}, auWhen(r.at)), el("p", { class: "au-because", dir: "auto" }, ...acPlain(r.because)),
      ...r.do.map((one) => el("details", { class: "au-did" }, el("summary", {}, acAppIcon(one.app || "automations"), el("span", {}, one.title)), one.wrong ? el("p", { class: "au-wrong" }, ...acPlain(one.wrong)) : acFields(one.fields)))))));
}

async function auSave(on, say) {
  const given = { ...auGiven(), on };
  say.textContent = "";
  let got = await auAsk("/save", given, say);
  if (got?.asks) {
    const yes = await auWarn(got.asks);
    got = yes && await auAsk("/save", { ...given, yes }, say);
    if (got?.asks) { say.textContent = "It changed in the meantime. Press save again."; return; }
  }
  if (!got) return;
  au.draft = null;
  auTake(got);
  auList();
  toast(on ? "It's on, from now." : "Saved. It's off until you turn it on.");
}
