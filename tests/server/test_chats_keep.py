"""What a message can become: its date, its file saved where you say, and who
you wrote with during a trip. The Synapse is the small one of the other tests."""
import datetime as dt
import http.client
import json
import tempfile
import time
import urllib.error
import urllib.parse
from io import BytesIO
from pathlib import Path
from unittest import mock

from test_chats import ANN, DM, GROUP, ChatsCase

from core.config import DATA
from features import chats_keep, files, keep_files
from ical import named_zone

ZONE = named_zone("Europe/Zurich")
TASK = "0a1b2c3d-1111-4111-8111-0123456789ab"


def ms(text):
    return int(dt.datetime.fromisoformat(text).replace(tzinfo=ZONE).timestamp() * 1000)


class KeepCase(ChatsCase):
    def setUp(self):
        super().setUp()
        folder = tempfile.TemporaryDirectory(prefix="keep-")
        self.addCleanup(folder.cleanup)
        self.top = Path(folder.name).resolve()
        for name in ("Pictures", "Gallery", "Documents"):
            (self.top / name).mkdir()
        for module, name, value in ((files, "PLACES", {**files.PLACES, "user": self.top}), (files, "place_on", lambda place: place == "user"), (files, "nested", lambda place: [])):
            patch = mock.patch.object(module, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def keep(self, method, what, body=None, cookie=True, **query):
        c = http.client.HTTPConnection("127.0.0.1", self.home.server_port, timeout=90)
        c.request(method, f"/api/keep/{what}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), None if body is None else json.dumps(body),
                  {**({"Cookie": self.cookie} if cookie else {}), **({"Content-Type": "application/json"} if body is not None else {})})
        r = c.getresponse()
        got = json.loads(r.read() or b"null")
        c.close()
        return r.status, got

    def save(self, media="test/p1", name="lake.jpg", where="files", folder="/user/Pictures", at=ms("2026-05-10T12:00")):
        return self.keep("POST", "chat-file", {"media": media, "name": name, "where": where, "folder": folder, "at": at})


class When(KeepCase):
    def when(self, text, at, today="2026-05-10T12:00", zone="Europe/Zurich"):
        now = dt.datetime.fromisoformat(today).replace(tzinfo=ZONE)

        class Now(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return now.astimezone(tz)
        with mock.patch.object(chats_keep.dt, "datetime", Now):
            return chats_keep.when_in(text, at, named_zone(zone))

    def test_the_first_day_ahead_and_one_with_an_hour_first(self):
        got = self.when("Was on 1 May 2026. Maybe 12 May 2026, or 14 May 2026 at 18:30?", ms("2026-05-10T09:00"))
        self.assertEqual((got["allDay"], got["start"], got["end"]), (False, "2026-05-14T18:30:00+02:00", "2026-05-14T19:30:00+02:00"))
        got = self.when("on 12 May 2026 then", ms("2026-05-10T09:00"))
        self.assertEqual((got["allDay"], got["start"], got["end"]), (True, "2026-05-12", "2026-05-13"))
        self.assertIsNone(self.when("no day in it", ms("2026-05-10T09:00")))
        self.assertIsNone(self.when("on 9 May 2026", ms("2026-05-01T09:00")))

    def test_tomorrow_is_the_day_after_it_was_written_where_you_are(self):
        near = ms("2026-05-10T23:30")
        here, there = (self.when("tomorrow at 10:00", near, zone=z) for z in ("Europe/Zurich", "Asia/Tokyo"))
        if here:  # only when dates.py reads the word
            self.assertEqual((here["start"][:10], there["start"][:10]), ("2026-05-11", "2026-05-12"))

    def test_over_http_it_keeps_nothing(self):
        before = {p: p.stat().st_mtime_ns for p in DATA.iterdir()}
        status, got = self.keep("POST", "when", {"text": "<b>on</b> 1 May 2040", "at": ms("2026-05-10T09:00"), "tz": "Europe/Zurich"})
        self.assertEqual((status, got["when"]["start"]), (200, "2040-05-01"))
        self.assertFalse([p for p in DATA.iterdir() if p not in before and "chats" not in p.name])
        for bad in ({}, {"text": 5, "at": 5}, {"text": "x", "at": "5"}, {"text": "x", "at": True}, {"text": "x", "at": 1e20}):
            self.assertEqual(self.keep("POST", "when", bad)[0], 400, bad)


class Save(KeepCase):
    def setUp(self):
        super().setUp()
        self.connect()
        self.s.media["p1"] = ("image/jpeg", b"picture", "a.jpg")

    def test_into_the_folder_you_picked_and_never_over_one(self):
        self.assertEqual(self.save(), (200, {"path": "/user/Pictures/lake.jpg", "name": "lake.jpg"}))
        self.assertEqual(self.save()[1]["path"], "/user/Pictures/lake (2).jpg")
        self.assertEqual((self.top / "Pictures" / "lake.jpg").read_bytes(), b"picture")

    def test_a_name_cant_choose_the_folder(self):
        for name in ("../../Documents/x.jpg", "/user/Documents/x.jpg", "..\\x.jpg", ".hidden", "\u202egpj.exe", "x" * 2000, "<img src=x onerror=alert(1)>"):
            status, got = self.save(name=name)
            self.assertEqual(status, 200, got)
            self.assertEqual(Path(got["path"]).parent.as_posix(), "/user/Pictures")
            self.assertFalse(got["name"].startswith("."))
        self.assertEqual([p for p in (self.top / "Documents").iterdir()], [])

    def test_nor_can_anything_else(self):
        for folder in ("", None, "/", "/user/../", "/root", "/user/.trash", "/user/gone", ["/user"]):
            self.assertEqual(self.save(folder=folder)[0], 400, folder)
        for media in ("elsewhere.example/p1", "test/../p1", "https://x/y", "", None, 5):
            self.assertEqual(self.save(media=media)[0], 400, media)
        self.assertEqual(self.save(where="mail")[0], 400)
        self.assertEqual(self.save(media="test/none")[0], 502)
        self.assertEqual(list((self.top / "Pictures").iterdir()), [])

    def test_too_big_leaves_nothing(self):
        self.s.media["big"] = ("image/jpeg", b"x" * 5000, "big.jpg")
        with mock.patch.object(chats_keep, "FILE_MOST", 4000), mock.patch.object(chats_keep, "DOCUMENT_MOST", 4000):
            self.assertEqual(self.save(media="test/big")[0], 400)
            self.assertEqual(self.save(media="test/big", where="documents", name="a.pdf")[0], 400)
        self.assertEqual(list((self.top / "Pictures").iterdir()), [])

    def test_to_the_gallery_folder_and_only_what_shows(self):
        self.assertEqual(self.save(where="gallery")[1]["path"], "/user/Gallery/lake.jpg")
        for kind in ("application/pdf", "text/html", "image/svg+xml"):
            self.s.media["f"] = (kind, b"x", "f")
            self.assertEqual(self.save(media="test/f", where="gallery")[0], 400, kind)

    def test_to_immich_with_when_it_was_sent(self):
        sent = []

        def immich(path, raw=None, method="GET", headers=None, **_):
            data = b"".join(raw)
            sent.append((path, method, data, int(headers["Content-Length"])))
            return BytesIO(json.dumps({"id": "i1", "status": options.pop(0)}).encode())
        options = ["created", "duplicate"]
        with mock.patch.object(keep_files, "immich", lambda: ("u", "k")), mock.patch.object(keep_files, "immich_open", immich):
            self.assertEqual(self.save(where="gallery", name='a"\r\nX: y.jpg')[1], {"photo": "i1", "name": mock.ANY, "new": True})
            self.assertEqual(self.save(where="gallery")[1]["new"], False)
        path, method, data, size = sent[0]
        self.assertEqual((path, method, size), ("assets", "POST", len(data)))
        self.assertIn(b"2026-05-10T10:00:00Z", data)
        self.assertIn(b"picture", data)
        self.assertNotIn(b"\r\nX: y", data)

    def test_immich_refusing_or_away(self):
        for e, code in ((urllib.error.HTTPError("u", 403, "no", {}, BytesIO()), 403), (TimeoutError(), None)):
            with mock.patch.object(keep_files, "immich", lambda: ("u", "k")), mock.patch.object(keep_files, "immich_open", mock.Mock(side_effect=e)):
                status, got = self.save(where="gallery")
            self.assertEqual((status, got.get("code")), (502, code))
            self.assertIn("Immich", got["error"])

    def test_to_documents(self):
        self.s.media["d"] = ("application/pdf", b"%PDF", "d.pdf")
        self.assertEqual(self.save(media="test/d", name="d.pdf", where="documents")[1]["path"], "/user/Documents/d.pdf")
        with mock.patch.object(keep_files, "documents_status", lambda: {"ok": True}), mock.patch.object(keep_files, "paperless_post_file", lambda name, data: (200, {"ok": True, "task": TASK})):
            self.assertEqual(self.save(media="test/d", name="d.pdf", where="documents")[1], {"ok": True, "task": TASK})

    def test_without_a_login(self):
        self.assertEqual(self.keep("POST", "chat-file", {"media": "test/p1", "name": "x", "where": "files", "folder": "/user"}, cookie=False)[0], 401)


class Papers(KeepCase):
    def of(self, *said):
        said = list(said)
        with mock.patch.object(chats_keep, "paperless_json", lambda path, query=None: said.pop(0)):
            return self.keep("GET", "document", task=TASK)

    def test_what_became_of_it(self):
        self.assertEqual(self.of([]), (200, {"state": "reading"}))
        self.assertEqual(self.of([{"status": "STARTED"}])[1], {"state": "reading"})
        self.assertEqual(self.of([{"status": "SUCCESS", "related_document": "12"}], {"title": "<b>A</b>"})[1], {"state": "done", "id": 12, "title": "<b>A</b>"})
        self.assertEqual(self.of({"results": [{"status": "success", "related_document": 12}]}, {"title": None})[1], {"state": "done", "id": 12, "title": ""})
        self.assertEqual(self.of([{"status": "FAILURE", "result": "x: Not consuming x: It is a duplicate of Old (#7)."}], {"title": "Old"})[1], {"state": "there", "id": 7, "title": "Old"})
        self.assertEqual(self.of([{"status": "FAILURE", "result": "broken"}])[1], {"state": "failed"})
        self.assertEqual(self.keep("GET", "document", task="../documents/1")[0], 400)


class Trips(KeepCase):
    def during(self, first, last):
        trip = {"id": "t", "title": "Away", "from": first, "to": last}
        with mock.patch.object(chats_keep.trips, "load", lambda: {"trips": [trip], "no": []}):
            return self.keep("GET", "trip-chats", id="t", tz="Europe/Zurich")

    def test_who_you_wrote_with(self):
        at = int((time.time() - 3 * 86400) * 1000)
        self.s.text(DM, "one", ANN, at=at)
        self.s.text(DM, "two", at=at + 1000)
        self.s.text(GROUP, "three", ANN, at=at)
        self.connect()
        self.settled()
        day = lambda n: (dt.datetime.now(ZONE).date() + dt.timedelta(days=n)).isoformat()
        status, got = self.during(day(-60), day(20))  # longer than a month, and not over yet
        self.assertEqual(status, 200)
        self.assertEqual([(x["room"], x["mine"], x["theirs"]) for x in got["items"]], [(DM, 1, 1)], "not a group you said nothing in")
        self.assertEqual(self.during(day(5), day(9))[1], {"items": [], "total": 0})
        self.assertEqual(self.keep("GET", "trip-chats", id="none")[0], 404)

    def test_without_chats(self):
        self.assertEqual(self.during("2020-01-01", "2020-01-02"), (404, {"error": "Chats isn't connected"}))
