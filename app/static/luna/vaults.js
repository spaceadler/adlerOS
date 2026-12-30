// Luna: Markdown notes in vaults, Obsidian's way, so one vault works in
// both (Obsidian on a laptop through Syncthing, and here). A vault is a
// folder: its notes, its attachments, and the .obsidian settings it reads
// (how links are written, where attachments and new notes go, line breaks,
// daily notes, templates, the graph's) and never writes. Files down the
// side, with search and tags; notes in tabs, to edit, read, or both side by
// side, saved as you go; backlinks, outgoing links and the outline; the
// graph (graph.js); Bases (bases.js).
// Opening Luna (All apps, the dock, the desktop) opens your vault. A
// Markdown file opened from My Computer is Notepad's quick look instead,
// and its File → Load vault comes here (notepad.js).
// Uses $, el, svg, api, toast, registerWindow, openWindow, closeWindow,
// isOpen, toggleWindow, openMenu, openModal, closeModal, confirmDialog,
// choiceDialog, filePicker, filesPost, fileUrl, mdRender, mdFrontmatter,
// yamlParse, mdGraph, mdBase, winLoad, winSave, openInFirefox, openEntry,
// continueList, titleWindow, showLock, padKind, normalizePath.
"use strict";

const adler = {
  vault: null, vaults: [], index: null, names: new Set(), notes: new Map(), backlinks: new Map(), tags: new Map(),
  tabs: [], active: -1, pane: "files", right: winLoad("adleros.mdRight", true) !== false, expanded: new Set(),
  texts: new Map(), refreshTimer: null, built: false, shown: null, // shown: the tab mdRenderMain last drew
};
const MD_MODE_KEY = "adleros.mdMode";
const mdIsNote = (p) => /\.md$/i.test(p);
const mdNoteName = (p) => p.split("/").pop().replace(/\.md$/i, "");
const mdFolderOf = (p) => (p.includes("/") ? p.slice(0, p.lastIndexOf("/")) : "");
const mdFull = (rel) => `${adler.vault}/${rel}`; // its path in My Computer
const mdSetting = (file) => adler.index?.obsidian?.[file] || {};
const mdTab = () => adler.tabs[adler.active] || null;
function mdRel(path) { return path.startsWith(`${adler.vault}/`) ? path.slice(adler.vault.length + 1) : null; }
function mdNorm(path) { return normalizePath(path).slice(1); } // in the vault: no leading /

// ---------------------------------------------------------------- links

