"""Films and series in the register, by Jellyfin's id, or by the file (l: and
its path) without Jellyfin. An episode is its series. When is the last time
you watched it. Titles and what it's about are from the internet."""
import time
import urllib.error

from features.videos import JF_FIELDS, JF_ID_RE, jf_conn, jf_item, jf_json, jf_search, jf_user, videos_local, videos_progress, videos_roots
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, batches, good, keyed, line, matching, midnight, plays, said, seconds, within

KINDS = {"movie": "film", "video": "film", "series": "series"}
PAGE, PAGES = 500, 10  # of what you watched, the last first
LATEST = 200           # of what's new in Jellyfin


def thing(i, start="", about=None):
    """i: as Videos has it (jf_item). An episode gives its series."""
    if i["type"] == "episode":
        return Thing("series", keyed(i["seriesId"]), line(i["series"], LONGEST), start=start, about=about or "")
    return Thing(KINDS[i["type"]], keyed(i["id"]), line(i["name"], LONGEST), start=start, about=line(i["overview"]) if about is None else about)


def once(things):
    found = {}
    for t in things:
        found.setdefault(t.key, t)
    return list(found.values())


def watched_at(i):
    """When Jellyfin says you last began it, in seconds, or 0."""
    at = (i.get("UserData") or {}).get("LastPlayedDate")
    return seconds(at) if at else 0


def watched(since):
    """[(when you began it, the film or episode, its length)] of what you
    watched to the end, the last first."""
    out = []
    for page in range(PAGES):
        got = jf_json("/Items", {"userId": jf_user(), "recursive": "true", "includeItemTypes": "Movie,Video,Episode", "filters": "IsPlayed", "sortBy": "DatePlayed", "sortOrder": "Descending",
                                 "startIndex": page * PAGE, "limit": PAGE}).get("Items") or []
        out += good(lambda i: (watched_at(i), jf_item(i), (i.get("RunTimeTicks") or 0) / 1e7), got)
        if len(got) < PAGE or out and out[-1][0] < since:
            break
    return [x for x in out if x[0] >= since]


def local():
    """{its id, or an episode's file: (the item, when it was last on, if it's seen)}."""
    if not videos_roots():
        raise LookupError("neither Jellyfin nor a folder")
    on, out = videos_progress(), {}
    for i in (i for shelf in videos_local() for i in shelf["items"]):
        files = [e for s in i["seasons"] for e in s["episodes"]] if i["type"] == "series" else [i]
        for f in files:
            seen = on.get(f["local"]) or {}
            out[f["id"]] = (i, seen.get("at") or 0, bool(seen.get("done")), f["name"])
        if i["type"] == "series":
            out[i["id"]] = (i, max(out[f["id"]][1] for f in files), False, "")
    return out


def here(viewer):
    return once(good(lambda x: thing(x[0], said(x[1], viewer)), [x for k, x in local().items() if x[0]["id"] == k]))


def find(words, viewer):
    if not all(jf_conn()):
        return matching(words, here(viewer))
    return once(good(thing, jf_search(words)["items"]))


def get(kind, key, viewer):
    if not all(jf_conn()):
        return next((t for t in here(viewer) if (t.kind, t.key) == (kind, key)), None)
    if not JF_ID_RE.match(key):
        return None
    try:
        got = jf_json(f"/Items/{key}", {"userId": jf_user()})
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    t = next(good(lambda i: thing(jf_item(i), said(watched_at(i), viewer)), [got]), None)
    return t if t and (t.kind, t.key) == (kind, key) else None


def between(first, last, viewer):
    """What you watched, each film and series once with the first time in these
    days: to the end anywhere, or for a while in adlerOS."""
    on = [(p["item"], start) for p, start in plays(("video",), first, last, viewer)]
    if not all(jf_conn()):
        there = local()
        rows = [(there[k][0], start) for k, start in on if k in there] + [(x[0], said(x[1], viewer)) for x in there.values()]
    else:
        rows = [(i, said(at, viewer)) for at, i, _ in watched(midnight(first, viewer).timestamp())]
        ids = list(dict.fromkeys(k for k, _ in on if JF_ID_RE.match(k)))[:100]
        known = {i["id"]: i for i in good(jf_item, jf_json("/Items", {"userId": jf_user(), "ids": ",".join(ids), "Fields": JF_FIELDS}).get("Items") or [])} if ids else {}
        rows += [(known[k], start) for k, start in on if k in known]
    return once(sorted(within(first, last, good(lambda x: thing(*x), rows)), key=lambda t: t.start))


def lately(since, viewer):
    """What's new, an hour's episodes of a series as one, by the day Jellyfin
    added it; and what you saw to the end. Jellyfin keeps when you began, so
    the end is that and its length. Seen again is no second end."""
    now = time.time()
    if not all(jf_conn()):
        ended = [(at, thing(i, said(at, viewer)), name, k) for k, (i, at, done, name) in local().items() if done]
        new = []
    else:
        ended = list(good(lambda x: (x[0] + x[2], thing(x[1], said(x[0], viewer)), x[1]["name"], x[1]["id"]), watched(since - 86400)))
        got = jf_json("/Items", {"userId": jf_user(), "recursive": "true", "includeItemTypes": "Movie,Video,Episode", "sortBy": "DateCreated", "sortOrder": "Descending",
                                 "limit": LATEST, "Fields": f"{JF_FIELDS},DateCreated"}).get("Items") or []
        new = batches(good(lambda i: (seconds(i["DateCreated"]), thing(jf_item(i)).key, jf_item(i)), got), since)
    found = [Happened(f"videos-finished-{k}", "finished", at, t, f"You watched {t.title}" + (f": {line(name)}" if t.kind == "series" else "")) for at, t, name, k in ended if since < at <= now]
    for name, at, items in new:
        t = thing(items[0])
        what = "Ready to watch" if t.kind == "film" else f"New episode: {line(items[0]['name'])}" if len(items) == 1 else f"{len(items)} new episodes"
        found.append(Happened(f"videos-new-{name}", "new", at, t, f"{t.title}: {what}"))
    return sorted(found, key=lambda h: h.at)


register(App("videos", ("film", "series"), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"new": "A new film or episodes are in Jellyfin", "finished": "You watched a film or an episode to the end"}))
