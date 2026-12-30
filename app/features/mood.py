"""Mood: how you are, and whatever else you keep track of (sleep, water, a
headache), as Nomie has it. Nomie's data is a handful of documents in a
CouchDB, and this reads the same ones and adds to them, so what you enter here
is in Nomie and the other way round. Without Nomie, the same documents are kept
here (data/mood.json), with a few things to track to begin with.

An entry's text holds its values, like "#mood(4) #water(300) slept well"; it's
filed under its day's year, month and first digit ("2026-12-3"). Nomie puts a
timestamp beside a file it changed ("2026-12-3_last"), and so does this."""
import base64
import datetime as dt
import json
import re
import secrets
import statistics
import threading
import time as clock
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

from core.config import DATA
from core.settings import install_setting, tailnet_address
from core.util import write_private
from features.apps import service_app

LOGIN_FILE, OWN_FILE = DATA / "nomie.json", DATA / "mood.json"
BOOKS, FRESH, TRIES = "data/books/", 20, 4
TOKEN = re.compile(r"(?:^|(?<=\s))([#@+])([\w-]+)(?:\(([^()]*)\))?")
TAG = re.compile(r"[a-z0-9_-]{1,40}")
TYPES = ("range", "value", "tick", "timer")
_lock = threading.Lock()
_kept = {"at": 0.0, "of": None, "docs": {}}


def tracker(tag, label, emoji, color, kind, **more):
    return {"id": tag, "tag": tag, "label": label, "emoji": emoji, "color": color, "type": kind, "math": "mean" if kind == "range" else "sum", "uom": "num", "hidden": False, **more}


FIRST = {t["tag"]: t for t in (
    tracker("mood", "Mood", "🙂", "#8e7cf5", "range", min="0", max="5", step="1", minLabel="Bad", maxLabel="Great"),
    tracker("energy", "Energy", "⚡", "#e0a63a", "range", min="0", max="5", step="1", minLabel="None", maxLabel="A lot"),
    tracker("stress", "Stress", "🌀", "#e0705f", "range", min="0", max="5", step="1", minLabel="None", maxLabel="A lot"),
    tracker("hours_slept", "Hours slept", "🌙", "#5f8fe0", "value", uom="hour", math="mean"),
    tracker("water", "Water", "💧", "#3aa7c4", "value", uom="milliliter", default=250),
    tracker("exercise", "Exercise", "🏃", "#4fae7b", "timer", uom="timer"),
)}


# ------------------------------------------------------------ where it's kept

def nomie():
    """(CouchDB's address, user, password), None for what isn't known."""
    try:
        kept = json.loads(LOGIN_FILE.read_text())
    except (OSError, ValueError):
        kept = {}
    app, host = service_app("nomie"), tailnet_address()
    url = kept.get("url") or install_setting("NOMIE_COUCHDB_URL").rstrip("/") or (f"http://{host}:5984" if app and host else None)
    return url, kept.get("user"), kept.get("password"), kept.get("database") or "nomie"


def couch(path, body=None, method=None, login=None):
    url, user, password, database = login or nomie()
    if not url or not user:
        raise LookupError("Nomie isn't connected")
    request = urllib.request.Request(f"{url}/{urllib.parse.quote(database, safe='')}/{path}", method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json", "Authorization": "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()})
    with urllib.request.urlopen(request, timeout=15) as r:
        return json.loads(r.read())


def connected():
    return bool(nomie()[1])


def own():
    try:
        kept = json.loads(OWN_FILE.read_text())
    except (OSError, ValueError):
        kept = {}
    return kept if isinstance(kept, dict) and kept else {"trackers.json": FIRST}


def documents():
    """{id: data}, every book and the trackers, asked again after a moment."""
    if not connected():
        return own()
    with _lock:
        if _kept["of"] == nomie() and clock.monotonic() - _kept["at"] < FRESH:
            return _kept["docs"]
        of = nomie()
        rows = couch("_all_docs?" + urllib.parse.urlencode({"include_docs": "true", "startkey": json.dumps(BOOKS), "endkey": json.dumps(BOOKS + "\ufff0")}))["rows"]
        docs = {r["id"]: (r.get("doc") or {}).get("data") for r in rows}
        try:
            docs["trackers.json"] = couch("trackers.json").get("data")
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
        _kept.update(at=clock.monotonic(), of=of, docs=docs)
        return docs


