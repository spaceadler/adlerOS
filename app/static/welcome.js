// The welcome: on an install's first login (and from Settings or search any
// time after). What adlerOS is (a roof over your homelab, not a replacement
// for any of it); your apps (standalone: where your containers are, looked
// for while you watch; a homelab: the catalog's apps you can still add);
// making your accounts in them; your storage, as a desktop; and adlerOS's
// apps: the ones that work as they are (READY), and the ones over Navidrome,
// Immich, Paperless, Radicale, Vikunja, Jellyfin, Audiobookshelf, Miniflux,
// Home Assistant and your mail server (LAYERED; Contacts on Radicale too,
// with Monica), each one's connection asked live, with how to connect it.
// A new app of adlerOS's goes in one of the two. Then a short look around:
// the pages, the dock, search, the bell, the five modes, and the keys. Seen
// once, it's remembered on the server.
// Uses $, el, api, toast, state, refresh, postAction, waitForJob, plateFor,
// openStore, renderStore, store, openFiles, openMusic, openGallery,
// openDocuments, openCalendar, openTasks, openVideos, openBooks, openMail,
// openNews, openHass, BUILT_IN (drawer.js) for the ones in READY,
// settingsFile, settingsThen.
"use strict";

const welcome = { steps: [], at: 0, spot: null, roots: "", busy: false, found: false, links: null };

function welcomeOpen() { return !$("welcome").hidden; }

async function openWelcome() {
  closeSearch();
  closeMenu();
  closeDrawer();
  if (state.mode === "standalone") {
    const { body } = await api("/api/settings").catch(() => ({ body: null }));
    welcome.roots = (body?.config?.COMPOSE_ROOTS || "").split(":").filter(Boolean).join("\n");
  }
  welcome.steps = [welcomeHello, state.mode === "standalone" ? welcomeFolders : welcomeCatalog, welcomeAccounts,
    welcomeStorage, welcomeReady, welcomeLayered, welcomeConnect, ...TOUR]
    .filter((step) => !step.spot || document.querySelector(step.spot)?.getClientRects().length);
  welcome.at = 0;
  welcome.found = false;
  welcomeLinks(true); // asked now, so they're in by the time they're shown
  $("welcome").hidden = false;
  renderWelcome();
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

// Leave the tour for one of adlerOS's windows (it's in Settings for later).
function welcomeTo(open) {
  closeWelcome();
  open();
}

// One step: its title, what it says, and its buttons (Back, Skip, and the
// step's own, or Next / Done).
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
    el("div", { class: "welcome-top" }, el("span", { class: "welcome-count" }, `${welcome.at + 1} of ${welcome.steps.length}`), skip),
    el("h2", { id: "welcome-title" }, view.title),
    ...view.body,
    el("div", { class: "dialog-actions welcome-actions" }, back, ...(view.extra || []), next));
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

// ------------------------------------------------- what adlerOS is, and isn't

const welcomeHello = {
  view: () => ({
    title: `Welcome to adlerOS${state.name ? `, ${state.name}` : ""}`,
    body: [
      welcomeText(state.mode === "standalone"
        ? "adlerOS is a home screen over the Docker apps on this machine. They're the base: each runs in its own container, set up the way it is, and keeps running whether adlerOS is open or not."
        : "adlerOS is the home screen over your homelab. The homelab is the base: its containers, their storage and the network between them, built to just work, with adlerOS or without it."),
      welcomeText("adlerOS doesn't replace any of it. It brings it under one roof: one place to open your apps, run and update them, get at your files, and work from."),
      welcomeText(state.mode === "standalone" ? "First, let's find your apps." : "Here's how it fits together."),
    ],
  }),
};

// ------------------------------------------------------------- your apps

// Standalone: where the compose files are, and looking there.
const welcomeFolders = {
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
      body: [welcomeText("The folders that hold your docker compose files, one per line: ~/docker, /opt/stacks… adlerOS looks up to three folders deep and puts each app in a collection (the ones it doesn't know go in Extras). It only reads them, so nothing's started, stopped or changed."),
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
      body: [welcomeText(`Your homelab runs ${state.apps.length} apps. These ${available.length} come with it too, ready to install from the App Store. Nothing's installed until you say so.`),
        el("div", { class: "welcome-apps" }, ...lists)],
    };
  },
};

