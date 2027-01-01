// AI's other pages: the connections (where its models are), the one switch for
// changes, and the log of what was changed. A key goes to adlerOS's server and
// never comes back to the page.
// Uses $, el, svg, confirmDialog, toast, openMenu; ai-app.js, ai-app-cards.js.
"use strict";

const AC_FORMATS = { openai: "OpenAI's way (Ollama, LM Studio and most others)", anthropic: "Anthropic's way" };

function acHead(title, back, ...more) {
  return el("header", { class: "ac-head" }, acButton(svg(AC_SVG.back), back, "mu-icon", { title: "Back", "aria-label": "Back" }), el("h1", {}, title), ...more);
}

// ------------------------------------------------------------ connections

async function acSetup() {
  acAt("setup");
  await acCons();
  if (ac.view !== "setup") return;
  const own = { format: "openai", address: "http://", name: "", model: "" }, away = { format: "openai", address: "https://", name: "", model: "" };
  const box = (title, text, label, as) => el("section", { class: "ac-box" }, el("h2", {}, title), ...text.map((t) => el("p", {}, t)), acButton(label, () => acEdit(as), "mu-button primary"));
  const kept = ac.con.connections;
  const change = el("button", { type: "button", class: "switch", role: "switch", "aria-checked": String(ac.con.mayChange), "aria-label": "The AI may change things" }, el("span"));
  change.addEventListener("click", async () => { if (await acConDo("may-change", { on: !ac.con.mayChange })) acSetup(); });
  $("ac-main").replaceChildren(el("div", { class: "ac-page" }, acHead(kept.length ? "Connections" : "Set up AI", acBackToChat),
    ...(kept.length ? [el("p", { class: "ac-lead" }, "One is in use at a time, and only you switch. When it doesn't work, no other one is asked instead."), el("div", { class: "ac-cons" }, ...kept.map(acConRow)),
      el("div", { class: "ac-row" }, acButton("Add one on your own computer", () => acEdit(own), "mu-button secondary"), acButton("Add one from a company", () => acEdit(away), "mu-button secondary")),
      el("section", { class: "ac-box ac-switch" }, el("div", {}, el("h2", {}, "The AI may change things"), el("p", {}, "For every chat at once. When it's off, it can only look, and a change that waits for your yes can't be made.")), change),
      el("div", { class: "ac-row" }, acButton("What it changed", acLog, "mu-button secondary"))]
      : [el("p", { class: "ac-lead" }, "AI answers questions about what's in your apps, and adds or changes things when you say yes. adlerOS doesn't come with a model, so you connect one."),
        el("div", { class: "ac-two" }, box("A model on your own computer", ["Ollama or LM Studio run one for free, on a computer with a good graphics card. Nothing leaves your house.", "Its address is that computer's, like http://my-computer:11434/v1 for Ollama. Ollama listens to other machines only when OLLAMA_HOST is set to 0.0.0.0 on it."], "Connect mine", own),
          box("A key from a company", ["A bigger model, like from OpenAI, Anthropic or OpenRouter. You make a key there and pay them for what you use.", "What you write, and what it looks up in the apps you pick, then leaves your house and goes to them."], "Use a key", away))])));
}

function acConRow(con) {
  const on = ac.con.inUse === con.id, say = el("p", { class: "ac-said", role: "status" });
  const test = acButton("Test", () => acTry(test, say, "connections/test", { id: con.id }));
  return el("article", { class: `ac-con${on ? " on" : ""}` }, el("div", {}, el("strong", {}, ...acPlain(con.name)), el("span", {}, ...acPlain(con.model)), el("small", {}, ...acPlain(con.address), con.hasKey ? ", with a key" : ", without a key"), say),
    el("div", { class: "ac-row" }, on ? el("b", { class: "ac-used" }, "In use") : acButton("Use this one", async () => { if (await acConDo("connections/use", { id: con.id })) acSetup(); }), test, acButton("Edit", () => acEdit(con)),
      acButton("Remove", async () => {
        if (!await confirmDialog({ title: `Remove ${con.name}?`, body: on ? "It's the one in use. Your chats stay, and you pick another connection to go on." : "Its key is forgotten. Your chats stay.", button: "Remove", destructive: true })) return;
        if (await acConDo("connections/remove", { id: con.id })) acSetup();
      })));
}

// A question that can take a while: a model has to be loaded first.
async function acTry(button, say, path, body) {
  button.disabled = true;
  say.className = "ac-said";
  say.textContent = "Asking. The first time can take a minute or two…";
  const got = await acPost(path, body, say);
  button.disabled = false;
  if (!got) { say.classList.add("bad"); return null; }
  say.replaceChildren(...acPlain(got.said || ""));
  say.classList.toggle("bad", !got.ok);
  return got;
}

async function acConDo(path, body) {
  const got = await acPost(path, body);
  if (got) { ac.con = got; acPaintCon(); }
  return got;
}

