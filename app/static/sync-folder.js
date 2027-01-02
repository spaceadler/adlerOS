// Sync's folder and device, each on a page of its own: who has how much, what's
// missing, what went wrong, and the dialogs to set it, share it and take it out.
// Uses sy and its helpers (sync.js), gtButton, gtDialog, gtLong, el, tdLine, tdAgo,
// bytes, moMany, menuOn, copyText, confirmDialog, openFiles, openModal, closeModal,
// adminDialog, toast, state, lkItems, lkSection, LK_MAKE.
"use strict";

const SY_TYPES = { sendreceive: ["Both ways", "Changes go out and come in."], sendonly: ["Only sends", "This device's files go out. What others change isn't taken over."], receiveonly: ["Only receives", "Others' changes come in. What's changed here stays here."], receiveencrypted: ["Receives encrypted", "It keeps files it can't read, for the others."] };
const SY_VERSIONS = { "": ["Don't keep them", ""], trashcan: ["Keep what others delete or replace", "Days to keep it (0 is forever)", 0], simple: ["Keep some versions of each file", "How many of each", 5], staggered: ["Keep fewer as they get older", "Days until they go (0 is never)", 365] };

const syOpenIn = (path) => ({ label: "Show in My Computer", run: () => openFiles(path) });
function syFolderMenu(f) {
  return [{ label: f.paused ? "Resume" : "Pause", run: () => syDo({ do: f.paused ? "resume" : "pause", folder: f.id }, f.paused ? `${f.name} goes on.` : `${f.name} is paused.`) },
    !f.paused && { label: "Look for changes", run: () => syDo({ do: "scan", folder: f.id }, `Looking through ${f.name}.`) },
    { label: "Share with a device…", run: () => syShareWith(f) }, { label: "Settings…", run: () => sySet(f) }, !f.paused && { label: "What it ignores…", run: () => syIgnores(f) },
    ...lkItems(LK_MAKE.syncfolder(f)), { label: "Copy its ID", run: () => copyText(f.id) }, { label: "Remove from Syncthing…", run: () => syRemoveFolder(f), destructive: true }];
}
async function syRemoveFolder(f) {
  if (!await confirmDialog({ title: `Remove ${f.name} from Syncthing?`, body: `It stops being synced on this device. The files stay where they are, at ${f.path}, and on your other devices too.`, button: "Remove", destructive: true })) return;
  if (await syPost("change", { do: "remove-folder", folder: f.id })) { toast(`${f.name} isn't synced any more. Its files are still there.`); syLeave("folders"); }
}
function syDeviceMenu(d) {
  return [{ label: d.paused ? "Resume" : "Pause", run: () => syDo({ do: d.paused ? "resume" : "pause", device: d.id }, d.paused ? `${d.name} goes on.` : `${d.name} is paused.`) },
    { label: "Share a folder with it…", run: () => syShareTo(d) }, ...lkItems(LK_MAKE.syncdevice(d)), { label: "Copy its ID", run: () => copyText(d.id) }, d.address && { label: "Copy its address", run: () => copyText(d.address) }, { label: "Remove from Syncthing…", run: () => syRemoveDevice(d), destructive: true }];
}
async function syRemoveDevice(d) {
  if (!await confirmDialog({ title: `Remove ${d.name} from Syncthing?`, body: "This device stops syncing with it. The files stay on both.", button: "Remove", destructive: true })) return;
  if (await syPost("change", { do: "remove-device", device: d.id })) { toast(`${d.name} is removed. The files are still on both.`); syLeave("devices"); }
}
// Off the page of something that's gone.
function syLeave(view) { if (!SY_VIEWS.some(([id]) => id === sy.at.view)) { sy.trail = []; sy.at = { view }; } syLoad(); }

// ---------------------------------------------------------------- a folder