// Where a link in note `from` leads, Obsidian's way: from the note's folder,
// then from the vault's top, then a file of that name anywhere (the
// shortest path). { path, exists, heading }.
function mdResolve(from, href, wiki, names = adler.names) {
  let raw = String(href).trim();
  const hash = raw.search(/[#^]/);
  const heading = hash >= 0 ? raw.slice(hash + 1) : "";
  raw = hash >= 0 ? raw.slice(0, hash) : raw;
  try { raw = decodeURIComponent(raw); } catch { /* as it is */ }
  if (!raw) return { path: from, exists: true, heading, self: true };
  const tries = wiki ? [] : [mdNorm(`${mdFolderOf(from)}/${raw}`)];
  tries.push(mdNorm(raw));
  for (const c of tries) for (const x of [c, `${c}.md`]) if (names.has(x)) return { path: x, exists: true, heading };
  const base = raw.split("/").pop().toLowerCase();
  let best = null;
  for (const n of names) {
    const b = n.split("/").pop().toLowerCase();
    if ((b === base || b === `${base}.md`) && (!best || n.length < best.length)) best = n;
  }
  if (best) return { path: best, exists: true, heading };
  const guess = wiki ? `${raw}${/\.\w+$/.test(raw) ? "" : ".md"}` : mdNorm(`${mdFolderOf(from)}/${raw}`);
  return { path: guess, exists: false, heading };
}

// A link from note `from` to `to`, as this vault writes them: [text](path)
// or [[name]], the path relative, absolute or the shortest.
function mdLinkTo(from, to, text, embed = false) {
  const app = mdSetting("app");
  const format = app.newLinkFormat || "shortest";
  const unique = [...adler.names].filter((n) => n.split("/").pop() === to.split("/").pop()).length <= 1;
  let path = format === "relative" ? mdRelative(mdFolderOf(from), to) : format === "absolute" || !unique ? to : to.split("/").pop();
  if (app.useMarkdownLinks) {
    path = path.split("/").map((p) => encodeURIComponent(p).replace(/%2C/g, ",")).join("/");
    return `${embed ? "!" : ""}[${embed ? "" : text}](${path})`;
  }
  const name = path.replace(/\.md$/i, "");
  return `${embed ? "!" : ""}[[${name}${!embed && text && text !== mdNoteName(to) ? `|${text}` : ""}]]`;
}

function mdRelative(fromDir, to) {
  const a = fromDir ? fromDir.split("/") : [];
  const b = to.split("/");
  let k = 0;
  while (k < a.length && k < b.length - 1 && a[k] === b[k]) k++;
  return [...a.slice(k).map(() => ".."), ...b.slice(k)].join("/");
}

// ---------------------------------------------------------------- vaults

// Opening Luna: its window, your vault in it; `path` (a file in My
// Computer, from Notepad's Load vault): its vault, and it open.
async function openLuna(path = null) {
  mdBuild();
  openWindow("luna");
  const { status, body } = await api("/api/notes/vaults").catch(() => ({ status: 0 }));
  if (status === 401) return showLock();
  if (status !== 200) return toast(body?.error || "Can't reach your notes right now.");
  adler.vaults = body.vaults || [];
  const holding = path && adler.vaults.find((v) => path.startsWith(`${v.path}/`));
  const vault = holding?.path || (adler.vault && adler.vaults.some((v) => v.path === adler.vault) ? adler.vault : body.current);
  if (!vault) return mdWelcome();
  if (vault !== adler.vault || !adler.index) await mdLoadVault(vault);
  if (holding) mdOpen(mdRel(path));
}
function toggleLuna() { toggleWindow("luna", () => openLuna()); }

async function mdLoadVault(vault) {
  if (adler.vault && adler.vault !== vault) await mdSaveAll();
  const { status, body } = await api(`/api/notes/index?vault=${encodeURIComponent(vault)}`).catch(() => ({ status: 0 }));
  if (status !== 200) return toast(body?.error || "Can't open that vault.");
  const fresh = adler.vault !== vault;
  adler.vault = vault;
  adler.index = body;
  mdIndex();
  if (fresh) {
    adler.tabs = [];
    adler.active = -1;
    adler.expanded = new Set(winLoad(`adleros.mdFolders:${vault}`, []) || []);
    api("/api/notes/vaults", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ use: vault }) }).catch(() => {});
    const saved = winLoad(`adleros.mdTabs:${vault}`, null);
    for (const t of saved?.tabs || []) {
      if (t.kind === "graph" || adler.names.has(t.path) || (t.kind === "folder" && mdFolderThere(t.path))) adler.tabs.push(mdNewTab(t.kind, t.path));
    }
    adler.active = Math.min(saved?.active ?? 0, adler.tabs.length - 1);
  }
  mdApplyLook();
  mdDrawAll();
  const tab = mdTab();
  if (tab && tab.text === null) mdLoadTab(tab);
  clearInterval(adler.refreshTimer);
  adler.refreshTimer = setInterval(() => { if (isOpen("luna") && !document.hidden) mdRefreshIndex(); }, 30000);
}

// The index again (after a save, a rename, every half minute): notes that
// changed elsewhere and aren't being edited here come back as they are now.
async function mdRefreshIndex() {
  if (!adler.vault) return;
  const { status, body } = await api(`/api/notes/index?vault=${encodeURIComponent(adler.vault)}`).catch(() => ({ status: 0 }));
  if (status !== 200 || body.vault !== adler.vault) return;
  adler.index = body;
  mdIndex();
  for (const tab of adler.tabs) {
    const f = adler.index.files.find((x) => x.path === tab.path);
    if (tab.kind === "note" && f && tab.mtime && Math.abs(f.mtime - tab.mtime) > 0.001 && !tab.dirty && !tab.saving) mdLoadTab(tab);
  }
  // Not while you're typing a search: it'd start over under you.
  if (document.activeElement?.id !== "md-search-input") mdRenderSide();
  mdRenderRight();
  const tab = mdTab();
  if (tab?.kind === "folder" && tab.sig !== mdFolderSig(tab.path)) mdRenderMain();
}