// Each app is its own: adlerOS runs it, the accounts in it are the app's.
const welcomeAccounts = {
  view: () => ({
    title: "Make your accounts",
    body: [
      welcomeText("Every app keeps its own accounts. Once one's installed, open it and make yours there. The first account is usually the app's admin."),
      welcomeText("adlerOS doesn't sign in to your apps or change what's inside them. It opens them, starts and stops them, updates them and shows their logs. Their users, settings and data stay theirs, and they work the same without adlerOS."),
      welcomeText("A few of adlerOS's own apps can show you what's in yours, once they have a login or key from them. More on that in a moment."),
    ],
  }),
};

// ------------------------------------------------------------ your storage

const welcomeStorage = {
  view() {
    const open = el("button", { type: "button", class: "button-secondary" }, `Open ${computerName()}`);
    open.addEventListener("click", () => welcomeTo(() => openFiles()));
    return {
      title: "Your storage, as a desktop",
      body: [
        welcomeText("Next to the containers is your storage folder: the photos Immich keeps, the music Navidrome plays, Paperless's documents, your notes, and the rest. On its own it's a folder on a server, reached with File Browser or ssh."),
        welcomeText(`${computerName()} makes it a desktop to work from. Open and edit what's in it, move it, upload to it and keep things on the Desktop, and every app reads the same folders. Luna writes your notes in it, as the Markdown files they are.`),
        welcomeText("Right-click a file (or long-press it) to copy a share link, which works for a day, a week or a month, or to send it to another of your devices over Tailscale."),
      ],
      extra: [open],
    };
  },
};

// ------------------------------------------- adlerOS's apps, as they are

// The ones with nothing to connect, by their id in BUILT_IN, and what to say
// of each here.
const READY = [
  ["today", "Your day on one page: what's on, what's due, new mail, and where you left off"],
  ["time", "Where your time in adlerOS goes, with a limit for any app"],
  ["links", "Everything you've linked across your apps, as a map or a list"],
  ["luna", "Your notes, linked to each other, as Markdown files in your storage"],
  ["journal", "Your dated notes, a day at a time. A part of it can be locked with a passphrase"],
  ["notepad", "Text and code files, to read and edit"],
  ["calculator", "A plain one, a scientific one and a graphing one"],
  ["voice-memos", "Recorded in the browser, kept as sound files in your storage"],
  ["clock", "World clocks, alarms, a stopwatch and timers"],
  ["iptv", "TV channels, from a playlist you give it"],
];
const welcomeReady = {
  view() {
    const rows = READY.map(([id, about]) => [BUILT_IN.find((b) => b.id === id), about]).filter(([b]) => b).map(([b, about]) => {
      const open = el("button", { type: "button", class: "chip-button", "aria-label": `Open ${b.name}` }, "Open");
      open.addEventListener("click", () => welcomeTo(b.open));
      return el("div", { class: "welcome-app" }, el("img", { class: "welcome-icon", src: `/static/dock/${b.id}.svg`, alt: "" }),
        el("span", { class: "welcome-app-text" }, el("strong", {}, b.name), el("span", { class: "welcome-wrap" }, about)), open);
    });
    return {
      title: "Ready as they are",
      body: [welcomeText("adlerOS has apps of its own. These need nothing else, and what you make in them is plain files in your storage wherever it can be, so other apps and your sync have it too."),
        el("div", { class: "welcome-apps" }, ...rows)],
    };
  },
};

// ------------------------------------------- adlerOS's apps over your apps

