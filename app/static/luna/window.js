// Luna's window, its sidebar, search and tags, and the tabs.
"use strict";

// ------------------------------------------------------------- the window

function mdBuild() {
  if (adler.built) return;
  adler.built = true;
  const ribbonButton = (label, paths, run, keys = "") => {
    const b = el("button", { type: "button", class: "md-ribbon-button", title: label, "aria-label": label }, svg(paths));
    b.addEventListener("click", run);
    return keys ? keyTitle(b, label, keys) : b;
  };
  const close = el("button", { class: "sheet-close md-close", type: "button", "aria-label": "Close Luna" }, svg(["M18 6 6 18", "m6 6 12 12"]));
  close.addEventListener("click", closeLuna);
  const section = el("section", { id: "luna", class: "sheet md-sheet", "aria-label": "Luna", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close,
    el("div", { class: "md-shell" },
      el("nav", { class: "md-ribbon", "aria-label": "Luna" },
        ribbonButton("Files", ["M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"], () => mdPane("files")),
        ribbonButton("Search", ["M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16z", "m21 21-4.3-4.3"], () => mdPane("search"), "luna.search"),
        ribbonButton("Tags", ["M12 2H2v10l9.3 9.3a1 1 0 0 0 1.4 0l8.6-8.6a1 1 0 0 0 0-1.4z", "M7 7h.01"], () => mdPane("tags")),
        ribbonButton("Graph", ["M5 6a2 2 0 1 0 0-.01", "M19 6a2 2 0 1 0 0-.01", "M12 19a2 2 0 1 0 0-.01", "M7 6h10", "m6 8 5 9", "m18 8-5 9"], () => mdOpenGraph(), "luna.graph"),
        ribbonButton("Quick switcher", ["M4 7h16", "M4 12h16", "M4 17h10"], () => mdSwitcher(), "luna.find"),
        ribbonButton("New note", ["M12 5v14", "M5 12h14"], () => mdNewNote()),
        ribbonButton("Today's daily note", ["M8 2v4", "M16 2v4", "M3 10h18", "M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2z"], () => mdDailyNote()),
        ribbonButton("In numbers", ["M4 20V10", "M10 20V4", "M16 20v-7", "M22 20H2"], () => adler.vault && nnShow(adler.vault)),
        el("span", { class: "md-ribbon-gap" }),
        ribbonButton("Links, outline and tags", ["M3 5h18v14H3z", "M15 5v14"], () => mdToggleRight())),
      el("aside", { class: "md-side", id: "md-side" }),
      el("div", { class: "md-center" }, el("div", { class: "md-tabs", id: "md-tabs", role: "tablist" }), el("div", { class: "md-main", id: "md-main" })),
      el("aside", { class: "md-right", id: "md-right" })));
  document.body.insertBefore(section, $("modal"));
  // Its ribbon's bottom: the sidebar's button, under the right panel's.
  section.querySelector(".md-ribbon").append(sideToggle(section, "luna", "md-ribbon-button md-side-toggle"));
  // Dragged in from My Computer or the desktop: into the note in front, as
  // its attachments (shown when they can be), at its end.
  registerFileDrop({
    node: () => (isOpen("luna") && mdTab()?.kind === "note" && mdTab().writable ? $("md-main") : null),
    accepts: () => true,
    drop: async (paths) => {
      const tab = mdTab();
      if (tab) mdPasteFiles({ preventDefault() {} }, await mdFilesFrom(paths), null, tab, { auto: true });
    },
  });
  registerWindow("luna", { title: "Luna", close: closeLuna, hide: () => closeWindow("luna"), dock: "luna", size: [1180, 760] });
  section.addEventListener("keydown", mdKeys);
  section.classList.toggle("md-no-right", !adler.right);
  if (winLoad(MD_FOCUS_KEY, false) === true) mdFocus(true);
}

async function closeLuna() {
  await mdSaveAll();
  closeWindow("luna");
}

function mdKeys(e) {
  const mod = e.ctrlKey || e.metaKey;
  if (e.key === "Escape" && $("luna").classList.contains("md-focus") && !e.target.closest("input, textarea, [contenteditable]")) { e.preventDefault(); e.stopPropagation(); return mdFocus(false); }
  // Alt+↑: up, as the ↑ by the note's path goes (its folder's note, the one above).
  if (e.altKey && !mod && e.key === "ArrowUp") {
    const up = $("luna").querySelector(".md-main .md-up:not([disabled])");
    if (up) { e.preventDefault(); up.click(); }
    return;
  }
  if (!mod) return;
  const k = e.key.toLowerCase();
  if (k === "o") { e.preventDefault(); return mdSwitcher(); }
  if (k === "s") { e.preventDefault(); return mdSave(mdTab()); }
  if (k === "e") { e.preventDefault(); const t = mdTab(); if (t?.kind === "note") mdSetMode(t, t.mode === "read" ? t.editMode || "live" : "read"); return; }
  if (k === "g") { e.preventDefault(); return mdOpenGraph(); }
  // Ctrl+/: Insert… (everything Markdown does), where the caret is.
  if (e.key === "/") {
    e.preventDefault();
    const t = mdTab();
    if (t?.kind === "note") mdEditorAt(t, document.activeElement).then((a) => mdInsertPalette(t, a));
    return;
  }
  if (k === "f" && e.shiftKey) { e.preventDefault(); mdPane("search"); return $("md-search-input")?.focus(); }
}

function mdToggleRight() {
  adler.right = !adler.right;
  winSave("adleros.mdRight", adler.right);
  $("luna").classList.toggle("md-no-right", !adler.right);
}

function mdPane(name) {
  adler.pane = name;
  mdRenderSide();
  if (name === "search") requestAnimationFrame(() => $("md-search-input")?.focus());
}

function mdDrawAll() {
  mdRenderSide();
  mdRenderTabs();
  mdRenderMain();
  mdRenderRight();
}

// ---------------------------------------------------------- the sidebar

function mdRenderSide() {
  const side = $("md-side");
  if (!adler.index) return;
  const head = el("div", { class: "md-side-head" });
  const vaultButton = el("button", { type: "button", class: "md-vault-button", title: "Your vaults" }, adler.index.name, el("span", { "aria-hidden": "true" }, " ▾"));
  vaultButton.addEventListener("click", () => { const r = vaultButton.getBoundingClientRect(); mdVaultMenu(r.left, r.bottom + 4); });
  head.append(vaultButton);
  if (adler.pane === "files") {
    const newNote = el("button", { type: "button", class: "md-icon-button", title: "New note", "aria-label": "New note" }, svg(["M12 20h9", "M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4Z"]));
    const newFolder = el("button", { type: "button", class: "md-icon-button", title: "New folder", "aria-label": "New folder" }, svg(["M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z", "M12 10v6", "M9 13h6"]));
    newNote.addEventListener("click", () => mdNewNote());
    newFolder.addEventListener("click", () => mdNewFolder(""));
    head.append(newNote, newFolder);
  }
  const body = el("div", { class: "md-side-body" });
  if (adler.pane === "files") body.append(mdTree());
  else if (adler.pane === "search") body.append(...mdSearchPane());
  else body.append(mdTagsPane());
  side.replaceChildren(head, body);
}

// The vault's folders and files, folders first, names A to Z; a note
// without its .md.
function mdTree() {
  const root = { folders: new Map(), files: [] };
  const at = (path) => {
    let node = root;
    for (const part of path ? path.split("/") : []) {
      if (!node.folders.has(part)) node.folders.set(part, { folders: new Map(), files: [] });
      node = node.folders.get(part);
    }
    return node;
  };
  for (const folder of adler.index.folders) at(folder);
  for (const f of adler.index.files) at(mdFolderOf(f.path)).files.push(f.path);
  const byName = (a, b) => a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" });
  const current = mdTab()?.kind === "folder" ? null : mdTab()?.path;
  const currentFolder = mdTab()?.kind === "folder" ? mdTab().path : null;
  const draw = (node, prefix, depth) => [
    ...[...node.folders.keys()].sort(byName).map((name) => {
      const path = prefix ? `${prefix}/${name}` : name;
      const open = adler.expanded.has(path);
      const row = el("div", { class: `md-tree-row md-tree-folder${open ? " open" : ""}${path === currentFolder ? " current" : ""}`, style: `--depth:${depth}`, draggable: "true", "data-path": path, tabindex: "0" },
        el("span", { class: "md-tree-caret", "aria-hidden": "true" }, "›"), el("span", { class: "md-tree-name" }, name));
      row.addEventListener("click", () => {
        if (open) adler.expanded.delete(path); else adler.expanded.add(path);
        winSave(`adleros.mdFolders:${adler.vault}`, [...adler.expanded]);
        mdRenderSide();
      });
      row.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, mdFolderMenu(path)); });
      mdDragRow(row, path, true);
      return el("div", { class: "md-tree-group" }, row, ...(open ? draw(node.folders.get(name), path, depth + 1) : []));
    }),
    ...node.files.sort((a, b) => byName(a.split("/").pop(), b.split("/").pop())).map((path) => {
      const note = mdIsNote(path);
      const row = el("div", { class: `md-tree-row md-tree-file${note ? "" : " attachment"}${path === current ? " current" : ""}`, style: `--depth:${depth}`,
        draggable: "true", "data-path": path, tabindex: "0", title: path }, el("span", { class: "md-tree-name" }, note ? mdNoteName(path) : path.split("/").pop()));
      row.addEventListener("click", (e) => mdOpen(path, { newTab: e.ctrlKey || e.metaKey }));
      row.addEventListener("auxclick", (e) => { if (e.button === 1) mdOpen(path, { newTab: true }); });
      row.addEventListener("keydown", (e) => { if (e.key === "Enter") mdOpen(path); });
      row.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, mdFileMenu(path)); });
      mdDragRow(row, path, false);
      return row;
    }),
  ];
  const tree = el("div", { class: "md-tree", role: "tree" }, ...draw(root, "", 0));
  // Dropped on the empty space below: to the vault's top.
  tree.addEventListener("dragover", (e) => { if (e.target === tree) e.preventDefault(); });
  tree.addEventListener("drop", (e) => { if (e.target === tree) { e.preventDefault(); mdMoveInto(e.dataTransfer.getData("text/x-luna"), ""); } });
  return tree;
}

