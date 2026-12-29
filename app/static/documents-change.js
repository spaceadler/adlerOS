// Documents, changing things: a right click anywhere in it, and what its
// menus do. A document's name, date, tags, who it's from and its type are
// changed in Paperless; deleting puts it in Paperless's own trash ("Deleted"
// in the side), to put back or to delete for good.
// Without Paperless, files are renamed and go to adlerOS's Trash. The files
// Paperless keeps are left alone then: it would look for them in vain.
// Uses documents.js, openMenu, openModal, confirmDialog, nameDialog, filesPost.
"use strict";

const docThings = new WeakMap(); // a card, a row, a line in the side: what it stands for
const DOC_KINDS = { tag: "tag", correspondent: "correspondent", type: "type" };

async function docDo(what) {
  const { status, body } = await api("/api/paperless/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); return false; }
  if (status !== 200) toast(`${body?.error || "adlerOS's server didn't answer"}.`);
  return status === 200;
}

// ------------------------------------------------------------- the menus

function docMenu(e) {
  // Typing, or words picked to copy: the browser's own menu.
  if (e.target.closest("input, textarea") || String(getSelection() || "").trim()) return;
  e.preventDefault();
  e.stopPropagation();
  const node = e.target.closest("[data-doc], .doc-nav");
  const thing = node && docThings.get(node);
  const items = !thing ? (docs.open && e.target.closest("#doc-main") ? docOpenMenu() : docAppMenu())
    : thing.kind === "doc" ? (docs.view.filter?.trash ? docTrashMenu(thing.doc) : docDocMenu(thing.doc))
      : thing.kind === "file" ? docFileMenu(thing.file) : docThingMenu(thing);
  openMenu(e.clientX, e.clientY, items);
}
const docOpenMenu = () => (docs.status?.ok ? docDocMenu(docs.open, true) : docFileMenu(docs.open, true));

function docDocMenu(d, open = false) {
  const m = docs.meta;
  const byName = (list) => [...(list || [])].sort((a, b) => a.name.localeCompare(b.name));
  const one = (label, list, key) => (list?.length ? [{ label, items: [{ label: "None", checked: !d[key], run: () => docEdit(d, { [key]: null }) },
    ...byName(list).map((x) => ({ label: x.name, checked: d[key] === x.id, run: () => docEdit(d, { [key]: x.id }) }))] }] : []);
  return [
    ...(open ? [] : [{ label: "Open", run: () => docShow({ kind: "doc", id: d.id }) }]),
    { label: "Download…", run: () => docDownload(d) },
    { label: "Rename…", run: () => docRename(d) },
    { label: "Change its date…", run: () => docRedate(d) },
    ...(m?.tags.length ? [{ label: "Tags", items: byName(m.tags).map((t) => {
      const on = (d.tags || []).includes(t.id);
      return { label: t.name, checked: on, run: () => docEdit(d, { tags: on ? d.tags.filter((x) => x !== t.id) : [...(d.tags || []), t.id] }) };
    }) }] : []),
    ...one("From", m?.correspondents, "correspondent"),
    ...one("Type", m?.types, "document_type"),
    { label: "Links…", run: () => lkDialog(lkDocument(d)) },
    { label: "Delete", destructive: true, run: () => docDelete(d) },
  ];
}

function docTrashMenu(d) {
  return [{ label: "Put back", run: () => docPutBack(d) }, { label: "Delete for good…", destructive: true, run: () => docForget(d) }];
}

// A tag, a correspondent or a type, in the side.
function docThingMenu(t) {
  return [{ label: "Show its documents", run: () => docShow({ kind: "list", filter: t.filter }) },
    { label: "Rename…", run: async () => {
      const name = await nameDialog({ title: `Rename the ${DOC_KINDS[t.kind]}`, value: t.name, button: "Rename" });
      if (name && name !== t.name && await docDo({ do: "rename", kind: t.kind, id: t.id, name })) docsAgain();
    } },
    { label: `Remove the ${DOC_KINDS[t.kind]}…`, destructive: true, run: async () => {
      if (!(await confirmDialog({ title: `Remove “${t.name}”?`, body: `The ${DOC_KINDS[t.kind]} goes from every document that has it. The documents stay.`, button: "Remove", destructive: true }))) return;
      if (!(await docDo({ do: "remove", kind: t.kind, id: t.id }))) return;
      if (docs.view.filter?.[t.kind] === t.id) docs.view = { kind: "list", filter: {} };
      docsAgain();
    } }];
}

// Anywhere else: what the app itself does.
function docAppMenu() {
  const connected = Boolean(docs.status?.ok), sorts = connected ? DOC_SORTS : DOC_LOCAL_SORTS, key = connected ? "sort" : "localSort";
  const app = typeof appById === "function" ? appById("paperless-ngx") || appById("paperless") : null;
  return [
    ...(connected || docs.local?.found ? [{ label: "Add documents…", run: docAdd }] : []),
    ...(connected ? [{ label: docs.prefs.mode === "grid" ? "Show as a list" : "Show as a grid", run: docSwitchMode }] : []),
    { label: "Sort by", items: sorts.map(([v, label]) => ({ label, checked: (docs.prefs[key] || "new") === v, run: () => { docs.prefs[key] = v; docSavePrefs(); docRender(); } })) },
    { label: "Look again", run: () => (connected ? docsAgain() : docsCheck()) },
    ...(connected ? [{ label: "Deleted documents", run: () => docShow({ kind: "list", filter: { trash: true } }) }]
      : [...(docs.local?.found ? [{ label: `Show the folder in ${computerName()}`, run: () => openFiles(docs.local.dir) }] : []), { label: "Connect Paperless", run: () => docShow({ kind: "connect" }) }]),
    ...(app ? [{ label: "Open Paperless", run: () => openApp(app) }] : []),
  ];
}

// ------------------------------------------------------ changing one

async function docEdit(d, change) {
  if (!(await docDo({ do: "edit", id: d.id, ...change }))) return;
  if (docs.view.kind === "doc") return docsAgain();
  const now = await docGet(`doc/${d.id}`).catch(() => null);
  if (now) docPlace(now);
  docsCounts();
}
// Its card as it is now, or gone from a list it's no longer part of.
function docPlace(d) {
  const list = docs.list, old = list?.box.querySelector(`[data-doc="${d.id}"]`), f = list?.f || {};
  if (!old) return;
  const fits = (!f.tag || d.tags.includes(f.tag)) && (!f.correspondent || d.correspondent === f.correspondent) && (!f.type || d.document_type === f.type)
    && (!f.inbox || d.tags.some((t) => docs.meta?.inbox.includes(t)));
  if (!fits) return docTakeOut(d.id);
  const node = docNode(d);
  old.replaceWith(node);
  node.focus({ preventScroll: true });
}
function docTakeOut(id) {
  const list = docs.list, old = list?.box.querySelector(`[data-doc="${id}"]`);
  if (!old) return;
  const next = old.nextElementSibling || old.previousElementSibling;
  old.remove();
  list.gone++;
  list.total--;
  docCount(list);
  next?.focus({ preventScroll: true });
}

async function docRename(d) {
  const title = await nameDialog({ title: "Rename the document", value: d.title || "", button: "Rename" });
  if (title && title !== d.title) docEdit(d, { title });
}

function docRedate(d) {
  const day = el("input", { class: "field-input wide-input", type: "date", required: "", value: String(d.created || "").slice(0, 10), "aria-label": "Its date" });
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  const form = el("form", {}, day, el("div", { class: "dialog-actions" }, cancel, el("button", { type: "submit", class: "button-primary wide" }, "Change")));
  cancel.addEventListener("click", closeModal);
  form.addEventListener("submit", (e) => { e.preventDefault(); if (!day.value) return; closeModal(); docEdit(d, { created: day.value }); });
  openModal(el("div", { class: "dialog material", role: "dialog", "aria-modal": "true", "aria-label": "The document's date" }, el("h2", {}, "The document's date"), form));
  day.focus();
}

const docCalled = (d) => d.title || d.original_file_name || `Document ${d.id}`;

async function docDelete(d) {
  if (!(await confirmDialog({ title: `Delete “${docCalled(d)}”?`, body: "It goes to Deleted, where Paperless keeps it for a while (30 days, unless you set it otherwise).", button: "Delete", destructive: true }))) return;
  if (!(await docDo({ do: "delete", id: d.id }))) return;
  toast(`Deleted ${docCalled(d)}. It's in Deleted if you want it back.`);
  docLeave(d.id);
  docTakeOut(d.id);
  docsCounts();
}
// Out of a document that's gone, back to the list; no way forward to it.
function docLeave(id) {
  const there = (v) => v.kind === "doc" && v.id === id;
  docs.back = docs.back.filter((v) => !there(v));
  if (there(docs.view)) docs.back.length ? docNav(-1) : docShow({ kind: "list", filter: {} }, false);
  docs.fwd = docs.fwd.filter((v) => !there(v));
}

async function docPutBack(d) {
  if (!(await docDo({ do: "restore", id: d.id }))) return;
  toast(`${docCalled(d)} is back.`);
  docTakeOut(d.id);
  docsCounts();
}
async function docForget(d) {
  if (!(await confirmDialog({ title: `Delete “${docCalled(d)}” for good?`, body: "Its file and all Paperless knows about it go. There's no way back.", button: "Delete for good", destructive: true }))) return;
  if (await docDo({ do: "forget", id: d.id })) docTakeOut(d.id);
}

function docDeleteKey(e) {
  const thing = docThings.get(e.target.closest("[data-doc]") || e.target);
  const d = thing?.doc || thing?.file || docs.open;
  if (!d) return;
  e.preventDefault();
  if (!docs.status?.ok) return docDeleteFile(d);
  return docs.view.filter?.trash ? docForget(d) : docDelete(d);
}

// The numbers in the side; docsAgain: what's shown too.
async function docsCounts() {
  const [status, meta] = await Promise.all([docGet("status"), docGet("meta")].map((x) => x.catch(() => null)));
  if (status?.ok) docs.status = status;
  if (meta) docs.meta = docIndexMeta(meta);
  docRenderSide();
}
async function docsAgain() {
  await docsCounts();
  docRender($("doc-main").scrollTop);
}

// ------------------------------------------------- files, without Paperless

// Paperless's own files are only for Paperless to change.
const DOC_PAPERLESS_OWN = "That file is Paperless's. Connect Paperless, or start it, to change it.";
const docPaperlessOwn = (x) => x.path.startsWith(`${docs.local.dir}/documents/originals/`);

function docFileMenu(x, open = false) {
  const own = docPaperlessOwn(x);
  const mine = (run) => (own ? { muted: true, run: () => toast(DOC_PAPERLESS_OWN) } : { run });
  return [
    ...(open ? [] : [{ label: "Open", run: () => docShow({ kind: "doc", id: x.path }) }]),
    { label: "Download…", run: () => docDownloadFile(x) },
    { label: `Show in ${computerName()}`, run: () => openFiles(x.path.split("/").slice(0, -1).join("/")) },
    { label: "Rename…", ...mine(async () => {
      const name = await nameDialog({ title: "Rename the file", value: x.name, button: "Rename" });
      if (!name || name === x.name || !(await filesPost("rename", { path: x.path, name }))) return;
      docLeave(x.path);
      docLocalAgain();
    }) },
    { label: "Delete", destructive: !own, ...mine(() => docDeleteFile(x)) },
  ];
}
async function docDeleteFile(x) {
  if (docPaperlessOwn(x)) return toast(DOC_PAPERLESS_OWN);
  if (!(await confirmDialog({ title: `Delete “${x.name}”?`, body: `It goes to the Trash in ${computerName()}.`, button: "Delete", destructive: true }))) return;
  if (!(await filesPost("delete", { paths: [x.path] }))) return;
  toast(`${x.name} is in the Trash.`);
  docs.local.items = docs.local.items.filter((i) => i.path !== x.path);
  docLeave(x.path);
  docLocalAgain();
}
async function docLocalAgain() {
  docs.local = await docGet("local?again=1").catch(() => docs.local);
  docRenderSide();
  if (docs.view.kind === "list") docRender($("doc-main").scrollTop);
}