function syFolder(f) {
  const part = (title, ...rows) => el("section", { class: "td-part gt-rows" }, el("h2", { class: "lb-title" }, title), ...rows);
  const [type, tells] = SY_TYPES[f.type] || [f.type, ""], version = SY_VERSIONS[f.versions.type];
  const file = (x, sub, side) => tdLine({ title: x.path, sub, side, run: () => copyText(x.path), menu: () => [{ label: "Copy its path", run: () => copyText(x.path) }] });
  const cut = (list, all) => (all > list.length ? [el("p", { class: "gt-note" }, `And ${all - list.length} more.`)] : []);
  const devices = f.devices.map((d) => {
    const go = () => syGo({ view: "device", id: d.id }), odd = { paused: "Paused on that device", notSharing: "Hasn't accepted the folder yet" }[d.remote];
    return tdLine({ title: d.name, sub: odd || (d.has === undefined ? "" : d.has === null ? "Counting…" : d.has >= 100 && !d.needBytes ? "Has everything" : `${bytes(d.needBytes)} to go`), side: (d.has ?? undefined) === undefined || odd === "Hasn't accepted the folder yet" ? "" : syPercent(d.has), run: go, menu: () => [{ label: "Open", run: go }, { label: "Stop sharing it with this device…", run: () => syUnshare(f, d), destructive: true }] });
  });
  const facts = [["Where", f.path], ["How", `${type}. ${tells}`], ["Old versions", f.versions.type in SY_VERSIONS ? `${version[0]}${f.versions.type ? `, ${f.versions.type === "simple" ? f.versions.n : f.versions.n ? moMany(f.versions.n, "day") : "for good"}` : ""}` : "Kept by a command of your own, set in Syncthing"], ["Last change", f.last.file ? `${f.last.file}, ${tdAgo(f.last.at)}` : ""], ["Looked through", f.scanned ? gtLong(f.scanned) : ""]].filter(([, v]) => v);
  return [syHead(f.name, "Folder", ...(f.paused ? [] : [gtButton("Look for changes", () => syDo({ do: "scan", folder: f.id }, `Looking through ${f.name}.`))]), gtButton(f.paused ? "Resume" : "Pause", () => syDo({ do: f.paused ? "resume" : "pause", folder: f.id })), syMore(() => [f.at && syOpenIn(f.at), ...syFolderMenu(f)])),
    el("div", { class: "td-part sy-state" }, el("p", {}, syChip(f), el("span", {}, f.paused ? "" : `${moMany(f.files, "file")}, ${bytes(f.bytes)}`)), f.need ? syBar(syShare(f), "How much is here") : "", f.need ? el("p", { class: "gt-note" }, `${syPercent(syShare(f))} is here. ${syNeeds(f)}.`) : "", f.error ? el("p", { class: "sy-wrong", dir: "auto" }, f.error) : "",
      f.type === "sendonly" && f.need ? syThrow(f, "override") : "", f.type === "receiveonly" && f.changed ? syThrow(f, "revert") : ""),
    ...(f.wrong.length ? [part("Can't be synced", ...f.wrong.map((x) => file(x, x.error, "")), ...cut(f.wrong, f.errors))] : []),
    ...(f.local.length ? [part("Changed only here", ...f.local.map((x) => file(x, x.gone ? "Deleted" : "", x.gone ? "" : bytes(x.size))), ...cut(f.local, f.changed))] : []),
    ...(f.missing.length ? [part("Still missing", ...f.missing.map((x) => file(x, x.gone ? "To be deleted" : "", x.gone ? "" : bytes(x.size))), ...cut(f.missing, f.need))] : []),
    part("Who has it", ...(devices.length ? devices : [el("p", { class: "td-none" }, "It isn't shared with a device yet.")]), gtButton("Share with a device…", () => syShareWith(f))),
    el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "About it"), el("dl", { class: "sy-facts" }, ...facts.flatMap(([k, v]) => [el("dt", {}, k), el("dd", { dir: "auto" }, v)])), el("div", { class: "sy-acts" }, ...(f.at ? [gtButton("Show in My Computer", () => openFiles(f.at))] : []), gtButton("Settings…", () => sySet(f)), ...(f.paused ? [] : [gtButton("What it ignores…", () => syIgnores(f))]))), el("section", { class: "td-part" }, lkSection(LK_MAKE.syncfolder(f), { seen: true }))];
}

// The two that throw changes away, each saying whose.
function syThrow(f, what) {
  const says = what === "override" ? { note: "Others changed things that this folder doesn't take over.", go: "Override their changes…", title: "Throw away the others' changes?", button: "Throw theirs away",
    body: `On every device that shares ${f.name}, the files become what they are on this one. What was changed there goes back, files added there are deleted, and files deleted there come back. This can't be undone.` }
    : { note: "Files were changed here, and the others don't get that.", go: "Revert what's changed here…", title: "Throw away this device's changes?", button: "Throw mine away",
      body: `On this device, ${f.name} becomes what the others have. What was changed here goes back, files added here are deleted, and files deleted here come back. This can't be undone.` };
  return el("div", { class: "sy-throw" }, el("p", { class: "gt-note" }, says.note), gtButton(says.go, async () => { if (await confirmDialog({ title: says.title, body: says.body, button: says.button, destructive: true })) syDo({ do: what, folder: f.id }, "Done. It may take a moment to show."); }, "chip-button destructive"));
}
async function syUnshare(f, d) {
  if (await confirmDialog({ title: `Stop sharing ${f.name} with ${d.name}?`, body: "The files stay on both. Changes don't go between them any more.", button: "Stop sharing", destructive: true })) syDo({ do: "share", folder: f.id, device: d.id, on: false });
}

