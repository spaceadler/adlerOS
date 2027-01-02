# How adlerOS stays safe

adlerOS can start, stop, install and delete the apps on your machine, so it
deserves a clear picture of what it can and can't do, and what someone could
do with it.

## The pieces

1. **The web app** (`app/`, the `adleros` or `homelab-os` container) is what
   your browser talks to. It runs as your user, in a **read-only** container
   with **no capabilities** and `no-new-privileges`, and has **no access to
   Docker** or to the rest of the machine. It can read: its own folder, the
   app registry and catalog (read-only), the actions list (read-only), and,
   in a homelab, `homelab.env` and the backup folder (read-only). It can write
   only its own `data/`.
2. **The helper** (`agent/agent.py`) runs on the host, as your user (not
   root), only when systemd sees a request in `data/agent/queue/`. It runs an
   action **only** if it's in the actions list, with every parameter matching
   its pattern, and runs commands **without a shell**, so a value can't sneak
   in a second command. Requests must be small, plain files owned by you, and
   are never followed through a symlink.
3. **Root** is used for exactly two things: restart and shut down, through
   `sudo` to a root-owned copy of `agent/power`, allowed by one rule in
   `/etc/sudoers.d/` for exactly those two arguments. (A homelab adds its
   backup script the same way.)

## Logging in

- One password (`OS_PASSWORD`, or what you set in Settings, stored as a
  scrypt hash). A login is a signed cookie (HMAC), `HttpOnly`,
  `SameSite=Strict`, and `Secure` over HTTPS.
- It asks for the password every time adlerOS is opened: a new tab or
  window, the browser started again, the home-screen app launched. A reload
  of a tab that's in goes straight back in. The cookie is the browser
  session's (gone when the browser closes), and the server ends a login no
  request has come with for 15 minutes; an open page asks every 4 minutes,
  in the background too, so one in use never runs out. A new tab of a
  browser whose login is still going carries on with that login (tabs share
  its cookie), so its admin mode stays. Which logins are still going is kept
  in `data/logins.json`, so one that was logged out or left idle stays over
  when adlerOS restarts.
- Wrong passwords are slowed down (a second each), and too many lock that
  address out for a while.
- Changing the password logs out every other browser.
- A change only counts when it comes from adlerOS's own page: the browser
  says where a request started (`Sec-Fetch-Site`, or `Origin` in older
  ones), and anything another page started is refused. Cookies alone don't
  stop that, since every port of this machine and every name under your
  domain is the same "site" to a browser, so a page in any of your apps
  could otherwise post to adlerOS while you're logged in.

## Share links

**Copy share link…** in My Computer makes a link (`/s/<code>`) that
downloads one file **without logging in**, for a day, a week or a month.

- Only those adlerOS answers at all can use one: `ADLEROS_NETWORKS` (below)
  comes first, for share links as for everything. With `tailscale`, that's
  anyone on your tailnet who has the link; with `anyone`, anyone who can
  reach the machine.
- The code is 18 random bytes from the browser (`crypto.getRandomValues`),
  made there so the link can be copied on the click itself; the server only
  keeps codes it's sent by a logged-in page of its own, in
  `data/share-links.json` (readable by you alone).
- A link names its file by its place and path, looked up at each download:
  moved, renamed or deleted, the file is no longer what it gives. Expired
  and stopped links answer 404.
- Anything you can download can be shared, Root's files included (an
  `.env` too): a share link hands it to everyone on your tailnet who gets
  the link, without a password. Think before sharing from Root.

## Who it answers

`ADLEROS_NETWORKS` decides who even gets the lock screen: `tailscale` (your
tailnet's devices), `anyone` (anyone who can reach the machine, your Wi-Fi
included), or addresses and networks. Anyone else gets no answer at all;
through your reverse proxy, it's the visitor the proxy names that counts, so
the proxy isn't a way around it. `install.sh` picks `tailscale` when the
machine is on a tailnet. In a homelab it's `tailscale`, and ufw keeps port
8686 shut on the LAN as well.

