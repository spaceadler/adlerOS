// A folder shown in a tab, and the path of folders over a note.
"use strict";

// ------------------------------------------------------------- folders

const mdFolderThere = (path) => path === "" || adler.index.folders.includes(path);

// The path over a note (a folder, a Base): the vault, then each folder it's
// in, a click away (Ctrl: a new tab); ↑, the folder one up (from a note,
// its own).
function mdCrumbs(tab) {
  const folder = tab.kind === "folder" ? tab.path : mdFolderOf(tab.path);
  const parts = folder ? folder.split("/") : [];
  // A folder's own note (uni.md in Uni): up from it is the folder above, not its own.
  const own = tab.kind === "note" && folder && mdFolderNote(folder) === tab.path;
  const above = tab.kind !== "folder" ? (own ? mdFolderOf(folder) : folder) : folder ? mdFolderOf(folder) : null;
  // A PDF or a picture: up is the note it's from (where you opened it, else
  // the one that links to it), not the folder it's kept in.
  const home = tab.kind === "file" ? mdFileHome(tab) : null;
  // Up, otherwise: the note of the folder above (Uni/uni.md: Academics/
  // academics.md), else that folder.
  const upNote = home ? null : mdUpNote(tab, folder);
  const label = home ? `Back to ${mdNoteName(home.path)}` : upNote ? `Up to ${mdNoteName(upNote)}` : "Up one folder";
  const up = el("button", { type: "button", class: "md-icon-button md-up", title: label, "aria-label": label }, svg(["M12 19V5", "m5 12 7-7 7 7"]));
  if (home) up.addEventListener("click", (e) => (home.back && !(e.ctrlKey || e.metaKey) ? mdNav(-1) : mdOpen(home.path, { newTab: e.ctrlKey || e.metaKey })));
  else if (upNote) up.addEventListener("click", (e) => mdOpen(upNote, { newTab: e.ctrlKey || e.metaKey }));
  else if (above === null) up.disabled = true;
  else up.addEventListener("click", (e) => mdOpenFolder(above, { newTab: e.ctrlKey || e.metaKey }));
  const crumb = (label, path, here) => {
    if (here) return el("span", { class: "md-crumb current", "aria-current": "page" }, label);
    const b = el("button", { type: "button", class: "md-crumb", title: path || adler.index.name }, label);
    b.addEventListener("click", (e) => mdOpenFolder(path, { newTab: e.ctrlKey || e.metaKey }));
    b.addEventListener("auxclick", (e) => { if (e.button === 1) mdOpenFolder(path, { newTab: true }); });
    return b;
  };
  const sep = () => el("span", { class: "md-crumb-sep", "aria-hidden": "true" }, "›");
  const items = [crumb(adler.index.name, "", tab.kind === "folder" && !folder)];
  parts.forEach((name, i) => items.push(sep(), crumb(name, parts.slice(0, i + 1).join("/"), tab.kind === "folder" && i === parts.length - 1)));
  if (tab.kind === "base" || tab.kind === "file") items.push(sep(), crumb(tab.path.split("/").pop(), null, true));
  return [up, el("nav", { class: "md-crumbs", "aria-label": "Folder" }, ...items)];
}

// A folder's own note: the one in it named as it is (Uni: uni.md;
// The-Library: the-library.md), else null.
function mdFolderNote(folder) {
  if (!folder) return null;
  const key = (t) => t.normalize("NFKD").replace(/[\u0300-\u036f]/g, "").toLowerCase().replace(/[^\p{L}\p{N}]+/gu, "");
  const name = key(folder.split("/").pop());
  return [...adler.names].find((n) => mdFolderOf(n) === folder && /\.md$/i.test(n) && key(n.split("/").pop().replace(/\.md$/i, "")) === name) || null;
}

