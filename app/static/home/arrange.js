// Arrange by kind: adlerOS's own apps on pages by what they're for
// (OWN_PAGES, collections.js), the ones you use most first. It shows the pages
// before anything moves. Folders, the dock and the pages of the apps you
// installed stay as they are, and how it was is kept, for Undo and for
// "Put it back" in the same dialog later on.
// Uses $, el, api, toast, state, openModal, closeModal, ownIcon, refresh, goToPage.
"use strict";

const ARRANGE_DAYS = 90; // how far back "the ones you use most" looks

// Seconds each of adlerOS's own apps was in front of you, from Your Time; {}
// when it's off or can't be read. It counts an app by its window's id.
async function ownUse() {
  const day = (back) => new Date(Date.now() - back * 86400000).toISOString().slice(0, 10);
  const { status, body } = await api(`/api/time?from=${day(ARRANGE_DAYS)}&to=${day(-1)}&by=month`).catch(() => ({ status: 0 }));
  const use = {};
  for (const [, , name, seconds] of (status === 200 && body?.rows) || []) {
    const a = BUILT_IN.find((b) => ownWindow(b) === name) || ownApp(name);
    if (a) use[`adleros:${a.id}`] = (use[`adleros:${a.id}`] || 0) + seconds;
  }
  return use;
}

// {page: its apps}: most used first, then as you'd dragged them, then as they come.
function byKind(use) {
  const yours = OWN_PAGES.flatMap((p) => state.order[p.id] || []);
  const rank = (id) => (yours.includes(id) ? yours.indexOf(id) : yours.length);
  return Object.fromEntries(OWN_PAGES.map((p) => [p.id,
    [...p.apps].sort((a, b) => (use[b] || 0) - (use[a] || 0) || rank(a) - rank(b))]));
}

async function saveArrange(arrange) {
  const { status, body } = await api("/api/settings", {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ arrange }),
  }).catch(() => ({ status: 0 }));
  if (status === 401) {
    showLock();
    return false;
  }
  if (status !== 200) {
    toast(body?.error || "Couldn't arrange the apps.");
    return false;
  }
  await refresh();
  goToPage(0, false);
  return true;
}

async function putPagesBack() {
  if (await saveArrange(null)) toast("Your pages are as they were.");
}

async function arrangeByKind() {
  const use = await ownUse();
  const order = byKind(use);
  const button = (label, kind, run) => {
    const b = el("button", { type: "button", class: kind }, label);
    b.addEventListener("click", () => { closeModal(); run?.(); });
    return b;
  };
  const go = button("Arrange", "button-primary", async () => {
    if (await saveArrange(order)) toast("Your apps are on pages by kind.", { label: "Undo", run: putPagesBack });
  });
  const shown = (id) => state.admin || !ownApp(id.replace("adleros:", "")).admin;
  const pages = OWN_PAGES.map((p) => el("li", {}, el("strong", {}, p.name),
    el("div", {}, ...order[p.id].filter(shown).map((id) => {
      const { name } = BUILTIN_PINS[id];
      return el("img", { src: ownIcon(id.replace("adleros:", "")), alt: name, title: name });
    }))));
  const first = Object.keys(use).length ? " The ones you use most come first." : "";
  openModal(el("div", { class: "dialog material arrange", role: "dialog", "aria-modal": "true", "aria-label": "Arrange by kind" },
    el("h2", {}, "Arrange by kind"),
    el("p", { class: "dialog-text" }, `adlerOS's own apps go on these pages.${first} Your folders, the dock and the pages of the apps you installed stay as they are.`),
    el("ul", { class: "arrange-pages" }, ...pages),
    el("div", { class: "dialog-actions" }, button("Cancel", "button-secondary"),
      state.homeBefore ? button("Put it back", "button-secondary", putPagesBack) : "", go)));
  go.focus();
}
