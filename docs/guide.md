# Using adlerOS

A tour of everything on the screen, and each of adlerOS's own
apps. Every part works with a mouse, a touch screen, or a keyboard alone
([docs/keyboard.md](keyboard.md)).

## How it fits

adlerOS sits on top of a homelab; it doesn't replace any of it. The base is
the homelab a person built: the containers and how they're set up, the
storage they keep their files in, the network between them, and each app
with its own accounts and data. That base is meant to just work, with
adlerOS running or not. adlerOS brings it under one roof: one place to open
your apps, start, stop and update them, see what they're doing, and work
from. You can live in it day to day, but nothing depends on it: stop it and
every app keeps running as it was.

**Your storage** is where that shows most. Next to the containers is the
folder they keep their files in: Immich's photos, Navidrome's music,
Paperless's documents, your notes, and the rest. On its own it's a folder
on a server, only really usable through File Browser or ssh. In adlerOS
it's a shared desktop and workspace: My Computer, the Desktop, Notepad and
Luna open and change it in place, and the apps that use it see the same
files.

**Music, Gallery and Documents** are a layer over Navidrome, Immich and
Paperless-ngx. They ask those apps through the apps' own APIs (with a login
or key you make in each) and show what they know the same way, in one
place. They don't replace the apps or change how they're set up: the photos
stay Immich's and the documents Paperless's, and what you do here (a play,
an upload) goes to the app as if you'd done it there. They need the apps
for the rich parts (albums, people, tags, search inside a document);
without one, each still shows the files themselves, and says what
connecting adds. **Open Immich** and **Open Paperless**, in their sides,
are a click away for the rest.

**Install them, if you can.** adlerOS runs without any of the apps its own sit on
(Navidrome, Immich, Paperless-ngx, Radicale, Vikunja, Jellyfin and the rest, all in
the [roadmap](roadmap.md)). But they're where most of what it does comes from, so to
use it properly you pretty much need them.

