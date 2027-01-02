"""The page Metrics: every metric with its switch, and deleting what one has
kept. Deleting is a step of its own, for one that's off, and never happens by
itself. Only the logged-in page comes here (routes/metrics.py)."""
import threading

from features import calculations, calls, chats_sync, house_days, inside, kept_counts, lookback, metrics, music, places, shots, suggest, suggest_facts, suggest_kept, time_metrics, time_spent, year, years
from features.metrics import KIND
from mcp.registry import APPS

_lock = threading.Lock()
PAST = {"texts": "chats", "calls": "phone", "places": "places"}  # what Suggestions has in memory of it


def rows(open_, sql, *args):
    with open_ as db:
        return db.execute(sql, args).fetchone() is not None


def plays(which):
    kinds = [k for k in time_spent.KINDS if time_spent.METRIC.get(k, "heard") == which]
    return lambda: rows(time_spent.opened(), f"SELECT 1 FROM plays WHERE kind IN ({','.join('?' * len(kinds))}) LIMIT 1", *kinds), lambda: time_spent.forget(which)


def shown_before(kind):
    return lambda: suggest_kept.was_shown(kind), lambda: suggest_kept.forget(kind)


# What's kept of one: (whether there is anything, what deletes it).
KEPT = {
    "music": plays("music"), "heard": plays("heard"), "tv": plays("tv"),
    "time": (lambda: rows(time_spent.opened(), "SELECT 1 FROM spent LIMIT 1"), lambda: time_spent.forget("time")),
    "play-counts": (lambda: music.MUSIC_PLAYS.exists(), lambda: music.MUSIC_PLAYS.unlink(missing_ok=True)),
    "places": (lambda: rows(places.opened(), "SELECT 1 FROM points LIMIT 1") or rows(places.opened(), "SELECT 1 FROM places LIMIT 1"), places.forget),
    "photo-places": (shots.any_kept, shots.forget),
    "calls": (lambda: rows(calls._kept, "SELECT 1 FROM calls LIMIT 1"), calls.forget),
    "texts": (lambda: rows(chats_sync._kept, "SELECT 1 FROM days LIMIT 1"), chats_sync.forget),
    "waiting": (lambda: not metrics.on("texts") and rows(chats_sync._kept, "SELECT 1 FROM sides WHERE mine OR theirs LIMIT 1"), chats_sync.forget_sides),
    "alarm-sleep": (lambda: rows(time_metrics.kept_times(), "SELECT 1 FROM rings LIMIT 1"), time_metrics.forget_rings),
    "calculator": (lambda: rows(calculations._kept, "SELECT 1 FROM made LIMIT 1"), calculations.forget),
    "home": (lambda: rows(house_days._kept, "SELECT 1 FROM did LIMIT 1"), house_days.forget),
    **{which: (lambda which=which: rows(kept_counts._kept, f"SELECT 1 FROM {which} LIMIT 1"), lambda which=which: kept_counts.forget(which)) for which in kept_counts.COUNTED},
}


def kept(which):
    """(whether anything is kept of it, what deletes it)."""
    return shown_before(which.removeprefix(KIND)) if which.startswith(KIND) else KEPT.get(which, (lambda: False, None))


def listed():
    every = metrics.every()
    own = {which: metrics.switch(which) for which in every}

    def one(m):
        without = [every[n].name for n in m.needs if not metrics.on(n)]
        return {"id": m.id, "name": m.name, "about": m.about, "reads": m.reads, "shows": m.shows, "stored": [{"file": f"data/{file}", "what": what} for file, what in m.stored], "ai": [APPS[a][0] for a in m.ai],
                "on": own[m.id], "without": without, "again": m.again, "kept": not own[m.id] and kept(m.id)[0]()}
    return {"groups": [{"id": g, "name": name, "about": about, "metrics": [one(m) for m in every.values() if m.group == g]} for g, (name, about) in metrics.GROUPS.items()]}


def turn(which=None, group=None, on=None):
    """One of them, or a whole group."""
    every = metrics.every()
    if not isinstance(on, bool):
        raise ValueError("on: true or false")
    if group is not None and (not isinstance(group, str) or group not in metrics.GROUPS) or group is None and (not isinstance(which, str) or which not in every):
        raise LookupError("There's no such metric.")
    ids = [m.id for m in every.values() if m.group == group] if group is not None else [which]
    with _lock:
        mine = {i for i in ids if i in metrics.ALL and i != "time" and not i.startswith(KIND)}
        if mine:
            metrics.keep(metrics.off() - mine if on else metrics.off() | mine)
        for i in ids:
            if i == "time":
                time_spent.change({"on": on})
            elif i.startswith(KIND):
                suggest_kept.turn(i.removeprefix(KIND), on)
    forget_worked_out(ids)
    return listed()


def forget_worked_out(ids):
    """What's in memory of them goes, and Suggestions looks again without them, or with them."""
    for module in (lookback, year, years):
        with module._lock:
            module._kept.clear()
    with inside._lock:
        inside._lists.clear()
    suggest.changed({PAST[i] for i in ids if i in PAST}, bool({*ids} & {"mood", "music", "mood-texting", "trips", "photo-places", *PAST}) or any(i.startswith(KIND) for i in ids))


def forget(which):
    """Deletes what's kept of one that's off."""
    if not isinstance(which, str) or which not in metrics.every():
        raise LookupError("There's no such metric.")
    if metrics.switch(which):
        raise ValueError("Turn it off first, or it would begin again at once.")
    there, delete = kept(which)
    if not delete:
        raise ValueError("Nothing is kept of it.")
    if there():
        delete()
    return listed()
