// A note in a tab (to read, edit or both), what it embeds, PDFs among
// them, and focus mode.
"use strict";

// ------------------------------------------------------------ a note view

function mdRenderMain() {
  const main = $("md-main");
  const tab = mdTab();
  if (!adler.index) return;
  adler.shown = tab;
  if (!tab) {
    const make = el("button", { type: "button", class: "button-primary" }, "New note");
    const find = el("button", { type: "button", class: "button-secondary" }, keyHint("Find a note", "luna.find"));
    make.addEventListener("click", () => mdNewNote());
    find.addEventListener("click", () => mdSwitcher());
    return main.replaceChildren(el("div", { class: "md-empty" }, el("p", {}, `${adler.notes.size} notes in ${adler.index.name}.`), el("div", { class: "md-welcome-actions" }, make, find)));
  }
  if (tab.kind === "graph") return main.replaceChildren(mdGraphView(tab));
  if (tab.kind === "folder") return main.replaceChildren(mdFolderView(tab));
  if (tab.kind === "file") return main.replaceChildren(mdFileView(tab));
  if (tab.text === null) return main.replaceChildren(el("p", { class: "md-loading" }, "Opening…"));
  if (tab.kind === "base") return main.replaceChildren(mdBaseView(tab));
  main.replaceChildren(mdNoteView(tab));
}

function mdNoteView(tab) {
  const title = el("input", { class: "md-title", type: "text", value: mdNoteName(tab.path), spellcheck: "false", "aria-label": "The note's name", ...(tab.writable ? {} : { readonly: "" }) });
  title.addEventListener("keydown", (e) => { if (e.key === "Enter" && tab.mode !== "live") { e.preventDefault(); title.blur(); } if (e.key === "Escape") { title.value = mdNoteName(tab.path); title.blur(); } });
  title.addEventListener("change", async () => {
    const name = title.value.trim().replace(/[\\/:]/g, "-");
    if (!name || name === mdNoteName(tab.path)) { title.value = mdNoteName(tab.path); tab.toText = false; return; }
    const folder = mdFolderOf(tab.path);
    const was = tab.path;
    await mdRename(was, `${folder ? `${folder}/` : ""}${name}.md`);
    if (tab.path === was) tab.toText = false; // not renamed: nothing's drawn again
  });
  const modes = el("div", { class: "md-modes", role: "group", "aria-label": "View" }, ...[["live", "Live"], ["edit", "Source"], ["split", "Both"], ["read", "Read"]].map(([m, label]) => {
    const b = el("button", { type: "button", class: `md-mode${tab.mode === m ? " on" : ""}`, "aria-pressed": String(tab.mode === m) }, label);
    b.addEventListener("click", () => mdSetMode(tab, m));
    return b;
  }));
  const more = el("button", { type: "button", class: "md-icon-button", title: "More", "aria-label": "More" }, svg(["M12 12h.01", "M19 12h.01", "M5 12h.01"]));
  more.addEventListener("click", () => { const r = more.getBoundingClientRect(); openMenu(r.left, r.bottom + 4, mdNoteMenu(tab)); });
  const head = el("div", { class: "md-note-head" }, ...mdCrumbs(tab), el("span", { class: "md-note-state" }, !tab.writable ? "Read-only" : tab.saving ? "Saving…" : tab.dirty ? "Not saved yet" : ""),
    ...(tab.writable ? [mdInsertButton(tab)] : []), modes, more);

  const read = el("div", { class: "md-read md-view", tabindex: "0" });
  if (tab.mode === "live") return mdLiveNote(tab, title, head, read);
  const source = el("textarea", { class: "md-source", spellcheck: "true", "aria-label": "The note", ...(tab.writable ? {} : { readonly: "" }) });
  source.value = tab.text;
  tab.crlf ??= mdLiveCRLF(tab.text.split("\n")); // a text box has only \n: Windows' line ends go back on as it saves
  const body = el("div", { class: `md-note-body mode-${tab.mode}` }, source, read);
  const scroll = el("div", { class: "md-scroll" }, el("div", { class: "md-page" }, title, body));
  const draw = () => { read.replaceChildren(mdRender(source.value, mdCtx(tab))); };
  if (tab.mode !== "edit") draw();
  source.addEventListener("input", () => {
    tab.text = tab.crlf ? source.value.replace(/\n/g, "\r\n") : source.value;
    mdDirty(tab);
    if (tab.mode !== "edit") { clearTimeout(tab.drawTimer); tab.drawTimer = setTimeout(draw, 150); }
  });
  mdWireEditor(source, tab);
  source.addEventListener("blur", () => mdSave(tab));
  // Reading: a double click edits there.
  read.addEventListener("dblclick", (e) => {
    if (!tab.writable || e.target.closest("a, input, summary")) return;
    const line = e.target.closest("[data-from]")?.dataset.from;
    mdSetMode(tab, tab.mode === "read" ? tab.editMode || "live" : tab.mode, line === undefined ? null : Number(line));
  });
  requestAnimationFrame(() => {
    scroll.scrollTop = tab.scroll || 0;
    const atEnd = mdOpensAtEnd(tab) && tab.mode !== "read";
    if (tab.gotoLine !== undefined && tab.gotoLine !== null) {
      mdCaretToLine(source, tab.gotoLine);
      tab.gotoLine = null;
    } else if (atEnd) {
      source.focus({ preventScroll: true });
      source.setSelectionRange(source.value.length, source.value.length);
    } else if (tab.mode === "edit" && tab.writable) source.focus({ preventScroll: true });
    else if (document.activeElement === document.body) read.focus({ preventScroll: true }); // so its keys (Ctrl+E) still reach Luna
    mdFit(source);
    if (atEnd) scroll.scrollTop = scroll.scrollHeight;
  });
  source.addEventListener("input", () => mdFit(source));
  const note = el("div", { class: "md-note" }, head, scroll);
  mdNoteDrops(note, tab);
  mdInsertHooks(note, tab);
  return note;
}