// Each one: the app it sits on, what it does without it, what it adds with
// it, and how it connects.
const LAYERED = [
  {
    id: "music", name: "Music", over: "Navidrome", apps: ["navidrome"], icon: "music", open: () => openMusic(),
    adds: "what you play shows in Navidrome too, and in the Subsonic apps on your phone",
    alone: "plays your music folder on its own",
  },
  {
    id: "gallery", name: "Gallery", over: "Immich", apps: ["immich"], icon: "gallery", open: () => openGallery(),
    adds: "Immich's albums, people, places and map, memories, and search by what's in a photo",
    alone: "shows the photos in the Gallery folder, by month",
  },
  {
    id: "documents", name: "Documents", over: "Paperless-ngx", apps: ["paperless-ngx", "paperless"], icon: "documents", open: () => openDocuments(),
    adds: "Paperless's titles, tags and correspondents, search inside every page, and uploads to it",
    alone: "shows the files in the Documents folder (Paperless names them by number)",
  },
  {
    id: "calendar", name: "Calendar", over: "Radicale", apps: ["radicale"], icon: "calendar", open: () => openCalendar(),
    adds: "your calendars in their colors, by day, week or month; events dragged, made and edited there, so your phone has them too",
    alone: "keeps your calendars as files in your storage's Calendars folder",
  },
  {
    id: "contacts", name: "Contacts", over: "Radicale", apps: ["radicale"], icon: "contacts", open: () => openContacts(),
    adds: "your phone's address book, to look through and edit, the same as on your phone, and with Monica, your notes about people",
    alone: "keeps people as files in your storage's Contacts folder, or shows Monica's if Monica is connected",
  },
  {
    id: "tasks", name: "Tasks", over: "Vikunja", apps: ["vikunja"], icon: "tasks", open: () => openTasks(),
    adds: "your projects as lists and boards, due dates, labels and repeats, the same as on your phone",
    alone: "keeps your tasks in adlerOS, and moves them to Vikunja once it's connected",
  },
  {
    id: "videos", name: "Videos", over: "Jellyfin", apps: ["jellyfin"], icon: "videos", open: () => openVideos(),
    adds: "Jellyfin's movies and series, with their posters, where you stopped, and what's next",
    alone: "plays the videos in Media/Documentaries, Movies, Shows and Videos in your storage",
  },
  {
    id: "books", name: "Books and Podcasts", over: "Audiobookshelf", apps: ["audiobookshelf"], icon: "books", open: () => openBooks(),
    adds: "your audiobooks, books and podcasts with their covers and chapters, and where you got to, the same as on your phone",
    alone: "reads and plays the books and podcasts in your storage's Media folder",
  },
  {
    id: "mail", name: "Mail", over: "your mail server", apps: [], icon: "mail", open: () => openMail(),
    adds: "all your addresses in one place, to read, write, move and star, the same as on your phone",
    alone: "asks for your first account",
  },
  {
    id: "news", name: "News", over: "Miniflux", apps: ["miniflux"], icon: "news", open: () => openNews(),
    adds: "the sites you follow, with what's unread and starred, and the whole article to read quietly",
    alone: "fetches the sites you follow itself, and keeps the list as a file in your storage",
  },
  {
    id: "hass", name: "Home", over: "Home Assistant", apps: ["home-assistant"], icon: "hass", open: () => openHass(),
    adds: "your rooms and devices: lights, heating, locks, media, cameras and readings, with adding devices and automations in it",
    alone: "says how to connect it",
  },
];

// Their connections, asked once a tour (and again on "Check again").
function welcomeLinks(again = false) {
  if (welcome.links && !again) return welcome.links;
  // (local: on files in your storage, so it works, with nothing connected.)
  const ask = (path) => api(path).then(({ status, body }) => (status === 200 && body ? { ...body, ok: body.ok && typeof body.local !== "string" } : { error: "noanswer" }), () => ({ error: "noanswer" }));
  // News and Home say whether they have a key; whether it still works is the app's to say.
  const works = async (status, use) => {
    const st = await ask(status);
    if (!st.connected || st.local) return { ...st, connected: false };
    return api(use).then(({ status: code, body }) => (code === 200 ? { ok: true } : { error: body?.refused ? "refused" : "unreachable" }), () => ({ error: "unreachable" }));
  };
  const mail = ask("/api/mail/accounts").then((st) => (st.error ? st : { ok: Boolean(st.accounts?.length) }));
  welcome.links = Promise.all([ask("/api/music/navidrome"), ask("/api/gallery/status"), ask("/api/paperless/status"), ask("/api/calendar/status"),
    ask("/api/contacts/cards-status"), ask("/api/tasks/status"), ask("/api/videos/status"), ask("/api/books/status"),
    mail, works("/api/news/status", "/api/news/feeds"), works("/api/hass/status", "/api/hass/home")])
    .then(([music, gallery, documents, calendar, contacts, tasks, videos, books, mail, news, hass]) => ({ music, gallery, documents, calendar, contacts, tasks, videos, books, mail, news, hass }));
  return welcome.links;
}

