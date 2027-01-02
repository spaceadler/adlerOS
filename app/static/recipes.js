// Recipes: what's in Mealie, to cook from. Recipes has them all with a search,
// a recipe scales to how many you are, its times start a timer in Clock, and
// Cook shows one step at a time and keeps the screen on. This week is Mealie's
// plan, and Shopping its lists.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, openModal, closeModal, confirmDialog, tdYmd, tdLine, lbPlus, lbMonday,
// lkGet, storeHas, clStartTimer, moMany, serviceApp, LB_ICONS, WR_ICONS,
// lkItems, lkSection, LK_MAKE.
"use strict";

const RP_VIEWS = [["recipes", "Recipes"], ["week", "This week"], ["shopping", "Shopping"]];
const RP_MEALS = { breakfast: "Breakfast", lunch: "Lunch", dinner: "Dinner", side: "Side", snack: "Snack", drink: "Drink", dessert: "Dessert" };
const rp = { built: false, view: "recipes", slug: "", all: null, status: null, q: "", tag: "", monday: null, list: "", people: 0, ask: 0, awake: null };

// slug: that recipe's page. view: week or shopping.
function openRecipes({ slug = "", view = "" } = {}) {
  rpBuild();
  Object.assign(rp, { view: slug ? "recipe" : view || "recipes", slug, monday: lbMonday(new Date()) });
  openWindow("recipes");
  rpLoad();
}
function closeRecipes() { rpSleep(); closeWindow("recipes"); }
function toggleRecipes() { toggleWindow("recipes", openRecipes); }

function rpBuild() {
  if (rp.built) return;
  rp.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Recipes" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeRecipes);
  document.body.insertBefore(el("section", { id: "recipes", class: "sheet music-app today-app recipes-app", "aria-label": "Recipes", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "rp-main", tabindex: "-1" })), $("modal"));
  registerWindow("recipes", { title: "Recipes", close: closeRecipes, hide: closeRecipes, dock: "recipes", size: [1000, 780] });
}

const rpAsk = (path, more) => lkGet(`/api/recipes${path}${more ? `?${new URLSearchParams(more)}` : ""}`);
async function rpChange(what) {
  const { status, body } = await api("/api/recipes/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status !== 200) { toast(body?.error || "adlerOS's server didn't answer."); return null; }
  return body;
}
const rpButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };

async function rpLoad() {
  const main = $("rp-main"), ask = ++rp.ask;
  if (!rp.all) main.replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  try {
    rp.status = await rpAsk("/status");
    if (ask !== rp.ask) return;
    if (!rp.status.configured) return rpEmpty();
    if (rp.view !== "recipe") rp.all = (await rpAsk("")).recipes;
    if (ask === rp.ask) await rpDraw();
  } catch (e) { if (ask === rp.ask) main.replaceChildren(rpHead("Recipes", ""), el("p", { class: "td-none" }, e.message)); }
}
async function rpDraw() {
  rpSleep();
  $("rp-main").scrollTop = 0;
  await { recipes: rpList, recipe: rpRecipe, week: rpWeek, shopping: rpShopping }[rp.view]();
}
function rpGo(slug) { Object.assign(rp, { view: "recipe", slug, people: 0 }); rpLoad(); }

function rpEmpty() {
  const absent = rp.status.error === "noapp";
  $("rp-main").replaceChildren(el("header", { class: "td-head" }, el("div", {}, el("h1", {}, "Recipes"))), el("div", { class: "td-part wr-empty" },
    el("p", {}, absent ? `Recipes shows what's in Mealie, a recipe book on your own machine that takes a recipe from almost any website.${storeHas("mealie") ? " Install it from the App Store." : " Install it, then look here again."}` : "Mealie is installed. With an API token of yours, its recipes, your week and your shopping lists are here."),
    absent ? rpButton("Look again", rpLoad) : rpButton("Connect Mealie", rpConnect)));
}

