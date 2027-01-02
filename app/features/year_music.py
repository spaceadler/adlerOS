"""The music in Your Year: hours, artists, songs, albums, genres, playlists
and stations, and when you listened. From two places: what adlerOS counted
(Your Time), and Navidrome's own log of what was played in any of its apps,
read from its database in the homelab (never written to). A song in both
counts once. The log says when a song was played, not for how long: that's
its length, or the time until the next one began."""
import datetime as dt
import json
import re
import sqlite3
from collections import Counter, defaultdict

from core.settings import install_setting
from features import metrics
from features.files import PLACES
from features.journal_numbers import streak
from features.music import music_dir, music_library
from features.time_spent import listed, played

TOP, MIX, LEAST = 10, 50, 30  # LEAST: seconds that count as having heard it
MADE = re.compile(r"Your \d{4}")  # a playlist this made
LISTED = 3600  # seconds from playlists before they say which are your favorites


def navidrome_db():
    """Navidrome's database file in the homelab, or None."""
    top = PLACES["root"] / "containers"
    return next((f for where in ("navidrome", "*/navidrome") for f in sorted(top.glob(f"{where}/data/navidrome.db"))), None)


def values(text, key):
    """What a song's tags or people say under a key, as Navidrome keeps them."""
    try:
        found = (json.loads(text or "{}") or {}).get(key) or []
        return [str(v.get("value") or v.get("name") or "") if isinstance(v, dict) else str(v) for v in found]
    except (ValueError, AttributeError, TypeError):
        return []


def logged(start, end):
    """(what Navidrome logged between two moments, the artists it logged
    before them, its first moment): [], None and None without a log."""
    file = navidrome_db()
    if not file:
        return [], None, None
    try:
        db = sqlite3.connect(f"{file.resolve().as_uri()}?mode=ro", uri=True, timeout=5)
    except sqlite3.Error:
        return [], None, None
    try:
        user = install_setting("NAVIDROME_USER")
        who = [i for i, name in db.execute("SELECT id, user_name FROM user") if name.casefold() == user.casefold()] if user else []
        if not who:
            return [], None, None  # whose they are isn't known
        first = db.execute("SELECT min(submission_time) FROM scrobbles WHERE user_id = ?", who).fetchone()[0]
        rows = db.execute("""SELECT s.submission_time, m.path, m.title, m.artist, m.participants, m.album, m.album_artist, m.tags, m.genre, m.year, m.duration
            FROM scrobbles s JOIN media_file m ON m.id = s.media_file_id WHERE s.user_id = ? AND s.submission_time >= ? AND s.submission_time < ?
            ORDER BY s.submission_time""", (*who, int(start), int(end))).fetchall()
        old = None
        if first and first < start:
            old = {a for t, p in db.execute("""SELECT DISTINCT m.artist, m.participants FROM scrobbles s JOIN media_file m ON m.id = s.media_file_id
                WHERE s.user_id = ? AND s.submission_time < ?""", (*who, int(start))) for a in values(p, "artist") or [t]}
    except sqlite3.Error:  # another Navidrome than this knows
        return [], None, None
    finally:
        db.close()
    out = []
    for i, (at, path, title, artist, people, album, by, tags, genre, year, length) in enumerate(rows):
        after = rows[i + 1][0] - at if i + 1 < len(rows) else length
        out.append({"at": at, "seconds": int(min(length or 0, after)), "times": 1, "item": path, "title": title, "artists": [a for a in values(people, "artist") if a] or [artist],
                    "album": album or "", "albumBy": by or artist, "genres": values(tags, "genre") or ([genre] if genre else []), "year": year or 0, "length": length or 0})
    return [p for p in out if p["seconds"] >= min(LEAST, p["length"])], old, first


def listens(first, last, viewer):
    """Every song you played, the oldest first, from both."""
    metrics.need("music")
    start, end = (dt.datetime.combine(dt.date.fromisoformat(d) + dt.timedelta(days=n), dt.time(), viewer).timestamp() for d, n in ((first, 0), (last, 1)))
    log, old, since = logged(start, end)
    lib = music_library()
    songs, out, twice = {s["id"]: s for s in lib["songs"] or []}, [], set()
    by_title = defaultdict(list)
    for i, p in enumerate(log):
        by_title[p["title"].casefold()].append(i)
    for p in played(first, last):
        if p["kind"] != "song":
            continue
        same = [i for i in by_title[p["title"].casefold()] if i not in twice and p["at"] - 90 <= log[i]["at"] <= p["at"] + p["seconds"] + 600]
        twice.update(same)
        s = songs.get(p["item"]) or {}
        known = log[same[0]] if same else {"artists": s.get("artists") or ([p["by"]] if p["by"] else []), "album": s.get("album") or p["of"], "albumBy": (s.get("artists") or [p["by"]])[0],
                                           "genres": [s["genre"]] if s.get("genre") else [], "year": s.get("year") or 0}
        out.append({**known, "at": p["at"], "seconds": p["seconds"], "times": max(1, len(same)), "item": p["item"], "title": p["title"]})
    out += [p for i, p in enumerate(log) if i not in twice]
    return sorted(out, key=lambda p: p["at"]), old, since, lib


def year_of(value):
    found = re.match(r"(19|20)\d\d", str(value or ""))
    return int(found[0]) if found else 0


def most(counts, n=TOP):
    return sorted(((k, v) for k, v in counts.items() if v), key=lambda x: (-x[1], str(x[0])))[:n]


