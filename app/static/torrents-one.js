// One torrent (torrents.js): its page with files, trackers and numbers, and
// what can be done to it, here and by a right click in the list.
// Uses el, api, toast, bytes, duration, menuOn, copyText, openFiles, computerName, lkGet, qb,
// qbGo, qbLeft, qbPlaceDialog, qbTop, qbBar, qbSays, qbRates, qbSpeed, qbChange, qbField, qbInput, qbLimit,
// qbLimitOf, gtButton, gtMore, gtDialog, moMany, lkItem, lkTorrent, lkSection.
"use strict";

const QB_FILE = [[0, "Skip"], [1, "Normal"], [6, "High"], [7, "Highest"]];
const QB_TRACKER = { off: "Off", waiting: "Not asked yet", working: "Working", asking: "Asking", failed: "Not working" };

const qbTurn = (t) => ({ label: t.stopped ? "Resume" : "Pause", run: () => qbChange({ do: t.stopped ? "resume" : "pause", ids: [t.id] }) });
function qbMenu(t) {
  const ids = [t.id], queue = (label, where) => ({ label, run: () => qbChange({ do: "queue", ids, where }) }), { categories, tags, speed } = qb.all;
  const toCategory = (name) => qbChange({ do: "category", ids, name }), toTag = (name, on) => qbChange({ do: "tag", ids, name, on });
  return [qbTurn(t), t.done && { label: `Open in ${computerName()}`, run: () => qbShow(t) },
    !t.done && (speed.queueing ? { label: "Place in the queue", items: [queue("First", "top"), queue("Earlier", "up"), queue("Later", "down"), queue("Last", "bottom")] } : { label: "Place in the queue", muted: true, run: () => toast("Queueing is off in qBittorrent, so all of them run at once.") }),
    { label: "Category", items: [{ label: "None", checked: !t.category, run: () => toCategory("") }, ...categories.map((c) => ({ label: c.name, checked: t.category === c.name, run: () => toCategory(c.name) })), { label: "New category…", run: () => qbNew("New category", toCategory) }] },
    { label: "Tags", items: [...tags.map((x) => ({ label: x, checked: t.tags.includes(x), run: () => toTag(x, !t.tags.includes(x)) })), { label: "New tag…", run: () => qbNew("New tag", (name) => toTag(name, true)) }] },
    { label: "Limits…", run: () => qbLimits(t) }, { label: "Check its files again", run: () => qbChange({ do: "recheck", ids }) }, lkItem(lkTorrent(t)), t.magnet && { label: "Copy the magnet link", run: () => copyText(t.magnet) }, { label: "Delete…", destructive: true, run: () => qbDelete(t) }].filter(Boolean);
}

async function qbShow(t) {
  try {
    const { path } = await lkGet(`/api/torrents/place?id=${t.id}`);
    if (path) openFiles(path);
    else toast(`It isn't in a folder that ${computerName()} shows, or adlerOS doesn't know which.`, { label: "Say where", run: qbPlaceDialog });
  } catch (e) { toast(e.message); }
}

function qbNew(title, then) {
  const name = qbInput({ placeholder: "Name", "aria-label": "Name", maxlength: "100" });
  gtDialog(title, "", [name], "Add", async () => (name.value.trim() ? then(name.value.trim()) : false));
}

function qbLimits(t) {
  const down = qbLimit(t.downLimit, "Download, in KB/s"), up = qbLimit(t.upLimit, "Upload, in KB/s"), ratio = qbInput({ type: "number", min: "0", max: "9998", step: "0.1", placeholder: t.ratioLimit === -1 ? "Never" : "As set in qBittorrent", value: t.ratioLimit >= 0 ? String(t.ratioLimit) : "", "aria-label": "Stop sharing at this ratio" });
  gtDialog("Limits", t.name, [qbField("Download, in KB/s", down), qbField("Upload, in KB/s", up), qbField("Stop sharing at this ratio", ratio)], "Save", (error) => {
    const to = ratio.value === "" ? (t.ratioLimit >= 0 ? -2 : t.ratioLimit) : Number(ratio.value);
    return qbChange({ do: "limits", ids: [t.id], down: qbLimitOf(down), up: qbLimitOf(up), ...(to !== t.ratioLimit ? { ratio: to } : {}) }, error);
  });
}

function qbDelete(t) {
  const files = el("input", { type: "checkbox" }), note = el("p", { class: "gt-note" });
  gtDialog("Delete this torrent?", t.name, [el("label", { class: "qb-check" }, files, "Delete the downloaded files too"), note], "Delete", async (error) => {
    if (!await qbChange({ do: "delete", ids: [t.id], files: files.checked }, error)) return false;
    toast(files.checked ? "Deleted with its files." : "Deleted. Its files are still there.");
    if (qb.at === t.id) qbGo("");
    return true;
  });
  const go = files.form.querySelector("[type=submit]"), say = () => {
    note.textContent = files.checked ? "The files are deleted from the disk and can't be brought back here." : "It leaves the list, and its files stay where they are.";
    go.textContent = files.checked ? "Delete with its files" : "Delete";
    go.className = `${files.checked ? "button-destructive" : "button-primary"} wide`;
  };
  files.addEventListener("change", say);
  say();
}

// ---------------------------------------------------------------- its page