function rpHead(title, small, ...buttons) {
  const views = el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...RP_VIEWS.map(([id, name]) => { const b = el("button", { type: "button", "aria-pressed": String(rp.view === id || (id === "recipes" && rp.view === "recipe")) }, name); b.addEventListener("click", () => { rp.view = id; rpLoad(); }); return b; }));
  return el("header", { class: "td-head" }, el("div", {}, el("p", {}, small), el("h1", { dir: "auto" }, title)), ...buttons, views);
}

// ----------------------------------------------------------------- them all

const rpPhoto = (r, big) => (r.photo ? el("img", { src: `/api/recipes/photo?${new URLSearchParams({ id: r.id, ...(big ? { size: "big" } : {}) })}`, alt: "", loading: "lazy" }) : el("span", { class: "rp-none", "aria-hidden": "true" }, (r.name[0] || "?").toUpperCase()));

function rpList() {
  const count = new Map();
  for (const r of rp.all) for (const t of r.tags) count.set(t, (count.get(t) || 0) + 1);
  if (!count.has(rp.tag)) rp.tag = "";
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: "Search your recipes", "aria-label": "Search your recipes", spellcheck: "false", value: rp.q }), grid = el("div", { class: "rp-grid" }), chips = el("div", { class: "lp-chips rp-tags" });
  const draw = () => {
    const words = rp.q.trim().toLowerCase().split(/\s+/).filter(Boolean), found = rp.all.filter((r) => (!rp.tag || r.tags.includes(rp.tag)) && words.every((w) => `${r.name} ${r.about} ${r.tags.join(" ")}`.toLowerCase().includes(w)));
    grid.replaceChildren(...found.slice(0, 300).map((r) => {
      const b = el("button", { type: "button", class: "rp-card" }, rpPhoto(r), el("b", { dir: "auto" }, r.name), el("small", { dir: "auto" }, [r.time, r.tags.slice(0, 2).join(", ")].filter(Boolean).join(" · ")));
      b.addEventListener("click", () => rpGo(r.slug));
      return menuOn(b, () => [{ label: "Open", run: () => rpGo(r.slug) }, { label: "Plan it…", run: () => rpPlan({ recipe: r }) }, { label: "I made it today", run: async () => { if (await rpChange({ do: "made", slug: r.slug })) toast("Kept in Mealie."); } }, ...lkItems(LK_MAKE.recipe(r)), { label: "Copy the name", run: () => copyText(r.name) }]);
    }), ...(found.length ? [] : [el("p", { class: "td-none" }, rp.all.length ? "None of your recipes has that." : "No recipes yet. Give Add a recipe the address of one you like.")]));
    chips.replaceChildren(...[...count].sort((a, b) => b[1] - a[1]).slice(0, 12).map(([t]) => { const b = rpButton(t, () => { rp.tag = rp.tag === t ? "" : t; draw(); }, ""); b.setAttribute("aria-current", String(rp.tag === t)); return b; }));
  };
  find.addEventListener("input", () => { rp.q = find.value; draw(); });
  draw();
  $("rp-main").replaceChildren(rpHead("Recipes", moMany(rp.all.length, "recipe"), rpButton("Add a recipe", rpImport)), sgLine("recipes"), find, ...(count.size ? [chips] : []), grid);
}

