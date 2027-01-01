"""Mail in the register, from a made-up mail server."""
import datetime as dt
import email.utils
import json
import re
import time
import unittest
from unittest import mock

from world import DATA, HERE, World, Y, at, card

import register
from features import mail, mail_find

HOSTILE = "x'); DROP TABLE mail;-- <script>alert(1)</script>"
SECRET = "the body nobody may see"


def letter(uid, sender, subject, when, message_id="", came=None, to="toni@example.org", folder="INBOX", flags=""):
    return {"uid": uid, "folder": folder, "flags": flags, "came": came or when, "date": when, "text": subject + sender + SECRET,
            "head": f"Subject: {subject}\r\nFrom: {sender}\r\nTo: {to}\r\nDate: {email.utils.formatdate(when, usegmt=True)}\r\n" + (f"Message-ID: {message_id}\r\n" if message_id else "") + "\r\n"}


class Server:
    """As much of IMAP as adlerOS asks for."""
    capabilities, literal = ("IMAP4REV1",), None

    def __init__(self, letters):
        self.letters, self.folder, self.asked = letters, None, []

    def list(self):
        return "OK", [b'(\\HasNoChildren) "/" "INBOX"', b'(\\Sent) "/" "Sent"', b'(\\Junk) "/" "Junk"']

    def select(self, name):
        self.folder = name.strip('"')
        return "OK", [b"1"]

    def response(self, what):
        return what, [b"9"]

    def noop(self):
        return "OK", [b""]

    def shutdown(self):
        pass

    def uid(self, what, *words):
        self.asked.append((what, *words))
        here = [m for m in self.letters if m["folder"] == self.folder]
        if what == "SEARCH":
            day = lambda text: dt.datetime.strptime(text, "%d-%b-%Y").replace(tzinfo=HERE).timestamp()
            for name, value in zip(words, words[1:]):
                value = value.strip('"')
                here = [m for m in here if {"TEXT": lambda: value.casefold() in m["text"].casefold(), "Message-ID": lambda: f"Message-ID: {value}\r\n" in m["head"], "SINCE": lambda: m["came"] >= day(value), "BEFORE": lambda: m["came"] < day(value),
                                            "SENTSINCE": lambda: m["date"] >= day(value), "SENTBEFORE": lambda: m["date"] < day(value)}.get(name, lambda: True)()]
            return "OK", [" ".join(str(m["uid"]) for m in here).encode()]
        assert "BODY.PEEK[HEADER.FIELDS" in words[1] and "BODY.PEEK[]" not in words[1]  # never the mail itself
        out = []
        for m in here:
            if str(m["uid"]) in words[0].split(","):
                came = f"{dt.datetime.fromtimestamp(m['came'], dt.timezone.utc):%d-%b-%Y %H:%M:%S} +0000"
                fields = re.search(r"BODY\.PEEK(\[HEADER\.FIELDS \([^)]*\)\])", words[1])[1]
                out += [(f'{m["uid"]} (UID {m["uid"]} FLAGS ({m["flags"]}) INTERNALDATE "{came}" BODY{fields} {{{len(m["head"])}}}'.encode(), m["head"].encode()), b")"]
        return "OK", out


class Dates(unittest.TestCase):
    def test_a_date_without_a_zone_is_utc(self):
        noon = int(dt.datetime(2025, 5, 10, 12, tzinfo=dt.timezone.utc).timestamp())
        for said in ("Sat, 10 May 2025 12:00:00 -0000", "Sat, 10 May 2025 12:00:00", "Sat, 10 May 2025 12:00:00 GMT", "Sat, 10 May 2025 14:00:00 +0200"):
            self.assertEqual(mail.when(said), noon, said)
        self.assertEqual([mail.when(x) for x in (None, "", "soon", "Sat, 99 May 2025 12:00:00 -0000")], [None] * 4)


