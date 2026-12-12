# Roadmap

What adlerOS will get next, what it won't, and why. Nothing here is built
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

New apps follow the same rule: the service does the work and keeps the
data, adlerOS shows it. A service an app needs can be installed from the
App Store, so another install can have the app too.

## Planned

- **News**, over [Miniflux](https://miniflux.app)'s API: feeds and
  categories, articles, a clean reading view (with Miniflux's "fetch
  original content" for feeds that only carry a summary), starred articles.
  Miniflux goes into the App Store; FreshRSS stays there too.
- **Mail**: your mail, read and searched in adlerOS first (folders,
  attachments, remote images blocked), writing and sending after that.
- **Journal**: either a Journal folder of daily notes in Luna, or an app of
  its own with entries encrypted on the device, unreadable to anyone with
  the files alone. Not decided.
- **Home**, over Home Assistant's API: your devices and rooms, once Home
  Assistant is installed.
- **Calculator**.
- **Voice Memos**: recorded in the browser, saved as files in your storage,
  so they play back and sync like any other file.

The order isn't settled.

## An idea, not a plan

- **Offline mode**: an app that can also run without its service (News
  fetching feeds itself, say). It would mean building and testing every
  such app twice, so it waits until there's a clear need.

## Not planned

- **qBittorrent and Syncthing as adlerOS apps.** Each would be a large
  project, and their own pages already open in adlerOS windows.
- **A web browser inside adlerOS.** Most sites and apps refuse to be shown
  in a frame or to log in there, and adlerOS already runs in a browser:
  anything else is a new tab away.