function rpImport() {
  const url = el("input", { class: "field-input wide-input", type: "url", placeholder: "https://…", "aria-label": "The recipe's address", spellcheck: "false" });
  rpDialog("Add a recipe", "The address of the page it's on. Mealie takes the recipe out of it, without the rest.", url, "Add", async (error) => {
    const { status, body } = await api("/api/recipes/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ do: "import", url: url.value.trim() }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { error.textContent = status === 400 ? "That isn't an address." : "Mealie found no recipe on that page."; return false; }
    rpGo(body.slug);
    return true;
  });
}

// ------------------------------------------------------------------- one

// 0.5 as ½, 1.25 as 1 ¼, and the rest short.
function rpAmount(n) {
  const whole = Math.floor(n + 0.01), part = n - whole, near = [[0.25, "¼"], [1 / 3, "⅓"], [0.5, "½"], [2 / 3, "⅔"], [0.75, "¾"]].find(([v]) => Math.abs(v - part) < 0.02);
  if (near && n < 20) return [whole || "", near[1]].filter(Boolean).join(" ");
  return (n >= 20 ? Math.round(n) : Math.round(n * 10) / 10).toLocaleString();
}
// An ingredient for this many times the recipe. One Mealie hasn't taken apart
// has no amount to change, so it's said as it's written.
const rpSays = (i, times) => (i.quantity && (i.food || i.unit) ? [rpAmount(i.quantity * times), i.unit, i.food, i.note && (i.food ? `(${i.note})` : i.note)].filter(Boolean).join(" ") : i.display);

// Text with each time in it ("20 minutes") as a button that starts a timer.
function rpTimed(text, name) {
  const out = [], time = /(\d+(?:[.,]\d+)?)(?:\s*(?:-|–|to|bis)\s*(\d+(?:[.,]\d+)?))?\s*(hours?|hrs?|stunden?|minutes?|mins?|minuten|min|seconds?|secs?|sekunden)\b/gi;
  let at = 0;
  for (const m of text.matchAll(time)) {
    const n = Number(m[1].replace(",", ".")), seconds = n * (/^(h|st)/i.test(m[3]) ? 3600 : /^m/i.test(m[3]) ? 60 : 1);
    if (!seconds || seconds > 86400) continue;
    out.push(text.slice(at, m.index), rpButton(m[0], () => { clStartTimer(seconds * 1000, name, "Bells"); toast(`A timer for ${m[0]} runs in Clock.`); }, "rp-time"));
    at = m.index + m[0].length;
  }
  return [...out, text.slice(at)];
}

async function rpRecipe() {
  const ask = ++rp.ask, r = await rpAsk("/one", { slug: rp.slug });
  if (ask !== rp.ask) return;
  const most = r.servings || 0;
  rp.people ||= most;
  const times = () => (most ? rp.people / most : 1), list = el("ul", { class: "rp-parts" }), many = el("output", {}), step = (label, n) => { const b = rpButton(label, () => { rp.people = Math.max(1, rp.people + n); draw(); }, "rp-step"); b.setAttribute("aria-label", n > 0 ? "For one more" : "For one fewer"); return b; };
  const draw = () => {
    many.textContent = `For ${rp.people}`;
    list.replaceChildren(...r.ingredients.flatMap((i) => { const tick = el("input", { type: "checkbox" }); return [...(i.title ? [el("li", { class: "rp-title", dir: "auto" }, i.title)] : []), ...(rpSays(i, times()) ? [el("li", {}, el("label", {}, tick, el("span", { dir: "auto" }, rpSays(i, times()))))] : [])]; }));
  };
  draw();
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(WR_ICONS.more));
  more.addEventListener("click", () => {
    const b = more.getBoundingClientRect(), web = (url) => window.open(url, "_blank", "noopener,noreferrer");
    openMenu(b.left, b.bottom + 4, [{ label: "I made it today", run: async () => { if (await rpChange({ do: "made", slug: r.slug })) { toast("Kept in Mealie."); rpLoad(); } } }, ...(/^https?:/.test(r.from) ? [{ label: "Where it's from", run: () => web(r.from) }] : []), ...lkItems(LK_MAKE.recipe(r)), { label: "Change it in Mealie", run: () => web(`${serviceApp("mealie")?.url || rp.status.url}/g/home/r/${encodeURIComponent(r.slug)}`) }]);
  });
  $("rp-main").replaceChildren(el("header", { class: "td-head" }, rpButton("‹ Recipes", () => { rp.view = "recipes"; rpLoad(); }), el("div", {}, el("p", { dir: "auto" }, r.tags.join(", ")), el("h1", { dir: "auto" }, r.name)), ...(r.steps.length ? [rpButton("Cook", () => rpCook(r), "button-primary")] : []), rpButton("Plan it", () => rpPlan({ recipe: r })), rpButton("Buy for it", (e) => rpBuy(r, times(), e)), more),
    el("div", { class: "rp-top" }, el("div", { class: "rp-photo" }, rpPhoto(r, true)), el("div", {}, r.about ? el("p", { dir: "auto" }, r.about) : "", el("dl", { class: "rp-facts" }, ...[["Prepare", r.prep], ["Cook", r.cook], ["In all", r.time], ["Makes", r.yield], ["Last made", r.made && new Date(r.made).toLocaleDateString([], { day: "numeric", month: "long", year: "numeric" })]].filter(([, v]) => v).flatMap(([k, v]) => [el("dt", {}, k), el("dd", { dir: "auto" }, String(v))])))),
    el("div", { class: "rp-two" }, el("section", { class: "td-part" }, el("div", { class: "rp-for" }, el("h2", { class: "lb-title" }, "Ingredients"), ...(most ? [step("−", -1), many, step("+", 1)] : [])), list),
      el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "Steps"), el("ol", { class: "rp-steps" }, ...r.steps.map((s) => el("li", { dir: "auto" }, s.title ? el("b", {}, s.title) : "", ...rpTimed(s.text, r.name)))), ...r.notes.map((n) => el("p", { class: "rp-note", dir: "auto" }, n.title ? el("b", {}, n.title) : "", n.text)))),
    el("section", { class: "td-part" }, lkSection(LK_MAKE.recipe(r), { seen: true })));
}

