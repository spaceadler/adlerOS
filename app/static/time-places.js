// What a place's page has from your other apps: whose home it is, what's to do
// there, its notes, and what you ate there, as lines in a note of yours. And
// under all your places, when you open it, how your days with a place compare
// with those without, and what you listen to on your ways (time_metrics.py).
// Uses places.js, el, lkGet, lkSend, lkLink, lkDialog, lkOpen, lkRow, lkNote, twAsk,
// twTask, twChange, twButton, cfContacts, cfPicker, ctAvatar, toast, openModal.
"use strict";

const TP_EATS = new Set(["food"]); // places.js's kinds where eating comes first
const tpxPart = (title, ...inside) => el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, title), ...inside);
const tpxNone = (words) => el("p", { class: "td-none" }, words);

function tpxPlace(p) {
  const box = el("div", { class: "wr-stack" });
  const draw = async () => {
    let got;
    try { got = await twAsk(`place?${new URLSearchParams({ id: String(p.id) })}`); } catch (e) { return box.replaceChildren(tpxNone(e.message)); }
    const parts = [tpxTasks(p, got, draw), tpxEaten(p, got, draw), tpxHome(p, got, draw), ...(got.notes.length ? [tpxPart("Notes about it", ...got.notes.map((n) => lkRow(lkNote(n.path), { run: () => lkOpen(lkNote(n.path)) })))] : [])];
    if (TP_EATS.has(p.kind)) parts.unshift(...parts.splice(1, 1));
    box.replaceChildren(...parts);
  };
  draw();
  return box;
}

// ------------------------------------------------------------- whose home

function tpxHome(p, got, again) {
  const say = async (person, name, on, undo = true) => {
    try { await twAsk("place/home", { place: p.id, person, on }); } catch (e) { return toast(e.message); }
    toast(on ? `It's ${name}'s home.` : `It isn't ${name}'s home any more.`, undo ? { label: "Undo", run: () => say(person, name, !on, false) } : undefined);
    again();
  };
  return tpxPart("Whose home it is", ...got.home.map((h) => { const t = { kind: "person", key: h.id, title: h.name, at: /^\d{1,12}$/.test(h.id) ? { number: "1" } : {} }; return lkRow(t, { run: () => lkOpen(t), remove: () => say(h.id, h.name, false) }); }),
    twButton(got.home.length ? "Somebody else too…" : "Somebody's home…", async () => {
      await cfContacts();
      const all = ct.all?.length ? ct.all : ct.list || [];
      if (!all.length) return toast("There's nobody in Contacts yet.");
      cfPicker({ title: "Who lives here?", say: "Your contacts. Nothing changes in Contacts.", people: all.map((c) => ({ ...c, face: el("span", { class: "ga-face cf-none" }, ctAvatar(c, "big")) })), run: (c) => say(String(c.id), c.name, true) });
    }));
}

// ------------------------------------------------------------- to do here

function tpxTasks(p, got, again) {
  const tick = async (t, done) => {
    try { await twChange({ action: "task-update", id: t.id, task: { done } }); } catch (e) { return toast(e.message); }
    toast(done ? "Done." : "It's open again.", { label: "Undo", run: () => tick(t, !done) });
    again();
  };
  const row = (t) => {
    const box = el("input", { type: "checkbox", "aria-label": `Done: ${t.title}`, ...(t.done ? { checked: "" } : {}) }), name = el("button", { type: "button", class: "tc-name", dir: "auto" }, t.title), thing = { kind: "task", key: String(t.id), title: t.title, at: { project: String(t.project ?? "") } };
    box.addEventListener("change", () => tick(t, box.checked));
    name.addEventListener("click", () => lkOpen(thing));
    return el("div", { class: `tc-person${t.done ? " tx-done" : ""}` }, box, name);
  };
  const open = got.tasks.filter((t) => !t.done), done = got.tasks.filter((t) => t.done);
  return tpxPart("To do here", ...open.map(row), ...(got.away ? [tpxNone(got.away)] : open.length ? [] : [tpxNone("Nothing.")]), ...(done.length ? [el("details", { class: "wr-fold" }, el("summary", {}, `${done.length} done`), ...done.slice(0, 50).map(row))] : []),
    twButton("Something to do here…", () => twTask({ heading: `To do at ${p.says}`, of: lkPlace(p), self: "Remind me once I'm there", watch: { kind: "place", place: p.id }, note: TW_HOW, then: again })));
}

// ------------------------------------------------------------- what you ate