// A folder's own note (Writings in Writing/) opens with the caret after its
// last character, to add to it straight away. Once, as it opens: not on
// every redraw, not when it's opened at a line, nor back where you were,
// nor from a link (mdFollow: that's to read it, from the top).
function mdOpensAtEnd(tab) {
  if (tab.placed) return false;
  tab.placed = true;
  const folder = mdFolderOf(tab.path);
  return tab.writable && !tab.scroll && (tab.gotoLine === undefined || tab.gotoLine === null)
    && !!folder && mdFolderNote(folder) === tab.path;
}

// Live: the note as it reads, written in line by line (flow.js). It opens
// with the caret in its name, so no line of it shows its marks; ↓ or Enter
// there goes to the first line, and ↑ there comes back.
function mdLiveNote(tab, title, head, read) {
  const scroll = el("div", { class: "md-scroll" }, el("div", { class: "md-page" }, title, el("div", { class: "md-note-body mode-live" }, read)));
  const toTitle = () => {
    title.focus({ preventScroll: true });
    title.setSelectionRange(title.value.length, title.value.length);
  };
  const live = mdFlow(read, {
    text: () => tab.text,
    set: (text) => { tab.text = text; mdDirty(tab); },
    ctx: () => mdCtx(tab),
    writable: () => tab.writable,
    wire: (area) => mdWireEditor(area, tab),
    left: () => mdSave(tab),
    above: () => {
      if (adler.complete) return false; // ↑ is the [[ list's
      toTitle();
      title.scrollIntoView({ block: "nearest" });
      return true;
    },
  });
  title.addEventListener("keydown", (e) => {
    if (e.isComposing || (e.key !== "ArrowDown" && e.key !== "Enter") || e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return;
    e.preventDefault();
    if (title.value === mdNoteName(tab.path)) return live.atStart();
    tab.toText = true; // a new name draws the note again, and then it's to the text
    title.blur();
  });
  requestAnimationFrame(() => {
    scroll.scrollTop = tab.scroll || 0;
    const atEnd = mdOpensAtEnd(tab);
    if (tab.gotoLine !== undefined && tab.gotoLine !== null) {
      live.gotoLine(tab.gotoLine);
      tab.gotoLine = null;
    } else if (atEnd) {
      live.atEnd({ quiet: true });
      scroll.scrollTop = scroll.scrollHeight;
    } else if (tab.toText) live.atStart();
    else {
      if (tab.writable && !mdFrontmatter(tab.text).body.trim()) live.atEnd({ focus: false }); // where Insert puts things
      if (document.activeElement === document.body || live.root.contains(document.activeElement)) {
        toTitle(); // Luna's keys (Ctrl+E) reach it there too
      }
    }
    tab.toText = false;
  });
  const note = el("div", { class: "md-note" }, head, scroll);
  mdNoteDrops(note, tab);
  mdInsertHooks(note, tab);
  return note;
}

// What an editor of a note does besides hold its text: [[ to link, list
// keys, pictures pasted in.
function mdWireEditor(area, tab) {
  area.addEventListener("input", () => mdComplete(area, tab));
  area.addEventListener("keydown", (e) => mdSourceKeys(e, area, tab));
  area.addEventListener("paste", (e) => mdPasteFiles(e, e.clipboardData?.files, area, tab));
  area.addEventListener("drop", (e) => {
    // Where it's dropped: the caret goes there first, and the link with it.
    if (!e.dataTransfer?.files?.length) return;
    if (area.mdFlow) area.placeAt(e.clientX, e.clientY);
    else {
      const at = document.caretPositionFromPoint?.(e.clientX, e.clientY)?.offset ?? document.caretRangeFromPoint?.(e.clientX, e.clientY)?.startOffset;
      if (Number.isInteger(at)) area.setSelectionRange(at, at);
    }
    e.stopPropagation(); // the note's own drop (at its end) isn't for this one
    (area.mdFlow ? area.root : area).closest(".md-note")?.classList.remove("md-dropping");
    mdPasteFiles(e, e.dataTransfer.files, area, tab, { dropped: true });
  });
}

// Files dropped on a note anywhere (reading it, or its page around the
// editor): into the attachment folder, and linked at the end of the note.
function mdNoteDrops(node, tab) {
  node.addEventListener("dragover", (e) => {
    if (!tab.writable || !e.dataTransfer?.types.includes("Files")) return;
    e.preventDefault();
    node.classList.add("md-dropping");
  });
  node.addEventListener("dragleave", (e) => { if (!node.contains(e.relatedTarget)) node.classList.remove("md-dropping"); });
  node.addEventListener("drop", (e) => {
    node.classList.remove("md-dropping");
    if (!tab.writable || !e.dataTransfer?.files?.length) return;
    mdPasteFiles(e, e.dataTransfer.files, null, tab, { dropped: true });
  });
}

// The editor grows with its text: the page scrolls, not the box.
function mdFit(area) {
  area.style.height = "auto";
  area.style.height = `${area.scrollHeight + 2}px`;
}

function mdCaretToLine(area, line) {
  const lines = area.value.split("\n");
  const at = lines.slice(0, Math.max(0, line)).join("\n").length + (line > 0 ? 1 : 0);
  area.focus({ preventScroll: true });
  area.setSelectionRange(at, at);
  const top = area.offsetTop + (line / Math.max(1, lines.length)) * area.scrollHeight;
  area.closest(".md-scroll")?.scrollTo({ top: Math.max(0, top - 120) });
}

function mdSetMode(tab, mode, line = null) {
  tab.mode = mode;
  if (mode !== "read") tab.editMode = mode; // Ctrl+E comes back to it
  if (tab.kind === "note") winSave(MD_MODE_KEY, mode); // the next note opens the way you last chose
  if (line !== null) tab.gotoLine = line;
  mdRenderMain();
}

// Focus mode: only the note, for reading on a small screen. The tabs, the
// path and the view buttons, the ribbon and the side panels go; a button in
// the corner (or Escape) brings them back. Kept on this device.
const MD_FOCUS_KEY = "adleros.lunaFocus";
function mdFocus(on) {
  $("luna").classList.toggle("md-focus", on);
  viewIn($("luna").querySelector(".md-center"), { dy: 0, ms: 320 });
  winSave(MD_FOCUS_KEY, on);
  let out = $("md-focus-out");
  if (!out) {
    out = el("button", { type: "button", class: "md-focus-out", id: "md-focus-out", "aria-label": "Leave focus mode", title: "Leave focus mode (Escape)" },
      svg(["M8 3H5a2 2 0 0 0-2 2v3", "M21 8V5a2 2 0 0 0-2-2h-3", "M3 16v3a2 2 0 0 0 2 2h3", "M16 21h3a2 2 0 0 0 2-2v-3"]));
    out.addEventListener("click", () => mdFocus(false));
    $("luna").querySelector(".md-center").append(out);
  }
}

function mdNoteMenu(tab) {
  const items = [{ label: $("luna").classList.contains("md-focus") ? "Leave focus mode" : "Focus mode", run: () => mdFocus(!$("luna").classList.contains("md-focus")) }];
  if (tab.writable) {
    items.push({ label: "Rename…", run: () => mdRenameDialog(tab.path) }, { label: "Move to…", run: () => mdMoveDialog(tab.path) });
    const tpl = mdSetting("templates").folder;
    if (tpl) items.push({ label: "Insert a template…", run: () => mdInsertTemplate(tab) });
  }
  items.push({ label: "Links to other apps…", run: () => lkDialog(lkNote(mdFull(tab.path))) }, { label: "This note's graph", run: () => mdOpenGraph(tab.path) },
    { label: "Copy a link to it", run: () => copyText(mdLinkTo(tab.path, tab.path, mdNoteName(tab.path))) },
    { label: "Open in Notepad", run: () => openNotepad(mdFull(tab.path), { markdown: false }) },
    { label: `Show in ${computerName()}`, run: () => openFiles(mdFull(mdFolderOf(tab.path)).replace(/\/$/, "")) });
  if (tab.writable) items.push({ label: "Delete", run: () => mdDelete(tab.path), destructive: true });
  return items;
}

// What the renderer needs of the vault: where links go, what embeds show.
function mdCtx(tab) {
  return {
    strictLineBreaks: mdSetting("app").strictLineBreaks === true,
    properties: mdSetting("app").propertiesInDocument !== "hidden",
    resolve: (href, wiki) => mdResolve(tab.path, href, wiki),
    open: (link, e) => mdFollow(link, e, tab),
    tag: (t) => mdSearchFor(`tag:#${t}`),
    toggleTask: tab.writable ? (line, done) => {
      const lines = tab.text.split("\n");
      lines[line] = lines[line].replace(/\[(.)\]/, done ? "[x]" : "[ ]");
      tab.text = lines.join("\n");
      mdDirty(tab, 300);
      const src = $("md-main").querySelector(".md-source");
      if (src) src.value = tab.text;
    } : null,
    embed: (target, opts) => mdVaultEmbed(tab, target, opts),
    // An <img>/<video>/<audio> src in the note's HTML: a file of the vault's.
    media: (src) => {
      const r = mdResolve(tab.path, src, false);
      return r.exists && !r.self ? fileUrl(mdFull(r.path), true) : null;
    },
    base: (yaml) => mdBase(yaml, mdBaseCtx(tab)),
  };
}

async function mdFollow(link, e, tab) {
  if (/^adleros:/i.test(link.href)) return openAdlerosLink(link.href); // something of adlerOS's own (getting-started.js)
  if (link.external) {
    if (!(await openInFirefox(link.href, "the link"))) window.open(link.href, "_blank", "noopener,noreferrer");
    return;
  }
  const t = link.target;
  if (!t) return;
  if (t.self) return mdScrollToHeading(t.heading);
  const newTab = e?.ctrlKey || e?.metaKey;
  if (!t.exists) {
    // A link to nothing yet: Obsidian makes the note.
    if (!mdIsNote(t.path)) return toast(`${t.path} isn't in the vault.`);
    if (!tab.writable) return toast("This vault is read-only here.");
    const made = await mdCreate(t.path, "");
    if (made) mdOpen(made, { newTab, mode: "edit" });
    return;
  }
  await mdOpen(t.path, { newTab, top: true });
  if (t.heading) setTimeout(() => mdScrollToHeading(t.heading), 200);
}

// Open and Download, for a file shown in a note.
function mdEmbedTools(path) {
  const open = el("button", { type: "button", class: "md-embed-bar-button" }, "Open");
  open.addEventListener("click", () => mdOpen(path));
  const save = el("a", { class: "md-embed-bar-button", href: fileUrl(mdFull(path), false), download: path.split("/").pop() }, "Download");
  if (!mdTab()?.writable) return [open, save];
  // Remove: out of this note, or the file too (to the Trash).
  const remove = el("button", { type: "button", class: "md-embed-bar-button md-embed-remove" }, "Remove");
  remove.addEventListener("click", async (e) => {
    const node = e.currentTarget;
    const name = path.split("/").pop();
    const how = await choiceDialog({
      title: `Remove ${name}?`,
      body: "Take it out of this note (the file stays), or delete the file as well (it goes to the Trash, where you can restore it).",
      choices: [{ label: "Cancel", value: null }, { label: "Delete the file", value: "delete", kind: "destructive" },
        { label: "Remove from this note", value: "remove", kind: "primary" }],
    });
    if (!how || !mdUnembed(node)) return;
    if (how === "delete" && await filesPost("delete", { paths: [mdFull(path)] })) {
      toast(`${name} moved to the Trash.`);
      mdRefreshIndex();
    }
  });
  return [remove, open, save];
}

// The lines of the note an embed is on: the outermost element that says
// (in Live, each line is drawn on its own, so the embed's own numbers count
// from that line, and the widget round it has the note's).
function mdEmbedBlock(node) {
  let found = null;
  for (let n = node; n && !n.classList?.contains("md-flow") && !n.classList?.contains("md-read"); n = n.parentElement) {
    if (n.dataset?.from !== undefined) found = n;
  }
  return found;
}

// The embed this node is part of, out of the note's text (and its line,
// if that's all the line was). As mdSwapEmbed finds it.
function mdUnembed(node) {
  const tab = mdTab();
  const raw = node?.closest("[data-md]")?.dataset.md;
  if (!tab?.writable || !raw || tab.text === null) return false;
  const block = mdEmbedBlock(node);
  const lines = tab.text.split("\n");
  const from = block ? Number(block.dataset.from) : 0;
  const to = block ? Math.max(from + 1, Number(block.dataset.to) || from + 1) : lines.length;
  for (let i = from; i < Math.min(to, lines.length); i++) {
    const at = lines[i].indexOf(raw);
    if (at < 0) continue;
    const bang = raw.startsWith("!") || lines[i][at - 1] !== "!" ? 0 : 1; // its ! too
    const rest = lines[i].slice(0, at - bang) + lines[i].slice(at + raw.length);
    if (rest.trim()) lines[i] = rest;
    else {
      lines.splice(i, 1);
      if (i > 0 && !lines[i - 1].trim() && i < lines.length && !lines[i].trim()) lines.splice(i, 1); // one blank line, not two
    }
    tab.text = lines.join("\n");
    mdDirty(tab, 300);
    mdRenderMain();
    return true;
  }
  toast("Can't find it in the note to take it out.");
  return false;
}

// PDFs drawn by pdf.js (vendor/: Mozilla's, Apache 2.0; its decoders for
// scanned pages are WebAssembly, which only its worker may run) where the browser
// shows only a PDF's first page in a note (a phone's): every page, one under
// another, scrolled in its box. Loaded when the box comes near; pages drawn
// as they come near, and let go of far away (a phone hasn't room for a
// hundred pictures this size).
let mdPdfLib = null;
const mdPdfOpen = new Set(); // what's loaded: let go of once out of the note
// One worker for them all, and one page drawn at a time (a phone's not fast).
let mdPdfTurn = Promise.resolve();
function mdPdfJs() {
  mdPdfLib ||= import("/static/vendor/pdfjs.js").then((lib) => {
    lib.GlobalWorkerOptions.workerSrc = "/static/vendor/pdfjs-worker.js";
    return { lib, worker: new lib.PDFWorker({ name: "luna-pdf" }) };
  }).catch((err) => { mdPdfLib = null; throw err; });
  return mdPdfLib;
}
const mdPdfDrawn = () => /iP(hone|ad|od)/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1)
  || navigator.pdfViewerEnabled === false;