// Where up goes from a note (or a folder): its folder's own note, if this
// isn't it; else the folder above's own note. Null: there's no such note
// (up is the folder, as ever).
function mdUpNote(tab, folder) {
  if (tab.kind === "note" || tab.kind === "base") {
    const own = mdFolderNote(folder);
    if (own && own !== tab.path) return own;
    return folder ? mdFolderNote(mdFolderOf(folder)) : null;
  }
  if (tab.kind === "folder" && folder) return mdFolderNote(mdFolderOf(folder));
  return null;
}

// The note a file belongs to: the one this tab came from, else the first
// that links to it. {path, back: it's the one before, in this tab}.
function mdFileHome(tab) {
  const last = tab.back?.[tab.back.length - 1];
  if (last?.kind === "note" && adler.names.has(last.path)) return { path: last.path, back: true };
  const linking = [...(adler.backlinks.get(tab.path) || [])].filter((p) => adler.names.has(p)).sort();
  return linking.length ? { path: linking[0], back: false } : null;
}

// A folder in a tab (this one, unless its note has changes not saved):
// what's in it, to open. Its folders open in the side's tree too.
async function mdOpenFolder(path, { newTab = false } = {}) {
  if (!adler.index || path === null || path === undefined) return;
  const parts = path ? path.split("/") : [];
  for (let k = 1; k < parts.length; k++) adler.expanded.add(parts.slice(0, k).join("/"));
  winSave(`adleros.mdFolders:${adler.vault}`, [...adler.expanded]);
  let i = adler.tabs.findIndex((t) => t.kind === "folder" && t.path === path);
  if (i < 0) {
    const tab = mdNewTab("folder", path);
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
}

// What's in a folder, right in it: folders first, then its files, by name.
function mdFolderItems(path) {
  const byName = (a, b) => a.localeCompare(b, undefined, { numeric: true, sensitivity: "base" });
  const folders = adler.index.folders.filter((f) => f !== path && mdFolderOf(f) === path).sort(byName);
  const files = adler.index.files.filter((f) => mdFolderOf(f.path) === path).sort((a, b) => byName(a.path.split("/").pop(), b.path.split("/").pop()));
  return { folders, files };
}
const mdFolderSig = (path) => {
  const { folders, files } = mdFolderItems(path);
  return JSON.stringify([folders, files.map((f) => [f.path, f.mtime])]);
};

function mdFolderView(tab) {
  const path = tab.path;
  const name = mdTabName(tab);
  const up = path ? mdFolderOf(path) : null;
  const more = el("button", { type: "button", class: "md-icon-button", title: "More", "aria-label": "More" }, svg(["M12 12h.01", "M19 12h.01", "M5 12h.01"]));
  more.addEventListener("click", () => {
    const r = more.getBoundingClientRect();
    openMenu(r.left, r.bottom + 4, path ? mdFolderMenu(path).slice(2) : [
      ...(adler.index.writable ? [{ label: "New note here", run: () => mdNewNote("") }, { label: "New folder here", run: () => mdNewFolder("") }] : []),
      { label: `Show in ${computerName()}`, run: () => openFiles(adler.vault) },
      { label: "In numbers", run: () => nnShow(adler.vault) },
    ]);
  });
  const make = el("button", { type: "button", class: "chip-button" }, "New note");
  make.addEventListener("click", () => mdNewNote(path));
  const exists = mdFolderThere(path);
  const { folders, files } = exists ? mdFolderItems(path) : { folders: [], files: [] };
  tab.sig = mdFolderSig(path);
  const count = (n, one) => `${n} ${one}${n === 1 ? "" : "s"}`;
  const head = el("div", { class: "md-note-head" }, ...mdCrumbs(tab),
    el("span", { class: "md-note-state" }, exists ? [folders.length && count(folders.length, "folder"), count(files.length, "file")].filter(Boolean).join(", ") : ""),
    ...(adler.index.writable && exists ? [make] : []), ...(exists ? [more] : []));

  const row = (icon, label, detail, target, isFolder) => {
    const open = (newTab) => (isFolder ? mdOpenFolder(target, { newTab }) : mdOpen(target, { newTab }));
    const r = el("div", { class: "md-folder-row", role: "link", tabindex: "0", draggable: "true", "data-path": target, title: target },
      el("span", { class: `file-icon ${icon}` }, svg(FILE_ICONS[icon] || FILE_ICONS.file)),
      el("span", { class: "md-folder-name" }, label), el("span", { class: "md-folder-detail" }, detail));
    r.addEventListener("click", (e) => open(e.ctrlKey || e.metaKey));
    r.addEventListener("auxclick", (e) => { if (e.button === 1) open(true); });
    r.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); open(e.ctrlKey || e.metaKey); } });
    r.addEventListener("contextmenu", (e) => { e.preventDefault(); openMenu(e.clientX, e.clientY, isFolder ? mdFolderMenu(target) : mdFileMenu(target)); });
    mdDragRow(r, target, isFolder);
    return r;
  };
  const inside = (folder) => adler.index.files.reduce((n, f) => n + (f.path.startsWith(`${folder}/`) ? 1 : 0), 0);
  const rows = [
    ...folders.map((f) => row("folder", f.split("/").pop(), count(inside(f), "file"), f, true)),
    ...files.map((f) => {
      const note = mdIsNote(f.path);
      return row(note ? "text" : /\.base$/i.test(f.path) ? "file" : padKind(f.path), note ? mdNoteName(f.path) : f.path.split("/").pop(), when(f.mtime), f.path, false);
    }),
  ];
  const list = el("div", { class: "md-folder-list" }, ...(rows.length ? rows
    : [el("p", { class: "md-right-empty" }, exists ? "Nothing in this folder yet." : "This folder isn't in the vault any more.")]));
  // Dropped on the list (not on a folder in it): moved into this folder.
  list.addEventListener("dragover", (e) => { if (exists && !e.target.closest(".md-folder-row") && e.dataTransfer.types.includes("text/x-luna")) e.preventDefault(); });
  list.addEventListener("drop", (e) => {
    if (e.target.closest(".md-folder-row")) return;
    e.preventDefault();
    mdMoveInto(e.dataTransfer.getData("text/x-luna"), path);
  });
  const scroll = el("div", { class: "md-scroll" }, el("div", { class: "md-page" }, el("h1", { class: "md-folder-title" }, name), list));
  const view = el("div", { class: "md-note md-folder", tabindex: "-1" }, head, scroll);
  // Backspace: up a folder, as in My Computer.
  view.addEventListener("keydown", (e) => {
    if (e.key !== "Backspace" || up === null || e.target.closest("input, textarea, [contenteditable]")) return;
    e.preventDefault();
    view.querySelector(".md-up")?.click(); // as the ↑ goes: the folder note above, else the folder
  });
  requestAnimationFrame(() => {
    scroll.scrollTop = tab.scroll || 0;
    const active = document.activeElement;
    if (!active || active === document.body || !active.isConnected) (view.querySelector(".md-folder-row") || view).focus({ preventScroll: true });
  });
  return view;
}

function mdFileView(tab) {
  const url = fileUrl(mdFull(tab.path), true);
  const kind = padKind(tab.path);
  const media = kind === "image" ? el("img", { src: url, alt: tab.path }) : kind === "video" ? el("video", { src: url, controls: "" })
    : kind === "audio" ? el("audio", { src: url, controls: "" }) : kind === "pdf" ? el("iframe", { src: url, title: tab.path }) : null;
  const head = el("div", { class: "md-note-head" }, ...mdCrumbs(tab));
  if (!media) {
    const open = el("button", { type: "button", class: "button-secondary" }, "Open it");
    open.addEventListener("click", () => openEntry({ name: tab.path.split("/").pop(), dir: false, kind: padKind(tab.path), size: 0 }, mdFull(tab.path)));
    return el("div", { class: "md-note" }, head, el("div", { class: "md-empty" }, el("p", {}, tab.path), open));
  }
  return el("div", { class: "md-note" }, head, el("div", { class: `md-file md-file-${kind}` }, media));
}
