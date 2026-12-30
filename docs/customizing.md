# Customizing adlerOS

Most of adlerOS is data: lists you can add a line to without touching code.

## Wallpaper

Put any image (`.jpg`, `.png`, `.webp`, `.avif`) in your storage's
`Other/Wallpapers` folder (`WALLPAPER_DIR` in the settings file picks another
folder of your storage), then pick it in **Settings → Wallpaper**. The
`wallpaper/` folder next to adlerOS (in a homelab: `containers/core/os/wallpaper/`)
works too. The built-in ones are NASA photographs. Only the thumbnails you
scroll to load, so a folder of hundreds is fine.

## Dock icons

Each of adlerOS's own apps has an icon drawn for it, `app/static/dock/<id>.svg`.
To use your own, put one by the same name (`music`, `app-store`, `app-drawer` for
All apps) with `.svg`, `.png` or `.webp` in `icons/` (in a homelab:
`containers/core/os/icons/`), then `docker compose up -d`. It's used everywhere the app
shows. A square image works best; the dock doesn't round it for you.

## adlerOS's own apps

`app/static/own-apps.js` has each of them once: its name, what it's about, the words
search finds it by, what opens it and its page on the home screen. All apps, the
dock, the menus, the TV, the car and the server read it there, so a new app is one line
in it. `catalog/built-on.tsv` says which app of yours each one shows (below).

`python3 catalog/check.py` looks for lists that have drifted apart: an app without
its icon or its line in the tour, a setting that isn't in `.env.example`, a count in the docs
that's no longer true.

App icons come from [dashboard-icons](https://github.com/homarr-labs/dashboard-icons),
fetched once and kept in `data/icons/`. An app it doesn't have an icon for
gets its own, as a phone's home screen finds it: the biggest
apple-touch-icon or icon its page names, else `/apple-touch-icon.png` or
its favicon (kept as `data/icons/site-<app>.*`). An app with neither gets a
coloured tile with its initials.

## Widgets

`app/static/widgets-catalog.json` lists the widgets **Edit widgets** offers.
Each has a `type` (how it's drawn: `four-stats`, `three-stats`, `progress`,
`gauges`, `list`, `app-list`, `app-picture`, `now-playing`, `search`,
`text-button`, `clock`), the named `value`s it shows (from
`VALUES` in `app/static/widgets.js`, which read `GET /api/widgets`), and what
clicking it opens (`live-usage`, `app-store`, `settings`, `settings:<row>`).
Add an entry to offer a new combination; add to `VALUES` for a new number.

## Settings rows

`app/static/settings-catalog.json` is the Settings window. A row has a
category, an icon (from `ICONS` in `settings.js`), a title, a description,
search keywords, and a `control`:

| `control.type` | |
| --- | --- |
| `setting-text` | edits one of adlerOS's own settings (`key`), saved at once |
| `password`, `wallpaper`, `admin`, `desktop-mode` | those built-in controls |
| `open` | a button opening one of adlerOS's windows (`target`: `terminal`, `welcome`) |
| `config` | a value in the homelab's `homelab.env`, applied by an action that accepts it |
| `action` | a button running an action (below), after an optional confirmation |
| `info` | a read-only value: `config.<KEY>`, `device.<field>`, or a named formatter |

`"mode": "homelab"` or `"standalone"` shows a row only in that kind of
install; `"device": "computer"` only on screens wider than a phone's;
`"admin": true` makes it work only in admin mode.

## Actions

`agent/actions.json` is everything the helper will do. A homelab adds its own
in `scripts/agent/actions.json`. Each action:

```json
"app-start": {
  "label": "Starting",
  "description": "Starts every container of the app.",
  "params": { "app": { "pattern": "^[a-z0-9][a-z0-9-]{0,63}$" } },
  "steps": [
    { "run": ["python3", "-I", "{adleros}/agent/apps.py", "start", "{param:app}"] }
  ]
}
```

- `params`: every value must match its `pattern`; anything else is refused,
  by adlerOS's server and again by the helper.
- `steps`: `run` a command (no shell; `{adleros}` and `{homelab}` are folders,
  `{param:X}` a whole argument), or `set-config` to write params into the
  settings file. `"result": true` on a run step hands its JSON output to the
  page.
- `"quiet": true` for status checks (they don't count as "something's
  running"), `"admin": true` (or `"core"`, for core apps only) for admin mode,
  `"mode"` for one kind of install.

Root steps go through sudo to a root-owned script; add one to `install.sh`'s
sudo rule only if you're sure.

## Known apps

`catalog/known-apps.tsv` teaches adlerOS what an image is. One tab-separated
line per app:

```text
deluan/navidrome|navidrome	navidrome	Navidrome	media	di:navidrome	Music streaming	4533
```

The image paths (or just last parts) it matches, separated by `|`; a short id;
the name; the collection (`core`, `system`, `media`, `knowledge`,
`productivity`, `life`, `files`, `extras`); a `di:` icon or `-`; one line about
it; and the port its web page is on inside its container (or `-`), which
picks the right one when an app publishes several and is where it answers
when it shares the host's network.
After adding a line, **Look for new apps** picks it up for new files; for an
app adlerOS already found, edit its `registry/<app>/app.json` (or remove and
import it again).

## What adlerOS's apps sit on

`catalog/built-on.tsv` says which app of adlerOS's shows what's in which app of
yours. One tab-separated line per pair:

```text
music	navidrome	Navidrome
```

The app of adlerOS's, the id of the one under it, and its name. A sixth column that says
`optional` is for the extras, like Trips: the installer offers their app without
recommending it. The welcome tour
and the getting started checklist read it, and so does
[spaceadler/homelab](https://github.com/spaceadler/homelab)'s `install.sh`, which
starts a new homelab with these apps ticked. If an app of adlerOS's has two, the
main one comes first.

## Store apps

Each folder in `catalog/store/` is one app adlerOS can install:

```text
catalog/store/memos/
├── docker-compose.yml   # ports "${PORT}:5230", volumes ./data:...
├── .env.example         # PORT=__PORT__, and any secrets
└── app.json             # name, collection, icon, about, port, firstRun
```

When it's installed, `.env.example` becomes `.env` with these filled in:
`__PORT__` (the first free port from `port` in `app.json`), `__PASS__` (a new
password each time it appears), `__HEX64__` (a new key), `__HEX32__` (a
32-character key: a Laravel app's `APP_KEY`), `__TZ__`, `__PUID__`,
`__PGID__` and `__STORAGE__` (the storage folder). Folders the compose file
mounts with `./` or `${...}` are made first, as you. `firstRun` is shown on
its card: what to do on first login. Two more, for apps that need them:
`"scheme": "https"` for an app that only serves HTTPS (its address starts
`https://`), and `"window"`: `"https"` opens it in a desktop-mode window only
when adlerOS is on HTTPS too (Firefox, whose stream needs a secure page),
`"tab"` never in a window.

Keep a store app simple: one compose file that starts on its own, no config
file you have to write first, its data in `./`, and no Docker socket.
