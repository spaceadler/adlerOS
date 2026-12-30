// Your own keys: every shortcut in adlerOS can be moved to another key, or
// have none. What each app listens for stays as it was written; this stands
// before all of them. A key you chose is turned into the one its shortcut was
// made with, and a key you took away from a shortcut does nothing there.
// Kept on the server (settings.json, "keys"), so every device has them.
// Keys are written like "Ctrl+Shift+f", "Alt+e", "PageUp". With Alt it's the
// key by its place, since Alt changes what some type; ⌘ counts as Ctrl.
// Uses $, el, api, toast, showLock, openModal, closeModal, confirmDialog,
// computerName, state, isActive, wm, typing.
"use strict";

// Each shortcut: [id, its keys, what it does]. typing: it works in a text box too.
const KEY_GROUPS = [
  { scope: "", title: "Anywhere, unless you're typing", keys: [
    ["search", ["/"], "Search"], ["drawer", ["a"], "All apps"], ["store", ["g"], "App Store"], ["settings", [","], "Settings"], ["usage", ["u"], "Live Usage"],
    ["widgets", ["w"], "Edit widgets"], ["terminal", ["t"], "Terminal (admin mode)"], ["files", ["f"], () => computerName()], ["prev-page", ["[", "PageUp"], "Previous page of apps"],
    ["next-page", ["]", "PageDown"], "Next page of apps"], ["menu", ["m"], "The menu for what's selected"], ["help", ["?"], "The list of keys"]] },
  { scope: "", title: "Everywhere, also while typing", typing: true, keys: [
    ["alt-search", ["Alt+Space"], "Search"], ["alt-terminal", ["Alt+Enter", "Alt+t"], "Terminal, or another one"], ["alt-files", ["Alt+e"], () => `${computerName()}, or another one`],
    ["wallpaper", ["Alt+Shift+p"], "Wallpaper"], ["power", ["Alt+Escape"], "The power menu"], ["logout", ["Alt+m"], "Log out"], ["close", ["Alt+w"], "Close the window in front"]] },
  { scope: "", title: "Windows (desktop mode)", typing: true, keys: [
    ["next-window", ["Alt+Tab"], "The next window"], ["prev-window", ["Alt+Shift+Tab"], "The window before"], ["cycle", ["Ctrl+`"], "The next window, then the desktop"], ["cycle-back", ["Ctrl+Shift+`"], "The same, backwards"],
    ["float", ["Alt+v"], "Float it, or tile it again"], ["fill", ["Alt+f"], "Fill the screen, or not"], ["center", ["Alt+c"], "Center it"], ["notifications", ["Alt+n"], "Notification Center"],
    ["focus-left", ["Alt+h"], "The window to the left"], ["focus-right", ["Alt+l"], "The window to the right"], ["focus-up", ["Alt+k"], "The window above"], ["focus-down", ["Alt+j"], "The window below"],
    ["move-left", ["Alt+Shift+h"], "Move it left"], ["move-right", ["Alt+Shift+l"], "Move it right"], ["move-up", ["Alt+Shift+k"], "Move it up"], ["move-down", ["Alt+Shift+j"], "Move it down"],
    ["narrower", ["Alt+u"], "Narrower"], ["wider", ["Alt+p"], "Wider"], ["shorter", ["Alt+i"], "Shorter"], ["taller", ["Alt+o"], "Taller"],
    ["zoom-in", ["Ctrl+="], "Zoom the window in"], ["zoom-out", ["Ctrl+-"], "Zoom it out"], ["zoom-off", ["Ctrl+0"], "Its own size again"]] },
  { scope: "", title: "Workspaces (desktop mode)", typing: true, keys: [
    ["ws-next", ["Alt+s"], "The next workspace"], ["ws-prev", ["Alt+a"], "The one before"], ["ws-last", ["Alt+d"], "The one you were on"],
    ...[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].flatMap((n) => [[`ws-${n}`, [`Alt+${n % 10}`], `Workspace ${n}`], [`ws-move-${n}`, [`Alt+Shift+${n % 10}`], `Move the window to workspace ${n}`]])] },
  { scope: "files", get title() { return computerName(); }, keys: [
    ["delete", ["Delete"], "Move to the Trash"], ["rename", ["F2"], "Rename"], ["copy", ["Ctrl+c"], "Copy"], ["cut", ["Ctrl+x"], "Cut"], ["paste", ["Ctrl+v"], "Paste"], ["all", ["Ctrl+a"], "Pick everything"], ["path", ["Ctrl+l"], "Type a path"]] },
  { scope: "luna", title: "Luna", typing: true, keys: [
    ["find", ["Ctrl+o"], "Find a note"], ["edit", ["Ctrl+e"], "Edit, or read"], ["save", ["Ctrl+s"], "Save now"], ["graph", ["Ctrl+g"], "The graph"], ["search", ["Ctrl+Shift+f"], "Search the vault"],
    ["bold", ["Ctrl+b"], "Bold"], ["italic", ["Ctrl+i"], "Italic"], ["insert", ["Ctrl+/"], "Insert…"], ["up", ["Alt+ArrowUp"], "The note above"]] },
  { scope: "notepad", title: "Notepad", typing: true, keys: [["save", ["Ctrl+s"], "Save"], ["save-as", ["Ctrl+Shift+s"], "Save as…"], ["open", ["Ctrl+o"], "Open a file"], ["edit", ["Ctrl+e"], "Edit, or read (Markdown)"]] },
  { scope: "terminal", title: "Terminal", typing: true, keys: [["close", ["Ctrl+Shift+q"], "Close it"]] },
  { scope: "mail", title: "Mail", typing: true, keys: [["send", ["Ctrl+Enter"], "Send what you're writing"]] },
  { scope: "calendar", title: "Calendar", keys: [
    ["today", ["t"], "Today"], ["prev", ["ArrowLeft"], "The day, week or month before"], ["next", ["ArrowRight"], "The next one"], ["day", ["d"], "Day"], ["week", ["w"], "Week"], ["month", ["m"], "Month"],
    ["new", ["n"], "New event"], ["edit", ["e"], "Edit the open event"], ["delete", ["Delete", "Backspace"], "Delete the open event"]] },
  { scope: "tasks", title: "Tasks", keys: [
    ["new", ["n"], "New task"], ["down", ["j"], "The next task (↓ too)"], ["up", ["k"], "The one above (↑ too)"], ["done", ["x", "Space"], "Done, or not"], ["name", ["e"], "Its name"],
    ["delete", ["Delete", "Backspace"], "Delete it"], ["list", ["l"], "As a list"], ["board", ["b"], "As a board"], ["search", ["/", "Ctrl+f"], "Search"]] },
  { scope: "music", title: "Music", keys: [["play", ["Space"], "Play or pause"], ["heart", ["l"], "A heart on the song"], ["search", ["Ctrl+f"], "Search"]] },
  { scope: "podcasts", title: "Podcasts", keys: [["play", ["Space"], "Play or pause"]] },
  { scope: "news", title: "News", keys: [["next", ["j"], "The next article"], ["prev", ["k"], "The one before"], ["star", ["s"], "Star it"], ["read", ["m"], "Read, or unread"], ["original", ["v"], "The original page"]] },
  { scope: "web", title: "Web", keys: [["search", ["/"], "Search, or an address"], ["next", ["j"], "The next result"], ["prev", ["k"], "The one before"], ["back", ["["], "Back"], ["forward", ["]"], "Forward"],
    ["star", ["s"], "A favourite, or not"], ["original", ["v"], "The page itself, in a tab"], ["left", ["ArrowLeft"], "The picture before"], ["right", ["ArrowRight"], "The next picture"]] },
  { scope: "year", title: "Wrapped", keys: [["prev", ["ArrowLeft"], "The card before"], ["next", ["ArrowRight"], "The next card"]] },
  { scope: "journal", title: "Journal", keys: [["prev", ["ArrowLeft"], "The entry before"], ["next", ["ArrowRight"], "The next entry"]] },
  { scope: "documents", title: "Documents", keys: [["search", ["Ctrl+f"], "Search"], ["delete", ["Delete"], "Delete"]] },
  { scope: "gallery", title: "Gallery", keys: [["search", ["Ctrl+f"], "Search"]] },
  { scope: "ga-photo", title: "A photo", keys: [["prev", ["ArrowLeft"], "The photo before"], ["next", ["ArrowRight"], "The next photo"], ["info", ["i"], "Its info"]] },
  { scope: "books", title: "Books", keys: [["next", ["ArrowRight", "PageDown", "Space"], "The next page"], ["prev", ["ArrowLeft", "PageUp"], "The page before"], ["first", ["Home"], "The first page"], ["last", ["End"], "The last page"]] },
];
const KEY_ALL = KEY_GROUPS.flatMap((g) => g.keys.map(([id, keys, label]) => ({ id: `${g.scope || "all"}.${id}`, scope: g.scope, typing: Boolean(g.typing), made: keys, label, group: g })));
const KEY_BY = new Map(KEY_ALL.map((a) => [a.id, a]));
const keyMine = { map: {}, passing: false, asking: null };

