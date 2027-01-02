"""A made-up life for the tests: one small server that stands in for Immich,
Monica, Mealie, Gitea, qBittorrent, Paperless and Jellyfin, an address book and
a calendar as files, and adlerOS's own data/ filled by hand. Everybody and
everything in it is invented. Y is last year, P the one before it, so nothing
here lies in the future whenever the tests run.

It empties its data folder before each test, so it only runs where run.sh
starts it: in a container of its own."""
import contextlib
import datetime as dt
import http.client
import json
import os
import shutil
import sys
import threading
import unittest
import urllib.parse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock
from zoneinfo import ZoneInfo

if os.environ.get("ADLEROS_TESTS") != "container":
    sys.exit("These tests empty /data, so they only run in their own container: tests/run.sh")

DATA, STORAGE, MADE = Path("/data"), Path("/storage"), Path("/tmp/made")
ZONE, HERE = "Europe/Zurich", ZoneInfo("Europe/Zurich")
Y = dt.datetime.now(HERE).year - 1
P = Y - 1
TODAY = dt.datetime.now(HERE).date()

MIRA, MIRA_AGAIN, TONI, JONAS, RAVI, NOBODY = (f"{n * 8}-0000-4000-8000-000000000000" for n in "123456")
NAMES = {MIRA: "Mira Falk", MIRA_AGAIN: "Mira Falk-Berg", TONI: "Toni Sample", JONAS: "Jonas  Brandt", RAVI: "Ravi Stone", NOBODY: ""}


def at(day, time="12:00"):
    """That moment here, in seconds."""
    return int(dt.datetime.fromisoformat(f"{day}T{time}").replace(tzinfo=HERE).timestamp())


def utc(day, time="12:00"):
    return f"{dt.datetime.fromtimestamp(at(day, time), dt.timezone.utc):%Y-%m-%dT%H:%M:%S}.000Z"


def photo(n, day, time, people, city):
    return {"id": f"{n:08d}-1111-4111-8111-111111111111", "type": "IMAGE", "fileCreatedAt": utc(day, time), "localDateTime": f"{day}T{time}:00.000Z", "people": [{"id": p, "name": NAMES[p]} for p in people], "exifInfo": {"city": city}}


PHOTOS = [photo(1, f"{Y}-05-10", "12:30", [MIRA, TONI], "Lucerne"), photo(2, f"{Y}-05-10", "13:10", [MIRA], "Lucerne"), photo(3, f"{Y}-05-11", "10:00", [MIRA, RAVI], "Bern"), photo(4, f"{Y}-05-20", "10:00", [MIRA], "Lucerne"),
          photo(5, f"{Y}-06-01", "10:00", [NOBODY], "Bern"), photo(6, f"{Y}-07-01", "00:30", [JONAS], "Bern"), photo(7, f"{P}-08-02", "15:00", [MIRA], "Lucerne")]

CARDS = "".join(f"BEGIN:VCARD\r\nVERSION:3.0\r\nUID:{uid}\r\nFN:{name}\r\n{more}END:VCARD\r\n" for uid, name, more in (
    ("card-mira-0001", "Mira Falk", "TEL;TYPE=CELL:+41 79 555 01 01\r\nEMAIL;TYPE=HOME:Mira@example.org\r\n"), ("card-jonas-0001", "Jonas Brandt", "TEL;TYPE=WORK:044 555 02 02\r\nEMAIL;TYPE=WORK:jonas@example.org\r\n"),
    ("card-lena-0001", "Lena Ott", ""), ("card-lena-0002", "Lena Kern", ""), ("card-toni-0001", "Toni Sample", "EMAIL:toni@example.org\r\n")))


def event(uid, title, start, end, *more):
    when = (f"DTSTART;VALUE=DATE:{start}", f"DTEND;VALUE=DATE:{end}") if len(start) == 8 else (f"DTSTART;TZID={ZONE}:{start}", f"DTEND;TZID={ZONE}:{end}")
    return "\r\n".join(("BEGIN:VEVENT", f"UID:{uid}", f"SUMMARY:{title}", *when, *more, "END:VEVENT", ""))


