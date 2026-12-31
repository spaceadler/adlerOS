# Roadmap

What adlerOS will get next, and why. Nothing planned here is built
yet; [features.md](features.md) has what is.

## The idea behind its apps

adlerOS is a thin layer over services that already exist. Each of its own
apps is a window onto one of them, through that service's own API, written
and maintained by the people who make it:

| adlerOS app | Over |
|---|---|
| Tasks | Vikunja |
| Calendar | CalDAV |
| Contacts | CardDAV, Monica |
| Gallery | Immich |
| Music | Navidrome |
| Videos | Jellyfin |
| Live TV | ViniPlay |
| Books, Podcasts | Audiobookshelf |
| Documents | Paperless-ngx |
| Mail | your mail server (IMAP) |
| Journal | the notes in your storage |
| News | Miniflux |
| Places | Dawarich |
| Trips (an extra) | nothing, and AirTrail for your flights |
| Mood (an extra) | nothing, or Nomie |
| Recipes (an extra) | Mealie |
| Web (an extra) | 4get |
| Code (an extra) | Gitea or Forgejo |
| Torrents (an extra) | qBittorrent |
| Sync (an extra) | Syncthing |
| Home | Home Assistant |

New apps follow the same rule: the service does the work and keeps the
data, adlerOS shows it. A service an app needs can be installed from the
App Store, so another install can have the app too.

## Planned

In this order, once the work on Overview that's under way now is done and
tested:

1. **Chats on a person's page.** Contacts already shows the mails, events and
   photos you share with someone. Your chats from Matrix join them: when you
   last talked, how often, and on which app. adlerOS suggests which account is
   whose, and you confirm it once.
2. **Who's waiting for you**, in Your Day: the people you haven't answered yet,
   and for how long.
3. **The rest of what you share:** trips you took together, places you were at
   the same time, and tasks linked to them. It says when it's only a guess.
4. **What goes together, for everything.** Mood already compares days with
   something and days without it. This does the same with people, trips, places,
   music and sleep, such as "your mood was higher on days with a friend". It
   needs enough days before it says anything, shows how many it counted, and
   says what happened together, not what caused what.
5. **Suggestions** built on that, each with its reason: someone to write to,
   somewhere to go back to, a trip that fits a free weekend, a good time for a
   task. You can turn off any kind of them.
6. **All of it in Wrapped:** the people, trips and patterns of your year.
7. **All of it over MCP**, as names, dates and counts. What your messages say
   stays out unless you turn it on.
8. **Games:** older consoles that run in your browser through EmulatorJS, with
   your own games. The server only keeps the games and your saves.
9. **Small virtual machines:** a light Linux in a window, through QEMU, to try
   things in and throw away.
10. **A Bitcoin node** in the App Store, with its state in adlerOS: how far it
    has synced, its peers and the latest block. It holds no wallet.
11. **An Android app** (an APK) of adlerOS, for phones.
12. **Android Auto**, as part of that app: music first, then podcasts,
    audiobooks and radio, with your covers and lists on the car's screen.
    Messages, Places and Home could follow. Android Auto draws every app with
    its own layouts, so Car mode stays for cars without it.
13. **Find my phone:** a button that asks your phone for an exact position
    through Home Assistant, shows it on the map with how accurate and how old
    it is, and then lets the phone go back to saving battery. It can ring the
    phone too. The phone has to be on and online.

Maybe later, on a PC with a good graphics card: new games streamed to your
phone or any other screen, and bigger virtual machines such as Windows.

Everything in 1 to 7 is worked out on your own server.

## For every app: offline mode

Each app works without its service too, on plain files in your storage.
With the service there, the app uses it.

| App | Without its service |
|---|---|
| Calendar | `.ics` files in `Calendars` |
| Contacts | `.vcf` files in `Contacts` |
| News | fetches the feeds itself, the list in `News/feeds.opml` |
| Tasks | a list of its own, kept in adlerOS |
| Gallery, Music, Videos | your folders of pictures, music and videos |
| Live TV | the channels of your own playlists, with no guide and no recordings |
| Books, Podcasts | the ones in your `Media` folder |
| Documents | the files in your `Documents` folder |
| Journal | always files |

What needs its service stays with it, such as the faces Immich finds or a
video Jellyfin converts for your browser. Two apps can't do without: Mail is
your mail server's, and Home needs Home Assistant to reach your devices.
