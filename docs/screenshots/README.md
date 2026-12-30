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
| `mail.webp`, `news.webp`, `journal.webp` | A message, an article and an entry, open next to their lists |
| `home.webp` | The house: lights, switches, the heating, the door |
| `places.webp`, `trips.webp`, `trip.webp` | A few days on the map, the trips, and one of them |
| `recipes.webp`, `recipe.webp` | The recipes, and one with its ingredients and steps |
| `mood.webp`, `mood-numbers.webp` | Today's entry, and the year in numbers |
| `calculator.webp`, `voice-memos.webp` | The two small ones |
| `web.webp`, `code.webp`, `torrents.webp`, `sync.webp` | Web, a repository in Code, Torrents and Sync |

## Overview

`overview/` has a picture for each tab: `day.webp`, `week.webp`, `month.webp`,
`year.webp`, `time.webp` and `links.webp`, and four of Wrapped's slides,
`wrapped.webp`, `wrapped-music.webp`, `wrapped-code.webp` and `wrapped-isos.webp`. The README shows them.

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

`phone/` has apps on a phone held upright: `music.webp`, `gallery.webp`,
`videos.webp`, `podcasts.webp`, `calendar.webp`, `tasks.webp`, `files.webp`,
`luna.webp`, `overview.webp`, `places.webp`, `recipe.webp` and `mail.webp`.

## Videos

`../video/` has two, recorded from a real install with made-up data, and
`preview.webp`, the moving picture at the top of the README:

| File | What it shows |
| --- | --- |
| `adleros.webm` | The desktop, files that are the same on the computer and the phone, and the apps underneath |
| `overview-and-more.webm` | Overview, Wrapped, Web, Code, Torrents, Sync, Places, Trips, Mail, Links, Home, Recipes, Mood and the phone |

## The photos

The wallpaper and the older photos are NASA's. The rest, all from people who
let anyone use them (CC0 or the public domain, unless it says otherwise), some
of them cropped:

- **Bergen:** [norway_0134](https://www.flickr.com/photos/22922642@N02/2632075374), [IMG_8404](https://www.flickr.com/photos/37719992@N03/44327444291), [Bergen](https://www.flickr.com/photos/76319087@N08/48764467128), [Bergen - Norway](https://www.flickr.com/photos/52775988@N00/51433295589), [Lyselven, Myrdalen, Bergen, Norway](https://www.flickr.com/photos/32195137@N05/17728402402), [03-Bergen Norway](https://www.flickr.com/photos/76319087@N08/48715625296).
- **Gothenburg:** [Älvsborg Bridge, Gothenburg, Sweden](https://www.flickr.com/photos/134116585@N04/20036594308), [Stena Danica, Älvsborg Bridge, Gothenburg, Sweden](https://www.flickr.com/photos/134116585@N04/20224601815), [Swedish Evening Sky @sea of Gothenburg, Sweden](https://www.flickr.com/photos/134116585@N04/20182942811).
- **Stockholm:** [Riddarholmen](https://www.flickr.com/photos/155335734@N04/25602845797), [Gamla Stan](https://www.flickr.com/photos/155335734@N04/40428654612), [The Stockholm watcher](https://www.flickr.com/photos/44599120@N00/22964813236), [The Royal Palace](https://www.flickr.com/photos/155335734@N04/39812000744).
- **Copenhagen:** [Nyhavn, Copenhagen](https://www.flickr.com/photos/63234672@N04/7541745348), [Nyhavn Copenhagen - BootieTrap](https://www.flickr.com/photos/141973883@N05/27982745085), [Boat Tours Nyhavn, Copenhagen](https://www.rawpixel.com/image/3299508/free-photo-image-denmark-architecture-barge), [copenhagen bicycles](https://www.flickr.com/photos/188499130@N03/49940265157), [Winter Harbour - Cycling in Winter in Copenhagen](https://www.flickr.com/photos/96425387@N00/3262238313), [Copenhagen, park with pond in fall colours](https://commons.wikimedia.org/w/index.php?curid=180252429), [Entrance to Tivoli Gardens, Copenhagen](https://www.flickr.com/photos/63234672@N04/7625253038), [Easy Rider](https://www.flickr.com/photos/96425387@N00/1545186676).
- **Food:** [Bowl Soup](https://stocksnap.io/photo/bowl-soup-WOZ7PQGMMI), [Free English pancake plate image](https://www.rawpixel.com/image/5912657/image-background-public-domain-food), [12-FEB-2024 - OS201 VIE-FRA (OE-LBO - A320) (04)](https://commons.wikimedia.org/wiki/File:12-FEB-2024_-_OS201_VIE-FRA_%28OE-LBO_-_A320%29_%2804%29.jpg) by Simply Aviation (CC BY 4.0), [Chana masala (5727362126)](https://commons.wikimedia.org/wiki/File:Chana_masala_%285727362126%29.jpg) by Johan Bichel Lindegaard (CC BY 2.0), [Apple Caramel Cake by Leela (8923962544)](https://commons.wikimedia.org/wiki/File:Apple_Caramel_Cake_by_Leela_%288923962544%29.jpg) by Vee Satayamas (CC BY 2.0), [Pasta with tomatoes (7148182009)](https://commons.wikimedia.org/wiki/File:Pasta_with_tomatoes_%287148182009%29.jpg) by Luca Nebuloni (CC BY 2.0), [Greek salad (5178297958)](https://commons.wikimedia.org/wiki/File:Greek_salad_%285178297958%29.jpg) by Geoff Peters (CC BY 2.0).
