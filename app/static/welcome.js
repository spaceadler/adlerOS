// The welcome: on an install's first login (and from Settings or search any
// time after). A hello, then three parts you can jump between: setting it up
// (standalone: where your containers are, looked for while you watch; a
// homelab: the catalog's apps you can still add; then connecting your apps),
// adlerOS's own apps by what they're for (both in welcome-apps.js), and a look
// around the screen. Opening an app from it leaves a button to come back to
// the same page. Seen once, it's remembered on the server.
// Uses $, el, svg, api, toast, state, refresh, postAction, waitForJob, plateFor,
// openStore, renderStore, store, openSettings, keyboardHelp, currentMode,
// welcomeConnect, welcomeTopics, welcomePhone, welcomeLinks, MODES, openGettingStarted.
"use strict";

const welcome = { steps: [], at: 0, spot: null, roots: "", busy: false, found: false, links: null };

function welcomeOpen() { return !$("welcome").hidden; }

// at: a page to go on from.
async function openWelcome({ at = 0 } = {}) {
  closeSearch();
  closeMenu();
  closeDrawer();
  $("welcome-return")?.remove();
  if (state.mode === "standalone") {
    const { body } = await api("/api/settings").catch(() => ({ body: null }));
    welcome.roots = (body?.config?.COMPOSE_ROOTS || "").split(":").filter(Boolean).join("\n");
  }
  welcome.steps = [welcomeHello, state.mode === "standalone" ? welcomeFolders : welcomeCatalog, welcomeConnect, ...welcomeTopics, welcomePhone, ...TOUR]
    .filter((step) => !step.spot || document.querySelector(step.spot)?.getClientRects().length);
  welcome.found = false;
  welcomeLinks(true); // asked now, so they're in by the time they're shown
  $("welcome").hidden = false;
  goWelcome(at);
}

function closeWelcome() {
  if (!welcomeOpen()) return;
  spotlight(null);
  $("welcome").hidden = true;
  if (!state.welcomed) {
    state.welcomed = true;
    api("/api/settings", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ welcomed: true }) }).catch(() => {});
  }
}

function goWelcome(step) {
  welcome.at = Math.max(0, Math.min(step, welcome.steps.length - 1));
  renderWelcome();
}

// Off to one of adlerOS's windows, with a button to come back to this page.
function welcomeTo(open) {
  const at = welcome.at;
  closeWelcome();
  open();
  const back = el("button", { type: "button", class: "welcome-back" }, "Back to the tour"), done = el("button", { type: "button", class: "welcome-end", title: "End the tour", "aria-label": "End the tour" }, svg(["M18 6 6 18", "M6 6l12 12"]));
  const box = el("div", { id: "welcome-return", class: "material" }, back, done);
  back.addEventListener("click", () => openWelcome({ at }));
  done.addEventListener("click", () => box.remove());
  $("welcome-return")?.remove();
  document.body.append(box);
}

// The parts, each a button to its first page.
function welcomeChapters() {
  const names = [...new Set(welcome.steps.map((s) => s.chapter).filter(Boolean))], here = welcome.steps[welcome.at].chapter;
  return el("nav", { class: "welcome-chapters", "aria-label": "Parts of the tour" }, ...names.map((name) => {
    const mine = welcome.steps.map((s, i) => [s, i]).filter(([s]) => s.chapter === name).map(([, i]) => i);
    const b = el("button", { type: "button", ...(name === here ? { "aria-current": "step" } : {}) }, name, el("span", { "aria-hidden": "true" }, ...mine.map((i) => el("i", { class: i <= welcome.at ? "seen" : "" }))));
    b.addEventListener("click", () => goWelcome(mine[0]));
    return b;
  }));
}