SOON = f"{TODAY + dt.timedelta(days=2):%Y%m%d}"
EVENTS = "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//tests//\r\n" + "".join((
    event("ev-lunch-0001", "Lunch with Mira", f"{Y}0510T120000", f"{Y}0510T130000"),
    event("ev-plan-0001", "Planning", f"{Y}0512T090000", f"{Y}0512T100000", "ORGANIZER:mailto:toni@example.org", "ATTENDEE:mailto:Jonas@example.org"),
    event("ev-coffee-0001", "Coffee with Lena", f"{Y}0513T090000", f"{Y}0513T100000"),
    event("ev-born-0001", "Mira birthday", f"{Y}0514", f"{Y}0515"),
    event("ev-dinner-0001", "Dinner with Lena Ott and Toni", f"{Y}0515T190000", f"{Y}0515T210000"),
    event("ev-soon-0001", "Lunch with Jonas Brandt", f"{SOON}T120000", f"{SOON}T130000"))) + "END:VCALENDAR\r\n"

MONICA = {"mira": {"id": 1, "first_name": "Mira", "last_name": "Falk", "complete_name": "Mira Falk"}, "jonas": {"id": 2, "first_name": "Jonas", "last_name": "Brandt", "complete_name": "Jonas Brandt"},
          "bo": {"id": 3, "first_name": "Bo", "complete_name": "Bo", "is_partial": True}}
WROTE = [{"id": 1, "called_at": f"{Y}-05-12T00:00:00Z", "contact_called": False, "content": "About the boat", "contact": MONICA["mira"]}, {"id": 2, "called_at": f"{Y}-05-14T00:00:00Z", "contact_called": True, "content": "", "contact": MONICA["jonas"]}]
DID = [{"id": 1, "happened_at": f"{Y}-05-16T00:00:00Z", "summary": "Rowed across the lake", "attendees": {"contacts": [MONICA["mira"], MONICA["jonas"]]}}]

RECIPES = [{"id": "r1", "slug": "lentil-soup", "name": "Lentil soup", "description": "With lemon", "tags": [{"name": "Dinner"}], "lastMade": f"{Y}-05-10T17:00:00Z"}, {"id": "r2", "slug": "barley-bowl", "name": "Barley bowl", "description": "Good after soup", "tags": [], "lastMade": f"{Y}-02-01T17:00:00Z"},
           {"id": "r3", "slug": "plum-cake", "name": "Plum cake", "description": "For Sundays", "tags": [{"name": "Dessert"}]}]
REPOS = [{"full_name": "toni/kayak-log", "description": "Where the boat went", "owner": {"login": "toni"}, "updated_at": f"{Y}-06-01T10:00:00Z", "created_at": f"{P}-01-01T10:00:00Z"}, {"full_name": "toni/garden", "description": "Beds and a kayak rack", "owner": {"login": "toni"}, "updated_at": f"{Y}-05-01T10:00:00Z", "created_at": f"{P}-01-01T10:00:00Z"}]
DONE = {"completion_on": at(f"{Y}-05-10"), "progress": 1, "downloaded": 900, "uploaded": 100, "state": "stalledUP"}
TORRENTS = {"a" * 40: {"name": "tinylinux-12.iso", "size": 1000, "category": "systems", "tags": "arm, small", **DONE}, "b" * 40: {"name": "otherlinux.iso", "size": 3000, "category": "", "tags": "", **DONE, "completion_on": at(f"{Y}-03-02")},
            "c" * 40: {"name": "was-here-already.iso", "size": 500, "tags": "", **DONE, "downloaded": 0}}
PAPERS = [{"id": 41, "title": "Boat insurance", "created": f"{Y}-04-01", "added": f"{Y}-04-02T10:00:00Z", "correspondent": 1}, {"id": 42, "title": "Kayak receipt", "created": f"{Y}-05-09", "added": f"{Y}-05-10T10:00:00Z", "correspondent": None}]


def seen(kind, name, when, seconds, series=""):
    return {"Type": kind, "Name": name, "SeriesName": series, "RunTimeTicks": seconds * 10 ** 7, "UserData": {"LastPlayedDate": when}}


WATCHED = [seen("Movie", "Paper Moons", utc(f"{Y}-05-10", "21:00"), 5400), seen("Movie", "Quiet Field", utc(f"{Y}-05-10", "22:00"), 6000), seen("Episode", "One", utc(f"{Y}-05-11", "21:00"), 1800, "Harbour Lights"), seen("Episode", "Two", utc(f"{Y}-05-11", "22:00"), 1800, "Harbour Lights"),
           seen("Movie", "Older Film", utc(f"{P}-05-10", "21:00"), 60)]