const keysOf = (a) => keyMine.map[a.id] || a.made;
const keyWhat = (a) => (typeof a.label === "function" ? a.label() : a.label);

// A pressed key, as it's written here; "" for a modifier by itself.
function keyWritten(e) {
  if (["Control", "Shift", "Alt", "Meta", "AltGraph", "Dead", "Unidentified", "Process"].includes(e.key) && !(e.altKey && /^(Key|Digit)/.test(e.code)) && e.code !== "Backquote") return "";
  let key = e.key === " " ? "Space" : e.key;
  if (e.code === "Backquote" && (e.ctrlKey || e.metaKey)) key = "`";
  else if (e.altKey) key = e.code.replace(/^Key|^Digit/, "").replace(/^(.)$/, (c) => c.toLowerCase()) || key;
  else if (key === "+" && (e.ctrlKey || e.metaKey)) key = "=";
  else if (key === "_" && (e.ctrlKey || e.metaKey)) key = "-";
  else if (key.length === 1) key = key.toLowerCase();
  // Shift is part of what a sign is (? is Shift and ß on some keyboards): said only where it isn't.
  const sign = key.length === 1 && !/[\p{L}\p{N}`]/u.test(key) && !e.altKey;
  return `${e.ctrlKey || e.metaKey ? "Ctrl+" : ""}${e.altKey ? "Alt+" : ""}${e.shiftKey && !sign ? "Shift+" : ""}${key}`;
}

// The other way: the key press a shortcut was made with.
function keyPress(written) {
  const mods = written.match(/^(Ctrl\+)?(Alt\+)?(Shift\+)?/)[0], bare = written.slice(mods.length);
  const key = bare === "Space" ? " " : mods.includes("Shift") && bare.length === 1 ? bare.toUpperCase() : bare;
  const code = /^[a-z]$/.test(bare) ? `Key${bare.toUpperCase()}` : /^\d$/.test(bare) ? `Digit${bare}` : { "`": "Backquote", "=": "Equal", "-": "Minus", "/": "Slash" }[bare] || bare;
  return new KeyboardEvent("keydown", { key, code, ctrlKey: mods.includes("Ctrl"), altKey: mods.includes("Alt"), shiftKey: mods.includes("Shift") || bare === "?", bubbles: true, cancelable: true, composed: true });
}

// As people read it: "Ctrl+Shift+F", "↑".
const KEY_NAMES = { ArrowLeft: "←", ArrowRight: "→", ArrowUp: "↑", ArrowDown: "↓", PageUp: "Page Up", PageDown: "Page Down" };
const keyShown = (written) => written.replace(/[^+]+$|\+$/, (k) => KEY_NAMES[k] || (k.length === 1 ? k.toUpperCase() : k));
const keysShown = (id) => keysOf(KEY_BY.get(id)).map(keyShown).join(" or ");
// "Search (Alt+Space)", with the keys as they are now.
const keyHint = (text, id) => (keysShown(id) ? `${text} (${keysShown(id)})` : text);
// The same on a button made once: it's kept right as you change them.
function keyTitle(node, text, id) {
  Object.assign(node.dataset, { keys: id, keysText: text });
  for (const a of ["title", "aria-label"]) node.setAttribute(a, keyHint(text, id));
  return node;
}

function keysSet(map) {
  keyMine.map = {};
  for (const [id, keys] of Object.entries(map || {})) if (KEY_BY.has(id) && Array.isArray(keys)) keyMine.map[id] = keys;
  for (const node of document.querySelectorAll("[data-keys]")) keyTitle(node, node.dataset.keysText, node.dataset.keys);
}

// Which app's keys count: the window it's pressed in, else the one in front.
function keyScope(e) {
  const id = e.target.closest?.(".sheet")?.id || (e.target.closest?.("#desktop") ? "files" : wm.active && isActive(wm.active) ? wm.active : "");
  return KEY_GROUPS.find((g) => g.scope && (id === g.scope || id.startsWith(`${g.scope}-`)))?.scope || "";
}

window.addEventListener("keydown", (e) => {
  if (keyMine.passing) return;
  if (keyMine.asking) return keyMine.asking(e);
  if (e.isComposing || !Object.keys(keyMine.map).length || $("lock")?.hidden === false || document.querySelector(".cl-ringing")) return; // an alarm ringing has every key
  const pressed = keyWritten(e);
  if (!pressed) return;
  const inText = typing(e.target);
  if (inText && !/^(Ctrl|Alt)\+|^F\d+$/.test(pressed)) return;
  const app = keyScope(e), can = (a) => !inText || a.typing;
  const here = KEY_ALL.filter((a) => a.scope && a.scope === app && can(a)), all = KEY_ALL.filter((a) => !a.scope && can(a));
  const has = (list) => list.find((a) => keysOf(a).includes(pressed));
  const found = has(here) || has(all);
  const freed = here.some((a) => a.made.includes(pressed) && !keysOf(a).includes(pressed));
  if (!found) { // taken away from a shortcut: nothing of ours hears it, the browser may
    if (freed || all.some((a) => a.made.includes(pressed))) e.stopImmediatePropagation();
    return;
  }
  if (found.made.includes(pressed) && !(freed && !found.scope)) return; // as it was made
  e.preventDefault();
  e.stopImmediatePropagation();
  const as = found.made.includes(pressed) ? pressed : found.made[0];
  // The app in front has something else on that key: it isn't asked.
  const away = !found.scope && KEY_ALL.some((a) => a.scope && a.scope === app && a.made.includes(as));
  keyMine.passing = true;
  try { (away ? document.body : e.target).dispatchEvent(keyPress(as)); } finally { keyMine.passing = false; }
}, true);

// ------------------------------------------------------------- the list

async function keysSave(map) {
  const { status, body } = await api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ keys: map }) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) { toast(body?.error || "adlerOS's server didn't answer."); return false; }
  keysSet(map);
  return true;
}