const qbDay = (at) => new Date(at * 1000).toLocaleString([], { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
function qbFacts(t) {
  const of = (n, all) => `${n}${all ? ` of ${all}` : ""}`, limit = (n) => n && qbSpeed(n);
  return [["Downloaded", bytes(t.downloaded)], ["Uploaded", bytes(t.uploaded)], ["Ratio", t.ratio.toFixed(2)], ["People who have all of it", of(t.seeds, t.seedsAll)], ["People still getting it", of(t.peers, t.peersAll)], ["Place in the queue", t.queue], ["Download limit", limit(t.downLimit)], ["Upload limit", limit(t.upLimit)], ["Stops sharing at", t.ratioLimit >= 0 && `ratio ${t.ratioLimit}`],
    ["Active for", t.active && qbLeft(t.active)], ["Shared for", t.seeding && qbLeft(t.seeding)], ["Added", t.added && qbDay(t.added)], ["Finished", t.finished && qbDay(t.finished)], ["Folder", t.folder], ["Pieces", t.pieces > 0 && `${t.pieces} of ${bytes(t.pieceSize)}`], ["Private", t.private && "Yes"], ["Comment", t.comment]].filter(([, v]) => v);
}

// Its rows stay and only their numbers change, so a list you have open isn't closed.
function qbOne(first) {
  let t = first, rows = null, key = "";
  const says = el("p", { dir: "auto" }), rates = el("p", { class: "qb-rate" }), [bar, fill] = qbBar(), facts = el("dl", { class: "qb-facts" }), trackers = el("div"), files = el("div"), count = el("h2", { class: "lb-title" });
  const turn = gtButton("", () => qbTurn(t).run()), show = gtButton(`Open in ${computerName()}`, () => qbShow(t));
  const head = qbTop(t.name, says, turn, show, gtMore(() => qbMenu(t)));
  head.prepend(gtButton("‹ Torrents", () => qbGo("")));
  menuOn(head, () => qbMenu(t));
  const fileRows = () => {
    const own = t.files.map((f) => {
      const words = el("small"), pick = el("select", { class: "field-input qb-priority", "aria-label": `Priority of ${f.name}` }, ...QB_FILE.map(([v, label]) => el("option", { value: String(v) }, label))), cut = f.name.lastIndexOf("/") + 1;
      const set = async (v) => { if (!await qbChange({ do: "file", id: t.id, files: [f.n], priority: v })) pick.value = String(t.files.find((x) => x.n === f.n)?.priority ?? 1); };
      pick.addEventListener("change", () => set(Number(pick.value)));
      const node = menuOn(el("div", { class: "td-line qb-file" }, el("span", { class: "td-words" }, el("b", { dir: "auto" }, f.name.slice(cut)), words), pick), () => [...QB_FILE.map(([v, label]) => ({ label, checked: Number(pick.value) === v, run: () => { pick.value = String(v); set(v); } })), { label: "Copy its name", run: () => copyText(f.name.slice(cut)) }]);
      return { node, set: (now) => {
        words.textContent = [f.name.slice(0, cut).replace(/\/$/, ""), now.priority ? `${Math.floor(now.progress * 100)}% of ${bytes(now.size)}` : `${bytes(now.size)}, skipped`].filter(Boolean).join(" · ");
        if (document.activeElement !== pick) pick.value = String(QB_FILE.some(([v]) => v === now.priority) ? now.priority : 1);
      } };
    });
    // A thousand rows at once is slow on a phone.
    let upTo = 200;
    const box = el("div", {}, ...own.slice(0, upTo).map((r) => r.node)), more = gtButton("Show more", () => { box.append(...own.slice(upTo, upTo + 200).map((r) => r.node)); upTo += 200; more.hidden = upTo >= own.length; });
    more.hidden = upTo >= own.length;
    files.replaceChildren(box, more);
    return own;
  };
  const fresh = (now) => {
    t = now;
    fill(t);
    says.textContent = qbSays(t);
    rates.textContent = qbRates(t);
    turn.textContent = qbTurn(t).label;
    show.hidden = !t.done;
    head.querySelector("h1").textContent = t.name;
    facts.replaceChildren(...qbFacts(t).map(([k, v]) => el("div", {}, el("dt", {}, k), el("dd", { dir: "auto" }, String(v)))));
    count.textContent = t.files.length ? moMany(t.files.length, "file") : "Files";
    const names = JSON.stringify(t.files.map((f) => f.name));
    if (names !== key) { key = names; rows = fileRows(); }
    t.files.forEach((f, i) => rows[i].set(f));
    if (!t.files.length) files.replaceChildren(el("p", { class: "td-none" }, "Its files show once someone has sent its details."));
    trackers.replaceChildren(...t.trackers.map((x) => menuOn(el("div", { class: "td-line qb-file" }, el("span", { class: "td-words" }, el("b", { dir: "auto" }, x.url), el("small", { dir: "auto" }, [QB_TRACKER[x.state], x.seeds >= 0 && !x.found && `${x.seeds} have it`, x.peers >= 0 && !x.found && `${x.peers} getting it`, x.says].filter(Boolean).join(" · ")))), () => [{ label: x.found ? "Copy the name" : "Copy the address", run: () => copyText(x.url) }])));
  };
  const part = (title, ...what) => el("section", { class: "td-part gt-rows" }, title instanceof Node ? title : el("h2", { class: "lb-title" }, title), ...what);
  return [[head, el("div", { class: "qb-top" }, bar, rates), part(count, files), part("Numbers", facts), part("Trackers", trackers), el("div", { class: "td-part" }, lkSection(lkTorrent(first)))], fresh];
}