def rewrite(doc, how):
    """Changes one document by how(its data) and keeps it. Someone else's
    change in between (Nomie, on your phone) is read again, never written over."""
    if not connected():
        with _lock:
            docs = own()
            docs[doc] = how(docs.get(doc))
            write_private(OWN_FILE, json.dumps(docs, ensure_ascii=False))
        return
    path = urllib.parse.quote(doc, safe="")
    for turn in range(TRIES):
        try:
            was = couch(path)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
            was = {"_id": doc}
        try:
            couch(path, {**was, "data": how(was.get("data"))}, "PUT")
            break
        except urllib.error.HTTPError as e:
            if e.code != 409 or turn == TRIES - 1:
                raise
    with _lock:
        _kept["at"] = -1e9


def mood_status():
    url, user, *_ = nomie()
    out = {"url": url, "configured": True, "local": True, "ok": True}
    if not url or not user:
        return {**out, "found": bool(url)}
    try:
        couch("")
        return {**out, "local": False}
    except urllib.error.HTTPError as e:
        return {**out, "ok": False, "local": False, "error": "refused" if e.code in (401, 403) else "unreachable"}
    except (OSError, ValueError):
        return {**out, "ok": False, "local": False, "error": "unreachable"}


def mood_connect(user, password, url="", database=""):
    """Keeps a login that works; no user disconnects."""
    if not user:
        LOGIN_FILE.unlink(missing_ok=True)
        return mood_status()
    url, database = url.strip().rstrip("/") or nomie()[0], database.strip() or "nomie"
    if not url or not re.match(r"https?://", url):
        raise ValueError("Give the address of Nomie's CouchDB, like http://100.64.0.1:5984.")
    if not re.fullmatch(r"[a-z][a-z0-9_$()+/-]{0,200}", database):
        raise ValueError("That isn't a database's name.")
    couch("", login=(url, user, password, database))
    write_private(LOGIN_FILE, json.dumps({"url": url, "user": user, "password": password, "database": database}))
    return mood_status()


# --------------------------------------------------------- entries and trackers

def number(said):
    """A value as Nomie writes it: 4, 6.5, or 1:20:00 for a timer."""
    said = (said or "").strip()
    if re.fullmatch(r"\d+(:\d{1,2}){1,2}", said):
        out = 0
        for part in said.split(":"):
            out = out * 60 + int(part)
        return out * (60 if said.count(":") == 1 else 1)
    try:
        return float(said) if "." in said else int(said)
    except ValueError:
        return 1  # counted once


def read(log):
    note = str(log.get("note") or "")
    found = [(kind, name.lower(), value) for kind, name, value in TOKEN.findall(note)]
    return {"id": log.get("_id"), "at": log.get("end") or log.get("start"), "text": re.sub(r"\s+", " ", TOKEN.sub(" ", note)).strip(), "values": [[n, number(v)] for k, n, v in found if k == "#"],
            "people": [n for k, n, _ in found if k == "@"], "context": [n for k, n, _ in found if k == "+"], "score": log.get("score") or 0}


def books(docs):
    return [(k, v) for k, v in docs.items() if k.startswith(BOOKS) and not k.endswith("_last") and isinstance(v, list)]


def entries(first="", last="9999-99-99", viewer=dt.timezone.utc):
    """Every entry between two days, the oldest first, each with its day."""
    found = []
    for name, book in books(documents()):
        if not first[:7] <= name[len(BOOKS):][:7] <= last[:7]:
            continue
        for log in book:
            if not isinstance(log, dict):
                continue
            one = read(log)
            try:
                day = dt.datetime.fromisoformat(str(one["at"]).replace("Z", "+00:00")).astimezone(viewer).date().isoformat()
            except ValueError:
                continue
            if first <= day <= last:
                found.append({**one, "day": day})
    return sorted(found, key=lambda e: e["at"])


