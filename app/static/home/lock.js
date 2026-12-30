// The lock screen, unlocking and logging out, and keeping the login alive.
"use strict";

// ------------------------------------------------------------- lock/unlock

// The password every time adlerOS is opened: a new tab or window, the
// browser started again, the home-screen app launched. A reload of a tab
// that's in goes straight back in (sessionStorage outlives a reload, not
// the tab). The login itself lasts while a page uses it: the server ends one
// no request has come with for 15 minutes.
const TAB_IN_KEY = "adleros-in";
function tabIsIn() {
  try { return sessionStorage.getItem(TAB_IN_KEY) === "1"; } catch { return false; }
}
function markTab(isIn) {
  try {
    if (isIn) sessionStorage.setItem(TAB_IN_KEY, "1");
    else sessionStorage.removeItem(TAB_IN_KEY);
  } catch { /* no storage (a private window): it asks on every load */ }
}

// Keeps the login going while this page is open, in the background too (a
// hidden tab doesn't refresh): every 4 minutes, well inside the server's 15.
const KEEP_ALIVE_MS = 4 * 60 * 1000;
let keepAliveTimer = null;
function startKeepAlive() {
  stopKeepAlive();
  keepAliveTimer = setInterval(() => {
    api("/api/session").then(({ body }) => { if (body && !body.authenticated) showLock(); }).catch(() => {});
  }, KEEP_ALIVE_MS);
}
function stopKeepAlive() {
  clearInterval(keepAliveTimer);
  keepAliveTimer = null;
}

function showLock() {
  markTab(false);
  stopKeepAlive();
  stopRefresh();
  stopWidgets();
  stopNotes();
  stopArranging();
  closeSearch();
  closeMenu();
  closeModal();
  closeSettings();
  closeStore();
  closeUsage();
  closeDrawer();
  winDropParked();
  closeTerminal();
  forgetFileEdits(); // logging out: no "unsaved changes" question
  closeFiles();
  for (const [id, w] of wm.windows) if (w.app && isOpen(id)) w.close();
  $("confirm").hidden = true;
  $("desktop").hidden = true;
  $("dock").hidden = true;
  $("lock").hidden = false;
  $("wallpaper").classList.add("blurred");
  $("veil").classList.add("on");
  $("password").value = "";
  $("password").focus();
}

async function unlock(event) {
  event.preventDefault();
  const form = $("login");
  const button = form.querySelector("button");
  const error = $("login-error");
  const input = $("password");
  error.textContent = "";
  input.classList.remove("invalid");
  button.disabled = true;
  try {
    const { status, body } = await api("/api/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: input.value }),
    });
    if (status === 200) {
      markTab(true);
      return showDesktop();
    }
    if (status === 429) {
      const minutes = Math.ceil((body?.retryAfter || 60) / 60);
      error.textContent = `Too many attempts. Try again in ${minutes} minute${minutes === 1 ? "" : "s"}.`;
    } else {
      error.textContent = "Incorrect password";
      input.classList.add("invalid");
    }
  } catch {
    error.textContent = "Can't reach your homelab";
  } finally {
    button.disabled = false;
  }
  form.classList.remove("shake");
  void form.offsetWidth;
  form.classList.add("shake");
  input.select();
}

async function logout() {
  $("confirm").hidden = true;
  await api("/api/logout", { method: "POST" }).catch(() => {});
  showLock();
}

async function showDesktop() {
  $("lock").hidden = true;
  $("wallpaper").classList.remove("blurred");
  $("veil").classList.remove("on");
  $("desktop").hidden = false;
  $("dock").hidden = false;
  state.layoutKey = "";
  dockKey = null;
  await loadWidgetCatalog().catch(() => {});
  await refresh();
  buildDock();
  startRefresh();
  startKeepAlive();
  startWidgets();
  startNotes();
  ytStart();
  cuTellOld();
  refreshDesk();
  if (tvOn()) tvShow();
  if (carOn()) carShow();
  // An install's first login: the welcome (unless a link asked for a window).
  if (!state.welcomed && !location.hash) openWelcome();
  // A link (or reload) to #settings or #settings/<row> opens Settings there;
  // #store, the App Store.
  const match = location.hash.match(/^#settings(?:\/([\w-]+))?$/);
  if (match) openSettings(match[1]);
  if (location.hash === "#store") openStore();
  if (location.hash === "#usage") openUsage();
}
