"""What you worked out in Calculator: each calculation with its day, what
kind of calculator it was and the result, for looking back on a day and for
Your Year. The page tells it (static/calculator/kept.js); it's kept in
data/calculator.db, on this machine alone, until you clear it. What a browser
had from before has no day, and none is made up for it."""
import datetime as dt
import math
import re
from collections import Counter, defaultdict

from core.config import DATA
from core.kept import Kept
from features import metrics

VIEWS = ("basic", "sci", "graph")
KIND = re.compile(r"[a-z]{1,12}")
ID = re.compile(r"[a-z0-9]{8,40}")
TEXT, AT_ONCE = 300, 200
OLD_DAYS = 60  # one told later than this has a clock that's wrong
SHOWN, LISTED, TOP = 12, 600, 5
NIGHT = 5  # until this hour it's still the night
_kept = Kept(DATA / "calculator.db", """
    CREATE TABLE IF NOT EXISTS made (n INTEGER PRIMARY KEY, id TEXT UNIQUE, at INTEGER, day TEXT, hour INTEGER, view TEXT, kind TEXT, text TEXT, said TEXT, value REAL, kept TEXT);
    CREATE INDEX IF NOT EXISTS made_day ON made (day);""")


def when(item):
    """(at, day, hour), or three Nones for one from before days were kept.
    ValueError when they don't fit each other, or now."""
    at, day, hour = (item.get(k) for k in ("at", "day", "hour"))
    if at is None and day is None:
        return None, None, None
    if type(at) is not int or type(hour) is not int or not 0 <= hour < 24:
        raise ValueError("when it was")
    told, now = dt.date.fromisoformat(str(day)), dt.datetime.now(dt.timezone.utc)
    there = dt.datetime.fromtimestamp(at, dt.timezone.utc)
    if abs((there.date() - told).days) > 1 or not dt.timedelta(days=-1) <= now - there <= dt.timedelta(days=OLD_DAYS):
        raise ValueError("a time about now")
    return at, told.isoformat(), hour


def row(item):
    if not isinstance(item, dict) or not ID.fullmatch(str(item.get("id"))) or item.get("view") not in VIEWS or not KIND.fullmatch(str(item.get("kind"))):
        raise ValueError("a calculation")
    text, said = (str(item.get(k) or "").strip()[:TEXT] for k in ("text", "said"))
    if not text:
        raise ValueError("a calculation")
    value = item.get("value")
    value = float(value) if type(value) in (int, float) and math.isfinite(value) else None
    return (item["id"], *when(item), item["view"], item["kind"], text, said, value, dt.date.today().isoformat())


def keep(items):
    """Keeps what a page made. One it told already is kept once, and one that
    makes no sense is left out, so it isn't sent for ever.
    With Calculator off in Metrics nothing is kept, and it isn't sent again either."""
    if not isinstance(items, list) or len(items) > AT_ONCE:
        raise ValueError(f"up to {AT_ONCE} calculations")
    if not metrics.on("calculator"):
        return {"ok": True}
    good = []
    for item in items:
        try:
            good.append(row(item))
        except (ValueError, TypeError, OverflowError, OSError):
            continue
    with _kept as db:
        db.executemany("INSERT OR IGNORE INTO made (id, at, day, hour, view, kind, text, said, value, kept) VALUES (?,?,?,?,?,?,?,?,?,?)", good)
    return {"ok": True}


def forget(view=None):
    """One calculator's, or all of it."""
    if view is not None and view not in VIEWS:
        raise ValueError("a calculator")
    with _kept as db:
        db.execute("DELETE FROM made WHERE view = coalesce(?, view)", (view,))
        db.commit()
        db.execute("VACUUM")
    return {"ok": True}


def made(first, last):
    with _kept as db:
        rows = db.execute("SELECT at, day, hour, view, kind, text, said, value FROM made WHERE day BETWEEN ? AND ? ORDER BY at, n", (first, last)).fetchall()
    return [dict(zip(("at", "day", "hour", "view", "kind", "text", "said", "value"), r)) for r in rows]


def undated(year):
    """What was in a browser before days were kept, for the year it came in."""
    with _kept as db:
        return [list(r) for r in db.execute("SELECT text, said FROM made WHERE day IS NULL AND kept LIKE ? ORDER BY n LIMIT ?", (f"{year}-%", LISTED))]


def most(rows, n=TOP):
    """[[text, result, times]], what was made most first. Ans + 1 comes to
    something else each time, so its result is the last one."""
    times, said = Counter(r["text"] for r in rows), {r["text"]: r["said"] for r in rows}
    return [[text, said[text], count] for text, count in times.most_common(n)]


def days(first, last, viewer):
    """For looking back: each calculation once, the newest first."""
    rows, found = made(first, last), {}
    for r in rows:
        one = found.pop((r["view"], r["text"]), {"times": 0})  # to its new place, at the end
        found[(r["view"], r["text"])] = {**{k: r[k] for k in ("at", "day", "view", "kind", "text", "said")}, "times": one["times"] + 1}
    return {"items": list(found.values())[::-1][:SHOWN], "total": len(rows)}


def year(first, last, viewer):
    rows, before = made(first, last), undated(first[:4])
    if not rows:
        return {"total": 0, "older": before} if before else None
    by_kind, by_month, on = defaultdict(list), defaultdict(list), Counter(r["day"] for r in rows)
    for r in rows:
        by_kind[(r["view"], r["kind"])].append(r)
        by_month[int(r["day"][5:7])].append(r)
    numbers = [r for r in rows if r["value"] is not None]
    pick = ("at", "day", "view", "kind", "text", "said", "value")
    big = max(numbers, key=lambda r: abs(r["value"]), default=None)
    late = max((r for r in rows if r["hour"] < NIGHT), key=lambda r: (r["hour"], r["at"] % 3600), default=None)
    easy = Counter(r["text"] for r in rows if (m := re.fullmatch(r"(\d{1,2})[+−×*-](\d{1,2})", r["text"].replace(" ", ""))) and max(int(m[1]), int(m[2])) <= 12)
    everything = most(rows, LISTED + 1)
    return {"total": len(rows), "different": len({r["text"] for r in rows}), "days": len(on), "top": [m for m in everything[:TOP] if m[2] > 1],
            "kinds": [{"view": v, "kind": k, "total": len(x), "top": most(x, 3)} for (v, k), x in sorted(by_kind.items(), key=lambda x: -len(x[1]))],
            "biggest": {k: big[k] for k in pick} if big else None, "late": {k: late[k] for k in pick} if late else None,
            "easy": [[t, next(r["said"] for r in rows if r["text"] == t), n] for t, n in easy.most_common(1)], "nothing": sum(r["value"] == 0 for r in numbers),
            "longest": max((r["text"] for r in rows if r["view"] != "graph"), key=len, default=""), "busiest": list(on.most_common(1)[0]),
            "months": [len(by_month[m]) for m in range(1, 13)], "all": sorted_as_made(rows, everything[:LISTED]), "more": max(0, len({r["text"] for r in rows}) - LISTED), "older": before,
            "eras": {m: {"total": len(x), "top": most(x, 1)[0]} for m, x in by_month.items() if x}}


def sorted_as_made(rows, top):
    first = {}
    for i, r in enumerate(rows):
        first.setdefault(r["text"], i)
    return sorted(top, key=lambda t: first[t[0]])