// One step at a time, large, with the screen kept on.
function rpCook(r) {
  let at = 0;
  const main = $("rp-main"), text = el("div", { class: "rp-now", dir: "auto", "aria-live": "polite" }), where = el("p", {}), before = rpButton("Before", () => go(-1), "button-secondary"), next = rpButton("Next", () => go(1), "button-primary");
  const go = (n) => {
    if (at + n >= r.steps.length) { rpSleep(); return rpRecipe(); }
    at = Math.max(0, at + n);
    const s = r.steps[at];
    where.textContent = `${r.name}, step ${at + 1} of ${r.steps.length}`;
    before.disabled = !at;
    next.textContent = at === r.steps.length - 1 ? "Done" : "Next";
    text.replaceChildren(s.title ? el("b", {}, s.title) : "", ...rpTimed(s.text, r.name));
  };
  const most = r.servings || 0, times = most ? rp.people / most : 1;
  const box = el("div", { class: "rp-cook", tabindex: "-1" }, el("header", { class: "td-head" }, rpButton("‹ The recipe", () => { rpSleep(); rpRecipe(); }), el("div", {}, where)), text, el("div", { class: "rp-moves" }, before, next),
    el("details", { class: "td-part wr-fold" }, el("summary", {}, `Ingredients${most ? ` for ${rp.people}` : ""}`), ...r.ingredients.map((i) => el("p", { dir: "auto" }, rpSays(i, times)))));
  box.addEventListener("keydown", (e) => { const n = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (n) { e.preventDefault(); e.stopPropagation(); go(n); } });
  main.replaceChildren(box);
  go(0);
  box.focus();
  navigator.wakeLock?.request("screen").then((l) => { if (box.isConnected) rp.awake = l; else l.release(); }).catch(() => {}); // not over plain HTTP
}
function rpSleep() { rp.awake?.release().catch(() => {}); rp.awake = null; }

// --------------------------------------------------------------- this week