const KEYS_FIXED = [
  ["Arrow keys", "Move between apps, widgets, the dock and buttons"], ["Enter", "Open"], ["Escape", "Close, or go back"], ["Tab", "Next control in the open window"],
  ["Menu key, Shift+F10", "The menu for what's selected"], ["Copy, paste, undo in text", "Your browser's own"],
];
// The browser's own: a page never gets these.
const KEYS_BROWSER = ["Ctrl+t", "Ctrl+n", "Ctrl+w", "Ctrl+Shift+t", "Ctrl+Shift+n", "Ctrl+Shift+w", "Ctrl+Tab", "Ctrl+Shift+Tab", "Alt+F4", "F11", "F12"];

function keyRefused(a, written) {
  if (/^(Shift\+)?(Enter|Escape|Tab)$/.test(written)) return `${keyShown(written)} always opens, closes or moves on.`;
  if (KEYS_BROWSER.includes(written)) return `Your browser keeps ${keyShown(written)} for itself.`;
  if (/^(Shift\+)?Arrow/.test(written) && !a.made.some((k) => k.startsWith("Arrow"))) return "The arrow keys alone move around.";
  if (a.typing && !/^(Ctrl|Alt)\+|^F\d+$/.test(written)) return "This one also works while you type, so it needs Ctrl, Alt or an F key.";
  return "";
}

