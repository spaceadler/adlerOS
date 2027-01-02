"""A task to find a gift, two weeks before somebody's birthday. Only for the
people you switch it on for, and once for each birthday: that it was made is
written down before Tasks is asked, so a task you delete doesn't come back, nor
one that Tasks didn't answer about. Nobody who died or is archived gets one.

Automations can't do this: theirs start on the day itself and aren't about one
person. It's looked at by the loop that keeps the Birthdays calendar."""
import datetime as dt
import threading

from core.config import DATA
from core.kept import Kept
from core.util import stamp
from features import calls, people
from features.alerts import now
from features.carddav import carddav_state
from features.links import link_add
from features.monica import contact_detail
from features.suggest_facts import gone
from features.tasks import tasks_read, tasks_write

BEFORE, SAME = 14, 180  # days before it; two birthdays of one person closer than this are one that was corrected
_lock = threading.Lock()
_kept = Kept(DATA / "gifts.db", """
CREATE TABLE IF NOT EXISTS people (person TEXT PRIMARY KEY, project TEXT NOT NULL, title TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS made (person TEXT NOT NULL, birthday TEXT NOT NULL, state TEXT NOT NULL, task TEXT NOT NULL, project TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (person, birthday));
""")
_said = {"last": ""}


def birthday_of(contact):
    """"2000-03-12" or "03-12" from their card (Monica, without an address book), or ""."""
    try:
        cards = carddav_state()[1]
    except LookupError:
        if not str(contact).isdigit():
            return ""
        day = contact_detail(int(contact))["birthday"]
        return "" if not day or day["ageBased"] else day["date"][5:] if day["yearUnknown"] else day["date"]
    return next((c.get("birthday") or "" for c in cards if c["id"] == contact), "")


def upcoming(day, today):
    """The next time it's that day, today included. 29 February is the 28th in other years."""
    try:
        month, of_it = (int(x) for x in day.split("-")[-2:])
        dt.date(2000, month, of_it)
    except ValueError:
        return None
    for year in (today.year, today.year + 1):
        try:
            on = dt.date(year, month, of_it)
        except ValueError:
            on = dt.date(year, 2, 28)
        if on >= today:
            return on


def was_made(db, contact, on):
    """What's known of this birthday's task: (state, task, project), or None."""
    for birthday, *about in db.execute("SELECT birthday, state, task, project FROM made WHERE person = ? ORDER BY birthday DESC", (contact,)):
        if abs((dt.date.fromisoformat(birthday) - on).days) < SAME:
            return tuple(about)
    return None


def day_said(on):
    return f"{on.day} {on:%B}"


def gift(contact):
    """For their page: whether there's a birthday to do it for, whether it's
    on, and what will happen or has."""
    name = people.contacts().get(contact)
    if name is None:
        raise LookupError("There's no such contact.")
    today = now().date()
    on = upcoming(birthday_of(contact), today)
    with _kept as db:
        row = db.execute("SELECT project, title FROM people WHERE person = ?", (contact,)).fetchone()
        made = was_made(db, contact, on) if on else None
    if not on:
        return {"birthday": None, "on": bool(row)}
    makes = max(today, on - dt.timedelta(days=BEFORE))
    return {"birthday": on.isoformat(), "on": bool(row), "project": row[1] if row else "", "projectId": row[0] if row else "", "title": title_of(name),
            "makes": makes.isoformat() if on > today else None, "due": (on - dt.timedelta(days=1)).isoformat(),
            "made": {"sure": made[0] == "made", "task": made[1], "project": made[2]} if made else None}


def title_of(name):
    return f"A gift for {name}"[:250]


def switch(contact, on, project=""):
    """on: with the project its task goes in. Off keeps what was made, so on
    again doesn't make it twice."""
    if not isinstance(contact, str) or contact not in people.contacts():
        raise LookupError("There's no such contact.")
    if on is not True:
        with _lock, _kept as db:
            db.execute("DELETE FROM people WHERE person = ?", (contact,))
        return gift(contact)
    if contact in gone():
        raise ValueError("They died or are archived, so there's no task for them.")
    if contact in people.you():
        raise ValueError("That's you.")
    if not upcoming(birthday_of(contact), now().date()):
        raise ValueError("There's no birthday on their page yet.")
    where = next((p for p in tasks_read("projects", {})["projects"] if p["id"] == str(project) and not p.get("archived")), None)
    if not where:
        raise ValueError("Which project?")
    with _lock, _kept as db:
        db.execute("INSERT OR REPLACE INTO people VALUES (?, ?, ?)", (contact, where["id"], where["title"]))
    return gift(contact)


def gifts_look():
    """Makes the ones that are due. An app that doesn't answer before anything
    is written down leaves it for the next look."""
    with _lock:
        today = now().date()
        with _kept as db:
            wanted = db.execute("SELECT person, project FROM people").fetchall()
        names, due = people.contacts() if wanted else {}, []
        for contact, project in wanted:
            on = upcoming(birthday_of(contact), today) if contact in names else None
            if on and 0 < (on - today).days <= BEFORE:
                with _kept as db:
                    if not was_made(db, contact, on):
                        due.append((contact, project, on))
        if not due:
            return
        left = gone() | people.you()
        projects = {p["id"] for p in tasks_read("projects", {})["projects"] if not p.get("archived")}
        for contact, project, on in due:
            if contact not in left and project in projects:
                make(contact, names[contact], project, on)


def make(contact, name, project, on):
    with _kept as db:  # first, and for good: whatever Tasks says now, there's never a second one
        db.execute("INSERT INTO made VALUES (?, ?, 'asked', '', ?, ?)", (contact, on.isoformat(), project, stamp()))
    due = dt.datetime.combine(on - dt.timedelta(days=1), dt.time(23, 59), now().tzinfo)
    task = tasks_write({"action": "task-create", "project": project, "task": {"title": title_of(name), "description": f"{name}'s birthday is on {day_said(on)}.", "due": due.isoformat()}})["task"]
    with _kept as db:
        db.execute("UPDATE made SET state = 'made', task = ? WHERE person = ? AND birthday = ?", (str(task["id"]), contact, on.isoformat()))
    link_add({"kind": "task", "key": str(task["id"]), "title": task["title"], "at": {"project": str(task["project"])}},
             {"kind": "person", "key": contact, "title": name, "at": {"number": "1"} if contact.isdigit() else {}})


def gifts_keep():
    """One look, from the Birthdays loop: what goes wrong is said once and waits for the next."""
    try:
        gifts_look()
        _said["last"] = ""
    except calls.AWAY as e:
        if repr(e) != _said["last"]:
            _said["last"] = repr(e)
            print(f"gifts: {type(e).__name__}, again in a while", flush=True)
