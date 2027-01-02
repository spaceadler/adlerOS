"""More of somebody's page in Contacts: the papers, notes and open journal
entries that name them, and where you usually meet. Only looked up, and only
when that part of the page is seen. Nothing is written anywhere.

Somebody is named by their whole name, or by the first one when nobody else in
your contacts has it. A name two of them have is nobody's, and a longer name
counts for the one who has all of it. Locked parts of the journal aren't there
at all, not even as a number."""
import datetime as dt
import re
import time
from bisect import bisect_right
from collections import defaultdict

from features import calls, faces, people
from features.alerts import zone
from features.company import named, occasions, pictures
from features.documents import paperless, paperless_json
from features.files import locate
from features.keep_files import AppAway
from features.journal import FRONT, journal_folder, open_entries
from features.notes import locked_away, note_facts, vault_list, vault_walk
from features.places import between, metres, opened
from features.ready import search_key, words_in

SHOWN, LINE, PATIENCE = 12, 180, 8          # of each, letters of a line, seconds
YEARS, NEAR, TOP, USUAL = 3, 500, 5, 2      # back, metres to a photo, places, days there
WORD = re.compile(r"[^\W_]+")


# ------------------------------------------------------------- what they're called

def one(contact):
    """(their name, {words: whose id}), the words of everybody who can be told."""
    everyone = people.kept("people", people.everybody).get("who")
    if not everyone:
        raise AppAway("Contacts")
    name = next((name for who, name, _ in everyone if str(who) == str(contact)), None)
    if name is None:
        raise LookupError("There's no such contact.")
    return name, {words: str(who) for words, (who, _) in named(everyone).items()}


def called(contact):
    """(their name, {words: whose}, the words that are theirs, the whole name first)."""
    name, names = one(contact)
    return name, names, sorted((w for w, who in names.items() if who == str(contact)), key=len, reverse=True)


def naming(text, contact, names, longest):
    """(where it names them first, whether by the whole name), or None. Of two
    names that fit, the longer one counts. One word alone has to be written as a
    name is, with a capital."""
    found, i = list(WORD.finditer(text)), 0
    words, first = [search_key(m[0]) for m in found], None
    while i < len(words):
        for n in range(min(longest, len(words) - i), 0, -1):
            them = tuple(words[i:i + n])
            if them not in names:
                continue
            whole = n > 1 or not any(len(w) > 1 and w[0] == them[0] and who == names[them] for w, who in names.items())
            if names[them] == str(contact) and (n > 1 or found[i][0][0] == found[i][0][0].upper()):
                if whole:
                    return found[i].start(), True
                first = first or (found[i].start(), False)
            i += n - 1
            break
        i += 1
    return first


