"""Your contacts' birthdays as all-day events, every year, in a calendar of
their own on your CalDAV server ("Birthdays"), so your phone's calendar has
them too. Made even with the address book once a day. Switched off (the
setting "birthdays"), they're taken out again. Only what adlerOS put there is
ever changed: its items are named birthday-….ics, in the calendar BIRTHDAYS."""
import datetime as dt
import hashlib
import json
import threading
import urllib.error
import urllib.parse

import ical
from core.config import DATA
from core.settings import load_settings
from core.util import write_private
from features.alerts import now
from features.caldav import BIRTHDAYS, _caldav, caldav, caldav_calendars, caldav_events, caldav_home, dav_raw
from features.carddav import carddav, carddav_state

FILE = DATA / "birthdays.json"  # {"day": the last one it was made even, "there": whether the calendar is}
AGAIN = 15 * 60  # how often it looks whether there's something to do
MAKE = ('<?xml version="1.0" encoding="utf-8"?><c:mkcalendar xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:i="http://apple.com/ns/ical/">'
        '<d:set><d:prop><d:displayname>Birthdays</d:displayname><i:calendar-color>#ff6482</i:calendar-color>'
        '<c:supported-calendar-component-set><c:comp name="VEVENT"/></c:supported-calendar-component-set></d:prop></d:set></c:mkcalendar>')
_lock = threading.Lock()
_wake = threading.Event()


def birthdays_on():
    return load_settings().get("birthdays") is not False


def kept():
    try:
        got = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def wanted(cards):
    """{the item's name: (title, first day, rule)}, one for each person."""
    out, people = {}, set()
    for c in cards:
        day = c.get("birthday") or ""
        try:
            # Without its year: from 2000, which has a 29 February.
            start = dt.date.fromisoformat(day if len(day) == 10 else f"2000-{day}")
        except ValueError:
            continue
        if (c["name"], day) in people:
            continue  # the same person twice in the book
        people.add((c["name"], day))
        # 29 February's is the month's last day, so it's there every year.
        rule = "FREQ=YEARLY;BYMONTH=2;BYMONTHDAY=-1" if (start.month, start.day) == (2, 29) else "FREQ=YEARLY"
        key = hashlib.sha1((c.get("uid") or c["path"]).encode()).hexdigest()[:24]
        out[f"birthday-{key}.ics"] = (f"{c['name']}'s birthday", start, rule)
    return out


def item(name, title, start, rule):
    vevent = {"name": "VEVENT", "props": [("UID", {}, f"{name[:-4]}@adleros")], "children": []}
    for key, value in (("DTSTAMP", dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")), ("SUMMARY", ical.escape(title)),
                       ("RRULE", rule), ("TRANSP", "TRANSPARENT")):
        ical.put(vevent, key, value)
    vevent["props"] += [("DTSTART", {"VALUE": "DATE"}, f"{start:%Y%m%d}"), ("DTEND", {"VALUE": "DATE"}, f"{start + dt.timedelta(days=1):%Y%m%d}")]
    return ical.serialize([{"name": "VCALENDAR", "props": [("VERSION", {}, "2.0"), ("PRODID", {}, "-//adlerOS//Birthdays//EN"), ("CALSCALE", {}, "GREGORIAN")],
                            "children": [vevent]}])


def make_even(on):
    """The calendar as the address book has it, or (off) gone."""
    url, login = caldav()
    if not url or not login or on and not all(carddav()):
        raise LookupError("not set up")
    goal = wanted(carddav_state()[1]) if on else {}  # first, so a book that doesn't answer changes nothing
    home = caldav_home(url, login)
    find = lambda: next((c for c in caldav_calendars(home, login) if is_birthdays(c["href"])), None)
    cal = find()
    if not cal and goal:
        dav_raw("MKCALENDAR", urllib.parse.urljoin(home.rstrip("/") + "/", f"{BIRTHDAYS}/"), login, MAKE, {"Content-Type": "application/xml; charset=utf-8"})
        cal = find()
        if not cal:
            raise OSError("the calendar server didn't make the Birthdays calendar")
    if not cal:
        return
    at = lambda name: cal["href"].rstrip("/") + "/" + name
    items = {i["path"].rsplit("/", 1)[-1]: i["events"] for i in caldav_events(cal, login)}
    mine = {n: e for n, e in items.items() if n.startswith("birthday-")}
    for name, (title, start, rule) in goal.items():
        e = mine.get(name) or []
        if len(e) == 1 and (e[0]["title"], e[0]["start"], e[0]["rrule"]) == (title, start, rule):
            continue
        dav_raw("PUT", at(name), login, item(name, title, start, rule), {"Content-Type": "text/calendar; charset=utf-8"})
    for name in mine.keys() - goal.keys():
        try:
            dav_raw("DELETE", at(name), login)
        except urllib.error.HTTPError as e:
            if e.code != 404:
                raise
    if not on and len(items) == len(mine):  # one of yours in it: the calendar stays
        dav_raw("DELETE", cal["href"], login)
    _caldav["at"] = 0  # Calendar shows it at its next look


def is_birthdays(href):
    return f"/{BIRTHDAYS}/" in f"{href.rstrip('/')}/"


def birthdays_due():
    """Whether there's something to do now: once a day while it's on, once when it's switched off."""
    was = kept()
    return was.get("day") != now().date().isoformat() if birthdays_on() else bool(was.get("there"))


def birthdays_look():
    with _lock:
        if not birthdays_due():
            return
        on, day = birthdays_on(), now().date().isoformat()
        if on:  # said first: half of it may get there before the server goes away
            write_private(FILE, json.dumps({**kept(), "there": True}))
        make_even(on)
        write_private(FILE, json.dumps({"day": day if on else "", "there": on}))


def birthdays_changed():
    """Switched on or off: at once, not tomorrow."""
    _wake.set()


def birthdays_keeper():
    from features.gifts import gifts_keep  # here, as it needs the contacts, which need this file
    said = ""
    while True:
        _wake.clear()
        gifts_keep()
        try:
            birthdays_look()
            said = ""
        except LookupError:
            pass  # no calendar or address book connected
        except Exception as e:  # the server is away, say: again in a while
            if repr(e) != said:
                said = repr(e)
                print(f"birthdays: {said[:300]}", flush=True)
        _wake.wait(AGAIN)
