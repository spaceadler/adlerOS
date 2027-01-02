"""Suggestions about people: somebody you've lost touch with, and a birthday
nothing is planned for. Who's in a chat, a call, a mail, an event or a photo
is only what features/people.py is certain of."""
import datetime as dt
import re
import statistics
from collections import defaultdict

from features.ready import words_in
from features.suggest_facts import DAY, TOUCH, Shot, ago, called, said_day
from features.suggest_kinds import MOST, NotThere, Suggestion, kind

HOW = {"chats": "in a chat", "phone": "on the phone", "mail": "in a mail", "calendar": "at an event", "gallery": "in a photo"}
LEAST, SPAN, QUIET = 6, 60, 21     # days in touch, days from the first to the last of them, days of silence
TIMES, LONGER = 3, 1.3             # as long as usual, as long as the longest silence before
SOON = 14


@kind("lost-touch", name="Out of touch", about="Somebody you were often in touch with, when it's been much longer than usual for the two of you",
      reads=("chats", "phone", "mail", "calendar", "gallery", "contacts"), past=TOUCH, app="contacts", thing="person")
def lost_touch(f):
    days, last, answered = defaultdict(set), {}, False
    for name in TOUCH:
        try:
            _, rows = f.past(name)
        except NotThere:
            continue
        answered = True
        for p, day in (r for r in rows if not isinstance(r, Shot)):
            if day <= f.today.isoformat():
                days[p].add(day)
                last[p] = max(last.get(p, ("", "")), (day, name))
    if not answered:
        raise NotThere("nothing to know it from")
    found = []
    for p, on in days.items():
        on = sorted(map(dt.date.fromisoformat, on))
        quiet, gaps = (f.today - on[-1]).days, [(b - a).days for a, b in zip(on, on[1:])]
        if len(on) < LEAST or (on[-1] - on[0]).days < SPAN or quiet < max(QUIET, TIMES * statistics.median(gaps), LONGER * max(gaps)):
            continue
        found.append((quiet / max(1, max(gaps)), p, on, statistics.median(gaps), quiet))
    out, soon = [], coming(f) if found else set()
    for much, p, on, usual, quiet in sorted(found, key=lambda x: (-x[0], x[1])):
        who = f.person(p) if p not in soon else None
        if not who:
            continue
        often = "nearly every day" if usual < 2 else f"usually every {round(usual)} days"
        out.append(Suggestion(p, who.title, f"You were in touch on {len(on)} days since {said_day(on[0], f.today)}, {often}. The last time was {ago(quiet)}, {HOW[last[p][1]]}.",
                              "Open their page", about=(who,), person=p, strong=min(1, much / 4), since=on[-1].isoformat()))
        if len(out) == MOST:
            break
    return out


def coming(f):
    """Who you'll see within two weeks anyway."""
    try:
        return {p for t in f.between("calendar", f.today, f.today + SOON * DAY) for p in (*t.who, *(called(t.title) if not t.outside else ()))}
    except NotThere:
        return set()


@kind("birthday", name="Birthdays nothing is planned for", about="In the two weeks before one, when there's no task and no event for it",
      reads=("contacts", "tasks", "calendar"), app="contacts", thing="person", good=SOON, useful=3)
def birthday(f):
    out = []
    born = f.between("contacts", f.today, f.today + SOON * DAY)
    events = there(lambda: [t for t in f.between("calendar", f.today, f.today + (SOON + 7) * DAY)]) if born else None
    done = there(lambda: f.between("tasks", f.today - 30 * DAY, f.today + SOON * DAY)) if born else None
    for b in born:
        who = f.person(b.key)
        if not who or any(p == b.key for t in events or () for p in (*t.who, *(called(t.title) if not t.outside else ()))):
            continue
        # Open tasks without a day are only found by a word.
        first = next(iter(words_in(who.title)), "")
        if any(not t.outside and b.key in called(t.title) for t in [*(done or ()), *(f.find("tasks", first) if done is not None and first else ())]):
            continue
        day, age = f.day(b.start), re.fullmatch(r"Birthday, turning (\d+)", b.about)
        looked = [x for x, got in (("task", done), ("event", events)) if got is not None]
        if not looked:
            raise NotThere("neither tasks nor a calendar")
        out.append(Suggestion(b.key, f"{who.title}'s birthday", f"It's on {said_day(day, f.today)}{f', turning {age[1]}' if age else ''}, and there's no {' or '.join(looked)} for it.",
                              "Make a task", "task", {"title": f"{who.title}'s birthday", "due": day.isoformat()}, (who,), b.key, day.isoformat(), since=before(day).isoformat()))
    return out


def before(day):
    """The day after this birthday a year ago: a no from then on is about this one."""
    return dt.date(day.year - 1, day.month, min(day.day, 28)) + DAY


def there(ask):
    try:
        return ask()
    except NotThere:
        return None


