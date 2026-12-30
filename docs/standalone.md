# adlerOS on any homelab

adlerOS doesn't need a particular setup. If a machine runs Docker and you keep
your apps in `docker compose` files, adlerOS can find them, sort them, and
manage them, without moving or changing anything. (Starting from scratch,
and want the homelab too? [spaceadler/homelab](https://github.com/spaceadler/homelab)
builds one and installs adlerOS on it: see [homelab.md](homelab.md).)

## What you need

- Linux with **systemd** (Debian, Ubuntu, Raspberry Pi OS, Fedora, Arch…),
  64-bit, ARM or x86.
- **Docker** with the **Compose plugin** (`docker compose version` works), and
  your user in the `docker` group.
- `python3`, `git`, `openssl` and `envsubst` (in the `gettext` package).
  Most systems have all but the last.
- `sudo`, once, for the helper's systemd units and its one sudo rule.

## Installing

```bash
cd ~/docker   # wherever your compose folders are: adlerOS is one of them
git clone https://github.com/spaceadler/adleros.git
cd adleros && ./install.sh
```

Any folder works (`~/adleros` too). Next to your other apps it's one of them:
its compose file, settings and data in its own folder. It never lists itself,
though, so you can't stop it from inside it.

<!-- screenshot: ./install.sh finishing -->
![install.sh](screenshots/install.webp)

It asks nine things, each with a guess you can take by pressing Enter:

| Question | Becomes | Guess |
| --- | --- | --- |
| Your first name | `OS_NAME`, for the welcome | none |
| This machine's address | `ADLEROS_HOST`: apps get `http://<this>:<port>` | its Tailscale IP, else its first IP |
| Your compose folders | `COMPOSE_ROOTS`, separated by `:` | whichever of `~/docker`, `~/stacks`, `~/compose`, `~/homelab/containers`, `~/containers`, `/opt/stacks`, `/opt/docker`, `/srv/docker` exist |
| Timezone | `TZ` | the machine's |
| Your files folder | `STORAGE_DIR`: Files' User, and where store apps look for media | `~/storage` |
| Your Desktop folder | `DESKTOP_DIR`: Files' Desktop, shown on the desktop in desktop mode | `STORAGE_DIR/Desktop` |
| A folder for Root | `FILES_ROOT`: Files' Root, read-only (`-` for none) | `~/homelab`, `~/docker` or `~/stacks`, if there's one |
| Who may open adlerOS | `ADLEROS_NETWORKS`: `tailscale` (your tailnet only) or `anyone` on your network | `tailscale` if this machine is on one |
| A terminal in adlerOS | `ADLEROS_TERMINAL`: `on` or `off` | `off` |

(The folders can also be set from the page: the first login's welcome asks
for them, and looks there.) Then it:

1. writes `.env` (only you can read it) with a new password and session key,
2. installs **the helper**: `/etc/systemd/system/adleros-agent.path` and
   `.service`, which run `agent/agent.py` as you whenever adlerOS asks for
   something; `/usr/local/libexec/adleros/power` and `/etc/sudoers.d/adleros`
   so it can restart and shut down, and nothing else as root,
3. **finds your apps** (below),
4. starts adlerOS, and prints its address and password,
5. **connects Music, Gallery and Documents** to Navidrome, Immich and
   Paperless, if it found them: it asks for your login in each (or, where
   Immich or Navidrome has no admin yet, offers to make yours), makes the
   key or token through the app's own API, and writes it into `.env`. What
   you type goes only to the app and isn't saved, except Navidrome's login,
   which Music needs. One that's connected is left alone; say no to any of
   them and it shows the files themselves.

`./install.sh --yes` takes the guesses (or what's already in `.env`) without
asking. `./install.sh --connect` does only step 5, for when you've installed
Immich (say) later. `--no-host` skips the helper: adlerOS shows your apps, but can't start
or stop them. Running it again is safe: it keeps the password and the apps it
knows, and adds new ones.

## The apps to have with it

adlerOS doesn't require any app. It's **strongly recommended** to run the ones its own
apps show, though, because without them those do much less, and Places and Home show
nothing. To use adlerOS properly, you pretty much need them:

| In adlerOS | Install |
|---|---|
| Music | Navidrome |
| Gallery | Immich |
| Documents | Paperless-ngx |
| Calendar, Contacts | Radicale (or any CalDAV server), and Monica for notes about people |
| Tasks | Vikunja |
| Videos | Jellyfin |
| Live TV | ViniPlay, for the TV guide and recordings |
| Podcasts, Books | Audiobookshelf |
| News | Miniflux |
| Places | Dawarich |
| Home | Home Assistant |
| Live Usage | Beszel |

**Trips** is an extra and does without any app of its own. With AirTrail it shows your flights
too, which is optional. **Mood** is one too, with Nomie's notes if you use it, **Recipes**
needs Mealie, **Web** needs 4get, **Code** needs Gitea or Forgejo,
**Torrents** needs qBittorrent and **Sync** needs Syncthing.

The App Store has some of them. Install the others from their own compose files, and
adlerOS finds them in your folders like any other app.

## How it finds your apps

Every compose file in your compose folders, and in the folders up to three
levels below them, becomes one or more apps:

1. `docker compose config` reads the file (with its `.env`), without starting
   anything.
2. Each service's image is looked up in `catalog/known-apps.tsv`.
   `lscr.io/linuxserver/jellyfin:10.9` is Jellyfin: a registry in front and a
   tag behind don't matter.
3. Databases and caches (Postgres, MariaDB, Redis, Valkey, Mongo, CouchDB,
   Meilisearch, Immich's machine learning…) are never apps; they belong to the
   app that `depends_on` them.
4. Proxies and updaters (Caddy, Traefik, Watchtower, WebDAV, tunnels) next to
   other services are part of that stack. On their own, they're apps.
5. One known app: the whole file is that app. Several (Ollama and Open WebUI):
   one app each, with the services each depends on; leftovers go with the
   first. None: the file is one app named after its folder, in **Extras**
   (a folder named like a website, `example.com`, keeps its name, and with no
   port of its own that website is its address). If
   the folder's name is a known app (an image you built yourself, say), it's
   that app.
6. Its address is `http://<ADLEROS_HOST>:<port>`, from the first published
   port that's a web page (plain HTTP before HTTPS; never SSH, DNS or a
   database). On host networking, where there's nothing published, the port
   the app usually listens on. No web port: no address, and its icon opens its
   App Store card.

The result for each app is `registry/<app>/app.json`: its name, files,
services, address, icon and collection. Edit one by hand if a guess is wrong
(then reload the page), or remove it in the App Store and import the file
instead.

New compose files later? **Settings → Look for new apps**, or
`python3 agent/apps.py discover`. It only adds; apps it knows are left alone.

## The store

**Not installed** in the App Store lists adlerOS's own store, minus apps you
already have. The [features list](features.md#app-store) names them all.

Installing one copies `catalog/store/<app>/` to `apps/<app>/` (or
`APPS_DIR/<app>`), writes its `.env` with new passwords, your timezone and user,
and the first free port from the one it likes, creates its folders as you,
and starts it. Media apps read from your storage folder (`STORAGE_DIR`, or
`~/storage`): `Media/Music`, `Media/Books`, `Media/Audiobooks`, `Downloads`…
Its card says what to do on first login. Delete keeps its folder and data;
Install brings it back.

To add your own, see [customizing](customizing.md#store-apps).

## Settings in .env

| Key | What |
| --- | --- |
| `OS_PASSWORD` | adlerOS's password (or change it in Settings) |
| `OS_SESSION_SECRET` | signs logins; changing it logs every browser out |
| `OS_NAME` | your first name |
| `ADLEROS_PORT` | where adlerOS answers, 8686 |
| `ADLEROS_HOST` | how your browser reaches this machine |
| `COMPOSE_ROOTS` | your compose folders, `:`-separated |
| `APPS_DIR` | where store apps go (`./apps`) |
| `STORAGE_DIR` | your files: Files' User (read-write), and store apps use it (`~/storage`) |
| `DESKTOP_DIR` | Files' Desktop (read-write), on the desktop in desktop mode (`STORAGE_DIR/Desktop`) |
| `FILES_ROOT` | Files' Root, read-only: your homelab's folder, say (none) |
| `WALLPAPER_DIR` | a folder in `STORAGE_DIR` with your wallpapers (`Other/Wallpapers`) |
| `NOTES_DIR` | Luna's first vault, a folder in `STORAGE_DIR` (none: Luna asks you to make or open one) |
| `MUSIC_DIR` | Music's songs and playlists, a folder in `STORAGE_DIR` (`Media/Music`) |
| `NAVIDROME_USER`, `NAVIDROME_PASSWORD` | your Navidrome login: what Music plays shows up there too (none: off) |
| `NAVIDROME_URL` | where Navidrome is, if not at `ADLEROS_HOST` and its port in the store (none) |
| `IMMICH_API_KEY` | Gallery's key from Immich, one that may read your photos, albums, people and memories (none: Gallery shows the photos themselves, and says how to make one) |
| `IMMICH_URL` | where Immich is, if not at `ADLEROS_HOST` and its port in the store (none) |
| `GALLERY_DIR` | the photos Gallery shows without Immich, a folder in `STORAGE_DIR` (`Gallery`) |
| `PAPERLESS_TOKEN` | Documents' token from Paperless-ngx (My Profile → API Auth Token) (none: Documents shows the files themselves, and says how to make one) |
| `PAPERLESS_URL` | where Paperless is, if not at `ADLEROS_HOST` and its port in the store (none) |
| `MINIFLUX_URL` | the same for Miniflux (News); its address can be given in News too (none) |
| `HOMEASSISTANT_URL` | the same for Home Assistant (Home) (none) |
| `DOCUMENTS_DIR` | the files Documents shows without Paperless, a folder in `STORAGE_DIR` (`Documents`) |
| `ADLEROS_TERMINAL` | `on` lets the Terminal window open shells (in admin mode); re-run `./install.sh` after changing it |
| `ADLEROS_TERMINAL_DIR` | where a new terminal starts, e.g. `~/homelab` (your home folder); takes effect on the next one |
| `ADLEROS_NETWORKS` | who it answers: `tailscale`, `anyone`, or addresses and networks; everyone else gets nothing ([security](security.md#who-it-answers)) |
| `ADLEROS_TRUSTED_PROXIES` | your reverse proxy's address or network, when adlerOS is behind one ([HTTPS](#https-behind-a-reverse-proxy)) |
| `ADLEROS_BUNDLE` | `off` sends the page's scripts and styles one by one instead of joined and compressed, to look for a fault (`on`); opening adlerOS at `/?separate=1` does it for one visit |
| `TZ`, `PUID`, `PGID` | timezone, and the user adlerOS and store apps run as |

After editing: **Settings → Restart adlerOS**, or `docker compose up -d` in this folder.

## HTTPS, behind a reverse proxy

adlerOS speaks plain HTTP on its port. For HTTPS, at a name like
`os.example.com`, put it behind a reverse proxy you already run. That's what
lets Firefox from the store open in a window, and what a phone wants for
*Add to Home Screen*.

1. **A name for it** that points at this machine, the same way as your other
   apps' names. Point it at its Tailscale (or LAN) address, never a public
   one: adlerOS is for your own network.
2. **A proxy host** for that name, forwarding to `http://<this machine>:8686`,
   with your certificate. For Nginx Proxy Manager: *Hosts → Proxy Hosts → Add*,
   scheme `http`, this machine's address, port `8686`, *Websockets Support*
   on, and on the SSL tab your certificate with *Force SSL*.
3. **Tell adlerOS to believe the proxy** about who's visiting and over what:
   `ADLEROS_TRUSTED_PROXIES` in `.env`, its address or network, then
   `docker compose up -d`. Without it every visitor looks like the proxy (one
   wrong password locks everyone out) and the login cookie isn't marked
   secure.

   For Nginx Proxy Manager that's its Docker network, so **pin that network's
   range first**. Docker hands out a new one every time the network is
   recreated (a `docker compose down`, say), and from then on adlerOS doesn't
   recognise the proxy and answers no one through it. Add this to Nginx Proxy
   Manager's `docker-compose.yml`, with a range outside Docker's own pool
   (`default-address-pools` in `/etc/docker/daemon.json`, or `172.16.0.0/12`)
   that nothing else on your network uses:

   ```yaml
   networks:
     default:
       ipam:
         config:
           - subnet: 10.88.0.0/24
   ```

   then `docker compose down && docker compose up -d` there, and set
   `ADLEROS_TRUSTED_PROXIES=10.88.0.0/24`. Trust that one range, never all of
   Docker's: every container on the machine comes from inside that pool, and
   any of them could then claim to be a visitor from your tailnet.

**Your apps' addresses.** A page on HTTPS can't show a plain-HTTP one, so on
HTTPS adlerOS opens an app at `http://<this machine>:<port>` in a tab, not a
window. If Nginx Proxy Manager is one of your apps, adlerOS reads its proxy
hosts (`data/nginx/proxy_host/` next to its compose file) and gives each app
behind one its `https://` name instead. That happens whenever it looks for
apps (**Settings → Look for new apps**), so add a proxy host, then press it.

**Firefox** from the store needs its own proxy host: a name for it, scheme
`https` (it serves HTTPS itself), this machine's address, the port its App
Store card shows, and *Websockets Support* on. Then **Look for new apps**, and
it opens in a window whenever adlerOS is on HTTPS.

## Updating

**Settings → Update adlerOS** (or `git pull && docker compose up -d && docker
compose restart`). Your settings, apps and data aren't in git, so they're
untouched.

## Removing it

```bash
cd adleros && docker compose down   # in its folder
sudo systemctl disable --now adleros-agent.path adleros-terminal.path
sudo rm -f /etc/systemd/system/adleros-{agent,terminal}.{path,service} /etc/sudoers.d/adleros
sudo rm -r /usr/local/libexec/adleros
```

Your apps keep running as they were; adlerOS only ever started and stopped
them. Store apps are in `apps/`: `docker compose down` in each before deleting
the folder, if you want them gone too.
