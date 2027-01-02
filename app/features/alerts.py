"""What your apps tell you about, as notifications: an event about to start,
a task that's due, new mail, a birthday, a new episode or film, a feed that
stopped working, water or smoke at home. Each app is looked at by itself, in
its own thread, so a slow one doesn't hold up the rest. What's been told is
kept (data/alerts.json), so a restart doesn't tell it again.

One that isn't connected is skipped without a word. Which are on, and how
long before an event, is in Settings (the setting "alerts")."""
import datetime as dt
import json
import threading
import time

import ical
from core.config import DATA
from core.settings import install_setting, load_settings
from core.util import write_private
from features.audiobookshelf import abs_conn, abs_json
from features.caldav import BIRTHDAYS, caldav
from features.calendar import calendar_events
from features.carddav import carddav, carddav_state
from features.chats_alerts import check_chats
from features.deadlines import deadlines, newest
from features.device import device_info
from features.hass import ask as hass_ask
from features.hass import hass
from features.leave import leave, leave_by
from features.mail import MailError, accounts, arrived
from features.news import news_feeds, news_on
from features.notes_mail import note_settings, ours, valid_note_settings
from features.notifications import notify
from features.syncthing import syncthing, troubles
from features.tasks import tasks_read
from features.videos import jf_conn, jf_json, jf_user

FILE = DATA / "alerts.json"
LEADS = (0, 5, 10, 15, 30, 60)  # minutes before an event
LEAD = 10
MORNING, EVENING = 8, 20  # what's about the whole day is told between these hours
KEPT_DAYS = 40
SEVERAL = 3  # more new ones than this at once are told together
DANGER = {"smoke": "Smoke", "gas": "Gas", "carbon_monoxide": "Carbon monoxide", "moisture": "Water", "safety": "Danger", "tamper": "Tampering"}
BATTERY_LOW, BATTERY_FINE = 15, 25

_lock = threading.Lock()


# ------------------------------------------------------------- settings, and what's been told

def alert_settings():
    """{off: [apps], lead: minutes, mail: notes_mail.py's}, whatever the file holds."""
    got = load_settings().get("alerts")
    got = got if isinstance(got, dict) else {}
    off = got.get("off")
    return {"off": [a for a in off if a in ALERTS] if isinstance(off, list) else [], "lead": got.get("lead") if got.get("lead") in LEADS else LEAD,
            "mail": note_settings()}


def valid_alerts(value):
    return (isinstance(value, dict) and set(value) <= {"off", "lead", "mail"} and valid_note_settings(value.get("mail", {})) and value.get("lead", LEAD) in LEADS and type(value.get("lead", LEAD)) is int
            and isinstance(value.get("off", []), list) and all(isinstance(a, str) and a in ALERTS for a in value.get("off", [])))


def zone():
    """Your time zone: the page's (the last one that looked), else the machine's."""
    return ical.named_zone(str(load_settings().get("tz") or "")) or ical.named_zone(install_setting("TZ")) or dt.timezone.utc


def now():
    return dt.datetime.now(zone())


def load():
    try:
        got = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    return got if isinstance(got, dict) else {}


def keep(change):
    """change(data) on what's kept, one at a time. Gives what it gives."""
    with _lock:
        data = load()
        before = json.dumps(data, sort_keys=True)
        answer = change(data)
        if json.dumps(data, sort_keys=True) != before:
            write_private(FILE, json.dumps(data))
        return answer


def once(key):
    """Whether this hasn't been told yet. From now on it has."""
    def change(data):
        told = data.setdefault("told", {})
        for old in [k for k, at in told.items() if time.time() - at > KEPT_DAYS * 86400]:
            del told[old]
        if key in told:
            return False
        told[key] = int(time.time())
        return True
    return keep(change)


def was_told(key):
    return key in load().get("told", {})


def new_ones(source, ids, shown):
    """Which of ids weren't there at the last look (none at the first one).
    shown: how many of the first ones count; the rest are only remembered, so
    an old one that moves up isn't taken for new."""
    def change(data):
        seen = data.get("seen", {}).get(source)
        data.setdefault("seen", {})[source] = list(dict.fromkeys([*ids, *(seen or [])]))[:1000]
        return [i for i in ids[:shown] if i not in seen] if seen is not None else []
    return keep(change)


def daytime(at):
    return MORNING <= at.hour < EVENING


def listed(names, most=4):
    return ", ".join(names[:most]) + (f" and {len(names) - most} more" if len(names) > most else "")


# ------------------------------------------------------------- the apps

