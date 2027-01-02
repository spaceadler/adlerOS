// AI (MCP): keys that let an AI app, like one running on your own computer,
// use your calendar, notes, tasks and the rest (app/mcp). In Settings under
// Connections: what each key may see, whether it may change things, and what
// was changed with them. A key is shown once, when it's made. One that reads
// what others write and may change things too gets a warning, and two instead.
// Uses $, el, api, toast, openModal, closeModal, confirmDialog, state,
// adminDialog, tdYmd.
"use strict";

const AI_FILE = "https://raw.githubusercontent.com/spaceadler/adleros/main/mcp/adleros-mcp.py";
const aiPost = (path, body) => api(`/api/ai/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
const aiAddress = (app) => `${location.origin}/mcp${app ? `/${app}` : ""}`;

// What's known, and the drawing of the row on the page now: Settings may put a
// new row there while a key is being made.
const ai = { got: null, draw: () => {} };

function aiKnow(got) {
  ai.got = got;
  ai.draw();
}

// Of these apps, the ones others can put words in without you.
const aiStrangers = (apps) => apps.filter((a) => a.strangers);
const aiNames = (apps) => (apps.length > 4 ? [...apps.slice(0, 3).map((a) => a.name), `${apps.length - 3} more`] : apps.map((a) => a.name)).join(", ").replace(/, ([^,]*)$/, " and $1");

function aiRow(textBlock, control) {
  const box = el("div", { class: "ai-box" });
  const add = el("button", { type: "button", class: "chip-button" }, "New key");
  textBlock.append(box);
  control.append(add);
  const draw = ai.draw = () => {
    const got = ai.got;
    if (!got) return;
    const name = (id) => got.apps.find((a) => a.id === id)?.name || id;
    box.replaceChildren(...got.keys.map((k) => {
      const gone = el("button", { type: "button", class: "chip-button" }, "Remove");
      gone.addEventListener("click", async () => {
        if (!(await confirmDialog({ title: `Remove ${k.name}?`, body: "What uses this key can't see anything here from then on.", button: "Remove", destructive: true }))) return;
        const { status, body } = await aiPost("remove", { id: k.id });
        if (status !== 200) return toast("Couldn't remove it.");
        aiKnow(body);
      });
      return el("div", { class: "alert-row" }, el("div", { class: "alert-words" }, el("div", { dir: "auto" }, k.name),
        el("div", { class: "row-detail" }, `${k.change ? "Sees and changes" : "Only sees"} ${k.apps.length === got.apps.length ? "every app" : k.apps.map(name).join(", ")}. ${k.used ? `Last used ${new Date(k.used * 1000).toLocaleDateString()}` : "Not used yet"}.`),
        ...(k.change && aiStrangers(got.apps.filter((a) => k.apps.includes(a.id))).length ? [el("div", { class: "row-detail" }, "It reads what others write and may change things. Two keys are safer.")] : [])), gone);
    }), ...(got.log.length ? [el("details", { class: "ai-log" }, el("summary", {}, "What was changed with them"), ...got.log.map((l) => el("div", { class: "row-detail", dir: "auto" }, `${new Date(l.at * 1000).toLocaleString([], { dateStyle: "short", timeStyle: "short" })}, ${l.by}: ${l.tool}${l.about ? `, ${l.about}` : ""}`)))] : []));
  };
  draw();
  const before = ai.got;
  api("/api/ai").then(({ status, body }) => { if (status === 200 && ai.got === before) aiKnow(body); }).catch(() => {});
  add.addEventListener("click", () => {
    if (!ai.got) return;
    if (!state.admin) { toast("A key opens your apps to whoever has it, so making one needs admin mode."); return adminDialog(); }
    aiNew(ai.got);
  });
}

function aiNew(got) {
  const name = el("input", { class: "field-input", type: "text", maxlength: "60", placeholder: "What it's for, like LM Studio", "aria-label": "Name", required: "" });
  const change = el("input", { type: "checkbox" });
  const picks = got.apps.map((a) => [a, el("input", { type: "checkbox", ...(a.private ? {} : { checked: "" }) })]);
  const error = el("p", { class: "error", role: "alert" });
  const ok = el("button", { type: "submit", class: "button-primary" }, "Make the key"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  const picked = () => picks.filter(([, c]) => c.checked).map(([a]) => a);
  // The ones a key that changes things can have without reading a stranger's words.
  const yours = () => picked().filter((a) => !a.strangers && a.tools[1]);
  const warning = el("div", { class: "ai-warning", role: "status", hidden: "" }), two = el("button", { type: "button", class: "button-secondary" });
  const warn = () => {
    const from = aiStrangers(picked()), one = change.checked && from.length;
    warning.hidden = !one;
    ok.textContent = one ? "Make this one anyway" : "Make the key";
    if (!one) return warning.replaceChildren();
    two.textContent = yours().length ? "Make two keys" : "Only let it look";
    warning.replaceChildren(el("b", {}, "Others could make it change things"),
      el("p", {}, `It can read what other people write, in ${aiNames(from)}. Some write things just to make an AI do something, and adlerOS can't see whether your AI app asks you first.`),
      el("p", {}, yours().length ? `Two keys are safer: one that only looks, in all of these, and one that changes things and only sees ${aiNames(yours())}. Use them in separate chats.` : "A key that only looks is safer."), two);
  };
  const form = el("form", { class: "ai-form" }, name, el("div", { class: "ai-apps" }, ...picks.map(([a, c]) => el("label", { class: "ai-app" }, c, el("span", {}, el("b", {}, a.name), el("small", {}, a.about))))),
    el("label", { class: "ai-app" }, change, el("span", {}, el("b", {}, "It may change things too"), el("small", {}, "Add events, tasks and notes, tick off, link, write drafts, switch lights. Nothing of yours is deleted, and no mail is sent."))),
    warning, error, el("div", { class: "dialog-actions" }, cancel, ok));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (ok.disabled) return;
    ok.disabled = true;
    const made = await make([{ name: name.value, apps: picked(), change: change.checked }]);
    ok.disabled = false;
    if (made) aiShow(made);
  });
  form.addEventListener("change", warn);
  two.addEventListener("click", async () => {
    if (two.disabled || !form.reportValidity()) return;
    two.disabled = true;
    const called = name.value.trim().slice(0, 48), mine = yours();
    const made = await make([{ name: mine.length ? `${called}, looks` : called, apps: picked(), change: false }, ...(mine.length ? [{ name: `${called}, changes`, apps: mine, change: true }] : [])]);
    two.disabled = false;
    if (made) aiShow(made);
  });
  // Made one after the other. One that fails leaves the ones before it, which are shown.
  async function make(wanted) {
    const made = [];
    for (const k of wanted) {
      const { status, body } = await aiPost("key", { ...k, apps: k.apps.map((a) => a.id) });
      if (status !== 200) {
        const why = body?.error || "That didn't work.";
        if (made.length) toast(`Only the first key was made. ${why}`);
        else error.textContent = why;
        break;
      }
      aiKnow(body);
      made.push({ key: body.key, name: k.name, apps: k.apps });
    }
    return made.length ? made : null;
  }
  openModal(el("div", { class: "dialog material ai-dialog", role: "dialog", "aria-modal": "true" }, el("h2", {}, "A key for an AI"), el("p", {}, "An AI that isn't on your own machine sends what it reads to whoever runs it. Give it only what you'd send them."), form));
  name.focus();
}