def line_at(text, at):
    """The line a name is in, cut so that the name is in it."""
    start, end = text.rfind("\n", 0, at) + 1, text.find("\n", at)
    line = text[start:end if end >= 0 else len(text)]
    cut = max(0, at - start - LINE // 2)
    return ("… " if cut else "") + line[cut:cut + LINE].strip()


def looked(contact, texts):
    """The ones of (what it is, its text) that name them, the order as given."""
    name, names, mine = called(contact)
    if not mine:
        return {"name": name, "words": [], "items": [], "total": 0, "all": True}
    longest, firsts, until = max(map(len, names)), {w[0] for w in mine}, time.monotonic() + PATIENCE
    items, total, every = [], 0, True
    for what, text in texts:
        if time.monotonic() > until:
            every = False
            break
        low = search_key(text)
        if not any(w in low for w in firsts):
            continue
        hit = naming(text, contact, names, longest)
        if hit:
            total += 1
            if len(items) < SHOWN:
                items.append({**what, "line": line_at(text, hit[0]), "whole": hit[1]})
    return {"name": name, "words": [" ".join(w) for w in mine], "items": items, "total": total, "all": every}


# ------------------------------------------------------------- what names them

def notes_all():
    """Your notes, the newest first. What's in the journal's folder isn't a
    note here, and nothing in a locked part is anywhere."""
    journal = (locate(journal_folder() or "") or (None, None))[1]
    found, locked, seen = [], {}, set()
    for vault in vault_list():
        for rel, real in vault_walk(locate(vault)[1])[1]:
            if not rel.lower().endswith(".md") or real in seen or journal and real.is_relative_to(journal) or locked_away(real.parent, locked):
                continue
            seen.add(real)
            try:
                found.append((real.stat(), f"{vault}/{rel}", real))
            except OSError:
                continue
    found.sort(key=lambda f: -f[0].st_mtime)
    for st, path, real in found:
        yield {"path": path, "title": real.stem, "time": int(st.st_mtime)}, f"{real.stem}\n{note_facts(real, st)[1]}"


def notes(contact):
    return looked(contact, notes_all())


def entries(contact):
    some = sorted((e for _, e in open_entries()), key=lambda e: (e["date"] or "", e["name"]), reverse=True)
    return looked(contact, (({"path": e["path"], "title": e["name"], "day": e["date"] or ""}, FRONT.sub("", e["text"], count=1)) for e in some))


def papers(contact):
    """By Paperless's own search, for the whole name in that order of words."""
    if not all(paperless()):
        raise LookupError("Documents isn't connected.")
    name, names, mine = called(contact)
    words = tuple(words_in(name))
    if words not in mine:
        return {"name": name, "words": [], "items": [], "total": 0, "all": True}
    said = " ".join(words)
    got = paperless_json("documents/", {"query": f'"{said}"', "page_size": SHOWN, "fields": "id,title,created"})
    return {"name": name, "words": [said], "total": int(got.get("count") or 0), "all": True,
            "items": [{"id": d["id"], "title": str(d.get("title") or "")[:200], "day": str(d.get("created") or "")[:10]} for d in (got.get("results") or [])[:SHOWN]]}


# ------------------------------------------------------------- where you meet

def moment(text, viewer):
    at = dt.datetime.fromisoformat(text)
    return (at if at.tzinfo else at.replace(tzinfo=viewer)).timestamp()


def met(contact, name, first, last, viewer, until):
    """(the app that's away or None, [(when, (lat, lon) or None)]) of each app
    that can say when you were together."""
    everyone = [(str(i), n, e) for i, n, e in people.kept("people", people.everybody).get("who") or []]

    def events():
        names = {w: v for w, v in named(everyone).items() if v[0] == str(contact)}
        for _, o, here in occasions(first, last, viewer, [p for p in everyone if p[0] == str(contact)], names):
            if here and not o["allDay"]:  # a whole day says nothing about where
                start, end = moment(o["start"], viewer), moment(o["end"], viewer)
                yield start + min(1800, max(0, end - start) / 2), None

    def photos():
        for face in faces.faces_of(str(contact), name)[:4]:
            for asset in pictures(first, last, viewer, face):
                if time.monotonic() > until:
                    return
                where = asset.get("exifInfo") or {}
                if asset.get("fileCreatedAt") and where.get("latitude") is not None and where.get("longitude") is not None:
                    yield moment(asset["fileCreatedAt"], viewer), (where["latitude"], where["longitude"])
    for app, look in (("Calendar", events), ("Gallery", photos)):
        try:
            yield None, list(look())
        except LookupError:
            pass  # isn't set up
        except calls.AWAY:
            yield app, []


def meet(contact):
    """The places you were at during events with them, and where photos of them
    were taken, when that's where you were. One time is no habit, so a place
    needs two days."""
    viewer, until = zone(), time.monotonic() + PATIENCE
    now = dt.datetime.now(viewer)
    began = now - dt.timedelta(days=YEARS * 365)
    name = one(contact)[0]
    stays = between(began, now)
    if not stays:
        return {"places": [], "away": [], "years": YEARS}
    with opened() as db:
        spots = defaultdict(list)
        for place, lat, lon in db.execute("SELECT place, lat, lon FROM spots"):
            spots[place].append((lat, lon))
    starts, days, away = [s["at"] for s in stays], defaultdict(set), []
    for app, times in met(contact, name, began.date().isoformat(), now.date().isoformat(), viewer, until):
        away += [app] if app else []
        for at, where in times:
            i = bisect_right(starts, at) - 1
            if i < 0 or at > stays[i]["at"] + stays[i]["minutes"] * 60:
                continue
            place = stays[i]["id"]
            if where is None or any(metres(where, spot) <= NEAR for spot in spots[place]):  # else somebody sent you the photo
                days[place].add(dt.datetime.fromtimestamp(at, viewer).date().isoformat())
    about = {s["id"]: s for s in stays}
    found = [{"id": p, "name": about[p]["name"], "town": about[p]["town"], "days": len(on), "last": max(on)} for p, on in days.items() if len(on) >= USUAL]
    return {"places": sorted(found, key=lambda p: (-p["days"], p["name"]))[:TOP], "away": away, "years": YEARS}


PARTS = {"notes": notes, "entries": entries, "papers": papers, "meet": meet}


def part(contact, which):
    if which not in PARTS:
        raise ValueError(f"part: one of {', '.join(PARTS)}")
    return PARTS[which](contact)
