// Sync's conflicts: files two devices changed at once. The list, and one with
// both versions beside each other, to keep one. The other goes to the Trash.
// Uses sy and its helpers (sync.js), gtButton, gtLong, el, tdLine, bytes, moMany,
// openFiles, openEntry, confirmDialog, filesPost, rootOk, state, adminDialog, toast.
"use strict";

const SY_AROUND = 3; // lines of what's the same, shown around a difference
const syFolderOf = (path) => path.split("/").slice(0, -1).join("/");

async function syConflicts(at) {
  const got = await syAsk("conflicts", at.again ? { again: "1" } : {});
  at.again = false;
  if (got.looking) setTimeout(() => { if (sy.at === at && isOpen("sync") && $("modal").hidden) syLoad(); }, 1500);
  const rows = got.items.map((c) => {
    const go = () => syGo({ view: "conflict", path: c.path });
    return tdLine({ title: c.name, sub: [c.label, c.when && gtLong(c.when), !c.now && "Only the one set aside is left"].filter(Boolean).join(" · "), side: bytes(c.aside?.size), run: go, menu: () => [{ label: "Compare", run: go }, { label: "Show in My Computer", run: () => openFiles(syFolderOf(c.path)) }] });
  });
  return [syHead("Conflicts", got.looking ? "Looking through your folders…" : got.items.length ? moMany(got.items.length, "file") : "", ...(got.looking ? [] : [gtButton("Look again", () => { at.again = true; syLoad(); })])),
    el("p", { class: "gt-note" }, "When two devices change a file at once, Syncthing keeps one and sets the other aside next to it. These are in the synced folders that My Computer shows."),
    ...(got.error ? [el("p", { class: "sy-wrong" }, got.error)] : []), rows.length ? el("div", { class: "td-part gt-rows" }, ...rows) : got.looking ? "" : el("p", { class: "td-none" }, "No conflicts."), ...(got.full ? [el("p", { class: "gt-note" }, "There are more. They show as you settle these.")] : [])];
}

async function syConflict(at) {
  const c = await syAsk("conflict", { path: at.path });
  const about = (title, x, note) => el("div", { class: "sy-side" }, el("h2", {}, title), el("p", { class: "gt-note" }, x ? [gtLong(x.at * 1000), bytes(x.size)].join(", ") : "It's gone"), el("p", { class: "gt-note" }, note));
  const from = c.by ? `From ${c.by} at the time.` : "";
  return [syHead(c.name, c.label, gtButton("Show in My Computer", () => openFiles(syFolderOf(c.path)))),
    ...(c.same ? [el("p", { class: "gt-note" }, "They have the same words in them, so either is fine.")] : []),
    el("div", { class: "sy-pair sy-heads" }, el("div", { class: "td-part" }, about("Has the name now", c.now, from), ...(c.now ? [gtButton("Keep this one", () => syKeep(c, "now"), "button-primary")] : [])), el("div", { class: "td-part" }, about("Set aside", c.aside, c.when ? `On ${gtLong(c.when)}.` : ""), gtButton("Keep this one", () => syKeep(c, "aside"), "button-primary"))),
    ...syBeside(c)];
}

function syBeside(c) {
  if (c.parts) return c.parts.map((p, i) => (p.same ? sySame(p.same, i === 0, i === c.parts.length - 1) : el("div", { class: "sy-pair sy-diff" }, syLines(p.now, "now", p.cut), syLines(p.aside, "aside", p.cut))));
  if (c.kind === "image" && c.now) return [el("div", { class: "sy-pair" }, ...[c.main, c.path].map((path) => el("div", { class: "td-part gt-shown" }, el("img", { src: `/api/files/raw?${new URLSearchParams({ path, inline: "1" })}`, alt: "" }))))];
  if (c.text != null) return [el("pre", { class: "td-part gt-plain", dir: "auto" }, c.text)];
  const open = (path) => gtButton("Open it", () => openEntry({ name: path.split("/").pop(), dir: false, kind: c.kind, size: 0 }, path));
  return [el("p", { class: "gt-note" }, "They aren't text, or they're long, so open them to compare."), el("div", { class: "sy-pair" }, el("div", {}, c.now ? open(c.main) : ""), el("div", {}, open(c.path)))];
}
const syLines = (lines, side, cut) => el("pre", { class: side, dir: "auto", tabindex: "0", "aria-label": side === "now" ? "In the one that has the name now" : "In the one set aside" }, lines.length ? lines.join("\n") : el("em", {}, "Nothing here"), cut ? el("em", {}, "\nOnly the first part is shown.") : "");
function sySame(lines, first, last) {
  const head = first ? 0 : SY_AROUND, tail = last ? 0 : SY_AROUND;
  if (lines.length <= head + tail + 2) return el("pre", { class: "sy-same", dir: "auto" }, lines.join("\n"));
  const pre = el("pre", { class: "sy-same", dir: "auto" }), more = gtButton(`${lines.length - head - tail} lines that are the same`, () => { pre.textContent = lines.join("\n"); }, "gt-word");
  pre.append(lines.slice(0, head).join("\n"), head ? "\n" : "", more, tail ? "\n" : "", tail ? lines.slice(-tail).join("\n") : "");
  return pre;
}

async function syKeep(c, which) {
  const gone = which === "now" ? "The one set aside" : "The one that has the name now", alone = !c.now;
  if (!await confirmDialog({ title: which === "now" ? "Keep the one that has the name?" : "Keep the one set aside?", body: `${alone ? "It gets the file's own name back." : `${gone} goes to the Trash${which === "aside" ? ", and this one gets the file's name" : ""}.`} Your other devices then do the same, without a Trash.`, button: "Keep it" })) return;
  const done = c.root ? await syKeepInRoot(c, which) : await syPost("keep", { path: c.path, which, seen: { now: c.now?.stamp ?? null, aside: c.aside.stamp } });
  if (!done) return syLoad();
  toast(alone ? "It has its name back." : "Settled. The other one is in the Trash.");
  syBack();
}
// Root is changed by the helper, a step at a time, in admin mode. The Trash comes
// first, so whatever stops it, both are still there.
async function syKeepInRoot(c, which) {
  if (!state.admin) { toast("Changing Root needs admin mode.", { label: "Turn it on", run: adminDialog }); return false; }
  if (!await rootOk([c.path])) return false;
  const now = await syAsk("conflict", { path: c.path }).catch(() => null);
  if (!now || now.now?.stamp !== c.now?.stamp || now.aside.stamp !== c.aside.stamp) { toast("One of them changed since you opened this. Look at them again."); return false; }
  if (which === "now") return filesPost("delete", { paths: [c.path] });
  return (!c.now || await filesPost("delete", { paths: [c.main] })) && filesPost("rename", { path: c.path, name: c.name });
}