// One page: its title, what it says, and its buttons (Back, the page's own,
// and Next or Done).
function renderWelcome() {
  const step = welcome.steps[welcome.at];
  const last = welcome.at === welcome.steps.length - 1;
  const card = $("welcome-card");
  const view = step.view();
  const back = el("button", { type: "button", class: "button-secondary" }, "Back");
  back.addEventListener("click", () => goWelcome(welcome.at - 1));
  back.hidden = welcome.at === 0;
  const skip = el("button", { type: "button", class: "chip-button welcome-skip" }, "Skip the tour");
  skip.addEventListener("click", closeWelcome);
  skip.hidden = last;
  const next = view.primary || el("button", { type: "button", class: "button-primary" }, last ? "Done" : "Next");
  if (!view.primary) next.addEventListener("click", () => (last ? closeWelcome() : goWelcome(welcome.at + 1)));
  card.replaceChildren(
    el("div", { class: "welcome-top" }, welcome.at ? welcomeChapters() : el("span", {}), skip),
    el("h2", { id: "welcome-title" }, view.title),
    ...view.body,
    el("div", { class: "dialog-actions welcome-actions" }, back, ...(view.extra || []), next));
  card.scrollTop = 0;
  $("welcome").classList.toggle("touring", Boolean(step.spot));
  spotlight(step.spot);
  requestAnimationFrame(() => (card.querySelector("[data-focus]") || next).focus({ preventScroll: true }));
}

// The thing a tour step is about gets a ring; the card moves out of its way.
function spotlight(selector) {
  welcome.spot?.classList.remove("tour-spot");
  welcome.spot = selector ? document.querySelector(selector) : null;
  welcome.spot?.classList.add("tour-spot");
  const card = $("welcome-card");
  card.classList.remove("at-top", "at-bottom");
  if (welcome.spot) {
    const r = welcome.spot.getBoundingClientRect();
    card.classList.add(r.top + r.height / 2 > innerHeight / 2 ? "at-top" : "at-bottom");
  }
}

const welcomeText = (text) => el("p", { class: "welcome-text" }, text);

// ----------------------------------------------------------------- hello

const welcomeHello = {
  view() {
    const to = (chapter) => goWelcome(welcome.steps.findIndex((s) => s.chapter === chapter));
    const ways = [["Set it up", state.mode === "standalone" ? "Find your apps and connect them" : "Add apps and connect them"], ["The apps", "What adlerOS brings, by what it's for"], ["Look around", "The screen, search, and the ways to use it"]];
    return {
      title: `Welcome to adlerOS${state.name ? `, ${state.name}` : ""}`,
      body: [
        welcomeText(state.mode === "standalone"
          ? "This is a home screen for the Docker apps on this machine. It opens them, runs them and brings what's in them together. They stay as they are, and work the same without it."
          : "This is the home screen of your homelab. It opens your apps, runs them and brings what's in them together. They stay as they are, and work the same without it."),
        el("div", { class: "welcome-ways" }, ...ways.map(([chapter, about]) => {
          const b = el("button", { type: "button" }, el("strong", {}, chapter), el("span", {}, about));
          b.addEventListener("click", () => to(chapter));
          return b;
        })),
      ],
    };
  },
};

// ------------------------------------------------------------- your apps

// Standalone: where the compose files are, and looking there.
const welcomeFolders = {
  chapter: "Set it up",
  view() {
    const area = el("textarea", { class: "field-input welcome-roots", rows: "3", spellcheck: "false", autocapitalize: "off",
      placeholder: "/home/you/docker", "aria-label": "Your compose folders, one per line", "data-focus": "" });
    area.value = welcome.roots;
    area.addEventListener("input", () => { welcome.roots = area.value; });
    const status = el("div", { class: "welcome-status", "aria-live": "polite" }, welcomeKnown());
    const log = el("pre", { class: "welcome-log", hidden: "" });
    // Apps already known: Next goes on, and looking again is beside it.
    // Otherwise the button looks, and goes on by itself once it's found some.
    const known = welcome.found || state.apps.length > 0;
    const next = el("button", { type: "button", class: "button-primary" }, "Next");
    next.addEventListener("click", () => goWelcome(welcome.at + 1));
    const look = el("button", { type: "button", class: known ? "button-secondary" : "button-primary" }, known ? "Look again" : "Look for apps");
    look.addEventListener("click", () => lookForApps(area, look, status, log));
    const notNow = el("button", { type: "button", class: "button-secondary" }, "Not now");
    notNow.addEventListener("click", () => goWelcome(welcome.at + 1));
    return {
      title: "Where are your containers?",
      body: [welcomeText("The folders with your docker compose files, one per line, like /home/you/docker. adlerOS looks up to three folders deep and sorts what it finds. It only reads them."),
        area, status, log],
      extra: known ? [look] : [notNow],
      primary: known ? next : look,
    };
  },
};

