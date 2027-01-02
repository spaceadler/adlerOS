// What the parts about people share (person-page.js, chats-keep.js,
// mail-keep.js, call-notes.js): asking adlerOS, a part that's loaded when it's
// seen, picking a folder, and the link from a paper in Documents back to the
// mail or the chat it came from, which has to wait until Paperless has read it.
// Uses el, svg, api, toast, openModal, closeModal, showLock, lkGet, lkSend,
// lkEnd, lkFile, lkDocument, winLoad, winSave, docsRefreshSoon.
"use strict";

const KEEP_WAITING = "adleros.keepWaiting", KEEP_MOST = 20, KEEP_DAY = 864e5;
const keepGet = (what, args = {}) => lkGet(`/api/keep/${what}?${new URLSearchParams({ ...args, tz: lkZone() })}`);
async function keepPost(what, body) {
  const got = await api(`/api/keep/${what}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  if (got.status === 401) showLock();
  if (got.status !== 200) throw Object.assign(new Error(got.body?.error || "adlerOS's server didn't answer."), { code: got.body?.code || 0 });
  return got.body;
}
const keepDay = (ymd) => new Date(`${ymd}T12:00`).toLocaleDateString([], { day: "numeric", month: "long" });
const keepDays = (a, b) => (a === b ? keepDay(a) : `${keepDay(a)} to ${keepDay(b)}`);

// An empty place on a page that's filled when it's scrolled to, once. A
// browser that can't say when asks at once.
function keepSeen(load) {
  const box = el("div", { class: "keep-part" });
  if (typeof IntersectionObserver === "undefined") load(box);
  else {
    const eye = new IntersectionObserver((seen) => { if (!seen.some((x) => x.isIntersecting)) return; eye.disconnect(); load(box); }, { rootMargin: "200px" });
    eye.observe(box);
  }
  return box;
}

// Said where something would be, with a way to ask again.
function keepAway(words, again) {
  const b = el("button", { type: "button", class: "chip-button" }, "Try again");
  b.addEventListener("click", again);
  return el("div", { class: "keep-away" }, el("span", { class: "vd-dim" }, words), b);
}

// ------------------------------------------------------------- a folder

// One of your folders in Files: its path, or null. Starts where you last saved.
function keepFolder(title) {
  return new Promise((resolve) => {
    let at = winLoad("adleros.keepFolder", "/user"), asked = 0, done = false;
    const here = el("p", { class: "keep-here", dir: "auto" }), list = el("div", { class: "lk-results" });
    const ok = el("button", { type: "button", class: "button-primary wide" }, "Save here"), cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
    const finish = (path) => { done = true; closeModal(); resolve(path); };
    const row = (name, path) => { const b = el("button", { type: "button", class: "lk-thing" }, el("img", { src: "/api/dock-icon/files", alt: "" }), el("span", { class: "lk-words" }, el("b", { dir: "auto" }, name))); b.addEventListener("click", () => go(path)); return b; };
    const go = async (path) => {
      const ask = ++asked;
      ok.disabled = true;
      const { status, body } = await api(`/api/files?path=${encodeURIComponent(path)}`).catch(() => ({ status: 0 }));
      if (ask !== asked || done) return;
      if (status !== 200) {
        if (path !== "/") return go("/"); // it was renamed or deleted since
        return list.replaceChildren(el("p", { class: "lk-none" }, body?.error || "Files didn't answer."));
      }
      at = body.path;
      const top = at === "/", up = at.lastIndexOf("/");
      here.textContent = top ? "Pick a place" : at.split("/").filter(Boolean).map((x, i) => (i ? x : body.places.find((p) => p.place === x)?.name || x)).join(" › ");
      const dirs = body.entries.filter((e) => e.dir && (top ? e.place === "user" || e.place === "desktop" : !e.name.startsWith(".")));
      list.replaceChildren(...(top ? [] : [row("‹ Back", up > 0 ? at.slice(0, up) : "/")]), ...dirs.map((e) => row(e.name, top ? `/${e.place}` : `${at}/${e.name}`)), ...(dirs.length || top ? [] : [el("p", { class: "lk-none" }, "No folders in here.")]));
      ok.disabled = top || !/^\/(user|desktop)(\/|$)/.test(at);
    };
    ok.addEventListener("click", () => { winSave("adleros.keepFolder", at); finish(at); });
    cancel.addEventListener("click", () => finish(null));
    openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", { dir: "auto" }, title), here, list, el("div", { class: "dialog-actions" }, cancel, ok)), { onClose: () => { if (!done) { done = true; resolve(null); } } });
    go(at);
  });
}

// ------------------------------------------------- a paper and where it's from

// me: the mail or the chat. got: what saving it said. You asked for the paper
// to be saved and linked, so the link is made as soon as there's something to link to.
async function keepPaper(me, got, from) {
  if (got.path) {
    const made = me && await lkSend({ do: "add", a: lkEnd(me), b: lkEnd(lkFile(got.path, "document")) });
    return toast(`${got.name} is in Documents${made ? `, linked to ${from}` : ""}.`);
  }
  docsRefreshSoon();
  toast(`Sent to Documents. Paperless is reading it${me ? `, then it's linked to ${from}` : ""}.`);
  if (!me || typeof got.task !== "string") return;
  const one = { task: got.task, me: lkEnd(me), from, at: Date.now() };
  winSave(KEEP_WAITING, [...winLoad(KEEP_WAITING, []).filter((x) => x.task !== one.task), one].slice(-KEEP_MOST));
  keepWait(one);
}

const keepForget = (task) => winSave(KEEP_WAITING, winLoad(KEEP_WAITING, []).filter((x) => x.task !== task));
async function keepWait(one, tries = 0) {
  if (Date.now() - one.at > KEEP_DAY) return keepForget(one.task);
  const got = await keepGet("document", { task: one.task }).catch(() => null);
  if (!got || got.state === "reading") { if (tries < 40) setTimeout(() => keepWait(one, tries + 1), Math.min(4000 * 1.2 ** tries, 60000)); return; }
  if (!winLoad(KEEP_WAITING, []).some((x) => x.task === one.task)) return; // another tab did it
  keepForget(one.task);
  if (got.state === "failed") return toast(`Paperless couldn't take the file from ${one.from}. Documents says why.`);
  const made = await lkSend({ do: "add", a: one.me, b: lkDocument(got) });
  if (made?.new) toast(got.state === "there" ? `Documents had it already, as ${got.title}. It's linked to ${one.from}.` : `${got.title} is in Documents, linked to ${one.from}.`, { label: "Undo link", run: () => lkSend({ do: "remove", id: made.id }) });
}
// What was still being read when the page was closed.
setTimeout(() => { for (const one of winLoad(KEEP_WAITING, [])) if (one && typeof one.task === "string" && one.me) keepWait(one); }, 8000);
