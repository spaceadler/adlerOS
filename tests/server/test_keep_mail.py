"""What an open mail offers, files saved where you say, and that every one of
these addresses is for the page alone. The mails are made up here."""
import json
from unittest import mock

from world import STORAGE, World, Y, away, card

from features import keep_files, leave, mail_keep
from features.links import link_add, load
from features.mail import MailError
from features.mail_message import Message
from routes import keep
from web import router

REF = {"account": "m1", "folder": "INBOX", "validity": "1", "uid": "5"}
FLIGHT = {"@context": "http://schema.org", "@type": "FlightReservation", "reservationNumber": "QX12", "reservationFor": {"@type": "Flight", "flightNumber": "77", "airline": {"name": "Paper Air", "iataCode": "PA"}, "departureAirport": {"name": "North"}, "arrivalAirport": {"name": "South"}, "departureTime": f"{Y}-05-09T08:00:00+02:00", "arrivalTime": f"{Y}-05-09T10:00:00+02:00"}}
HOTEL = {"@type": "LodgingReservation", "reservationNumber": 9, "checkinTime": f"{Y}-05-09T15:00:00", "checkoutTime": f"{Y}-05-11", "reservationFor": {"name": "Moon Inn", "address": {"streetAddress": "Long Lane 12", "postalCode": "8123", "addressLocality": "Newtown"}}}


def letter(body="", html="", sender="Mira Falk <mira@example.org>", subject="Hello", files=(), ident="<one@example.org>", date=f"Mon, 03 May {Y} 10:00:00 +0200"):
    head = f"From: {sender}\r\nTo: toni@example.org\r\nSubject: {subject}\r\nDate: {date}\r\n" + (f"Message-ID: {ident}\r\n" if ident else "") + "MIME-Version: 1.0\r\n"
    parts = [("text/html" if html else "text/plain", "", html or body)] + [("application/octet-stream", name, data) for name, data in files]
    return (head + 'Content-Type: multipart/mixed; boundary="B"\r\n\r\n' + "".join(f"--B\r\nContent-Type: {kind}; charset=utf-8\r\n" + (f'Content-Disposition: attachment; filename="{name}"\r\n' if name else "") + f"\r\n{data}\r\n" for kind, name, data in parts) + "--B--\r\n").encode()


def marked(*things):
    return "<html><p>Thank you</p>" + "".join(f'<script type="application/ld+json">{x if isinstance(x, str) else json.dumps(x)}</script>' for x in things) + "</html>"


