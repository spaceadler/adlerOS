# Screenshots

To look at them all, open the dropdown at the top of the [README](../../README.md).
A new one goes in there too.

The docs show these images; each file name below is where it goes, in this
folder. Until one exists, its spot in the docs shows a broken image and an
HTML comment saying what belongs there.

**How to take them:** a desktop browser at 1440×900 or larger (or a phone, for
the `phone-` ones), the browser's own screenshot tool (Firefox: right-click →
*Take Screenshot*, Chrome: DevTools → ⌘⇧P → *Capture screenshot*). Then make
it a WebP, a tenth of the PNG's size, so the README loads fast:
`ffmpeg -i shot.png -c:v libwebp -preset text -quality 84 shot.webp`. Use
the default aurora wallpaper unless the shot is about wallpapers, and blur or
crop anything private (addresses, names in notifications).

| File | What to show | Used in |
| --- | --- | --- |
| `desktop.webp` | The desktop: three widgets, a page of apps, the dock | README, guide |
| `app-store.webp` | The App Store, a few cards, one with its containers expanded | README, guide |
| `widgets-picker.webp` | Right-click → Edit widgets, with two or three chosen | guide |
| `dock-menu.webp` | Right-click on an app → the menu with Keep in Dock | guide |
| `all-apps.webp` | The All apps drawer, with something typed in its search | guide |
| `search.webp` | Alt+Space search with a few results (apps, a setting, a file) | guide |
| `app-logs.webp` | An app's Logs window | guide |
| `import-file.webp` | Import, on a file step: compose text on the left, services ticked on the right | guide |
| `live-usage.webp` | Live Usage: the four tiles and the By app list | guide |
| `notifications.webp` | The bell's panel with a few notifications | guide |
| `settings.webp` | Settings, the whole window | guide |
| `admin-mode.webp` | Settings → Admin mode's password dialog | guide, security |
| `keyboard-help.webp` | The `?` keyboard list | keyboard |
| `keyboard-focus.webp` | The desktop with an app selected by keyboard (its white ring) | keyboard |
| `files.webp` | Files, inside a folder with a few kinds of file, Desktop, User and Root down the side | guide |
| `desktop-mode.webp` | Desktop mode: two or three windows side by side (Files and an app, say), icons on the desktop | guide |
| `editor.webp` | The text editor with a file open | guide |
| `terminal.webp` | The Terminal window running `htop` | guide |
| `lock.webp` | The lock screen | guide |
| `welcome.webp` | The first login's welcome, on its "Where are your containers?" step, after Look for apps | guide |
| `phone-desktop.webp` | The home screen on a phone held upright: widgets, apps four across, the Search pill and the dock | guide |
| `phone-library.webp` | The App Library on a phone: collections as folders of four | guide |
| `install.webp` | A terminal running `./install.sh`, ending with the address and password | standalone |

## Desktop mode

`desktop-mode/` holds a second set, all taken in desktop mode.

| File | What it shows |
| --- | --- |
| `desktop.webp` | The empty desktop |
| `windows.webp` | Gallery, Documents and Music open together |
| `side-by-side.webp` | A note in Luna next to its folder in Files |
| `control-center.webp` | The Control Center |
| `search.webp`, `all-apps.webp` | Search and All apps |
| `app-store.webp`, `live-usage.webp`, `settings.webp` | adlerOS's own windows |
| `files.webp`, `gallery.webp`, `documents.webp`, `music.webp`, `tasks.webp`, `luna.webp`, `calendar.webp`, `contacts.webp`, `videos.webp`, `books.webp`, `podcasts.webp`, `live-tv.webp`, `clock.webp`, `phone.webp` | One app each |

## Apps

`apps/` has adlerOS's own apps, one each, opened from the home screen. The
guide uses the ones for Luna, Music, Gallery, Documents, Calendar, Tasks,
Clock and Phone.

| File | What it shows |
| --- | --- |
| `gallery.webp`, `documents.webp`, `music.webp`, `videos.webp`, `books.webp`, `podcasts.webp`, `live-tv.webp` | Photos, papers and media |
| `calendar.webp`, `tasks.webp`, `contacts.webp`, `phone.webp`, `clock.webp` | The week, what's due, people, calls and the world clock |
| `luna.webp`, `luna-graph.webp` | A note, and the graph of how the notes link |

## Modes

`modes/` has the other ways to use the screen. The guide uses
`standby-widgets.webp`.

| File | What it shows |
| --- | --- |
| `tv-home.webp`, `tv-control-center.webp` | TV mode's home and its Control Center |
| `tv-videos.webp`, `tv-live-tv.webp`, `tv-music.webp`, `tv-podcasts.webp`, `tv-photos.webp`, `tv-books.webp`, `tv-calendar.webp` | The apps on a TV |
| `car-home.webp`, `car-music.webp`, `car-phone.webp`, `car-calendar.webp` | Car mode, on a phone held sideways |
| `standby-widgets.webp`, `standby-photos.webp` | StandBy's widgets and photos |
| `standby-clock.webp`, `standby-analog.webp`, `standby-world.webp`, `standby-solar.webp` | Four of StandBy's clocks |

## On a phone

`phone/` has eight apps on a phone held upright: `music.webp`, `gallery.webp`,
`videos.webp`, `podcasts.webp`, `calendar.webp`, `tasks.webp`, `files.webp` and
`luna.webp`.