function acEdit(con) {
  acAt("edit");
  const field = (label, input, hint) => el("label", { class: "ac-field" }, el("span", {}, label), input, ...(hint ? [el("small", {}, hint)] : []));
  const input = (value, more = {}) => el("input", { class: "field-input wide-input", type: "text", value: value || "", spellcheck: "false", autocomplete: "off", autocapitalize: "off", ...more });
  const format = el("select", { class: "field-input wide-input" }, ...Object.entries(AC_FORMATS).map(([id, name]) => el("option", { value: id, ...(con.format === id ? { selected: "" } : {}) }, name)));
  const name = input(con.name, { placeholder: "Like My computer", maxlength: "60" }), address = input(con.address, { inputmode: "url", placeholder: "http://my-computer:11434/v1" });
  const key = input("", { type: "password", autocomplete: "new-password", placeholder: con.hasKey ? "The one that's kept" : "None is needed for most on your own computer" }), model = input(con.model, { placeholder: "Like llama3.1:8b" });
  const found = el("select", { class: "field-input wide-input", "aria-label": "Models it has", hidden: "" }), say = el("p", { class: "ac-said", role: "status" });
  const given = () => ({ ...(con.id ? { id: con.id } : {}), name: name.value, format: format.value, address: address.value, model: model.value, ...(key.value ? { key: key.value } : forget.checked ? { key: "" } : {}) });
  const forget = el("input", { type: "checkbox" });
  format.addEventListener("change", () => { if (format.value === "anthropic" && /^https?:\/\/$|^$/.test(address.value)) address.value = "https://api.anthropic.com"; });
  found.addEventListener("change", () => { if (found.value) model.value = found.value; });
  const list = acButton("List its models", async () => {
    const got = await acTry(list, say, "connections/models", given());
    if (!got?.ok) return;
    found.replaceChildren(el("option", { value: "" }, got.models.length ? `Pick one of ${got.models.length}` : "It has none"), ...got.models.map((m) => el("option", { value: m }, m)));
    found.hidden = false;
    say.textContent = "";
  });
  const test = acButton("Test", () => acTry(test, say, "connections/test", given()));
  const form = el("form", { class: "ac-form" }, field("Name", name), field("How it's asked", format), field("Address", address, "The one it gives for programs. http only works for a computer of your own, on your network."),
    el("p", { class: "ac-note" }, "Unless this is a computer of yours, what you write and what it looks up goes to the company at that address."),
    field("Key", key, con.hasKey ? "Leave it empty to keep the one there is. For another address it has to be given again." : "It's kept on your server, readable only by you, and never shown again."),
    ...(con.hasKey ? [el("label", { class: "ac-check" }, forget, "Forget the key")] : []), field("Model", model), el("div", { class: "ac-row" }, list, test), found, say,
    el("div", { class: "ac-row" }, el("button", { type: "submit", class: "mu-button primary" }, "Save"), acButton("Cancel", acSetup, "mu-button secondary")));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const fresh = !ac.con.connections.length, got = await acPost("connections", given(), say);
    if (!got) return say.classList.add("bad");
    ac.con = got;
    acPaintCon();
    if (fresh) return acNew();
    acSetup();
  });
  $("ac-main").replaceChildren(el("div", { class: "ac-page" }, acHead(con.id ? "Edit the connection" : "A new connection", acSetup), form));
  name.focus();
}

// The connection in use, switched by hand.
function acConMenu(at) {
  const r = at.getBoundingClientRect();
  openMenu(r.left, r.bottom + 4, [...ac.con.connections.map((con) => ({ label: `${con.name}, ${con.model}`, checked: con.id === ac.con.inUse, run: async () => {
    if (con.id === ac.con.inUse || !await acConDo("connections/use", { id: con.id })) return;
    toast(`${con.name} answers from now on.`);
    if (ac.chat) acPaint(ac.chat);
  } })), { label: ac.con.connections.length ? "Connections…" : "Add a connection…", run: acSetup }]);
}

// ---------------------------------------------------------------- the log

const AC_LOGGED = { running: "Cut off", done: "Done", failed: "Didn't work", refused: "You said no", unclear: "Not known", undone: "Undone" };
async function acLog() {
  acAt("log");
  const page = el("div", { class: "ac-page" }, acHead("What it changed", acSetup), el("p", { class: "ac-lead" }, "Looking…"));
  $("ac-main").replaceChildren(page);
  let got;
  try { got = await acGet("log"); } catch (e) { page.lastChild.textContent = e.message; return; }
  if (ac.view !== "log") return;
  page.lastChild.textContent = got.log.length ? `Every change a model wanted, the newest first. It may make ${got.anHour} in an hour. What a change was given is only in its chat.` : "Nothing yet. Every change a model wants is kept here, with how it ended.";
  page.append(el("ol", { class: "ac-log" }, ...got.log.map((x) => el("li", { class: x.ended }, acAppIcon(x.app),
    el("div", {}, el("strong", {}, x.title), el("span", {}, new Date(x.at * 1000).toLocaleString([], { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }), ", ", x.auto ? "in auto mode" : "asked", ", level ", String(x.level)),
      el("small", {}, ...acPlain(`${x.connection}, ${x.model}`)), x.chat ? acButton(el("span", {}, ...acPlain(x.chatTitle || "The chat")), () => acOpen(x.chat), "ac-to") : el("small", {}, "Its chat is deleted")), el("em", {}, AC_LOGGED[x.ended] || x.ended)))));
}