def moment(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


_coming = {}  # app -> (when it was read, the zone, its list)


def coming(app, read, fresh):
    """An app's list, read again when it's older than `fresh` seconds."""
    at, where, got = _coming.get(app, (0, None, None))
    if got is None or time.monotonic() - at > fresh or where != str(zone()):
        got = read()
        _coming[app] = (time.monotonic(), str(zone()), got)
    return got


def soon_events(fresh):
    def read():
        today = now().date()
        return calendar_events({"from": [today.isoformat()], "to": [(today + dt.timedelta(days=1)).isoformat()], "tz": [str(zone())]})["events"]
    return coming("calendar", read, fresh)


def check_calendar():
    url, login = caldav()
    if not url or not login:
        return
    at, lead = now(), alert_settings()["lead"]

    def ready(fresh):
        out, told = [], load().get("told", {})
        for e in soon_events(fresh):
            key = f"event|{e['id']}|{e['start']}"
            if e.get("status") == "CANCELLED" or key in told or f"/{BIRTHDAYS}/" in (e.get("href") or ""):  # Contacts tells birthdays
                continue
            if e["allDay"]:
                if e["start"] == at.date().isoformat() and daytime(at):
                    out.append((key, e, None))
                continue
            start = moment(e["start"])
            leave = start - dt.timedelta(minutes=e.get("travel") or 0)
            if leave - dt.timedelta(minutes=lead) <= at < start + dt.timedelta(minutes=5):
                out.append((key, e, start))
        return out
    if not ready(120):
        return
    for key, e, start in ready(5):  # asked again first: it may have moved
        if not once(key):
            continue
        where = f", {e['location'].splitlines()[0]}" if e.get("location", "").strip() else ""
        if start is None:
            notify("calendar", e["title"] or "An event", f"Today, all day{where}", "app:calendar")
            continue
        minutes = round((start - at).total_seconds() / 60)
        when = f"in {minutes} minutes" if minutes > 1 else "in a minute" if minutes == 1 else "now"
        away = f". {e['travel']} minutes to get there" if e.get("travel") else ""
        notify("calendar", e["title"] or "An event", f"Starts {when}, at {start.astimezone(zone()):%H:%M}{where}{away}", "app:calendar")


def check_leave():
    """Time to go, for an event with an address (features/leave.py). One
    whose travel time you set yourself is told by the calendar's own."""
    url, login = caldav()
    if not url or not login or not leave_by():
        return
    at = now()
    for e in soon_events(300):
        if e["allDay"] or e.get("travel") or e.get("status") == "CANCELLED" or not (e.get("location") or "").strip():
            continue
        start = moment(e["start"])
        key = f"leave|{e['id']}|{e['start']}"
        if not dt.timedelta(minutes=5) < start - at < dt.timedelta(hours=3, minutes=30) or was_told(key):
            continue
        go = leave(e["location"], start)
        if go and moment(go["at"]) - dt.timedelta(minutes=10) <= at and once(key):
            by = moment(go["at"]).astimezone(zone())
            notify("calendar", f"Leave {'now' if by <= at + dt.timedelta(minutes=2) else f'at {by:%H:%M}'} for {e['title'] or 'your event'}",
                   f"{go['minutes']} minutes {go['how']} from {go['from']} to {e['location'].splitlines()[0]}", "app:calendar")


def check_tasks():
    at = now()
    tomorrow = (at.date() + dt.timedelta(days=1)).isoformat()

    def read():
        return [t for t in tasks_read("due", {"until": [tomorrow], "tz": [str(zone())]})["tasks"] if t.get("due") and not t.get("done")]

    def ready(fresh):
        out, told = [], load().get("told", {})
        for t in coming("tasks", read, fresh):
            due = moment(t["due"]).astimezone(zone())
            # 23:59 is how Tasks keeps "that day, no time": those are in the morning's.
            if (due.hour, due.minute) != (23, 59) and dt.timedelta(0) <= at - due < dt.timedelta(hours=12) and f"task|{t['id']}|{t['due']}" not in told:
                out.append((t, due))
        return out
    if ready(120):
        for t, due in ready(5):
            if once(f"task|{t['id']}|{t['due']}"):
                notify("tasks", t["title"] or "A task", f"Due at {due:%H:%M}" if at - due > dt.timedelta(minutes=2) else "Due now", "app:tasks")
    morning = f"tasks|{at.date()}"
    if daytime(at) and not was_told(morning):
        tasks = coming("tasks", read, 5)
        late = [t["title"] for t in tasks if moment(t["due"]).astimezone(zone()).date() < at.date()]
        today = [t["title"] for t in tasks if moment(t["due"]).astimezone(zone()).date() == at.date()]
        if once(morning) and tasks:
            title = " and ".join(x for x in (f"{len(late)} overdue" if late else "", f"{len(today)} due today" if today else "") if x)
            notify("tasks", f"Tasks: {title}", listed(late + today), "app:tasks")


def check_mail():
    wrong = None
    for a in accounts():
        known = load().get("mail", {}).get(a["id"])
        try:
            got = arrived(a["id"], known)
        except MailError as e:
            wrong = wrong if e.status == 404 else e  # 404: taken out meanwhile
            continue  # the other accounts still get their look
        if got is None:
            continue
        keep(lambda data, a=a, got=got: data.setdefault("mail", {}).update({a["id"]: got["mark"]}))
        new = [m for m in got["messages"] if not m["seen"] and not ours(m)]  # not adlerOS's own
        who = [(m["from"][0].get("name") or m["from"][0].get("email") or "Someone") if m["from"] else "Someone" for m in new]
        if len(new) > SEVERAL or got["more"]:
            notify("mail", f"{len(new) + got['more']} new emails", f"{a['email']}: {listed(list(dict.fromkeys(who)))}", "app:mail")
        else:
            for m, name in zip(new, who):
                notify("mail", name, m["subject"] or "(no subject)", "app:mail")
    if wrong:
        raise wrong


def check_contacts():
    at = now()
    url, login = carddav()
    if not url or not login or not daytime(at) or was_told(f"birthdays|{at.date()}"):
        return
    _, cards = carddav_state()
    if not once(f"birthdays|{at.date()}"):
        return
    leap = (at.month, at.day) == (2, 28) and at.year % 4 != 0  # 29 February's, in other years
    for name, day in sorted({(c["name"], c["birthday"]) for c in cards if c.get("birthday")}):
        if day[-5:] == f"{at:%m-%d}" or leap and day[-5:] == "02-29":
            years = at.year - int(day[:4]) if len(day) == 10 else 0
            notify("contacts", f"It's {name}'s birthday", f"Turning {years} today" if 0 < years < 130 else "Today", "app:contacts")


def check_podcasts():
    if not all(abs_conn()):
        return
    recent = [e for lib in abs_json("libraries").get("libraries") or [] if lib.get("mediaType") == "podcast"
              for e in abs_json(f"libraries/{lib['id']}/recent-episodes", {"limit": 60, "page": 0}).get("episodes") or []]
    new = new_ones("podcasts", [e["id"] for e in recent], len(recent))
    # Only ones that came out lately: older ones were fetched by you.
    new = [e for e in recent if e["id"] in new and time.time() - (e.get("publishedAt") or 0) / 1000 < 14 * 86400]
    show = lambda e: ((e.get("podcast") or {}).get("metadata") or {}).get("title") or "A podcast"
    if len(new) > SEVERAL:
        notify("podcasts", f"{len(new)} new episodes", listed(list(dict.fromkeys(map(show, new)))), "app:podcasts")
    else:
        for e in new:
            notify("podcasts", show(e), f"New episode: {e.get('title') or 'untitled'}", "app:podcasts")


def check_videos():
    if not all(jf_conn()):
        return
    items = jf_json("/Items/Latest", {"userId": jf_user(), "Limit": 100, "GroupItems": "false"})
    items = items if isinstance(items, list) else []
    new = new_ones("videos", [i["Id"] for i in items], 60)
    names = list(dict.fromkeys(i.get("SeriesName") or i.get("Name") or "A video" for i in items if i["Id"] in new))
    if len(names) > SEVERAL:
        notify("videos", f"{len(names)} new things to watch", listed(names), "app:videos")
    else:
        for name in names:
            episodes = [i for i in items if i["Id"] in new and i.get("SeriesName") == name]
            notify("videos", name, "Ready to watch" if not episodes else f"New episode: {episodes[0].get('Name') or 'untitled'}" if len(episodes) == 1 else f"{len(episodes)} new episodes", "app:videos")


def standing(source, now_on):
    """Tells of what's begun ({key: tell}) once, and again only after it ended."""
    def change(data):
        before = data.setdefault("on", {}).get(source, [])
        data["on"][source] = sorted(now_on)
        return [k for k in now_on if k not in before]
    for key in keep(change):
        now_on[key]()


def check_news():
    if not news_on():
        return
    standing("news", {str(f["id"]): lambda f=f: notify("news", f"{f['title']} stopped working", f["problem"], "app:news")
                      for g in news_feeds()["categories"] for f in g["feeds"] if f["problem"]})


def check_sync():
    if not all(syncthing()):
        return
    folders, devices = troubles()
    standing("sync", {**{f"folder|{i}": lambda name=name, why=why: notify("sync", f"{name} isn't syncing", why[:200], "app:sync") for i, name, why in folders},
                      **{f"device|{d['id']}": lambda d=d: notify("sync", f"{d['name']} wants to sync with you", "Open Sync to accept or ignore it.", "app:sync") for d in devices}})


def check_home():
    if not all(hass()):
        return
    before, on = load().get("on", {}).get("home", []), {}
    for s in hass_ask("GET", "states", timeout=15):
        a, key = s.get("attributes") or {}, s["entity_id"]
        kind, state, name = key.split(".")[0], s.get("state"), a.get("friendly_name") or key
        what = a.get("device_class")
        if state in ("unavailable", "unknown"):
            if key in before:
                on[key] = lambda: None  # not known to be over
        elif kind == "binary_sensor" and what in DANGER and state == "on":
            on[key] = lambda name=name, what=what: notify("home-alarm", f"{DANGER[what]}: {name}", "Home Assistant says so right now.", "app:hass")
        elif kind == "alarm_control_panel" and state == "triggered":
            on[key] = lambda name=name: notify("home-alarm", f"{name} went off", "The alarm is ringing.", "app:hass")
        elif what == "battery" and (kind == "binary_sensor" and state == "on" or kind == "sensor" and low(state, key in before)):
            on[key] = lambda name=name, kind=kind, state=state: notify("home", f"{name} is low", f"{round(float(state))}% left" if kind == "sensor" else "Change or charge it soon.", "app:hass")
    standing("home", on)


def low(state, already):
    try:
        return float(state) <= (BATTERY_FINE if already else BATTERY_LOW)
    except ValueError:
        return False


def check_documents():
    """New papers that want something from you by a day."""
    try:
        docs = newest(15)
    except LookupError:  # no Paperless
        return
    fresh = new_ones("documents", [d["id"] for d in docs], len(docs))
    for d in docs:
        found = deadlines(d, now().date()) if d["id"] in fresh else []
        if found:
            day = dt.date.fromisoformat(found[0]["day"])
            notify("documents", d.get("title") or "A new document", f"{found[0]['says']} {day.day} {day:%B %Y}", "app:documents")


def check_week():
    """Sunday evening: the week, to look back on, and the next one."""
    at = now()
    if at.weekday() == 6 and 18 <= at.hour < 22 and once(f"week|{at.date()}"):
        notify("week", "Your week", "What it was, and what's coming", "app:week")


def check_year():
    """At the start of November: the year, to look back on."""
    at = now()
    if at.month == 11 and at.day <= 14 and 10 <= at.hour < 22 and once(f"year|{at.year}"):
        notify("year", f"Your {at.year} is ready", "What you heard, where you were and what you got done", "app:year")


def check_heat():
    """The machine at 80 degrees or more, once an hour at most."""
    temp = device_info().get("temperature")
    if temp is not None and temp >= 80 and time.time() - _heat["told"] > 3600:
        _heat["told"] = time.time()
        notify("heat", f"Running hot: {round(temp)}°C", "Check the fan or the airflow around the machine.", "live-usage")


_heat = {"told": 0}

# app: (its check, every so many seconds, its name, what it tells)
ALERTS = {
    "calendar": (check_calendar, 20, "Calendar", "Events about to start, and the day's all-day ones in the morning"),
    "leave": (check_leave, 60, "When to leave", "Ten minutes before you have to go to an event with an address, once Settings has how you go"),
    "tasks": (check_tasks, 20, "Tasks", "When one is due, and each morning what's overdue and due today"),
    "mail": (check_mail, 60, "Mail", "New email in your inboxes"),
    "chats": (lambda: check_chats(once, now()), 15, "Chats", "New messages, in which chat and from whom. Not the muted ones"),
    "contacts": (check_contacts, 600, "Contacts", "Birthdays, on the morning of the day"),
    "podcasts": (check_podcasts, 900, "Podcasts", "New episodes"),
    "videos": (check_videos, 900, "Videos", "New films and episodes in Jellyfin"),
    "news": (check_news, 3600, "News", "A site you follow that stopped working"),
    "sync": (check_sync, 300, "Sync", "A folder that can't be synced, and a new device that asks"),
    "documents": (check_documents, 600, "Documents", "A new paper with a day to pay, cancel or answer by"),
    "week": (check_week, 300, "Your Week", "Sunday evening: the week that was, and the one that's coming"),
    "year": (check_year, 600, "Your Year", "In November: the year, to look back on"),
    "home": (check_home, 20, "Home", "Smoke, gas, water, an alarm going off, and batteries running low"),
    "heat": (check_heat, 60, "Temperature", "This machine at 80 °C or more, once an hour at most"),
}


def watch(app):
    check, every = ALERTS[app][:2]
    said = ""
    while True:
        if app not in alert_settings()["off"]:
            try:
                check()
                said = ""
            except Exception as e:  # its server is away, say: the next look may work
                if repr(e) != said:
                    said = repr(e)
                    print(f"alerts: {app}: {said[:300]}", flush=True)
        time.sleep(every)


def start_alerts():
    for app in ALERTS:
        threading.Thread(target=watch, args=(app,), name=f"alerts-{app}", daemon=True).start()