// ---------------------------------------------------------------- a device

function syDevice(d) {
  if (!d) return [syHead("Device", ""), el("p", { class: "td-none" }, "It isn't in Syncthing any more.")];
  const facts = [["Reached", d.way], ["Address", d.address], ["Speed", d.connected ? sySpeed(d) || "Nothing on the way right now" : ""], ["Last seen", d.connected ? "" : d.seen ? gtLong(d.seen) : "Never"], ["Syncthing", d.version], ["ID", d.id]].filter(([, v]) => v);
  const rows = d.folders.map(({ id }) => sy.all.folders.find((f) => f.id === id)).filter(Boolean).map((f) => { const go = () => syGo({ view: "folder", id: f.id }); return tdLine({ title: f.name, sub: sySay(f)[0], run: go, menu: () => [{ label: "Open", run: go }, { label: "Stop sharing it with this device…", run: () => syUnshare(f, d), destructive: true }] }); });
  return [syHead(d.name, "Device", gtButton(d.paused ? "Resume" : "Pause", () => syDo({ do: d.paused ? "resume" : "pause", device: d.id })), syMore(() => syDeviceMenu(d))),
    el("div", { class: "td-part sy-state" }, el("p", {}, el("span", { class: `sy-chip ${d.paused ? "off" : d.connected ? "good" : "wait"}` }, d.paused ? "Paused" : d.connected ? "Connected" : "Not connected"), el("span", {}, d.folders.length ? (d.has === null ? "Counting what it has…" : d.need ? `Has ${syPercent(d.has)}. ${syNeeds(d)}` : "Has everything") : "")), d.need ? syBar(d.has, "How much it has") : ""),
    el("section", { class: "td-part gt-rows" }, el("h2", { class: "lb-title" }, "Folders it shares"), ...(rows.length ? rows : [el("p", { class: "td-none" }, "None yet.")]), gtButton("Share a folder with it…", () => syShareTo(d))),
    el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "About it"), el("dl", { class: "sy-facts" }, ...facts.flatMap(([k, v]) => [el("dt", {}, k), el("dd", { dir: "auto" }, v)]))), el("section", { class: "td-part" }, lkSection(LK_MAKE.syncdevice(d), { seen: true }))];
}

// ---------------------------------------------------------------- dialogs

const syField = (attrs) => el("input", { class: "field-input wide-input", spellcheck: "false", autocomplete: "off", ...attrs });
const syPick = (label, options, chosen) => el("select", { class: "field-input wide-input", "aria-label": label }, ...options.map(([v, says]) => el("option", { value: v, ...(v === chosen ? { selected: "" } : {}) }, says)));
const syLabel = (says, ...fields) => el("label", { class: "sy-field" }, el("span", {}, says), ...fields);

// d: one that asks. Without, you give its ID.
function syAdd(d = null) {
  const id = syField({ placeholder: "ABCDEFG-HIJKLMN-…", "aria-label": "Its device ID", value: d?.id || "", ...(d ? { readonly: "" } : {}) }), name = syField({ placeholder: "What you call it", "aria-label": "Its name", maxlength: "100", dir: "auto", value: d?.name || "" }), address = syField({ placeholder: "tcp://100.64.0.2:22000", "aria-label": "Its address" });
  gtDialog(d ? `Connect with ${d.name}?` : "Add a device", d ? "Only accept it if the ID is the one you see on that device. It gets no folder until you share one." : `Its ID is in Syncthing on that device, under Show ID. That device has to add this one too. It gets no folder until you share one.`,
    [syLabel("ID", id), syLabel("Name", name), syLabel("Address, if it can't be found by itself", address)], d ? "Accept" : "Add it", (error) => {
      if (!id.value.trim()) { id.focus(); return false; }
      return syDo({ do: "add-device", id: id.value.trim(), name: name.value.trim(), address: address.value.trim() }, "It's added. It connects once that device knows this one.", error);
    });
}