// Where one stands: connected, or the step it's at (0 install the app, 1 make
// your account and a key, 2 a key it refused, 3 not answering).
function layeredState(l, st) {
  const installed = state.apps.some((a) => l.apps.includes(a.id));
  if (st.ok) return { ok: true, label: "Connected" };
  if (l.id === "mail") return st.error ? { at: 3, label: "Not answering" } : { at: 1, label: "Needs an account" };
  if (l.id === "news" || l.id === "hass") {
    const what = l.id === "news" ? "key" : "token";
    if (st.error) return st.error === "refused" ? { at: 2, label: `${what === "key" ? "Key" : "Token"} refused` } : { at: 3, label: "Not answering" };
    return st.found ? { at: 1, label: `Needs a ${what}` } : { at: 0, label: `No ${l.over}` };
  }
  if (l.id === "music") {
    if (st.configured) return { at: 3, label: "Not answering" };
    return installed ? { at: 1, label: "Needs your login" } : { at: 0, label: `No ${l.over}` };
  }
  if (l.id === "tasks") {
    if (st.error === "refused") return { at: 2, label: "Token refused" };
    if (st.configured) return { at: 3, label: "Not answering" };
    return st.error === "novikunja" ? { at: 0, label: `No ${l.over}` } : { at: 1, label: "Needs a token" };
  }
  if (l.id === "videos" || l.id === "books") {
    if (st.error === "nojellyfin" || st.error === "noabs") return { at: 0, label: `No ${l.over}` };
    if (st.error === "nokey") return { at: 1, label: "Needs a key" };
    if (st.error === "refused") return { at: 2, label: "Key refused" };
    return { at: 3, label: "Not answering" };
  }
  if (l.id === "calendar") {
    if (st.error === "refused") return { at: 2, label: "Login refused" };
    if (st.configured) return { at: 3, label: st.error === "nocalendars" ? "No calendars" : "Not answering" };
    return st.error === "noserver" ? { at: 0, label: `No ${l.over}` } : { at: 1, label: "Needs your login" };
  }
  if (l.id === "contacts") {
    if (st.error === "refused") return { at: 2, label: "Login refused" };
    if (st.error === "noserver") return { at: 0, label: `No ${l.over}` };
    if (st.error === "nologin") return { at: 1, label: "Needs your login" };
    return { at: 3, label: st.error === "nobook" ? "No address book" : "Not answering" };
  }
  if (st.error === "noimmich" || st.error === "nopaperless") return { at: 0, label: `No ${l.over}` };
  if (st.error === "nokey" || st.error === "notoken") return { at: 1, label: l.id === "gallery" ? "Needs a key" : "Needs a token" };
  if (st.error === "refused") return { at: 2, label: l.id === "gallery" ? "Key refused" : "Token refused" };
  return { at: 3, label: "Not answering" };
}

function welcomeChip(l) {
  const chip = el("span", { class: "welcome-state" }, "Asking…");
  welcomeLinks().then((links) => {
    const s = layeredState(l, links[l.id]);
    chip.textContent = s.label;
    chip.classList.toggle("ok", Boolean(s.ok));
  });
  return chip;
}