// Drag a file or folder onto a folder to move it there (its links follow).
function mdDragRow(row, path, isFolder) {
  row.addEventListener("dragstart", (e) => { e.dataTransfer.setData("text/x-luna", path); e.dataTransfer.effectAllowed = "move"; });
  if (!isFolder) return;
  row.addEventListener("dragover", (e) => { if (e.dataTransfer.types.includes("text/x-luna")) { e.preventDefault(); row.classList.add("drop-target"); } });
  row.addEventListener("dragleave", () => row.classList.remove("drop-target"));
  row.addEventListener("drop", (e) => {
    e.preventDefault();
    row.classList.remove("drop-target");
    mdMoveInto(e.dataTransfer.getData("text/x-luna"), path);
  });
}

function mdMoveInto(from, folder) {
  if (!from || from === folder || folder.startsWith(`${from}/`) || mdFolderOf(from) === folder) return;
  mdRename(from, folder ? `${folder}/${from.split("/").pop()}` : from.split("/").pop());
}

function mdFileMenu(path) {
  const items = [{ label: "Open", run: () => mdOpen(path) }, { label: "Open in a new tab", run: () => mdOpen(path, { newTab: true }) }];
  if (adler.index.writable) {
    items.push({ label: "Rename…", run: () => mdRenameDialog(path) },
      { label: "Move to…", run: () => mdMoveDialog(path) },
      { label: "Delete", run: () => mdDelete(path), destructive: true });
  }
  if (mdIsNote(path)) items.push({ label: "Links to other apps…", run: () => lkDialog(lkNote(mdFull(path))) }, { label: "Open in Notepad", run: () => openNotepad(mdFull(path), { markdown: false }) });
  items.push({ label: `Show in ${computerName()}`, run: () => openFiles(mdFull(mdFolderOf(path) ? mdFolderOf(path) : "").replace(/\/$/, "")) });
  return items;
}