function welcomeKnown() {
  if (!state.apps.length) return "adlerOS doesn't know any apps yet.";
  const counts = {};
  for (const a of state.apps) counts[a.genre] = (counts[a.genre] || 0) + 1;
  const names = Object.fromEntries((state.collections || []).map((c) => [c.id, c.name]));
  return `adlerOS knows ${state.apps.length} app${state.apps.length === 1 ? "" : "s"}: ${Object.entries(counts)
    .map(([g, n]) => `${names[g] || g} ${n}`).join(", ")}.`;
}

async function lookForApps(area, look, status, log) {
  if (welcome.busy) return;
  const roots = area.value.split(/[\n:]+/).map((r) => r.trim()).filter(Boolean);
  if (!roots.length) return toast("Put at least one folder in.");
  const bad = roots.find((r) => !r.startsWith("/"));
  if (bad) return toast(`${bad}: a whole path, starting with /.`);
  welcome.busy = true;
  look.disabled = true;
  status.textContent = "Looking…";
  log.hidden = false;
  log.textContent = "";
  const { status: code, body } = await postAction("app-folders", { roots: roots.join(":") });
  let job = code === 202 ? await waitForJob(body, (j) => { log.textContent = (j.log || []).slice(-8).join("\n"); }) : null;
  welcome.busy = false;
  look.disabled = false;
  if (code === 409) {
    status.textContent = `The helper is busy (${body?.job?.label || "something else"}); try again when it's done.`;
    return;
  }
  if (!job || job.status !== "done") {
    const said = (job?.log || []).filter((l) => !l.startsWith("$")).pop();
    status.textContent = job?.error?.includes("pick it up")
      ? "adlerOS's helper isn't running, so it can't look yet. On the machine, run ./install.sh in adlerOS's folder (it sets the helper up), then try again."
      : `That didn't work: ${said || job?.error || body?.error || "no answer"}`;
    return;
  }
  log.textContent = (job.log || []).filter((l) => !l.startsWith("$")).slice(-8).join("\n");
  await refresh();
  status.textContent = welcomeKnown();
  if (!state.apps.length) return; // nothing there: change the folders and look again
  // Found them: on to the next page (what it found stays said, in a toast).
  welcome.found = true;
  toast(welcomeKnown());
  if (welcomeOpen() && welcome.steps[welcome.at] === welcomeFolders) goWelcome(welcome.at + 1);
}

// A homelab: its catalog's apps you haven't installed, by collection.
const welcomeCatalog = {
  chapter: "Set it up",
  view() {
    const available = state.available.filter((a) => !a.imported).sort((a, b) => a.name.localeCompare(b.name));
    if (!available.length) {
      return { title: "Apps you can add", body: [welcomeText(`Your homelab runs ${state.apps.length} apps, and that's everything in its catalog. The App Store can still import apps you run yourself.`)] };
    }
    const names = Object.fromEntries((state.collections || []).map((c) => [c.id, c.name]));
    const groups = {};
    for (const a of available) (groups[a.genre] ||= []).push(a);
    const lists = Object.entries(groups).map(([genre, apps]) => el("section", { class: "welcome-group" },
      el("h3", { class: "group-title" }, names[genre] || genre[0].toUpperCase() + genre.slice(1)),
      ...apps.map((a) => {
        const get = el("button", { type: "button", class: "chip-button" }, "See it");
        get.addEventListener("click", () => welcomeTo(() => {
          openStore();
          $("store-search").value = store.query = a.name;
          renderStore();
        }));
        return el("div", { class: "welcome-app" }, el("span", { class: "app-icon welcome-icon" }, plateFor(a)),
          el("span", { class: "welcome-app-text" }, el("strong", {}, a.name), el("span", {}, a.about)), get);
      })));
    return {
      title: "Apps you can add",
      body: [welcomeText(`Your homelab runs ${state.apps.length} apps. These ${available.length} come with it too, ready to install from the App Store. Each keeps its own accounts, so open it once it's installed and make yours.`),
        el("div", { class: "welcome-apps" }, ...lists)],
    };
  },
};

// ---------------------------------------------------------- a look around

