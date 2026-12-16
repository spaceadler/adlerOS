// The right-hand side (backlinks, links, the outline), the switcher,
// daily notes and templates, the graph and Bases.
"use strict";

// ------------------------------------------------- the right-hand side

function mdRenderRight() {
  const right = $("md-right");
  const tab = mdTab();
  if (!tab || tab.kind !== "note" || !adler.index) return right.replaceChildren(el("p", { class: "md-right-empty" }, "Open a note for its links and outline."));
  const note = adler.notes.get(tab.path);
  const section = (title, items) => el("section", { class: "md-right-section" }, el("h3", {}, title, el("span", { class: "md-count" }, String(items.length))),
    ...(items.length ? items : [el("p", { class: "md-right-empty" }, "None.")]));
  const linkRow = (path, exists = true) => {
    const b = el("button", { type: "button", class: `md-right-row${exists ? "" : " unresolved"}`, title: path }, mdIsNote(path) ? mdNoteName(path) : path.split("/").pop());
    b.addEventListener("click", (e) => {
      if (exists) return mdOpen(path, { newTab: e.ctrlKey || e.metaKey });
      mdFollow({ external: false, target: { path, exists: false } }, e, tab);
    });
    return b;
  };
  const back = [...(adler.backlinks.get(tab.path) || [])].sort();
  const out = [...new Map((note?.links || []).filter((l) => !l.self && !l.embed).map((l) => [l.path, l])).values()];
  const outline = [];
  let code = false;
  (tab.text || "").split("\n").forEach((line, n) => {
    if (/^(```|~~~)/.test(line)) code = !code;
    const m = !code && line.match(/^(#{1,6})\s+(.+?)\s*#*$/);
    if (!m) return;
    const b = el("button", { type: "button", class: "md-right-row", style: `--depth:${m[1].length - 1}` }, m[2]);
    b.addEventListener("click", () => (tab.mode === "edit" ? mdCaretToLine($("md-main").querySelector(".md-source"), n) : mdScrollToHeading(m[2])));
    outline.push(b);
  });
  const tagRows = (note?.tags || []).map((t) => {
    const b = el("button", { type: "button", class: "md-right-row" }, `#${t}`);
    b.addEventListener("click", () => mdSearchFor(`tag:#${t}`));
    return b;
  });
  right.replaceChildren(section("Backlinks", back.map((p) => linkRow(p))), section("Outgoing links", out.map((l) => linkRow(l.path, l.exists))),
    section("Outline", outline), section("Tags", tagRows));
}

// ------------------------------------------------- switcher, daily notes

function mdSwitcher() {
  if (!adler.index) return;
  const input = el("input", { class: "field-input md-switch-input", type: "text", placeholder: "Find or create a note…", spellcheck: "false" });
  const list = el("div", { class: "md-switch-list", role: "listbox" });
  let rows = [];
  let at = 0;
  const fuzzy = (q, s) => { let k = 0; for (const ch of s) if (ch === q[k]) k++; return k === q.length; };
  const draw = () => {
    const q = input.value.trim().toLowerCase();
    const notes = [...adler.notes.keys()].filter((p) => !q || fuzzy(q, p.toLowerCase()))
      .sort((a, b) => (mdNoteName(a).toLowerCase().startsWith(q) ? 0 : 1) - (mdNoteName(b).toLowerCase().startsWith(q) ? 0 : 1) || a.length - b.length).slice(0, 50);
    rows = notes.map((p) => ({ path: p }));
    if (q && !notes.some((p) => mdNoteName(p).toLowerCase() === q) && adler.index.writable) rows.push({ create: input.value.trim() });
    at = Math.min(at, Math.max(0, rows.length - 1));
    list.replaceChildren(...rows.map((r, i) => {
      const b = el("button", { type: "button", class: `md-switch-row${i === at ? " on" : ""}` },
        r.create ? el("span", {}, `Create “${r.create}”`) : el("span", {}, mdNoteName(r.path)), el("span", { class: "md-hit-path" }, r.create ? "" : mdFolderOf(r.path)));
      b.addEventListener("click", () => pick(i));
      return b;
    }));
    list.children[at]?.scrollIntoView({ block: "nearest" });
  };
  const pick = async (i) => {
    const r = rows[i];
    if (!r) return;
    closeModal();
    if (r.create) {
      const dir = mdNewNoteDir(mdTab());
      const made = await mdCreate(`${dir ? `${dir}/` : ""}${r.create.replace(/[\\/:]/g, "-")}.md`, "");
      if (made) mdOpen(made, { mode: "edit" });
    } else mdOpen(r.path);
  };
  input.addEventListener("input", () => { at = 0; draw(); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); at = Math.min(rows.length - 1, at + 1); draw(); }
    if (e.key === "ArrowUp") { e.preventDefault(); at = Math.max(0, at - 1); draw(); }
    if (e.key === "Enter") { e.preventDefault(); pick(at); }
  });
  openModal(el("div", { class: "dialog material md-switch", role: "dialog", "aria-modal": "true", "aria-label": "Quick switcher" }, input, list));
  draw();
  input.focus();
}