function mdFolderMenu(path) {
  return [
    { label: "Open", run: () => mdOpenFolder(path) }, { label: "Open in a new tab", run: () => mdOpenFolder(path, { newTab: true }) },
    ...(adler.index.writable ? [{ label: "New note here", run: () => mdNewNote(path) }, { label: "New folder here", run: () => mdNewFolder(path) },
      { label: "Rename…", run: () => mdRenameDialog(path) }, { label: "Delete", run: () => mdDelete(path), destructive: true }] : []),
    { label: `Show in ${computerName()}`, run: () => openFiles(mdFull(path)) },
  ];
}

// ----------------------------------------------------------- search, tags

function mdSearchPane() {
  const input = el("input", { id: "md-search-input", class: "field-input md-search-input", type: "search", placeholder: "Search the vault (tag:#name, path:folder)", value: adler.query || "" });
  const results = el("div", { class: "md-search-results" });
  let timer = null;
  const run = async () => {
    const q = input.value.trim();
    adler.query = q;
    if (!q) return results.replaceChildren();
    const tag = q.match(/^tag:#?(\S+)$/i);
    const path = q.match(/^path:(\S+)$/i);
    if (tag || path) {
      const hits = [...adler.notes.values()].filter((n) => (tag ? n.tags.some((t) => t === tag[1] || t.startsWith(`${tag[1]}/`)) : n.path.toLowerCase().includes(path[1].toLowerCase())));
      return results.replaceChildren(...hits.map((n) => mdHitRow(n.path, [])), ...(hits.length ? [] : [el("p", { class: "no-results" }, "Nothing.")]));
    }
    const { status, body } = await api(`/api/notes/search?vault=${encodeURIComponent(adler.vault)}&q=${encodeURIComponent(q)}`).catch(() => ({ status: 0 }));
    if (status !== 200 || input.value.trim() !== q) return;
    results.replaceChildren(...body.hits.map((h) => mdHitRow(h.path, h.lines, q)), ...(body.hits.length ? [] : [el("p", { class: "no-results" }, "Nothing.")]));
  };
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(run, 220); });
  if (adler.query) setTimeout(run);
  return [input, results];
}

