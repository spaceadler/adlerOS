// The welcome's middle part: adlerOS's own apps, by what they're for, each said
// once (TOPICS), and the ones that show what's in an app of yours (LAYERED),
// with whether they're connected, asked live, and how to connect them.
// A new app of adlerOS's goes in a topic, and if it sits on another, in LAYERED
// and catalog/built-on.tsv.
// Uses $, el, api, state, BUILT_IN, welcome, welcomeTo, welcomeText, goWelcome,
// settingsFile, settingsThen, the apps' open functions.
"use strict";

// Each app: its id, what it is, and what to try first (for the checklist,
// getting-started.js).
const TOPICS = [
  {
    title: "Your day",
    text: "Overview gathers the others on one page. Start there in the morning.",
    apps: [["today", "What's on, what's due and new mail, with your week, month and year, this day in other years, and where your time goes", "Open it tomorrow morning, before anything else"], ["calendar", "Your calendars and birthdays, by day, week or month", "Drag across an hour to make an event, then drag the event somewhere else"], ["tasks", "Lists and boards, with time for a task set aside in your calendar", "Add one thing you have to do this week, with a date"],
      ["mail", "All your addresses in one place", "Add an address of yours, and star a message"], ["contacts", "The people you know, the same as on your phone", "Find someone, and give them their birthday"], ["places", "Where you've been, by day and by place", "Look at where you were last weekend"]],
  },
  {
    title: "Notes and files",
    text: "All of it is plain files in your storage, so your other apps and your sync read the same ones.",
    apps: [["files", "Your storage as a desktop: open, edit, move, upload", "Drag something in from your computer, then right-click it"], ["luna", "Notes linked to each other, as Markdown. It opens Obsidian's vaults too", "You're in it. Make a note, and link it to this one"], ["journal", "A day at a time. A part can be locked with a passphrase", "Write three lines about today"],
      ["documents", "Your papers, with their tags and a search inside every page", "Search for a word you know is inside one of your papers"], ["notepad", "Text and code files", "Open a text file, change a line and save it"]],
    more: "Right-click a file for a link you can share, or to send it to another of your devices. Connect to… in almost any menu ties two things together, like a note to its lecture or a mail to its task.",
  },
  {
    title: "Listen and watch",
    text: "What's playing goes on while you do something else, and you go on where you stopped.",
    apps: [["music", "Songs, albums, playlists, lyrics and radio", "Play an album, then go and do something else while it plays"], ["podcasts", "Podcasts and audiobooks, with chapters", "Start an episode, stop halfway, and go on from another device"], ["books", "PDFs and EPUBs, read like a book", "Open a book and turn a few pages"], ["videos", "Films, shows and documentaries", "Start a film, and leave it in the middle to see if it remembers"],
      ["iptv", "TV channels. Connect ViniPlay for the TV guide and recordings. Without it, it plays a playlist you give it", "Look at what's on tonight in the TV guide and record something"], ["gallery", "Your photos, with albums, people and a map", "Find a photo you had forgotten about"]],
  },
  {
    title: "And the rest",
    text: "For around the house and the small things in between.",
    apps: [["hass", "Lights, heating, sensors and cameras, room by room", "Turn a light off from here"], ["news", "The sites you follow, without the noise", "Follow a site you read anyway"], ["phone", "Call someone in your contacts, or a number", "Put someone you call often in the favorites"], ["clock", "Alarms, timers, a stopwatch and world clocks", "Set a timer for your tea"],
      ["calculator", "A plain one, a scientific one and a graphing one", "Draw a graph of sin(x)"], ["voice-memos", "Recorded in the browser, kept as sound files", "Record ten seconds of anything"]],
  },
  {
    title: "If you want them",
    text: "Extras. Nothing else needs them, and they wait in All apps, not in the dock.",
    apps: [["trips", "Your trips and days out, each with all your apps have from it", "Mark a time you were away, and see what comes together"], ["mood", "How you are, how you slept and whatever else you keep track of. It reads Nomie's entries too", "Say how you are today"], ["recipes", "What's in Mealie to cook from, with the week's meals and the shopping list", "Add a recipe you like by its address, then press Cook"], ["web", "Searching the web with your own 4get, and reading what you find without its clutter", "Search for something, then press a result to read it"], ["code", "What's in Gitea, with files, commits, issues and what happened lately", "Open a repository and read its README"], ["torrents", "What's downloading in qBittorrent, how far it is, and adding more", "Drop a .torrent file in"], ["sync", "The folders Syncthing keeps the same on all your devices, and the conflicts between them", "See which device is behind, and settle a conflict"], ["ai", "Chats with a model on your own computer, or from a company you have a key from. It looks in the apps you pick, and asks before it changes anything", "Connect a model, and ask what's on this week"], ["chats", "WhatsApp, Instagram, Telegram, Signal and Discord in one window, over your own Matrix server", "Open a chat and answer a message"], ["automations", "When something happens in one app, something is done in another. Each one is made by you, and can be tried on last week first", "Pick one to start from, and see what it would have done"]],
  },
];
// Two of them share one connection.
const TOPIC_LINK = { podcasts: "books" };

