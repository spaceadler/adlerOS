"""Podcasts and audiobooks in the register, from Audiobookshelf, or from your
folders without it. An episode's key is its show's id and its own with a |
between, as Podcasts keeps where you are; an audiobook's is its id. When is
the last time you listened. Titles are as their makers wrote them."""
import datetime as dt
import time
import urllib.error

from features.audiobookshelf import ABS_ID_RE, abs_conn, abs_episode, abs_item, abs_json, abs_library, abs_progress_map
from features.inside import listed
from features.podcasts_local import pods_local, pods_local_episode, pods_progress, pods_roots
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, keyed, line, matching, plays, said, within

FRESH = 14 * 86400  # an episode that came out longer ago was fetched by you, and isn't news


def shelf():
    """(your books and shows, the episodes that are known, where you are in each)."""
    if all(abs_conn()):
        got = listed("podcasts", abs_library)
        return got["items"], got["episodes"], got["progress"]
    if not pods_roots():
        raise LookupError("neither Audiobookshelf nor a folder")
    items, files = pods_local()
    return items, [{**pods_local_episode(i["id"], files[i["id"]][0], *f), "show": i["title"], "came": f[1].st_mtime} for i in items if i["kind"] == "podcast" for f in files[i["id"]][1]], pods_progress()


def episode(e, start=""):
    return Thing("episode", keyed(f"{e['id']}|{e['ep']}"), line(e["title"], LONGEST) or "An episode", {"show": e["id"]}, start, about=line(e["show"]))


def audiobook(i, start=""):
    return Thing("audiobook", keyed(i["id"]), line(i["title"], LONGEST), start=start, about=line(i["author"]))


def split(item, shows):
    """(show, episode) of what Your Time wrote down as show/episode, or None
    when the show isn't there. A folder's name can have a / in its path."""
    show = next((s for s in sorted(shows, key=len, reverse=True) if item.startswith(f"{s}/")), None)
    return show and (show, item[len(show) + 1:])


def heard(items, first, last, viewer):
    """{key: (when first, the thing)} of what played in adlerOS."""
    by_id, found = {i["id"]: i for i in items}, {}
    for p, start in plays(("podcast", "book"), first, last, viewer):
        show, ep = split(p["item"], by_id) or ("", "")
        if show:
            for t in good(lambda _: episode({"id": show, "ep": ep, "title": p["title"], "show": by_id[show]["title"]}, start) if ep else audiobook(by_id[show], start), [p]):
                found.setdefault(t.key, t)
    return found


def every(viewer):
    """{key: thing}: all your audiobooks, and the episodes that are known
    without asking for each show: the newest forty of Audiobookshelf's (all of
    a folder's) and what ever played in adlerOS."""
    items, episodes, progress = shelf()
    at = lambda key: said((progress.get(key) or {}).get("at"), viewer)
    found = heard(items, "2000-01-01", dt.datetime.now(viewer).date().isoformat(), viewer)
    found.update((t.key, t) for t in good(lambda e: episode(e, at(f"{e['id']}|{e['ep']}")), episodes))
    found.update((t.key, t) for t in good(lambda i: audiobook(i, at(f"{i['id']}|")), [i for i in items if i["kind"] == "book"]))
    return found


def find(words, viewer):
    return matching(words, every(viewer).values())


def get(kind, key, viewer):
    if not all(abs_conn()):
        got = every(viewer).get(key)
        return got if got and got.kind == kind else None
    item, _, ep = key.partition("|")
    if not ABS_ID_RE.match(item):
        return None
    try:
        got = abs_item(item)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    start = said((abs_progress_map(abs_json("me")).get(f"{item}|{ep}") or {}).get("at"), viewer)
    if kind == "audiobook":
        return audiobook(got, start) if got["kind"] == "book" and not ep else None
    return next((episode(e, start) for e in got.get("episodes") or [] if e["ep"] == ep), None)


def between(first, last, viewer):
    """What you listened to, each once: with the first time in these days for
    what played in adlerOS, else the last time anywhere."""
    found = {t.key: t for t in within(first, last, every(viewer).values())}
    found.update(heard(shelf()[0], first, last, viewer))
    return sorted(found.values(), key=lambda t: t.start)


def lately(since, viewer):
    """New episodes, and what you began and finished. Without Audiobookshelf
    nobody knows when you began one."""
    known, now = every(viewer), time.time()
    shows = {i["id"]: i["title"] for i in shelf()[0]}
    found = []

    def tell(event, at, t, words, which=""):
        if since < at <= now:
            found.append(Happened(f"podcasts-{event}-{t.key}{which}", event, at, t, words))

    def new(e):
        came = e["came"]
        if came - (e["date"] or came) < FRESH:
            t = episode(e)
            tell("new", came, known.get(t.key, t), f"{t.about}: {t.title}")

    def went(p):
        item, ep = p["libraryItemId"], p.get("episodeId")
        t = known.get(f"{item}|{ep}" if ep else item) or (episode({"id": item, "ep": ep, "title": f"An episode of {shows[item]}", "show": shows[item]}) if ep else None)
        begun, ended = ((p.get(k) or 0) / 1000 for k in ("startedAt", "finishedAt"))
        if t and begun and begun != ended:  # the same: only marked as finished
            tell("started", begun, t, f"You started {t.title}", f"-{int(begun)}")
        if t and p.get("isFinished") and ended:
            tell("finished", ended, t, f"You finished {t.title}", f"-{int(ended)}")
    if all(abs_conn()):
        recent = [e for lib in abs_json("libraries").get("libraries") or [] if lib.get("mediaType") == "podcast" for e in abs_json(f"libraries/{lib['id']}/recent-episodes", {"limit": 60, "page": 0}).get("episodes") or []]
        list(good(lambda e: new({**abs_episode(e), "came": (e.get("addedAt") or e["publishedAt"]) / 1000}), recent))
        list(good(went, abs_json("me").get("mediaProgress") or []))
    else:
        list(good(new, shelf()[1]))
        list(good(lambda p: p[1].get("done") and tell("finished", p[1]["at"], known[p[0].removesuffix("|")], f"You finished {known[p[0].removesuffix('|')].title}"), pods_progress().items()))
    return sorted(found, key=lambda h: h.at)


register(App("podcasts", ("episode", "audiobook"), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"new": "A new episode is there", "started": "You began an episode or an audiobook", "finished": "You finished an episode or an audiobook"}))