So: make your account in each app you install, as you would without
adlerOS, then give Music, Gallery and Documents the login or key they ask
for (each one's section below says how, and so does the welcome).

## Logging in

<!-- screenshot: the lock screen -->
![The lock screen](screenshots/lock.webp)

adlerOS asks for its password (`OS_PASSWORD` in `.env`, until you change it in
Settings) every time you open it: a new tab or window, the browser started
again. A reload of a tab you're in doesn't ask, and an open adlerOS keeps you
in; 15 minutes after you close the last one, the login is over. Too many
wrong tries locks that address out for a while. Log out from the desktop's right-click menu, or
Settings.

## The welcome

<!-- screenshot: the welcome asking where the compose folders are -->
![The welcome](screenshots/welcome.webp)

The first time anyone logs in, adlerOS welcomes you. The tour has three parts,
and the names at the top jump between them:

- **Set it up.** On its own, adlerOS asks **where your containers are**: the
  folders holding your compose files, one per line (filled in with what
  `install.sh` was told). **Look for apps** looks there while you watch, and only
  reads them. In a homelab it shows **the apps you can add** instead. Then
  **Connect your apps** lists the ones that aren't connected yet, like Music with
  Navidrome or Places with Dawarich. Click one for the steps from where it is, and
  for what it does meanwhile. **Check again** asks again. The installer can do some
  of it, in a terminal: `./install.sh --connect` in adlerOS's folder (in a homelab,
  `./install.sh` in the homelab's).
- **The apps.** Everything adlerOS brings, by what it's for: your day, notes and
  files, listening and watching, and the rest. Each has a line on what it does,
  whether it's connected, and a button to open it. **Back to the tour**, at the
  bottom of the screen, brings you back to the same page.
- **Look around.** Your apps, the dock, search, the bell, the five modes, and
  where to change how it looks, the keys and AI. **Open the checklist**, on the
  last page, is what to do next.

**Skip the tour** (or Escape) ends it. It doesn't come back by itself, but
**Settings → Welcome tour** (or Alt+Space "welcome") shows it again.

### Getting started, a checklist

**Open the checklist** at the end of the tour (or Alt+Space "getting started")
opens a note called **Getting started** in Luna, with things to try: desktop
mode, a setting, the App Store, importing your apps and connecting them, one
thing to do in every app, what to set up on your phone, and the other modes. Tick a
line and it's saved. Click a name and that app, setting or mode opens.

adlerOS writes the note once, from the apps you have and what's connected at
that moment. After that it's yours to change, and it's never written over. Move
it anywhere in your vault and adlerOS still finds it. Delete it, and you get a
new one the next time you ask. If you have no vault yet, a folder called
**Notes** in your storage becomes your first.

You can write such links in your own notes too: `[Music](adleros:music)`,
`[Wallpaper](adleros:settings/wallpaper)` or `[TV](adleros:mode/tv)`. They only
work in Luna.

## The desktop

<!-- screenshot: the desktop -->
![The desktop](screenshots/desktop.webp)

- **The search bar** searches the web: your own SearXNG or 4get if adlerOS
  finds one, else DuckDuckGo. Change where it goes in Settings → Web search,
  or have it open in [Web](#web).
- **Widgets:** up to three. Right-click the desktop (long-press on a phone) →
  **Edit widgets**, then tick the ones you want; they fill in from left to
  right in the order you pick them. Click a widget to open what it's about:
  the system ones open Live Usage, the apps ones the App Store, the backup one
  Settings.

  <!-- screenshot: the widget picker -->
  ![Edit widgets](screenshots/widgets-picker.webp)

- **Your apps**: adlerOS's own first, a page per topic: **adlerOS** (My
  Computer, the App Store, Settings, Live Usage, and the Terminal in admin
  mode), **Listen & Watch** (Music, Podcasts, Books, Videos, Live TV,
  Gallery), **Your Day** (Mail, News, Home, Calendar, Tasks, Clock,
  Calculator, Voice Memos, Phone, Contacts, Overview) and
  **Notes & Documents** (Luna, Notepad, Documents, Journal). Then one page per
  collection, its name above it.
  **Core** (DNS, your proxy, the VPN: what your network needs) is only there
  in admin mode; the App Store and search have it always. Swipe, use the
  dots under them, or the arrows at the sides to move between pages. An app
  that doesn't answer turns dim and says *Offline*. An app with no web page
  (a game server, a bot) opens its App Store card instead.
- **Opening an app** puts it in a window over the home screen, like the
  terminal's, with Reload, *Open in a new tab* and close at its top. An app
  that won't be shown inside another page opens in the App Store's Firefox
  instead, in its window here (started for it, if it's stopped); without
  Firefox, in a tab. If you'd rather
  have tabs (on this device): **Settings → Open apps → In a new tab**. Keep
  windows on a computer showing adlerOS full screen (a Raspberry Pi on a
  TV): there, a tab would open somewhere you can't see.
- **Over a window the dock steps aside**, so it doesn't cover the window's
  last lines (the terminal's prompt); bring the pointer to the bottom edge
  of the screen and it comes back, until you leave it.
- **Rearranging:** drag an app to a new place on its page. On a touch screen,
  long-press it and, without letting go, drag: the menu gives way and the
  apps start to wiggle; **Done** when you've finished. From the keyboard, its
  menu → **Rearrange apps**, then the arrow keys move it.
- **Folders,** like an iPhone's: drag an app onto another and hold a moment
  (the one under it grows), then let go: they're a folder. Drop more apps on
  it to add them. Tap it to open it; tap its name to rename it. Drag an app
  out past its edge to put it back on the page, or use its menu: **Remove
  from folder**. An app's menu also has **Add to a folder…** (a folder on its
  page, or a new one), and a folder's has **Rename…** and **Remove folder**
  (its apps stay). A folder belongs to its collection's page.
- **Collections are folders:** drag an app to the left or right edge and the
  page turns; drop it on another collection's page to move it there. Or
  right-click it → **Move to another collection…** (on an Extras app, **Put
  in a collection…**), which also lists the empty collections, and **Back
  to** where it came from. Only where adlerOS shows it changes: a core app
  stays core (admin mode to stop it) wherever you put it.
- **The bell**, top right: notifications (below).

## The dock

<!-- screenshot: the right-click menu on an app, with Keep in Dock -->
![An app's menu](screenshots/dock-menu.webp)

Like a Mac's. Pin any app: right-click it (long-press on a phone) → **Keep
in Dock**, on the page, on the desktop or in All apps, or drag it from All
apps onto the dock, where you drop it. Drag pinned apps to reorder them;
right-click → **Remove from Dock** to unpin. adlerOS's own are apps like any
other, pinned from the start (Remove from Dock takes one out; Keep in Dock
in All apps, or a drag from there, brings it back), and in All apps:

| | |
| --- | --- |
| **App Store** | Your apps and their containers; apps to install. |
| **Settings** | Your name, password, wallpaper, admin mode, the machine. |
| **Live Usage** | CPU, memory, storage and temperature, and every app's share. |
| **My Computer** | Your files ([below](#my-computer)). |
| **Terminal** | A shell on the machine, in admin mode ([below](#terminal)). |

After your pins come the windows that are open but not pinned, then a
divider and **All apps**: every app, A to Z, adlerOS's own first and then yours,
with a search box (type to narrow it down; Enter opens the first match). To leave
its button out, use Settings → Modes and windows → **Leave All apps out of the
dock**; the A key and search open it still. The dock holds 24 apps. Click a
pinned one whose window is open to put it away again. Put your own icon for
any of adlerOS's in `icons/` ([customizing](customizing.md#dock-icons)).

<!-- screenshot: the All apps drawer -->
![All apps](screenshots/all-apps.webp)

## Desktop mode

<!-- screenshot: desktop mode, My Computer and an app side by side, icons on the desktop -->
![Desktop mode](screenshots/desktop-mode.webp)

For a computer with a mouse: windows side by side, like any desktop. Switch it
on in **Settings → Modes and windows**, Alt+Space "desktop mode", or right-click the
desktop. It's kept in that browser only, so the TV can stay on the home screen
while the laptop uses desktop mode. It's for computers: a phone never has it
(held upright, it gets the iPhone-style layout instead), and a browser window
made phone-narrow leaves it until it's wide again.

- **The desktop** shows your Desktop folder (a homelab's `mailbox/`) as icons.
  Double-click one (Enter, or a tap) to open it; right-click for Copy, Copy
  location, Cut, Rename, Delete; right-click the desktop itself for New folder, New text
  file, Paste, Upload. Drag an icon (with a mouse, or a finger on a phone) to put it somewhere else on the desktop
  (each computer remembers where; one already there swaps places), onto a
  folder's icon to move it into that folder, or onto the My Computer window to move
  it to the folder that shows. Drop files from your computer on it to put
  them there.
- **Your folder**, named after you (Settings → Name), is always on the
  desktop: double-click it for User (your storage) in My Computer. It moves
  about like any icon but doesn't go.
- **Apps on the desktop:** right-click any app (in All apps, on the page, in
  the dock; adlerOS's own too) → **Add to desktop**. It's an icon there like
  the files: double-click to open it, drag it about, right-click →
  **Remove from desktop**.
- **Widgets on the desktop:** right-click the desktop → **Add widget…** and
  pick one (the same ones as the home screen's). It's three icons wide and a
  row and a half tall; drag it where you want it (icons make room), right-click it →
  **Remove widget**. One is only for the desktop: **Search the web**, the
  home screen's search bar itself, as wide and as tall (drag it by its
  edge or its magnifier; inside it, you type). Each computer
  keeps its own desktop: where things are, which apps and widgets. Files that arrive
  some other way (Syncthing) show up within 15 seconds.
- **Windows:** Settings, the App Store, Live Usage, My Computer and the Terminal
  open as windows you can have side by side. Drag one by its title bar; drag
  any edge to resize it; drag it to the left or right edge of the screen for
  that half, or to the top to fill the screen (or double-click its bar). The
  buttons on its bar minimize it to the dock, maximize it, and close it.
  Windows remember where you put them. They're glass over the desktop: the
  wallpaper behind them shows through, blurred, but never another window, so
  My Computer over the Terminal is just My Computer. How much shows is **Settings →
  Window transparency**, from 0.00 (solid) to 1.00, the same on the home
  screen; your apps' own pages stay solid. **Ctrl and + − 0** (or Ctrl and
  the wheel) zoom just the window you're in (Luna's text bigger, the rest
  as it was), each kind of window keeping its own; its bar shows it, and a
  click there puts it back ([keyboard](keyboard.md#zoom)). The
  Search pill sits at the top, level with the bell.
- **Your apps** open in windows of their own, if they allow it: adlerOS asks
  each app whether it may be shown inside another page, and opens the ones
  that say no in the App Store's Firefox, in its window (or, without it, in
  a tab). Ctrl+click opens any app in a tab. An app's window
  has Reload and *Open in a new tab* on its bar. The App Store's **Open**
  does the same as the app's icon.
- **The dock** shows what's open: a mark under pinned apps and adlerOS's own
  items with a window, and, after your pinned apps (like a Mac's), the windows
  that have no place in the dock otherwise (apps you haven't pinned, My Computer or
  the Terminal when they aren't). Click one to bring it forward, again to minimize it; right-click
  one whose window is open for **Close**.
- **Hide the dock** (Settings, each computer its own): the dock stays out
  of sight and windows get its room, maximized ones the whole height. Bring
  the pointer to the bottom edge of the screen and it comes back, until a
  moment after you leave it.
- **Tiling:** **Settings → Window layout → Tiling** (each computer its own)
  and windows share the screen, like Hyprland's: a new one takes half of the
  one in front, along its longer side, and closing one gives its space back.
  Drag a window by its bar onto another to swap them; Alt+V floats one (and
  back), Alt+U/P/I/O move the line it shares with its neighbour. Floating is
  the default.
- **Workspaces:** ten, Alt+1 to Alt+0; Alt+Shift and a number takes the
  window in front there. The windows slide over as you go. The dots in
  the menu bar are the ten of them: grey with nothing open, white with
  windows, the long one is where you are. Click one to go there. The desktop and its icons are the same on all of them.
- **Moving** is on the curves of a Hyprland config: windows glide to where
  they go, pop in and fade. Every Alt key is in [keyboard](keyboard.md#alt-keys).
- **More than one My Computer, Terminal or Notepad:** right-click it (in the dock,
  its icon there while one's open included, All apps, on the desktop, or its
  title bar) → **New window**, or Alt+E / Alt+Enter with one open. Each
  terminal has a shell of its own; each My Computer its own folder, and a
  file dragged from one onto another moves into that one's folder; each
  Notepad a page of its own.
- **Keys:** Ctrl+` goes to the next window, then the desktop; Ctrl+Shift+`
  goes back. On a title bar, `m` (or the Menu key) opens its menu: left or
  right half, maximize, minimize, close, or move and resize it with the
  arrow keys. See [keyboard](keyboard.md).

### Firefox

The App Store has **Firefox**: a real Firefox running on this machine, shown
in your browser. You browse from the machine (its network, its logins), from
any device, even a slow one. It's [linuxserver.io's
image](https://docs.linuxserver.io/images/docker-firefox/), so:

- It serves HTTPS with a certificate it makes itself: open it once in a tab
  and accept it.
- It needs a secure page around it, so it opens in a window only when adlerOS
  itself is on HTTPS, behind a reverse proxy, and Firefox has a proxy host of
  its own ([standalone](standalone.md#https-behind-a-reverse-proxy));
  otherwise in a tab.
- It's heavy: about 1 GB of memory and a good part of the CPU while it runs
  (a Raspberry Pi 4 manages, slowly for video). So **closing its window
  quits the browser** (its tabs go, the memory comes back); its container
  stays up, and opening Firefox or anything that goes through it starts the
  browser again, with just that page.
- Apps that won't be shown in a window of adlerOS's, and web searches, open
  in it: in the tab you're on, not a new one (adlerOS sets that in its
  profile's `user.js`).
- The certificate it makes itself isn't one a browser trusts inside a frame
  (you'd get a blank window), so give it a name of its own behind your
  reverse proxy (below) and **Look for new apps**.
- Anyone who can reach it can use it, so keep it on your own network or VPN,
  like adlerOS.

## TV mode

![TV mode](screenshots/modes/tv-home.webp)

After an Apple TV's, for a big screen with a remote, arrow keys, a mouse or a
finger. Pick it from any **Mode** menu, or in **Settings**. It's kept in that
browser only, so the TV can stay in it while your computer is on the desktop.

- The arrow keys move and Enter opens. **Back** (or Escape) goes back one step at
  a time, to where you were.
- adlerOS's own apps are big tiles, and the shelf above them shows what the
  selected one has for you. Below are the films, songs, podcasts and books you're in
  the middle of, your channels, photos from this day and what's coming up.
- Videos, Live TV, Music, Podcasts, Photos, Books and Calendar are drawn big, with
  tabs along the top.
- **Now Playing** fills the screen, with the lyrics, a bar to seek with and the song's
  heart.
- **Control Center**, under the time, has what's playing, the modes (that's the way
  out) and Settings.

## Car mode

![Car mode](screenshots/modes/car-home.webp)

For a phone on a mount, with nothing small to hit. Pick it from any **Mode** menu,
or in **Settings**.

- **What's playing** has large controls and a full screen player with lyrics. The
  time and your next event are beside it.
- **Navigate** hands the route to Google Maps: to Home, Work, a place you named, a
  recent one or what you type. Your places are the same on every device. An event's
  place opens there too.
- **Phone** has your favorites as faces, recents, contacts by letter and a keypad
  ([Phone](#phone)).
- Music, Podcasts, Calendar, Photos, Videos and Live TV are drawn big, after CarPlay.

## Search

<!-- screenshot: Alt+Space search -->
![Search](screenshots/search.webp)

**Alt+Space** (or `/`, or the Search pill) opens a search across your apps
(adlerOS's own and the installed ones, the list scrolls), every setting
("timezone", "back up"), what's inside your apps, and every file and
folder in your places by name: type
*never snitch* and the song in `Media/Music` is there, and opens in Music
(a folder in My Computer, a picture in the Viewer). Hidden files are left
out, and the list of files is made again every half hour and soon after
you change something in My Computer, so a file that just arrived some other
way (Syncthing) may take a while.

From two letters on it looks inside Contacts (names, numbers, addresses),
Calendar (what's coming up first, then the past), Tasks and Trips, and from
three in your notes' text, Places, Recipes, Documents, Code, Torrents and your
mail (Inbox, Sent and Archive of every account). Picking one opens that very
thing in its app. Mail
answers a moment later than the rest, since your mail servers do the
looking. An app that isn't set up is left out, and one that doesn't answer
says so.

The last result searches the web: in the
App Store's Firefox, in a window here, when you have it (a new tab of it);
otherwise a tab of your browser. The search bar and the desktop's search
widget do the same. Arrow keys pick, Enter opens.

## The App Store

<!-- screenshot: the App Store -->
![The App Store](screenshots/app-store.webp)

Every app on your desktop, by collection, with what its containers are doing:
*Running*, *Partly running (1 of 2)*, *Stopped*, *Restarting*, *Running,
unhealthy*, or *No containers*. Click the line under a card to see each
container. Agents with no page of their own (Beszel's agent) are only here,
under **In the background**: never on the home screen or in All apps. The
buttons:

| | |
| --- | --- |
| **Open** | Its web page, like its icon: in a window, or a tab if it won't be shown in one (Ctrl+click: a tab). |
| **Start** | Starts its containers (`docker compose up -d`). An app with a `pre-start.sh` that says "not yet" (Kiwix without an archive, say) says why. |
| **Stop** | Stops them; they stay, ready to start again. |
| **Restart** | Restarts them, or starts them if there are none. |
| **Update** | Pulls the newest images and recreates the containers on them; data stays. It's highlighted, and the card says *Update available*, when [Cup](https://github.com/sergi0g/cup) is installed and knows of a newer image. |
| **Logs** | The last few hundred lines its containers wrote. |
| **Delete** | Removes its containers and takes it off the desktop. Its data and compose files stay, so **Install** brings it back exactly as it was. Needs admin mode. |
| **Remove** | (An imported or found app, once deleted, under *Not installed*) forgets it altogether, without touching its containers or files. |

<!-- screenshot: an app's Logs window -->
![Logs](screenshots/app-logs.webp)

**Not installed**, below your apps, lists what you can install: apps from
adlerOS's store (standalone) or the homelab's catalog (homelab mode), and apps
you deleted. A card's *First time* note says what to do on first login.
Installing or deleting can take a minute or two; **Details** on the card shows
it working.

**Add a website…** makes any address an app: give it the address (the name
fills in from it) and a page on your home screen. It opens in a window like
the rest; a site that won't be shown inside another page (many big ones
refuse) opens in the Firefox app instead, if you have it, else in a tab.
It's an app in every other way too (the dock, the Desktop, search), with
its icon from dashboard-icons when there's one by its name, else the site's own (its
apple-touch-icon or favicon), else a letter.
Its App Store card says *Website*; **Remove** takes it away (the site isn't
touched). Nothing runs for it.

A few things need **admin mode** (Settings → Admin and terminal): deleting apps, and
stopping, restarting or updating core apps (DNS, your reverse proxy, the
password manager), since your network and logins depend on them. Without
it, their cards only offer Start and Logs.

### Importing apps adlerOS didn't find

**Import apps…** at the top of the App Store asks for a folder in your home
folder, then lists the compose files in it and two levels below. Tick the
ones to bring in and go through them one at a time, *File 2 of 5*:

<!-- screenshot: an import step -->
![Import, one file at a time](screenshots/import-file.webp)

- The compose file is on the left; its services on the right.
- **Tick each service that's an app of its own**, the one with a web page you
  open, and give it a name, an address (it suggests
  `http://<this machine>:<port>`) and an icon (`di:` and a name from
  [dashboard-icons](https://github.com/homarr-labs/dashboard-icons)). One file
  can hold several apps: tick them all.
- Every other service (a database, a cache) is **part of** one of them,
  guessed from `depends_on`; change it if the guess is wrong, or leave it out.

Nothing is copied or moved: adlerOS records where the file is and which
services are whose, then starts, stops and deletes only those. A known app
goes in its collection; anything else in Extras.

## Live Usage

<!-- screenshot: Live Usage -->
![Live Usage](screenshots/live-usage.webp)

CPU, memory, storage and temperature, each with a word for how it's doing
(*Normal*, *Busy*, *High*; for the temperature *Normal*, *Warm*, *Hot*), and charts of the last three minutes: hover one for
the value at any moment. Below, **By app**: every app's share of the CPU or
memory, busiest first, from `docker stats`. Apps with nothing running are at
the bottom; containers that aren't part of any app are a line of text.

## Notifications

<!-- screenshot: the notifications panel -->
![Notifications](screenshots/notifications.webp)

The bell, top right, collects what happened while you weren't looking, and new
ones pop up at the top right for a few seconds. Your apps tell you about:

| App | What |
|---|---|
| Calendar | an event 10 minutes before it starts (or before you have to leave, if it has travel time), and all-day ones in the morning |
| Tasks | a task when it's due, and each morning what's overdue and due today |
| Mail | new email in your inboxes |
| Contacts | birthdays, in the morning |
| Podcasts | new episodes in Audiobookshelf |
| Videos | new films and episodes in Jellyfin |
| News | a site you follow that stopped working |
| Sync | a folder that can't be synced, and a new device that asks |
| Home | smoke, gas, water, an alarm going off, and batteries running low |
| Temperature | this machine at 80 °C or more, once an hour at most |

Morning is from 8:00, in the time zone of the device you last used. More than
three new emails, episodes or films at once come as one notification. A danger
at home stays on the screen until you close it. **Settings**, **Notifications**
switches each app on or off and sets how long before an event.

adlerOS has to be open to show a pop-up. To get them while you're in another
tab or program, turn on **When adlerOS is in the background** on the
same page. That one is your browser's own, so it needs adlerOS on an https
address and open somewhere, and phones mostly don't allow it.

**By email**, a page inside that one, reaches you with adlerOS closed. It needs an account
in **Mail**, which it's sent from, and goes to that account's own address unless you give
another one. **From** has the account's aliases too, so these can have an address of their own. **Send a test** shows whether it arrives. Below it you choose which apps, and
**Only when adlerOS is closed** sends nothing while it's open on any device. What comes
within a few seconds is one email, and there are at most 20 an hour, with the rest together
in the next one. Smoke, gas, water and alarms don't wait for that. New email isn't on the
list, since your mail app already tells you.

And the machine itself:

- an app stopped answering (after two checks a minute apart), or came back;
- a backup, update, install or settings change finished, or anything failed;
- the disk is over 90% full (once a day), or the machine is over 80 °C (once
  an hour);
- Cup found more images with updates.

Opening the panel marks them read; click one to go where it's about.

## Settings

<!-- screenshot: Settings -->
![Settings](screenshots/settings.webp)

The pages are down the left, yours first, and the one you pick is on the
right. A line with a chevron opens a page inside it, and the button beside
that page's title goes back (so do the mouse's side buttons). In a narrow
window or on a phone you get the list first, then the page. The search box over the
list looks through all of them and says which page each setting is on.

- **You and this machine**, under your name: a picture of this device's screen
  in the mode it's in, the machine at a glance (its address, or in a homelab
  its domain and Tailscale address, uptime, apps) and its storage, memory, CPU
  and temperature. Your name, the password (other browsers are logged out when
  it changes), **Log out**, **Restart adlerOS** (adlerOS alone: your apps keep
  running, and the page reloads when it's back), **Restart** and **Shut down**
  for the machine, and the **Welcome tour**. **About this machine** has its
  processor, system and the rest.
- **Appearance:** the wallpaper, the glass effect and how much of the
  wallpaper shows through windows.
- **Modes and windows:** this device's mode, whether apps open in a window or
  a tab, and what desktop mode does with its windows, dock and menu bar.
- **Notifications:** which apps tell you things, **By email**, and while
  adlerOS is in the background.
- **Calendar and time:** birthdays in the calendar, when to leave, and
  Overview when you wake up.
- **Keyboard and search:** every shortcut, and where web searches go.
- **Connections:** the services adlerOS's own apps sit on, each with its state
  and a page that says how to connect it.
- **AI:** keys for AI apps, below.
- **Address and apps** (or **Homelab**): its address and compose folders, and
  *Look for new apps* (standalone); the domain, timezone, HTTPS and storage
  folder (homelab).
- **Updates** (or **Updates and backup**): the version you have, updating, and
  in a homelab a backup of every app.
- **Maintenance:** your homelab's maintenance scripts (backing up the
  containers or the Notes vault, updating and cleaning the system and the
  containers, or everything at once), once
  `install-maint.sh` has set them up. Each has **Start**, **Logs** and
  **Schedule**: every day, week (a day of it), month (a day of it; the 31st
  is a shorter month's last day) or year, at a time on the machine's clock.
  A schedule is set in admin mode and then runs as if you'd pressed Start,
  admin mode on or off. A time adlerOS missed (it was restarting, or another
  job was running) still runs within 3 hours; later than that it waits for
  the next one, and a notification says so.
- **Admin and terminal:** **Admin mode**, and the **Terminal** while it's on.

**Admin mode** is off until you switch it on, which asks for your password:

<!-- screenshot: the admin mode dialog -->
![Admin mode](screenshots/admin-mode.webp)

Only while it's on can you restart or shut down the machine, delete apps,
stop, restart or update core apps, or use the Terminal. adlerOS's server
checks it on every request, not just the buttons on the page. It's on in
that browser only (another device turns it on for itself) until you switch
it off or log out, or for 12 hours: then it switches itself off, and a
terminal you had keeps running for when it's back on.

**AI (MCP)**, on the AI page, makes a key that lets an AI app use your
calendar, notes, tasks and the rest, like one with a model on your own
computer. You pick the apps and whether it may change things. How to connect
one, and what it can never do, is in [AI (MCP)](mcp.md).

## My Computer

<!-- screenshot: My Computer, a folder of documents, the places down the side -->
![My Computer](screenshots/files.webp)

Your files, in a window: the dock, **All apps → My Computer**, Alt+Space "files",
or `f`. It starts in Root in admin mode, in User otherwise. Down the
side are three places, and the Trash:

| | | |
| --- | --- | --- |
| **Desktop** | `DESKTOP_DIR`; in a homelab, its `mailbox/` | Yours to change. In desktop mode, it's what the desktop shows. |
| **User** | `STORAGE_DIR`: photos, music, documents | Yours to change. |
| **Root** | `FILES_ROOT`; in a homelab, the homelab's own folder | Read-only: look around, copy things out. See below. Its own folders (backup, containers, dev, and mailbox and storage, which are the Desktop and User) are never deleted, renamed or moved, admin mode or not, and can't be picked with others. |

Nothing outside them is reachable, and a link that leads out of its place is
shown greyed out and won't open. Root's `mailbox/` and `storage/` are the
Desktop and User themselves: opening one takes you there.

- **Double-click** a folder to go in (a click picks it; on a touch screen a
  tap opens it; Enter too); the path at the top takes you back up, and the
  mouse's side buttons back and forward through where you've been. A text
  file opens in Notepad (a Markdown one in Luna's quick look); anything else that opens gets a window of its
  own, so the rest of adlerOS stays usable while it's open:
  - a **picture, video or PDF**: the **Viewer** (in desktop mode, drag and
    resize it like any window; over the home screen it floats over My Computer),
    a PDF in your browser's own PDF viewer;
  - a **song**: **Music** plays it, and an `.m3u8` (`.m3u`) playlist: its
    songs, in Music's queue;

  Anything else downloads.
- **Upload** with the button, or drop files onto the window; big files are
  fine. A file with a name that's taken gets a `(2)`.
- **Sort** by name, type or size, ascending (the default) or descending:
  the two buttons at the top. Folders come first either way. Each device
  keeps its choice.
- **New folder**, **New text file**, and per file (right-click, `m`, or its
  [keys](keyboard.md#in-my-computer)): Edit as text, Download, Copy, Cut, Rename,
  Delete, and **Copy location**: where it is on the machine
  (`/home/…/storage/Media/…`), for a terminal or ssh. A folder has
  **Download as zip**: it and everything in it, packed as it downloads (so
  even a big one starts at once, without the browser knowing how long it'll
  take). Links that lead out of their place and the Trash stay out; anything
  that can't be read is named in a note inside the zip.
- **Copy share link…** (right-click a file): a link anyone on your Tailscale
  can download it with, without adlerOS's password, for a day, a week or a
  month. It works on any of their devices, in any browser, which Taildrop
  ("Send to a device") can't do: Tailscale only sends to your own devices.
  **Stop sharing** (on a shared file) ends its links sooner; moving,
  renaming or deleting the file ends them too. See
  [security](security.md#share-links).
- **Drag** a file (with a mouse) onto a folder in the list, onto a place down
  the side, or onto the Trash; in desktop mode, onto the desktop or a folder
  on it. It moves there (from Root, where you can't change things, it's a
  copy).
- **Copy** or **Cut**, then go to another folder (in any place) and
  **Paste** (the button that appears, or Ctrl+V). Between places it's a real
  copy, so a big one shows its progress under the list and carries on while
  you do other things. Sorting the mailbox is this: cut on the Desktop, paste
  in User.
- **Delete** moves it to the **Trash** (a `.trash` folder at the top of its
  place; Root's go to User's), where **Restore** puts it back where it was.
  **Empty Trash** deletes for good.
- **Hidden files** (`.env`, `.gitignore`…) don't show. In admin mode, **Show
  hidden files** in the toolbar shows them (this browser remembers); with
  admin mode off they're hidden whatever it's set to.

**Root is your homelab's own folder**: compose files, `homelab.env`, your
apps' data. Changing it can stop your apps, so adlerOS doesn't, unless:

1. **admin mode** is on (Settings), and
2. the machine allows it: `ADLEROS_TERMINAL=on`, the same switch as the
   terminal, because it's the same kind of power, and
3. you say yes to a warning, once each time admin mode is on.

Then Root works like the other places (except uploads: upload to the Desktop,
then move it), and the helper on the machine makes each change, since adlerOS
itself only sees Root read-only. Git and the terminal are still the better
way to change a homelab.

<!-- screenshot: the text editor -->
![The editor](screenshots/editor.webp)

**The editor** opens text files up to 2 MB: notes, configs, compose files,
code. Ctrl+S (⌘S) saves; Tab indents. If something else changed the file
since you opened it, it asks before saving over it. Leaving with unsaved
changes asks first.

**Several at once**: drag a box across the list's empty part to pick the
files it touches, or Ctrl-click (⌘) to add one, Shift-click for everything
between. Delete, copy, cut, the right-click menu (Copy, Cut, Delete N
items) and dragging (into a folder, a place, the Trash, another window, the
desktop) are then for all of them. The desktop's icons are picked the same
way, and several dragged about the desktop move together.

## Notepad

Text files, one a window, like Windows': **All apps → Notepad**, or open a
text file in My Computer (its menu's **Open in Notepad** for any file).
**File**: New, Open…, Save (Ctrl+S), Save as… (Ctrl+Shift+S), Close;
**View**: word wrap. Open… and Save as… pick from your places. A file only
readable here (Root without admin mode) opens read-only: Save as… puts a
copy somewhere you can change. Closing one with changes asks first.

A **Markdown** file (`.md`) opened from My Computer or the desktop opens
the same way, as Luna's quick look: as it reads, edited where you click
(View → Live, as in Luna), its text (Source), how it reads (Read, or
Ctrl+E), or both side by side; for a quick note you'll throw away. Its
**File → Load vault** opens Luna with your vault instead (the file's own,
if it's in one); with changes it asks whether to save them first.

## Luna

![Luna](screenshots/apps/luna.webp)

Your notes, in **vaults**, Obsidian's way: a vault is a folder of Markdown
notes and their attachments, and an Obsidian vault works here as it is (and
back: Luna reads `.obsidian`'s settings and never writes them, so the
Obsidian on your laptop, through Syncthing, keeps its own). Open it from
All apps, the dock or the desktop; it opens your vault: the first is
`NOTES_DIR` in your storage (in a homelab, `Notes`), and the vault name at
the top left switches, **creates a vault**, or **opens a folder as a
vault**.

- **Files** down the side (right-click: new note or folder, rename, move,
  delete to the Trash; drag one onto a folder to move it), **search**
  (words, or `tag:#name`, `path:folder`) and **tags**.
- **Notes in tabs**: a click opens one in the tab you're on, Ctrl+click (or
  the middle button) in a new one. Over a note is the path to it, the vault
  first: click a folder in it to see what's in that folder (its folders,
  notes and files, to open, drag or right-click), and **↑** (or Backspace)
  goes up a folder; from a PDF or a picture, it goes back to the note it's
  from (the one you opened it from, else the one that links to it). The
  mouse's side buttons go back and forward through where the tab has been. It saves as you go. If Obsidian (or
  anything) changed the note meanwhile, you choose: keep yours, theirs, or
  both.
- **Live** (as Obsidian's Live Preview): the note as it reads, written in
  line by line. What's only there to make it look so stays out of sight
  but where the caret is: the `**` of the bold word it's in, a link's
  `[ ](address)` when it's on that link, a heading's `#` or a list's `-`
  on the caret's line; the rest of the line reads as it reads. A click on a
  link follows it; take the caret into it with the arrows to write in it. A task's box ticks
  with a click. What takes several lines (a table, code, a callout, the
  properties, a PDF or picture shown) reads as it reads until the caret
  goes in (a click on it, or the arrows), then shows its lines to write in.
  Move the mouse away and it all goes back to how it reads; the next key
  carries on where you were. A note opens with the caret in its name, and
  ↓ or Enter goes to its first line; ↑ there goes back to the name.
  Typing, Enter (a list goes on), Backspace, pasting, cutting and Ctrl+Z
  change the note's text exactly. Or **Source** (all of it as Markdown), **Read**, or
  **Both** side by side. Ctrl+E switches between reading and editing; a
  double-click in reading edits there.
- **What it reads**: headings, emphasis, ==highlights==, lists and tasks
  (tick them while reading), quotes and callouts (`> [!note]`, folding with
  `+`/`-`), code, tables, footnotes, `%%comments%%`, properties (the
  frontmatter), `#tags`, links both ways (`[text](path.md)` and
  `[[name]]`), and embeds: pictures, other notes (or a section), PDFs,
  video, songs and Bases. Pictures from the internet show (over https). A
  note's own HTML formats it too: `<u>`, `<span style="color: …">`, `<br>`,
  `<details>`, tables, `<div align="center">`, pictures and videos (the
  vault's, or a picture from the internet) and a video site's `<iframe>`.
  What could run or reach into adlerOS (scripts, forms, event handlers,
  styles that move things over the page) is left out.
- **Writing links**: `[[` offers the notes whose names match, and writes the
  link the way the vault says (`useMarkdownLinks`, `newLinkFormat`). A link
  to a note that isn't there yet makes it when you click it.
- **Right-click a note** (reading or writing it) for what you'd otherwise
  have to know how to write: **New page…**, **Attach a file…**, **Insert a
  picture…**, **Link to a note…**, **Table…**, **Checklist**, and
  **Insert…** (or Ctrl+/) for everything else, grouped and searched by
  name: headings, bold, italic, strikethrough, highlight, inline code and
  math, web links and pictures, footnotes, comments, tags, today's date and
  the time, bulleted, numbered and checklists, quotes, dividers, code and
  math blocks, and callouts of every kind (note, tip, warning, folding…).
  It goes where you right-clicked (picked text: bold, a link… around it);
  reading, the note opens there to be written. Shift and a right click: the
  browser's own menu (its spelling).
- **A PDF or a picture in the note itself**: right-click a link to one →
  **Show it in the note** (it becomes `![Name](…)`), or Insert → **Show a
  PDF or picture…** (from this device) or **Show a file from the vault…**.
  A PDF shows in a box you can scroll through, as tall as you drag its foot,
  with Open (it alone) and **Make it a link** (back as it was) on its bar;
  write under it (a checklist, the questions you're working through) and
  scroll on down to it. A picture shown: right-click it → Make it a link.
- **New page…** makes a page inside the one you're in: a folder beside
  the note, named as you type it (`Second Year`: `Second-Year/`), with a
  note named the same inside (`second-year.md`), its title at the top. The
  page you were on links to it, and it opens, ready for pages of its own;
  ↑ goes back.
- **Files dropped on a note** (a PDF, a picture, anything; several at
  once): they go into the vault's attachment folder (its settings say
  where: `files/`, at the top, in a vault set up that way), named the way
  a link likes (`Lab Sheet 2.pdf` is `lab-sheet-2.pdf`; one that's there
  already, `-2`), and the note gets a link to each, with its name: where
  the caret is while you're editing, else at the end, each on its own
  line, ending the way the note's lines do. A picture pasted in shows in
  the note.
- **Up** (the ↑ by the note's path, Alt+↑, or Backspace in a folder) goes
  to the folder note above: from `Uni/uni.md` to `Academics/academics.md`,
  from any other note in Uni to `uni.md`. A folder without a note of its
  own (named as it is) opens as a folder, as before.
- **Renaming or moving** a note or folder updates the links to it (and its
  own), as Obsidian's *Automatically update internal links* does; with that
  off, it asks. **Moving** one (a note, a folder, a PDF) to another folder
  takes its link along: the line for it on the old folder's own note goes,
  and the new folder's own note gets it, after the last link there. A link
  in a sentence stays where it is, updated, and so does the line if the new
  folder has no note of its own.
- **Focus mode** (a note's **…** menu): only the note, for reading on a
  small screen; the tabs, the path and the view buttons, the ribbon and the
  side panels go until you leave it (its corner button, or Escape).
- **On the right**: backlinks, outgoing links, the outline and the tags of
  the note you're on.
- **The graph** (Ctrl+G, or a note's menu for just its part of it), laid
  out as `graph.json` says, with its colour groups. **Bases** (`.base`
  files, or a `base` code block) show their table and card views.
- **Writing in a Base's table**: click a cell (or Enter on it) and type; a
  date has its picker, a box ticks, a list is its items with commas between.
  Enter or a click elsewhere keeps it, Tab keeps it and goes on to the next
  cell, Escape leaves it as it was. It goes into that note's own properties
  (Bases keep nothing themselves), and the rest of the note stays as it is.
  A row that no longer fits the view's filters leaves it. The note's name,
  what's the file's (its folder, when it changed) and formulas aren't
  written in; nor are cards.
- **In numbers**, the bars in the ribbon, counts the vault: notes, words, ticked
  items, tags, and what each Base's properties add up to.
- **Ctrl+O** finds (or makes) a note by name; the calendar button opens
  today's **daily note** (`daily-notes.json`'s folder, format and
  template), and a new one is linked on its folder's own note (`Diary`:
  `diary.md`), if there is one; a note's menu **inserts a template** (`templates.json`).

## Music

![Music](screenshots/apps/music.webp)

Your songs: `MUSIC_DIR` in your storage (`Media/Music` if it isn't set).
Open it from All apps, the dock, or Alt+Space "music". The first time, it
reads every song's tags (a few thousand take half a minute or so); after
that only what changed, so it opens straight away.

- **Home**: what you've played lately, stations for you, what you added
  lately, your playlists. **Recently played** is the albums, playlists and
  stations you started, newest first, then the albums of other songs you played;
  it's the same on every device, and on the TV and in the car. **Songs** (sort by title, artist, album, recently
  added, most played or length), **Albums**, **Artists** (their songs, their
  albums, and the albums they're on), **Favorites**, **Most played** (the
  hundred you play most, with how often), **Playlists**, and **Search**
  across them all.
- **The heart** beside a song (or on the player bar, or **L**, or its menu)
  makes it a favorite. Connected to Navidrome, favorites are its stars, both
  ways: one you star in its app or on your phone is a favorite here (within
  half a minute), and a heart here stars it there; one taken off on either
  side goes on the other too. Navidrome's plays count in Most played as
  well (every few minutes), wherever it has more than Music.
- A click picks a song; a double-click (or Enter, or a tap) plays it, with
  the rest of that list after it. Right-click for **Play next**, **Add to
  queue**, **Start radio**, **Add to playlist**, its album and artists, and
  where it is in My Computer.
- **Playlists** are the `.m3u8` (`.m3u`) files in your music folder, so
  spotdl's and other players' work here, and what you make here works
  there. Make one (New playlist), add songs (right-click, or drag a song
  onto a playlist in the side), drag them into a new order, rename it, or
  delete it (its file goes to the Trash; the songs stay).
- **Radio**: **your stations** from the internet first, then stations
  made from your own library. **Add stations…** takes a station's playlist
  file (.m3u, .m3u8, .pls, or Kodi's .strm; pick several at once) or the
  address of its stream; opening a .pls or .strm in My Computer adds it
  too, and plays it. They're kept on the server, for every device. A
  station plays through adlerOS (an http:// one plays on an https:// page;
  an address that's a playlist is followed to its stream), live: no
  dragging along it, not counted as a play. What's on now (most stations
  say) shows on the bar and the lock screen; next and previous go from one
  station to the next. Right-click one to rename or remove it. An HLS
  stream (.m3u8 of segments, like SRF's) plays too, through adlerOS: in
  the browser's own player where it has one, else with Live TV's; what's
  on now doesn't show for those. On the
  TV and in the car, Music's **Radio** tab has your stations and the
  library's; adding one is done here.
- The library's own stations: one from a song, an artist, an album, a
  playlist or a genre plays songs like it: the ones your playlists put
  together with it (Spotify's mixes, from spotdl, say a lot), the same
  artists, genres and years. They don't run out. **Your station** follows
  what you play most.
- **The player** along the bottom: shuffle, previous, play, next, repeat
  (all, then this song), where you are in the song, volume. **Up next**
  shows the queue: what you added (Play next goes first, Add to queue after
  what you added), then the rest; drag to reorder, or remove. **Lyrics**
  follow the song as it plays (an `.lrc` beside it, as spotdl makes them, or
  the song's own); a click on a line goes there. The **mini player** (the
  last button on the bar) is the cover, the line being sung, where you are
  in the song, the heart, shuffle, repeat and the volume, in the window as
  big as it was (a wide one puts the cover beside the rest; on a desktop
  with room, shuffle and repeat on the left of the buttons and the volume
  on the right, all in one row); the cover or Escape goes back. Behind it
  are the cover's colours, as a lava lamp; in desktop mode, the **glass**
  button (after shuffle and repeat, or in the top corner of a narrow
  window) shows the window's own glass instead, like every other window,
  with only the cover in colour (each device remembers). Podcasts' is the
  same, with its speed and sleep timer where shuffle and repeat are.
- Your keyboard's media keys work, and so does a phone's lock screen
  (previous and next song, play, and dragging along the song; next only when
  there's a song after this one). An iPhone shows either song buttons or
  ±10 seconds, never both; Music asks for the song buttons. The mouse's side buttons go back and forward
  through where you've been. Plays are counted (after half a
  minute), for Home, Your station and Most played. With `NAVIDROME_USER`
  and `NAVIDROME_PASSWORD` in the settings file, they go to Navidrome too
  (now playing, then played), when it plays the same music folder. Music
  needs nothing else: it plays your files on its own, and Home says
  whether it's connected to Navidrome (and how, if it isn't).
- Put away (another window over it, minimized), it keeps playing; closing it
  stops it, except on a phone, where it keeps playing like an iPhone's music
  (the lock screen, or Music again, pauses it). The queue and where you were in the song are kept on this
  device, for next time.

## Podcasts

Podcasts and audiobooks in one app: open it from All apps, the dock, or
Alt+Space "podcasts". It plays what's in your storage as it is, a folder a
book or a show in `Media/Audiobooks` and `Media/Podcasts`.

With **Audiobookshelf** it does more: your place is the same in
Audiobookshelf's own phone app, and you can subscribe to podcasts. Press
**Connect Audiobookshelf** at the bottom of the side and paste an API key
made there. `ABS_URL` in the settings file says where it runs, if adlerOS
doesn't find it.

- **Listen Now** has what you're in the middle of, new episodes, and what you
  played or added lately.
- **Find a podcast** by name to subscribe. Audiobookshelf gets its new
  episodes from then on, and the older ones you pick.
- The player goes back 15 seconds and on 30, plays from 0.5 to 3 times the
  speed, and shows the chapters. The **sleep timer** stops after some minutes
  or at the end of the chapter. Space plays and pauses.
- It's in the menu bar's Control Center and on your phone's lock screen. When
  it starts, Music stops, and the other way round.

## Books

The PDFs and EPUBs in `Media/Books`, and the ebooks in Audiobookshelf once
it's connected. `BOOKS_DIR` in the settings file is another folder.

- **Book** shows paper pages, two side by side where there's room. Turn one by
  its corner, by dragging it, or with the arrow keys. Home and End go to the
  first and last page.
- **Text** is the words alone, white on black, laid out for your screen, with
  letters as big as you like. For a PDF, adlerOS takes the words out once.
- The contents and the slider go anywhere in the book. Books in Arabic or
  Hebrew open and turn from right to left.
- Your place is kept on the server, so you go on from it on any device.

## Videos

Your films, series and documentaries. Without anything connected it plays the
video files in `Media/Documentaries`, `Media/Movies`, `Media/Shows` and
`Media/Videos`, where a folder of episodes is a series.

With **Jellyfin** it has the covers, the descriptions and your place in each,
the same as on your TV. Press **Connect Jellyfin** in the side. It wants an API
key from Jellyfin's Dashboard → API Keys.

- **Continue watching**, **Next up**, and what's new in each library.
- The next episode starts by itself. Right-click one to mark it watched or
  play it from the start.
- A file in a format your browser can't read needs Jellyfin, which converts
  it.

## Live TV

TV channels over the internet, with a TV guide and recordings. Those two come from
**ViniPlay**, which is in the App Store:

1. Install ViniPlay, open it and make your account. Take a password you use nowhere else,
   since ViniPlay keeps it readable.
2. In Live TV, open **TV guide** and press **Connect ViniPlay**. It wants the same login.
3. Under **Playlists**, add what your provider gave you: a **Playlist** address (M3U), or an
   **Xtream login**, which brings its guide. Then add a **TV guide**, an XMLTV address that
   providers often call EPG. If your playlist names one, Live TV offers it.

They're kept in ViniPlay, which reads them again every day. With a big guide the first time takes
a few minutes. A channel has programs when the guide calls it by the same ID as the playlist does.
iptv-org's free channels come without a guide.

Without ViniPlay, Live TV plays playlists of your own. The first time, it opens on
**Playlists**, where you add some: the address your provider gave you, an `.m3u` file in your
storage, or iptv-org's free channels, by country. Once ViniPlay is
connected, **Move them to ViniPlay** takes them there, and your favorites stay.

- Under each channel is what's on now. The one that plays also shows how far it is and what's next.
- **TV guide** has your favorites or all channels along the hours, today or a day of the coming
  week. Click a program to read what it is, watch it or record it. The search finds programs too.
- **Recordings** has what's recorded, what's being recorded and what will be. **Record** under
  a channel that plays also records it. ViniPlay does the recording, one at a time unless its
  settings say more, and starts a minute early and stops two minutes late.
  Set recordings here rather than in ViniPlay: its own can't record a channel whose address ends in
  `.m3u8`, and adlerOS gets around that. One that comes out under 2 MB, ViniPlay throws away.

- Pick a group down the side, or search. The star keeps a channel under
  **Favorites**.
- Up and Down (or Page Up and Page Down) change the channel within the list
  you're in. Escape stops it.
- The stream comes through adlerOS, so it plays on an https page too. Many
  free channels are only on some of the time, or only in their own country.

## Gallery

![Gallery](screenshots/apps/gallery.webp)

Your photos and videos as Immich has them: open it from All apps, the dock,
or Alt+Space "gallery". It needs a key from Immich (Immich → Account
Settings → API Keys → New API Key) that may read: `asset.read`,
`asset.view`, `asset.download`, `album.read`, `person.read`, `memory.read`,
`face.read` and `map.read`. Put it in the settings file as `IMMICH_API_KEY`.
For a photo's menu to change things too, give it `asset.update`,
`asset.delete`, `albumAsset.create` and `album.create` as well.

Until then (or while Immich isn't answering), Gallery shows **the photos
themselves**: the ones in your Gallery folder (`GALLERY_DIR` in your
storage, `Gallery` if it isn't set; Immich's library, if that's what's
there), by month, dated by the day folder Immich put them in or else the
file's date. A photo's tile is the small picture the camera saved in it, or
the photo itself; HEIC photos and videos are tiles with their name. A click
opens one (a browser that can't show HEIC offers the download), the arrows
go through the rest, and **i** shows the file. Albums, people, places, the
map, memories and search are what Immich knows, so they wait for it, each
saying how to connect; a note above the photos says what connecting adds.

- **Photos**: the whole timeline, newest first, by month and then day, in
  rows that fill the width; **On this day** above it. Months are fetched as
  you come to them and let go when you're far past, so even tens of
  thousands scroll lightly.
- **Albums** (each downloads as a zip, in parts if it's big), **People**
  (the ones you've named first; the rest a click away), **Places** (the
  towns and cities they were taken in), **Favorites**, and **Search**:
  Immich's own, by what's in the photo ("beach at sunset", "a red car").
- **Map**: where they were taken, in clusters with how many; a click shows
  a cluster's photos beside the map, a double click (or the wheel, or two
  fingers) zooms, a drag moves it. The map itself is OpenStreetMap's, drawn
  by CARTO: they see which part of the world you look at (not your
  photos).
- A photo opens big, in a window of its own (a video plays): move it, resize it or tile it like any, and the photo is fitted inside it, never bigger; Gallery stays as it was behind it. The arrows, or a swipe, go through the
  rest, past a month's end too; **i** shows what Immich knows (when, the
  file, the camera and its settings, where, who's in it, its albums), with
  each face boxed on the photo (pointing at a name lights its face up),
  and the download button gets the original. Escape, or a swipe down, closes it.
- **Right-click a photo** (in the grid, or open): Download, Favorite,
  Archive, Add to an album… (or a new one), Move to Trash (Immich keeps it
  30 days). The link button, open, shows where it is in Photos.
- **On this day** goes through a year's photos with the arrows (or a
  swipe), then on into the next year's; a bar over the photo has a part
  for each, lit up to the one you're on.
- The mouse's side buttons go back and forward (in a photo: the one before
  and after). **Open Immich** in the side opens Immich itself, for
  anything Gallery doesn't do (uploading, sharing, editing).

## Documents

![Documents](screenshots/apps/documents.webp)

Your papers as Paperless-ngx has them: open it from All apps, the dock, or
Alt+Space "documents". The files in your storage are only numbers
(`0000001.pdf`); their titles, correspondents, types, tags, dates and the
words Paperless read in them are in Paperless, so Documents asks it, with a
token (in Paperless: your name → My Profile → API Auth Token) in the
settings file as `PAPERLESS_TOKEN`. Paperless has to be running.

Until then, Documents shows **the files themselves**: Paperless's originals
in your Documents folder (`DOCUMENTS_DIR` in your storage, `Documents` if
it isn't set), as Document 1, 2… by their numbers, with Paperless's own
thumbnails, opening as the searchable PDF it made of them when there is
one; in any other folder, every document in it. Find them by name, and sort
by newest, oldest or name. Tags, correspondents, types, the inbox, search
inside them and adding documents are Paperless's, so they wait for it;
**Connect Paperless** in the side says how.

- **All documents**, newest first (or oldest, recently added, by title or
  correspondent), as a grid of their first pages or as rows; the **Inbox**,
  and your **tags**, **correspondents** and **types** down the side, each
  with how many.
- **Search** finds a document by what it says (Paperless's own search of
  the text it read), each match with where it matched.
- A document opens with its preview (the PDF Paperless made of it) beside
  what Paperless knows: who it's from, its type and tags (a click shows the
  rest like it), when it's dated and was added, its pages and file, its
  notes, and the text it read. **Download** gets the original.
- **Add documents** (or drop files on the window): they go to Paperless,
  which reads them (and tags them by its rules); they're there in a minute
  or so. **Open Paperless** for the rest (workflows, new tags).
- **Right-click** a document (or press **More** on its page) to rename it,
  change its date, tags, type or who it's from, download it or delete it.
  The change is made in Paperless itself. Right-click a tag, correspondent or
  type in the side to rename or remove it, and anywhere else to add documents,
  sort them, or switch between the grid and the list.
- **Delete** (also with the Delete key) puts a document in Paperless's trash.
  **Deleted** in the side has them, to put back or to delete for good.
  Paperless empties it after 30 days, unless you set it otherwise.
- Without Paperless, the same menu renames a file or puts it in the Trash. The
  files Paperless keeps can't be changed that way, only through Paperless.

## Calendar

![Calendar](screenshots/apps/calendar.webp)

Open it from All apps, the dock, or Alt+Space "calendar". It works on its own,
or over Radicale or any other CalDAV server, which your phone can use too.

- **On its own**, your calendars are files in the `Calendars` folder of your
  storage. Each folder in it is a calendar and each event an `.ics` file. An
  `.ics` file you exported from another calendar and put there shows up as a
  calendar too. `CALENDARS_DIR` in the settings file is another folder.
- **With a server**, what you change here is changed there, so your phone's
  calendar has it too, and what your phone changes shows up here within a
  minute. Put your login in the settings file as `CALDAV_USER` and
  `CALDAV_PASSWORD`, and `CALDAV_URL` if it isn't Radicale at this machine's
  address. Calendar then shows the server's calendars and leaves the files in
  `Calendars` as they are. It doesn't copy them over.

- **Day**, **Week** (a computer's first) and **Month** (a phone's): all-day
  events and anything a day long or more as bars across their days, the
  rest in their hours, side by side where they overlap, with a line at now.
- Every repeat worked out, as your calendar app made it: weekly on some
  days, the second Tuesday, the last workday of the month, yearly; with the
  ones you skipped, moved or changed. Times are yours (your browser's time
  zone); an event made in another zone says its time there too.
- Click an event for its details: when, its calendar, where, its link and
  notes.
- Your **calendars** down the side, in their colors: a click hides one (or
  shows it again), remembered. A month above them picks a day.
- On a phone, the month is dots under the days, and the day you tap has
  its events under it. Swipe across for the next or the one before.

**Birthdays** from your address book are all-day events here, in a calendar of
their own on the server, so your phone has them too. adlerOS makes it even
with your contacts once a day: a new or changed birthday turns up by the next
day, and a removed one goes. Change them in Contacts, because a change made to
the event itself is undone the next day. **Settings**, **Birthdays in the
calendar** switches it off, which takes them out again. Events of your own in
that calendar are left alone.

**Changing them:**

- **Drag** an event up or down for another time, sideways for another day
  (15 minutes at a time); drag its foot for how long it is. All-day ones
  (and a month's) drag to another day. With a finger: hold it a moment,
  then drag.
- **A new one**: drag across free hours, double-click a free hour (or a
  month's day, for an all-day one), the **+** at the top, or N.
- **Right-click** an event (or its details' **Edit**) for the editor: its
  name, place, all day or not, when it starts and ends, **travel time**,
  how it **repeats**, its calendar and notes. **Delete** there, in its
  details, or with Delete.
- **Travel time** (Wegzeit, on a German iPhone) is the time it takes to
  get there: blocked out before the event, drawn as a striped band above
  it, so nothing gets put in the way. It's written the way Apple's
  Calendar keeps it, so your iPhone shows it too (and reminds you when to
  leave, if you let it).
- **Repeat**: never, every day, week, 2 weeks, month or year, or
  **Custom**: daily, weekly (which days of the week), monthly (which days
  of the month, or "on the second Tuesday", "the last weekday"…) or yearly
  (which months, on the day or "on the first Sunday"), every so many days,
  weeks, months or years; it says it back in words. **End repeat**: never,
  on a day, or after so many times.
- A repeating event asks what a change (or a delete) is for: **only this
  one**, **this and the ones after**, or **all of them**. Moving all of
  them moves the whole series (its skipped and changed ones with it).
- A change goes to the server only if nobody changed that event meanwhile
  (on your phone, say); if they did, it says so and shows it as it is now.
- **Time for tasks**: what's due is listed beside the calendar. Drag a task onto
  free hours to give it a time. Ticking it off in either place does both.
- **Get ready**, on an event's details, puts its notes, files, tasks and your
  last voice memo about it on one page.
- **When to leave**, for an event with an address, once you choose car, bike or
  foot in Settings.

## Overview

Your day on one page: open it from All apps, the dock, or Alt+Space "today".
Its tabs are your day, week, month and year, this day in other years, your time, and your [links](#links).
There's nothing to set up. Each part comes from the app it's named after, and
an app you haven't connected isn't there.

- **Calendar**: the rest of today, then tomorrow.
- **Tasks**: what's due today and what's late. The circle ticks one off.
- **Birthdays** in the next seven days, from Contacts.
- **Reminders** about people in the next seven days, with Monica.
- **Mail**: the newest unread in every account's inbox.
- **Journal**: starts today's entry, or goes on with it. Overview only knows that
  there is one, and never shows what it says.
- **Home**: doors and windows left open, warnings, and how many lights are on.
  The weather at the top is Home Assistant's.
- **Calculator** and **Voice Memos**: what you worked out and the memos you made
  today, once there are some.
- **News**: the newest unread articles.
- **On this day**: your photos from this day in other years, from Immich.
- **Go on with**: the films, podcasts and books you're in the middle of.

An event that's on several times is one line, with how often and when.

Click a line to open that very thing, or a part's name for its app. It looks
again every five minutes while it's open, or with the round arrow.

**Your Week** is the week you're in: what it was so far, what's coming, and the
tasks that have no time yet. A notification offers it on Sunday evening.
**Your Month** shows a month from its first day to its last, so you can see what
it holds before it starts. The arrows go to the months ahead. An event that's on
three times or more is under *What repeats*, once. The rest is listed week by
week, with what's due and birthdays. A click on a day opens it in Calendar.

**Your Year** is a whole year on one page: twelve small months, stronger on the days
with more in them, the year in numbers, and each month by itself. The arrows go
to the years before. A click on a month opens it in Your Month.

**This Day** is what you were doing on this day in other years: last year, two years
ago, and on back to the first year your apps have. Each year has all of it, the photos,
where you were, what was on, what you finished, wrote, played and committed. The arrows go
to other days, and **Its week** takes the three days before and after too. Years further
down are asked as you get to them, and the ones with nothing are only named at the end.

**How it grew** there holds the years against each other: how many photos, how much music,
how many words in your journal, people, calls, places, days on trips, things finished, events
and commits, your mood on average and the rest your apps count, 25 numbers in all, in the
same month, season or year up to that day. A number shows once two years
have it, so this gets better the longer you use your apps. It's only counted, and nothing is
kept or sent anywhere.

**Wrapped**, a button in Your Year, looks back on that year as cards you tap through:
highlights, your music, photos, chapters (what you've linked things to),
entries from your journal, and each month by itself. A click opens the photo,
the entry or the day. It's offered in November, and searching for "wrapped"
opens it at any time.

Your most played song plays while its card is up, and so does each month's. The speaker between the arrows
silences that, and this browser remembers it. What you were playing in Music or
Podcasts waits and goes on after, your queue stays as it was, and the song isn't counted
as a play. The other cards are silent.

Its music comes from what you play here and from Navidrome's own log of what
was played, in any of its apps. adlerOS reads that log from Navidrome's
folder in the homelab and never writes to it. The log says when a song was
played and not for how long, so the hours are the songs' lengths, or the time
until the next one began.

Calculator has a page of its own: the ones you made most, the most of each kind
of calculator, the biggest number, a late one, and then every single one, on a
till receipt. Voice Memos, Live TV and Home have a card once there's something.

It counts what your notes keep track of too. There are three ways to write it:

- **A Base.** Its notes are counted with their properties: a status is split
  up, credits are added up, and grades or stars are averaged. With a date
  among the properties, or notes named by their day, only that year's count.
- **A value in the text:** `hours:: 3` on a line, or `[mood:: good]` inside
  one. It's a property like any other, for your Bases too.
- **A ticked item.** `- [x] Sent the form (closed 2026-12-30)` counts on the
  day in it, or else on the day the note is named by. The same item in
  several notes counts once. In a Base, `file.done` and `file.open` are how
  many a note has.

## Your Time

A tab of Overview (or search): how long each app is
in front of you, on all your devices together, for a **day, week, month or
year**. The arrows go back and forward, and a click on a column opens that day
or month. It says what stands out and offers one button for it, and a click on
an app gives it a daily limit. What it counts stays on your machine, and its
menu stops the counting or clears it. Overview shows today's, and Your Week,
Your Month and Your Year the time in theirs.

## That day

A photo, a recording, a paper, a day in Calendar, a journal entry and each time you
met someone have a line that opens what your other apps have from that day:
where you were, what was on, what you finished, listened to and used. It only
shows it; nothing is written into those apps. It stays open in an app once
you've opened it there.

## Mail

Your email, from the servers it's on: open it from All apps, the dock, or
Alt+Space "mail". Nothing is copied to this machine but the login; the mail
stays where it is, so your phone and Mail show the same.

**Adding an account**: pick where it is, then its address and password.

- **Purelymail**: your full address. With two-step login on, it wants an app
  password, made in Purelymail.
- **iCloud**: your main iCloud address and an **app-specific password**
  (account.apple.com → Sign-In and Security). Changing your Apple password
  ends those, so make a new one then.
- **Gmail** and **Fastmail** want an app password too. **Another server** is
  any other with IMAP over TLS: its name and port.

Add as many as you like; each is on its own down the side, with its folders
and how many messages are unread. **Accounts** changes a login or removes one
(its mail stays on its server).

- A message opens beside the list (in a narrow window or on a phone, in its
  place) and is marked read; **Mark unread** puts it back. New mail is looked
  for every minute and a half while the window's open, or with the round
  arrow.
- **Search** (Enter) looks through the folder you're in, inside the messages
  too: the server does it, so a big folder may take a moment.
- **Pictures from the internet** don't load by themselves, as they can tell
  the sender you opened it. **Load pictures** gets them, for that message.
- **Attachments** are at the top: a click downloads one.

**Writing**: **New message**, or the arrows on a message to **reply**, reply
to **all** or **forward** it (with its files; the × takes one out). It's
plain text, with the message you answer quoted under yours.

- Commas go between people. **Attach** adds files, or drop them on the page,
  up to 25 MB together (iCloud takes about 20). **Send**, or Ctrl+Enter.
- An answer goes from the address the message came to. For that to work with
  aliases, list them in **Accounts** → **Change**, where your name for what
  you send is too (without one, only the address shows).
- **Drafts**: what you write is saved in the account's own Drafts folder two
  or three seconds after you stop typing (a little later with big files), so
  it's there after a reload and in your other mail apps. The page says when
  it was last saved. **Later** closes the message and keeps it; open it from
  Drafts to go on. Sending it takes the draft away, and so does **Discard**.
- One message is open at a time: look around in Mail and **Your message**
  brings you back to it. Starting another puts the first in Drafts.
- An address that's only half typed isn't in the draft until it's whole.
- A copy goes in the account's Sent folder. If something goes wrong you're
  told whether it was sent, and what you wrote stays.

**Stars and pins**: the star and the pin are on a message under the mouse, in
its right-click menu and at the top of an open one.

- A **star** is kept by the mail server, so your other mail apps show it too.
- A **pin** keeps a message at the top of its folder. It's adlerOS's own, so
  only adlerOS shows it, and moving the message to another folder unpins it.

**Moving and deleting**: right-click a message in the list (or hold it, on a
phone whose browser does that) for **Move to**, **Delete** and mark read or
unread. An open message has the same as buttons at its top.

- With a mouse, **drag** a message from the list onto a folder at the side.
  Onto Trash deletes it, out of Trash brings it back.
- **Delete** moves it to the account's Trash. Deleting from Trash itself is
  for good, so it asks first.

## Tasks

![Tasks](screenshots/apps/tasks.webp)

Your to-dos as Vikunja has them: open it from All apps, the dock, or
Alt+Space "tasks". It needs a token from Vikunja (Settings → API Tokens →
Create a token, with tasks, projects and labels) in the settings file as
`VIKUNJA_TOKEN`, or your login as `VIKUNJA_USER` and `VIKUNJA_PASSWORD`;
`VIKUNJA_URL` if Vikunja isn't at this machine's address. What you do here
is done in Vikunja, so its app and the ones on your phone have it too.

Until then, Tasks keeps them **in adlerOS** (`data/tasks.json`), the same
way: an Inbox, your projects, their boards. Once Vikunja's connected they
move there by themselves (projects and buckets by name, made where they're
missing, labels too), and the file's put aside as `tasks-moved-…json`.

- **Today**: what's due today, and what's late. **Upcoming**: the next
  week, day by day. Then your **projects** (right-click one to rename or
  delete it; **New project** under them).
- A project as a **List** (L): type in **Add a task** and press Enter;
  tick one off (it goes; **Show done** shows them); drag them into your
  order. Or as a **Board** (B): Vikunja's kanban, its buckets side by side
  (To-Do, Doing, Done, yours: **Add a bucket**, double-click one's name to
  rename it); drag cards between them, or a whole bucket by its top to
  another place in the row. A card in Done is done.
- Click a task to open it beside the list: its name, when it's **due**
  (a day, a time if you like), its **priority**, **labels** (+ Label makes
  one), how it **repeats** (every day, week, month, year, or so many
  days; from its due date or from when it's done), its **project**, and
  notes. Every change is saved as you make it. Ticking off a repeating one
  makes it due again next time.
- Drag a task onto a project in the side to move it there; right-click it
  for done, due today or tomorrow, delete.
- On a phone, the side is a row along the top, and a task opens over the
  list.

## Contacts

Your address book, on its own or the same one your phone keeps.

- **On its own**, people are `.vcf` files in the `Contacts` folder of your
  storage. The one file a phone exports with everybody in it works there too.
  `CONTACTS_DIR` in the settings file is another folder.
- **With a server**, it uses Calendar's login, so once Calendar is connected,
  Contacts is as well. If your contacts are on another server, set
  `CARDDAV_URL`, `CARDDAV_USER` and `CARDDAV_PASSWORD` in the settings file.
  The files in `Contacts` stay as they are and aren't copied over.

What you can do with it:

- Everyone is down the side from A to Z, with a search.
- A person's page has how to reach them, their company, birthday and note.
  Call a number with the green button (see [Phone](#phone)).
- **New contact**, **Edit** and **Delete** change the address book itself, so
  with a server your phone has it too. What adlerOS doesn't show stays as your phone wrote
  it.
- **Notes about people** are kept in Monica, a personal CRM. Connect it in
  Contacts with a token from Monica's Settings → API. Someone is added to
  Monica with the first thing you write down about them.
- **Add**, at the top of a person's page, writes down more, with Monica:
  something you did together, a call or a conversation, a reminder or a task,
  a gift or a debt, someone around them, an event in their life, how you met,
  what they eat, a pet, a tag, an address, another way to reach them, a photo
  or a paper. Each part of the page shows once there's something in it.
- Click a line to change it. A right click (a long press on a phone) has the
  rest, like **Settled** for a debt, **Given** for a gift, and **Delete**.
  A family member or friend opens their own page.
- For **someone around them** pick one of your contacts, or type only a first
  name, for a friend's children say. The other person's page has it too.
- What you change on Monica's own pages shows here after a minute at most.
  Starring someone, and how often to stay in touch, can only be set there.
- Birthdays turn up in [Calendar](#calendar), in [Overview](#overview) and as a
  notification that morning.

- **You and them**, on a person's page, has the mails between you, the events
  with them and the photos they're in.
- **Over the years**, above it, is a line for each year with them: how many days, and the photos,
  events, calls and things you did together that they're counted from. Your trips together and
  the towns you were in are under it. It needs the person's face, number or email to go by,
  so link their face first if their name isn't the same in Immich.
- **Their photos** come from Immich. Somebody with the same name there is taken for the same
  person. If it isn't, click the picture at the top of their page: **Find them in the photos…**
  or **Somebody else in the photos…** picks another face, and **Not them in the photos** links
  none. A right click in the list has the same. Nothing changes in Immich.
- In [Gallery](#gallery), a person's page has **Open their contact**, or **Link a contact…** if
  there isn't one yet.

Without an address book, Contacts shows the people in Monica alone.

## Places

Where you've been, by day and by place: open it from All apps, the dock, or
Alt+Space "places". It needs **Dawarich** in your homelab and its app on your
phone, which sends the points. The first time, Places asks for Dawarich's API
key (in Dawarich, under Account).

- **Day** shows one day: each stay with its times, and the way to the next. The
  arrows and the date go to another day. A time with "about" is a guess, as the
  phone was quiet for long.
- **From, to** shows a longer time, like a semester: set the two dates, or pick this
  month, the last three, this year or last year. It has the towns you were in, one
  after the other, the places by how long you were there, and every day by month.
- **Your photos** fill in what the phone didn't send. The towns they were taken in show
  too, and the spots are dots on the map. If a jammed GPS signal put one at an airport while
  another photo minutes away was elsewhere, it's left out. Immich's own data stays as it is.
  The airports known for it are built in. If your phone has shown another, add it as `[[lat, lon]]`
  in `data/jammed.json`.
- **Places** lists them all. Under **Which places are these?** are the ones to
  name. Click one, take a name that's offered or type your own, pick what kind
  of place it is, and save.
- On a place's page, **More** (the three dots) has **The same place as…**, which
  joins two that are one, and **Hide it everywhere**.
- **Show the streets** puts a street map under your places. It comes from CARTO,
  which then sees which area you look at. It's off until you press it, on each
  device.
- **The arrows under the zoom buttons** let the map grow over the whole window, and go back to
  its place. Escape does that too. Trips and Gallery have the same.

A phone goes quiet when you stop moving, so a stay is mostly worked out from the
silence between two points. Short stops in one spot, under half an hour, can be
missing. New points come in every ten minutes and when you open Places.

## Trips

A trip is a time with a name: open it from All apps or Alt+Space "trips" and press **New
trip**, or press **Mark as a trip** in Places under **From, to**. Everything on its page comes
from your other apps by its days, so nothing has to be entered, and a trip from years ago
works too as long as there are photos or places from then.

Under **Were these trips?** are days it noticed in Places: far from home, for a few hours or
more, at places you've been to on twelve days at most. **Not one** makes it stop asking. It
needs to know where home is, which it guesses from your nights until you say so in Places.

For your flights, make a key in AirTrail (**Settings → Security**) and paste it in adlerOS
under **Settings → Connections → AirTrail**. AirTrail is optional, and Trips does the rest without it.
### Papers without a network

1. Open adlerOS over https on your phone, and the trip in Trips.
2. Under **Papers**, pick the tickets to keep on this device.
3. Open the offline page once and bookmark it.
4. Delete them there after the trip. Whoever can unlock the phone can open them, and the browser may clear them when it
   runs out of space, so keep the originals.

## Mood

Open it from All apps or Alt+Space "mood", answer what you like and press **Save**. Nothing
has to be answered. **Track something new…**, in the menu at the top, adds your own. What you say is kept in adlerOS.

If you use Nomie with a CouchDB, press **Connect** under **Settings → Connections → Nomie** and
give the database's user and password, the ones Nomie itself uses. Mood then reads and writes
Nomie's notes. What you had said in adlerOS before stays there and isn't copied over.

**What goes together** compares days with something and days without it. It shows up after a
few weeks of notes, and it says what happened together, not what caused what.

## Recipes

Recipes needs Mealie. Make a token there, in your profile under **API Tokens**, and paste it
under **Settings → Connections → Mealie**. **Add a recipe** takes an address from almost any
recipe website.

The amounts only change with the number of people for ingredients Mealie has taken apart into
an amount and a food. The others stay as they're written. In Mealie, **Parse** on a recipe's
edit page takes them apart.

The screen stays on in **Cook** when adlerOS is opened over HTTPS. Browsers don't allow it
over plain HTTP.

## Web

Web needs [4get](https://git.lolcat.ca/lolcat/4get), a search engine you run yourself that asks
the others for you. adlerOS finds it like your other apps. If it runs on another machine, put
its address in the settings file as `FOURGET_URL`. It needs its API on (`API_ENABLED`) and its
captcha off (`BOT_PROTECTION=0`), and the start page says so if they aren't.

Type words to search, or an address to read that page. A click on a result reads it here, and
with Ctrl, the middle button or a right click it opens in a tab. Pages made of more than words,
like a shop or a map, belong in a tab, and so does anything you log in to.

**When an engine says no:** the big ones turn 4get away now and then. Web then asks the next
one by itself, and the button beside the tabs says who answered. Press it to always ask the same
one. If that one fails, Web shows what it said, with others to try. Google's and
Yandex's are never asked unless you pick them.

**Instead of the search you have:** turn on **Web searches open in Web** in Settings, under
Keyboard and search. The search bar, the widget and Search then open here.

Keys: `/` for the bar, `J` and `K` for the results, `[` and `]` for back and forward, `S` for a
favourite, `V` for the page in a tab.

## Code

Code needs Gitea or Forgejo. Make an access token there, in your settings under
**Applications**, and paste it under **Settings → Connections → Gitea**. If Gitea isn't among
your apps on this machine, Code asks for its address too.

The token needs these permissions:

| Permission | Level | What it's for |
|---|---|---|
| user | Read | Who you are, and what happened lately |
| repository | Read | Repositories, files, commits and releases |
| issue | Read and write | Issues, pull requests and comments |
| notification | Read and write | Notifications, and marking them as read |

Giving stars from adlerOS needs **Read and write** for user as well. With only Read
everywhere, Code still shows everything and says so when it may not change something.

**Your commits** in Your Day are found by your name and email addresses in Gitea, on each
repository's main branch. If they're missing, add the address you commit with to your
account there.

Long files and changes are cut after the first part. **Open in Gitea** in the menu has the rest.

## Torrents

Torrents needs qBittorrent, version 4 or 5. Connect it in the app, or under **Settings →
Connections → qBittorrent**, with the login you use on qBittorrent's own page. A new
qBittorrent's user is `admin`, and its first password is in its logs (App Store → Logs). Set your
own in qBittorrent's settings, because that first one changes with every start.

**A wrong login** is only tried once. qBittorrent locks an address out for an hour after a few
wrong passwords, so adlerOS waits until you give the login again or press **Try again**.

**Adding:** put in magnet links or addresses, one a line, or choose .torrent files. The folder is
the one qBittorrent sees, like `/downloads/films`. Left empty, qBittorrent uses its own.

**Open in My Computer:** qBittorrent runs in a container and calls its folder `/downloads`, say.
adlerOS looks for a folder of the same name at the top of User or Desktop. If yours has another
name, set it under **More → Where the downloads are**, like `/user/Media/New`.

**Slow mode** uses the lower limits set in qBittorrent, under Speed. While it's on, **Speed limits**
in the menu changes those.

## Sync

Sync needs Syncthing. Copy its API key from Syncthing's page, under **Actions, Settings,
General**, and paste it under **Settings → Connections → Syncthing**. If Syncthing isn't among
your apps on this machine, Sync asks for its address too. An https address with Syncthing's
own certificate isn't accepted, so give the http one.

**A new device** has to be added on both sides. Copy this one's ID under **Devices** and add it
over there, then add that one here, or accept it once it asks. Compare the ID before you do. If
they don't find each other, give the address, like `tcp://100.64.0.2:22000`.

**Ignoring a device** is remembered by adlerOS, because Syncthing has no way to ask that of it
without its whole configuration being written again. Syncthing's own page can still show the
device. The menu at the top takes it back. A folder you ignore is ignored in Syncthing itself.

**A folder that's new here** needs admin mode, since it can go anywhere Syncthing may write.
Where it goes is a path as Syncthing sees it, so in a container that's the path inside it.

**Conflicts.** Syncthing keeps one version under the file's name and puts the other beside it,
with `sync-conflict` in its name. Sync lists the ones in folders that My Computer shows. It knows
them by the marker Syncthing leaves in each folder. **Keep this one** gives a version the file's
name and moves the other to the Trash. Your other devices follow, and they have no Trash unless
the folder keeps old versions there. In Root it needs admin mode, like every change there.

**Which way a folder syncs:**

| Way | What happens |
|---|---|
| Both ways | Changes go out and come in |
| Only sends | What others change isn't taken over. **Override** makes them like this device again |
| Only receives | What's changed here stays here. **Revert** makes this device like the others again |

Override and Revert throw changes away for good, and say so first. **Pause everything** pauses all
devices, and **Resume everything** also resumes the ones you had paused before.

**Changes** go back to when Syncthing started, because it doesn't keep them longer. A command of
your own for old versions can only be set in Syncthing.

## AI

Open it from All apps or Alt+Space "AI". It needs a connection first, under **Connections**
in its window or in **Settings → Connections → AI**:

- **A model on your own computer.** With [Ollama](https://ollama.com), the address is
  `http://<that computer's Tailscale IP>:11434/v1` and no key is needed. Ollama has to listen on that
  address (`OLLAMA_HOST`), and the computer has to be on. Nothing leaves your own machines.
- **A company's**, with the key you got there. What you write, and what it looks up for you, goes to
  that company.

**Test** says in plain words whether it works, and **List its models** shows what there is. You can
keep several. When one doesn't answer, the chat says why, and you pick another from the menu at
the top.

Pick the apps for a chat under **Apps**. A small model does better with a few. **Yes** and **No**
on a card are about that one change, with everything in it written out. Writing something new
while a card waits counts as a no.

**Auto mode** is in the chat's menu (the three dots). It's only for small new things, and the red
bar with its **Stop** is there for as long as it's on. Most apps hold words from outside, such as
mail, documents and the calendar, and it ends when one of them has answered.

**What it changed**, under Connections, lists every change from every chat, and the switch there
stops all of them. Deleting a chat (right-click or long press) deletes its words for good.

## Links

Anything in your apps can be linked to anything else: a mail to the task it's
about, a note to its lecture. Use **Connect to…** in the menu of anything,
or **Linked** on its page, where **Around this** has what shares its day, place or people. Then search for the other
end. The link shows at both, and a click opens the other one in its app.

Linked the wrong thing? Press **Undo** in the message that says so. Later, right-click the
link wherever it shows and pick **Unlink**, or press its ×. Only the link goes, never the
things themselves.

**Links**, a button in [Overview](#overview), puts them together by **subject**. A note with three links or more is one:
a course, a job, an application. What has something in the next 30 days comes first. Click
one for its page: what's coming up and what's due, with **Get ready** for the next event,
then its notes, papers, emails, people and photos, also those linked to its events and
tasks. Below the subjects are the events of the next two weeks with nothing linked to them,
so you can link them there. **List** has every linked thing, to search, open and unlink.

## Terminal

<!-- screenshot: the Terminal window running htop -->
![Terminal](screenshots/terminal.webp)

A shell on this machine, as you, in a window: the dock, **Settings → Admin and
terminal**, Alt+Space "terminal", or `t`. It's there only in admin mode: with admin
mode off it's not in the dock, All apps, search or Settings. It's also off
unless it's switched on *on the machine itself* (`ADLEROS_TERMINAL=on`, see
[standalone](standalone.md#settings-in-env) or [homelab](homelab.md)). It asks
for nothing more: admin mode was your password.

The shell is your account's own (fish, zsh, bash…; `chsh` changes it). It
starts in `ADLEROS_TERMINAL_DIR` if that's set, else the homelab's folder in a
homelab, else your home folder.

Its font is JetBrains Mono with [Nerd Fonts](https://www.nerdfonts.com)'
icons, served by adlerOS itself: the icons of a prompt (starship), of
`exa --icons` or of nvim's plugins show on every device, with nothing to
install on it.

It's a real terminal: colours, emoji and other wide characters, `htop`,
`nano`, `vim`, Tab completion, scrollback (scroll up), copy (select it;
**Ctrl+Shift+C**, as Ctrl+C is the shell's) and paste. A program that takes
the mouse (Claude Code, htop, vim with the mouse on) gets its clicks and the
wheel (hold Shift to select text instead); `less` and `man` get the wheel as
arrow keys; Shift+wheel always scrolls the scrollback. A program that copies
(nvim's `"+y`, tmux) puts it on this device's clipboard. While you're typing
in it, every key goes to the shell, Escape included; **Ctrl+Shift+Q** or ✕
closes it and ends the session.

**A picture** (a screenshot you just copied) goes in with **Ctrl+V** (⌘V on
a Mac), into Claude Code, say. The shell is on the machine and your clipboard
is on the device you're at, so adlerOS puts the picture in your storage
(`.pasted`, a hidden folder, for a day) and pastes its path. Text is
Ctrl+Shift+V as before, and with no picture on the clipboard Ctrl+V is the
program's own key.

Each window has one connection to its shell (a WebSocket): what you type
goes straight up it, what the shell prints comes straight down. Opening
another window only puts it away: `t` brings the same session back, and so
does opening the terminal after a reload, in another tab or on another
device: it joins the shell that's still running and gets the last of its
screen back (a full-screen program draws itself again). If the connection
drops, the window connects again by itself. A session ends when the shell
exits, when you close it, or when admin mode is switched off; any number can
run at once, for as long as you like, printing as much as they like.

Behind a reverse proxy, the proxy has to pass WebSockets on (in Nginx Proxy
Manager: *Websockets Support* on adlerOS's host).

## Calculator

A plain calculator, and behind the button at its bottom left (as on an
iPhone) the others. What you had is kept on this device: the letters, Ans,
matrices, settings and the last 40 calculations (the round arrow at the top,
or Up).

Every calculation is also kept on your machine with its day, for looking back
on a day and for [Your Year](#overview). That's each **=**, each form you work
out, each formula in the spreadsheet and each function you draw. A click on one
in a day puts it back on the line. What a browser had from before has no day,
so Your Year lists it apart. **Clear history** clears that calculator's here
and there, and **Everything** under SHIFT **9** clears them all.

The line you type on is an ordinary text box. A keyboard works, with `*`,
`/`, `sqrt(`, `pi` and `sin(` as you'd type them, and Enter for **=**. The
keys on the screen write where the caret is.

### Basic

`200 + 10%` is 220, as on a phone. **±** at the top changes the last number's
sign.

### Scientific, after the fx-991EX

The keys are where Casio has them. **SHIFT** gives what's written in yellow,
**ALPHA** what's in red. The calculation stands as in a textbook under the
line you type, and the order of operations is Casio's: `-2²` is -4, and
`1÷2π` is 1÷(2π).

- Results are exact where they can be: `sin 45` is √2/2. **S⇔D** switches to
  decimals and back, **ENG** to powers of 1000, **°′″** to degrees, minutes
  and seconds, SHIFT **FACT** to prime factors.
- **MENU** has the 12 modes: Calculate, Complex, Base-N, Matrix (to 4×4),
  Vector, Statistics (seven regressions), Distribution, Spreadsheet (A to E,
  45 rows), Table, Equation (to 4 unknowns, or degree 4), Inequality, Ratio.
- **OPTN** has what belongs to the mode you're in: hyperbolic functions,
  engineer symbols, Det, Arg, Σx and so on. Set a matrix or vector there too.
- **CALC** asks for each letter in a calculation and works it out. SHIFT
  **SOLVE** finds the letter that makes both sides equal, from a first guess.
- SHIFT **7** has the physical constants (CODATA 2018, newer than the
  calculator's), SHIFT **8** the unit conversions, SHIFT **MENU** the setup.

Not there: the QR code, which only leads to Casio's own site.

### Graphing, after the fx-CG50

The name at the top is a menu of its apps, and **Keys** hides the keypad to
give the graph more room. Drag a graph to move it, scroll or pinch to zoom,
and point at it (or use Left and Right) to read off a curve.

- **Graph**: up to 20 at once, as y =, r =, x(t) and y(t), x = or an
  inequality. **G-Solv** finds roots, high and low points, crossings and the
  area. It looks only at what's in sight. **Sketch** draws tangents and
  normals. Any other letter in a function gets a slider, and ▶ moves it by
  itself.
- **Conic Graphs**, **Recursion**, **Statistics** (scatter, histogram, box,
  normal curve), **Tests and intervals** (Z, t, F, χ², ANOVA, regression) and
  the t, χ², F, geometric and hypergeometric **Distributions**.
- **Financial**: compound and simple interest, loan payments, cash flow,
  rates, margins, days between dates, depreciation. Bonds aren't there.
- **3D Graph**: one z = f(x, y), which you turn by dragging.
- Complex numbers, Matrix, Equation and Spreadsheet open the Scientific
  calculator's, so matrices go to 4×4 and polynomials to degree 4 (6 on the
  Casio).

Graphs use radians, whatever the Scientific one is set to, until you press
**Rad**. Not there: programs (Casio Basic and Python), eActivity, Geometry,
Picture Plot, and linking to another calculator.

## Voice Memos

Press the red button to record and again to stop. Each recording is a sound
file in **User**, in the folder `Voice Memos`, so it syncs and is backed up
like your other files. Sound files you put there yourself are listed too.

- **Pause** and go on as you like. The screen stays on meanwhile, but a phone
  you lock stops recording. Closing the window saves what you have.
- Tap a recording to play it. Tap or drag on its waveform to jump, or go 15
  seconds back or on. The button on the left is the speed.
- **⋯** (or a right-click) renames, downloads or deletes it. Deleted ones go
  to the Trash in Files.
- If adlerOS can't be reached when you stop, the recording stays in the
  window until you save it again or download it. Don't close the page before.

Browsers give the microphone only to an https page, so recording needs
adlerOS behind your reverse proxy ([HTTPS](standalone.md#https-behind-a-reverse-proxy)). Files are `.m4a`
where the browser can make them, else `.ogg` (Firefox) or `.webm` (some
Chromes), which an iPhone may not play.

## Journal

A folder of dated notes, read and written as a journal. Each folder in it is
a part (Diary, Dreams, Thoughts) and each note in those is an entry, named by
its day (`2026-12-28.md`) or its month (`2026-12.md`). They're the same files
Luna, Obsidian and your sync see, and adlerOS keeps no copy.

It uses the first folder called `Journal` in your vaults. **⋯** over the list
chooses another folder. With none, it offers to start one.

- **New entry** opens today's, or goes on with it if it's there already. It
  begins with your daily note template, if the vault has one for that folder,
  else with the properties your last entries there share (`type`, `date`…).
- Pick a day in the month at the side to open its entry, or to write one for
  a day you missed.
- **←** and **→** go to the entry before and after, in whichever part you're
  looking at, or in all of them.
- **Edit** (or a double click) writes Markdown, saved as you type. If the note
  changed somewhere else meanwhile, nothing is written over: you choose which
  version stays.
- Search looks through the words of every entry.
- Right-click an entry or a part to delete it. Both go to the Trash in Files, where you can
  put them back.

Entries are plain notes: whoever can read your storage can read them. For
what shouldn't be, make a **locked part** (**New part**, then *Lock it with a
passphrase*). Its entries are encrypted in your browser before they're saved,
so your storage, sync and backups only have unreadable files.

- Opening one asks for the passphrase. The part stays unlocked until you close
  Journal, leave it alone for 10 minutes, or press **⋯**, *Lock now*.
- **There's no way back in without the passphrase.** Keep it in your password
  manager. **⋯**, *Change its passphrase* needs the one it has now.
- The folder's hidden `.journal-lock.json` belongs with the entries. Without
  that file they can't be opened, so back up the whole folder.
- Whoever has the files still sees how many entries there are, their dates and
  roughly how long each is. Luna and Obsidian can't open them, and adlerOS's
  server can't search them (Journal does, once unlocked).
- **A part you already have** can be locked too: right-click it (or **⋯** with the part
  picked), *Lock it with a passphrase*. Save the passphrase in a safe place first. Each entry
  is encrypted, opened again and compared, and only then is its readable file deleted, for
  good and not to the Trash. If it stops halfway, nothing is lost, and *Encrypt the entries
  still readable* in the same menu goes on.
- That can't reach older copies in backups, in the Trash or on another device that keeps
  old versions. Pictures and other files in the folder aren't encrypted, nor is the
  folder's own page (`Diary/Diary.md`).
- Luna, Obsidian or a phone that writes a daily note into a locked part writes a readable
  one. The same menu encrypts it, unless that day has an encrypted entry already. Then both
  stay, for you to put together.
- It needs adlerOS on an https address, as browsers have the cryptography only
  there.

**In numbers**, under the parts, is how often and how much you wrote. A click
on a day in its year opens that day's entry. Locked parts aren't counted,
here or in Your Year.

## Chats

Open it from All apps or Alt+Space "Chats". It needs Matrix from the App Store first, with the apps
you use linked there. Then give Chats your name and password in Matrix, once.

- **The list** has every chat, with a mark for the app it's from. Filter it by app or to the unread ones.
- **Write** at the bottom. Enter sends, and Shift+Enter is a new line. On a phone Enter is the new line.
- **Photos and files** go in by the button, by dragging or by pasting. The place a photo was taken is removed
  from JPEG and PNG. Videos and other kinds of photo say "It may say where it was taken".
- **Right-click a message**, or press long on a phone, to answer it or react.
- **Old chats** are the ones brought in from Beeper. They're among the others of their app. Scroll
  up in a chat you still have and it goes on into the old messages. In one that isn't live yet,
  press **Go on with this chat** at the bottom, and then write.
- **Chats settings**, in its own list, has whether others see that you've read something, and what
  notifications say.

**Who somebody is:** the name on the right of a chat's header is the contact it belongs to. **Who is this?** there
has guesses, all your contacts and **None of my contacts**. Numbers in Contacts that begin with + and the country
are matched exactly, so write them that way.

**Who's waiting for you** is in Your Day. **Not waiting** takes somebody off until they write again. Chats settings has a
notification for the evening.

A message that starts with `!` and a word is a command to the bridge, so Chats asks before it sends one.
Some of them log you out or delete chats.

## The live map

Places opens on **Live** once Home Assistant is connected and somebody is on the map.

1. Put Home Assistant's app on the phone, log in and allow its location, also in the background.
2. In Places, open **Who's on the map** and pick the phone or the person. For somebody else, read what sharing means
   with them first, and tick that they agreed.
3. **Follow live** asks the phones while you look, for 15 minutes at most. **Ring** makes a phone ring, also on silent when its
   app is allowed to.

An old position looks faded and says its age. Streets come from your own map file when there is one. On the machine
adlerOS runs on, `agent/get-map.sh switzerland` gets one, and shows the size before it downloads. Without an argument it
lists the regions, and it takes any box of coordinates too.

**Drive** is in Car mode, on a phone over https. Tap the speed to change between km/h and mph.

## Automations

Open it from All apps or Alt+Space "Automations". Start from one of the examples or from nothing.

1. **When:** something that happened in an app, or a time.
2. **If:** what has to be so, for example a word in the title, a day of the week or being on a trip. You can leave this out.
3. **Do:** up to five actions, one after the other. Fields such as the title or the day can be filled in from what happened.
   A dashed one holds words from outside, and only fits where they can't do harm.

**Try it** shows what it would have done in the last seven days. Nothing is done. Then save it and turn it on. It
begins from that moment, never with the past. If adlerOS was off at a time it should have run, it skips that one.

An orange warning means the action touches more than one thing, or can't be taken back. Read it, tick it, and it's
asked again if you change anything about it. **History** has what each one did, and Undo where that's possible.

## News

The sites you follow, their newest articles first. It works on its own, or
over [Miniflux](https://miniflux.app), a feed reader that runs on your own
machine.

- **On its own**, adlerOS fetches the feeds every half hour. The list of sites
  is `News/feeds.opml` in your storage, a file any feed reader can import.
  Which articles you've read and starred is kept in adlerOS. `NEWS_DIR` in the
  settings file is another folder. Articles you've read go 60 days after they
  leave their feed, unread ones after 180, and starred ones stay.
- **With Miniflux**, its own page and a reader on your phone have the same
  articles read and starred. Install it from the App Store (or use one you
  have), log in to it, make a key in **Settings, API Keys**, and paste it into
  **Connect Miniflux** in News. The key stays on adlerOS's server.
  `MINIFLUX_URL` sets its address for good. News then shows Miniflux's sites.
  To take yours along, import `News/feeds.opml` with **Follow a site**.

What you can do in it:

- **Follow a site** takes a site's address and finds its feed. It also imports
  the OPML file another reader exports.
- The list has a small picture for each article that has one. A picture a feed sends
  beside its words, as for a video, is above the article.
- **Whole article** fetches the original for feeds that only carry a summary.
  News remembers it for that feed.
- Right-click a feed to rename it, move it, mark it read or stop following it.
- **J** and **K** go to the next and previous article, **S** stars, **M** marks
  unread, **V** opens the original.

Nothing in an article runs. Videos become links, and pictures load from their
sites unless Miniflux is set to fetch them.

## Home

Your rooms and the devices in them, from
[Home Assistant](https://www.home-assistant.io), which runs on your own
machine and talks to the devices. What you add and change in Home is kept in
Home Assistant, so its own page and its phone app show the same.

To connect it, install Home Assistant from the App Store (or give the address
of one you have), open your profile in it, then **Security**, make a
**long-lived access token** and paste it into Home. An administrator's token
shows your rooms too. The token stays on adlerOS's server.
`HOMEASSISTANT_URL` sets its address for good. Setting things up from Home
takes an administrator's token.

**Add a device** shows what Home Assistant found on your network, and searches
every brand it knows. Pick one and follow its steps, which are Home
Assistant's own, then choose the room each device is in. A few brands (Spotify
for one) want an account with their maker's developer site first, and that
part is on Home Assistant's own page.

**Rooms and settings** has the rooms, each device's name and room, where your
home is (for sunset and the weather), its time zone and units, and everything
that's been added, to reload or remove. The button that fills in where you are
needs adlerOS on an https address, because browsers only tell it there.

**Scenes and automations** has what your home does by itself. **New
automation** takes one thing that sets it off (sunset, a time, something
turning on, a reading going above or below a number), the days and hours it
counts, and what to do. Ones made in Home Assistant can be switched, run and
removed here, and changed there. **Save as a scene**, in a room, keeps its
lights and the rest as they are now.

- The three dots on a card (or a right click) add it to **Favourites**, show a
  reading's last day, or change an automation.
- **On now** is everything that's on or open, and one button turns the lights
  off, for the whole house or a room.
- Unlocking a lock and opening a garage door or gate ask first.
- An alarm is armed and disarmed with its code. adlerOS doesn't keep the code.
- Updates for your devices show up when there are any, with **Install** where
  the device allows it.
- What you hide in Home Assistant is hidden here as well.
- It looks again every five seconds while it's open.

A look back on a day has what your home did: which lights, switches, players,
doors and windows went on or open, how often and for how long. Home Assistant
only remembers about ten days, so adlerOS counts each day once it's over and
keeps the sums, which is how Your Year can tell a whole year. Motion and people
aren't counted. It starts by itself when Home is connected, with the days Home
Assistant still has.

From the App Store, Home Assistant uses your machine's own network so it can
find devices, and always listens on port 8123. If you give it a domain behind
a proxy, it wants the proxy's address in its `trusted_proxies`.

## Clock

![Clock](screenshots/apps/clock.webp)

After the iPhone's and the Mac's: **World Clock**, **Alarms**, **Stopwatch**
and **Timers**, down the side (along the top on a phone).

- **World Clock**: the map (the half in daylight lit) with your cities on it,
  then a row each: "Today, +2HRS", the city, its time. **+** finds a city by
  name; **Edit** moves or removes them.
- **Alarms**: each with its time, label and days, and a switch. A tap opens
  it: **Repeat** (its days), **Label**, **Sound**, **Snooze** and how long
  (9 minutes unless you say). One that doesn't repeat turns itself off once
  it's rung. StandBy shows the next one.
- **Stopwatch**: to the hundredth, digital or analog (tap the face); Lap and
  Reset, Start and Stop; the best lap green, the worst red.
- **Timers**: as many as you like at once, each with its ring, label and
  sound (**When Timer Ends**); 1, 5 and 10 minutes ready, and your recent
  ones.

Alarms and timers belong to the device, like an iPhone's, and ring there
while adlerOS is open on it (a phone's browser in the background may not:
keep it in front, StandBy is made for that): the whole screen, over StandBy
too, with Snooze (or Repeat) and Stop. The sounds are made in the page and
played as media, so a phone on silent still rings; the first tap on the
page after opening adlerOS lets it play them.
### An alarm that goes by your calendar

Turn on **By the day's first event** in an alarm. The time at the top is the latest it rings. Set how long before the
event you want to get up, and the earliest time it may ring. Events that somebody else is in count only if you say so. If
the calendar doesn't answer, it rings at the latest time at the latest. Like every alarm here, it needs adlerOS open.

## Phone

![Phone](screenshots/apps/phone.webp)

Calls the people in your contacts, or any number: **Favorites**, **Recents**,
**Contacts** and **Keypad**, down the side. A call goes to the device's own
phone (a `tel:` link): an iPhone asks *Call …?*; a computer offers its phone
app, if it has one. **Contacts** are your address book's people with a number
(see Contacts): a tap on a number (or the green button beside it) calls it,
its star makes it a favorite. In **Recents**, as on an iPhone, a tap on a
call opens who it was (their numbers and your recent calls to them; a
number that's no one's gets a page of its own, with its star), never a
call by accident; the green button on its right calls. The **Keypad** says whose number you're typing; hold 0 for +, hold ⌫ to clear,
and your keyboard (or a paste) types too. Favorites and Recents (the calls
made from adlerOS: a page can't read the phone's own list) are the same on
every device. Overview counts these calls too, and **Remove from Recents** or
**Clear** takes them out of it again.

**In the car** (Car mode's Phone tile, or its rail), Phone is drawn big,
after CarPlay's: **Favorites** as faces, one tap to call; **Recents**, a tap
opening who it was and the green button calling;
**Contacts** by letter, where a tap opens the person (their numbers, each
with a call button, and a big **Call**) so a list going by never calls
anyone; and the **Keypad**, the number and the call button beside the keys
(above and below them, upright), hold 0 for +, hold ⌫ to clear. What's
playing steps aside on the keypad. Starring and changing people is left for
Phone on the home screen, parked.

## StandBy

![StandBy](screenshots/modes/standby-widgets.webp)

After the iPhone's: a bedside clock, a photo frame and a glance at your day,
for a screen on its side (a phone on a stand, an old tablet). Pick it from
any **Mode** menu (or Settings); it goes over the mode you were in, and
leaving brings that back. Three pages across, swiped (or the arrow keys):

- **Widgets**: two stacks side by side, each swiped up and down on its own:
  your next events, what's playing (play, pause, next), this machine's CPU,
  memory and temperature; On This Day, what's due, the time.
- **Photos**: one at a time, the whole screen, a new one every 20 seconds;
  swipe up and down through On This Day, Favorites and your albums (from
  Immich). A tap says when and where it was taken, with **Show in
  Gallery**.
- **Clock**: swipe up and down through Digital, Analog, World (the map with
  the half in daylight lit, and your time zone's city marked), Solar (a sun
  that crosses the sky with the day) and Float (big round numbers that float
  in as they change). Touch and hold one (or right-click) for its colours.

Each page remembers where you left it, on that device. A tap shows the page
dots, **Night Mode** and the way out (Escape too) for a few seconds. Night
Mode turns it all a dim red: Auto is 21:00 to 07:00 (a web page can't see
how dark the room is), or On, or Off. It asks the browser to keep the
screen on, which browsers only allow on HTTPS.

## On a phone

<!-- screenshot: the home screen on a phone held upright -->
![On a phone](screenshots/phone-desktop.webp)

<!-- screenshot: the App Library on a phone -->
![The App Library](screenshots/phone-library.webp)

Held upright, a phone gets adlerOS laid out like an iPhone's home screen
(a computer keeps the Mac-like one; on its side, see the end of this part):

- **The home screen:** the date at the top, square widgets
  two side by side, then your apps four across, as many rows as fit. Swipe
  between pages; while you do, their dots take the place of the **Search**
  pill over the dock. Pull down anywhere on it to search; search also offers
  the web.
- **The dock** holds four: the apps you pin, then the App Store, Settings,
  All apps and Live Usage, as many as there's room for.
- **Long-press** an app: the screen blurs behind its menu (Keep in Dock,
  Add to a folder, Move to another collection, Rearrange); keep holding and
  drag to move it instead, onto another app to make a folder.
- **The App Library:** swipe left past the last page (or All apps). Each
  collection is a folder of four; tap an app to open it, or the corner of
  small ones to see the whole collection. adlerOS's own (App Store,
  Settings, Live Usage, My Computer, Terminal) have a folder too. Type to get the
  A to Z list.
- **Windows** come up as cards with a grabber at the top: pull it down, or
  pull down a list that's at its top, to close one. Settings is grouped
  lists, like an iPhone's.
- Messages drop in from the top, and the lock screen shows the time, with
  the password in the top half, clear of the keyboard.

**On its side**, a phone gets desktop mode made for a short, wide screen,
whichever mode you'd picked: your Desktop folder and the dock, with no bar
across the top. Down the left are two floating bars, one in each corner so
the notch between them has none: adlerOS's menu and the time (a tap on it:
Notification Center) at the top, Search and Control Center at the bottom.
An app fills the room beside them, with close and minimize and nothing to
drag; the dock steps aside over it. Held upright again, it's the home
screen. Turning it closes nothing: the app you're in stays open and takes its
new size. The home screen shows one app at a time, so with several open on
its side the one in front stays, and the others are back when you turn it
again. **Settings → A phone on its side → Desktop** gives it desktop mode as
a computer has it instead (the menu bar, windows to drag).

*Share → Add to Home Screen* makes it open full-screen, like an app.
