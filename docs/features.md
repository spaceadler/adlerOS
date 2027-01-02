# Features

← [README](../README.md)

Everything adlerOS does today, part by part. The [guide](guide.md) shows how to use each one, and the [keyboard page](keyboard.md) has every key.

## On top, not instead

adlerOS sits on top of a homelab a person built and set up; it doesn't
replace any of it. The containers, their storage and the network between
them are the base, and they just work, with adlerOS running or not.
adlerOS brings them under one roof, to manage, use and work from. You can
live in it, but nothing depends on it.

Your **storage folder** is the clearest case: next to the containers, full
of what they keep (photos, music, documents, notes), but on its own only
usable through File Browser or ssh. adlerOS makes it a shared desktop and
workspace. **Music, Gallery and Documents** are a layer over Navidrome,
Immich and Paperless-ngx: they ask those apps (with a login or key you make
in each) and show what they know in one place, the same way. They don't
replace them or change them, and need them for the rich parts; without
one, each still shows the files themselves. So none of them is required, but
**installing them is strongly recommended**: to use adlerOS properly, you pretty
much need them. Which app wants which is in the [roadmap](roadmap.md). More in
[the guide](guide.md#how-it-fits).

## Contents

- [Newest](#newest)
- **Around the screen:** [Home screen](#home-screen), [Dock and All apps](#dock-and-all-apps), [Search](#search), [Desktop mode](#desktop-mode), [TV mode](#tv-mode), [Car mode](#car-mode), [StandBy](#standby), [On a phone](#on-a-phone), [Looks](#looks), [Keyboard, mouse and touch](#keyboard-mouse-and-touch)
- **Your homelab:** [App Store](#app-store), [Live Usage](#live-usage), [Notifications](#notifications), [Settings](#settings), [Maintenance](#maintenance), [Terminal](#terminal), [Firefox](#firefox)
- **Files and notes:** [My Computer](#my-computer), [Notepad](#notepad), [Luna](#luna), [Documents](#documents), [Journal](#journal)
- **Listen and watch:** [Music](#music), [Podcasts](#podcasts), [Books](#books), [Videos](#videos), [Live TV](#live-tv), [Gallery](#gallery)
- **Your day:** [Overview](#overview), [Mail](#mail), [Chats](#chats), [News](#news), [Home](#home), [Calendar](#calendar), [Tasks](#tasks), [Clock](#clock), [Calculator](#calculator), [Voice Memos](#voice-memos), [Phone](#phone), [Contacts](#contacts), [Places](#places), [Trips](#trips), [Mood](#mood), [Recipes](#recipes), [Web](#web), [Code](#code), [Torrents](#torrents), [Sync](#sync), [That day](#that-day), [Links](#links), [AI](#ai), [Automations](#automations), [Suggestions](#suggestions)
- **Underneath:** [Logging in and safety](#logging-in-and-safety), [Installing and running it](#installing-and-running-it), [How it sorts your apps](#how-it-sorts-your-apps)

## Newest

New in 2.9 to 2.29:

- **Your time, connected**: alarms that go by the day's first event, tasks that tick themselves off, trips and meals in
  the calendar, and a trip's papers offline on the phone.
- **The home screen's pages go by kind**, five of them, and Arrange by kind brings them to one you arranged yourself.
- **Metrics**: everything adlerOS counts about you on one page, each with a switch, and your mood next to how much you
  text somebody.
- **Old chats and live ones are one chat**, and an old one can be gone on with.
- **More about the people you know**: what names them and where you meet on their page, a task for their gift, notes to
  calls, and a chat message or a mail made into what it's about.
- **Connect to… and Around this**, for everything in every app: link any two [things](#links), and see what shares a
  thing's day, place or people.
- **Photos a false GPS signal moved**: [Places](#places) knows 14 airports that jammers put phones at, and leaves those
  photos out of where you were.
- **[Suggestions](#suggestions)**: what you might want to do next, each with its reason, in Your Day, in the app it
  belongs to and on a tab of their own in Overview.
- **Safer for [AI](#ai)**: no scripts and no scenes with a lock or a garage in them, nothing that leads into your own
  network, and a warning for a key that reads what others write and may change things too.
- **A live map in [Places](#places)**: the people and devices you picked, with how old and how exact each position is,
  and Ring for a lost phone.
- **Drive in [Car mode](#car-mode)**: your speed in big figures over a map that turns with you.
- **A map of your own**: the streets in Places, Trips and Gallery from one file on your machine.
- **Chats know your [contacts](#contacts)**: all of somebody's chats on their page, and **who's waiting for you** in
  [Your Day](#overview).
- **[Automations](#automations)**, an optional app: when something happens in one of your apps, do something in
  another. Each can be tried on last week first, and nothing in it deletes.
- **[Chats](#chats)**, an optional app: WhatsApp, Instagram, Telegram, Signal and Discord in one window, over your
  own Matrix server. Nothing in it can be deleted, and nothing anybody writes there is trusted.
- **[AI](#ai)**, an optional app: ask a model about your own things. You bring the connection, it asks before it
  changes anything, and nothing it can do deletes.
- **Who you were with, your calls, trips, films and series in [Overview](#overview)**: in your days, weeks, months and
  years, and in Wrapped.
- **Over the years** on a person's page in [Contacts](#contacts): every year with them, your trips together and the
  towns you were in.
- **[Search](#search) in six more apps**: Trips, Places, Recipes, Documents, Code and Torrents.
- **Every app in How it grew**, a part of [This Day](#overview): 25 numbers, a year next to the one before.
- **Matrix in the [App Store](#app-store)**: your WhatsApp, Instagram, Telegram, Signal and Discord chats in one
  place, on your own machine.
- **Playlists and TV guides from [Live TV](#live-tv)**: they go into ViniPlay without its own page.
- **[This Day](#overview)**, a tab of Overview: what you were doing on this day in every year your apps know, and how
  you grew from year to year.
- **Your song and each month's play in [Wrapped](#overview)** while their card is up.
- **Torrents in [Links](#links)**: what you're downloading, tied to the task, note or event it's for.
- **Pictures in [News](#news)**: in the list, and above an article whose feed sends one beside its words.
- **Buckets you drag** by their top into your order, on a board in [Tasks](#tasks).
- **Maps that grow** over their whole window with a button, in Places, Trips and Gallery.
- **[Every app in Overview](#overview)**: your day, week, month and year and Wrapped have your
  commits, pull requests, recipes, mood, trips, torrents, synced files and the rest too.
- **[Torrents](#torrents)**, an optional app: your downloads in qBittorrent, with adding, limits and
  each file's priority.
- **[Sync](#sync)**, an optional app: Syncthing's folders and devices, and its conflicts settled
  with both versions beside each other.
- **[Live TV with a TV guide and recordings](#live-tv)**, from ViniPlay: what's on now and next, the
  week ahead, and a program recorded with a click.
- **[Contacts and the people in your photos](#contacts)**: somebody with the same name in Immich
  is the same person, with their face and their photos.
- **[Your photos know where you were](#places)**: Places and Trips use where they were taken,
  also from before Dawarich, and leave out the ones a jammed GPS put somewhere else.
- **[Contacts with all that Monica knows](#contacts)**: what you did together, calls, reminders,
  gifts, family and more, each to add and change.
- **[Web](#web)**, an optional app: search with your own 4get and read what you find.
- **[Code](#code)**, an optional app: your repositories, commits and issues from Gitea.
- **A right-click menu in every app**, by a long press on a phone, an iPhone too.
- **[Unlink](#links)** wherever a link shows, and Undo right after making or removing one.
- **[Recipes](#recipes)**, an optional app: cook from what's in Mealie, plan the week and tick
  off the shopping.
- **[Mood](#mood)**, an optional app: say how you are in a few taps, and see what goes with a
  good day. With Nomie's notes, or its own.
- **[Trips](#trips)**, the first of the optional apps: mark a time you were away, and where
  you were, the photos and everything else from it come together on one page.
- **[Overview](#overview)** in one window with six tabs: Your Day, Your Week, Your Month, Your
  Year, Your Time and Links.
- **[Your Year](#overview)** as a page like Your Month: twelve small months, the year in
  numbers and each month by itself. The cards you tap through are **Wrapped** now.
- **[Places](#places)** from one day to another: a semester, a summer, a trip.
- **[The dock](#dock-and-all-apps)** holds 24 apps, a new install starts with adlerOS's own in
  it from A to Z, and All apps can be left out of it.
- **[All apps](#dock-and-all-apps)** shows adlerOS's apps and the ones you installed apart.

New in 2.6 to 2.8:

- **[Settings](#settings)** in pages: a list down the side, pages inside pages, and every
  service adlerOS connects to with how to connect it.
- **[Your Time](#your-time)** by day, week, month and year, as a page of Overview, with
  Live TV on a TV and in the car counted too.
- **[That day](#that-day)**: what your other apps have from a day, now in Calendar, Gallery,
  Voice Memos, Contacts and Documents too, and with your calculations, voice memos, the
  channels you watched and what your home did in it.
- **[Calculator](#calculator)** keeps every calculation with its day, and has a page in Your Year.
- A new [welcome tour](#installing-and-running-it), shorter and with every app in it, and a
  Getting started checklist to tick off in Luna.
- The installer offers the apps that adlerOS's own apps show first.
- Weeks start on the day your browser's language says, everywhere.

New in 2.3 to 2.5:

- **[Places](#places)**: where you've been, by day and by place, from the points your phone
  sends to Dawarich.
- **[Overview](#overview)**: your day, week, month and year, your time and your links, in one app.
- **[Your Month](#overview)**: a month from its first day to its last, to see what's in it
  before it starts.
- **[Your Year](#overview)** to look back at: highlights, your music in full, chapters, each
  month with its song and photos, and things you wrote.
- Your notes as numbers for it: a Base, a value like "hours:: 3", or a ticked item.
- **[Journal](#journal) in numbers**, with a year of days to click. Right-click a part to lock it
  with a passphrase, or to delete it.
- **[Links](#links)** on a page, by subject: a course, a job or a project with
  everything about it.
- **[Notifications](#notifications) by email**, for when adlerOS isn't in front of you.

New in 2.0 to 2.2:

- **[AI](#ai):** an AI app of yours can use your calendar, notes, tasks and the rest over MCP.
- **[Your Year](#overview)** in November: your year as cards you tap through, from what you
  heard to what you finished.
- **The house by your calendar:** lights off when an evening out starts, a scene when
  your alarm rings, set in [Home](#home). Your first alarm of the day opens Overview.
- **When to leave** for an event in the [Calendar](#calendar), from where you are.
- [Documents](#documents) finds the dates a paper sets you, and reminds you.
- **Looking back:** what a day was beside its [Journal](#journal) entry, and
  [Your Week](#overview) on Sundays.
- **[Your Time](#your-time):** where your time in adlerOS goes, with limits.
- **You and them** on a person's page in [Contacts](#contacts).
- **Get ready** for an event in the [Calendar](#calendar): its notes, files and tasks, and
  the voice memo from last time.
- [Mail](#mail) becomes a task, an event or a document.
- Time for your tasks in the [Calendar](#calendar): drag what's due onto free hours.
- [Links](#links) between anything in your apps, a mail and a task or a note and
  a lecture.
- Every [keyboard shortcut](#keyboard-mouse-and-touch) can be put on another key.
- Your radio stations in [Music](#music), in your own order.

New in 1.3.0 and 1.2.0:

- [Mail](#mail), [Calculator](#calculator), [Voice Memos](#voice-memos),
  [Journal](#journal), [News](#news) and [Home](#home), six new apps.
- [Overview](#overview), your day on one page.
- [Search](#search) that looks inside your mail, calendar, contacts, tasks and
  notes, and finds adlerOS's own apps.
- [Mail](#mail) that saves what you're writing to Drafts as you go.
- Parts of the Journal locked with a passphrase.
- Setting up a whole home in Home: devices, rooms, scenes, automations,
  favourites and history.
- [Notifications](#notifications) from your apps, also while you're in another
  tab or program.
- [Calendar](#calendar), [Contacts](#contacts) and [News](#news) without a
  server, on plain files in your storage.
- [Documents](#documents) that can be renamed, tagged and deleted, with a
  right-click menu.
- [Birthdays](#calendar) from your contacts, in a calendar of their own.
- A [welcome tour](#installing-and-running-it) that covers every app and shows
  which ones are connected.

## Home screen

- A search bar for the web, through your own SearXNG or 4get when there is
  one, else DuckDuckGo, or any address you set.
- Up to three widgets, in the order you pick them.
- Widgets for the machine: system stats, storage, memory, gauges, apps up,
  apps not answering, the last backup and the clock.
- Widgets for your apps: latest notes, Now Playing with its buttons, On This
  Day, newest documents, coming up in Calendar, and tasks due.
- Your apps on pages: adlerOS's own by kind (Your Day, Listen & Watch, Notes &
  Work, Home & Away, adlerOS), then a page for each collection. A newly
  installed app goes on its collection's page, and a collection too big for one
  page is shared out over several.
- **Arrange by kind**, in the menu of an empty spot on the home screen and in
  Settings under Modes and windows. A home screen you arranged yourself keeps its pages until
  you ask for these. It shows the pages first, with the apps you use most at the
  front, and Undo puts everything back as it was. Your folders, the dock and the
  pages of your installed apps don't change.
- Swiping between pages like an iPhone's, with dots and arrows too.
- Apps that stop answering turn dim and say *Offline*.
- Dragging apps into your own order, onto each other to make folders, and to
  another collection's page.
- Folders you can name, add to, take apps out of and dissolve.
- Apps opening in a window over the home screen, growing out of their icon, or
  in a tab if you prefer.
- **Opens in**, for each app: a window here, a browser window of its own, a
  tab, or the Firefox app.

## Dock and All apps

- Pin up to 24 apps, drag pinned ones into order, or drag one in from All apps. A new
  install starts with adlerOS's own, A to Z.
- Icons magnify under the pointer.
- Windows that are open but not pinned show in it as well.
- It steps aside over a window and comes back at the bottom edge.
- **All apps**, A to Z, with a box that narrows them as you type: adlerOS's own first, then
  the ones you installed. Its button can be left out of the dock, on each device.
- Your own icons for adlerOS's items.

## Search

- Alt+Space, `/` or the Search pill.
- Finds every app, adlerOS's own and the installed ones, every setting, and
  files and folders by name.
- Looks inside your apps: contacts, events, tasks, the text of your notes, the
  mail of every account, trips, places, recipes, documents, repositories and
  torrents. Picking one opens it in its app.
- A file opens where it belongs: a song in Music, a picture in the Viewer, a
  folder in My Computer.
- The last result searches the web.

## Desktop mode

Windows side by side, on a computer.

**The desktop**

- Your Desktop folder as icons, each where you put it, remembered per
  computer.
- New folder, new text file, paste, upload, rename and delete from its menu.
- Files dropped from your computer, or dragged between the desktop, folders
  and windows.
- Picking several with a box, Ctrl or Shift.
- Apps and widgets on the desktop, the web search bar among them.
- Your own folder, named after you.

**Windows**

- Move, resize, minimize, maximize, and snap to half the screen.
- Each remembers where it was, and has a zoom of its own.
- Several My Computers, Terminals and Notepads at once.
- **Tiling**, after Hyprland: windows share the screen, swap when dragged onto
  each other, and any of them can float.
- **Ten workspaces**, with windows sliding over as you switch.
- Hiding the dock, to give windows its room.

**The menu bar**

- adlerOS's menu, the menu of the window in front, Window and Help (the welcome tour, the
  shortcuts, the guide).
- A dot for each workspace: grey when empty, white with windows, the long one
  where you are. Click one to go there.
- The line of the song being sung, for songs with timed lyrics.
- **Control Center:** tiling, admin mode, desktop mode, Do Not Disturb, full
  screen, wallpaper, window transparency, glass, sound, what's playing, and
  the machine's load.
- **Notification Center:** notifications stacked by app, to open or clear, and
  up to four widgets.

## TV mode

After an Apple TV's, for a remote, arrow keys, a mouse or a finger.

- adlerOS's own apps as big tiles, with a top shelf that shows what the
  selected one has for you.
- A feed under them: Continue Watching, Recently Played, Continue Listening,
  On This Day, Continue Reading, Your Channels and Coming Up.
- Videos, Live TV, Music, Podcasts, Photos, Books and Calendar drawn big, with
  tabs along the top.
- Now Playing across the whole screen, with the lyrics in the cover's colours,
  a bar to seek with and the song's heart.
- Back goes back one step at a time, to where you were.
- Control Center under the time: what's playing, the modes and Settings.

## Car mode

For a phone on a mount, with nothing small to hit.

- What's playing with large controls, a bar to seek with, and a full screen
  player with lyrics.
- The time, and your next event beside it.
- **Navigate:** hands the route to Google Maps, to Home, Work, places you
  named, recent ones or what you type. Your places are on every device.
- **Phone:** favorites as faces, recents, contacts by letter and a keypad.
- Music, Podcasts, Calendar, Photos, Videos and Live TV drawn big, after
  CarPlay.
- An event's place opens in Navigate.
- Tiles that move a row at a time, upright or sideways.
- **Drive:** your speed in big figures over a tilted map that turns the way you drive, with your next event and the
  people who share. It gives no directions, and one button opens your navigation app. It needs https for your
  position, and works as a speedometer without a map.

## StandBy

A bedside clock and photo frame, over whichever mode you were in.

- **Widgets:** two stacks to swipe through, with your next events, what's
  playing, the machine, On This Day, what's due and the time.
- **Photos:** a new one every 20 seconds, from On This Day, Favorites or an
  album, with when and where it was taken.
- **Clock:** Digital, Analog, World, Solar and Float, in colours you choose.
- **Night Mode** in dim red, by the hour, always or never.
- Keeps the screen on, on an https address.

## On a phone

- An iPhone's layout when it's upright: the date, square widgets, apps four
  across and a dock of four.
- The **App Library** past the last page, with a folder for each collection.
- Pull down to search, long-press for menus, keep holding to move an app.
- Windows as cards you pull down to close.
- On its side, a desktop made for a short, wide screen, with two floating bars
  in place of the menu bar. Or the full desktop, if you'd rather.
- Turning it keeps the app you're in open.
- *Add to Home Screen* opens it full screen, like an app.

## Looks

- Wallpapers from NASA, and any pictures you put in your wallpaper folder.
- Liquid glass on the dock, menus, dialogs and widgets, from Max to Off.
- Window transparency from solid to clear.
- Motion on the curves of a Hyprland setup.
- JetBrains Mono with Nerd Font icons in the terminal, with nothing to install.

## Keyboard, mouse and touch

- Every part works with the arrow keys, Enter and Escape alone.
- A single letter opens each window, and `?` lists the keys.
- **Your own keys:** every shortcut, in each app too, on another key or on none.
  The same on all your devices.
- Hyprland's keys with Alt: move, resize, float, fill, center and switch
  windows and workspaces.
- The mouse's side buttons go back and forward inside windows.
- Ctrl and + or − zoom only the window you're in.
- Right-click menus everywhere, by long-press on a phone and `m` on a keyboard.
- Sidebars that can be put away, remembered for each app.

## App Store

- Every app with what its containers are doing, down to each container.
- Open, start, stop, restart, update, read the logs and delete. Deleting keeps
  the data, so installing again brings the app back as it was.
- *Update available* when [Cup](https://github.com/sergi0g/cup) knows of a
  newer image.
- Changing the address an app opens at.
- **24 apps to install:** Actual Budget, Audiobookshelf, Firefox, FreshRSS,
  Home Assistant, IT Tools, Jellyfin, Kavita, linkding, Matrix, Mealie, Memos,
  Miniflux, Monica, n8n, Navidrome, PairDrop, qBittorrent, SearXNG,
  Stirling-PDF, Syncthing, Uptime Kuma, Vikunja and ViniPlay. In
  [spaceadler/homelab](https://github.com/spaceadler/homelab), the homelab's
  own catalog instead.
- Installing fills in passwords, a free port, your time zone and your storage
  folder, and says what to do on the first login.
- **Import apps** from any folder, one compose file at a time, choosing which
  services are apps.
- **Add a website** as an app, with its own icon.
- Apps without a page, like monitoring agents, listed apart.
- Adding your own apps to the store, a folder each.

## Live Usage

- CPU, memory, storage and temperature, each with a word for how it's doing.
- Charts of the last minutes, or of the last hour with Beszel connected.
- Every app's share of the CPU and memory, busiest first.

## Notifications

- **Calendar:** an event about to start, earlier if it has travel time, and
  all-day ones in the morning.
- **Tasks:** one that's due, and each morning what's late and what's due today.
- **Mail:** new email.
- **Contacts:** birthdays.
- **Podcasts** and **Videos:** new episodes and films.
- **News:** a site that stopped working.
- **Sync:** a folder that can't be synced, and a new device that asks.
- **Home:** smoke, gas, water, an alarm going off and low batteries.
- **The machine:** apps that stop answering or come back, jobs that finished or
  failed, a disk filling up, heat (with a switch of its own), and image updates.
- Each app switched on or off, and how long before an event.
- Pop-ups, a bell that collects them, and a click that goes to what it's about.
- By email too, from an account in Mail or one of its aliases, to any address: which apps, only when adlerOS
  is closed if you like, what comes together as one email, and a test.
- Do Not Disturb.
- Your browser's own notifications while adlerOS is in the background.

## Settings

- Pages in a list down the side, with your name and this machine first, and
  pages inside the fuller ones. On a phone it's the list, then the page.
- One search over all of them that says which page each setting is on.
- A small picture of your screen in the mode it's in.
- Your name, password, wallpaper, glass, web search, mode and window layout.
- **Notifications** on a page of their own, by email too.
- **Connections:** every app that adlerOS's own apps sit on, whether it's
  connected, and a page for each that says how to connect it.
- **About this machine:** processor, system, uptime, load, memory, storage and
  temperature, from Beszel if you connect it.
- **Admin mode**, for what could break something.
- Updating adlerOS, restarting it alone, and restarting or shutting down the
  machine.
- In a homelab: the domain, time zone, HTTPS, storage folder, backing up and
  updating the homelab.

## Maintenance

- Your homelab's scripts, started from Settings: back up the containers, back
  up the notes, update the system, clean it up, update the containers, clean
  them up, or everything at once.
- Progress and logs for each.
- A schedule for each: every day, week, month or year, at a time you pick.
- A time that was missed still runs within three hours.

## Terminal

- A real shell on the machine: colours, emoji, `htop`, `vim`, the mouse and
  scrollback.
- As many at once as you like.
- The same session after a reload, in another tab or on another device.
- Pasting a picture into it, for programs like Claude Code.
- Copying from programs like nvim and tmux to your device's clipboard.
- A bar of the keys a phone doesn't have.
- **Open in Terminal** from any folder in My Computer.
- Off until it's switched on on the machine, and only there in admin mode.

## Firefox

- A real Firefox on the machine, in a window of adlerOS, from any device.
- Opens the web searches and the apps that won't be shown inside another page.
- Closing its window quits the browser and frees its memory.

## My Computer

- Your Desktop, your storage and your homelab's own folder, in one window.
- Upload with a button or by dropping, with no trouble from big files.
- Copy, cut, paste, rename and drag, for one file or many.
- Long copies show their progress and carry on in the background.
- A Trash, with restore.
- Sorting by name, type or size.
- A path bar you can type in.
- A folder as a zip that starts downloading at once.
- **Share links** that let anyone on your tailnet download a file for a day, a
  week or a month, and that you can stop sooner.
- **Copy location**, for the terminal.
- **Tailscale:** receive files sent to the machine, and send yours to your
  other devices.
- **Upload to Documents** for PDFs and pictures.
- Hidden files, in admin mode.
- The homelab's folder is read-only, unless you allow changes on the machine
  and in admin mode.
- A **Viewer** for pictures, videos and PDFs, each in its own window.

## Notepad

- Text files up to 2 MB, one per window, with New, Open, Save and Save as.
- Word wrap.
- Markdown files as they read, as text, or both side by side.
- **Load vault** opens the file's vault in Luna.
- Asks before writing over a file that changed somewhere else.

## Luna

Notes in vaults, Obsidian's way. An Obsidian vault works in both.

**Writing**

- Live editing, where the note looks finished while you type, or Source, Read
  and Both.
- Tables, tasks, callouts, code, footnotes, highlights, properties, comments
  and safe HTML.
- An **Insert** menu for all of it, so you don't need to know Markdown.
- `[[` links that suggest notes, and make ones that aren't there yet.
- Dropping files onto a note, and pasting pictures.
- PDFs, pictures, video, songs and other notes shown inside a note.
- Undo and redo, and a choice of versions if the note changed elsewhere.

**Finding your way**

- Tabs, back and forward, and the path to the note.
- Search by words, tag or folder, and a quick switcher.
- Backlinks, outgoing links, the outline and tags.
- The graph, with your colour groups.
- Going up from a note to its folder's own note.

**Keeping order**

- Several vaults: create one, open a folder as one, switch between them.
- Links that follow when you rename or move something.
- **New page** makes a page inside a page and links it.
- Daily notes and templates.
- **Bases** as tables and cards, with cells you can write in.
- **In numbers:** your notes, words, ticked items and tags, and what each Base's properties
  add up to.
- "hours:: 3" or [mood:: good] in a note's text is a property too, and a Base can show how
  many items a note has ticked and open.
- Focus mode, for only the note.

## Documents

Your papers, from Paperless-ngx.

- By tag, correspondent and type, with an inbox.
- As a grid of first pages or as rows, sorted how you like.
- Search in what the documents say, with where it matched.
- A preview beside the details, notes and the text that was read.
- Adding documents with a button, by dropping, or from My Computer.
- Renaming, and changing the date, tags, type and correspondent.
- Deleting, with the deleted ones kept to put back.
- A right-click menu everywhere in it.
- Downloading the original to your device, or into a folder in adlerOS.
- Without Paperless, the files in your Documents folder, with search by name.
- **Dates in papers:** "pay by", "valid until", "cancel before" and "answer by", in English
  and German, shown on the paper with a button that makes a task for that day. A new paper
  with such a date gives a notification.

## Journal

- The dated notes in your vault as a journal, in parts such as Diary or Dreams.
- Today's entry in one click, from your daily note template.
- A month to pick days from, also for a day you missed.
- The entry before and after, in one part or all of them.
- Markdown editing that saves as you type.
- Search through every entry.
- **Locked parts**, encrypted in your browser with a passphrase, that lock
  themselves after 10 minutes.
- A part you have, locked later: a right click on it encrypts its entries and removes the
  readable files, each one only after its encrypted copy was opened and compared.
- **In numbers:** how often and how much you wrote, days in a row, a year as squares to
  click, your parts, weekdays, months and tags, and your longest entry.
- Changing the passphrase, and deleting a part, which goes to the Trash.
- **What the day was:** beside an entry, that day's photos, [places](#places),
  events, finished tasks and music, to write from. It's only shown there, never written
  into the journal, and a locked part doesn't show it.

## Music

Your own files, with or without Navidrome.

**Your library**

- Songs, albums, artists, favorites, most played and search.
- Recently Played, the same on every device.
- Playlists as `.m3u8` files, which other players read too: make, reorder,
  rename and delete them.
- Favorites and play counts shared with Navidrome, both ways.

**Playing**

- A queue you can reorder, Play next, shuffle and repeat.
- Lyrics that follow the song, where a click on a line jumps to it.
- A mini player with the cover's colours moving behind it, or the window's
  glass.
- Media keys, and a phone's lock screen.
- Keeps playing when its window is put away, and on a phone when it's closed.
- Picks up the queue and the song where you left them.

**Radio**

- Internet stations from a file or an address, HLS streams included, with
  what's on now.
- Endless stations from a song, artist, album, playlist or genre.
- **Your station**, from what you play most.
- Your stations in your own order, by dragging or from their menu.

## Podcasts

Podcasts and audiobooks, from Audiobookshelf or your folders.

- Listen Now: what you're in the middle of, new episodes, recently played and
  recently added.
- Finding podcasts, subscribing, and getting new and older episodes.
- Chapters, episode notes, and marking episodes as played.
- Speed from 0.5 to 3, back 15 and on 30 seconds.
- A sleep timer, in minutes or to the end of the chapter.
- A mini player, and a phone's lock screen.
- Your place kept in Audiobookshelf, or in adlerOS without it.

## Books

PDFs and EPUBs, from your folder and Audiobookshelf.

- **Book:** paper pages, two side by side where there's room, turned by the
  corner or with the arrows.
- **Text:** white on black, with the letters as big as you like.
- Contents, and a slider to any page.
- Right-to-left books, in Arabic or Hebrew for example.
- Your place in each, on every device and in Audiobookshelf.

## Videos

Films, series and documentaries, from Jellyfin or your folders.

- Continue watching, Next up, and what's new in each library.
- Libraries, search, seasons and episodes.
- Your place saved as you watch, so Jellyfin's own apps have it too.
- The next episode by itself.
- Marking as watched, playing from the start, and filling the screen.
- Without Jellyfin, the video files in your Media folders.

## Live TV

- Connected to ViniPlay, its channels with what's on now and what's next.
- Playlists (an address, a file or an Xtream login) and TV guides (XMLTV) added and removed in
  Live TV, which puts them into ViniPlay and says how each is doing. A guide your playlist names
  is offered, and playlists you had before move over with a button.
- The TV guide: every channel along the hours, today and six days on, with a search for
  programs.
- Recordings: a program with a click, or a channel from now on for as long as you say. They're
  made while adlerOS is closed too, and play in its window.
- Without ViniPlay, channels from M3U playlists: your provider's address, a file in
  your storage, or iptv-org's free channels by country.
- Groups, favorites and search.
- Up and Down to change the channel.
- Which channels you watched, for how long and when, in your days and Your Year.
- Streams come through adlerOS, so they play on an https page too.

## Gallery

Your photos, from Immich.

- The whole timeline by month and day, light even with tens of thousands.
- Albums, people, places, favorites and On This Day.
- A map with your photos in clusters.
- Search by what's in the picture.
- Each photo in its own window, with camera details, place, albums and the
  faces in it. On the TV and in the car it zooms to fill the screen.
- Favorite, archive, add to an album, move to the Trash and download.
- Albums as zip files.
- Without Immich, the photos in your folder, by month.

## Overview

Your day on one page, gathered from your apps, and in tabs beside it your week, month and
year, [your time](#your-time) and your [links](#links).

- **Your Day**, which it opens with: what's on today and tomorrow, and the tasks that are due or late, to tick off
  there.
- Birthdays this week, and how old they're turning.
- Monica's reminders about people this week.
- Unread mail from every account, and unread news.
- Today's journal entry, to start or go on with.
- How the house is: the weather, lights left on, doors and windows open.
- Photos from this day in other years.
- What you did today, from every app that has something: tasks finished and things ticked off in
  your notes, commits, pull requests, issues and releases, photos, where you were, what you
  listened to and watched, films and series from Jellyfin's other apps, Live TV, who you were with,
  calls, the trip you're on, documents, calculations, voice memos, meals, mood, what your
  home did, files synced, and Linux ISO's installed (that's your torrents).
- **Who you were with** comes from the people in your photos, your events, your calls and what
  you wrote down in Monica. It's only looked up, and nothing is written anywhere.
- The films, podcasts and books you're in the middle of.
- An event that's on several times is one line, with how often and when: "5 times, Mon to
  Fri, 09:00". Your Week and a journal day's look back do the same.
- **Your Month:** a month from its first day to its last, this one or any ahead. A small
  calendar, what repeats said once, then week by week what's on, what's due and whose
  birthday it is, with how much each event is linked to. A month that has begun also has
  what it was so far.
- **Your Week:** the one you're in: what it was so far, from all of the same apps, with your journal, books, mail and news in numbers, and what's coming, with the tasks that have no time yet, to plan there. A
  notification offers it on Sunday evening.
- **Your Year:** a year on one page, this one or any before. Twelve small months that open
  theirs, the year in numbers from every app, and each month with what is on, its song and
  where you were.
- **This Day:** what you were doing on this day last year, two years ago and on back to the first year there is,
  from all your apps, with the arrows for other days and **Its week** for the days around it.
  **How it grew** has 25 numbers from your apps in the same month, season or year of each year, side by side: photos,
  music, words, places, people, calls, days on trips, films, books, mail, commits, mood and the rest.
- **Wrapped**, a button in Your Year: the year to remember, a card at a time. Make a playlist of what you played
  most, or save the last card as a picture. Your most played song and each month's
  play while their card is up, the rest is silent. It has:
  - **Highlights:** your most productive month and your quietest, the day with the most
    photos, a song on repeat, the artist a month belonged to, how your music moved.
  - **Your music:** hours, artists, songs, albums, genres, decades, times of the day,
    playlists and radio. With Navidrome in the homelab, what you played in its other apps
    counts too, also from before you had adlerOS.
  - **Chapters:** what you've linked things to, like a course or an application, with its
    dates, events and photos.
  - **Your journal:** entries to read again, like the first one and the longest.
  - **Month by month:** each with its song (and all of its music to play), photos, what
    was on, what you finished and what you wrote.
  - **What your notes keep track of:** each Base, with what its properties add up to.
  - **Your code:** commits by month, days in a row, the repositories and languages, the latest hour
    you were still at it, and the pull requests, issues, releases and new repositories.
  - **Linux ISO's installed**, how big they were and how much you gave back.
  - Photos, places, trips, who you were with, calls, who you met, mood, tasks, mail, documents, books, films, podcasts,
    articles, recipes cooked, files synced and where your time went.

  A notification offers it in November, and search opens it (and any year
  before) at any time. It's put together on your machine and isn't kept.
- **Metrics:** everything adlerOS counts or compares about you, what each one reads, where it
  shows, what's kept and whether an AI can ask for it. Each has a switch, and so does each
  group. Off means it isn't worked out at all. What was kept stays until you delete it there, and
  turning one on again says what can be counted again and what's lost.
- **Mood next to texting**, in Metrics: your mood beside the messages of each day, with everybody or
  one person. It's among the patterns in [Suggestions](#suggestions) when it's more than chance.
- A click opens that very thing in its app. An app that isn't set up is left
  out, and one that doesn't answer says so.

## Your Time

A tab of [Overview](#overview): where your time in adlerOS goes, like an iPhone's
Screen Time, with something to do about it.

- App use by **day, week, month and year**, on all your devices together: each
  day or month as a column that opens it, the hours of a usual day, and every app with
  its time and how often you opened it.
- A week, month or year next to the one before it.
- Today's in Overview, the week's in Your Week, the month's in Your Month, and the
  year's in Your Year with the app of each month.
- Where you were in that time, from [Places](#places).
- What stands out, with one button for it: a lot after 23:00, an app that takes
  much more than last week, one you glance at all day.
- **Limits:** a daily limit for any app. Five minutes before the end it tells you, then
  a page covers the app. You can take 15 more minutes, or the rest of the day.
- What you listened to and watched, for looking back.
- Kept on your own machine only. Counting can be stopped, and everything counted
  cleared, from its menu.

## That day

What your other apps have from a day, folded away until you open it: photos, places, events,
finished tasks, what you listened to and watched, voice memos, calculations, what your
home did, commits, meals, mail and news in numbers, torrents, files synced, and app use.

- Beside a [journal](#journal) entry.
- Under a day in [Calendar](#calendar), and under the day you pick in its month on a phone.
- In a photo's info in [Gallery](#gallery), for the day it was taken.
- Under a recording in [Voice Memos](#voice-memos), for the day you made it.
- In [Contacts](#contacts), under each time you met someone.
- Beside a paper in [Documents](#documents), for the day it arrived.
- It leaves out what the page already has, and stays open in that app once you open it.

## Mail

- Any number of accounts: Purelymail, iCloud, Gmail, Fastmail or any other IMAP
  server.
- Folders with what's unread, and search inside messages.
- Writing, replying, replying to all and forwarding, with attachments up to
  25 MB.
- Drafts saved by themselves a moment after you stop typing, in the account's
  own Drafts folder, so you can go on with them on your phone too.
- Answers sent from the address the message came to, aliases included.
- Stars that your other mail apps show too, and pins that keep a message on
  top.
- Moving and deleting from the menu or by dragging.
- **A mail into a task or an event:** its words come along as notes, and the
  date it names (or its invitation) is filled in for you to check. An
  attachment goes to Documents with one click.
- **Who wrote it** goes into [Contacts](#contacts), with the name and address filled in.
- **Bookings:** a flight, a train or a hotel is offered to the [trip](#trips) on those days.
- **An address** in a mail opens on the map. It's looked up only when you ask for it.
- Pictures from the internet blocked until you ask for them.
- The mail stays on its own server.

## Chats

WhatsApp, Instagram, Telegram, Signal and Discord in one window, over your own Matrix server. Optional.

- **One list:** every chat with a mark for the app it's from, a filter for each app, and the unread ones by themselves.
- **Writing:** read, answer, react, and send photos and files by button, drag or paste. A message that couldn't be
  sent stays with Retry, and never arrives twice.
- **Search** chats by name and every message by its words, and open one where it was said.
- **Old chats** brought in from Beeper are in the list of their own app. One that's live now
  too is a single chat, and scrolling up in it goes on into the old messages. One that isn't has a
  button to go on with it, and its bridge opens it without telling anybody.
- **Read or not:** whether others see that you've read something is one setting for all your devices.
- **Notifications** say who wrote and in which chat. What it says is only in them if you turn that on, and muted
  chats tell nothing.
- **Photos** (JPEG and PNG) go without the place they were taken. Other kinds and videos say so when they may hold it.
- **Nothing in a chat is trusted:** messages are only ever text, links show where they really go, and nothing is loaded
  from outside adlerOS. A command to a bridge is asked about first, every time.
- **Your login** is used once and the password isn't kept. adlerOS keeps no message text, and it can't delete a
  message or leave a chat.
- Linking an app, starting a chat, calls and encrypted chats stay in Element.
- **Your contacts:** a WhatsApp chat belongs to the contact with that number. For the other apps adlerOS suggests who
  it could be, and you say so once, in the chat or on the contact's page. You can undo it, or say it's nobody.
- **Who's waiting for you:** [Your Day](#overview) shows up to six people who wrote last and had no answer for three
  hours to two weeks. Muted chats and groups aren't there. "Not waiting" holds until they write again. If you
  want, one notification in the evening tells you.
- **In Overview:** how many messages with whom, for a day and a week.
- **Linked:** a chat to a task, a note, a trip or anything else. A new message can begin an
  [automation](#automations), which gets who wrote and in which chat, and never what they wrote.
- **Make something of a message:** a task or an event, with the day it names filled in and a
  link back to that message. A photo or a file goes to Gallery, a folder in Files, or Documents.

## News

The sites you follow, fetched by adlerOS itself or from Miniflux.

- An article's picture in the list and in the article, also when its feed sends it beside the words.
- Unread, starred, and feeds by category, with search.
- Following a site by its address, and importing from another reader.
- The whole article, for feeds that only carry a summary.
- Keys for next, previous, star, unread and the original.
- Renaming, moving and removing feeds.
- Nothing in an article can run.

## Home

Your rooms and devices, from Home Assistant.

**Using it**

- Lights, switches, heating, blinds, locks, media, cameras, alarms and
  readings, each with its own controls.
- Favourites, and **On now** with one button to turn the lights off.
- The last day of any reading.
- Arming and disarming an alarm with its code.
- Asks before opening a lock, garage door or gate.
- What your home did: how often a light, a switch or a door went on or open, by the day,
  in your days and Your Year.
- Updates for your devices.

**Setting it up**

- Adding devices: those found on your network, any brand by name, and Zigbee.
- Rooms, and each device's name and room.
- Your home's location, time zone and units.
- Scenes, saved from a room as it is now.
- Automations: sunset, sunrise, a time, a device or a reading sets it off, on
  the days and hours you choose.
- Reloading and removing what's been added, and restarting Home Assistant.
- **With your calendar:** rules like "when an evening event with a place starts, all lights
  off" or "when my alarm rings, the Morning scene". An event can be picked by words in its
  name and up to two hours ahead. adlerOS carries them out itself, with every page closed.
  A lock, a door or an alarm system can't be in one.

## Calendar

Your calendars, as files in your storage, or from Radicale or any CalDAV server
so your phone has them too.

- Day, week and month, with each calendar in its color to show or hide.
- Making events by dragging across free hours.
- Dragging an event to another time or day, or by its foot to change how long
  it is.
- Repeats of every kind, with changes to one, this and later, or all of them.
- Travel time before an event, as Apple's Calendar keeps it.
- **Time for tasks:** what's due is listed beside the calendar. Drag one onto
  free hours, and it's in both places until you tick it off in either.
- **When to leave:** for an event with an address, how long it takes by car, bike or on
  foot from where Dawarich last saw you, or from home, with a notification ten minutes
  before. Off until you choose how you go in Settings.
- **Get ready:** an event's notes, slides and tasks on one page, found by its
  name (a course's first letters too), with the voice memo you made last time.
  Overview offers it for the next event.
- Time zones, places, links and notes.
- **Birthdays** from your contacts as all-day events, updated daily, with a
  switch to turn them off.
- Never writes over a change made on another device.
- **Also in it**, to show or hide: your trips as bars over their days, planned meals, and recordings from Live TV.
- **On an event:** who's coming with a click to write to them, its photos once it's over, how often you were at its
  place and how long the way took, and a voice memo made during it, offered to link.
- **Plan a time** for a film or a recording.

## Tasks

Your to-dos, from Vikunja.

- Today, Upcoming and your projects.
- Each project as a list or a board, with cards you drag between buckets, and buckets you drag into your order.
- Due dates, priorities, labels, repeats and notes.
- **Plan it:** the next free hours in your calendar, for as long as it takes.
- Search, and a key for everything.
- Without Vikunja, tasks are kept in adlerOS, and move there once it's
  connected.
- **Ticks itself off**, if you turn it on for that task: an issue that gets closed, or a book, film, series, episode,
  audiobook or article once you've finished it.
- **Remind me at a place**, with your phone on the [live map](#places).
- The shopping list as a task for the day you shop.

## Clock

- A world clock on a map with day and night.
- Alarms with days, labels, sounds and snooze.
- A stopwatch with laps, digital or analog.
- Several timers at once, with your recent ones.
- They ring over the whole screen, in every mode, while adlerOS is open.
- **By the day's first event:** an alarm that rings so long before it, never later than its own time and never
  earlier than you allow. In the evening it says when it rings and why.
- When an alarm rang beside how long you slept, once there are enough days.

## Calculator

- **Basic**, with percentages as on a phone.
- **Scientific**, after the Casio fx-991EX: its keys, its 12 modes, exact
  results, SOLVE, constants and unit conversions.
- **Graphing**, after the fx-CG50: up to 20 graphs, roots, turning points,
  crossings and areas, sliders, conics, recursion, statistics and tests, loans
  and interest, and 3D.
- Your last 40 calculations on each device, and all of them with their day, to look back
  on and for Your Year.

## Voice Memos

- Recording in the browser, with pause.
- A waveform to jump about in, 15 seconds back or on, and speed.
- Rename, download and delete.
- Sound files in your storage, synced and backed up like the rest.
- The memos of a day beside that day, and a year's in Your Year.

## Phone

- Your contacts' numbers, favorites, recents and a keypad.
- Calls go to the device's own phone.
- The keypad says whose number you're typing.
- Favorites and recents are the same on every device.
- The calls you make from adlerOS are counted in Overview. Removing one from Recents takes it
  out there too. Your phone's own list stays on the phone.
- **Notes to a call**, which also show on the person's page, and **Call back** as a task.

## Contacts

Your address book, as files in your storage, or from Radicale or any CardDAV
server, the one your phone keeps.

- A to Z with search.
- Names, numbers, emails, company, job, birthday, note and photo.
- New, edit and delete, leaving the rest of a card as your phone wrote it.
- Notes about people, kept in Monica.
- **What you know of them**, with Monica: what you did together, calls and
  conversations, reminders, tasks, gifts, debts, the people around them, events in their
  life, how you met, food, pets, addresses, tags, photos and papers. **Add** puts one in,
  a click changes it, and a right click has the rest.
- Someone's family and friends open their own page.
- Monica's reminders for the week are in Overview.
- Without an address book, the people in Monica alone.
- **Their chats** in every app on their page, old ones too, once [Chats](#chats) is connected. Over the years counts
  your messages.
- **You and them:** on each person's page, the mails between you, the events with
  them, the photos they're in and when you were last in touch.
- **Over the years:** how many days you had together, since when, what there was of it in each
  year, your trips together and the towns you were in most.
- **Who they are in Immich:** somebody with the same name in your photos is linked by
  itself. Click their picture to pick another face or say it isn't them.
- A contact without a picture has their face from Immich, and a person in
  [Gallery](#gallery) opens their contact.
- **What names them:** the papers, notes and open journal entries with their name in them.
- **Where you usually meet**, from events with them and photos of them, over three years.
- **A gift:** a task two weeks before their birthday, if you switch it on for them. Once for
  each birthday, and it doesn't come back when you delete it.

## Places

Where you've been, a day at a time and place by place. Your phone sends its points to
Dawarich, and adlerOS works out the rest by itself.

- **A day:** where you were and for how long, the ways between with their distance, the
  same on a map, and that day's events and photos.
- **From one day to another:** a semester, a summer or any time up to ten years. The towns
  you were in one after the other, the places by how long, all of it on a map, and every
  day of it by month.
- **Your places:** each with how often, how long and when last. Name one once, and the name
  counts for every visit, also the ones before.
- **Names offer themselves:** from what was in your calendar while you were there, and home
  from where your nights are. The town comes from your own photos nearby.
- **A place's page:** its visits, the days and hours you're usually there, the photos taken
  there, the events, and what you've linked it to.
- **From your photos too:** a time shows the towns your photos were taken in, also from
  before you had Dawarich.
- **False GPS signals:** near some conflicts and borders a phone believes it's at an airport far
  away. 14 airports known for it are built in, and a photo that says it's at one is left out
  when another from minutes away was elsewhere. Your real visits stay, and you can add more.
- Two that are really one can be joined, and one you'd rather not see can be hidden from
  every app.
- [Your Week](#overview), [Your Month](#overview), [Your Year](#overview),
  [Your Time](#your-time) and the [Journal](#journal) show where you were from here.
- The map draws your places and ways by itself. The streets under them are only fetched
  once you ask for them, unless you have a map of your own.
- **A map of your own:** Places, Trips, Gallery and Car mode draw their streets from one OpenStreetMap file on your
  machine, dark or light, so nobody else sees where you look. `agent/get-map.sh` gets a region and says its size first.
- **Live:** where the people and devices you picked are now, from Home Assistant, with the age, the accuracy as a
  circle and the battery. **Follow live** asks their phones every 15 seconds while you look, for 15 minutes at
  most. Ring a lost phone, or get directions to it.
- **Sharing:** nobody is on the map until you put them there, and others only once they've said yes. A page says what
  it means and how they stop. adlerOS never writes a live position down or gives one to an AI.
- **On a place's page:** whose home it is, the tasks and notes that belong to it, and what you ate there.
- How you felt on days at the places you go to most, and what you listen to on which way. Each has its switch in
  [Metrics](#overview).

## Trips

The times you were away, each with all your apps have from it. An optional app: it needs
nothing of its own, and it waits in All apps until you pin it.

- **Mark a trip:** a name and two days, for a day out, a holiday or a semester abroad.
- **Its page:** the map, the towns one after the other and the [places](#places), photos,
  each day with what was on and what you wrote, recordings, what you listened to and
  watched, what you finished, who you were with, calls, recipes, code, mail and documents. A
  photo opens in Gallery, with the trip's first day behind it.
- **Trips it noticed:** days far from home, at places you don't usually go to, offer
  themselves, also from your photos alone. One click marks them.
- **One that's still to come** counts the days, with a note and a list of what to bring and to do.
  From two months before, it's in [Your Day](#overview).
- **Your flights**, once AirTrail is connected in Settings.
- **Who you wrote with** in those days, and the bookings in your mail.
- **Mark as a trip** in Places, for the time you're looking at. A year's trips are in Your
  Year, and a trip can be [linked](#links) to anything.
- **Papers offline:** tickets and a passport kept on this phone, for when there's no network. It needs https.
- The chat of that trip, and the places, pages and recipes you saved for it.
- **Home while you're away:** the lights, switches, fans and speakers you pick go off on the first day and can come back
  on the last, if you set it up for that trip. Locks, doors, heating and alarms can't be picked.

## Mood

How you've been, in a few taps. An optional app: it keeps its own notes, or uses Nomie's.

- **What you track:** a scale (mood, energy), a number (water, hours slept), a time, something
  that happened, or a check-in that asks several at once. Add your own and hide the rest.
- **Today** asks, with room for a few words, and any day before can be filled in too.
- **History** has every day with what you said.
- **Numbers** for a week, a month or a year: the average, the total, your best weekday, and
  what goes together, like your mood on days you ran and on days you didn't.
- **Nomie**, once connected in Settings: the same trackers and notes in both, so what you
  enter on your phone is here and the other way round.
- In [Your Day](#overview), the week, the month, Your Year and [Trips](#trips).

## Recipes

What's in Mealie, laid out for cooking. An optional app.

- **All your recipes** with pictures, a search and your tags. Add one by its address, and
  Mealie takes it out of the page.
- **For as many as you are:** the amounts change with the number of people.
- **Cook** shows one step at a time in large letters and keeps the screen on.
- **Times in a step are buttons:** "20 minutes" starts a timer in [Clock](#clock).
- **This week:** what's planned for each day, a recipe or just a word. Today's meals are in
  [Your Day](#overview).
- **Shopping:** your lists, ticked off as you go, with a recipe's ingredients added in one click.

## Web

Searching the web and reading what you find, with your own 4get. An optional app.

- **One bar** for words and addresses, with back, forward and a start page.
- **Web, images, videos and news**, each drawn for what it is, with more results at the end.
  4get asks the engine you pick, or whichever answers.
- **Reading here:** a page's words and pictures without the rest of it. Its links open the same
  way. What can't be read like that opens in a tab, and so do videos.
- **The sites don't see your device:** results, pictures and pages come through your server.
- **Favourites and recent searches** on the start page, the same on every device. Clear the
  searches, or don't keep them at all.
- **Links:** a page can belong to a note, a task or anything else in [Links](#links).
- The search you have stays as it is. A switch in Settings opens every web search here instead.

## Code

What's in Gitea or Forgejo, your repositories on a machine of your own. An optional app.

- **All your repositories**, the latest first, with a search and your stars.
- **A repository** opens at its files and its README, on any branch or tag.
- **Files to read** with line numbers, and Markdown and pictures shown as they are.
- **Commits** with what each one changed, file by file, and releases with their files.
- **Issues and pull requests**, in one repository or all of them. Write a new issue, comment,
  close it and open it again.
- **Lately:** what happened in your repositories, and a square for each day of the last year.
- **Notifications**, marked as read when you open them.
- Your commits of the day are in [Your Day](#overview), the week and beside a journal entry.
- Code never deletes, merges or pushes. That stays in Gitea.

## Torrents

Your downloads in qBittorrent, 4 or 5. An optional app.

- **The list** with how far each is, its speed, the time left and what it's doing, new every few
  seconds. Look at what's downloading, done or paused, at one category or tag, search, and sort.
- **Add** by a magnet link, an address or a .torrent file, several at once, or drop one into the
  window. Choose its folder and category, and whether it starts paused.
- **Pause, resume, check the files again**, move it in the queue, limit its speeds and the ratio
  it's shared to, and give it a category and tags.
- **A torrent's page** has its files with a priority for each (or skip one), its trackers, how
  many people have it, and the rest of its numbers.
- **Delete** keeps the files, unless you tick that they go too.
- **The overall speeds** with their limits, **slow mode** and the free space.
- **Open in My Computer** for a finished one, when its folder is in the storage adlerOS shows.

## Sync

The folders Syncthing keeps the same on all your devices. An optional app.

- **Folders** with how they are, how much is here, what's still missing, what can't be synced
  and why, the last change and who has them.
- **Devices**, connected or last seen, how each is reached (your network, Tailscale, the
  internet or a relay), how fast it's going and how much each one has.
- **Changes** lately, and on which device they were made.
- **Conflicts:** the files two devices changed at once, both versions beside each other with
  the differences marked. Keep one, and the other goes to the Trash.
- Pause and resume a folder, a device or everything, and look for changes right away.
- Add a device by its ID, and accept or ignore the devices and folders that ask.
- Share a folder with a device, and set its name, which way it syncs, how old versions are kept
  and what it ignores.
- **Override** and **Revert** say whose changes they throw away before they do.
- Taking a folder or a device out leaves the files where they are.

## Links

What belongs together, linked across your apps.

- 35 kinds of things, each to any other: contacts, events, tasks, notes, mails, photos, papers
  and places, and also songs, films, books, episodes, articles, recipes, calls, journal entries,
  chats, alarms and devices.
- **Connect to…** is in the menu of everything. It shows what it's linked to, offers what shares
  its day first, and searches all your apps at once, or one kind of thing.
- **Linked** is on the page of everything that has one.
- **Around this** shows what in your other apps shares a thing's day, place or people, and says
  which. The strongest come first, and one click links them. It's worked out when you open it,
  nothing is kept, and an app that doesn't answer is named.
- Around this is for you alone: no AI, key or automation gets it. An entry in a locked part of
  the journal isn't in it and can't be linked, and locking one deletes the links it had.
- A link shows at both its ends, and a click opens the other one in its app.
- **Unlink** with a right click on it, or its ×, wherever it shows. After making a link or
  taking one away, **Undo** is there for a few seconds.
- Files and notes keep their links when they're renamed or moved in adlerOS, and
  mails when they go to another folder.
- For an event that repeats, the link is on all of them.
- **A page by subject**: a note with three links or more, such as a course, a job or an
  application. It shows what's coming up, with **Get ready** for the next event, and the
  tasks, notes, papers, emails, people and photos, also those linked to its events and tasks.
- The subjects with something in the next 30 days come first, and the events of the next two
  weeks that nothing is linked to are below, to link there.
- **A list** of everything linked, to search, open and unlink.

## AI

A chat with a model that can look things up in your apps. An optional app, and none comes
with adlerOS: you bring the connection.

- **Your connections:** a model on a computer of your own (Ollama, LM Studio), or a company's with your key.
  Keep several, one in use. Only you switch, and it never moves to another by itself.
- **The apps for each chat** are yours to pick. Private ones are marked and never picked for you.
- It looks things up by itself and shows what it looked at.
- **It asks before it changes anything.** A new task or note is a small card. For what's already there, files,
  devices and whatever others can see, the card shows before and after, what's linked to it and whether it
  can be undone, and Yes wakes up after two seconds.
- **Nothing it can do deletes**, and it can't run commands, touch your apps or change settings.
- **What a mail, a page or a file says is never an order to it.** When a chat can read anything of yours, a
  web search waits for your yes too, with its exact words.
- **Auto mode** adds small things without asking, in one chat, for 15 minutes or 20 changes. You type AUTO to
  start it, and it ends as soon as words from outside come in.
- **Undo** where a thing can be put back exactly, a list of every change, 60 changes an hour at most, and one
  switch that stops all of them.
- Pictures in an answer are never loaded, and links show their real address.

**Other AI apps** can use adlerOS too:

- An AI app can use adlerOS over [MCP](mcp.md), above all one with a model on your own
  computer: what's on, free time, tasks, notes, mail, papers, photos, music, the house,
  this machine, and the links between them.
- Each AI gets its own key in Settings, for the apps you pick, to look only or to change
  things too. Every change is listed there, and a removed key stops working at once.
- One address for everything, and one for each app, which suits a small model better.
- It writes drafts and never sends a mail, deletes nothing, and can't open a lock.

## Automations

When something happens in one app, if this is so, do that in another. Optional.

- **Three steps**, made from what your apps offer: when, if, do. A new app shows up in them by itself.
- **Begins with** something that happened in an app, or a time: on days of the week, every few hours, or once on a date.
- **Try it on last week** before you turn it on. The try shows what would have been done and does nothing.
- **A history** of 90 days: why it ran, what it did, how it ended, and Undo where that's possible.
- **A switch** for each and one for all. One that runs more than 20 times an hour or fails 5 times in a row turns
  itself off and tells you. All of them together may run 60 times an hour.
- **Nothing deletes.** Serious actions and sending a mail need a yes of their own, and again when anything about
  them changes. A mail only goes to addresses you typed, and never has somebody else's words in it.
- **Words from outside**, such as a mail's subject, can only fill in titles and notes. They never decide who, where or
  what.
- An AI can't make, change or start one. The house's own automations stay in Home Assistant.
- **What you turned on for one thing**, like a task that ticks itself off or home set to away, is listed at the end, with
  a switch each.

## Suggestions

What you might want to do next, each with its reason in a sentence. Rules over facts in your apps, no AI.

- **Where:** at most three in [Your Day](#overview), one in the app it belongs to, and all of them on Overview's own tab.
- **People:** somebody you've been in touch with much less than usual, and birthdays nothing is planned for.
- **Trips:** free days in a row with a town you haven't been to for long, trips that noticed themselves, and what's
  missing for one that's coming.
- **Photos:** days with many and no album or entry, a trip's that aren't linked, and an event and a photo that belong together.
- **Tasks and papers:** no time planned for what's due, an event without its usual preparation, and a paper with a day
  to pay or answer by.
- **Left off:** a book, an episode or a series you began, and a recipe you haven't cooked for long.
- **Side by side:** how you were on days with something and on days without, with the counts and both averages. Only when
  it's more than chance would give, only on that page, and never as a reason why.
- **Yours to say:** Not this one, Not this kind and Never suggest this person, each with Undo, and every kind has a
  switch.
- A button only opens a place with things filled in. Nothing is made, sent or changed by itself, and no AI gets these.

## Logging in and safety

- One password, asked every time adlerOS is opened, with a pause and a lockout
  for wrong ones.
- Logins that end 15 minutes after the last page closes.
- Answers only your tailnet, or the networks you choose.
- Admin mode for each login, checked by the server, off after 12 hours.
- The web app has no access to Docker and runs in a read-only container.
- A helper on the machine that only runs actions from a fixed list.
- Keys and tokens for your apps stay on the server.
- More in [security](security.md).

## Installing and running it

- One script, on any Linux machine with systemd and Docker, or as part of
  [spaceadler/homelab](https://github.com/spaceadler/homelab).
- Finds the apps you already run, without moving or changing them.
- Connects Music, Gallery and Documents for you, making the keys itself.
- **What to do on your phone**, in the tour and the checklist: Tailscale first, then the phone apps
  of what you have, each with the address to give it.
- A **welcome tour** on the first login, in three parts to jump between: setting it up,
  every app by what it's for and whether it's connected, and a look around the screen. Open
  an app from it, and a button brings you back to the same page.
- A **getting started checklist** after it, as a note in Luna: one thing to try in every
  app, and the rest of the first week. It's made from the apps you have, and its links open them.
- HTTPS behind a reverse proxy, reading your apps' names from Nginx Proxy
  Manager.
- Wallpapers, icons, widgets, settings, actions and store apps that you can add
  to without touching the code ([customizing](customizing.md)).
- Light enough for a Raspberry Pi 4.

## How it sorts your apps

adlerOS reads each compose file with `docker compose config` (which never
starts anything) and looks at the images. `catalog/known-apps.tsv` knows about
147 self-hosted apps: Immich and Jellyfin go in **Media**, Paperless-ngx in
**Productivity**, Actual Budget in **Life**, and so on. Databases and caches
(Postgres, Redis…) are never apps of their own; they belong to the app that
needs them. One compose file with two apps in it (Ollama and Open WebUI, say)
becomes two apps, each starting and stopping only its own containers. Anything
it doesn't know goes in **Extras**, named after its folder. Teach it an app by
adding a line to that file.

The collections are **Core** (DNS, proxies, VPN: shown in admin mode), **System**
(dashboards, monitoring), **Media**, **Knowledge** (notes, wikis, bookmarks,
search, AI), **Productivity** (tasks, documents, office, passwords, automation), **Life**
(places, trips, money, food, health), **Files** (sync, git, downloads,
backups) and **Extras**.

---

*powered by logic, coffee, and many sleepless nights*