// The ways to use it (windows.js, MODES): what each is, and what to try in it
// (for the checklist, getting-started.js).
const MODE_SAYS = {
  home: { about: "Your apps in pages, on any device" },
  desktop: { about: "For a computer: windows you drag, snap and tile, across ten workspaces" },
  tv: { about: "Big, for a remote or the arrow keys", try: "Open adlerOS on a TV or a big screen, and get to a film with only the arrow keys and Enter" },
  car: { about: "For a phone on the dashboard: music and the road", try: "Have a look at it on your phone before you drive" },
  standby: { about: "A screen on its side as a clock, a photo frame and a glance at your day", try: "Lay your phone on its side next to your bed tonight" },
};

const TOUR = [
  {
    spot: "#grid-area",
    view: () => ({ title: "Your apps", body: [welcomeText("adlerOS's own come first, then a page for each collection of yours. Swipe, use the dots or the arrow keys."),
      welcomeText("Right-click an app, or long-press it, for all you can do with it. An empty spot has the widgets and the wallpaper.")] }),
  },
  {
    spot: "#dock",
    view: () => ({ title: "The dock", body: [welcomeText("What you use most, up to 24 apps, then All apps. Drag an app in, or right-click one to take it out."),
      welcomeText("The App Store is where you start, stop, update and install apps, and read their logs. Live Usage shows how hard the machine is working and which app it is."),
      welcomeText("Two more wait until you want them. Firefox, from the App Store, is a whole browser that runs on your machine. Terminal is a shell on it, off until you switch it on there.")] }),
  },
  {
    spot: "#search-open",
    view: () => ({ title: "Search", body: [welcomeText("The quickest way anywhere. Press Alt+Space or / and type the name of an app, a setting, a file, a note, a person or an event. What it doesn't know, it looks up on the web.")] }),
  },
  {
    spot: "#bell",
    view: () => ({ title: "Notifications", body: [welcomeText("Events about to start, tasks that are due, new mail, birthdays, new episodes, and danger at home. It also tells you when an app goes offline or the disk fills up."),
      welcomeText("In Settings you choose which ones, and they can come by email while adlerOS is closed.")] }),
  },
  {
    view: () => ({
      title: "Five ways to use it",
      body: [welcomeText("Each device keeps its own. You're in the marked one."),
        el("ul", { class: "welcome-modes" }, ...MODES.map(([id, name]) => [id, name, MODE_SAYS[id]?.about || ""])
          .map(([id, name, about]) => el("li", currentMode() === id ? { "aria-current": "true" } : {}, el("strong", {}, name), el("span", {}, about))))],
      extra: [welcomeButton("Choose a mode", () => welcomeTo(() => openSettings("desktop-mode")))],
    }),
  },
  {
    view: () => ({
      title: "Make it yours",
      body: [el("div", { class: "welcome-ways" }, ...[["How it looks", "The wallpaper, to begin with", () => openSettings("wallpaper")], ["Every key", "It all works without a mouse, and each key can be changed", () => keyboardHelp()], ["AI (MCP)", "Give an AI app of yours a key for the apps you pick. Without one, none gets in", () => openSettings("ai")]].map(([name, about, open]) => {
        const b = el("button", { type: "button" }, el("strong", {}, name), el("span", {}, about));
        b.addEventListener("click", () => welcomeTo(open));
        return b;
      })), welcomeText("There's also a checklist of things to try, app by app. It's a note of your own in Luna, and you tick things off as you go."),
        welcomeText("This tour stays in Settings, and search finds both, as \"welcome\" and \"getting started\".")],
      extra: [welcomeButton("Open the checklist", () => { closeWelcome(); openGettingStarted(); })],
    }),
  },
].map((step) => ({ chapter: "Look around", ...step }));

function welcomeButton(label, run) {
  const b = el("button", { type: "button", class: "button-secondary" }, label);
  b.addEventListener("click", run);
  return b;
}

// ---------------------------------------------------------------- wiring

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !welcomeOpen() || !$("modal").hidden) return;
  e.stopImmediatePropagation();
  closeWelcome();
}, true);
window.addEventListener("resize", () => { if (welcomeOpen()) spotlight(welcome.steps[welcome.at]?.spot); });