// A vault's notes by path, each with its properties, tags and links. What's
// written in the text as "hours:: 3" is a property too, under one of the same
// name at the top.
function mdNotesOf(files) {
  const names = new Set(files.map((f) => f.path)), notes = new Map();
  const value = (v) => (/^-?\d+(\.\d+)?$/.test(v) ? Number(v) : v === "true" ? true : v === "false" ? false : v);
  for (const f of files) {
    if (!mdIsNote(f.path)) continue;
    let props = {};
    try { props = f.front ? yamlParse(f.front) || {} : {}; } catch { props = {}; }
    if (typeof props !== "object" || Array.isArray(props)) props = {};
    const fromProps = [].concat(props.tags ?? props.tag ?? []).flatMap((t) => String(t).split(/[\s,]+/)).filter(Boolean).map((t) => t.replace(/^#/, ""));
    props = { ...Object.fromEntries(Object.entries(f.fields || {}).map(([k, v]) => [k, value(v)])), ...props };
    notes.set(f.path, { ...f, props, tags: [...new Set([...(f.tags || []), ...fromProps])], links: (f.links || []).map((l) => ({ ...l, ...mdResolve(f.path, l.to, l.wiki, names) })) });
  }
  return notes;
}

// What the index says, ready to use: names, each note's properties, tags
// and resolved links, and who links to whom.
function mdIndex() {
  adler.names = new Set(adler.index.files.map((f) => f.path));
  adler.notes = mdNotesOf(adler.index.files);
  adler.backlinks = new Map();
  adler.tags = new Map();
  for (const { tags } of adler.notes.values()) for (const t of tags) adler.tags.set(t, (adler.tags.get(t) || 0) + 1);
  for (const [from, note] of adler.notes) {
    for (const l of note.links) {
      if (!l.exists || l.path === from) continue;
      if (!adler.backlinks.has(l.path)) adler.backlinks.set(l.path, new Set());
      adler.backlinks.get(l.path).add(from);
    }
  }
}

function mdApplyLook() {
  const look = mdSetting("appearance");
  const box = $("luna");
  box.style.setProperty("--md-accent", look.accentColor || "#8b7cf6");
  box.style.setProperty("--md-font-size", `${Number(look.baseFontSize) || 16}px`);
  box.classList.toggle("md-readable", mdSetting("app").readableLineLength !== false);
}

// No vault yet (a new install without NOTES_DIR): make one or open one.
function mdWelcome() {
  adler.vault = null;
  adler.index = null;
  const make = el("button", { type: "button", class: "button-primary" }, "Create a vault");
  const open = el("button", { type: "button", class: "button-secondary" }, "Open a folder as a vault");
  make.addEventListener("click", mdCreateVault);
  open.addEventListener("click", mdOpenFolderVault);
  $("md-main").replaceChildren(el("div", { class: "md-welcome" },
    el("img", { src: "/static/dock/luna.svg", alt: "", class: "md-welcome-icon" }),
    el("h2", {}, "Luna"),
    el("p", {}, "A vault is a folder of notes. Make a new one, or open a folder you have (an Obsidian vault works as it is)."),
    el("div", { class: "md-welcome-actions" }, make, open)));
  $("md-side").replaceChildren();
  $("md-right").replaceChildren();
  $("md-tabs").replaceChildren();
}

async function mdCreateVault() {
  const where = await filePicker({ title: "Where the vault goes", folder: true, start: "/user" });
  if (!where) return;
  const name = await nameDialog({ title: "Name the vault", value: "Notes", button: "Create" });
  if (!name) return;
  const reply = await mdPost("vaults", { create: { in: where, name } });
  if (reply?.vault) return openLuna().then(() => mdLoadVault(reply.vault));
}

async function mdOpenFolderVault() {
  const where = await filePicker({ title: "Open a folder as a vault", folder: true, start: "/user" });
  if (!where) return;
  const reply = await mdPost("vaults", { add: where, use: true });
  if (reply?.vault) {
    await openLuna();
    mdLoadVault(reply.vault);
  }
}

async function mdPost(what, body) {
  const { status, body: reply } = await api(`/api/notes/${what}`, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  }).catch(() => ({ status: 0 }));
  if (status === 401) { showLock(); return null; }
  if (status !== 200) { toast(reply?.error || "That didn't work."); return null; }
  return reply;
}

function mdVaultMenu(x, y) {
  openMenu(x, y, [
    ...adler.vaults.map((v) => ({ label: `${v.path === adler.vault ? "✓ " : " "}${v.name}${v.default ? " (your first)" : ""}`, run: () => mdLoadVault(v.path) })),
    { label: "Create a vault…", run: mdCreateVault },
    { label: "Open a folder as a vault…", run: mdOpenFolderVault },
    ...(adler.vault && !adler.vaults.find((v) => v.path === adler.vault)?.default
      ? [{ label: "Take this vault off the list (its folder stays)", run: async () => {
        await mdPost("vaults", { remove: adler.vault });
        adler.vault = null;
        openLuna();
      } }] : []),
    { label: `Show the vault in ${computerName()}`, run: () => openFiles(adler.vault) },
  ]);
}