// One of the week's meals. off: its button that takes it off the plan.
const rpMealRow = (p, off) => el("div", { class: "rp-meal" }, tdLine({ title: p.title, sub: RP_MEALS[p.meal] || "", menu: () => [...lkItems(LK_MAKE.meal(p)), { label: "Take off the plan", destructive: true, run: () => off.click() }], run: () => (p.recipe ? rpGo(p.recipe.slug) : rpPlan({ day: p.day, meal: p.meal })) }), off);
async function rpWeek() {
  const ask = ++rp.ask, from = rp.monday, to = lbPlus(from, 6), { plan } = await rpAsk("/plan", { from: tdYmd(from), to: tdYmd(to) }), today = tdYmd(new Date());
  if (ask !== rp.ask) return;
  const nav = (label, icon, n) => { const b = el("button", { type: "button", class: "mu-icon", title: label, "aria-label": label }, svg(icon)); b.addEventListener("click", () => { rp.monday = lbPlus(rp.monday, n); rpDraw(); }); return b; }, day = (d) => d.toLocaleDateString([], { day: "numeric", month: "short" });
  $("rp-main").replaceChildren(rpHead(from <= new Date() && today <= tdYmd(to) ? "This week" : `${day(from)} to ${day(to)}`, moMany(plan.length, "meal"), nav("The week before", LB_ICONS.left, -7), nav("The week after", LB_ICONS.right, 7)),
    el("div", { class: "rp-week" }, ...Array.from({ length: 7 }, (_, i) => lbPlus(from, i)).map((d) => {
      const ymd = tdYmd(d);
      return el("section", { class: `td-part${ymd === today ? " now" : ""}` }, el("h2", { class: "lb-title" }, d.toLocaleDateString([], { weekday: "long", day: "numeric" })), ...plan.filter((p) => p.day === ymd).map((p) => {
        const off = el("button", { type: "button", class: "lk-x", title: "Take it off the plan", "aria-label": `Take ${p.title} off the plan` }, svg(LB_ICONS.close));
        off.addEventListener("click", async () => { if (await rpChange({ do: "unplan", id: p.id })) rpDraw(); });
        return rpMealRow(p, off);
      }), rpButton("+ Add", () => rpPlan({ day: ymd }), "lk-add"));
    })));
}

function rpPlan({ day = tdYmd(new Date()), meal = "dinner", recipe = null }) {
  const what = el("input", { class: "field-input wide-input", type: "text", placeholder: "A recipe, or anything, like leftovers", value: recipe?.name || "", list: "rp-names", "aria-label": "What", ...(recipe ? { readonly: "" } : {}) }), when = el("input", { class: "field-input wr-date", type: "date", value: day, required: "", "aria-label": "Day" });
  const which = el("select", { class: "field-input", "aria-label": "Meal" }, ...Object.entries(RP_MEALS).map(([v, n]) => el("option", { value: v, ...(v === meal ? { selected: "" } : {}) }, n)));
  rpDialog("Plan a meal", "", [what, el("datalist", { id: "rp-names" }, ...(rp.all || []).map((r) => el("option", { value: r.name }))), el("div", { class: "tp-dates" }, when, which)], "Plan it", async (error) => {
    const known = recipe || (rp.all || []).find((r) => r.name.toLowerCase() === what.value.trim().toLowerCase());
    if (!what.value.trim()) { error.textContent = "Say what it is."; return false; }
    if (!await rpChange({ do: "plan", day: when.value, meal: which.value, ...(known ? { recipe: known.id } : { title: what.value }) })) return false;
    if (rp.view === "week") rpDraw(); else toast("It's on the plan.");
    return true;
  });
}

// --------------------------------------------------------------- shopping