class Mails(World):
    def offers(self, raw):
        with mock.patch.object(keep, "raw_message", lambda *_: raw):
            status, got = self.get("/api/keep/mail", **REF)
        self.assertEqual(status, 200, got)
        return got

    def test_who_wrote_it(self):
        self.assertEqual(self.offers(letter())["sender"], {"name": "Mira Falk", "first": "Mira", "last": "Falk", "email": "mira@example.org", "person": card("Mira Falk"), "known": "Mira Falk", "maybe": []})
        new = self.offers(letter(sender='"Stone, Ann Lee" <ann@example.net>'))["sender"]
        self.assertEqual((new["first"], new["last"], new["person"], new["maybe"]), ("Ann Lee", "Stone", None, []))
        like = self.offers(letter(sender="Mira Falk <other@example.net>"))["sender"]
        self.assertIsNone(like["person"], "a name is only ever a suggestion")
        self.assertEqual([m["id"] for m in like["maybe"]], [card("Mira Falk")])
        self.assertIsNone(self.offers(letter(sender="Toni <Toni@example.org>"))["sender"], "that's you")
        for odd in ("nobody", "<a b@example.org>", "A <a@example.org>, B <b@example.org>", '"x" <"><script>"@example.org>'):
            self.assertIsNone(self.offers(letter(sender=odd))["sender"], odd)
        self.assertEqual(self.offers(letter(sender="someone@example.net"))["sender"]["name"], "")

    def test_a_name_from_outside_is_only_words(self):
        who = self.offers(letter(sender='"<img src=x>\u202e Ann" <ann@example.net>'))["sender"]
        self.assertNotIn("\u202e", json.dumps(who, ensure_ascii=False))

    def test_certain_bookings_are_offered_to_the_trip_of_those_days(self):
        got = self.offers(letter(html=marked([FLIGHT], {"@graph": [HOTEL]})))
        self.assertEqual([(b["kind"], b["title"], b["number"], b["from"], b["to"], b["sure"]) for b in got["bookings"]],
                         [("flight", "Flight PA77, North to South", "QX12", f"{Y}-05-09", f"{Y}-05-09", True), ("hotel", "Moon Inn", "9", f"{Y}-05-09", f"{Y}-05-11", True)])
        self.assertEqual([[(t["id"], t["linked"]) for t in b["trips"]] for b in got["bookings"]], [[("t1", False)]] * 2)
        self.assertEqual(got["addresses"], ["Long Lane 12, 8123 Newtown"])
        self.assertEqual(load(), [], "nothing is linked by a mail")
        link_add({"kind": "mail", "key": "m1|<one@example.org>"}, {"kind": "trip", "key": "t1"})
        self.assertTrue(self.offers(letter(html=marked(FLIGHT)))["bookings"][0]["trips"][0]["linked"])

    def test_what_isnt_a_booking(self):
        gone = {**FLIGHT, "reservationStatus": "http://schema.org/ReservationCancelled"}
        late = {**FLIGHT, "reservationFor": {**FLIGHT["reservationFor"], "departureTime": "soon"}}
        deep = "[" * 5000 + "]" * 5000
        for html in (marked(gone), marked(late), marked("{not json"), marked(deep), marked({"@type": "Event", "startDate": f"{Y}-05-09"}), marked({"@type": ["x", 5]}), marked({"@type": "FlightReservation", "reservationFor": "x"})):
            self.assertEqual(self.offers(letter(html=html))["bookings"], [], html[:80])

    def test_a_booking_with_hostile_words(self):
        bad = {**HOTEL, "reservationFor": {"name": "<b>Inn</b>\u202e" + "x" * 5000, "address": "../../etc"}, "reservationNumber": {"name": ["x"]}}
        one, = self.offers(letter(html=marked(bad)))["bookings"]
        self.assertLessEqual(len(one["title"]), 120)
        self.assertNotIn("\u202e", one["title"])

    def test_words_alone_are_a_maybe(self):
        got = self.offers(letter(f"Your hotel reservation is confirmed for 10 May {Y}.", subject="Booking"))["bookings"]
        self.assertEqual([(b["sure"], b["kind"], b["from"], [t["id"] for t in b["trips"]]) for b in got], [(False, "hotel", f"{Y}-05-10", ["t1"])])
        self.assertIn(f"10 May {Y}", got[0]["words"])
        self.assertEqual(self.offers(letter(f"See you on 10 May {Y}"))["bookings"], [])

    def test_addresses(self):
        got = self.offers(letter("Come to\nKirchweg 4a\nDE-12345 Neustadt\n\nor 12 Old Mill Road, Newtown AB1 2CD.\nOn 12 May 2026, 1000 people came. Call 044 555 02 02"))
        self.assertEqual(got["addresses"], ["Kirchweg 4a, DE-12345 Neustadt", "12 Old Mill Road, Newtown AB1 2CD"])
        self.assertEqual(got["server"], "nominatim.openstreetmap.org")
        self.assertEqual(mail_keep.addresses_in("a 1 " * 20000), [])

    def test_opening_a_mail_asks_nothing_outside(self):
        with mock.patch.object(leave, "outside", mock.Mock(side_effect=AssertionError("asked"))) as outside:
            self.offers(letter(html=marked(HOTEL)))
            self.assertEqual(outside.call_count, 0)

    def test_an_address_is_looked_up_when_asked(self):
        with mock.patch.object(leave, "where_is", lambda text, near=None: (47.0, 8.0) if "Lane" in text else None):
            self.assertEqual(self.post("/api/keep/address", {"text": "Long Lane 12"}), (200, {"address": "Long Lane 12", "lat": 47.0, "lon": 8.0}))
            self.assertEqual(self.post("/api/keep/address", {"text": "Nowhere 12"})[1]["lat"], None)
        for bad in ("", "x", "https://example.org/a b", 5, None):
            self.assertEqual(self.post("/api/keep/address", {"text": bad})[0], 400, bad)
        with mock.patch.object(leave, "where_is", mock.Mock(side_effect=TimeoutError())):
            self.assertEqual(self.post("/api/keep/address", {"text": "Long Lane 12"}), (502, {"error": "The address server didn't answer."}))

    def test_bookings_for_a_trip(self):
        rows = [{"folder": "INBOX", "validity": "1", "uid": str(n), "subject": "s"} for n in range(3)]
        raws = {"0": letter(html=marked(HOTEL)), "1": letter(f"hotel reservation on 10 May {Y}"), "2": letter(html=marked({**FLIGHT, "reservationFor": {**FLIGHT["reservationFor"], "departureTime": "2001-01-01", "arrivalTime": ""}}))}
        with mock.patch.object(mail_keep, "find", lambda *_: rows), mock.patch.object(mail_keep, "raw_message", lambda a, f, v, uid: raws[uid]):
            status, got = self.post("/api/keep/trip-bookings", {"id": "t1"})
        self.assertEqual((status, [(m["uid"], m["bookings"][0]["title"], m["linked"]) for m in got["mails"]], got["away"]), (200, [("0", "Moon Inn", False)], []))
        with mock.patch.object(mail_keep, "find", mock.Mock(side_effect=MailError("no"))):
            self.assertEqual(self.post("/api/keep/trip-bookings", {"id": "t1"})[1]["away"], ["Home"])
        self.assertEqual(self.post("/api/keep/trip-bookings", {"id": "nope"})[0], 404)

    def test_a_mail_server_thats_away(self):
        with mock.patch.object(keep, "raw_message", mock.Mock(side_effect=MailError("The server didn't answer.", 502))):
            self.assertEqual(self.get("/api/keep/mail", **REF), (502, {"error": "The server didn't answer."}))


