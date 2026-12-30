<p align="center">
  <img src="docs/logo.webp" alt="adlerOS" width="100%">
</p>

# adlerOS

[![adlerOS in motion: the desktop, Overview, Wrapped, trips and recipes](docs/video/preview.webp)](docs/video/adleros.webm)

**Watch it:** [the desktop and its files, in a minute and a half](docs/video/adleros.webm) · [Overview, places, trips, mail, home, recipes and the phone](docs/video/overview-and-more.webm)

<details>
  <summary>Screenshots</summary>

Taken on a demo install, where everything is made up: the people, the tasks, the documents, the notes, the trips and the mail. Who took the photos is in [docs/screenshots](docs/screenshots/README.md#the-photos).

### Overview

adlerOS makes your homelab feel like a computer of its own. Open it in a browser and you get a desktop styled like macOS: a dock, windows you drag and snap, and every Docker app you run as an app you can open, start, stop and update. It sits **on top of** your homelab, never instead of it: everything keeps working with adlerOS stopped.

What makes it more than a dashboard:

| | |
|---|---|
| **[Overview](#the-overview-app)** | One app that puts your day, week, month and year together from everything you run |
| **[A remote desktop in your pocket](#a-remote-desktop-that-follows-you)** | The same desktop, windows, files and terminal, from any browser you're at |
| **[Made for AI](#your-ai-can-use-it-too)** | Your own AI app can use all of it over MCP, with a key you control |
| **[A phone's home screen](#your-phones-home-screen)** | Add it to your phone and your server is an app drawer, with a TV and a car mode besides |

## The Overview App

Your calendar knows your appointments, your photos know where you were, your music knows what you had on. They sit on the same server and never speak to each other. **Overview is where they do.**

![Your Day in Overview: events, tasks, mail, a trip and tonight's dinner on one page](docs/screenshots/overview/day.webp)

- **Your Day** is what it opens with: what's next and when to leave for it, what's due, who wrote, what's for dinner, how the house is, and whether today's journal entry is still to write.
- **Your Week** and **Your Month** add what happened: the places you were, what you listened to and watched, the photos you took, with anything that repeats counted once instead of listed ten times.
- **Your Year** is the whole year on one page, a square for each day. Its **Wrapped** button turns it into slides, like the music services do, except it's made of everything you run, on your own machine, whenever you like.
- **Your Time** says where your hours in adlerOS went, by day, week, month or year, with limits for the apps you'd like less of.
- **Links** ties things together across apps: a lecture to its notes, a person to a document, a task to the event it's for. Whatever you open then shows what belongs to it. Right-click a link to undo it.

| **Your Week**<br>![Your Week](docs/screenshots/overview/week.webp) | **Wrapped**<br>![Wrapped](docs/screenshots/overview/wrapped.webp) |
| :---: | :---: |

There's nothing to set up, and it's all put together on your own machine. Each part shows up once its app is connected, so it gets better with every app you add.

## A Remote Desktop That Follows You

Any browser on your network or your VPN is your desktop: the PC, a tablet, the old laptop in the kitchen, your phone on the train. Windows you drag, resize and snap, your files with Notepad and a real terminal, right-click menus everywhere, and your keyboard shortcuts as you set them. Nothing streams a screen, so it's as sharp and as quick as the machine you're sitting at.

![Three windows in desktop mode](docs/screenshots/desktop-mode/windows.webp)

## Your AI Can Use It Too

adlerOS speaks **MCP**, the way AI apps such as Claude connect to other tools. Make a key in Settings, choose the apps it may use, and ask things like "what did I do in Bergen?" or "plan dinners for this week and put what's missing on the shopping list". It can read your overview, calendar, notes, tasks, mail and the rest, and change things only if you ticked that. It can't send a mail or delete anything. How: **[docs/mcp.md](docs/mcp.md)**.

## Your Phone's Home Screen

*Add to Home Screen*, and your server opens like an app: pages of icons and widgets, a dock, gestures, and every app fitted to the small screen. The tour ends with what to do on your phone, from the VPN to the apps worth having next to it. Each device picks its own mode, so the TV gets **TV mode** for the couch and a remote, a phone on the dashboard gets **Car mode**, and one on the nightstand gets **StandBy**.

| **Overview**<br>![Overview on a phone](docs/screenshots/phone/overview.webp) | **Places**<br>![Places on a phone](docs/screenshots/phone/places.webp) | **A recipe**<br>![A recipe on a phone](docs/screenshots/phone/recipe.webp) |
| :---: | :---: | :---: |

## Install

```mermaid
flowchart TB
    q{"what do you have?"} -->|"nothing yet"| hl["clone spaceadler/homelab:<br/>its install.sh sets up the machine,<br/>~30 apps and adlerOS"]
    q -->|"your own homelab"| sa["clone adlerOS into your<br/>compose folder, ./install.sh"]
    hl -->|"install.sh --homelab"| one(["one adlerOS codebase"])
    sa --> one
```

```bash
cd ~/docker   # wherever your compose folders are: adlerOS is one of them
git clone https://github.com/spaceadler/adleros.git
cd adleros && ./install.sh
```

It asks your name, this machine's address, where your compose files are and your timezone, then prints the address (`http://<this machine>:8686`) and a password, and offers to connect Music, Gallery and Documents to Navidrome, Immich and Paperless. On a phone, *Add to Home Screen* opens it like an app. Details: [standalone](docs/standalone.md) · [in a homelab](docs/homelab.md).

## Architecture

```mermaid
flowchart TB
    browser(["browser / phone / TV"]) -->|"password"| web
    subgraph container["adlerOS container: read-only, no capabilities, runs as you"]
        web["app/: server.py, routes/, features/<br/>(Python stdlib) + static/"]
    end
    web -->|"writes a request"| q[("data/agent/queue")]
    q --> agent["agent/agent.py<br/>systemd helper, runs as you"]
    agent -->|"only actions in<br/>agent/actions.json,<br/>params pattern-checked, no shell"| apps["agent/apps.py<br/>docker compose up / stop / pull / logs"]
    agent -->|"sudo: one script"| power["restart / shut down"]
```

The web app has **no Docker and no root access**. A compromised home screen can only queue one of the listed actions ([security](docs/security.md)). Keep it on your own network or a VPN such as Tailscale; don't publish it to the internet.

## How It Sorts Your Apps

```mermaid
flowchart TB
    compose["your compose files<br/>(COMPOSE_ROOTS)"] -->|"docker compose config<br/>(starts nothing)"| imgs["images"]
    imgs --> known{"in catalog/known-apps.tsv?<br/>(about 150 apps)"}
    known -->|yes| col["its collection:<br/>Media, Knowledge, Life…"]
    known -->|no| extras["Extras, named after its folder"]
    imgs -.->|"Postgres, Redis…"| folded["folded into the app<br/>that needs them"]
```

One compose file holding two apps becomes two apps, each starting and stopping only its own containers. Collections: **Core** (admin mode) · **System** · **Media** · **Knowledge** · **Productivity** · **Life** · **Files** · **Extras**.

## What You Get

| | |
|---|---|
| **Home** | Desktop with widgets, a magnifying dock for up to 24 apps, All apps, search (Alt+Space or `/`), notifications, a first-login welcome and tour |
| **Overview** | Your day, week, month and year from all your apps, Wrapped, your screen time, and links between things |
| **Manage** | The App Store (start, stop, restart, update, logs, delete, install), import of apps it didn't find, websites as apps, Live Usage |
| **Work** | Desktop mode (windows you drag and snap), My Computer, Notepad, Luna (Obsidian-style notes), Mail, Journal, a terminal, Firefox from the store |
| **AI** | Your own AI app can use all of it over MCP, with a key for the apps you pick ([AI (MCP)](docs/mcp.md)) |
| **Control** | Keyboard first, so a TV and a keyboard are enough (`?` for keys); admin mode, behind your password, for restart, shut down and deletes |

| **App Store**<br>![App Store](docs/screenshots/app-store.webp) | **Mail**<br>![Mail](docs/screenshots/apps/mail.webp) |
| :---: | :---: |
| **Home**<br>![Home](docs/screenshots/apps/home.webp) | **Trips**<br>![Trips](docs/screenshots/apps/trips.webp) |
| **Recipes**<br>![Recipes](docs/screenshots/apps/recipes.webp) | **Mood**<br>![Mood](docs/screenshots/apps/mood-numbers.webp) |

The whole list, word for word: **[docs/features.md](docs/features.md)**. A tour of every screen: **[docs/guide.md](docs/guide.md)**.

## Integrations

adlerOS's own apps are built on the services you already run, and everything they know meets in Overview:

![Your Month in Overview, made from the calendar, the tasks and the contacts](docs/screenshots/overview/month.webp)

| adlerOS's app | Built on |
|---|---|
| Music · Videos · Podcasts and Books | Navidrome · Jellyfin · Audiobookshelf |
| Gallery · Documents | Immich · Paperless |
| Calendar and Contacts · Tasks | Radicale or any CalDAV, Monica · Vikunja |
| Mail · News | any IMAP mailbox · Miniflux, or your feeds directly |
| Places · Trips | Dawarich · AirTrail for the flights |
| Home | Home Assistant |
| Recipes · Mood | Mealie · Nomie |

Most of them work without their service too, on your own files. The services are still **strongly recommended**: to use adlerOS properly, you pretty much need them. Trips, Recipes and Mood are optional, and the installer asks. The full table is in [docs/roadmap.md](docs/roadmap.md).

## Documentation

| Doc | What's in it |
|---|---|
| [docs/features.md](docs/features.md) | Everything adlerOS does, and how it sorts apps |
| [docs/guide.md](docs/guide.md) | A tour: everything on the screen and what it does |
| [docs/keyboard.md](docs/keyboard.md) | Every key, for a keyboard and a TV |
| [docs/standalone.md](docs/standalone.md) | Installing on any homelab, your compose folders, the store, updating, removing |
| [docs/homelab.md](docs/homelab.md) | How spaceadler/homelab runs it |
| [docs/customizing.md](docs/customizing.md) | Wallpapers, dock icons, widgets, settings, actions, known apps, store apps |
| [docs/mcp.md](docs/mcp.md) | Letting an AI app use your calendar, notes, tasks and the rest, over MCP |
| [docs/security.md](docs/security.md) | The trust model, in detail |
| [docs/roadmap.md](docs/roadmap.md) | What each app is over, and what it does without it |
| [docs/screenshots/README.md](docs/screenshots/README.md) | The screenshots these docs use, and how to take them |
| [CODEMAP.md](CODEMAP.md) | Files, hub functions and the call graph, generated from the code |

## Layout

```text
adleros/
├── install.sh            # the installer: your own homelab, or --homelab for spaceadler/homelab
├── docker-compose.yml    # the adlerOS container (standalone) · .env.example: its settings
├── homelab/              # its container, nginx route and helper units inside spaceadler/homelab
├── app/                  # the web app, Python's standard library only: server.py starts it ·
│                         #   routes/ (each address, a file per window) · features/ (what it does) ·
│                         #   core/ (settings, logins, the helper's jobs) · web/ (requests) ·
│                         #   mcp/ (the tools an AI can use) ·
│                         #   static/ (the page, a script per app, home/ music/ luna/ in parts, css/)
├── agent/                # agent.py (the helper) · actions.json (all it will do) · apps.py ·
│                         #   terminal.py · files.py · power (root-owned, for sudo)
├── catalog/              # known-apps.tsv (image → app → collection) · store/<app>/ ·
│                         #   built-on.tsv (which of adlerOS's apps sits on which)
├── mcp/                  # adleros-mcp.py, for AI apps that can't connect to an address
└── docs/
```

Made by `install.sh` and never committed: `.env`, `data/`, `registry/`, `apps/`, `wallpaper/`, `icons/`.

## Credits

- **Design:** modelled on the umbrelOS desktop by [Umbrel](https://umbrel.com). Its layout, sizes and behaviour were studied from umbrelOS's public source and reimplemented here in plain HTML, CSS and JS. No umbrelOS code or artwork is included.
- **Dock icons:** drawn for adlerOS (`app/static/dock/`). The App Store icon is its own design, not Apple's.
- **Font:** [Inter](https://rsms.me/inter/) by Rasmus Andersson, under the SIL Open Font License (`app/static/fonts/OFL.txt`).
- **Terminal font:** [JetBrains Mono](https://www.jetbrains.com/lp/mono/) patched with icons by [Nerd Fonts](https://www.nerdfonts.com), under the SIL Open Font License (`app/static/fonts/OFL-JetBrainsMono.txt`).
- **Wallpapers:** NASA photographs from the ISS and the Space Shuttle, in the public domain: the aurora (`iss072e159172`) and a sunrise over Earth's limb (`STS052-23-022`), from [images.nasa.gov](https://images.nasa.gov).
- **Photos and music in the demo:** listed in [docs/screenshots](docs/screenshots/README.md#the-photos). The music is from the [Open Goldberg Variations](https://opengoldbergvariations.org) by Kimiko Ishizaka (CC0).
- **App icons:** fetched at runtime from [dashboard-icons](https://github.com/homarr-labs/dashboard-icons), or else from the app's own page (its apple-touch-icon or favicon). Each icon belongs to its app's project.

## Licence

adlerOS is under the [PolyForm Noncommercial License 1.0.0](LICENSE), copyright spaceadler: use it, change it and share it for anything that isn't commercial (at home, for a hobby, in a school or a charity). Using it in a business, selling it, or selling machines with it on needs a commercial licence from spaceadler (contact@spaceadler.com). Fonts, pdf.js and the other files in `app/static/vendor/` and `app/static/fonts/` keep their own licences, next to them.

---
*powered by logic, coffee, and many sleepless nights*