async function rpShopping() {
  const ask = ++rp.ask, { lists } = await rpAsk("/shopping");
  if (ask !== rp.ask) return;
  const on = lists.find((l) => l.id === rp.list) || lists[0], name = async () => { rpDialog("A new list", "", el("input", { class: "field-input wide-input", type: "text", maxlength: "100", value: lists.length ? "" : "Groceries", "aria-label": "Name" }), "Make it", async (error, input) => { if (!input.value.trim()) { error.textContent = "Give it a name."; return false; } if (!await rpChange({ do: "list", name: input.value })) return false; rpDraw(); return true; }); };
  if (!on) return $("rp-main").replaceChildren(rpHead("Shopping", ""), el("div", { class: "td-part wr-empty" }, el("p", {}, "No shopping list yet."), rpButton("Make one", name)));
  const chips = el("div", { class: "lp-chips rp-tags" }, ...lists.map((l) => { const b = rpButton(l.name, () => { rp.list = l.id; rpDraw(); }, ""); b.setAttribute("aria-current", String(l === on)); return b; }), rpButton("+ New list", name, ""));
  const add = el("input", { class: "field-input", type: "text", maxlength: "500", placeholder: "Add something", "aria-label": "Add something" }), form = el("form", { class: "tp-add" }, add);
  form.addEventListener("submit", async (e) => { e.preventDefault(); if (add.value.trim() && await rpChange({ do: "buy", list: on.id, text: add.value })) { await rpDraw(); $("rp-main").querySelector(".tp-add input")?.focus(); } });
  const line = (i) => {
    const tick = el("input", { type: "checkbox" }), off = el("button", { type: "button", class: "lk-x", title: "Remove", "aria-label": `Remove ${i.text}` }, svg(LB_ICONS.close));
    tick.checked = i.done;
    tick.addEventListener("change", async () => { await rpChange({ do: "tick", id: i.id, done: tick.checked }); rpDraw(); });
    off.addEventListener("click", async () => { if (await rpChange({ do: "unbuy", id: i.id })) rpDraw(); });
    return menuOn(el("div", { class: `tp-todo${i.done ? " done" : ""}` }, el("label", {}, tick, el("span", { dir: "auto" }, i.text)), i.label ? el("small", {}, i.label) : "", off),
      () => [{ label: i.done ? "Not bought yet" : "Bought", run: () => tick.click() }, { label: "Copy", run: () => copyText(i.text) }, { label: "Remove", destructive: true, run: () => off.click() }]);
  };
  const left = on.items.filter((i) => !i.done).length;
  $("rp-main").replaceChildren(rpHead("Shopping", left ? `${left} to buy` : "Nothing left to buy"), chips, el("section", { class: "td-part rp-list" }, form, ...on.items.map(line), left ? rpButton("A task for the day you shop…", () => twShop(on)) : ""));
}

async function rpBuy(r, times, e) {
  const at = e.currentTarget.getBoundingClientRect(), put = async (l) => { if (await rpChange({ do: "buy-recipe", list: l.id, recipe: r.id, times })) toast(`On ${l.name}.`); };
  let lists;
  try { ({ lists } = await rpAsk("/shopping")); } catch (x) { return toast(x.message); }
  if (!lists.length) { if (!await rpChange({ do: "list", name: "Groceries" })) return; ({ lists } = await rpAsk("/shopping")); }
  if (lists.length === 1) return put(lists[0]);
  openMenu(at.left, at.bottom + 4, lists.map((l) => ({ label: l.name, run: () => put(l) })));
}

// ------------------------------------------------------------ its dialogs

function rpConnect() {
  const key = el("input", { class: "field-input wide-input", type: "password", placeholder: "API token", autocomplete: "off", spellcheck: "false", "aria-label": "Mealie's API token" });
  rpDialog("Connect Mealie", "Make a token in Mealie, in your profile under API Tokens. It stays on this machine.", key, "Connect", async (error) => {
    const { status, body } = await api("/api/recipes/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: key.value.trim() }) }).catch(() => ({ status: 0 }));
    if (status !== 200 || !body.ok) { error.textContent = body?.error || "adlerOS can't be reached."; return false; }
    toast("Mealie is connected.");
    if (rp.built && isOpen("recipes")) rpLoad();
    return true;
  });
}

function rpDialog(title, about, fields, button, done) {
  const all = [fields].flat(), go = el("button", { type: "submit", class: "button-primary wide" }, button), error = el("p", { class: "error", role: "alert" }), form = el("form", { class: "fe-form" }, ...all, error, el("div", { class: "dialog-actions" }, rpButton("Cancel", closeModal, "button-secondary"), go));
  form.addEventListener("submit", async (e) => { e.preventDefault(); if (go.disabled) return; go.disabled = true; if (await done(error, all[0])) closeModal(); go.disabled = false; });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", {}, title), about ? el("p", {}, about) : "", form));
  all[0].focus();
}