const welcomeLayered = {
  view() {
    const rows = LAYERED.map((l) => {
      const open = el("button", { type: "button", class: "chip-button" }, "Open");
      open.addEventListener("click", () => welcomeTo(l.open));
      return el("div", { class: "welcome-app welcome-layer" },
        el("img", { class: "welcome-icon", src: `/static/dock/${l.icon}.svg`, alt: "" }),
        el("span", { class: "welcome-app-text" }, el("strong", {}, `${l.name}, on ${l.over}`), el("span", { class: "welcome-wrap" }, l.adds)),
        el("span", { class: "welcome-layer-side" }, welcomeChip(l), open));
    });
    return {
      title: "Apps on top of your apps",
      body: [
        welcomeText("The rest of adlerOS's apps sit on top of ones made by others, like Music on Navidrome and Gallery on Immich. They read what those already know, through the apps' own APIs, and show it the same way, all in one place."),
        el("div", { class: "welcome-apps" }, ...rows),
        welcomeText("They don't replace those apps or change how your homelab is set up. The photos stay Immich's and the documents Paperless's, and what you do here (a play, an upload) goes to the app, as if you'd done it there. The good parts need those apps. Without them, many still show the files themselves, and each says what connecting adds."),
      ],
    };
  },
};

// How each one connects, from where it is now.
function welcomeHow(l, s, st) {
  const perms = (st.permissions || []).map((p) => el("code", {}, p));
  const file = settingsFile();
  const own = ["news", "hass"].includes(l.id); // the address can go in the app's own window
  const install = own ? `Install ${l.over} from the App Store. If it runs elsewhere, give its address in ${l.name}, with the ${l.id === "news" ? "key" : "token"}.` : `Install ${l.over} (the App Store has it), or if it runs elsewhere, put its address in ${file} as ${{ music: "NAVIDROME_URL", gallery: "IMMICH_URL", documents: "PAPERLESS_URL", calendar: "CALDAV_URL", contacts: "CARDDAV_URL", tasks: "VIKUNJA_URL", videos: "JELLYFIN_URL", books: "ABS_URL" }[l.id]}=…${l.id === "calendar" ? " (any CalDAV server's)" : l.id === "contacts" ? " (any CardDAV server's)" : ""}`;
  // A homelab's install.sh makes Paperless's admin itself.
  const account = state.mode !== "standalone" && l.id === "documents"
    ? "Log in to Paperless as admin: install.sh made the account, with the password PAPERLESS_ADMIN_PASSWORD in containers/productivity/paperless-ngx/.env."
    : l.id === "calendar" ? `Have a login for ${l.over}, and a calendar in it (your phone's calendar app can make one).`
      : l.id === "contacts" ? `Have a login for ${l.over}, and an address book in it (your phone's contacts app can make one).`
      : l.id === "videos" ? "Open Jellyfin and finish its wizard (that's your admin account), with a library on your videos' folder."
        : l.id === "books" ? "Open Audiobookshelf, make your account, and give it a library on each folder: audiobooks, podcasts (a podcast library), books."
          : l.id === "mail" ? "Have your address and its password at hand. iCloud and Gmail want an app password, made on their site."
            : l.id === "news" ? "Log in to Miniflux. From the App Store it's admin, with the password ADMIN_PASSWORD in its .env."
              : `Open ${l.over} and make your account.`;
  const key = {
    music: [`Your Navidrome login is all it takes. Put it in ${file} as NAVIDROME_USER=… and NAVIDROME_PASSWORD=…${settingsThen()}.`],
    gallery: ["In Immich: Account Settings → API Keys → New API Key, with these permissions (they only read):", el("span", { class: "welcome-perms" }, ...perms),
      `Put it in ${file} as IMMICH_API_KEY=…${settingsThen()}.`, ...(st.mapKey ? [] : [welcomeMapKey()])],
    documents: ["In Paperless: your name (top right) → My Profile → API Auth Token.", `Put it in ${file} as PAPERLESS_TOKEN=…${settingsThen()}.`],
    calendar: [`Your ${l.over} login is all it takes. Put it in ${file} as CALDAV_USER=… and CALDAV_PASSWORD=…${settingsThen()}.`],
    contacts: [`Calendar's ${l.over} login works here too, so once Calendar is connected, Contacts is as well. For another server or login, put CARDDAV_URL=…, CARDDAV_USER=… and CARDDAV_PASSWORD=… in ${file}${settingsThen()}.`,
      "For notes about people, paste a Monica token in Contacts (Connect Monica). That part is up to you."],
    tasks: ["In Vikunja: Settings → API Tokens → Create a token, with tasks, projects and labels (or all of them).", `Put it in ${file} as VIKUNJA_TOKEN=…${settingsThen()}. (Or your login, as VIKUNJA_USER and VIKUNJA_PASSWORD.)`],
    videos: ["In Jellyfin: Dashboard → API Keys → +, and call it adlerOS.", "Paste it in Videos: Connect Jellyfin, at the bottom of its sidebar."],
    books: ["In Audiobookshelf: Settings → API Keys → Add API Key (any name, your user, no expiry).", "Paste it in Books or Podcasts (Connect Audiobookshelf): one key does both."],
    mail: ["Add the account in Mail, which knows the servers of iCloud, Gmail, Fastmail and Purelymail. For another, give its IMAP server too. Add as many as you like."],
    news: ["In Miniflux: Settings → API Keys → Create a new API key.", "Paste it in News: Connect Miniflux."],
    hass: ["In Home Assistant: your name at the bottom left → Security → Create token. An administrator's shows your rooms too.", "Paste it in Home: Connect Home Assistant."],
  }[l.id];
  const steps = s.at === 0 ? [install, account, ...key]
    : s.at === 1 ? [account, ...key]
      : s.at === 2 ? [`${l.over} doesn't know the ${["music", "calendar", "contacts"].includes(l.id) ? "login" : ["gallery", "videos", "books", "news"].includes(l.id) ? "key" : "token"}${["videos", "books", "news", "hass"].includes(l.id) ? " adlerOS has" : ` in ${file}`} (deleted, or mistyped). Make a new one:`, ...key]
        : st.error === "nobook" ? [`${l.over} answered, but has no address book for that login. Make one (your phone's contacts app can), or set CARDDAV_URL.`]
        : st.error === "nocalendars" ? [`${l.over} answered at ${st.url}, but has no calendars for that login. Make one (your phone's calendar app can), or check CALDAV_URL.`]
          : l.id === "mail" ? ["Mail couldn't look at your accounts just now. Try Check again."]
            : [`${l.over} isn't answering${st.url ? ` at ${st.url}` : ""}. Is it running? The App Store starts it.`];
  const items = [];
  for (const step of steps) {
    if (typeof step === "string") items.push(el("li", {}, step));
    else items[items.length - 1].append(step); // the permissions, under their line
  }
  return el("section", { class: "welcome-group" },
    el("h3", { class: "group-title welcome-how-title" }, el("span", {}, `${l.name}, on ${l.over}`), el("span", { class: "welcome-state" }, s.label)),
    el("ol", { class: "welcome-steps" }, ...items),
    el("p", { class: "welcome-alone" }, `Meanwhile, it ${l.alone}.`));
}