def music(first, last, viewer):
    got, old, since, lib = listens(first, last, viewer)
    if not got:
        return None
    era = defaultdict(lambda: {"songs": Counter(), "genres": Counter(), "of": {}})
    songs, artists, albums, genres, decades, face = {}, defaultdict(int), {}, defaultdict(int), defaultdict(int), {}
    named, days, by_month, hours, in_a_day = {}, defaultdict(int), defaultdict(lambda: defaultdict(int)), [0] * 24, Counter()
    tagged = seconds = 0
    for p in got:
        s, when = p["seconds"], dt.datetime.fromtimestamp(p["at"], viewer)
        seconds += s
        day = when.date().isoformat()
        days[day] += s
        hours[when.hour] += s
        song = songs.setdefault((p["title"].casefold(), (p["artists"] or [""])[0].casefold()), {"item": p["item"], "title": p["title"], "by": ", ".join(p["artists"]), "times": 0, "seconds": 0})
        song["times"] += p["times"]
        song["seconds"] += s
        era[when.month]["songs"][(p["title"], ", ".join(p["artists"]))] += p["times"]
        era[when.month]["of"].setdefault((p["title"], ", ".join(p["artists"])), p["item"])
        in_a_day[(day, p["title"], ", ".join(p["artists"]))] += p["times"]
        for a in dict.fromkeys(p["artists"]):
            artists[a] += s
            by_month[when.month][a] += s
            face.setdefault(a, p["item"])
        if p["album"]:
            album = albums.setdefault((p["album"].casefold(), p["albumBy"].casefold()), {"title": p["album"], "by": p["albumBy"], "item": p["item"], "seconds": 0, "songs": set()})
            album["seconds"] += s
            album["songs"].add(p["title"].casefold())
        kinds = {g.strip().casefold(): g.strip() for whole in p["genres"] for g in re.split(r"[;/]", whole) if g.strip()}
        tagged += s if kinds else 0
        for k, g in kinds.items():
            genres[named.setdefault(k, g[:1].upper() + g[1:])] += s
            era[when.month]["genres"][named[k]] += s
        if year_of(p["year"]):
            decades[year_of(p["year"]) // 10 * 10] += s
    best = sorted(songs.values(), key=lambda s: (-s["times"], -s["seconds"], s["title"]))
    # An album is one you heard some of: a single isn't your album of the year.
    full = [a for a in albums.values() if len(a["songs"]) >= 3]
    (day, title, by), again = max(in_a_day.items(), key=lambda x: (x[1], x[0]))
    new = [a for a in artists if a not in old] if old is not None else None
    lists, how = playlists(got, lib, first, last)
    here = {s["id"] for s in lib["songs"] or []}
    return {"dir": music_dir()[0], "seconds": seconds, "plays": sum(p["times"] for p in got), "songs": best[:TOP], "different": len(songs), "mix": [s["item"] for s in best[:MIX] if s["item"] in here or not here],
            "artists": [[a, s, face[a]] for a, s in most(artists)], "artistsAll": len(artists),
            "albums": [{**a, "songs": len(a["songs"])} for a in sorted(full, key=lambda a: (-a["seconds"], a["title"]))[:TOP]],
            "genres": [list(g) for g in most(genres)], "genresAll": len(genres), "tagged": round(tagged / seconds, 2) if seconds else 0,
            "decades": [list(d) for d in most(decades, 4)], "playlists": lists, "playlistsBy": how,
            "days": len(days), "streak": streak(days), "busiest": list(most(days, 1)[0]) if seconds else None, "hours": hours,
            "again": {"day": day, "title": title, "by": by, "times": again} if again > 2 else None, "new": {"artists": len(new), "top": sorted(new, key=lambda a: -artists[a])[:3]} if new is not None else None,
            "firstSong": {"title": got[0]["title"], "by": ", ".join(got[0]["artists"]), "day": dt.datetime.fromtimestamp(got[0]["at"], viewer).date().isoformat()},
            "eras": {m: one_month(e, by_month[m], sum(s for d, s in days.items() if int(d[5:7]) == m), face) for m, e in era.items()},
            "since": max(first, dt.datetime.fromtimestamp(min(got[0]["at"], since or got[0]["at"]), viewer).date().isoformat())}


def one_month(era, artists, seconds, face):
    """What a month sounded like: its song, artist and genre."""
    (title, by), times = min(era["songs"].items(), key=lambda x: (-x[1], x[0]))
    artist = most(artists, 1)
    return {"seconds": seconds, "title": title, "by": by, "times": times, "item": era["of"][(title, by)], "artist": artist[0][0] if artist else "", "artistSeconds": artist[0][1] if artist else 0, "genre": (most(era["genres"], 1) or [[""]])[0][0],
            "songs": [era["of"][k] for k, _ in era["songs"].most_common(25)]}


def playlists(got, lib, first, last):
    """([[name, how much]], what by): the time you played from each, which is
    counted from now on; with little of that yet, how often you played
    the songs that are on them."""
    timed = {n: s for n, s in listed(first, last).items() if not MADE.fullmatch(n)}
    if sum(timed.values()) >= LISTED:
        return [list(x) for x in most(timed, 5)], "time"
    times = Counter()
    for p in got:
        times[p["item"]] += p["times"]
    on = {p["name"]: sum(times[i] for i in set(p["items"])) for p in lib["playlists"] if not MADE.fullmatch(p["name"])}
    return [list(x) for x in most(on, 5)], "songs"
