"""The home screen's arrangement: collections and where you moved apps,
the order on each page, folders, the dock's pins, dock icons, the web
search address."""
import json
import re

from core.config import COLLECTION_ORDER, DOCK_ICONS, DOCK_MAX_PINS, HOMELAB_MODE, ICON_OVERRIDES, STATIC
from core.settings import load_settings, save_settings
from features.apps import BACKGROUND, EXTRAS, installed_apps, read_catalog



def collection_name(collection_id):
    """A collection's title, from its folder name: life -> Life, home-lab -> Home lab."""
    if collection_id == BACKGROUND:
        return "In the background"
    return "Extras" if collection_id == EXTRAS else collection_id.replace("-", " ").capitalize()


def collections(apps):
    """The collections that have apps, in catalog order, Extras last."""
    order = list(COLLECTION_ORDER)
    for app in read_catalog() if HOMELAB_MODE else []:
        if app["genre"] not in order:
            order.append(app["genre"])
    present = {a["genre"] for a in apps} - {BACKGROUND}
    ids = [c for c in order if c in present and c != EXTRAS]
    ids += sorted(c for c in present if c not in ids and c != EXTRAS)
    if EXTRAS in present:
        ids.append(EXTRAS)
    return [{"id": c, "name": collection_name(c)} for c in ids]


def placements():
    """Collections you've put apps in yourself, like moving a file between
    folders: {app id: collection}. Only where an app shows, not what it is:
    a core app stays core (admin mode to stop it) wherever you put it."""
    placed = load_settings().get("placed")
    return placed if isinstance(placed, dict) else {}


def placed(apps):
    """The apps with your placements applied; "home" is where one came from."""
    mine = placements()
    return [{**a, "genre": mine[a["id"]], "home": a["genre"]} if mine.get(a["id"]) not in (None, a["genre"]) else a
            for a in apps]


def collection_choices():
    """Every collection an app can be put in, empty ones too, Extras last."""
    ids = list(COLLECTION_ORDER)
    for app in read_catalog() if HOMELAB_MODE else []:
        if app["genre"] not in ids and app["genre"] != EXTRAS:
            ids.append(app["genre"])
    return [{"id": c, "name": collection_name(c)} for c in ids + [EXTRAS]]


def app_order():
    """Your arrangement of each collection: {collection: [app ids]}."""
    order = load_settings().get("order")
    return order if isinstance(order, dict) else {}


# adlerOS's own apps by kind (the pages are static/home/collections.js's), or
# the four pages there were before, where somebody had put things in place.
KIND, BEFORE = "kind", "before"


def home_pages():
    """Which of the two this home screen has, decided once: by kind, unless
    there's an arrangement made by hand already. That one waits to be asked."""
    settings = load_settings()
    pages = settings.get("homePages")
    if pages not in (KIND, BEFORE):
        pages = BEFORE if any(settings.get(k) for k in ("order", "folders", "placed")) else KIND
        save_settings({"homePages": pages})
    return pages


def own_page_ids():
    return {a["page"] for a in own_apps()}


def arranged(order):
    """What changes when adlerOS's own pages go by kind, in this order: theirs
    alone, and how they were is kept for put_back()."""
    own, now, kept = own_page_ids(), app_order(), homes_before()
    rest = {c: v for c, v in now.items() if c not in own}
    was = {"pages": home_pages(), "order": {c: v for c, v in now.items() if c in own}}
    if was != {"pages": KIND, "order": order}:  # asked twice: nothing new to go back to
        kept = [*kept[:1], *kept[1:][-8:], was]  # the first, which may be all by hand, is never dropped
    return {"homePages": KIND, "order": {**rest, **order}, "homeBefore": kept}


def homes_before():
    """How adlerOS's own pages were before each time they were arranged, oldest first."""
    kept = load_settings().get("homeBefore")
    return kept if isinstance(kept, list) else []