const welcomeConnect = {
  view() {
    const box = el("div", { class: "welcome-apps" }, el("p", { class: "welcome-status" }, "Asking them…"));
    const again = el("button", { type: "button", class: "button-secondary" }, "Check again");
    again.addEventListener("click", () => { welcomeLinks(true); renderWelcome(); });
    welcomeLinks().then((links) => {
      const states = LAYERED.map((l) => [l, layeredState(l, links[l.id]), links[l.id]]);
      const done = states.filter(([, s]) => s.ok).map(([l]) => l.name);
      const todo = states.filter(([, s]) => !s.ok);
      // Gallery connected, but its map has no key: that one step on its own.
      const map = links.gallery?.ok && !links.gallery.mapKey
        ? [el("section", { class: "welcome-group" }, el("h3", { class: "group-title" }, "Gallery's map"), el("ol", { class: "welcome-steps" }, el("li", {}, welcomeMapKey())))]
        : [];
      box.replaceChildren(
        ...(done.length ? [el("p", { class: "welcome-status" }, `${new Intl.ListFormat("en").format(done)} ${done.length === 1 ? "is" : "are"} connected.`)] : []),
        ...todo.map(([l, s, st]) => welcomeHow(l, s, st)), ...map);
    });
    return {
      title: "Connecting them",
      body: [
        welcomeText(`Each takes one login or key, made in that app. It goes in ${settingsFile()}, or for Mail, News, Home, Videos, Books, Podcasts and Contacts' Monica, in the app itself. It stays on this server, and your browser never sees it.`),
        welcomeText(state.mode === "standalone"
          ? "Or let adlerOS's installer do it: ./install.sh --connect in adlerOS's folder, in a terminal, connects Music, Gallery and Documents with your login (and makes the admin, where one has none yet)."
          : "Or let the installer do it: ./install.sh again in your homelab's folder, in a terminal, connects Documents by itself, and Gallery and Music with your login (making their admin, where they have none yet)."),
        box,
      ],
      extra: [again],
    };
  },
};