// A date the way daily notes name them (moment.js's tokens, the usual ones).
function mdDate(format, d = new Date()) {
  const pad = (n, w = 2) => String(n).padStart(w, "0");
  const days = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  const months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  const tokens = { YYYY: d.getFullYear(), YY: pad(d.getFullYear() % 100), MMMM: months[d.getMonth()], MMM: months[d.getMonth()].slice(0, 3),
    MM: pad(d.getMonth() + 1), M: d.getMonth() + 1, DD: pad(d.getDate()), D: d.getDate(), dddd: days[d.getDay()], ddd: days[d.getDay()].slice(0, 3),
    HH: pad(d.getHours()), mm: pad(d.getMinutes()), ss: pad(d.getSeconds()) };
  return format.replace(/\[([^\]]*)\]|YYYY|YY|MMMM|MMM|MM|M|DD|D|dddd|ddd|HH|mm|ss/g, (t, lit) => (lit !== undefined ? lit : String(tokens[t])));
}

async function mdDailyNote() {
  if (!adler.index) return;
  const cfg = mdSetting("daily-notes");
  const folder = String(cfg.folder || "").replace(/^\/+|\/+$/g, "");
  const rel = `${folder ? `${folder}/` : ""}${mdDate(cfg.format || "YYYY-MM-DD")}.md`;
  if (adler.names.has(rel)) return mdOpen(rel);
  if (!adler.index.writable) return toast("This vault is read-only here.");
  let text = "";
  if (cfg.template) text = mdFill(await mdText(`${cfg.template.replace(/^\/+/, "").replace(/\.md$/i, "")}.md`), mdNoteName(rel));
  const made = await mdCreate(rel, text);
  if (!made) return;
  await mdOpen(made, { mode: "edit" });
  // Its link, on its folder's own page (Diary: diary.md), if there is one.
  await mdSaveAll();
  if ((await mdPost("list", { vault: adler.vault, path: made }))?.page) mdRefreshIndex();
}

// A template's {{title}}, {{date}} and {{time}} (with a format, too: {{date:YYYY}}).
function mdFill(text, title) {
  const cfg = mdSetting("templates");
  return String(text).replace(/\{\{\s*(title|date|time)(?::([^}]*))?\s*\}\}/g, (_, what, fmt) =>
    (what === "title" ? title : mdDate(fmt || (what === "date" ? cfg.dateFormat || "YYYY-MM-DD" : cfg.timeFormat || "HH:mm"))));
}

async function mdInsertTemplate(tab) {
  const folder = String(mdSetting("templates").folder || "").replace(/^\/+|\/+$/g, "");
  const list = [...adler.notes.keys()].filter((p) => mdFolderOf(p) === folder || p.startsWith(`${folder}/`));
  if (!list.length) return toast(`No templates in ${folder || "the vault's top"}.`);
  const r = $("md-main").getBoundingClientRect();
  openMenu(r.left + 80, r.top + 60, list.map((p) => ({ label: mdNoteName(p), run: async () => {
    const text = mdFill(await mdText(p), mdNoteName(tab.path));
    const src = mdFlowOf($("md-main").querySelector(".md-flow-box")) || $("md-main").querySelector(".md-source");
    if (src && tab.mode !== "read") {
      src.focus();
      if (src.mdFlow) src.setRangeText(text, src.selectionStart, src.selectionEnd, "end");
      else document.execCommand("insertText", false, text);
    } else {
      tab.text = `${tab.text}${tab.text.endsWith("\n") || !tab.text ? "" : "\n"}${text}`;
      mdDirty(tab, 300);
      mdRenderMain();
    }
  } })));
}