def put_back():
    """adlerOS's own pages as they were before the last arranged(), or None when
    there's nothing kept. What you changed on the other pages since then stays."""
    *kept, was = homes_before() or [None]
    if not was:
        return None
    own = own_page_ids()
    return {"homePages": was["pages"], "order": {**{c: v for c, v in app_order().items() if c not in own}, **was["order"]},
            "homeBefore": kept}


def own_apps():
    """adlerOS's own apps, as the page has them (static/own-apps.js): each its
    id, name, about, page and the rest."""
    text = (STATIC / "own-apps.js").read_text()
    start = text.index("const OWN_APPS = [") + len("const OWN_APPS = ")
    return json.loads(text[start:text.index("\n];", start) + 2])


# adlerOS's own windows you can pin like an app (and unpin): pre-pinned,
# once, after whatever you'd pinned already.
# adlerOS's own, pinned (and unpinned, moved about) like any app; in the dock
# from the start, in this order, until you take them out.
BUILTIN_PINS = tuple(f"adleros:{a['id']}" for a in own_apps())
# A new dock: all of them A to Z, but the extras and the few that say no (own-apps.js).
DOCK_FIRST = tuple(f"adleros:{a['id']}" for a in sorted(own_apps(), key=lambda a: a["name"].casefold()) if a.get("dock", True) and not a.get("optional"))[:DOCK_MAX_PINS]
DOCK_SEED = 2  # 1: My Computer and the Terminal pinned; 2: the App Store, Settings and Live Usage too


def dock_pins():
    """Pinned to the dock, in order: installed apps and adlerOS's own."""
    settings = load_settings()
    pins = settings.get("dock", [])
    if not isinstance(pins, list):
        pins = []
    seeded = settings.get("dockSeeded")
    seeded = 1 if seeded is True else seeded if isinstance(seeded, int) else 0
    if seeded < DOCK_SEED:
        # The three that used to stay in the dock whatever you did join the
        # pins, after your apps; the rest as you had them.
        new = DOCK_FIRST if seeded < 1 else ("adleros:app-store", "adleros:settings", "adleros:live-usage")
        own = [p for p in (DOCK_FIRST if seeded < 1 else BUILTIN_PINS) if p in new or p in pins] + [p for p in BUILTIN_PINS if seeded < 1 and p in pins and p not in DOCK_FIRST]
        pins = ([p for p in pins if p not in BUILTIN_PINS] + own)[:DOCK_MAX_PINS]
        save_settings({"dock": pins, "dockSeeded": DOCK_SEED})
    installed = {a["id"] for a in installed_apps()}
    return [p for p in pins if p in installed or p in BUILTIN_PINS]


FOLDER_ID = re.compile(r"[a-z0-9]{1,16}")


def app_folders(installed=None):
    """Your folders on the home screen, {id: {name, collection, apps}}: apps
    that are gone left out, and a folder with none left gone too."""
    raw = load_settings().get("folders")
    if not isinstance(raw, dict):
        return {}
    ids = installed if installed is not None else {a["id"] for a in installed_apps()}
    found = {}
    for fid, f in raw.items():
        if not (isinstance(fid, str) and FOLDER_ID.fullmatch(fid) and isinstance(f, dict)):
            continue
        apps = [a for a in f.get("apps", []) if a in ids]
        if apps:
            found[fid] = {"name": str(f.get("name", "Folder"))[:30], "collection": f.get("collection"), "apps": apps}
    return found


def dock_icon_path(name):
    if name not in DOCK_ICONS:
        return None
    for suffix in (".svg", ".png", ".webp"):
        mine = ICON_OVERRIDES / f"{name}{suffix}"
        if mine.is_file():
            return mine
    return STATIC / "dock" / f"{name}.svg"


def valid_search_url(url):
    return (isinstance(url, str) and len(url) <= 500 and url.isprintable() and " " not in url
            and re.match(r"https?://[^/?#]+", url) is not None and "{QUERY}" in url)