function mdPdfPages(url, title) {
  // Ones out of the note a while (not the others being drawn with this one,
  // not on the page yet).
  for (const gone of mdPdfOpen) if (!gone.box.isConnected && performance.now() - gone.made > 1000) gone.close();
  const box = el("div", { class: "md-pdf-pages", role: "document", "aria-label": title, "data-state": "waiting" }, el("p", { class: "md-pdf-note" }, "Loading the PDF…"));
  let task = null, doc = null, pages = null, width = 0;
  const near = new Set(); // its pages near where you're looking
  const draw = (holder) => {
    if (!doc || holder.dataset.drawn) return;
    holder.dataset.drawn = "1";
    mdPdfTurn = mdPdfTurn.then(() => drawNow(holder));
  };
  const drawNow = async (holder) => {
    if (!doc || !holder.dataset.drawn || holder.querySelector("canvas")) return; // let go of meanwhile
    try {
      const page = await doc.getPage(Number(holder.dataset.page));
      if (!holder.dataset.drawn) return;
      const one = page.getViewport({ scale: 1 });
      holder.style.aspectRatio = `${one.width} / ${one.height}`;
      const scale = (holder.clientWidth / one.width) * Math.min(devicePixelRatio || 1, 2);
      const viewport = page.getViewport({ scale });
      const canvas = el("canvas", { width: String(Math.floor(viewport.width)), height: String(Math.floor(viewport.height)) });
      holder.task = page.render({ canvasContext: canvas.getContext("2d"), viewport });
      await holder.task.promise;
      if (holder.dataset.drawn) holder.replaceChildren(canvas);
    } catch (err) {
      if (doc && err?.name !== "RenderingCancelledException") console.warn("Luna: a PDF's page not drawn", err); // (else: let go of)
    }
  };
  const drop = (holder) => {
    holder.task?.cancel();
    holder.task = null;
    delete holder.dataset.drawn;
    holder.replaceChildren();
  };
  const load = async () => {
    try {
      box.dataset.state = "loading";
      const { lib, worker } = await mdPdfJs();
      // A font a PDF names but doesn't carry: pdf.js's own (the 14 every PDF
      // reader has), not whatever the phone has by that name.
      task = lib.getDocument({ url, worker, wasmUrl: "/static/vendor/", standardFontDataUrl: "/static/vendor/", useSystemFonts: false });
      doc = await task.promise;
      const one = (await doc.getPage(1)).getViewport({ scale: 1 });
      box.replaceChildren(...Array.from({ length: doc.numPages }, (_, n) => {
        const holder = el("div", { class: "md-pdf-page", "data-page": String(n + 1) });
        holder.style.aspectRatio = `${one.width} / ${one.height}`; // till it's drawn: as its first page
        return holder;
      }));
      width = box.clientWidth;
      box.dataset.state = "shown";
      pages = new IntersectionObserver((entries) => {
        for (const e of entries) {
          if (e.isIntersecting) { near.add(e.target); draw(e.target); } else { near.delete(e.target); drop(e.target); }
        }
      }, { root: box, rootMargin: "50% 0px" });
      box.querySelectorAll(".md-pdf-page").forEach((p) => pages.observe(p));
    } catch (err) {
      if (!task) return; // let go of meanwhile
      console.warn("Luna: a PDF not shown", err);
      box.dataset.state = "failed";
      box.replaceChildren(el("p", { class: "md-pdf-note" }, "This PDF can't be shown here: Open it, or Download it."));
    }
  };
  // Near the screen: loaded (and drawn again); far, its pages let go of;
  // out of the note (closed, drawn anew), it's let go of altogether.
  const viewer = { box, made: performance.now(), close: () => {
    mdPdfOpen.delete(viewer);
    seen.disconnect();
    sized.disconnect();
    pages?.disconnect();
    task?.destroy();
    task = doc = null;
  } };
  mdPdfOpen.add(viewer);
  const seen = new IntersectionObserver((entries) => {
    const e = entries.at(-1); // as it is now
    if (!box.isConnected) return task && viewer.close();
    if (!e?.isIntersecting) return box.querySelectorAll(".md-pdf-page[data-drawn]").forEach(drop);
    if (!task) load();
    else near.forEach(draw); // (none till it's loaded)
  }, { rootMargin: "100% 0px" });
  seen.observe(box);
  // Wider or narrower: drawn again, sharp at its new size.
  const sized = new ResizeObserver(() => {
    if (!doc || Math.abs(box.clientWidth - width) < 24) return;
    width = box.clientWidth;
    box.querySelectorAll(".md-pdf-page[data-drawn]").forEach(drop);
    near.forEach(draw);
  });
  sized.observe(box);
  return box;
}

