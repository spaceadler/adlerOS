"""Suggestions about photos: a day with many of them and nothing made of it, a
trip none of them is linked to, and an event and a photo that belong together.
How many there were comes from the register, which gives a pick of a day with
more than two hundred, so the number can be lower than what you took."""
import datetime as dt

from features import people
from features.gallery import immich_json
from features.links import links_of, load
from features.places import metres
from features.suggest_facts import DAY, SPLIT, Shot, called, quoted, said_day
from features.suggest_kinds import Away, NotThere, Suggestion, kind

MANY, TRIP = 25, 10       # photos of a day, and of a trip
BACK, OVER = 35, 60       # days looked back for a day, and for a trip that's over
OWN = 14                  # days an album has at most to be about one of them
NEAR = 2000               # metres between two things in one place


def shots(f):
    """{a day: its Shot}."""
    return {s.day: s for s in f.past("gallery")[1] if isinstance(s, Shot)}


def counted(n):
    return f"at least {n}" if n >= SPLIT["gallery"] else str(n)


def albums():
    """[(first day, last day)] of the ones that are about a few days."""
    try:
        found = [tuple(str(a.get(k) or "")[:10] for k in ("startDate", "endDate")) for a in immich_json("albums")]
        return [(a, z) for a, z in found if a and z and (dt.date.fromisoformat(z) - dt.date.fromisoformat(a)).days < OWN]
    except LookupError as e:
        raise NotThere("gallery: not set up") from e
    except (OSError, ValueError, TypeError, AttributeError) as e:
        raise Away("gallery: didn't answer") from e


@kind("photos-day", name="A day with many photos", about="In the last five weeks, when it has no album of its own and no journal entry", reads=("gallery", "trips", "journal"), past=("gallery",), app="gallery",
      called=lambda key: f"Photos of {key}")
def photos_day(f):
    first = f.today - BACK * DAY
    away = [t.days() for t in f.between("trips", first, f.today)]  # those have a kind of their own
    full = [s for s in shots(f).values() if s.photos >= MANY and first.isoformat() <= s.day < f.today.isoformat() and not any(a <= s.day <= z for a, z in away)]
    made = albums() if full else []
    full = [s for s in full if not any(a <= s.day <= z for a, z in made)]
    try:
        wrote = [t.days() for t in f.between("journal", first, f.today)] if full else []
    except NotThere:
        wrote = None
    out = []
    for s in sorted(full, key=lambda s: -s.photos):
        if any(a <= s.day <= z for a, z in wrote or ()):
            continue
        day = dt.date.fromisoformat(s.day)
        out.append(Suggestion(s.day, f"Photos of {said_day(day, f.today)}", f"You took {counted(s.photos)} that day{f', most of them in {s.town}' if s.town else ''}. There's no album of its own for it"
                              + (", and no entry in the open parts of your journal." if wrote is not None else "."), "See them", "photos", {"day": s.day}, strong=min(1, s.photos / 150)))
    return out


@kind("trip-photos", name="A trip without its photos", about="When a trip is over and none of the photos from its days is linked to it", reads=("trips", "gallery"), past=("gallery",), app="gallery", thing="trip", useful=1)
def trip_photos(f):
    by, out = shots(f), []
    for t in f.between("trips", f.today - OVER * DAY, f.today - DAY):
        first, last = t.days()
        n = sum(s.photos for day, s in by.items() if first <= day <= last)
        if last >= f.today.isoformat() or n < TRIP or any(x["kind"] == "photo" for x in links_of("trip", t.key)):
            continue
        out.append(Suggestion(t.key, f"Photos of {t.title}", f"There are {counted(n)} photos from the days of {quoted(t.title)}, and none is linked to it. Link one from its own menu.", "See them", "photos", {"day": first}, (t,), strong=min(1, n / 150)))
    return out


def together(a, b):
    """Whether two Places are one: near each other, or called the same."""
    if None not in (a.lat, a.lon, b.lat, b.lon):
        return metres((a.lat, a.lon), (b.lat, b.lon)) <= NEAR
    return a.name.casefold() == b.name.casefold()


@kind("same-day", name="Two things that belong together", about="An event and a photo with the same day, place and person that aren't linked", reads=("calendar", "gallery", "contacts"), app="calendar", thing="event", useful=1, every=6)
def same_day(f):
    out, linked = [], None
    for e in reversed(f.between("calendar", f.today - BACK * DAY, f.today - DAY)):
        who = {*e.who, *(called(e.title) if not e.outside else ())}
        if not e.where or not who or e.days()[0] != e.days()[1]:
            continue
        linked = linked if linked is not None else {(x[a]["key"], x[b]["kind"]) for x in load() for a, b in ("ab", "ba") if x[a]["kind"] == "event"}
        if (e.key, "photo") in linked or any(o.key == e.key for s in out for o in s.about):
            continue
        for p in f.between("gallery", f.day(e.start), f.day(e.start)):
            them = who & {people.who("name", n) for n in p.names}
            if not them or not any(together(a, b) for a in e.where for b in p.where):
                continue
            whom = next((x for x in map(f.person, sorted(them)) if x), None)
            if whom:
                out.append(Suggestion(e.key, f"{e.title} and a photo", f"{quoted(e.title)} and a photo from {said_day(f.day(e.start), f.today)} share the day, the place ({e.where[0].name}) and {whom.title}, and aren't linked.",
                                      "Link them", "link", about=(e, p), person=whom.key))
                break
    return out