# ------------------------------------------------------- the other apps

away, asked = set(), []  # the apps that answer 503; [(app, path, query or body)]
options = {"page": 1000, "login": b"Ok."}  # how many photos Immich gives at once, what qBittorrent says to a login


def moment(text):
    return dt.datetime.fromisoformat(text.replace("Z", "+00:00"))


def immich(path, q, body):
    if path == "timeline/buckets":
        return [{"timeBucket": f"{m}-01", "count": n} for m, n in Counter(a["localDateTime"][:7] for a in PHOTOS).items()]
    if path == "people":
        return {"people": [{"id": i, "name": n} for i, n in NAMES.items()], "hasNextPage": False}
    if path == "search/metadata":
        want, size = set(body.get("personIds") or []), min(body.get("size") or 250, options["page"])
        found = [a for a in PHOTOS if want <= {p["id"] for p in a["people"]} and ("takenAfter" not in body or moment(body["takenAfter"]) <= moment(a["fileCreatedAt"])) and ("takenBefore" not in body or moment(a["fileCreatedAt"]) <= moment(body["takenBefore"]))]
        page = body.get("page") or 1
        hide = {k for k, ask in (("people", "withPeople"), ("exifInfo", "withExif")) if not body.get(ask)}  # only when it's asked for, as Immich has it
        return {"assets": {"items": [{k: v for k, v in a.items() if k not in hide} for a in found[(page - 1) * size:page * size]], "nextPage": str(page + 1) if len(found) > page * size else None}}


def monica(path, q, body):
    lists = {"contacts": [c for c in MONICA.values() if q.get("query", "").casefold() in c["complete_name"].casefold()], "calls": WROTE, "activities": DID}
    if path in lists:  # one at a time, so there's more than one page
        page = int(q.get("page", 1))
        return {"data": lists[path][page - 1:page] if path != "contacts" else lists[path], "meta": {"current_page": page, "last_page": len(lists[path]) if path != "contacts" else 1}}
    parts = path.split("/")
    if len(parts) == 2 and parts[0] == "contacts":
        return {"data": next(c for c in MONICA.values() if str(c["id"]) == parts[1])}
    return {"data": [], "meta": {"last_page": 1}}


def mealie(path, q, body):
    return next((r for r in RECIPES if path == f"recipes/{r['slug']}"), {"items": RECIPES if path == "recipes" else []})


def gitea(path, q, body):
    return {"user": {"login": "toni", "full_name": "Toni Sample", "email": "toni@example.org"}, "user/emails": [], "user/starred": REPOS[1:], "repos/search": {"data": REPOS}, **{f"repos/{x['full_name']}": x for x in REPOS}}.get(path, [])


def qbittorrent(path, q, body):
    return {"auth/login": options["login"], "app/webapiVersion": b"2.11.0", "sync/maindata": {"torrents": TORRENTS, "tags": [], "categories": {}, "server_state": {}}}[path]


def paperless(path, q, body):
    if path == "correspondents/":
        return {"results": [{"id": 1, "name": "Lake Mutual"}]}
    if path != "documents/":
        return next(d for d in PAPERS if path == f"documents/{d['id']}/")
    if "query" in q:
        return {"results": [d for d in PAPERS if q["query"].casefold() in d["title"].casefold()][:int(q["page_size"])]}
    return {"results": [d for d in PAPERS if q["added__date__gte"] <= d["added"][:10] <= q["added__date__lte"]], "next": None}


def jellyfin(path, q, body):
    return {"Items": WATCHED}


APPS = {"immich": (immich, "api/"), "monica": (monica, "api/"), "mealie": (mealie, "api/"), "gitea": (gitea, "api/v1/"), "qbittorrent": (qbittorrent, "api/v2/"), "paperless": (paperless, "api/"), "jellyfin": (jellyfin, "")}


