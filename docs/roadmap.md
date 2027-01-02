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

In this order:

1. **One register of what your apps have.** Each app says once what it holds, when, where
   and with whom that was, what can happen in it and what can be done. You won't see much
   of it, but everything below reads from it. People become one person in it, across
   Contacts, Immich, Monica and your chats.
2. **Automations:** when something happens, if this is so, do that, across all your apps.
   Each can be tried on last week before it's turned on, keeps a history and has an off
   switch. Nothing in it ever deletes. It's there since 2.18.
3. **AI:** a chat that can look things up in the apps you pick, and shows you each change
   before it makes one. You bring the connection: a model on a computer of your own, or a
   key for a service. You can keep several and switch between them by hand.
4. **Chats:** WhatsApp, Instagram, Telegram, Signal and Discord in one window, over your own
   Matrix server. The window is there since 2.17,
   and your chats on a person's page and who's waiting for an answer since 2.19.
5. **Connections:** anything in any app can be tied to anything in any other, and each thing
   shows what shares its day, its place or its people.
6. **Suggestions** in every app, each with its reason: someone to write to, a trip that fits
   a free weekend, photos that belong to an event, what goes together with a good mood.
   You can turn off any kind of them. They say what happened together, not what caused what. The
   first sixteen kinds are there since 2.22.
7. **A live map in Places:** your devices and the people who agreed to share with you, over
   Home Assistant, on a map from your own machine. It finds your phone and can ring it, and
   Car mode gets it as a display for the drive. A phone that's offline shows where it
   was last. It's there since 2.20.
8. **An Android app** (an APK): music with the screen off, real notifications, sharing to
   adlerOS, and your phone's home screen. In Android Auto it has music, podcasts,
   audiobooks, radio and messages. Android Auto doesn't show maps from apps installed this
   way, so the live map stays on the phone's own screen.
9. **Backups you put together:** tick the folders, leave out any one inside, and set a
   password if you want them encrypted, so the backup folder can go to any cloud.

After that:

- **Games:** older consoles that run in your browser through EmulatorJS, with your own
  games. The server only keeps the games and your saves.
- **Small virtual machines:** a light Linux in a window, through QEMU, to try things in and
  throw away.
- **A Bitcoin node** in the App Store, with its state in adlerOS: how far it has synced, its
  peers and the latest block. It holds no wallet.

Maybe later, on a PC with a good graphics card: new games streamed to your
phone or any other screen, and bigger virtual machines such as Windows.

All of it is worked out on your own server. The one exception is the AI, when the connection
you give it is a company's.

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
