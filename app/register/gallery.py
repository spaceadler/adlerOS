"""Photos in the register, from Immich: when one was taken by the clock where
you were, where, and the names of the people in it. Where comes from what
Places keeps of your photos (features/shots.py), so a spot that's known to be
wrong, or near a place you've hidden, isn't told, and a new photo has none for
up to an hour. A file's name and its description can be anybody's."""
import datetime as dt
import sqlite3
import time
import urllib.error
from concurrent.futures import ThreadPoolExecutor

from features.faces import people
from features.gallery import UUID_RE, immich_json
from features.shots import taken
from register import MOST, THEIRS, App, Happened, Place, Thing, register
from register.shared import HOUR, LONGEST, batches, good, has, line, midnight, reach, seconds, within

LIKE = 24          # photos that look like the words: Immich always has some, the less like them the further down
PEOPLE = 3         # people the words can name
PARTS, EACH = 12, 16  # of a long stretch: so many parts, so many photos of each
PAGES = 10         # of a thousand, of what came in


def asked(**body):
    return immich_json("search/metadata", body={"withExif": True, "withPeople": True, "size": MOST, **body}, method="POST")["assets"]


def stamp(at):
    return dt.datetime.fromtimestamp(at, dt.timezone.utc).isoformat()


def spots(days):
    """{a photo's id: its Place} for the photos of these days."""
    days = sorted(d for d in days if d)
    try:
        return {i: Place(town or country, lat=lat, lon=lon) for i, _, _, lat, lon, town, country in (taken(days[0], days[-1]) if days else ())}
    except (sqlite3.Error, OSError):  # the photos are still there without it
        return {}


def things(assets, viewer):
    assets = [a for a in assets if isinstance(a, dict) and not a.get("isTrashed")]
    there = spots({str(a.get("localDateTime") or "")[:10] for a in assets})

    def thing(a):
        at = dt.datetime.fromtimestamp(seconds(a["fileCreatedAt"]), dt.timezone.utc)
        # Immich has the time on the wall there as if it were UTC: the difference is the zone.
        ahead = dt.timedelta(minutes=round((seconds(a["localDateTime"]) - at.timestamp()) / 60)) if a.get("localDateTime") else None
        zone = dt.timezone(ahead) if ahead is not None and abs(ahead) < dt.timedelta(days=1) else viewer
        names = dict.fromkeys(line(p.get("name")) for p in a.get("people") or [] if not p.get("isHidden"))
        return Thing("photo", a["id"], line(a.get("originalFileName"), LONGEST) or "A photo", start=at.astimezone(zone).isoformat(timespec="seconds"),
                     where=(there[a["id"]],) if a["id"] in there else (), names=tuple(n for n in names if n), about=line((a.get("exifInfo") or {}).get("description")))
    return list({t.key: t for t in good(thing, assets)}.values())


def find(words, viewer):
    """The newest of whoever the words name, then what looks like the words."""
    found = [a for p in [p for p in people() if p["name"] and has(words, p["name"])][:PEOPLE] for a in asked(personIds=[p["id"]], size=LIKE, order="desc")["items"]]
    try:
        found += immich_json("search/smart", body={"query": words, "page": 1, "size": LIKE, "withExif": True, "withPeople": True}, method="POST")["assets"]["items"]
    except (OSError, ValueError, KeyError):  # its machine learning is off, say
        if not found:
            raise
    return things(found, viewer)


def get(kind, key, viewer):
    if not UUID_RE.match(key):
        return None
    try:
        return next(iter(things([immich_json(f"assets/{key}")], viewer)), None)
    except urllib.error.HTTPError as e:
        if e.code in (400, 404):  # 400 is how it says there's no such photo
            return None
        raise


def between(first, last, viewer):
    """All of them when there are at most 200. Of more, a pick that's the same
    every time: the stretch in twelve equal parts, and the first sixteen photos
    of each."""
    a, z = midnight(first, viewer).timestamp() - 14 * HOUR, midnight(last, viewer, 1).timestamp() + 14 * HOUR  # a day is the one where you were
    got = asked(takenAfter=stamp(a), takenBefore=stamp(z), order="asc")
    if not got.get("nextPage"):
        return within(first, last, things(got["items"], viewer))
    a, z = midnight(first, viewer).timestamp(), midnight(last, viewer, 1).timestamp()
    step = (z - a) / PARTS
    with ThreadPoolExecutor(4) as pool:
        parts = list(pool.map(lambda n: asked(takenAfter=stamp(a + n * step), takenBefore=stamp(a + (n + 1) * step - 0.001), size=EACH, order="asc")["items"], range(PARTS)))
    return within(first, last, things([x for p in parts for x in p], viewer))


def lately(since, viewer):
    """An hour's new photos as one, by when Immich got them, with the last one
    taken. An Immich that doesn't say when it got a photo has no news."""
    a, z = reach(since), int(time.time()) // HOUR * HOUR
    rows, page = [], 1
    while a < z and page and page <= PAGES:
        got = asked(createdAfter=stamp(a), createdBefore=stamp(z - 0.001), size=1000, page=page, withExif=False, withPeople=False)
        rows += good(lambda x: (seconds(x["createdAt"]), "photos", x), got["items"])
        page = int(got.get("nextPage") or 0)

    def happened(batch):
        name, at, new = batch
        newest = max(things(new, viewer), key=lambda t: seconds(t.start))
        return Happened(f"gallery-new-{name}", "new", at, newest, "A new photo" if len(new) == 1 else f"{len(new)} new photos")
    return list(good(happened, batches(rows, since)))


register(App("gallery", ("photo",), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"new": "New photos came in, an hour's at a time"}))
