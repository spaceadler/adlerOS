#!/usr/bin/env python3
"""Looks for lists that have drifted apart, and values that were true once.

    python3 catalog/check.py

What adlerOS knows about its own apps and the services under them is kept in
one place each: app/static/own-apps.js and catalog/built-on.tsv. This checks
that the rest still agrees with them. It only reads, needs nothing installed,
and ends with 1 when it found something."""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC = ROOT / "app" / "static"
# Said once, on purpose: these aren't in the tour (they're how it's got to).
NOT_IN_TOUR = {"app-store", "settings", "live-usage", "terminal"}
# Set by the installer or by Docker, not by you in .env.
NOT_YOURS = {"TS_IP", "DOMAIN", "URL_SCHEME", "VAULT_HOST", "APPS", "STORAGE_DIR"}
found = []


def say(where, what):
    found.append(f"{where}: {what}")


def read(path):
    return (ROOT / path).read_text()


def differ(where, there, wanted, what):
    for x in sorted(set(wanted) - set(there)):
        say(where, f"no {what} {x}")
    for x in sorted(set(there) - set(wanted)):
        say(where, f"{what} {x} isn't one any more")


text = read("app/static/own-apps.js")
start = text.index("const OWN_APPS = [") + len("const OWN_APPS = ")
own = json.loads(text[start:text.index("\n];", start) + 2])
ids = [a["id"] for a in own]
scripts = {p: p.read_text() for p in STATIC.rglob("*.js") if "vendor" not in p.parts}
everything = "\n".join(scripts.values())
index = read("app/static/index.html")

# adlerOS's own apps: icon, opener, page, tour
if len(ids) != len(set(ids)):
    say("own-apps.js", "an app is in it twice")
pages = set(re.findall(r'\{ id: "(adleros[\w-]*)", name:', read("app/static/home/collections.js")))
for a in own:
    if not (STATIC / "dock" / f"{a['id']}.svg").is_file():
        say("static/dock", f"no icon {a['id']}.svg")
    if not re.search(rf"function {a['open']}\(", everything):
        say("own-apps.js", f"{a['id']}'s {a['open']} isn't a function anywhere")
    if a["page"] not in pages:
        say("own-apps.js", f"{a['id']}'s page {a['page']} isn't one of home/collections.js's")
topics = read("app/static/welcome-apps.js").split("const TOPICS", 1)[1].split("\n];", 1)[0]
differ("welcome-apps.js TOPICS", re.findall(r'\["([\w-]+)", "', topics), set(ids) - NOT_IN_TOUR, "app")
for path in scripts:
    name = path.relative_to(STATIC).as_posix()
    if f'/static/{name}"' not in index and "calculator/" not in name and not re.search(rf"[\"'`/]{re.escape(path.name)}", everything):
        say("index.html", f"{name} isn't loaded")
    if name != "own-apps.js" and "/static/dock/" in scripts[path]:
        say(name, "an icon by its file: ownIcon(id) also knows the ones you put in icons/")

# The scripts share one page, so a name can be a function in one of them only.
where = {}
for path, code in scripts.items():
    for fn in re.findall(r"^(?:async )?function (\w+)\(", code, re.M):
        where.setdefault(fn, []).append(path.relative_to(STATIC).as_posix())
for fn, files in where.items():
    if len(files) > 1 and not any("calculator/" in f or "worker" in f for f in files):
        say(", ".join(files), f"{fn}() is a function twice, and the last one wins")

# the services under them
rows = [l.split("\t") for l in read("catalog/built-on.tsv").splitlines() if l and not l.startswith("#")]
extras = {a["id"] for a in own if a.get("optional")}
for r in rows:
    if (len(r) == 6) != (r[0] in extras):
        say("built-on.tsv", f"{r[0]} is optional in one list and not in the other")
    if len(r) != 5 and r[5:] != ["optional"]:
        say("built-on.tsv", f"a row with {len(r)} columns: {r[0]}")
        continue
    if r[0] not in ids:
        say("built-on.tsv", f"{r[0]} isn't an app of adlerOS's")
known = {l.split("\t")[1] for l in read("catalog/known-apps.tsv").splitlines() if l and not l.startswith("#")}
differ("known-apps.tsv", known & {r[1] for r in rows}, {r[1] for r in rows}, "service")
layered = set(re.findall(r'^    id: "([\w-]+)"', read("app/static/welcome-apps.js").split("const LAYERED", 1)[1].split("\n];", 1)[0], re.M))
differ("welcome-apps.js LAYERED", layered - {"mail"}, {r[0] for r in rows if len(r) == 5} - {"podcasts", "live-usage"}, "app over a service")
connected = set(re.findall(r'^  "?([\w-]+)"?: \{ path:', read("app/static/settings.js").split("const CONNECTIONS", 1)[1].split("\n};", 1)[0], re.M))
differ("settings.js CONNECTIONS", {"paperless-ngx" if c == "paperless" else c for c in connected} - {"carto", "map", "mail", "iptv", "ai"}, {r[1] for r in rows}, "service")
python = {p: p.read_text() for p in [*(ROOT / "app").rglob("*.py"), *(ROOT / "agent").glob("*.py")]}
for path, code in python.items():
    if re.search(r'next\(\(a for a in installed_apps\(\) if a\["id"\] (==|in) \(?"', code):
        say(path.relative_to(ROOT), "finds an app by its id only: service_app() knows it by any name")

# settings
example = set(re.findall(r"^([A-Z_]+)=", read(".env.example"), re.M))
for path, code in python.items():
    for key in re.findall(r'(?:install_setting|service_url)\(["\']([A-Z_]+)["\']', code):
        if key not in example | NOT_YOURS:
            say(".env.example", f"no {key} ({path.relative_to(ROOT)} reads it)")

# the same on both sides of the helper
def names(path, name):
    m = re.search(rf"^{name} = (\(.*?\))", read(path), re.M | re.S)
    return set(re.findall(r'"([\w.-]+)"', m[1])) if m else set()
kept = names("app/features/gallery.py", "GALLERY_PERMISSIONS")  # the key install.sh makes only reads
asked = {p for p in re.findall(r'"((?:asset|album|albumAsset|person|memory|face|map)\.\w+)"', read("agent/connect.py"))}
differ("agent/connect.py", asked, kept, "Immich permission")

# the docs
version = re.search(r'ADLEROS_VERSION = "([\d.]+)"', read("app/core/config.py"))[1]
if f"v{version}-" not in read("README.md"):
    say("README.md", f"the badge isn't at {version}")
store = {p.name for p in (ROOT / "catalog" / "store").iterdir() if p.is_dir()}
said = re.search(r"(\d+) apps to install", read("docs/features.md"))
if said and int(said[1]) != len(store):
    say("docs/features.md", f"{said[1]} apps to install, and there are {len(store)}")
types = {w["type"] for w in json.loads(read("app/static/widgets-catalog.json"))["widgets"]}
differ("docs/customizing.md", {t for t in types if f"`{t}`" in read("docs/customizing.md")}, types, "widget type")

print("\n".join(found) if found else f"All agree: {len(ids)} apps, {len(rows)} services under them, version {version}.")
sys.exit(bool(found))
