// Editing (completing links, pasted and dropped files) and saving notes,
// and making, moving and renaming notes and folders.
"use strict";

// ------------------------------------------------------------- editing

function mdSourceKeys(e, area, tab) {
  if (adler.complete && mdCompleteKeys(e)) return;
  const mod = e.ctrlKey || e.metaKey;
  if (e.key === "Tab" && !mod && !e.altKey && !area.readOnly) {
    e.preventDefault();
    e.stopPropagation();
    // In a list: the whole item in (or, with Shift, out); else a tab.
    const start = area.value.lastIndexOf("\n", area.selectionStart - 1) + 1;
    const line = area.value.slice(start, area.value.indexOf("\n", start) < 0 ? undefined : area.value.indexOf("\n", start));
    if (/^\s*([-*+]|\d+[.)])\s/.test(line)) {
      const caret = area.selectionStart;
      if (e.shiftKey) {
        const cut = line.match(/^(\t| {1,4})/)?.[0].length || 0;
        area.setRangeText("", start, start + cut, "preserve");
        area.setSelectionRange(Math.max(start, caret - cut), Math.max(start, caret - cut));
      } else {
        area.setRangeText("\t", start, start, "preserve");
        area.setSelectionRange(caret + 1, caret + 1);
      }
    } else if (!e.shiftKey) { if (area.mdFlow) area.setRangeText("\t", area.selectionStart, area.selectionEnd, "end"); else document.execCommand("insertText", false, "\t"); }
    area.dispatchEvent(new Event("input"));
    return;
  }
  if (e.key === "Enter" && !e.shiftKey && !mod && !area.readOnly && continueList(area)) {
    e.preventDefault();
    area.dispatchEvent(new Event("input"));
    return;
  }
  if (mod && !e.shiftKey && (e.key === "b" || e.key === "i")) {
    e.preventDefault();
    const mark = e.key === "b" ? "**" : "*";
    const [a, b] = [area.selectionStart, area.selectionEnd];
    const sel = area.value.slice(a, b);
    if (area.mdFlow) area.setRangeText(`${mark}${sel}${mark}`, a, b, "end");
    else document.execCommand("insertText", false, `${mark}${sel}${mark}`);
    if (!sel) area.setSelectionRange(a + mark.length, a + mark.length);
    area.dispatchEvent(new Event("input"));
  }
}