const welcomeOpenButton = (name, open, label = "Open") => {
  const b = el("button", { type: "button", class: "chip-button", "aria-label": `Open ${name}` }, label);
  b.addEventListener("click", () => welcomeTo(open));
  return b;
};

const welcomeTopics = TOPICS.map((t) => ({
  chapter: "The apps",
  view: () => ({
    title: t.title,
    body: [welcomeText(t.text),
      el("div", { class: "welcome-apps" }, ...t.apps.map(([id, about]) => [ownApp(id), about]).filter(([b]) => b).map(([b, about]) => {
        const over = LAYERED.find((l) => l.id === (TOPIC_LINK[b.id] || b.id));
        return el("div", { class: "welcome-app" }, el("img", { class: "welcome-icon", src: ownIcon(b.id), alt: "" }),
          el("span", { class: "welcome-app-text" }, el("strong", {}, b.name), el("span", { class: "welcome-wrap" }, about), ...(over ? [welcomeChip(over)] : [])), welcomeOpenButton(b.name, b.open));
      })), ...(t.more ? [welcomeText(t.more)] : [])],
  }),
}));

// ------------------------------------------- adlerOS's apps over your apps

// Each one: what it adds with the app it sits on, and what it does without it.
const LAYERED = [
  {
    id: "music", name: "Music", icon: "music", open: () => openMusic(),
    adds: "what you play shows in Navidrome too, and in the Subsonic apps on your phone",
    alone: "plays your music folder on its own",
  },
  {
    id: "gallery", name: "Gallery", icon: "gallery", open: () => openGallery(),
    adds: "Immich's albums, people, places and map, memories, and search by what's in a photo",
    alone: "shows the photos in the Gallery folder, by month",
  },
  {
    id: "places", name: "Places", icon: "places", open: () => openPlaces(),
    adds: "where you've been, by day and by place, from the points your phone sends",
    alone: "has nothing to show",
  },
  {
    id: "documents", name: "Documents", icon: "documents", open: () => openDocuments(),
    adds: "Paperless's titles, tags and correspondents, search inside every page, and uploads to it",
    alone: "shows the files in the Documents folder (Paperless names them by number)",
  },
  {
    id: "calendar", name: "Calendar", icon: "calendar", open: () => openCalendar(),
    adds: "your calendars in their colors, by day, week or month; events dragged, made and edited there, so your phone has them too",
    alone: "keeps your calendars as files in your storage's Calendars folder",
  },
  {
    id: "contacts", name: "Contacts", icon: "contacts", open: () => openContacts(),
    adds: "your phone's address book, to look through and edit, the same as on your phone, and with Monica, your notes and all else you know about people",
    alone: "keeps people as files in your storage's Contacts folder, or shows Monica's if Monica is connected",
  },
  {
    id: "tasks", name: "Tasks", icon: "tasks", open: () => openTasks(),
    adds: "your projects as lists and boards, due dates, labels and repeats, the same as on your phone",
    alone: "keeps your tasks in adlerOS, and moves them to Vikunja once it's connected",
  },
  {
    id: "videos", name: "Videos", icon: "videos", open: () => openVideos(),
    adds: "Jellyfin's movies and series, with their posters, where you stopped, and what's next",
    alone: "plays the videos in Media/Documentaries, Movies, Shows and Videos in your storage",
  },
  {
    id: "iptv", name: "Live TV", icon: "iptv", open: () => openIptv(),
    adds: "ViniPlay's channels, what's on now and next, the TV guide for the week and recordings, which go on while adlerOS is closed",
    alone: "plays the channels of playlists you add, with no TV guide and no recordings",
  },
  {
    id: "books", name: "Books and Podcasts", icon: "books", open: () => openBooks(),
    adds: "your audiobooks, books and podcasts with their covers and chapters, and where you got to, the same as on your phone",
    alone: "reads and plays the books and podcasts in your storage's Media folder",
  },
  {
    id: "mail", name: "Mail", over: "your mail server", icon: "mail", open: () => openMail(),
    adds: "all your addresses in one place, to read, write, move and star, the same as on your phone",
    alone: "asks for your first account",
  },
  {
    id: "news", name: "News", icon: "news", open: () => openNews(),
    adds: "the sites you follow, with what's unread and starred, and the whole article to read quietly",
    alone: "fetches the sites you follow itself, and keeps the list as a file in your storage",
  },
  {
    id: "hass", name: "Home", icon: "hass", open: () => openHass(),
    adds: "your rooms and devices: lights, heating, locks, media, cameras and readings, with adding devices and automations in it",
    alone: "says how to connect it",
  },
];