class Stand(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        app, path = url.path.lstrip("/").split("/", 1)
        answer, before = APPS[app]
        path, q = path.removeprefix(before), dict(urllib.parse.parse_qsl(url.query))
        raw = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        body = json.loads(raw) if raw[:1] == b"{" else {}
        asked.append((app, path, body or q))
        try:
            status, said = (503, None) if app in away else (200, answer(path, q, body))
        except (KeyError, StopIteration):  # it has no such thing
            status, said = 404, None
        said = said if isinstance(said, bytes) else json.dumps(said).encode()
        self.send_response(status)
        self.send_header("Content-Length", str(len(said)))
        self.end_headers()
        self.wfile.write(said)

    do_POST = do_GET

    def log_message(self, *_):
        pass


class Many(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 64


def serve(handler):
    server = Many(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    return server.server_address[1]


AT = f"http://127.0.0.1:{serve(Stand)}"
SETTINGS = {"IMMICH_URL": f"{AT}/immich", "IMMICH_API_KEY": "k", "MONICA_URL": f"{AT}/monica", "MEALIE_URL": f"{AT}/mealie", "MEALIE_TOKEN": "k", "GITEA_URL": f"{AT}/gitea", "GITEA_TOKEN": "k", "QBITTORRENT_URL": f"{AT}/qbittorrent", "QBITTORRENT_USER": "toni",
            "QBITTORRENT_PASSWORD": "k", "PAPERLESS_URL": f"{AT}/paperless", "PAPERLESS_TOKEN": "k", "JELLYFIN_URL": f"{AT}/jellyfin"}
os.environ.update(SETTINGS, ADLEROS_MODE="standalone", ADLEROS_ROOT="/nowhere", ADLEROS_REGISTRY="/nowhere", OS_DATA=str(DATA), ADLEROS_FILES=str(STORAGE), OS_PASSWORD="made up", OS_SESSION_SECRET="made up too", TZ=ZONE)
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "app"))

import routes  # noqa: E402, F401  (every address, as server.py has them)
from core import auth  # noqa: E402
from features import (calculations, caldav, calls, carddav, company, faces, house_days, inside, kept_counts, lookback, monica as monicas, news_local, people, places, torrents, trips, year, year_apps, years)  # noqa: E402
from features.books import BOOKS_STATE  # noqa: E402
from features.time_spent import opened as time_db  # noqa: E402
from features.videos import VIDEOS_KEY_FILE  # noqa: E402
from mcp import keys  # noqa: E402
from mcp.registry import APPS as MCP_APPS  # noqa: E402
from web.handler import Request  # noqa: E402


# --------------------------------------------------------------- adlerOS

class Quiet(Request):
    def log_message(self, *_):
        pass


PORT = serve(Quiet)


def forget_kept():
    """What adlerOS has in memory, so each test asks anew."""
    for kept in (lookback._kept, year._kept, years._kept, inside._lists, monicas._kept, keys._calls):
        kept.clear()
    people.forget()
    faces._people.update(at=0.0, all=[])
    caldav._caldav.update(key=None)
    carddav._carddav.update(key=None)
    torrents._kept.update({"for": None, "at": 0.0, "data": None})
    torrents._login.update({"for": None, "cookie": "", "api": (0,), "no": None, "why": ""})


def write(name, what):
    (DATA / name).write_text(json.dumps(what))


def start_over():
    """data/ and the storage as they are before each test: made once, then copied."""
    for top in (DATA, STORAGE):
        for f in top.iterdir():
            shutil.rmtree(f) if f.is_dir() else f.unlink()
    if not MADE.exists():
        fill()
        for top in (DATA, STORAGE):
            shutil.copytree(top, MADE / top.name)
        return
    for top in (DATA, STORAGE):
        for f in (MADE / top.name).iterdir():
            shutil.copytree(f, top / f.name) if f.is_dir() else shutil.copy2(f, top)


def fill():
    for folder in ("Contacts", "Calendars", "News", "Voice Memos"):
        (STORAGE / folder).mkdir()
    (STORAGE / "Contacts" / "people.vcf").write_text(CARDS, newline="")
    (STORAGE / "Calendars" / "home.ics").write_text(EVENTS, newline="")
    (STORAGE / "News" / "feeds.opml").write_text('<opml version="2.0"><body><outline title="Lake News" xmlUrl="https://news.example.org/feed"/></body></opml>')
    for name, day in (("Idea", f"{Y}-05-10"), ("Song", f"{Y}-09-01"), ("Old", f"{P}-09-01")):
        memo = STORAGE / "Voice Memos" / f"{name}.m4a"
        memo.write_bytes(b"x")
        os.utime(memo, (at(day), at(day)))
    write("contacts-monica.json", {"token": "k"})
    write(VIDEOS_KEY_FILE.name, {"token": "k", "user": "u1", "name": "toni"})
    write("mail.json", {"accounts": [{"id": "m1", "email": "toni@example.org", "name": "Home", "sender": "Toni Sample", "host": "mail.invalid", "port": 993, "user": "toni"}]})
    write("phone.json", {"at": 0, "data": None})
    write(BOOKS_STATE.name, {"a/Reed Boats - Ida Holm.epub": {"pct": 1, "at": at(f"{Y}-05-10")}, "a/Half Read - Ida Holm.epub": {"pct": 0.5, "at": at(f"{Y}-05-10")}})
    write("trips.json", {"trips": [{"id": "t1", "title": "Two lakes", "from": f"{Y}-05-09", "to": f"{Y}-05-11", "note": "Bring the red kayak", "list": [{"text": "Ferry tickets", "done": False}]}, {"id": "t2", "title": "Old town", "from": f"{P}-08-02", "to": f"{P}-08-02", "note": "", "list": []},
                                   {"id": "t3", "title": "Kayak course", "from": f"{Y}-03-03", "to": f"{Y}-03-03", "note": "", "list": []}], "no": []})
    with places.opened() as db:
        for n, name, hidden in ((1, "Boathouse", 0), (2, "Boat cellar", 1), (3, "Corner bakery", 0)):
            db.execute("INSERT INTO places VALUES (?, ?, '', 'Lucerne', 'Switzerland', ?)", (n, name, hidden))
            db.execute("INSERT INTO spots VALUES (?, ?, 47.0, 8.3)", (n, n))
            db.execute("INSERT INTO stays VALUES (?, ?, ?, 0)", (at(f"{Y}-05-10", f"1{n}:00"), at(f"{Y}-05-10", f"1{n}:30"), n))
        db.execute("INSERT INTO points VALUES (?, 47.0, 8.3, 5)", (at(f"{Y}-05-10"),))
    with time_db() as db:
        db.executemany("INSERT INTO spent VALUES (?, ?, ?, 'computer', ?, 1)", [(f"{Y}-05-10", 9, "files", 120), (f"{Y}-05-10", 10, "files", 60), (f"{Y}-06-01", 9, "luna", 300), (f"{P}-06-01", 9, "luna", 40)])
        db.executemany("INSERT INTO plays VALUES (?, ?, 20, ?, ?, ?, '', ?, ?)", [(1, f"{Y}-05-10", "podcast", "p1", "Episode 9", "Pond Talk", 600), (2, f"{Y}-05-10", "book", "b1", "Reed Boats", "", 1200), (3, f"{Y}-05-10", "song", "s1", "Oars", "", 200),
                       (4, f"{Y}-05-10", "channel", "c1", "Lake TV", "", 900), (5, f"{Y}-05-10", "video", "v1", "Quiet Field", "", 6000), (6, f"{Y}-05-10", "podcast", "p2", "Skipped", "", 20)])
    with calculations._kept as db:
        db.executemany("INSERT INTO made (id, at, day, hour, view, kind, text, said, value, kept) VALUES (?, ?, ?, 12, 'basic', 'sum', ?, '4', 4, ?)", [(f"calc{n:04d}", at(d), d, t, d) for n, (d, t) in enumerate(((f"{Y}-05-10", "2+2"), (f"{Y}-05-10", "2+2"), (f"{Y}-06-01", "1+3"), (f"{P}-06-01", "1+3")))])
    with house_days._kept as db:
        db.executemany("INSERT INTO did VALUES (?, ?, ?, ?, ?, ?)", [(f"{Y}-05-10", "light.desk", "Desk", "light", 4, 300), (f"{Y}-05-11", "cover.shed", "Shed", "door", 1, 60), (f"{P}-05-10", "light.desk", "Desk", "light", 2, 60)])
    with kept_counts._kept as db:
        db.executemany("INSERT INTO synced VALUES (?, 'Notes', 'AAAAAAA', ?, ?)", [(f"{Y}-05-10", 5, 2), (f"{P}-05-10", 1, 0)])
    feed = news_local.number_of("https://news.example.org/feed")
    for n, (day, read) in enumerate(((f"{Y}-05-10", 1), (f"{Y}-06-10", 1), (f"{Y}-06-11", 0), (f"{P}-06-10", 1))):
        news_local.sql("INSERT INTO entry (feed, guid, at, read) VALUES (?, ?, ?, ?)", feed, str(n), f"{day}T10:00:00Z", read)


def mailbox(account_id, first, last):
    """One account as Your Year counts it: (received, written, who to)."""
    return (10, 3, Counter({"mira@example.org": 3})) if first <= f"{Y}-05-10" <= last else (0, 0, Counter())


def card(name):
    """A contact's id in the address book."""
    return next(c["id"] for c in carddav.carddav_state()[1] if c["name"] == name)


def no_address_book():
    """Without one, Contacts has Monica's people."""
    shutil.rmtree(STORAGE / "Contacts")
    carddav._carddav.update(key=None)


def more_events(*events):
    """More in the calendar than there is."""
    file = STORAGE / "Calendars" / "home.ics"
    file.write_text(file.read_text().replace("END:VCALENDAR", "".join(events) + "END:VCALENDAR"), newline="")
    caldav._caldav.update(key=None)


@contextlib.contextmanager
def without(*settings):
    """As if these were never set up."""
    with mock.patch.dict(os.environ):
        for s in settings:
            del os.environ[s]
        yield


DIALLED = [{"at": at(f"{Y}-05-10", "09:00") * 1000 + 123, "number": "+41795550101", "name": "Mira F."}, {"at": at(f"{Y}-05-11", "18:00") * 1000, "number": "0315550909", "name": ""},
           {"at": at(f"{Y}-05-12", "10:00") * 1000, "number": "0795550101", "name": ""}, {"at": at(f"{P}-12-31", "23:30") * 1000, "number": "0795550101", "name": "Mira Falk"}]


class World(unittest.TestCase):
    """Every test starts with the same life, no app away, and nobody called yet."""
    maxDiff = None

    def setUp(self):
        away.clear()
        options.update(page=1000, login=b"Ok.")
        forget_kept()
        start_over()
        asked.clear()
        one = mock.patch.object(year_apps, "one_mailbox", mailbox)
        one.start()
        self.addCleanup(one.stop)

    def dialled(self):
        calls.keep(DIALLED)

    # Through the real request handler, logged in.
    def ask(self, method, path, body=None, headers=None, login=True, raw=None, **query):
        """(status, what it said); (0, None) when it hung up without an answer."""
        conn = http.client.HTTPConnection("127.0.0.1", PORT, timeout=30)
        sent = raw if raw is not None else None if body is None else json.dumps(body)
        try:
            conn.request(method, path + (f"?{urllib.parse.urlencode(query)}" if query else ""), sent, {**({"Cookie": f"homelab_session={auth.new_session(None)}"} if login else {}), **({"Content-Type": "application/json"} if sent is not None else {}), **(headers or {})})
            r = conn.getresponse()
            said = r.read()
        except (http.client.RemoteDisconnected, ConnectionResetError):
            return 0, None
        finally:
            conn.close()
        return r.status, json.loads(said) if said[:1] in (b"{", b"[") else said

    def get(self, path, **query):
        return self.ask("GET", path, **query)

    def post(self, path, body=None, **more):
        return self.ask("POST", path, body, **more)

    def mcp(self, method, params, apps=tuple(MCP_APPS), change=False):
        """What /mcp says to a key with these apps."""
        key = keys.make("Tests", list(apps), change, MCP_APPS)["key"]
        status, said = self.post("/mcp", {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, login=False, headers={"Authorization": f"Bearer {key}"})
        self.assertEqual(status, 200, said)
        return said

    def tool(self, name, apps=tuple(MCP_APPS), change=False, **given):
        """What an AI gets for a tool: its answer, or the text of what went wrong."""
        said = self.mcp("tools/call", {"name": name, "arguments": given}, apps, change)
        self.assertIn("result", said)
        content = said["result"]["content"]
        text = content[len(content) // 2]["text"]  # strangers' words have a line before and after them
        return text if said["result"]["isError"] else json.loads(text)
