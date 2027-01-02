"""Three things that count something about you, each in a function of its own,
so each has its own switch in Metrics. They're for your page
only, asked for when you open them, and nothing but the alarm's times is kept.

    mood_at_places   how you felt on days at the places you go to most
    heard_on_ways    what you listen to on which way
    sleep_by_alarm   how long you slept on days the alarm rang; note_rings is
                     what it needs, and has to be off with it

A comparison has at least fourteen days on each side, says both counts and both
averages, and never why. A number that's missing that day isn't a zero."""
import datetime as dt
import statistics
import time
from collections import Counter, defaultdict

from features import metrics
from features.mood import entries, trackers
from features.places import called, opened
from features.suggest_patterns import SIDE, said
from features.time_spent import played
from features.time_watch import opened as kept_times
from register.shared import line

YEAR, HALF = 364, 182     # days looked at
MOST, FEWEST = 8, 3       # places or ways shown; how often a way was taken, to be one
LONGEST_WAY = 3 * 3600
SLEPT = ("hours_slept", "sleep")
KINDS = {"song": "Music", "podcast": "Podcast", "book": "Audiobook", "video": "Video", "channel": "Live TV"}


def span(viewer, days):
    today = dt.datetime.now(viewer).date()
    return (today - dt.timedelta(days=days)).isoformat(), (today - dt.timedelta(days=1)).isoformat()


def daily(tag, first, last, viewer):
    """{day: the average of what you wrote down for it}."""
    found = defaultdict(list)
    for e in entries(first, last, viewer):
        for name, n in e["values"]:
            if name == tag and isinstance(n, (int, float)):
                found[e["day"]].append(n)
    return {day: statistics.fmean(v) for day, v in found.items()}


def mood_tag():
    """Your mood as Mood has it, or the first thing you keep on a scale."""
    scales = [t for t in trackers() if t["type"] == "range" and not t["hidden"]]
    best = next((t for t in scales if t["tag"] == "mood"), scales[0] if scales else None)
    if not best:
        raise LookupError("Mood has nothing on a scale yet.")
    return best["tag"], line(best["label"], 60)


def beside(values, with_it, known):
    """(average with, days with, average without, days without), or None with
    fewer than fourteen days on either side. Days that aren't known for are on neither."""
    a, z = [v for d, v in values.items() if d in with_it], [v for d, v in values.items() if d in known and d not in with_it]
    return (statistics.fmean(a), len(a), statistics.fmean(z), len(z)) if min(len(a), len(z)) >= SIDE else None


def days_of(start, stop, viewer):
    day, last = dt.datetime.fromtimestamp(start, viewer).date(), dt.datetime.fromtimestamp(max(start, stop - 1), viewer).date()
    while day <= last:
        yield day.isoformat()
        day += dt.timedelta(days=1)


def stays(first, viewer):
    """[(start, stop, about, place, its name, its town, whether it's hidden)] since a day."""
    since = dt.datetime.combine(dt.date.fromisoformat(first), dt.time(), viewer).timestamp()
    with opened() as db:
        return db.execute("SELECT s.start, s.stop, s.about, p.id, p.name, p.town, p.hidden FROM stays s JOIN places p ON p.id = s.place WHERE s.stop > ? ORDER BY s.start", (since,)).fetchall()


def mood_at_places(viewer):
    metrics.need("mood-places")
    first, last = span(viewer, YEAR)
    tag, label = mood_tag()
    on, known, names = defaultdict(set), set(), {}
    for start, stop, _, place, name, town, hidden in stays(first, viewer):
        days = {d for d in days_of(start, stop, viewer) if first <= d <= last}
        known |= days
        if not hidden and name:
            on[place] |= days
            names[place] = called(name, town)
    values, out = daily(tag, first, last, viewer), []
    for place in sorted(on, key=lambda p: -len(on[p])):
        got = beside(values, on[place], known)
        if got:
            a, n, z, m = got
            out.append({"place": place, "name": names[place], "with": [round(a, 2), n], "without": [round(z, 2), m],
                        "says": f"On days at {line(names[place], 60)} ({n} days), {label} was {said(a)} on average. On days without ({m} days), it was {said(z)}."})
    return {"label": label, "items": out[:MOST], "side": SIDE}