function keyboardHelp() {
  const list = el("div", { class: "kb-rows" }), say = el("p", { class: "kb-say", role: "status" }), find = el("input", { class: "field-input wide-input", type: "search", placeholder: "Find a shortcut", "aria-label": "Find a shortcut", spellcheck: "false" });
  const put = async (changes) => {
    const map = { ...keyMine.map, ...changes };
    for (const [id, keys] of Object.entries(map)) if (keys.join() === KEY_BY.get(id).made.join()) delete map[id];
    if (await keysSave(map)) draw();
  };
  const stop = () => { keyMine.asking = null; };
  const ask = (a, button) => {
    stop();
    draw();
    button = list.querySelector(`[data-id="${CSS.escape(a.id)}"] .kb-key`) || button;
    button.textContent = "Press the new keys…";
    button.classList.add("asking");
    button.focus();
    say.textContent = "Escape leaves it as it was, Backspace takes its keys away.";
    keyMine.asking = (e) => {
      e.preventDefault();
      e.stopImmediatePropagation();
      const written = keyWritten(e);
      if (!written) return; // Ctrl, on its way to Ctrl and something
      if (written === "Escape") { stop(); return draw(); }
      if (written === "Backspace") { stop(); return put({ [a.id]: [] }); }
      const no = keyRefused(a, written);
      if (no) { say.textContent = no; return; }
      stop();
      // Another one in the same place had it: it's this one's now, and it says so.
      const others = KEY_ALL.filter((x) => x !== a && x.scope === a.scope && keysOf(x).includes(written));
      put({ [a.id]: [written], ...Object.fromEntries(others.map((x) => [x.id, keysOf(x).filter((k) => k !== written)])) })
        .then(() => { say.textContent = others.length ? `${keyShown(written)} was “${keyWhat(others[0])}”, which has ${keysOf(others[0]).length ? keysShown(others[0].id) : "no key"} now.` : `${keyWhat(a)}: ${keyShown(written)}`; });
    };
  };
  const draw = () => {
    const q = find.value.trim().toLowerCase(), at = list.scrollTop;
    list.replaceChildren(...KEY_GROUPS.flatMap((g) => {
      const rows = KEY_ALL.filter((a) => a.group === g && (!q || `${g.title} ${keyWhat(a)} ${keysShown(a.id)}`.toLowerCase().includes(q))).map((a) => {
        const key = el("button", { type: "button", class: `kb-key${keysOf(a).length ? "" : " none"}`, title: "Change its keys", "aria-label": `${keyWhat(a)}: ${keysShown(a.id) || "no key"}. Change its keys` }, keysShown(a.id) || "No key");
        key.addEventListener("click", () => ask(a, key));
        const row = el("div", { class: "kb-row", "data-id": a.id }, key, el("span", {}, keyWhat(a)));
        if (keyMine.map[a.id]) {
          const back = el("button", { type: "button", class: "kb-back", "aria-label": `${keyWhat(a)}: back to ${a.made.map(keyShown).join(" or ")}` }, "Reset");
          back.addEventListener("click", () => {
            const others = KEY_ALL.filter((x) => x !== a && x.scope === a.scope && keyMine.map[x.id]?.some((k) => a.made.includes(k)));
            put({ [a.id]: a.made, ...Object.fromEntries(others.map((x) => [x.id, keysOf(x).filter((k) => !a.made.includes(k))])) });
          });
          row.append(back);
        }
        return row;
      });
      return rows.length ? [el("h3", {}, g.title), ...rows] : [];
    }), ...(q ? [] : [el("h3", {}, "Always the same"), ...KEYS_FIXED.map(([k, what]) => el("div", { class: "kb-row" }, el("kbd", {}, k), el("span", {}, what)))]));
    list.scrollTop = at;
    say.textContent = "";
    reset.hidden = !Object.keys(keyMine.map).length;
  };
  const reset = el("button", { type: "button", class: "button-secondary" }, "Reset all");
  reset.addEventListener("click", async () => { if (await keysSave({})) draw(); });
  const close = el("button", { type: "button", class: "button-primary wide" }, "Done");
  close.addEventListener("click", closeModal);
  find.addEventListener("input", () => { stop(); draw(); });
  draw();
  openModal(el("div", { class: "dialog material kb-help", role: "dialog", "aria-modal": "true", "aria-label": "Keyboard" },
    el("h2", {}, "Keyboard"), el("p", {}, "Click a key to change it. It's the same on all your devices."), find, list, say, el("div", { class: "dialog-actions" }, reset, close)), { onClose: stop });
  close.focus();
}