// A line in the note for it, which is made with the first one.
function tpxEaten(p, got, again) {
  const what = el("input", { class: "field-input", maxlength: "300", placeholder: "What you ate here, and how it was", "aria-label": "What you ate here", dir: "auto" }), add = el("button", { type: "submit", class: "chip-button" }, "Write it down"), form = el("form", { class: "tx-eaten" }, what, add), lines = el("div", {});
  const note = got.eaten;
  if (note) lkGet(`/api/files/text?${new URLSearchParams({ path: note })}`).then((f) => lines.replaceChildren(...tpxLines(f.text).slice(-6).reverse().map((x) => el("p", { class: "tx-line", dir: "auto" }, x)))).catch(() => lines.replaceChildren(tpxNone("Its note isn't there any more. The next line makes a new one.")));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const words = what.value.trim().replace(/\s+/g, " ");
    if (!words) return what.focus();
    add.disabled = true;
    try {
      const line = `- ${tdYmd(new Date())}: ${words}`, path = await tpxWrite(p, note, line);
      toast("Written down.", { label: "Undo", run: () => tpxUnwrite(path, line).then(again, (x) => toast(x.message)) });
      again();
    } catch (x) { add.disabled = false; toast(x.message); }
  });
  return tpxPart("What you ate here", lines, form, note ? twButton("Open its note", () => lkOpen(lkNote(note))) : "");
}
const tpxLines = (text) => text.split("\n").filter((l) => /^- \d{4}-\d\d-\d\d: /.test(l)).map((l) => l.slice(2));
async function tpxSave(body) {
  const { status, body: got } = await api("/api/files/text", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (status === 200) return got;
  throw Object.assign(new Error(got?.conflict ? "The note changed meanwhile. Try again." : got?.error || "The note couldn't be saved."), { status, exists: got?.exists });
}
async function tpxWrite(p, note, line) {
  const at = (path) => lkGet(`/api/files/text?${new URLSearchParams({ path })}`);
  if (note) {
    const f = await at(note).catch(() => null);
    if (f) { await tpxSave({ path: note, text: `${f.text.replace(/\n*$/, "")}\n${line}\n`, mtime: f.mtime }); return note; }
  }
  const vault = (await lkGet("/api/notes/vaults")).current;
  if (!vault) throw new Error("There's no vault for the note yet. Open Luna once.");
  // A folder that's there already is as good as a new one.
  await api("/api/files/mkdir", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ path: vault, name: "Places" }) });
  const name = p.says.replace(/[\\/:*?"<>|#^[\]\u0000-\u001f]/g, " ").replace(/\s+/g, " ").replace(/^[. ]+|[. ]+$/g, "").slice(0, 80) || "A place";
  for (let n = 1; n < 20; n++) {
    const path = `${vault}/Places/${name}${n > 1 ? ` ${n}` : ""}.md`;
    try { await tpxSave({ path, text: `# ${p.says}\n\n${line}\n`, create: true }); } catch (e) { if (e.exists) continue; throw e; }
    await twAsk("place/note", { place: p.id, path });
    return path;
  }
  throw new Error("There are too many notes by that name.");
}
async function tpxUnwrite(path, line) {
  const f = await lkGet(`/api/files/text?${new URLSearchParams({ path })}`), all = f.text.split("\n"), i = all.lastIndexOf(line);
  if (i < 0) throw new Error("That line isn't in the note any more.");
  all.splice(i, 1);
  await tpxSave({ path, text: all.join("\n"), mtime: f.mtime });
}

// ------------------------------------------------------------- over all your places

function tpxFold(title, ask, draw) {
  const body = el("div", {}), fold = el("details", { class: "td-part wr-fold" }, el("summary", {}, title), body);
  fold.addEventListener("toggle", async () => {
    if (!fold.open || body.childNodes.length) return;
    body.append(tpxNone("Looking…"));
    try { body.replaceChildren(...draw(await twAsk(`${ask}?${new URLSearchParams({ tz: lkZone() })}`))); } catch (e) { body.replaceChildren(tpxNone(e.message)); }
  });
  return fold;
}
const tpxAll = () => [tpxFold("How your days there were", "mood-places", (got) => (got.items.length ? [...got.items.map((x) => el("p", { class: "tx-line", dir: "auto" }, x.says)), tpxNone("They go together, and that says nothing about why.")] : [tpxNone(`Nothing to compare yet. It takes a place you named, with ${got.side} days there and ${got.side} without that you kept something for in Mood.`)])),
  tpxFold("What you listen to on your ways", "heard-ways", (got) => (got.items.length ? got.items.map((w) => tdLine({ title: `${w.from} to ${w.to}`, sub: w.heard ? `${w.most.map((m) => `${m.name} (${m.kind}, ${m.minutes} min)`).join(", ")}` : "Nothing from adlerOS", side: `${w.heard} of ${w.times} times` })) : [tpxNone("There's no way between two places you named that you took often enough yet.")]))];