// f: {id, name, device, encrypted}, a folder that's offered.
async function syAccept(f) {
  const from = sy.all.devices.find((d) => d.id === f.device)?.name || "that device", have = sy.all.folders.find((x) => x.id === f.id);
  if (have) {
    if (await confirmDialog({ title: `Share ${have.name} with ${from}?`, body: "Both devices then have what's in either of them.", button: "Share" })) syDo({ do: "accept-folder", folder: f.id, device: f.device }, `${have.name} is shared with ${from}.`);
    return;
  }
  if (!state.admin) return toast("A new folder on this machine needs admin mode.", { label: "Turn it on", run: adminDialog });
  const beside = sy.all.folders[0]?.path.replace(/\/[^/]*\/?$/, "") || "", path = syField({ "aria-label": "Where it goes", placeholder: "/storage/Notes", value: `${beside}/${f.name.replace(/[/\\]/g, " ")}` });
  gtDialog(`Accept ${f.name}?`, `${from} shares it.${f.encrypted ? " It comes encrypted, so you can't read it here." : ""} Say where it goes, as Syncthing sees its folders. If there's something in that folder already, it goes to ${from} too.`, [syLabel("Where it goes", path)], "Accept", (error) => syDo({ do: "accept-folder", folder: f.id, device: f.device, path: path.value.trim() }, `${f.name} is on its way.`, error));
}

function syShareWith(f) {
  const rest = sy.all.devices.filter((d) => !f.devices.some((x) => x.id === d.id));
  if (!rest.length) return toast(sy.all.devices.length ? "Every device has it already." : "Add a device first.");
  const pick = syPick("Which device", rest.map((d) => [d.id, d.name]));
  gtDialog(`Share ${f.name}`, "That device is asked whether it wants the folder. Once it does, both have what's in either of them.", [pick], "Share", (error) => syDo({ do: "share", folder: f.id, device: pick.value, on: true }, "It's offered to that device.", error));
}
function syShareTo(d) {
  const rest = sy.all.folders.filter((f) => !d.folders.some((x) => x.id === f.id));
  if (!rest.length) return toast(sy.all.folders.length ? "It has every folder already." : "There's no folder yet.");
  const pick = syPick("Which folder", rest.map((f) => [f.id, f.name]));
  gtDialog(`Share a folder with ${d.name}`, "It's asked whether it wants the folder. Once it does, both have what's in either of them.", [pick], "Share", (error) => syDo({ do: "share", folder: pick.value, device: d.id, on: true }, "It's offered to that device.", error));
}

function sySet(f) {
  const own = !(f.versions.type in SY_VERSIONS), locked = f.type === "receiveencrypted";
  const name = syField({ "aria-label": "Name", maxlength: "100", dir: "auto", value: f.name });
  const type = syPick("Which way", Object.entries(SY_TYPES).filter(([id]) => (locked ? id === f.type : id !== "receiveencrypted")).map(([id, [says]]) => [id, says]), f.type), tells = el("small", {});
  const versions = syPick("Old versions", [...Object.entries(SY_VERSIONS).map(([id, [says]]) => [id, says]), ...(own ? [[f.versions.type, "A command of your own, set in Syncthing"]] : [])], f.versions.type), number = syField({ type: "number", min: "0", max: "36500", value: String(f.versions.n) }), many = syLabel("", number);
  const draw = () => {
    tells.textContent = SY_TYPES[type.value]?.[1] || "";
    const v = SY_VERSIONS[versions.value];
    many.hidden = !v?.[1];
    many.firstChild.textContent = v?.[1] || "";
    number.min = versions.value === "simple" ? "1" : "0";
  };
  type.addEventListener("change", draw);
  versions.addEventListener("change", () => { number.value = String(versions.value === f.versions.type ? f.versions.n : SY_VERSIONS[versions.value]?.[2] ?? 0); draw(); });
  draw();
  gtDialog(`${f.name}'s settings`, "", [syLabel("Name, on this device", name), syLabel("Which way", type, tells), syLabel("When others change or delete a file, its old version", versions), many], "Save", (error) => {
    const what = { do: "set", id: f.id };
    if (name.value.trim() !== f.name) what.name = name.value;
    if (type.value !== f.type) what.type = type.value;
    if (versions.value !== f.versions.type || (!many.hidden && Number(number.value) !== f.versions.n)) what.versions = { type: versions.value, n: Number(number.value) };
    return syDo(what, "Saved.", error);
  });
}

async function syIgnores(f) {
  let was;
  try { was = (await syAsk("folder", { id: f.id })).ignores; } catch (e) { return toast(e.message); }
  if (!was) return toast("Syncthing can't read what it ignores right now.");
  const text = el("textarea", { class: "field-input wide-input gt-words sy-ignores", rows: "10", "aria-label": "One pattern a line", spellcheck: "false", placeholder: "*.tmp\n/Cache" });
  text.value = was.join("\n");
  gtDialog(`What ${f.name} ignores`, "One pattern a line, only for this device. *.tmp is any file that ends so, /Cache is the folder at the top, and ! before one keeps it in. What's ignored stays where it is and isn't synced.", [text], "Save", (error) => syDo({ do: "ignores", folder: f.id, lines: text.value.replace(/\s+$/, "") ? text.value.replace(/\s+$/, "").split("\n") : [], was }, "Saved.", error));
}