// What to do on your phone, in this order: the app to get, and what to do in
// it. For what you have, with its address here (getting-started.js lists them too).
const PHONE = [
  { name: "Tailscale", about: "First of all, since everything else goes through it. Log in with the account this machine is on, and leave it on" },
  { name: "adlerOS", about: "Open this address in your browser, log in, and add it to the home screen from the share menu. It opens like an app then", url: () => location.origin },
  { name: "Immich", app: "immich", about: "Your photos back themselves up. Give it the server's address and log in, then pick the albums under Backup" },
  { name: "Dawarich", app: "dawarich", about: "It sends where you are, for Places and Trips. It wants the server's address and the API key from Dawarich's Account page. Allow it your location always" },
  { name: "Bitwarden", app: "vaultwarden", about: "Your passwords. On its login page, choose Self-hosted and give the address" },
  { name: "Your calendars and contacts", app: "radicale", about: "On an iPhone, add a CalDAV and a CardDAV account in the settings. On Android, get DAVx5. Both want the address and your Radicale login" },
  { name: "Home Assistant", app: "home-assistant", about: "The house's own app, which also tells it when you're home. Give it the address" },
  { name: "Audiobookshelf", app: "audiobookshelf", about: "Books and podcasts to take along. You go on here where you stopped there" },
  { name: "A Subsonic app", app: "navidrome", about: "Your music offline, from Navidrome. Symfonium or Substreamer are two of many. It wants the address and your login" },
  { name: "Jellyfin", app: "jellyfin", about: "Films and shows, also to a TV. Give it the server's address" },
];
const phoneSteps = () => PHONE.map((p) => ({ ...p, url: p.app ? serviceApp(p.app)?.url : p.url?.() || "" })).filter((p) => !p.app || p.url);
const welcomePhone = {
  chapter: "The apps",
  view: () => ({
    title: "What to do on your phone",
    body: [welcomeText("Get these from your phone's app store, in this order. adlerOS itself is a page and needs none of them, but they work in the background, which a page can't."),
      el("ol", { class: "welcome-phone" }, ...phoneSteps().map((p) => el("li", {}, el("strong", {}, p.name), el("span", {}, `${p.about}.`), ...(p.url ? [el("code", {}, p.url)] : []))))],
  }),
};

// What each one sits on: catalog/built-on.tsv says, through state.builtOn.
for (const l of LAYERED) {
  Object.defineProperty(l, "apps", { get: () => (state.builtOn[l.id] || []).map((a) => a.id) });
  Object.defineProperty(l, "takes", { get: () => state.builtOn[l.id]?.[0].takes }); // a key, a token or your login
  Object.defineProperty(l, "address", { get: () => state.builtOn[l.id]?.[0].address });
  if (!l.over) Object.defineProperty(l, "over", { get: () => state.builtOn[l.id]?.[0].name || "its app" });
}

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
  const asked = {
    music: ask("/api/music/navidrome"), gallery: ask("/api/gallery/status"), documents: ask("/api/paperless/status"), calendar: ask("/api/calendar/status"), contacts: ask("/api/contacts/cards-status"),
    tasks: ask("/api/tasks/status"), videos: ask("/api/videos/status"), iptv: ask("/api/iptv/viniplay"), books: ask("/api/books/status"), places: ask("/api/places/status"),
    mail: ask("/api/mail/accounts").then((st) => (st.error ? st : { ok: Boolean(st.accounts?.length) })), news: works("/api/news/status", "/api/news/feeds"), hass: works("/api/hass/status", "/api/hass/home"),
  };
  welcome.links = Promise.all(Object.entries(asked).map(async ([id, st]) => [id, await st])).then(Object.fromEntries);
  return welcome.links;
}

// The answers that mean it isn't there or has none yet.
const WELCOME_ABSENT = ["noapp", "noimmich", "nopaperless", "novikunja", "nojellyfin", "noabs", "noserver"], WELCOME_BARE = ["nokey", "notoken", "nologin"];