// ----------------------------------------------------------- the graph

function mdOpenGraph(local = null) {
  if (!adler.index) return;
  let i = adler.tabs.findIndex((t) => t.kind === "graph" && (t.local || null) === local);
  if (i < 0) {
    const tab = mdNewTab("graph", null);
    tab.local = local;
    adler.tabs.splice(adler.active + 1, 0, tab);
    i = adler.active + 1;
  }
  mdActivate(i);
}

function mdGraphView(tab) {
  const cfg = mdSetting("graph");
  const box = el("div", { class: "md-graph" });
  requestAnimationFrame(() => {
    tab.graph?.stop?.();
    tab.graph = mdGraph(box, mdGraphData(cfg, tab.local), {
      settings: cfg, current: adler.tabs.find((t) => t.kind === "note")?.path,
      open: (path, newTab) => (path.startsWith("#") ? mdSearchFor(`tag:${path}`) : mdOpen(path, { newTab })),
    });
  });
  return box;
}

// Nodes and lines, as graph.json says: tags and attachments if it shows
// them, notes linked to nothing (orphans) and links to nothing yet
// (unresolved) unless it hides them. local: one note and what's near it.
function mdGraphData(cfg, local) {
  const nodes = new Map();
  const links = [];
  const add = (id, kind) => { if (!nodes.has(id)) nodes.set(id, { id, kind, label: kind === "tag" ? id : kind === "note" ? mdNoteName(id) : id.split("/").pop(), degree: 0 }); };
  for (const [path, note] of adler.notes) {
    add(path, "note");
    nodes.get(path).tags = note.tags; // for colour groups' tag:
    for (const l of note.links) {
      if (l.self) continue;
      if (!l.exists) {
        if (cfg.hideUnresolved || !mdIsNote(l.path)) continue;
        add(l.path, "unresolved");
      } else if (!mdIsNote(l.path)) {
        if (!cfg.showAttachments) continue;
        add(l.path, "attachment");
      }
      links.push({ source: path, target: l.path });
    }
    if (cfg.showTags) for (const t of note.tags) { add(`#${t}`, "tag"); links.push({ source: path, target: `#${t}` }); }
  }
  if (cfg.showAttachments) for (const f of adler.index.files) if (!mdIsNote(f.path) && !/\.base$/i.test(f.path)) add(f.path, "attachment");
  for (const l of links) { nodes.get(l.source).degree++; nodes.get(l.target).degree++; }
  let keep = [...nodes.values()];
  if (local) {
    const near = new Set([local]);
    for (let d = 0; d < 2; d++) for (const l of links) { if (near.has(l.source)) near.add(l.target); else if (near.has(l.target)) near.add(l.source); }
    keep = keep.filter((n) => near.has(n.id));
  } else if (cfg.showOrphans === false) keep = keep.filter((n) => n.degree > 0);
  const query = String(cfg.search || "").toLowerCase();
  if (query) keep = keep.filter((n) => n.id.toLowerCase().includes(query));
  const ids = new Set(keep.map((n) => n.id));
  return { nodes: keep, links: links.filter((l) => ids.has(l.source) && ids.has(l.target)), groups: (cfg.colorGroups || []).map((g) => ({ query: g.query, color: g.color })) };
}

// ------------------------------------------------------------- Bases