function mdHitRow(path, lines, q = "") {
  const words = q.toLowerCase().split(/\s+/).filter(Boolean);
  const mark = (line) => {
    const out = [];
    let rest = line;
    while (rest) {
      let best = -1, len = 0;
      for (const w of words) { const i = rest.toLowerCase().indexOf(w); if (i >= 0 && (best < 0 || i < best)) { best = i; len = w.length; } }
      if (best < 0) { out.push(rest); break; }
      out.push(rest.slice(0, best), el("mark", {}, rest.slice(best, best + len)));
      rest = rest.slice(best + len);
    }
    return out;
  };
  const row = el("button", { type: "button", class: "md-hit" }, el("span", { class: "md-hit-name" }, mdNoteName(path)),
    el("span", { class: "md-hit-path" }, mdFolderOf(path)), ...lines.map((l) => el("span", { class: "md-hit-line" }, ...mark(l))));
  row.addEventListener("click", (e) => mdOpen(path, { newTab: e.ctrlKey || e.metaKey }));
  return row;
}

function mdTagsPane() {
  const tags = [...adler.tags].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]));
  return el("div", { class: "md-tags" }, ...tags.map(([t, n]) => {
    const b = el("button", { type: "button", class: "md-tag-row" }, el("span", {}, `#${t}`), el("span", { class: "md-count" }, String(n)));
    b.addEventListener("click", () => mdSearchFor(`tag:#${t}`));
    return b;
  }), ...(tags.length ? [] : [el("p", { class: "no-results" }, "No tags in this vault yet.")]));
}

function mdSearchFor(q) {
  adler.query = q;
  mdPane("search");
}

// ---------------------------------------------------------------- tabs

function mdNewTab(kind, path) {
  return { kind, path, text: kind === "folder" ? "" : null, mtime: null, dirty: false, saving: false, writable: true,
    mode: kind === "note" ? winLoad(MD_MODE_KEY, "live") : "read", timer: null, scroll: 0 };
}

// A file in a tab: the tab it's in already, else this one (unless its note
// has unsaved changes), or a new one.
async function mdOpen(path, { newTab = false, line = null, mode = null, top = false } = {}) {
  if (!path) return;
  const kind = mdIsNote(path) ? "note" : /\.base$/i.test(path) ? "base" : "file";
  let i = adler.tabs.findIndex((t) => t.path === path && t.kind === kind);
  if (i < 0) {
    const tab = mdNewTab(kind, path);
    // Followed from a link: the page from its top, to read (not at its end, mdOpensAtEnd).
    if (top) tab.placed = true;
    // A new note, to write in: Live, unless you edit in Source (or Both).
    if (mode) tab.mode = mode === "edit" && tab.mode !== "edit" && tab.mode !== "split" ? "live" : mode;
    const here = mdTab();
    if (!newTab && here && !here.dirty && here.kind !== "graph") {
      await mdSave(here);
      mdWent(here, tab);
      adler.tabs[adler.active] = tab;
      i = adler.active;
    } else {
      adler.tabs.splice(adler.active + 1, 0, tab);
      i = adler.active + 1;
    }
  }
  mdActivate(i);
  if (line !== null) adler.tabs[i].gotoLine = line;
}

