// adlerOS's own apps, each once. Everything that lists them reads this: All
// apps, the home screen's pages, the dock and its menus, search, the welcome tour, TV
// and car mode, Your Time and the server (features/home.py). A new app is a
// line here, its icon as dock/<id>.svg, and its functions in a file of its own.
//
//   id        its name in the code, and its icon's
//   name      what it's called ("My Computer" has your name in it once you give one)
//   about     a line on what it is
//   keywords  what else finds it in search
//   open      the function that opens it. One named toggleMusic for openMusic is
//             what the dock uses; without one, the dock opens and hides its window
//   page      its page on the home screen, in this order (home/collections.js)
//   window    its window's id, if that isn't its own id
//   admin     only in admin mode
//   dock      false: not in a new install's dock (which has the rest, A to Z)
//   optional  one of the extras: not in that dock either, and the installer offers the
//             app under it without recommending it (catalog/built-on.tsv)
//
// The list is JSON, since the server reads this file too.
"use strict";

const OWN_APPS = [
  {"id": "files", "name": "My Computer", "about": "Your files: Desktop, User and Root", "keywords": "files folders storage documents upload download trash desktop mailbox root computer finder explorer", "open": "openFiles", "page": "adleros"},
  {"id": "app-store", "name": "App Store", "about": "Your apps, and more to install", "keywords": "app store apps containers docker start stop restart delete install import manage", "open": "openStore", "page": "adleros", "window": "store"},
  {"id": "settings", "name": "Settings", "about": "adlerOS and this machine", "keywords": "settings preferences options configure", "open": "openSettings", "page": "adleros"},
  {"id": "live-usage", "name": "Live Usage", "about": "CPU, memory, storage, temperature", "keywords": "live usage cpu memory ram storage disk temperature stats monitor", "open": "openUsage", "page": "adleros", "window": "usage", "dock": false},
  {"id": "terminal", "name": "Terminal", "about": "A shell on this machine (admin mode)", "keywords": "terminal shell console ssh bash command line admin", "open": "openTerminal", "page": "adleros", "admin": true, "dock": false},
  {"id": "music", "name": "Music", "about": "Your songs, albums, playlists and radio", "keywords": "music songs albums artists playlists radio player play listen lyrics spotify mp3", "open": "openMusic", "page": "adleros-watch"},
  {"id": "podcasts", "name": "Podcasts", "about": "Your audiobooks and podcasts, from Audiobookshelf", "keywords": "podcasts audiobooks listen episodes chapters audiobookshelf abs books", "open": "openPodcasts", "page": "adleros-watch"},
  {"id": "books", "name": "Books", "about": "Your PDFs and EPUBs, read like a book", "keywords": "books read reading pdf epub ebook library novel", "open": "openBooks", "page": "adleros-watch"},
  {"id": "videos", "name": "Videos", "about": "Films, shows and documentaries, from Jellyfin or your Media folders", "keywords": "videos films movies shows series tv documentaries episodes watch jellyfin", "open": "openVideos", "page": "adleros-watch"},
  {"id": "iptv", "name": "Live TV", "about": "TV channels with a guide and recordings, from ViniPlay or your playlists", "keywords": "live tv iptv channels television news sports m3u playlist watch stream guide epg program record recordings dvr viniplay", "open": "openIptv", "page": "adleros-watch"},
  {"id": "gallery", "name": "Gallery", "about": "Your photos and videos, from Immich", "keywords": "gallery photos pictures images videos albums people faces memories camera immich", "open": "openGallery", "page": "adleros-watch"},
  {"id": "today", "name": "Overview", "about": "Your day on one page, with your week, month and year, your time and your links", "keywords": "overview today day your day summary agenda morning brief dashboard now weather birthdays unread due", "open": "openToday", "page": "adleros-day"},
  {"id": "places", "name": "Places", "about": "Where you've been, by day and by place", "keywords": "places map location history timeline where been visits trips dawarich google maps gps", "open": "openPlaces", "page": "adleros-life"},
  {"id": "trips", "name": "Trips", "about": "Your trips and days out, with all your apps have from them", "keywords": "trips travel journeys holiday vacation days out ausflug flights packing itinerary trek airtrail", "open": "openTrips", "page": "adleros-life", "optional": true},
  {"id": "mood", "name": "Mood", "about": "How you are, and what you keep track of, with Nomie", "keywords": "mood feelings tracker track habits health sleep water energy stress anxiety nomie log quantified self", "open": "openMood", "page": "adleros-life", "optional": true},
  {"id": "recipes", "name": "Recipes", "about": "Your recipes, the week's meals and the shopping list, from Mealie", "keywords": "recipes cooking cook food meal plan dinner shopping list groceries ingredients kitchen mealie", "open": "openRecipes", "page": "adleros-life", "optional": true},
  {"id": "web", "name": "Web", "about": "Search the web and read what you find, with 4get", "keywords": "web search internet browser browse 4get images pictures videos news reader favourites bookmarks", "open": "openWeb", "page": "adleros-notes", "optional": true},
  {"id": "code", "name": "Code", "about": "Your repositories, issues and what happened lately, from Gitea", "keywords": "code git gitea forgejo repository repositories commits issues pull requests releases branches diff source programming", "open": "openCode", "page": "adleros-notes", "optional": true},
  {"id": "torrents", "name": "Torrents", "about": "Your downloads in qBittorrent, and adding new ones", "keywords": "torrents torrent downloads download magnet qbittorrent seeding peers bittorrent", "open": "openTorrents", "page": "adleros", "optional": true},
  {"id": "sync", "name": "Sync", "about": "Your folders on all your devices, kept the same by Syncthing", "keywords": "sync syncthing synchronize folders devices conflicts share backup copy peer versions", "open": "openSync", "page": "adleros", "optional": true},
  {"id": "ai", "name": "AI", "about": "Ask a model of yours about what's in your apps, and let it add things when you say yes", "keywords": "ai assistant chat model llm ollama openai anthropic claude gpt ask question bot", "open": "openAi", "page": "adleros-notes", "optional": true},
  {"id": "automations", "name": "Automations", "about": "When something happens in one app, do something in another", "keywords": "automations automation rules when if then trigger workflow shortcuts automatic routine", "open": "openAutomations", "page": "adleros", "optional": true},
  {"id": "chats", "name": "Chats", "about": "WhatsApp, Instagram, Telegram, Signal and Discord in one window, over Matrix", "keywords": "chats chat messages messenger whatsapp instagram telegram signal discord matrix element beeper dm texting groups", "open": "openChats", "page": "adleros-day", "optional": true},
  {"id": "mail", "name": "Mail", "about": "Your email accounts, from their own servers", "keywords": "mail email inbox messages letters imap purelymail icloud gmail", "open": "openMail", "page": "adleros-day"},
  {"id": "calendar", "name": "Calendar", "about": "Your calendars, from Radicale (CalDAV)", "keywords": "calendar events schedule agenda day week month meetings appointments radicale caldav", "open": "openCalendar", "page": "adleros-day"},
  {"id": "tasks", "name": "Tasks", "about": "Your to-dos, from Vikunja: lists and boards", "keywords": "tasks todo to-do list kanban board projects vikunja due reminders checklist lists", "open": "openTasks", "page": "adleros-day"},
  {"id": "clock", "name": "Clock", "about": "World clock, alarms, a stopwatch and timers", "keywords": "clock alarm alarms timer timers stopwatch world time zone wake up", "open": "openClock", "page": "adleros-day"},
  {"id": "calculator", "name": "Calculator", "about": "Basic, scientific and graphing", "keywords": "calculator calc maths math scientific graph casio fx-991ex fx-cg50 equation matrix", "open": "openCalculator", "page": "adleros-notes"},
  {"id": "voice-memos", "name": "Voice Memos", "about": "Recordings, kept as files in your storage", "keywords": "voice memos record recording recorder microphone audio dictaphone", "open": "openVoiceMemos", "page": "adleros-notes"},
  {"id": "phone", "name": "Phone", "about": "Call the people in your contacts, or a number", "keywords": "phone call dial keypad favorites recents number ring", "open": "openPhone", "page": "adleros-day"},
  {"id": "contacts", "name": "Contacts", "about": "The people in your address book", "keywords": "contacts people friends family address book phone email birthday crm monica", "open": "openContacts", "page": "adleros-day"},
  {"id": "news", "name": "News", "about": "The sites you follow, from Miniflux", "keywords": "news rss feeds feed reader articles miniflux blogs atom sites", "open": "openNews", "page": "adleros-day"},
  {"id": "hass", "name": "Home", "about": "Your rooms and devices, from Home Assistant", "keywords": "home smart assistant lights rooms devices heating switches sensors camera", "open": "openHass", "page": "adleros-life"},
  {"id": "luna", "name": "Luna", "about": "Your notes, in vaults (Obsidian's work too)", "keywords": "luna notes markdown md obsidian vault wiki journal daily graph", "open": "openLuna", "page": "adleros-notes"},
  {"id": "notepad", "name": "Notepad", "about": "Text files, one a window", "keywords": "notepad text editor edit write txt plain", "open": "openNotepad", "page": "adleros-notes", "dock": false},
  {"id": "documents", "name": "Documents", "about": "Your papers, from Paperless", "keywords": "documents papers paperless pdf scans letters bills invoices receipts contracts tags ocr", "open": "openDocuments", "page": "adleros-notes"},
  {"id": "journal", "name": "Journal", "about": "Your dated notes, a day at a time", "keywords": "journal diary dreams thoughts daily notes entry write day", "open": "openJournal", "page": "adleros-notes"}
];

// What a list of them needs: the name as it is now, and what opens it.
const BUILT_IN = OWN_APPS.map((a) => ({ ...a, get name() { return a.id === "files" ? computerName() : a.name; }, open: () => window[a.open]() }));
const ownApp = (id) => BUILT_IN.find((a) => a.id === id);
const ownWindow = (a) => a.window || a.id;
// A click in the dock: opens it, or hides it when it's in front.
function ownToggle(id) {
  if (id === "notepad") return openNotepad(); // one a window: a new one each time
  const a = OWN_APPS.find((x) => x.id === id), toggle = window[a.open.replace(/^open/, "toggle")];
  return toggle ? toggle() : toggleWindow(ownWindow(a), () => window[a.open]());
}
// Its icon: yours from the icons folder if there's one, else adlerOS's.
const ownIcon = (id) => `/api/dock-icon/${id}`;
