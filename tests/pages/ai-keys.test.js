// A key for an AI (ai.js): one that reads what others write and may change
// things gets a warning that says why, and two keys instead.
"use strict";
const test = require("node:test"), assert = require("node:assert");
const { page } = require("./ai-page.js");

const settle = () => new Promise((done) => setTimeout(done, 5));
const one = (id, name, strangers, tools, isPrivate = false) => ({ id, name, about: `Your ${name}`, strangers, tools, private: isPrivate });
const APPS = [one("tasks", "Tasks", false, [2, 2]), one("journal", "Journal", false, [2, 0], true), one("documents", "Documents", true, [2, 0]), one("mail", "Mail", true, [3, 2], true), one("notes", "Notes", false, [3, 2])];

function settings(keys = [], answer = null) {
  const seen = { made: [], toasts: [] };
  const got = { apps: APPS, keys, log: [] };
  const p = page(["ai.js"], {
    location: { origin: "https://os.example" }, state: { admin: true }, adminDialog() {}, confirmDialog: async () => true, toast: (t) => seen.toasts.push(t), navigator: {},
    openModal: (d) => p.modal.replaceChildren(d), closeModal: () => p.modal.replaceChildren(),
    api: async (path, options) => {
      if (!options) return { status: 200, body: got };
      seen.made.push(JSON.parse(options.body));
      return answer?.(seen.made.length) || { status: 200, body: { ...got, key: `key-${seen.made.length}` } };
    },
  });
  const row = p.document.createElement("div"), control = p.document.createElement("div");
  p.body.append(row, control);
  p.run("aiRow")(row, control);
  const button = (label) => p.body.querySelectorAll("button").find((b) => b.textContent === label);
  const tick = (name, on) => {
    const label = p.modal.querySelectorAll("label.ai-app").find((l) => l.textContent.startsWith(name)), box = label.querySelector("input");
    box.checked = on;
    p.modal.querySelector("form").fire("change");
  };
  return { p, seen, row, button, tick, warning: () => p.modal.querySelector(".ai-warning"), async open() {
    await settle();
    button("New key").click();
    for (const a of APPS) tick(a.name, !a.private);  // the little document doesn't read checked="" itself
    const form = p.modal.querySelector("form"), name = p.modal.querySelectorAll("input").find((i) => i.getAttribute("aria-label") === "Name");
    form.reportValidity = () => Boolean(name.value);
    return { form, name };
  } };
}

test("looking only, or only in what's yours, has no warning", async () => {
  const s = settings();
  await s.open();
  assert.equal(s.warning().hidden, true);
  s.tick("Documents", false);
  s.tick("It may change", true);
  assert.equal(s.warning().hidden, true);
  assert.ok(s.button("Make the key"));
});

test("both gets a warning that names them, and two keys are made", async () => {
  const s = settings(), { name } = await s.open();
  s.tick("Mail", true);
  s.tick("It may change", true);
  assert.equal(s.warning().hidden, false);
  assert.match(s.warning().textContent, /what other people write, in Documents and Mail\./);
  assert.match(s.warning().textContent, /only sees Tasks and Notes/);
  s.button("Make two keys").click();
  await settle();
  assert.deepEqual(s.seen.made, []);  // it has no name yet
  name.value = "LM Studio";
  s.button("Make two keys").click();
  await settle();
  assert.deepEqual(s.seen.made, [{ name: "LM Studio, looks", apps: ["tasks", "documents", "mail", "notes"], change: false }, { name: "LM Studio, changes", apps: ["tasks", "notes"], change: true }]);
  assert.match(s.p.modal.textContent, /LM Studio, looks.*key-1/s);
  s.button("Next key").click();
  assert.match(s.p.modal.textContent, /LM Studio, changes.*key-2/s);
  s.button("Done").click();
  assert.equal(s.p.modal.childNodes.length, 0);
});

test("one key with both can still be made", async () => {
  const s = settings(), { form, name } = await s.open();
  s.tick("It may change", true);
  name.value = "Mine";
  assert.ok(s.button("Make this one anyway"));
  form.fire("submit");
  await settle();
  assert.deepEqual(s.seen.made, [{ name: "Mine", apps: ["tasks", "documents", "notes"], change: true }]);
});

test("with nothing of yours to change, it may only look", async () => {
  const s = settings(), { name } = await s.open();
  for (const n of ["Tasks", "Notes"]) s.tick(n, false);
  s.tick("Mail", true);
  s.tick("It may change", true);
  name.value = "Mine";
  s.button("Only let it look").click();
  await settle();
  assert.deepEqual(s.seen.made, [{ name: "Mine", apps: ["documents", "mail"], change: false }]);
});

test("when the second can't be made, the first is still shown", async () => {
  const s = settings([], (n) => (n === 2 ? { status: 400, body: { error: "There are 30 keys already." } } : null)), { name } = await s.open();
  s.tick("It may change", true);
  name.value = "Mine";
  s.button("Make two keys").click();
  await settle();
  assert.match(s.p.modal.textContent, /key-1/);
  assert.match(s.seen.toasts[0], /Only the first key was made/);
});

test("a key from before says so in its row, and stays as it is", async () => {
  const key = (id, apps, change) => ({ id, name: id, apps, change, used: 0 });
  const s = settings([key("both", ["tasks", "mail"], true), key("looks", ["mail"], false), key("yours", ["tasks"], true)]);
  await settle();
  const rows = s.row.querySelectorAll(".alert-row").map((r) => /Two keys are safer/.test(r.textContent));
  assert.deepEqual(rows, [true, false, false]);
});