async function aiCopy(text, button) {
  const was = button.textContent;
  try { await navigator.clipboard.writeText(text); button.textContent = "Copied"; setTimeout(() => { button.textContent = was; }, 1500); }
  catch { toast("This browser only copies on an https address. Select it and copy it yourself."); }
}

// The key, once, with what to paste where. Of two, the next comes after it.
function aiShow([{ key, name: called, apps }, ...others]) {
  const pick = el("select", { class: "field-input", "aria-label": "Which apps" }, el("option", { value: "" }, "One address for all of it"), ...apps.map((a) => el("option", { value: a.id }, `Only ${a.name}, for a small model`)));
  const text = (app) => ({
    Address: aiAddress(app), Key: key,
    "Settings file of most apps": JSON.stringify({ mcpServers: { [app ? `adleros-${app}` : "adleros"]: { type: "http", url: aiAddress(app), headers: { Authorization: `Bearer ${key}` } } } }, null, 2),
    "For one that only starts programs": JSON.stringify({ mcpServers: { [app ? `adleros-${app}` : "adleros"]: { command: "python3", args: ["/path/to/adleros-mcp.py"], env: { ADLEROS_MCP_URL: aiAddress(app), ADLEROS_MCP_KEY: key } } } }, null, 2),
  });
  const list = el("div", { class: "ai-texts" });
  const draw = () => list.replaceChildren(...Object.entries(text(pick.value)).map(([name, value]) => {
    const copy = el("button", { type: "button", class: "chip-button" }, "Copy");
    copy.addEventListener("click", () => aiCopy(value, copy));
    return el("div", { class: "ai-text" }, el("div", {}, el("b", {}, name), copy), el("pre", {}, value));
  }), el("p", { class: "row-detail" }, "The last one needs ", el("a", { href: AI_FILE, target: "_blank", rel: "noopener noreferrer" }, "adleros-mcp.py"), " on that computer."));
  pick.addEventListener("change", draw);
  draw();
  const done = el("button", { type: "button", class: "button-primary" }, others.length ? "Next key" : "Done");
  done.addEventListener("click", () => { closeModal(); if (others.length) aiShow(others); });
  openModal(el("div", { class: "dialog material ai-dialog", role: "dialog", "aria-modal": "true" }, el("h2", { dir: "auto" }, `Your key: ${called}`), el("p", {}, "It's shown only now. Whoever has it can use what you picked, so keep it like a password."), pick, list, el("div", { class: "dialog-actions" }, done)), { dismissable: false });
}