class Mail(World):
    def setUp(self):
        super().setUp()
        self.now = int(time.time())
        self.server = Server([
            letter(1, "Mira <Mira@example.org>", "The boat", at(f"{Y}-05-10"), "<one@example.org>", flags="\\Seen"),
            letter(2, '"Mira Falk" <other@example.net>', HOSTILE, at(f"{Y}-05-10", "23:30"), "<two@example.org>"),
            letter(3, "Nobody <no@example.org>", "No ID", at(f"{Y}-05-10")),
            letter(4, "Jonas <jonas@example.org>", "Just now", self.now - 9999999, "<four@example.org>", came=self.now - 60),
            letter(5, "Jonas <jonas@example.org>", "From the future", self.now + 9999999, "<five@example.org>", came=self.now - 7200),
            letter(6, "adlerOS <toni@example.org>", "A task is due", self.now - 50, "<six@example.org>"),
            letter(7, "Toni Sample <toni@example.org>", "Re: The boat", at(f"{Y}-05-11"), "<seven@example.org>", to="mira@example.org", folder="Sent"),
            letter(8, "Spam <s@example.org>", "The boat is free", at(f"{Y}-05-10"), "<eight@example.org>", folder="Junk")])
        mail.forget("m1")
        p = mock.patch.object(mail, "log_in", lambda a: self.server)
        p.start()
        self.addCleanup(p.stop)
        self.addCleanup(mail.forget, "m1")

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("mail",))
        self.assertEqual(without, {})
        return got["mail"]

    def test_what_a_thing_says(self):
        a, b = self.ask("find", "boat")
        self.assertEqual((a.title, a.who, a.names, a.at, a.about), ("Re: The boat", (card("Mira Falk"),), (), {"folder": "Sent"}, "From Toni Sample"))
        self.assertEqual((b.kind, b.key, b.title, b.at, b.start, b.who, b.outside), ("mail", "m1|<one@example.org>", "The boat", {"folder": "INBOX"}, f"{Y}-05-10T12:00:00+02:00", (card("Mira Falk"),), True))
        self.assertEqual(register.get("mail", b.key, HERE), b)
        self.assertEqual([register.get("mail", k, HERE) for k in ("m1|<gone@example.org>", "m9|<one@example.org>", "m1", "", 'm1|" OR ALL')], [None] * 5)

    def test_a_senders_name_is_no_proof(self):
        got, = self.ask("find", "drop table")
        self.assertEqual((got.title, got.who, got.names, got.outside), (HOSTILE, (), ("Mira Falk",), True))

    def test_days(self):
        self.assertEqual([t.key[3:] for t in self.ask("between", f"{Y}-05-10", f"{Y}-05-10")], ["<two@example.org>", "<one@example.org>"])
        self.assertEqual(len(self.ask("between", f"{Y}-05-10", f"{Y}-05-11")), 3)

    def test_new_ones_by_when_they_came(self):
        got = self.ask("lately", self.now - 86400)
        self.assertEqual([(h.event, h.thing.title, h.at) for h in got], [("new", "From the future", self.now - 7200), ("new", "Just now", self.now - 60)])
        self.assertEqual([h.words for h in got][1], "From Jonas: Just now")
        self.server.letters[3]["flags"] = "\\Seen"
        self.assertEqual([h.id for h in got], [h.id for h in self.ask("lately", self.now - 86400)])
        self.assertEqual([h.thing.title for h in self.ask("lately", self.now - 3600)], ["Just now"])

    def test_not_a_question_for_each(self):
        self.server.letters = [letter(n, "Jonas <jonas@example.org>", f"Row {n}", at(f"{Y}-05-10"), f"<{n}@example.org>") for n in range(1, 41)]
        self.assertEqual(len(self.ask("find", "row")), 40)
        self.assertLessEqual(len(self.server.asked), 6)

    def test_never_whats_in_it(self):
        everything = [*self.ask("find", "boat"), *self.ask("find", SECRET), *self.ask("between", f"{Y}-01-01", f"{Y}-12-31"), *(h.thing for h in self.ask("lately", 0))]
        self.assertGreater(len(everything), 8)
        self.assertNotIn(SECRET, json.dumps([t.said() for t in everything]))
        self.assertTrue(all(t.outside for t in everything) and register.APPS["mail"].private)

    def test_an_id_with_strange_letters(self):
        """A Message-ID is plain letters: one that isn't can't be looked for, so that mail can't be linked."""
        self.server.letters[0]["head"] = self.server.letters[0]["head"].replace("<one@", "<\u00fcne@")
        self.assertEqual([mail_find.mail_id("m1", "INBOX", "9", uid) for uid in "123"], ["", "<two@example.org>", ""])
        self.assertEqual([t.title for t in self.ask("find", "boat")], ["Re: The boat"])

    def test_away(self):
        mail.forget("m1")
        with mock.patch.object(mail, "log_in", side_effect=OSError("away")):
            got, without = register.find("kayak", HERE, apps=("mail", "trips"))
            self.assertEqual((list(got), without), (["trips"], {"mail": "didn't answer"}))
            with self.assertRaises(OSError):
                register.get("mail", "m1|<one@example.org>", HERE)
        (DATA / "mail.json").unlink()
        self.assertEqual(register.find("kayak", HERE, apps=("mail",)), ({}, {"mail": "not set up"}))

    def test_a_refused_login_isnt_tried_again_by_itself(self):
        mail.forget("m1")
        with mock.patch.object(mail, "log_in", side_effect=mail.MailError("no", refused=True)) as tried, mock.patch.object(mail, "REFUSED_WAIT", 0):
            for _ in range(3):
                self.assertEqual(register.lately(0, HERE, apps=("mail",))[1], {"mail": "didn't answer"})
        self.assertEqual(tried.call_count, 1)

    def test_one_account_away_leaves_the_other(self):
        have = json.loads((DATA / "mail.json").read_text())["accounts"]
        (DATA / "mail.json").write_text(json.dumps({"accounts": [*have, {**have[0], "id": "m2", "email": "t@example.net"}]}))

        def log_in(a):
            if a["id"] == "m2":
                raise OSError("away")
            return self.server
        with mock.patch.object(mail, "log_in", log_in):
            self.assertEqual(len(self.ask("find", "boat")), 2)


if __name__ == "__main__":
    unittest.main()