// Typing [[: the notes whose names match, to link to (this vault's way).
function mdComplete(area, tab) {
  const before = area.value.slice(0, area.selectionStart);
  const m = before.match(/\[\[([^\]\n]*)$/);
  if (!m) return mdCompleteClose();
  const q = m[1].toLowerCase();
  const matches = [...adler.notes.keys()].filter((p) => mdNoteName(p).toLowerCase().includes(q) || p.toLowerCase().includes(q))
    .sort((a, b) => (mdNoteName(a).toLowerCase().startsWith(q) ? 0 : 1) - (mdNoteName(b).toLowerCase().startsWith(q) ? 0 : 1) || a.length - b.length).slice(0, 8);
  if (!matches.length) return mdCompleteClose();
  const box = adler.complete?.box || el("div", { class: "md-complete material", role: "listbox" });
  document.body.append(box);
  if (area.mdFlow) {
    const c = area.caretRect();
    Object.assign(box.style, { left: `${Math.min(innerWidth - 280, c.left)}px`, top: `${Math.min(innerHeight - 260, c.bottom + 6)}px` });
  } else {
    const r = area.getBoundingClientRect();
    const lineNo = before.split("\n").length - 1;
    const lh = (parseFloat(getComputedStyle(area).lineHeight) || 24) * drawnScale(area); // on screen, in a zoomed window
    Object.assign(box.style, { left: `${r.left + 24}px`, top: `${Math.min(innerHeight - 260, r.top + (lineNo + 1) * lh + 18)}px` });
  }
  adler.complete = { box, area, tab, start: area.selectionStart - m[0].length, matches, at: 0 };
  mdCompleteDraw();
}
function mdCompleteDraw() {
  const c = adler.complete;
  c.box.replaceChildren(...c.matches.map((p, i) => {
    const row = el("button", { type: "button", class: `md-complete-row${i === c.at ? " on" : ""}` }, el("span", {}, mdNoteName(p)), el("span", { class: "md-hit-path" }, mdFolderOf(p)));
    row.addEventListener("mousedown", (e) => { e.preventDefault(); c.at = i; mdCompletePick(); });
    return row;
  }));
}
function mdCompleteKeys(e) {
  const c = adler.complete;
  if (e.key === "ArrowDown" || e.key === "ArrowUp") {
    e.preventDefault();
    c.at = (c.at + (e.key === "ArrowDown" ? 1 : -1) + c.matches.length) % c.matches.length;
    mdCompleteDraw();
    return true;
  }
  if (e.key === "Enter" || e.key === "Tab") { e.preventDefault(); mdCompletePick(); return true; }
  if (e.key === "Escape") { e.preventDefault(); mdCompleteClose(); return true; }
  return false;
}
function mdCompletePick() {
  const c = adler.complete;
  const target = c.matches[c.at];
  c.area.setSelectionRange(c.start, c.area.selectionStart);
  document.execCommand("insertText", false, mdLinkTo(c.tab.path, target, mdNoteName(target)));
  mdCompleteClose();
  c.area.dispatchEvent(new Event("input"));
}
function mdCompleteClose() {
  adler.complete?.box.remove();
  adler.complete = null;
}

// Files pasted or dropped into a note: into the vault's attachment folder
// (its settings say where: Notes's is files/, at its top), named the way a
// link likes (Lab Sheet 2.pdf: lab-sheet-2.pdf), and linked: a picture
// pasted in shown in the note, a file dropped as a link with its name. In
// the editor, where the caret is; anywhere else (reading it), at the end.
// Each on a line of its own, ending as the note's lines do.
// Files already in adlerOS, as File objects: so attaching one goes the way
// an upload does (the vault's name for it, its attachment folder, a link).
async function mdFilesFrom(paths) {
  const out = [];
  for (const path of paths) {
    const r = await fetch(fileUrl(path, false), { credentials: "same-origin" }).catch(() => null);
    if (!r?.ok) { toast(`Can't read ${path.split("/").pop()}.`); continue; }
    const blob = await r.blob();
    out.push(new File([blob], path.split("/").pop(), { type: blob.type }));
  }
  return out;
}

// What a note can show of a file (an embed rather than a link).
const MD_EMBEDDABLE = /\.(pdf|png|jpe?g|gif|webp|avif|svg|bmp|mp4|webm|mov|m4v|mp3|ogg|opus|wav|m4a|flac|md)$/i;

async function mdPasteFiles(e, list, area, tab, { dropped = false, show = false, auto = false } = {}) {
  if (!list?.length || !tab.writable) return;
  e.preventDefault();
  const dir = mdAttachmentDir(tab.path);
  const where = mdFull(dir).replace(/\/$/, "");
  const end = mdLineEnd(tab.text || "");
  const caret = area ? [area.selectionStart, area.selectionEnd] : null; // where it goes: the upload takes a moment
  const links = [];
  for (const file of [...list]) {
    const stamp = new Date().toISOString().replace(/\D/g, "").slice(0, 14);
    const pasted = !file.name || file.name === "image.png";
    let name = pasted ? `Pasted image ${stamp}.${(file.type.split("/")[1] || "png").replace("jpeg", "jpg")}` : mdFileName(file.name);
    // Taken already: -2, -3… (the vault's way), not the server's " (2)".
    if (!pasted) {
      const dot = name.lastIndexOf(".");
      const [stem, ext] = dot > 0 ? [name.slice(0, dot), name.slice(dot)] : [name, ""];
      for (let n = 2; adler.names.has(`${dir ? `${dir}/` : ""}${name}`); n++) name = `${stem}-${n}${ext}`;
    }
    const reply = await mdUpload(file, where, name);
    if (!reply) continue;
    const rel = `${dir ? `${dir}/` : ""}${reply.name}`;
    adler.names.add(rel);
    // auto (dragged in from My Computer or the desktop): shown when it can be.
    const shown = show || (auto ? MD_EMBEDDABLE.test(file.name) : !dropped && file.type.startsWith("image/"));
    links.push(mdLinkTo(tab.path, rel, pasted ? reply.name : file.name.replace(/\.[^.]+$/, ""), shown));
  }
  if (!links.length) return;
  if (area?.isConnected) {
    // A line of its own: after what's on the caret's line, if anything.
    area.focus({ preventScroll: true });
    area.setSelectionRange(caret[0], caret[1]);
    const before = area.value.slice(0, caret[0]);
    const lead = before && !before.endsWith("\n") ? "\n" : "";
    const insert = `${lead}${links.map((l) => `${l}${end}`).join("\n")}\n`;
    // As typing would (so Ctrl+Z takes it back); else straight into its text.
    if (area.mdFlow || !document.execCommand("insertText", false, insert)) area.setRangeText(insert, caret[0], caret[1], "end");
    area.dispatchEvent(new Event("input"));
  } else {
    const nl = tab.crlf ? "\r\n" : "\n";
    // After the last line (its own line end, spaces and all, kept), blank lines aside.
    tab.text = `${(tab.text || "").replace(/(\r?\n[ \t]*)+$/, "")}${nl}${links.map((l) => `${l}${end}`).join(nl)}${nl}`;
    mdDirty(tab, 300);
    mdRenderMain();
  }
  toast(links.length === 1 ? `${list[0].name} is in ${dir || "the vault"}, linked here.` : `${links.length} files are in ${dir || "the vault"}, linked here.`);
  mdRefreshIndex();
}

// A file's name as a link likes it: lower case, a hyphen for each run of
// spaces and the like (Lab Sheet 2.pdf: lab-sheet-2.pdf; Culture & Co..pdf:
// culture-co.pdf). A name that's only other letters (Arabic, say) is kept.
function mdFileName(name) {
  const dot = name.lastIndexOf(".");
  const stem = dot > 0 ? name.slice(0, dot) : name;
  const ext = dot > 0 ? name.slice(dot + 1).toLowerCase().replace(/[^a-z0-9]/g, "") : "";
  const slug = stem.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase()
    .replace(/[^a-z0-9._-]+/g, "-").replace(/-{2,}/g, "-").replace(/\.{2,}/g, ".").replace(/^[-._]+|[-._]+$/g, "");
  return slug ? `${slug}${ext ? `.${ext}` : ""}` : name;
}

// How the note's lines end: with spaces (a Markdown line break), if most do.
function mdLineEnd(text) {
  const lines = text.split(/\r?\n/).filter((l) => l.trim());
  const spaced = lines.filter((l) => / {2,}$/.test(l));
  if (lines.length && spaced.length / lines.length > 0.4) return spaced[spaced.length - 1].match(/ +$/)[0];
  return "";
}

function mdUpload(file, dir, name) {
  return new Promise((resolve) => {
    const xhr = new XMLHttpRequest();
    xhr.open("PUT", `/api/files/upload?dir=${encodeURIComponent(dir)}&name=${encodeURIComponent(name)}`);
    xhr.onloadend = () => {
      if (xhr.status === 200) return resolve(JSON.parse(xhr.responseText));
      let error = "it didn't upload";
      try { error = JSON.parse(xhr.responseText).error || error; } catch { /* not JSON */ }
      toast(`${name}: ${error}`);
      resolve(null);
    };
    xhr.send(file);
  });
}

function mdAttachmentDir(noteRel) {
  const a = (mdSetting("app").attachmentFolderPath ?? "/").trim();
  if (a === "/" || a === "") return "";
  if (a === "./" || a === ".") return mdFolderOf(noteRel);
  if (a.startsWith("./")) return mdNorm(`${mdFolderOf(noteRel)}/${a.slice(2)}`);
  return a.replace(/^\/+|\/+$/g, "");
}

// ------------------------------------------------------------- saving

// Saved a moment after you stop typing (and when you leave the note), as
// Obsidian does.
function mdDirty(tab, wait = 1200) {
  if (!tab.dirty) {
    tab.dirty = true;
    mdRenderTabs();
  }
  clearTimeout(tab.timer);
  tab.timer = setTimeout(() => mdSave(tab), wait);
}

async function mdSave(tab) {
  if (!tab || tab.kind === "graph" || tab.kind === "file" || !tab.dirty || tab.saving || !tab.writable) return true;
  clearTimeout(tab.timer);
  tab.saving = true;
  const text = tab.text;
  const reply = await filesPost("text", { path: mdFull(tab.path), text, mtime: tab.mtime ?? undefined });
  tab.saving = false;
  if (reply?.conflict) {
    const answer = await choiceDialog({
      title: `${mdNoteName(tab.path)} changed somewhere else`,
      body: "Obsidian, Syncthing or another window changed it since you opened it here.",
      choices: [{ label: "Keep both (mine as a copy)", value: "copy" }, { label: "Use theirs", value: "theirs", kind: "destructive" }, { label: "Keep mine", value: "mine", kind: "primary" }],
    });
    if (answer === "mine") { tab.mtime = null; tab.saving = false; return mdSave(tab); }
    if (answer === "theirs") { tab.dirty = false; await mdLoadTab(tab); return true; }
    if (answer === "copy") {
      const copy = await mdCreate(tab.path.replace(/\.md$/i, " (conflict).md"), text);
      tab.dirty = false;
      await mdLoadTab(tab);
      if (copy) mdOpen(copy, { newTab: true });
    }
    return false;
  }
  if (!reply) return false;
  tab.mtime = reply.mtime;
  if (tab.text === text) tab.dirty = false;
  mdRenderTabs();
  const state = $("md-main").querySelector(".md-note-state");
  if (state && tab === mdTab()) state.textContent = tab.dirty ? "Not saved yet" : "";
  clearTimeout(adler.reindex);
  adler.reindex = setTimeout(mdRefreshIndex, 1500);
  return true;
}

async function mdSaveAll() { for (const t of adler.tabs) await mdSave(t); }

// --------------------------------------------- notes, folders, renames

async function mdCreate(rel, text) {
  let path = rel;
  for (let n = 1; adler.names.has(path); n++) path = rel.replace(/(\.\w+)$/, ` ${n}$1`);
  const reply = await filesPost("text", { path: mdFull(path), text, create: true });
  if (!reply) return null;
  adler.names.add(path);
  adler.index.files.push({ path, size: text.length, mtime: reply.mtime, links: [], tags: [], headings: [], front: "" });
  mdIndex();
  mdRenderSide();
  mdRefreshIndex();
  return path;
}

async function mdNewNote(folder = null) {
  if (!adler.index?.writable) return toast("This vault is read-only here.");
  const dir = folder ?? mdNewNoteDir(mdTab());
  if (dir) adler.expanded.add(dir);
  const made = await mdCreate(`${dir ? `${dir}/` : ""}Untitled.md`, "");
  if (!made) return;
  await mdOpen(made, { mode: "edit" });
  requestAnimationFrame(() => { const t = $("md-main").querySelector(".md-title"); t?.focus(); t?.select(); });
}

// Where a new note goes (Obsidian's newFileLocation): "current", the folder
// of what's open (a folder, itself).
function mdNewNoteDir(tab) {
  const app = mdSetting("app");
  if (app.newFileLocation === "current" && tab?.path != null) return tab.kind === "folder" ? tab.path : mdFolderOf(tab.path);
  if (app.newFileLocation === "folder") return String(app.newFileFolderPath || "").replace(/^\/+|\/+$/g, "");
  return "";
}

async function mdNewFolder(parent) {
  const name = await nameDialog({ title: "New folder", button: "Create" });
  if (!name) return;
  if (await filesPost("mkdir", { path: mdFull(parent).replace(/\/$/, "") || adler.vault, name })) {
    adler.expanded.add(parent ? `${parent}/${name}` : name);
    mdRefreshIndex();
  }
}

// A rename or a move. Links to it (and its own relative ones) follow, when
// the vault says so (Obsidian's Automatically update internal links); else
// you're asked. Moved to another folder, its link goes from the old folder's
// page to the new one's (the server does it, with the links).
async function mdRename(from, to) {
  if (adler.names.has(to) || adler.index.folders.includes(to)) return toast(`There's already ${to.split("/").pop()} there.`);
  let links = mdSetting("app").alwaysUpdateLinks === true;
  if (!links && (adler.backlinks.get(from)?.size || [...adler.backlinks.keys()].some((k) => k.startsWith(`${from}/`)))) {
    const answer = await choiceDialog({ title: "Update the links to it?", body: "Other notes link to it.",
      choices: [{ label: "Cancel", value: null }, { label: "Don't", value: "no" }, { label: "Update them", value: "yes", kind: "primary" }] });
    if (!answer) return;
    links = answer === "yes";
  }
  await mdSaveAll(); // any of them may have a link to it
  const reply = await mdPost("rename", { vault: adler.vault, from, to, links });
  if (!reply) return;
  const moved = (p) => (p === from ? to : p?.startsWith(`${from}/`) ? to + p.slice(from.length) : p);
  for (const t of adler.tabs) {
    t.path = moved(t.path);
    for (const l of [...(t.back || []), ...(t.fwd || [])]) l.path = moved(l.path);
  }
  if (reply.page) toast(`Moved; its link is on ${mdNoteName(reply.page)} now.`);
  else if (reply.updated) toast(`Moved; ${reply.updated} note${reply.updated === 1 ? "" : "s"} with links to it updated.`);
  await mdRefreshIndex();
  for (const t of adler.tabs) if (t.kind === "note" && !t.dirty) t.text = null;
  mdKeepTabs();
  mdDrawAll();
  const tab = mdTab();
  if (tab && tab.text === null) mdLoadTab(tab);
}

async function mdRenameDialog(path) {
  const isNoteFile = mdIsNote(path);
  const name = await nameDialog({ title: "Rename", value: isNoteFile ? mdNoteName(path) : path.split("/").pop(), button: "Rename" });
  if (!name) return;
  const folder = mdFolderOf(path);
  mdRename(path, `${folder ? `${folder}/` : ""}${name}${isNoteFile && !/\.md$/i.test(name) ? ".md" : ""}`);
}

async function mdMoveDialog(path) {
  const folders = ["", ...adler.index.folders].filter((f) => f !== path && !f.startsWith(`${path}/`) && f !== mdFolderOf(path));
  const pick = await new Promise((resolve) => {
    const list = el("div", { class: "picker-list" }, ...folders.map((f) => {
      const b = el("button", { type: "button", class: "picker-row" }, f || `${adler.index.name} (its top)`);
      b.addEventListener("click", () => { closeModal(); resolve(f); });
      return b;
    }));
    const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
    cancel.addEventListener("click", () => { closeModal(); resolve(null); });
    openModal(el("div", { class: "dialog material picker-dialog", role: "dialog", "aria-modal": "true" }, el("h2", {}, `Move ${path.split("/").pop()} to…`), list,
      el("div", { class: "dialog-actions" }, cancel)), { onClose: () => resolve(null) });
  });
  if (pick !== null) mdMoveInto(path, pick);
}

async function mdDelete(path) {
  const ok = await confirmDialog({ title: `Delete ${path.split("/").pop()}?`, body: `It goes to the Trash (in ${computerName()}), where you can bring it back.`, button: "Delete", destructive: true });
  if (!ok || !(await filesPost("delete", { paths: [mdFull(path)] }))) return;
  adler.tabs = adler.tabs.filter((t) => t.path !== path && !t.path?.startsWith(`${path}/`));
  adler.active = Math.min(adler.active, adler.tabs.length - 1);
  mdKeepTabs();
  await mdRefreshIndex();
  mdDrawAll();
}