// Back and forward (the mouse's side buttons), in a tab: where it's been.
// Its place in a note or a folder too.
const mdLoc = (t) => ({ kind: t.kind, path: t.path, scroll: (t === adler.shown ? $("md-main").querySelector(".md-scroll")?.scrollTop : t.scroll) || 0 });
const mdLocThere = (l) => (l.kind === "folder" ? mdFolderThere(l.path) : adler.names.has(l.path));

function mdWent(from, to) {
  to.back = [...(from.back || []), mdLoc(from)].slice(-100);
  to.fwd = [];
}

async function mdNav(dir) {
  const here = mdTab();
  if (!here || here.kind === "graph" || !adler.index) return;
  const stack = (dir < 0 ? here.back : here.fwd) || [];
  let to;
  while ((to = stack.pop()) && !mdLocThere(to)); // gone since: past it
  if (!to) return;
  if (!(await mdSave(here))) { stack.push(to); return; }
  const tab = mdNewTab(to.kind, to.path);
  const now = mdLoc(here);
  tab.scroll = to.scroll;
  tab.back = dir < 0 ? stack : [...(here.back || []), now];
  tab.fwd = dir < 0 ? [...(here.fwd || []), now] : stack;
  adler.tabs[adler.active] = tab;
  mdActivate(adler.active);
}
registerNav("luna", (dir) => mdNav(dir));

async function mdActivate(i) {
  // Where you were in what's showing (not the tab that's taken its place).
  const prev = adler.shown;
  if (prev && (prev.kind === "note" || prev.kind === "folder")) prev.scroll = $("md-main").querySelector(".md-scroll")?.scrollTop || 0;
  adler.active = i;
  mdKeepTabs();
  const tab = mdTab();
  mdRenderTabs();
  mdRenderSide();
  if (tab && tab.text === null && tab.kind !== "graph" && tab.kind !== "file") await mdLoadTab(tab);
  else mdRenderMain();
  mdRenderRight();
}

function mdKeepTabs() {
  winSave(`adleros.mdTabs:${adler.vault}`, { tabs: adler.tabs.map((t) => ({ kind: t.kind, path: t.path })), active: adler.active });
}

async function mdCloseTab(i) {
  const tab = adler.tabs[i];
  if (tab) await mdSave(tab);
  adler.tabs.splice(i, 1);
  if (adler.active >= adler.tabs.length) adler.active = adler.tabs.length - 1;
  mdKeepTabs();
  mdDrawAll();
  const now = mdTab();
  if (now && now.text === null && now.kind !== "graph" && now.kind !== "file") mdLoadTab(now);
}

function mdRenderTabs() {
  $("md-tabs").replaceChildren(...adler.tabs.map((t, i) => {
    const name = mdTabName(t);
    const close = el("button", { type: "button", class: "md-tab-close", "aria-label": `Close ${name}` }, "×");
    close.addEventListener("click", (e) => { e.stopPropagation(); mdCloseTab(i); });
    const tab = el("div", { class: `md-tab${i === adler.active ? " active" : ""}`, role: "tab", "aria-selected": String(i === adler.active), title: t.kind === "graph" ? "Graph" : t.path || adler.index.name },
      el("span", { class: "md-tab-name" }, `${t.dirty ? "● " : ""}${name}`), close);
    tab.addEventListener("click", () => mdActivate(i));
    tab.addEventListener("auxclick", (e) => { if (e.button === 1) mdCloseTab(i); });
    return tab;
  }));
  titleWindow("luna", "Luna");
}

function mdTabName(t) {
  if (t.kind === "graph") return "Graph";
  if (t.kind === "folder") return t.path ? t.path.split("/").pop() : adler.index.name;
  return t.kind === "note" ? mdNoteName(t.path) : t.path.split("/").pop();
}

async function mdLoadTab(tab) {
  const { status, body } = await api(`/api/files/text?path=${encodeURIComponent(mdFull(tab.path))}`).catch(() => ({ status: 0 }));
  if (status === 401) return showLock();
  if (status !== 200) {
    toast(body?.error || `Can't open ${tab.path}.`);
    tab.text = "";
    tab.writable = false;
  } else {
    Object.assign(tab, { text: body.text, mtime: body.mtime, writable: body.writable !== false && adler.index.writable, dirty: false, crlf: undefined });
  }
  if (tab === mdTab()) { mdRenderMain(); mdRenderRight(); mdRenderTabs(); }
}
