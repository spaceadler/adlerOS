// What your notes keep track of, in numbers: for Your Year and Luna's "In
// numbers". Three things in a note count:
//   a Base: its notes and their properties (grade, stars, status, a date),
//   a value in the text, as Dataview writes it: "hours:: 3", [mood:: good],
//   a ticked item, on the day in it: "- [x] Sent it (closed 2026-12-30)".
// A Base can have the ticked and open ones as columns: file.done, file.open.
// Which numbers are added up and which averaged is told by their name.
// Uses $, el, api, yamlParse, baseRows, baseLabel, baseValue (luna/bases.js),
// mdNotesOf (luna/vaults.js), openModal, closeModal, openLuna, fileUrl.
"use strict";

const NN_MEAN = /grade|mark|stars|rating|score|rate|effort|level|priority|difficulty|mood|percent|average|energy|quality|sleep/i;
const NN_DATE = /^\d{4}-\d{2}-\d{2}/, NN_WHEN = ["date", "day", "finished", "done", "completed", "published", "start", "started", "created"];
const NN_FEW = 8; // different answers a property has at most, to be counted by

const nnName = (path) => path.split("/").pop().replace(/\.\w+$/, "");
const nnNumber = (n) => Number(n.toFixed(n % 1 ? 1 : 0)).toLocaleString();

// Every vault with its notes and what each Base in it says. year: only what
// has a day in that year, where a Base's notes have days.
async function nnLook(year = 0) {
  if (!await mtOn("note-numbers")) throw new Error("This is off. Turn on Notes in numbers in Overview, Metrics, to see it.");
  const ask = async (path) => { const { status, body } = await api(path); if (status !== 200) throw new Error(body?.error || "Can't reach your notes right now."); return body; };
  const { vaults } = await ask("/api/notes/vaults");
  return Promise.all(vaults.map(async (v) => {
    const index = await ask(`/api/notes/index?vault=${encodeURIComponent(v.path)}`), notes = [...mdNotesOf(index.files).values()];
    const files = index.files.filter((f) => /\.base$/i.test(f.path)).slice(0, 40);
    const bases = await Promise.all(files.map(async (f) => {
      const { status, body } = await api(`/api/files/text?path=${encodeURIComponent(`${v.path}/${f.path}`)}`).catch(() => ({ status: 0 }));
      return status === 200 ? nnBase(body.text, { path: f.path, notes, files: index.files, year }) : null;
    }));
    const tags = new Map();
    for (const n of notes) for (const t of n.tags) tags.set(t, (tags.get(t) || 0) + 1);
    const sum = (what) => notes.reduce((all, n) => all + (what(n) || 0), 0);
    return { vault: v.path, name: v.name, notes: notes.length, words: sum((n) => n.words), done: sum((n) => n.ticks?.[0]), open: sum((n) => n.ticks?.[1]), tags: [...tags].sort((a, b) => b[1] - a[1]).slice(0, 8),
      changed: year ? notes.filter((n) => new Date(n.mtime * 1000).getFullYear() === year).length : 0, bases: bases.filter(Boolean).map((b) => ({ ...b, vault: v.path })).sort((a, b) => b.count - a.count) };
  }));
}