function mdBaseView(tab) {
  const src = el("textarea", { class: "md-source md-base-source", spellcheck: "false", "aria-label": "The Base, as YAML" });
  src.value = tab.text;
  const box = el("div", { class: "md-base-wrap" });
  const draw = () => box.replaceChildren(mdBase(src.value, mdBaseCtx(tab)));
  const toggle = el("button", { type: "button", class: "chip-button" }, tab.mode === "edit" ? "Done" : "Edit its YAML");
  toggle.addEventListener("click", () => mdSetMode(tab, tab.mode === "edit" ? "read" : "edit"));
  src.addEventListener("input", () => { tab.text = src.value; mdDirty(tab); clearTimeout(tab.drawTimer); tab.drawTimer = setTimeout(draw, 300); });
  src.addEventListener("blur", () => mdSave(tab));
  draw();
  return el("div", { class: "md-note" }, el("div", { class: "md-note-head" }, ...mdCrumbs(tab), ...(tab.writable ? [toggle] : [])),
    el("div", { class: "md-scroll" }, el("div", { class: "md-page wide" }, ...(tab.mode === "edit" ? [src] : []), box)));
}

function mdBaseCtx(tab) {
  return {
    // As they are now: what's written in a table shows in it at once.
    get notes() { return [...adler.notes.values()].map((n) => ({ ...n, name: mdNoteName(n.path), folder: mdFolderOf(n.path) })); },
    get files() { return adler.index.files; },
    set: adler.index.writable ? mdPutProperty : null,
    thisFile: tab.path,
    open: (path, e) => mdOpen(path, { newTab: e?.ctrlKey || e?.metaKey }),
    image: (value, from) => {
      const r = mdResolve(from, String(value).replace(/^!?\[\[|\]\]$/g, "").replace(/^!\[[^\]]*\]\(|\)$/g, ""), /\[\[/.test(value));
      return r.exists && padKind(r.path) === "image" ? fileUrl(mdFull(r.path), true) : null;
    },
  };
}

// A property written from a Base: in the index at once (so every Base has
// it), then in the note itself, one after the other. False if it couldn't be.
function mdPutProperty(path, key, value) {
  const full = mdFull(path);
  const entry = adler.index.files.find((f) => f.path === path);
  const front = entry && mdSetProperty(`---\n${entry.front ? `${entry.front}\n` : ""}---\n`, key, value);
  if (!front) {
    toast(`Can't write in ${mdNoteName(path)}'s properties from here. Open the note instead.`);
    return Promise.resolve(false);
  }
  entry.front = mdFrontmatter(front).raw;
  mdIndex();
  adler.putting = (adler.putting || Promise.resolve()).then(() => mdWriteProperty(full, path, entry, key, value)).catch(() => false)
    .then(async (ok) => {
      if (!ok) await mdRefreshIndex();
      return ok;
    });
  return adler.putting;
}

async function mdWriteProperty(full, path, entry, key, value) {
  const tab = adler.tabs.find((t) => t.kind === "note" && mdFull(t.path) === full && t.text !== null);
  const show = () => { if (tab && tab === mdTab()) { tab.scroll = $("md-main").querySelector(".md-scroll")?.scrollTop || 0; mdRenderMain(); } };
  if (tab && (tab.dirty || tab.saving)) {
    // Being written in, in a tab: there, and saved with the rest of it.
    const text = mdSetProperty(tab.text, key, value);
    if (text === null) return false;
    tab.text = text;
    mdDirty(tab, 300);
    show();
    return true;
  }
  // Read, changed, and saved only if nobody saved it in between (else again).
  for (let tries = 0; tries < 3; tries++) {
    const { status, body } = await api(`/api/files/text?path=${encodeURIComponent(full)}`).catch(() => ({ status: 0 }));
    if (status === 401) { showLock(); return false; }
    const text = status === 200 && body.writable !== false ? mdSetProperty(body.text, key, value) : null;
    if (text === null) { toast(body?.error || `Can't write in ${mdNoteName(path)}.`); return false; }
    const reply = await filesPost("text", { path: full, text, mtime: body.mtime });
    if (reply?.conflict) continue;
    if (!reply) return false;
    entry.mtime = reply.mtime;
    if (tab && !tab.dirty) {
      Object.assign(tab, { text, mtime: reply.mtime });
      show();
    }
    clearTimeout(adler.reindex);
    adler.reindex = setTimeout(mdRefreshIndex, 1500);
    return true;
  }
  toast(`${mdNoteName(path)} keeps changing somewhere else. Try again in a moment.`);
  return false;
}