// Gallery's map: CARTO's tiles want a key.
function welcomeMapKey() {
  return `For Gallery's map: a free key from CARTO (carto.com/basemaps/apikey, emailed to you), in ${settingsFile()} as CARTO_API_KEY=…. Without it, the map says "API key required".`;
}

// ---------------------------------------------------------- a look around

const TOUR = [
  {
    spot: "#grid-area",
    view: () => ({ title: "Your apps", body: [welcomeText("adlerOS's own apps come first, on pages of their own, then a page for each collection of your apps, its name above it. Swipe, use the dots, or the arrow keys to move between them."),
      welcomeText("Right-click (or long-press) an app to keep it in the dock, put it on the Desktop, or rearrange the page. Right-click an empty spot to edit the widgets above them.")] }),
  },
  {
    spot: "#dock",
    view: () => ({ title: "The dock", body: [welcomeText(`The apps you keep here, then All apps, which is always there. It starts with the App Store, Settings, Live Usage and ${computerName()} (and the Terminal, in admin mode). Right-click one to take it out, or any app to put it in.`),
      welcomeText("The App Store is where your apps are started, stopped, updated and installed, with each one's logs and address.")] }),
  },
  {
    spot: "#search-open",
    view: () => ({ title: "Search", body: [welcomeText("Alt+Space or / finds apps, settings, adlerOS's windows and your files. For anything else, it searches the web.")] }),
  },
  {
    spot: "#bell",
    view: () => ({ title: "Notifications", body: [welcomeText("The bell tells you when an app goes offline or comes back, when an install, an update, a backup or a maintenance task finishes or fails, when the disk fills up or the machine runs hot, and when your apps have newer versions.")] }),
  },
  {
    view: () => ({
      title: "Five ways to use it",
      body: [welcomeText("Each device picks its own mode. Right-click an empty spot, or go to Settings → Mode."),
        el("ul", { class: "welcome-modes" },
          el("li", {}, el("strong", {}, "Home screen"), " is this one."),
          el("li", {}, el("strong", {}, "Desktop"), " is for a computer, with a menu bar and windows you drag, snap and tile, across ten workspaces."),
          el("li", {}, el("strong", {}, "TV"), " is big, and made for a remote or the arrow keys."),
          el("li", {}, el("strong", {}, "Car"), " is for a phone on the dashboard, with music and the road."),
          el("li", {}, el("strong", {}, "StandBy"), " turns a screen on its side into a bedside clock, a photo frame and a glance at your day.")),
        welcomeText("Press ? for every key. It all works without a mouse."),
        welcomeText("If you use an AI app, Settings → AI (MCP) can give it a key for the apps you pick. Without one, none gets in."),
        welcomeText("This tour is in Settings, if you want it again.")],
    }),
  },
];

// ---------------------------------------------------------------- wiring

document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape" || !welcomeOpen() || !$("modal").hidden) return;
  e.stopImmediatePropagation();
  closeWelcome();
}, true);
window.addEventListener("resize", () => { if (welcomeOpen()) spotlight(welcome.steps[welcome.at]?.spot); });