def heard_on_ways(viewer):
    """What played in adlerOS between two of your places, for the ways you take most."""
    metrics.need("heard-ways")
    first, last = span(viewer, HALF)
    ways, rows = defaultdict(list), stays(first, viewer)
    for a, b in zip(rows, rows[1:]):
        if a[3] != b[3] and not a[6] and not b[6] and a[4] and b[4] and not a[2] and 0 < b[0] - a[1] <= LONGEST_WAY:
            ways[a[3], b[3]].append((a[1], b[0]))
    names = {r[3]: called(r[4], r[5]) for r in rows}
    usual = sorted((w for w in ways if len(ways[w]) >= FEWEST), key=lambda w: -len(ways[w]))[:MOST]
    plays = [(p["at"], p["at"] + p["seconds"], p) for p in played(first, dt.datetime.now(viewer).date().isoformat())] if usual else []
    out = []
    for way in usual:
        what, heard = Counter(), 0
        for start, stop in ways[way]:
            on = [(min(stop, z) - max(start, a), p) for a, z, p in plays if z > start and a < stop]
            on = [(s, p) for s, p in on if s >= 30]
            heard += bool(on)
            for s, p in on:
                what[p["kind"], line(p["by"] or p["of"] or p["title"], 100)] += s
        out.append({"from": line(names[way[0]], 100), "to": line(names[way[1]], 100), "times": len(ways[way]), "heard": heard,
                    "most": [{"kind": KINDS.get(kind, kind), "name": name, "minutes": max(1, round(s / 60))} for (kind, name), s in what.most_common(3)]})
    return {"items": out}


# ------------------------------------------------------------- the alarm and your sleep

def note_rings(alarms, viewer):
    """When an alarm rang today, once a day for each: Clock itself only knows
    the last time. Called as a page sends its alarms."""
    if not metrics.on("alarm-sleep"):
        return
    now, found = time.time(), []
    for a in alarms if isinstance(alarms, list) else []:
        try:
            at = dt.datetime.fromtimestamp(a["lastRang"] * 60, viewer)
            if now - 86400 < at.timestamp() <= now + 60 and (a.get("early") == a["lastRang"] or (at.hour, at.minute) == (a["h"], a["m"])):
                found.append((at.date().isoformat(), str(a["id"])[:60], at.hour * 60 + at.minute))
        except (KeyError, TypeError, ValueError, OverflowError, OSError, AttributeError):
            continue
    if found:
        with kept_times() as db:
            db.execute("DELETE FROM rings WHERE day < ?", ((dt.date.today() - dt.timedelta(days=2 * YEAR)).isoformat(),))
            db.executemany("INSERT OR IGNORE INTO rings VALUES (?, ?, ?)", found)


def forget_rings():
    with kept_times() as db:
        db.execute("DELETE FROM rings")


def sleep_by_alarm(viewer):
    """The last days with both, side by side, and the comparison once there's
    enough for one. Only days since the first ring that's known count."""
    metrics.need("alarm-sleep")
    first, last = span(viewer, YEAR)
    last = dt.datetime.now(viewer).date().isoformat()  # last night is today's
    tag = next((t["tag"] for name in SLEPT for t in trackers() if t["tag"] == name), None)
    if not tag:
        raise LookupError("Mood doesn't have how long you slept.")
    with kept_times() as db:
        rang = dict(db.execute("SELECT day, min(minute) FROM rings WHERE day BETWEEN ? AND ? AND minute BETWEEN 180 AND 780 GROUP BY day", (first, last)).fetchall())
    slept = daily(tag, first, last, viewer)
    values = {d: v for d, v in slept.items() if rang and d >= min(rang)}
    got = beside(values, set(rang), set(values))
    rows = [{"day": d, "rang": f"{rang[d] // 60:02d}:{rang[d] % 60:02d}" if d in rang else "", "slept": round(v, 1)} for d, v in sorted(values.items(), reverse=True)[:14]]
    return {"days": rows, "side": SIDE, "with": sum(d in rang for d in values), "without": sum(d not in rang for d in values),
            "says": got and f"On days an alarm rang ({got[1]} days), you slept {said(got[0])} hours on average. On days without ({got[3]} days), it was {said(got[2])}."}
