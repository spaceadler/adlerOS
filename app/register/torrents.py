"""Torrents in the register: what's in qBittorrent, and when one finished. Their
names are somebody else's words."""
import datetime as dt
import time

from features.torrents import everything, lite
from register import App, Happened, Thing, register
from register.day_shared import LONGEST, good, has, line, midnight, said


def rows():
    return list((everything().get("torrents") or {}).items())


def thing(row, start=""):
    t = lite(*row)
    state = "Finished" if t["done"] else f"{t['progress']:.0%}"
    return Thing("torrent", t["id"], line(t["name"], LONGEST), start=start, about=line(", ".join(x for x in (state, t["category"], *t["tags"]) if x)))


def done_at(row):
    """When it finished. One whose files were here already never did."""
    t = row[1]
    at = t.get("completion_on") or 0
    return at if (t.get("progress") or 0) >= 1 and (t.get("downloaded") or 0) > 0 and 0 < at <= time.time() else None


def find(words, viewer):
    found = list(good(lambda r: has(words, r[1].get("name"), r[1].get("category"), r[1].get("tags")) and thing(r), rows()))
    return sorted(found, key=lambda t: not has(words, t.title))


def get(kind, key, viewer):
    return next((thing(r) for r in rows() if r[0] == key), None)


def between(first, last, viewer):
    """The ones that finished on these days."""
    a, z = (midnight(dt.date.fromisoformat(d) + dt.timedelta(days=more), viewer).timestamp() for d, more in ((first, 0), (last, 1)))
    return sorted(good(lambda r: a <= (done_at(r) or 0) < z and thing(r, said(done_at(r), viewer)), rows()), key=lambda t: t.start)


def lately(since, viewer):
    def happened(r):
        at = done_at(r)
        return at and at > since and Happened(f"torrent-finished-{r[0]}-{at}", "finished", at, thing(r, said(at, viewer)), f"{thing(r).title} finished")
    return sorted(good(happened, rows()), key=lambda h: h.at)


register(App("torrents", ("torrent",), private=True, outside=True, find=find, get=get, between=between, lately=lately,
             events={"finished": "A torrent finished"}))