function mdScrollToHeading(heading) {
  if (!heading) return;
  const id = `h-${mdSlug(heading.replace(/^\^/, ""))}`;
  const node = $("md-main").querySelector(`[id="${CSS.escape(id)}"]`);
  node?.scrollIntoView({ block: "start", behavior: "smooth" });
}

// ![[…]] and ![](…): a picture, another note (or its section), a PDF, a
// video or a song, a Base. Each with Open (alone, in Luna) and Download
// (a copy where your browser saves things).
function mdVaultEmbed(tab, target, opts) {
  const r = mdResolve(tab.path, target, opts.wiki);
  if (!r.exists && opts.link) return null; // a link to what isn't there: a link still
  if (!r.exists) return el("span", { class: "md-embed-missing" }, `${target} isn't in the vault`);
  const url = fileUrl(mdFull(r.path), true);
  const kind = padKind(r.path);
  const name = r.path.split("/").pop();
  const tools = () => mdEmbedTools(r.path);
  if (kind === "image" || kind === "video") {
    const media = kind === "image" ? el("img", { class: "md-embed-image", src: url, alt: opts.alt || "", loading: "lazy", ...(opts.width ? { width: opts.width } : {}) })
      : el("video", { class: "md-embed-media", src: url, controls: "", preload: "metadata" });
    return el("div", { class: `md-embed-shown md-embed-shown-${kind}` }, media, el("div", { class: "md-embed-tools" }, ...tools()));
  }
  if (kind === "audio") return el("div", { class: "md-embed-shown md-embed-shown-audio" }, el("audio", { class: "md-embed-media", src: url, controls: "", preload: "metadata" }), ...tools());
  if (kind === "pdf") {
    // A PDF in the note: to read where you write (its foot drags taller or
    // shorter); its bar opens it alone, saves it, or makes it a link again
    // (shown because it's a link alone on its line: a link it stays).
    const unlink = el("button", { type: "button", class: "md-embed-bar-button" }, "Make it a link");
    unlink.addEventListener("click", () => mdSwapEmbed(box, false));
    const box = el("div", { class: "md-embed-pdf-box" },
      el("div", { class: "md-embed-bar" }, el("span", { class: "md-embed-bar-name" }, opts.alt || name), ...tools(), ...(tab.writable && !opts.link ? [unlink] : [])),
      mdPdfDrawn() ? mdPdfPages(url, r.path) : el("iframe", { class: "md-embed-pdf", src: url, title: r.path, loading: "lazy" }));
    return box;
  }
  if (/\.base$/i.test(r.path)) {
    const body = el("div", {}, "…");
    mdText(r.path).then((text) => body.replaceChildren(mdBase(text, mdBaseCtx(tab))));
    return el("div", { class: "md-embed-base" }, el("div", { class: "md-embed-bar" }, el("span", { class: "md-embed-bar-name" }, mdNoteName(r.path)), ...tools()), body);
  }
  if (!mdIsNote(r.path) || (opts.depth || 0) > 2) return null;
  const box = el("div", { class: "md-embed-note" }, el("div", { class: "md-embed-title" }, el("span", { class: "md-embed-bar-name" }, mdNoteName(r.path)), ...mdEmbedTools(r.path)));
  box.addEventListener("dblclick", () => mdOpen(r.path));
  mdText(r.path).then((text) => {
    let part = text;
    if (r.heading && !r.heading.startsWith("^")) {
      // Just that heading's section.
      const lines = text.split("\n");
      const start = lines.findIndex((l) => /^#{1,6}\s/.test(l) && mdSlug(l.replace(/^#+\s*/, "")) === mdSlug(r.heading));
      if (start >= 0) {
        const level = lines[start].match(/^#+/)[0].length;
        const end = lines.findIndex((l, k) => k > start && new RegExp(`^#{1,${level}}\\s`).test(l));
        part = lines.slice(start, end < 0 ? undefined : end).join("\n");
      }
    }
    const ctx = { ...mdCtx({ ...tab, path: r.path, writable: false }), properties: false };
    box.append(el("div", { class: "md-embed-body md-view" }, mdRender(part, ctx)));
  });
  return box;
}

async function mdText(rel) {
  const f = adler.index.files.find((x) => x.path === rel);
  const key = `${rel}:${f?.mtime}`;
  if (adler.texts.has(key)) return adler.texts.get(key);
  const open = adler.tabs.find((t) => t.path === rel && t.text !== null);
  if (open) return open.text;
  const { status, body } = await api(`/api/files/text?path=${encodeURIComponent(mdFull(rel))}`).catch(() => ({ status: 0 }));
  const text = status === 200 ? body.text : "";
  adler.texts.set(key, text);
  return text;
}