// One Base: { name, path, count, dated, facts: [{ label, say }], best }, or
// null if it has nothing (of the year).
function nnBase(text, { path, notes, files, year = 0 }) {
  let base;
  try { base = yamlParse(text) || {}; } catch { return null; }
  if (typeof base !== "object" || Array.isArray(base)) return null;
  const views = Array.isArray(base.views) ? base.views.filter((v) => v && typeof v === "object") : [], ctx = { notes, files, thisFile: path };
  // What it picks; when only its views do, what any of them picks.
  let rows;
  try { rows = base.filters || !views.length ? baseRows(base, {}, ctx) : [...new Map(views.flatMap((v) => baseRows(base, { filters: v.filters }, ctx)).map((r) => [r.row.path, r])).values()]; } catch { return null; }
  rows = rows.filter((r) => /\.md$/i.test(r.row.path));
  const day = (r) => {
    const props = r.row.props, keys = [...NN_WHEN.filter((k) => k in props), ...Object.keys(props)];
    return keys.map((k) => String(props[k] ?? "")).find((v) => NN_DATE.test(v))?.slice(0, 10) || NN_DATE.exec(r.row.basename)?.[0] || "";
  };
  const dated = year > 0 && rows.some(day);
  if (dated) rows = rows.filter((r) => day(r).startsWith(`${year}-`));
  if (rows.length < 2) return null;
  const name = nnName(path), title = (r) => String(r.row.props.title || r.row.basename), seen = views.flatMap((v) => v.order || []).map(String);
  const own = new Set(rows.flatMap((r) => Object.keys(r.row.props))), short = (p) => p.replace(/^note\./, "");
  const order = [...new Set([...seen.map(short).filter((p) => own.has(p) || /^formula\.|^file\.(done|open)$/.test(p)), ...own])].filter((p) => !/^(tags?|type|title|aliases|cssclasses)$/i.test(p));
  const facts = [];
  let best = null;
  for (const p of order) {
    const label = baseLabel(base, own.has(p) && base.properties?.[`note.${p}`] ? `note.${p}` : p), values = rows.map((r) => [r, baseValue(p, r.env)]).filter(([, v]) => v !== null && v !== undefined && v !== "");
    if (values.length < Math.max(2, rows.length / 5)) continue;
    const numbers = values.filter(([, v]) => typeof v === "number" && Number.isFinite(v));
    // What's still open is copied from day to day: the last day says how many.
    if (p === "file.open" && rows.some(day)) { facts.push({ label, say: `${nnNumber(baseValue(p, rows.reduce((a, b) => (day(b) > day(a) ? b : a)).env))} at the end` }); continue; }
    if (numbers.length >= values.length * 0.8) {
      const all = numbers.reduce((n, [, v]) => n + v, 0);
      if (!all) continue;
      if (NN_MEAN.test(p)) {
        facts.push({ label, say: `${nnNumber(all / numbers.length)} on average` });
        const most = Math.max(...numbers.map(([, v]) => v)), top = numbers.filter(([, v]) => v === most);
        if (!best && top.length <= 5 && new Set(numbers.map(([, v]) => v)).size > 1) best = { label, value: nnNumber(most), notes: top.map(([r]) => ({ path: r.row.path, title: title(r) })) };
      } else facts.push({ label, say: `${nnNumber(all)} in all` });
      continue;
    }
    const count = new Map();
    for (const [, v] of values) for (const x of [].concat(v)) { const k = String(x); if (k && k.length <= 40 && !NN_DATE.test(k)) count.set(k, (count.get(k) || 0) + 1); }
    if (count.size > 1 && count.size <= NN_FEW && Math.max(...count.values()) > 1) facts.push({ label, say: [...count].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([k, n]) => `${n} ${k}`).join(", ") });
  }
  const last = rows.map((r) => ({ path: r.row.path, title: title(r), day: day(r) })).sort((a, b) => b.day.localeCompare(a.day)).slice(0, 3);
  return { name, path, count: rows.length, dated, facts: facts.slice(0, 5), best, last };
}

// Luna's "In numbers": the vault that's open, and each of its Bases.
async function nnShow(vault) {
  const box = el("div", { class: "nn-list" }, el("p", {}, "Counting…")), close = el("button", { type: "button", class: "button-secondary" }, "Close");
  close.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material nn-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Your notes in numbers" }, el("h2", {}, "In numbers"), box, el("div", { class: "dialog-actions" }, close)));
  let v;
  try { v = (await nnLook()).find((x) => x.vault === vault); } catch (e) { return box.replaceChildren(el("p", {}, e.message)); }
  if (!v) return box.replaceChildren(el("p", {}, "This vault isn't there any more."));
  const fact = (label, say) => el("div", {}, el("dt", {}, label), el("dd", { dir: "auto" }, say));
  const open = (path, title) => { const b = el("button", { type: "button", class: "nn-open", dir: "auto" }, title); b.addEventListener("click", () => { closeModal(); openLuna(`${v.vault}/${path}`); }); return b; };
  box.replaceChildren(el("dl", {}, fact("Notes", nnNumber(v.notes)), fact("Words", nnNumber(v.words)), ...(v.done + v.open ? [fact("Ticked items", `${nnNumber(v.done)} done, ${nnNumber(v.open)} open`)] : []), ...(v.tags.length ? [fact("Most used tags", v.tags.map(([t, n]) => `${t} ${n}`).join(", "))] : [])),
    ...v.bases.map((b) => el("section", {}, el("h3", {}, open(b.path, b.name), el("span", {}, `${nnNumber(b.count)} notes`)), el("dl", {}, ...b.facts.map((f) => fact(f.label, f.say)), ...(b.best ? [el("div", {}, el("dt", {}, `Highest ${b.best.label.toLowerCase()}, ${b.best.value}`), el("dd", {}, ...b.best.notes.map((n) => open(n.path, n.title))))] : [])))),
    el("p", { class: "nn-how" }, "A Base counts its notes' properties. In a note, “hours:: 3” is a value too, and a ticked item counts on the day in it. Your Year has the year's."));
}