If adlerOS opens on its own address but not through your reverse proxy, and
its log says a `172.x` address isn't on `ADLEROS_NETWORKS`, Tailscale is
handing the proxy's container its Docker network's gateway in place of each
visitor (its firewall rules came before Docker's at boot).
`sudo tailscale set --snat-subnet-routes=false` stops that; the homelab's
`install.sh` sets it unless the machine shares subnet routes.

## Admin mode

Restart, shut down, deleting apps, and stopping, restarting, updating or
removing core apps (DNS, your reverse proxy, passwords: Pi-hole, Nginx Proxy
Manager, Vaultwarden…) need **admin mode**, which only your password turns
on. A core app stays one wherever you put it on the home screen. The server
checks it on every request, so it isn't just hidden buttons: a stolen login
cookie alone can't reboot the machine or delete an app. It's on for **one
login only**: each browser or device turns it on for itself, with the
password. It goes off when you switch it off, when that login ends (logging
out, or 15 minutes with no adlerOS page open), when **12 hours** pass, or
when adlerOS restarts (it's kept in memory).

A **maintenance schedule** (Settings → Maintenance) is the one thing that
acts later without it: setting one takes admin mode, and from then on that
script runs at its times as if you'd pressed Start, admin mode on or off,
until you change or remove the schedule (admin mode again). It runs only the
fixed maintenance actions, through the same helper and root-owned copies.

## The terminal

The Terminal window is a real shell on the machine, as you, and you're in
the `docker` group, so it's as good as root. That's why it has two locks:

1. **It's off unless you switch it on on the machine**: `ADLEROS_TERMINAL=on`
   in `.env` (or `homelab.env`), then `./install.sh`, which installs its host
   (`adleros-terminal.path` and `.service`). adlerOS can't change that file,
   and with it off the host isn't even installed.
2. **Admin mode**, which only your password turns on, checked by the server
   when a terminal window connects and every 2 seconds while it stays
   connected. With it off the terminal isn't even
   shown, and switching it off closes every open shell (unless another
   device still has it on). Opening one asks for nothing more, so admin mode
   left on is a shell for anyone at that login: switch it off when you're
   done. If you don't, it goes off by itself after 12 hours or when the
   login ends; then your shells keep running, out of reach, until you turn
   it on again and Terminal takes you back to them.

The shells run in `agent/terminal.py` on the host, started by systemd when a
session is asked for and stopped when the last one ends. What you type and
what the shell prints pass through the session's own socket,
`data/agent/term/<session>/sock`, which only you can open; the page reaches
it through one WebSocket per window, which the server takes only from
adlerOS's own page (its `Origin`, as for every change) and only in admin
mode. The host keeps the last 1 MB a shell printed, for a window that
connects again. A session ends when its shell exits or when it's closed; any
number can run at once.

A picture pasted into a terminal is sent to adlerOS (in admin mode, for a
session that's open; only PNG, JPEG, GIF and WebP, by what's in the file, up
to 25 MB) and kept in `.pasted` in your storage, readable by you alone. One
older than a day goes the next time you paste a picture.

The honest limit: with the terminal on, someone who took over the web app
itself (not just a login) could ask the host for a shell, since the host
trusts adlerOS's requests. Leave it off unless you use it.

## Files

The Files window has three places, each mounted into adlerOS's container on
its own, and nothing else of yours is:

- **Desktop** (`DESKTOP_DIR`, a homelab's `mailbox/`) and **User**
  (`STORAGE_DIR`), read-write.
- **Root** (`FILES_ROOT`, or the whole homelab), **read-only**. adlerOS can
  read everything in it (compose files, `.env` files, `homelab.env`), so
  anyone logged in can too: choose `FILES_ROOT` with that in mind, or leave
  it empty. A homelab's Root includes its secrets; that's the trade for
  being able to look at your own homelab from adlerOS.

Changing Root doesn't happen in the container at all. adlerOS writes what it
wants done into `data/agent/files/<request>.json` and queues the `files-root`
action; the helper runs `agent/files.py`, which refuses unless
`ADLEROS_TERMINAL=on` on the machine (adlerOS can't change that), checks
every path again on the host, and makes the change as you. The server asks
for admin mode first, and the page warns you once per admin session. With
the terminal off, Root stays read-only whatever happens to adlerOS.

Every path is checked to stay inside its place, links leading out of one are
refused, uploads are written next to the target and renamed into place, and
files are only ever *shown* in the browser when they can't run code (images,
video, audio, PDFs, plain text); anything else, HTML and SVG included,
downloads. Deleting moves things to a `.trash` folder rather than erasing
them.

## Apps in windows

In desktop mode an app opens inside adlerOS's page (an iframe), so it's still
the app's own page, on its own address, with its own login: adlerOS can't see
into it, and it can't see into adlerOS (they're different origins). adlerOS
only asks the app's server for its headers first, to honour an app that
forbids being framed (`X-Frame-Options`, CSP `frame-ancestors`); those open in
a tab instead. adlerOS's own page may frame any web page (`frame-src http:
https:`), since an app's page can redirect to its login or to HTTPS; it still
runs only its own scripts.

**Navidrome**, if you give Music your login (`NAVIDROME_USER`,
`NAVIDROME_PASSWORD` in the settings file): the password stays there, and
what goes to Navidrome is Subsonic's token (an MD5 of the password and a
fresh salt each time), over your Tailscale address unless you set
`NAVIDROME_URL`. Use an account of its own if you'd rather Music couldn't
do more than play.

**Gallery** asks Immich with `IMMICH_API_KEY`, which stays on the server:
the page asks adlerOS, and adlerOS asks Immich only for the timeline,
albums, people, places, the map's points, memories, one photo's details
and faces, search, thumbnails, videos, originals and album zips, each id
checked. A key that may only read is enough for that. A photo's menu can
also favorite, archive, trash (Immich's Trash, kept 30 days) and add to
albums, if the key may (`asset.update`, `asset.delete`, `albumAsset.create`,
`album.create`); without those, Gallery only reads, and the menu says why.
The map's tiles come from CARTO (OpenStreetMap's map): your browser asks
them for the part of the world you're looking at; no photo goes to them.

**Documents** asks Paperless with `PAPERLESS_TOKEN`, which stays on the
server, for the list, one document's details and metadata, its thumbnail,
preview and original, and the tags, correspondents and types; files you
add go to Paperless's own upload. The token is your Paperless user's, so it
may do what you may there; Documents only reads, and adds what you give it.

**Tasks** asks Vikunja with `VIKUNJA_TOKEN` (or a session from
`VIKUNJA_USER` and `VIKUNJA_PASSWORD`, kept in memory, logged in again when
it runs out), which stays on the server: projects, their views and
buckets, tasks, labels, and the changes you make to them. A change is made
to the task as Vikunja has it then (fetched first: Vikunja's update would
otherwise clear what it isn't sent). Before it's connected, the same is
kept in `data/tasks.json`, readable only by you; once it is, those move to
Vikunja and the file is put aside.

**The AI app** is held by what it can reach and not by what it's told. Its tools are the ones over
MCP. None of them deletes, runs a command or reaches an
admin address, and a tool nobody gave a level is refused. A change runs only after a yes to that
very card, once, with the arguments that were shown, and not if the thing changed in between.
Text from outside (mail, pages, documents, files and more) is framed for the model as content.
Since a model can still be talked into things, whatever sends words out waits for a yes in
every chat that can read something of yours. Keys and chats are in `data/ai.json` and
`data/ai.db`, readable by adlerOS's user only. A key is sent to the address it was given for and nowhere
else, over https or to your own network.

**Chats** is full of other people's words, so nothing in it is trusted. Messages are drawn as text,
only pictures, films and sound open in the page, and everything else is a download. Its token
is in `data/`, readable by adlerOS's user only, and never follows an address that sends it on.
What looks like a command to a bridge is refused until you say yes to it, and no AI gets to see your
chats, the notifications about them or what they're linked to. Whose a chat is counts only when you said so or
when exactly one contact has its number. A name somebody gave themselves is a guess.

**Automations** run without you, so they're held tighter than the AI app. They can't delete, and can't be made or
changed by an AI or a key. What somebody else wrote only goes into the titles and notes on a fixed list, never into
an address, a path, a device or a command, and that's checked when one is saved and every time it runs. Serious
actions need a yes to exactly that action. They keep what they did in `data/automations.db` for 90 days.

**The live map** shows only who you put on its list, in `data/live-map.json`, with the day somebody else agreed. Where
anybody is stays in memory for a few seconds, and isn't in a file, a log or the register. No AI or key gets it. A phone
can be sent three things and nothing else: to say where it is, to ring, and to stop ringing. **Directions** opens
Google Maps with that one place, as Navigate in Car mode does.

**What a chat or a mail can become** (`/api/keep/`) is for the page only as well. Somebody else's words are shown or filled
in for you to check, and nothing is made, linked or looked up without your click, except the gift task you switched on.
A file's name can't name a folder or a hidden file and never replaces one. An address goes to the address server
(`GEOCODE_URL`) only when you press Look it up.

**What the time part does by itself** is what you turned on for one thing, and it happens once. Away at home can only
switch lights, switches, fans and speakers on or off, and a switch named like a door is refused. A reminder at a place
writes no position and no time down, isn't mailed and isn't told to an AI. `/api/time/later`, `/task`, `/away` and the
others for it take only the login in the page.

**Papers kept offline** are in that browser's own storage, not encrypted by adlerOS, and stay after logging out. Only PDFs,
pictures and plain text are kept, and the service worker answers only for `/static/papers/`.

**Metrics** answers only the logged-in page: no AI, key or automation can look at the list, change a switch or see your mood
next to your messages. Messages are counted by day, chat and who wrote, never with their words. When the file with the
switches is damaged, everything in it counts as off.

**An old chat is joined to a live one** by its id in the app, never by a name. The bridge is told to open a chat only when
you press the button, and only ids of the right shape are put in that command.

**Suggestions** are for the page only, and no AI or key can ask for them. What they were worked out from stays in memory.
`data/suggestions.db` keeps a kind, a key and a day of what you said no to or were shown, never a name or a reason.

**AI keys** let an AI app in at `/mcp` without a login ([AI (MCP)](mcp.md)). Making one needs
admin mode. A key only works there, for the apps you picked, and only `data/mcp.json` has
its hash, never the key. It can't send mail, delete, open a lock, use admin mode, or read
Root, hidden files, files named like a secret or locked journal parts. What was changed with
your keys is in `data/mcp-log.json`. Twenty wrong keys in a minute shut a client out for a
minute. Changing your password doesn't end the keys, so remove those yourself.
**Your Time** keeps how long each app was in front of you, by the hour, and the
names of what you played, in `data/time.db`, readable only by you. Nothing of it
leaves the machine. Its menu stops the counting and clears what's kept.
**Calculator** keeps every calculation with its day and result in `data/calculator.db`,
readable only by you, for your days and Your Year. **Clear history** in it clears them.
**Home** keeps how often each light, switch or door went on or open and for how long, by
the day, in `data/house.db`, also only yours. Motion and people aren't counted. **Voice
memos** are looked back on by their files' names and times, and nothing about them is kept.
**Torrents** and **Sync** are counted every five minutes in `data/counts.db`, only yours too: when
a torrent was done and how big it is, and how many files changed in each synced folder and on
which device. The names of torrents and files aren't kept. None of it leaves the machine.
**Places** keeps the points your phone sent, the places in them and the names you gave, in
`data/places.db`, readable only by you. The points come from Dawarich, asked by the server
with its API key (`data/dawarich.json`, also only yours), which the page never gets. Towns
come from your own photos in Immich, whose places and times are kept in the same file, so no
address is looked up anywhere. The one thing that
goes outside is the street map, once you press **Show the streets**: your browser then
fetches it from CARTO, which sees which area you look at, but not your points. Points you
delete in Dawarich stay here if they're more than two days older than the newest one.
**When to leave** is off until you choose how you go. Then the server asks OpenStreetMap's
servers for an event's address and the way there, so they learn both ends of the trip,
rounded to about a metre, and nothing else about you. `GEOCODE_URL` (Nominatim) and
`ROUTE_URL` (OSRM) in the settings file point it at your own instead. Addresses that were
looked up are kept in `data/addresses.json`, readable only by you.
**Contacts** keeps which person in Immich a contact is, in `data/contacts-faces.json`,
readable only by you.
**Links** between your things are in `data/links.db`: their names and where they
are, not what's in them.

**Trips** keeps each trip's name, days, note and list in `data/trips.json`, and AirTrail's key,
if you connect it, in `data/airtrail.json`. Both are readable by adlerOS's user only.

**Mood** keeps what you say in `data/mood.json`, or in Nomie's own database once you connect it.
Its login is in `data/nomie.json`, **Recipes**' token for Mealie in `data/mealie.json` and
**Code**'s for Gitea in `data/gitea.json`. The page never gets any of them, and only
adlerOS's user can read the files.

**Torrents** keeps your qBittorrent login in `data/qbittorrent.json`, readable by adlerOS's user only,
and the page never gets it. A login qBittorrent refuses isn't tried again by itself. The address of
a .torrent file is fetched by adlerOS and not by qBittorrent, at most 10 MB, so the site it's on sees
this server's address (a VPN around qBittorrent doesn't cover it). An address on the internet can't
lead into your own network. One in your own network works when you give it, and never when an AI does.
Deleting files takes a tick of its own each time, and an AI can't delete at all.

**Sync** keeps Syncthing's API key in `data/syncthing.json`, with the devices you ignore. That key
may do everything in Syncthing, so it stays on the server, and neither the page nor an AI gets it.
adlerOS changes one folder or one device at a time and never writes the whole configuration
back. It can't set a command to run for old versions, and a folder in a new place needs admin
mode, because Syncthing would write there whatever another device sends.

**Web** sends what you search for to your own 4get, which asks the search engines. Pictures and
the icons of your favourites are fetched by 4get, and a page you read by adlerOS, so a site sees
your server and not your device. Both are only asked for addresses out on the internet, and a
page can't lead adlerOS into your own network with a redirect either. A page is cut down to its article and shown in a frame where
nothing runs, at most 5 MB of it. Your favourites and recent searches are in `data/web.json`,
readable by adlerOS's user only. Searches an AI makes over MCP aren't kept there.

**Live TV** keeps your ViniPlay login in `data/viniplay.json`, readable by adlerOS's user only. The
page never gets it: the server logs in, and passes the guide, the logos and the recordings on.
ViniPlay itself keeps its passwords readable in its own database, so give it one you use nowhere
else. A channel from a playlist on the internet can't lead to an address in your own network.

**Music's stations** are addresses you added (data/radio-stations.json).
The server opens only those: a station's stream (or its playlist, to find
the stream) is fetched and passed to your browser as it comes, so an
http:// one plays on an https:// page, and your browser never connects to
the station itself. Its logo is looked for once (in the background; again
after a week if there was none): radio-browser.info is asked by the
station's address and name, and the station's own pages (the address the
directory or its stream gives) are read for one. Only public internet
addresses are fetched (not this machine, your network or the tailnet, nor
a redirect to them), and only a picture (checked by its first bytes, at
most 2 MB) is kept, in data/radio-logos/, and served from there, as an SVG
with scripts blocked.

**Calendar** asks your CalDAV server with `CALDAV_USER` and
`CALDAV_PASSWORD`, which stay on the server: what calendars there are, and
their events (PROPFIND and REPORT), and changes to them: an item fetched
as it is (GET), changed, and put back (PUT, or DELETE) only if it hasn't
changed since (If-Match; a new one only where there's none: If-None-Match),
only at the paths of your calendars there. It follows a redirect only on
the same server, so the login goes nowhere else. Your browser gets the
events of the days it shows, nothing more.

**Mail** logs in to each account's IMAP server with the login you gave it,
kept in `data/mail.json`, readable only by you, and never sent to the
browser. The connection is always TLS with the server's certificate checked;
if that fails, the password isn't sent. A refused login isn't tried again for 5 minutes, so
it can't lock the account.

A message can come from anyone, so an HTML one is kept apart three ways: the
server rewrites it (no scripts, frames, forms or event handlers; links open
in a new tab and show where they go), sends it with a policy that lets it
load nothing, and the page shows it in a sandboxed frame without scripts.
Pictures from the internet load only when you ask, for that message.
Attachments always download, never open in adlerOS's page.

What you write goes only to that account's own server for sending (SMTP), over
TLS checked the same way, and only from the addresses you gave the account.
The message doesn't name this machine or adlerOS, and its time is in UTC. The
server you send through still sees your internet address, as with any mail app,
and may write it in the message.

**Notifications by email** are off until you turn them on in Settings. They go the same
way, from the account you choose to the one address you give, and carry what the
notification says, so an event's title or a paper's name leaves your machine for that
mailbox. Anyone logged in to adlerOS can change the address, as they can write from Mail.
These do say they're from adlerOS, and no more than 20 an hour go out, a danger at home
aside.

**Connecting them** (`install.sh`, in a terminal, through
`agent/connect.py`) makes those keys with each app's own API, at the
address adlerOS knows it at: Paperless's token from a login (in a homelab,
the admin login its `install.sh` made), an Immich key that may only read,
made in a session that's logged out straight after, and Navidrome's login,
checked with a Subsonic ping. Where Immich or Navidrome has no admin yet,
it offers to make yours, with the email, name and password you type. The
passwords you type go only to the app and aren't saved, except Navidrome's,
which Music needs; the keys are written into the settings file in place,
readable only by you.

Without a key or token, **Gallery and Documents** read only their own
folder in your storage (`GALLERY_DIR`, `DOCUMENTS_DIR`), the same files My
Computer can open: a list of what's in it, and for Gallery a photo's small
EXIF thumbnail (only pictures, only inside that folder, served with
`sandbox`). Nothing goes to Immich or Paperless until you connect them.

**Notes** (Luna, Notepad) are yours, but may come from anywhere (a vault
someone shared). Their HTML is rebuilt from an allowlist, never inserted as
is: formatting tags and their plain attributes, with no scripts, forms,
event handlers, ids or classes, and style only for how text looks (no
`position`, `url()` or `!important`). Links go where Markdown links go. A
picture may come from the internet (`img-src https:`), which tells that
site you opened the note (no referrer is sent). An `<iframe>` must be
another site over HTTPS, and is sandboxed.

**Firefox** from the store is a whole browser on the machine: whoever reaches
its port can browse as the machine, and its web interface can give a root
shell inside its own container. It has no login unless you add one
(`CUSTOM_USER` and `PASSWORD`). Keep it on your own network or VPN.

## What adlerOS reads and touches

- **Discovery** (standalone) reads every compose file in `COMPOSE_ROOTS`
  through `docker compose config`, which interpolates its `.env`. adlerOS
  keeps only service names, images, published ports and `depends_on`; never
  environment values or secrets.
- **Import** from the browser only takes compose files under your home
  folder, and never one in a folder the web app can write to: its own
  `data/`, and Files' Desktop and User. The same goes for looking for apps,
  and the helper won't start one from there either (it will still stop or
  remove it): otherwise whoever had adlerOS could upload a compose file of
  their own and run it. Import shows you the compose file's text (not its
  `.env`).
- **Your Year** opens Navidrome's database in the homelab, to read only, for
  the plays of the user in `NAVIDROME_USER`. It also asks your other apps for
  their counts. It isn't kept, beyond an hour in memory. Of your emails it
  reads who they were to, and nothing of a locked journal part.
- **Logs** show what an app's containers printed, which can include things
  apps log (addresses, usernames).
- **Store apps** get new random passwords in their own `.env` (only you can
  read it).

## What a compromised adlerOS could do

If someone took over the web app (a bug, or your password), they could still
only queue actions from the list. That means they could:

- stop, start, restart, update or delete your apps (data stays; delete only
  removes containers);
- install a store app, or start a compose file already in your home folder;
- with admin mode on (or your password): restart or shut down the machine,
  or schedule the maintenance scripts;
- with the terminal switched on (on the machine): get a shell (see above);
- read, change or delete files in your Desktop and storage folders, and read
  Root (through Files);
- with the terminal switched on and admin mode: change Root too.

They couldn't run their own commands, read your files beyond what's above, or
reach Docker directly. Your user is in the `docker` group, which is as good as
root, so the helper's checks are the real fence: keep `agent/actions.json`
short, and review what you add to it.

## On the network

adlerOS speaks plain HTTP on port 8686 and is meant for your own network or a
VPN such as Tailscale. **Don't forward it to the internet.** For HTTPS, put it
behind a reverse proxy you already trust (the homelab's nginx does, when it
has a certificate; see [standalone](standalone.md#https-behind-a-reverse-proxy)
for any other), at a name that points at your private address. It believes a
proxy's `X-Real-IP` and `X-Forwarded-Proto` only from this machine and
`ADLEROS_TRUSTED_PROXIES`, so nobody else can dodge the login lockout by
claiming to be someone else. The proxy has to set `X-Real-IP` or
`X-Forwarded-For` itself (nginx, Nginx Proxy Manager, Caddy, Traefik and
Tailscale Serve all do at least one). If the two name different visitors,
adlerOS believes neither. One that only passes connections on, such as
`tailscale serve --tcp`, sets neither, so don't put adlerOS behind that.
