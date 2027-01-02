"""What Calendar, Tasks, Clock, Trips and Places have of each other. All of it
is for the logged-in page only, no AI and no key: routes/automations.py's yours."""
import functools
import sqlite3

import ical
from features import time_alarm, time_away, time_calendar, time_metrics, time_places, time_tasks, time_watch
from features.alerts import zone
from routes.automations import yours
from web.router import get, post


class Silent(Exception):
    """An app that was asked is away."""


def mine(answer):
    """yours, and an app that's away is said as that."""
    @functools.wraps(answer)
    def tried(req):
        try:
            return answer(req)
        except (OSError, sqlite3.Error) as e:
            raise Silent from e
    asked = yours(tried)

    @functools.wraps(answer)
    def said(req):
        try:
            return asked(req)
        except Silent:
            return req.send_json(502, {"error": "That app didn't answer. Try again in a moment."})
    return said


def viewer(req):
    return ical.named_zone(req.arg("tz")[:64]) or zone()


def number(text):
    if not text.isdecimal():
        raise ValueError("a place's number")
    return int(text)


# ------------------------------------------------------ what happens later by itself

@get("/api/time/later")
@mine
def later(req):
    """{items, all}: every line there is, with its switch and what it did."""
    return time_watch.listed()


@post("/api/time/later")
@mine
def later_change(req):
    """{id, on}, {id, remove: true} or {id, back: true} (away, put back now)."""
    b = req.body
    if b.get("back") is True:
        return time_away.back_now(str(b.get("id")))
    if b.get("remove") is True:
        time_watch.remove(b.get("id"))
    else:
        time_watch.turn(b.get("id"), b.get("on") is True)
    return time_watch.listed()


@post("/api/time/task")
@mine
def task_watch(req):
    """A task that ticks itself off, or a reminder of one at a place (features/time_tasks.py)."""
    return time_tasks.watch(req.body)


@get("/api/time/task")
@mine
def task_watches(req):
    """?id=: what's turned on for this task."""
    return time_tasks.of_task(req.arg("id")[:60])


@get("/api/time/away")
@mine
def away(req):
    """?trip=: what's turned on for it. With choices=1 what may be picked too."""
    got = time_away.setting(req.arg("trip")[:60])
    return {**got, "choices": time_away.choices()} if req.arg("choices") == "1" else got


@post("/api/time/away", body=16 * 1024)
@mine
def away_set(req):
    return time_away.save(req.body)


@get("/api/time/alarms")
@mine
def alarms(req):
    """?tz=: when the alarms that go by the first event ring, today and tomorrow."""
    return time_alarm.coming(req.arg("tz"))


# ------------------------------------------------------ around an event

@get("/api/time/event/people")
@mine
def event_people(req):
    """?uid=&tz="""
    return time_calendar.coming(req.arg("uid")[:1000], viewer(req))


@post("/api/time/event/place")
@mine
def event_place(req):
    """{location, tz}: a body, so that an address isn't in an address."""
    return time_calendar.place_of(str(req.body.get("location") or "")[:1000], ical.named_zone(str(req.body.get("tz") or "")[:64]) or zone())


@get("/api/time/event/photos")
@mine
def event_photos(req):
    """?start=&end=&tz="""
    return time_calendar.photos(req.arg("start"), req.arg("end"), viewer(req))


@get("/api/time/event/memos")
@mine
def event_memos(req):
    """?uid=&start=&end=&tz="""
    return time_calendar.recorded(req.arg("uid")[:1000], req.arg("start"), req.arg("end"), viewer(req))


@get("/api/time/bars")
@mine
def calendar_bars(req):
    """?from=&to=&what=meals, trips or recordings&tz="""
    return time_calendar.bars(req.arg("from"), req.arg("to"), req.arg("what"), viewer(req))


# ------------------------------------------------------ a place

@get("/api/time/place")
@mine
def place(req):
    """?id=: whose home it is, its tasks and notes."""
    return time_places.page(number(req.arg("id")))


@post("/api/time/place/home")
@mine
def place_home(req):
    return time_places.set_home(req.body)


@post("/api/time/place/note")
@mine
def place_note(req):
    return time_places.set_note(req.body)


# ------------------------------------------------------ what counts something about you

@get("/api/time/mood-places")
@mine
def mood_places(req):
    return time_metrics.mood_at_places(viewer(req))


@get("/api/time/heard-ways")
@mine
def heard_ways(req):
    return time_metrics.heard_on_ways(viewer(req))


@get("/api/time/alarm-sleep")
@mine
def alarm_sleep(req):
    return time_metrics.sleep_by_alarm(viewer(req))