// Where one stands: connected, or the step it's at (0 install the app, 1 make
// your account and a key, 2 a key it refused, 3 not answering).
function layeredState(l, st) {
  const takes = l.takes, absent = { at: 0, label: `No ${l.over}` }, bare = { at: 1, label: takes === "login" ? "Needs your login" : `Needs a ${takes}` }, silent = { at: 3, label: "Not answering" };
  if (st.ok) return { ok: true, label: "Connected" };
  if (l.id === "mail") return st.error ? silent : { at: 1, label: "Needs an account" };
  if (st.error === "refused") return { at: 2, label: `${takes[0].toUpperCase()}${takes.slice(1)} refused` };
  if (WELCOME_ABSENT.includes(st.error)) return absent;
  if (WELCOME_BARE.includes(st.error)) return bare;
  if (st.error === "nocalendars") return { at: 3, label: "No calendars" };
  if (st.error === "nobook") return { at: 3, label: "No address book" };
  if (l.id === "news" || l.id === "hass") return st.error ? silent : st.found ? bare : absent;
  if (st.configured) return silent;
  if (l.id === "music") return serviceApp(...l.apps) ? bare : absent;
  return l.id === "tasks" || l.id === "calendar" ? bare : silent;
}

function welcomeChip(l) {
  const chip = el("span", { class: "welcome-state" }, "Asking…");
  welcomeLinks().then((links) => {
    const s = layeredState(l, links[l.id]);
    chip.textContent = s.ok ? `Connected to ${l.over}` : s.label;
    chip.classList.toggle("ok", Boolean(s.ok));
  });
  return chip;
}

// How each one connects, from where it is now.
function welcomeHow(l, s, st) {
  const perms = (st.permissions || []).map((p) => el("code", {}, p));
  const file = settingsFile();
  const own = ["news", "hass"].includes(l.id); // the address can go in the app's own window
  const install = own ? `Install ${l.over} from the App Store. If it runs elsewhere, give its address in ${l.name}, with the ${l.id === "news" ? "key" : "token"}.` : `Install ${l.over} ${storeHas(l.apps[0]) ? "(the App Store has it)" : "and import it in the App Store"}, or if it runs elsewhere, put its address in ${file} as ${l.address}=…${l.id === "calendar" ? " (any CalDAV server's)" : l.id === "contacts" ? " (any CardDAV server's)" : ""}`;
  // A homelab's install.sh makes Paperless's admin itself.
  const account = state.mode !== "standalone" && l.id === "documents"
    ? "Log in to Paperless as admin: install.sh made the account, with the password PAPERLESS_ADMIN_PASSWORD in containers/productivity/paperless-ngx/.env."
    : l.id === "calendar" ? `Have a login for ${l.over}, and a calendar in it (your phone's calendar app can make one).`
      : l.id === "contacts" ? `Have a login for ${l.over}, and an address book in it (your phone's contacts app can make one).`
      : l.id === "videos" ? "Open Jellyfin and finish its wizard (that's your admin account), with a library on your videos' folder."
        : l.id === "iptv" ? "Open ViniPlay and make your account, with a password you use nowhere else. Then connect it in Live TV, and add your playlist and a TV guide there."
        : l.id === "books" ? "Open Audiobookshelf, make your account, and give it a library on each folder: audiobooks, podcasts (a podcast library), books."
          : l.id === "mail" ? "Have your address and its password at hand. iCloud and Gmail want an app password, made on their site."
            : l.id === "places" ? "Open Dawarich and make your account. Then install its app on your phone and give it Dawarich's address and your key."
            : l.id === "news" ? `Log in to Miniflux. From the App Store it's admin, with the password ${state.mode === "standalone" ? "ADMIN_PASSWORD" : "MINIFLUX_ADMIN_PASSWORD"} in its .env.`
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
    iptv: ["Give Live TV your ViniPlay login: Connect ViniPlay, on its TV guide page."],
    books: ["In Audiobookshelf: Settings → API Keys → Add API Key (any name, your user, no expiry).", "Paste it in Books or Podcasts (Connect Audiobookshelf): one key does both."],
    mail: ["Add the account in Mail, which knows the servers of iCloud, Gmail, Fastmail and Purelymail. For another, give its IMAP server too. Add as many as you like."],
    places: ["In Dawarich: Account, where your API key is.", "Paste it in Places: Connect Dawarich."],
    news: ["In Miniflux: Settings → API Keys → Create a new API key.", "Paste it in News: Connect Miniflux."],
    hass: ["In Home Assistant: your name at the bottom left → Security → Create token. An administrator's shows your rooms too.", "Paste it in Home: Connect Home Assistant."],
  }[l.id];
  const steps = s.at === 0 ? [install, account, ...key]
    : s.at === 1 ? [account, ...key]
      : s.at === 2 ? [`${l.over} doesn't know the ${["music", "calendar", "contacts", "iptv"].includes(l.id) ? "login" : ["gallery", "videos", "books", "news", "places"].includes(l.id) ? "key" : "token"}${["videos", "books", "news", "hass", "places", "iptv"].includes(l.id) ? " adlerOS has" : ` in ${file}`} (deleted, or mistyped). Make a new one:`, ...key]
        : st.error === "nobook" ? [`${l.over} answered, but has no address book for that login. Make one (your phone's contacts app can), or set CARDDAV_URL.`]
        : st.error === "nocalendars" ? [`${l.over} answered at ${st.url}, but has no calendars for that login. Make one (your phone's calendar app can), or check CALDAV_URL.`]
          : l.id === "mail" ? ["Mail couldn't look at your accounts just now. Try Check again."]
            : [`${l.over} isn't answering${st.url ? ` at ${st.url}` : ""}. Is it running? The App Store starts it.`];
  const items = [];
  for (const step of steps) {
    if (typeof step === "string") items.push(el("li", {}, step));
    else items[items.length - 1].append(step); // the permissions, under their line
  }
  return el("details", { class: "welcome-how" },
    el("summary", {}, el("img", { class: "welcome-icon", src: ownIcon(l.icon), alt: "" }), el("span", { class: "welcome-app-text" }, el("strong", {}, `${l.name}, on ${l.over}`)), el("span", { class: "welcome-state" }, s.label)),
    el("p", { class: "welcome-alone" }, `Shows ${l.adds}. Without it, ${l.name} ${l.id === "books" ? l.alone.replace("reads and plays", "read and play") : l.alone}.`),
    el("ol", { class: "welcome-steps" }, ...items),
    welcomeOpenButton(l.name, l.open, `Open ${l.name}`));
}

