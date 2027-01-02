"""Suggestions about what you began: a book, an audiobook or an episode, and a
film or a series, each left some weeks ago, with where you stopped. And a
recipe you plan often and haven't had for long, for an evening that's free.

Where you are in something isn't among the register's facts, so that number is
asked of the same lists the register's own files read."""
import datetime as dt
import statistics
from collections import defaultdict

from features import recipes
from features.audiobookshelf import abs_conn
from features.suggest_facts import DAY, ago, ahead, said_day
from features.suggest_kinds import MOST, Away, NotThere, Suggestion, kind
from features.videos import JF_FIELDS, jf_conn, jf_item, jf_json, jf_user
from features.year_apps import READ
from register import AWAY
from register import books as its_books
from register import podcasts as its_podcasts
from register import videos as its_videos
from register.shared import good, line

LEFT, LOST = 21, 400   # days since: fewer is just a pause, more is given up
OFTEN, RESTED, EVENING = 3, 30, (17, 22)


def asked(app, ask, *args):
    try:
        return ask(*args)
    except LookupError as e:
        raise NotThere(f"{app}: not set up") from e
    except AWAY as e:
        raise Away(f"{app}: didn't answer") from e


def days_since(f, thing):
    return (f.today - f.day(thing.start)).days if thing.start else -1


def length(seconds):
    minutes = round(seconds / 60)
    return f"{minutes // 60} h {minutes % 60} min" if minutes >= 60 else f"{minutes} min"


def left(f, found):
    """The ones left long enough ago, the last one first: of (thing, how far, where you stopped)."""
    some = [(t, far, where) for t, far, where in found if LEFT <= days_since(f, t) <= LOST]
    return [Suggestion(t.key, t.title, f"{where} That was {ago(days_since(f, t))}.", "Go on with it", about=(t,), strong=far, since=t.start[:10]) for t, far, where in sorted(some, key=lambda x: x[0].start, reverse=True)[:MOST]]


@kind("book-left", name="A book you left", about="Begun, and not opened for three weeks or more", reads=("books",), app="books", thing="book", useful=1, every=6)
def book_left(f):
    return left(f, [(t, pct, f"You stopped at {round(pct * 100)}%.") for _, pct, t in asked("books", its_books.every, f.viewer) if 0.03 <= (pct or 0) < READ])


@kind("listen-left", name="A podcast or audiobook you left", about="Begun, and not gone on with for three weeks or more", reads=("podcasts",), app="podcasts", useful=1, every=6)
def listen_left(f):
    (items, _, progress), things, found = asked("podcasts", its_podcasts.shelf), asked("podcasts", its_podcasts.every, f.viewer), []
    lengths = {i["id"]: i.get("duration") or 0 for i in items}
    for key, p in progress.items():
        t, at = things.get(key) or things.get(key.removesuffix("|")), p.get("t") or 0
        whole = p.get("d") or (lengths.get(key.removesuffix("|")) or 0)
        if not t or p.get("done") or p.get("hide") or at < 60 or whole and at > 0.95 * whole:
            continue
        found.append((t, at / whole if whole else 0, f"You stopped at {length(at)}{f' of {length(whole)}' if whole else ''}."))
    return left(f, found)


