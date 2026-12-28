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
| Contacts | CardDAV, Monica |
| Gallery | Immich |
| Music | Navidrome |
| Videos | Jellyfin |
| Books, Podcasts | Audiobookshelf |
| Documents | Paperless-ngx |
| Mail | your mail server (IMAP) |

New apps follow the same rule: the service does the work and keeps the
data, adlerOS shows it. A service an app needs can be installed from the
App Store, so another install can have the app too.

## Planned

- **News**, over [Miniflux](https://miniflux.app)'s API: feeds and
  categories, articles, a clean reading view (with Miniflux's "fetch
  original content" for feeds that only carry a summary), starred articles.
  Miniflux goes into the App Store; FreshRSS stays there too.
- **Journal**: either a Journal folder of daily notes in Luna, or an app of
  its own with entries encrypted on the device, unreadable to anyone with
  the files alone. Not decided.
- **Home**, over Home Assistant's API: your devices and rooms, once Home
  Assistant is installed.

The order isn't settled.

## For every app: offline mode

Not an app of its own but a feature of all of them. Each app works without
its service too, on plain files in your storage. Gallery shows a folder of
pictures when there's no Immich, Tasks keeps its own list when there's no
Vikunja, and so on. With the service there, the app uses it as now.

It comes later, app by app.