def trackers():
    """What's tracked, in your order. One of Nomie's notes is a check-in: the
    trackers its text names, asked together."""
    kept = documents().get("trackers.json")
    kept = kept if isinstance(kept, dict) else FIRST
    out = []
    for tag, t in kept.items():
        if not isinstance(t, dict):
            continue
        num = lambda k: number(str(t[k])) if t.get(k) not in (None, "") else None
        out.append({"tag": tag, "label": t.get("label") or tag, "emoji": t.get("emoji") or "", "color": t.get("color") if re.fullmatch(r"#[0-9a-fA-F]{6}", t.get("color") or "") else "", "type": t.get("type") or "tick", "uom": t.get("uom") or "num", "math": t.get("math") or "sum",
                    "min": num("min"), "max": num("max"), "step": num("step"), "default": num("default"), "minLabel": t.get("minLabel") or "", "maxLabel": t.get("maxLabel") or "", "hidden": bool(t.get("hidden")),
                    **({"asks": [n.lower() for k, n, _ in TOKEN.findall(t.get("note") or "") if k == "#"]} if t.get("type") == "note" else {})})
    return out


def scored(values, when):
    """Nomie's own score of an entry: what each tracker says its value is worth."""
    kept, total = documents().get("trackers.json") or {}, 0
    holds = {"gt": lambda a, b: a > b, "gte": lambda a, b: a >= b, "lt": lambda a, b: a < b, "lte": lambda a, b: a <= b, "eq": lambda a, b: a == b}
    for tag, value in values:
        t = kept.get(tag) or {}
        try:
            if t.get("score_calc"):
                of = {"value": value, "hour": when.hour, "month": when.day}
                total += next((float(c["sc"]) for c in t["score_calc"] if holds[c["is"]](of[c["if"]], float(c["v"]))), 0)
            elif t.get("score") and t["score"] != "custom":
                total += float(t["score"])
        except (KeyError, TypeError, ValueError):
            continue
    return int(total) if total == int(total) else total


