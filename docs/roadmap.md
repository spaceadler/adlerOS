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

Nothing new for now: every app on the list is there.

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