@kind("watch-left", name="A film or series you left", about="Begun, and not gone on with for three weeks or more", reads=("videos",), app="videos", useful=1, every=6)
def watch_left(f):
    found = []
    if all(jf_conn()):
        since = (f.now - LOST * DAY).timestamp()
        last = {}
        for at, i, _ in asked("videos", its_videos.watched, since):
            if i["type"] == "episode":
                last.setdefault(i["seriesId"], (at, i))
        for path in ("/UserItems/Resume", "/Shows/NextUp"):
            for raw in asked("videos", jf_json, path, {"userId": asked("videos", jf_user), "Limit": 50, "Fields": JF_FIELDS, "MediaTypes": "Video"}).get("Items") or []:
                i = next(good(jf_item, [raw]), None)
                at = (last.get(i.get("seriesId"), (0,))[0] if path == "/Shows/NextUp" else its_videos.watched_at(raw)) if i else 0
                if at:
                    found.append((i, at))
    else:
        for i, at, done, name in asked("videos", its_videos.local).values():
            if name and at and not done:
                found.append(({**i, "pos": 0, "episode_of": name}, at))
    out, seen = [], set()
    for i, at in sorted(found, key=lambda x: -x[1]):
        t = next(good(lambda x: its_videos.thing(x, its_videos.said(at, f.viewer)), [i]), None)
        if not t or t.key in seen:
            continue
        seen.add(t.key)
        name = i.get("episode_of") or i["name"]
        where = f"Next is {line(name, 80)}." if i["type"] == "episode" and not i["pos"] else f"You stopped at {length(i['pos'])}{f' of {line(name, 80)}' if i['type'] == 'episode' else ''}." if i["pos"] else f"You stopped in {line(name, 80)}."
        out.append((t, (i["pos"] / i["runtime"]) if i.get("runtime") and i["pos"] else 0.5, where))
    return left(f, out)


def free_evening(f):
    """The next evening this week with nothing on and no dinner planned."""
    a, z = EVENING
    events = [m for m in (f.moments(t) for t in f.between("calendar", f.today, f.today + 7 * DAY)) if m]
    eaten = {p["day"] for p in asked("recipes", recipes.plan, f.today.isoformat(), (f.today + 7 * DAY).isoformat())["plan"] if p["meal"] == "dinner"}
    for n in range(7):
        day = f.today + n * DAY
        start, end = (dt.datetime.combine(day, dt.time(h), f.viewer) for h in (a, z))
        if start > f.now and day.isoformat() not in eaten and not any(x < end and y > start for x, y in events):
            return day
    return None


@kind("recipe-again", name="A recipe you haven't had for long", about="One you plan often, when it's been longer than usual, for an evening with nothing on", reads=("recipes", "calendar"), app="recipes", thing="recipe", every=6)
def recipe_again(f):
    on, of = defaultdict(set), {}
    for p in asked("recipes", recipes.plan, (f.today - LOST * DAY).isoformat(), f.today.isoformat())["plan"]:
        if p["recipe"]:
            of[p["recipe"]["slug"]] = p["recipe"]
            on[p["recipe"]["slug"]].add(dt.date.fromisoformat(p["day"]))
    made = {r["slug"]: dt.date.fromisoformat(day) for day, r in asked("recipes", recipes.cooked, (f.today - LOST * DAY).isoformat(), f.today.isoformat(), f.viewer)} if on else {}
    found = []
    for slug, days in on.items():
        days = sorted(days | ({made[slug]} if slug in made else set()))
        usual, quiet = statistics.median([(b - a).days for a, b in zip(days, days[1:])] or [0]), (f.today - days[-1]).days
        if len(days) >= OFTEN and quiet >= max(RESTED, 1.5 * usual):
            found.append((len(days), slug, quiet, days[-1]))
    day = free_evening(f) if found else None
    out = []
    for n, slug, quiet, last in sorted(found, key=lambda x: (-x[0], x[1]))[:MOST] if day else ():
        t = next(good(its_recipe, [of[slug]]), None)
        if t:
            out.append(Suggestion(slug, t.title, f"You had it on {n} days in the last year or so, the last time {ago(quiet)}. The evening {'of ' + said_day(day, f.today) if (day - f.today).days > 1 else ahead((day - f.today).days)} is free.",
                                  "Plan it", "meal", {"day": day.isoformat(), "slug": slug, "id": str(of[slug]["id"] or ""), "name": t.title}, (t,), strong=min(1, n / 12), since=last.isoformat()))
    return out


def its_recipe(r):
    from register.recipes import thing
    return thing(r)