const welcomeConnect = {
  chapter: "Set it up",
  view() {
    const box = el("div", { class: "welcome-apps welcome-hows" }, el("p", { class: "welcome-status" }, "Asking them…"));
    const again = el("button", { type: "button", class: "button-secondary" }, "Check again");
    again.addEventListener("click", () => { welcomeLinks(true); renderWelcome(); });
    welcomeLinks().then((links) => {
      const states = LAYERED.map((l) => [l, layeredState(l, links[l.id]), links[l.id]]);
      const done = states.filter(([, s]) => s.ok).map(([l]) => l.name), todo = states.filter(([, s]) => !s.ok);
      // Gallery connected, but its map has no key: that one step on its own.
      const map = links.gallery?.ok && !links.gallery.mapKey
        ? [el("details", { class: "welcome-how" }, el("summary", {}, el("img", { class: "welcome-icon", src: ownIcon("gallery"), alt: "" }), el("span", { class: "welcome-app-text" }, el("strong", {}, "Gallery's map")), el("span", { class: "welcome-state" }, "Needs a key")), el("ol", { class: "welcome-steps" }, el("li", {}, welcomeMapKey())))]
        : [];
      box.replaceChildren(
        ...(done.length ? [el("p", { class: "welcome-done" }, todo.length ? `Connected already: ${new Intl.ListFormat("en").format(done)}.` : "All of them are connected. There's nothing to do here.")] : []),
        ...todo.map(([l, s, st]) => welcomeHow(l, s, st)), ...map);
    });
    return {
      title: "Connect your apps",
      body: [
        welcomeText("Many of adlerOS's apps show what's in an app you run, like Music with Navidrome. Your data stays in that app, with its own accounts, and what you do here happens there too. Click one to see how to connect it. You can do this any time, and Settings → Connections has the list."),
        welcomeText("adlerOS runs without them, but installing the ones below is strongly recommended. They're where most of what it does comes from, so to use adlerOS properly you pretty much need them."),
        box,
        el("details", { class: "welcome-fold" }, el("summary", {}, "Let the installer do some of it"), welcomeText(state.mode === "standalone"
          ? "Run ./install.sh --connect in adlerOS's folder, in a terminal. It connects Music, Gallery and Documents with your login, and makes the admin where one has none yet."
          : "Run ./install.sh again in your homelab's folder, in a terminal. It connects Documents by itself, and Gallery and Music with your login, and makes their admin where they have none yet.")),
      ],
      extra: [again],
    };
  },
};

// Gallery's map: CARTO's tiles want a key.
function welcomeMapKey() {
  return `For Gallery's map: a free key from CARTO (carto.com/basemaps/apikey, emailed to you), in ${settingsFile()} as CARTO_API_KEY=…. Without it, the map says "API key required".`;
}