class Files(World):
    def setUp(self):
        super().setUp()
        (STORAGE / "Documents").mkdir()

    def test_an_attachment_in_documents_says_where(self):
        from features.mail_make import file_to_documents
        away.add("paperless")
        raw = letter("x", files=[("../../evil.pdf", "one"), ("note.exe", "x")])
        self.assertEqual(file_to_documents(Message(raw), "1"), (200, {"ok": True, "local": True, "name": "evil.pdf", "path": "/user/Documents/evil.pdf"}))
        self.assertEqual(file_to_documents(Message(raw), "1")[1]["path"], "/user/Documents/evil (2).pdf")
        self.assertEqual(file_to_documents(Message(raw), "2")[0], 400)
        self.assertEqual(sorted(f.name for f in (STORAGE / "Documents").iterdir()), ["evil (2).pdf", "evil.pdf"])

    def test_names_cant_be_folders(self):
        for given in ("../../a.txt", "/etc/passwd", "..", ".", "", ".bashrc", "a\x00b.txt", "a\u202egnp.exe", ".trash", "x" * 900 + ".txt", "é" * 300 + ".txt", "con/../x"):
            name = keep_files.plain_name(given, "text/plain")
            self.assertTrue(name and "/" not in name and not name.startswith(".") and len(name.encode()) <= 255 and name.isprintable(), (given, name))
        self.assertEqual(keep_files.plain_name("IMG_1", "image/jpeg"), "IMG_1.jpg")

    def test_only_into_your_own_folders(self):
        (STORAGE / ".trash").mkdir(exist_ok=True)
        (STORAGE / "out").symlink_to("/tmp")
        self.addCleanup((STORAGE / "out").unlink)
        (STORAGE / "file").write_text("x")
        for folder in ("/", "/root", "/user/../..", "/user/.trash", "/user/out", "/user/file", "/user/nowhere", "", None, 5, "/etc"):
            with self.assertRaises(ValueError, msg=folder):
                keep_files.put_into(folder, "a.txt", [b"x"], 10)

    def test_never_over_one_and_never_half(self):
        (STORAGE / "Documents" / "a.txt").write_text("mine")
        self.assertEqual(keep_files.put_into("/user/Documents", "a.txt", [b"new"], 10), "/user/Documents/a (2).txt")
        (STORAGE / "Documents" / "b.txt").symlink_to("/tmp/elsewhere")
        self.assertEqual(keep_files.put_into("/user/Documents", "b.txt", [b"new"], 10), "/user/Documents/b (2).txt")
        with self.assertRaises(ValueError):
            keep_files.put_into("/user/Documents", "c.txt", [b"x" * 6, b"x" * 6], 10)
        self.assertEqual((STORAGE / "Documents" / "a.txt").read_text(), "mine")
        self.assertFalse((STORAGE / "Documents" / "c.txt").exists())


class OnlyYou(World):
    def test_every_address_needs_your_login(self):
        mine = [(method, path) for method, path in router._routes if path.startswith("/api/keep/")]
        self.assertGreaterEqual(len(mine), 11)
        for method, path in mine:
            self.assertIn(self.ask(method, path + ("notes" if path.endswith("/") else ""), {} if method == "POST" else None, login=False)[0], (401, 403), path)

    def test_nor_can_a_tool_or_a_key(self):
        from mcp.ask import Asked
        for method, path in [(m, p) for m, p in router._routes if p.startswith("/api/keep/")]:
            self.assertFalse(Asked.logged_in(mock.Mock()), path)
        sent = []

        class Tool:
            rest, body, headers = "notes", {}, {}
            logged_in = Asked.logged_in

            def arg(self, *_):
                return ""

            def send_json(self, status, said):
                sent.append(status)
        for method, path in [(m, p) for m, p in router._routes if p.startswith("/api/keep/")]:
            router._routes[method, path].answer(Tool())
        self.assertEqual(set(sent), {403})