def add(values, text="", at=None, viewer=dt.timezone.utc):
    """One entry: {tag: number, or null for a tick}, with some words. at: when, now if left out."""
    if not isinstance(values, dict) or len(values) > 60 or not all(TAG.fullmatch(str(k)) for k in values):
        raise ValueError("values: a number for each tracker")
    if not isinstance(text, str) or len(text) > 5000:
        raise ValueError("text: up to 5000")
    said = []
    for tag, v in values.items():
        if v is None:
            said.append(f"#{tag}")
        elif isinstance(v, (int, float)) and not isinstance(v, bool) and abs(v) < 1e9:
            said.append(f"#{tag}({round(v, 3):g})" if abs(v) < 1e5 else f"#{tag}({int(v)})")
        else:
            raise ValueError(f"{tag}: a number")
    note = " ".join([*said, text.strip()]).strip()
    if not note:
        raise ValueError("nothing in it")
    when = dt.datetime.fromisoformat(at.replace("Z", "+00:00")) if at else dt.datetime.now(dt.timezone.utc)
    when = (when if when.tzinfo else when.replace(tzinfo=viewer)).astimezone(viewer)
    stamp = lambda d: d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.") + f"{d.microsecond // 1000:03d}Z"
    log = {"_id": secrets.token_hex(5), "note": note, "start": stamp(when - dt.timedelta(seconds=1)), "end": stamp(when), "score": scored([(k, 1 if v is None else v) for k, v in values.items()], when), "lat": None, "lng": None,
           "location": "", "offset": -int(when.utcoffset().total_seconds() // 60), "modified": False, "source": "adleros", "pinned": False}
    book = BOOKS + when.date().isoformat()[:9]
    rewrite(book, lambda was: [*(was if isinstance(was, list) else []), log])
    touched(book)
    return read(log)


def remove(entry_id):
    book = next((name for name, logs in books(documents()) if any(isinstance(x, dict) and x.get("_id") == entry_id for x in logs)), None)
    if not book:
        raise KeyError("there's no such entry")
    rewrite(book, lambda was: [x for x in was or [] if x.get("_id") != entry_id])
    touched(book)


def touched(book):
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
    rewrite(f"{book}_last", lambda _: now)


def tracker_change(given):
    """do: add (label, emoji, type, min, max, uom), hide or show (tag)."""
    do, tag = given.get("do"), str(given.get("tag") or "")
    if do in ("hide", "show"):
        def how(kept):
            kept = kept if isinstance(kept, dict) else dict(FIRST)
            if tag not in kept:
                raise KeyError("there's no such tracker")
            return {**kept, tag: {**kept[tag], "hidden": do == "hide"}}
        rewrite("trackers.json", how)
    elif do == "add":
        label, kind = str(given.get("label") or "").strip()[:60], given.get("type")
        tag = re.sub(r"[^a-z0-9]+", "_", label.lower()).strip("_")[:40]
        if not tag or kind not in TYPES:
            raise ValueError("a name with letters in it, and what kind it is")
        more = {}
        if kind == "range":
            low, high = number(str(given.get("min", 0))), number(str(given.get("max", 5)))
            if not low < high or high - low > 1000:
                raise ValueError("from a smaller number to a bigger one")
            more = {"min": str(low), "max": str(high), "step": "1"}
        new = tracker(tag, label, str(given.get("emoji") or "")[:8], "#7c8cf5", kind, uom="timer" if kind == "timer" else str(given.get("uom") or "num")[:30], **more)

        def how(kept):
            kept = kept if isinstance(kept, dict) else dict(FIRST)
            if tag in kept:
                raise ValueError("there's one of that name already")
            return {**kept, tag: new}
        rewrite("trackers.json", how)
    else:
        raise ValueError("do: add, hide or show")
    return trackers()


# ----------------------------------------------------- for a day, a trip, a year

def summed(found, known):
    """[[tag, a day's usual or the sum, how many days]], the most used first."""
    of = defaultdict(lambda: defaultdict(list))
    for e in found:
        for tag, v in e["values"]:
            of[tag][e["day"]].append(v)
    out = []
    for tag, by in of.items():
        mean = known.get(tag, {}).get("math") == "mean"
        days = [statistics.fmean(v) if mean else sum(v) for v in by.values()]
        out.append([tag, round(statistics.fmean(days) if mean else sum(days), 2), len(days)])
    return sorted(out, key=lambda x: (-x[2], x[0]))


def days(first, last, viewer):
    known = {t["tag"]: t for t in trackers()}
    found = entries(first, last, viewer)
    return {"items": [{"id": e["id"], "at": e["at"], "text": e["text"][:200]} for e in found if e["text"]][:12], "total": len(found),
            "values": [[known.get(t, {}).get("label") or t, known.get(t, {}).get("emoji") or "", n, known.get(t, {}).get("uom") or "num", known.get(t, {}).get("math") or "sum", known.get(t, {}).get("max")] for t, n, _ in summed(found, known)][:8]}


def year(first, last, viewer):
    known = {t["tag"]: t for t in trackers()}
    found = entries(first, last, viewer)
    if not found:
        return None
    by, on = defaultdict(list), Counter(e["day"] for e in found)
    for e in found:
        by[int(e["day"][5:7])].append(e)
    main = "mood" if "mood" in known else next((t["tag"] for t in known.values() if t["type"] == "range"), None)
    usual = lambda some: next((n for t, n, _ in summed(some, known) if t == main), None)
    feels = {m: usual(x) for m, x in by.items()}
    best = [m for m in feels if feels[m] is not None]
    return {"total": len(found), "days": len(on), "main": known[main]["label"] if main else "", "of": known[main]["max"] if main else None, "usual": usual(found), "best": max(best, key=lambda m: feels[m]) if len(best) > 1 else 0,
            "values": [[known.get(t, {}).get("label") or t, n, known.get(t, {}).get("uom") or "num", d] for t, n, d in summed(found, known)][:6],
            "eras": {m: {"total": len(x), "usual": feels[m]} for m, x in by.items()}}
