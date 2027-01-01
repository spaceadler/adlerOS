"""News in the register, with adlerOS's own fetching and with Miniflux."""
import json
import os
import time
import unittest
from unittest import mock

import world
from world import AT, DATA, HERE, STORAGE, World, Y, away, news_local

import register

APPS, DAY = ("news",), f"{Y}-05-10"
NASTY = "'; DROP TABLE entry;--\n<script>x</script>"


def iso(at):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(at))


class News(World):
    def setUp(self):
        super().setUp()
        self.now = time.time()
        self.hour = self.now // 3600 * 3600

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=APPS)
        self.assertEqual(without, {})
        return got["news"]

    def test_its_own(self):
        number = news_local.number_of("https://news.example.org/feed")
        put = lambda guid, title, when, **more: news_local.sql("INSERT INTO entry (feed, guid, title, url, at, plain, seen, starred) VALUES (?, ?, ?, ?, ?, '', 5, ?)", number, guid, title, "https://news.example.org/a", when, more.get("starred", 0))
        news_local.sql("DELETE FROM entry")
        put("n1", NASTY, f"{DAY}T21:30:00Z", starred=1)
        put("n2", "Next day there", f"{DAY}T22:30:00Z")
        put("n3", "Two hours ago", iso(self.hour - 3600 - 60))
        put("n4", "Two hours ago as well", iso(self.hour - 3600 - 120))
        put("n5", "Just now", iso(self.now - 1))
        one, = self.ask("find", "drop table")
        self.assertEqual((one.kind, one.at, one.title, one.start, one.about, one.outside), ("article", {"url": "https://news.example.org/a"}, " ".join(NASTY.split()), f"{DAY}T23:30:00+02:00", "Lake News", True))
        self.assertEqual(register.get("article", one.key, HERE), one)
        feed = self.ask("find", "lake")[0]
        self.assertEqual((feed.kind, feed.key, feed.title), ("feed", str(number), "Lake News"))
        self.assertEqual(register.get("feed", feed.key, HERE), feed)
        for kind, key in (("article", "99999"), ("article", "1 OR 1=1"), ("feed", "1")):
            self.assertIsNone(register.get(kind, key, HERE))
        self.assertEqual(self.ask("between", DAY, DAY)[0], one)
        self.assertEqual([len(self.ask("between", DAY, z)) for z in (DAY, f"{Y}-05-11")], [1, 2])
        new, = self.ask("lately", self.now - 86400)
        self.assertEqual((new.event, new.at, new.words, new.thing), ("new", self.hour, "2 new articles in Lake News", feed))
        self.assertEqual(self.ask("lately", self.hour - 1), [new])
        self.assertEqual(self.ask("lately", self.hour), [])

    def test_a_feed_that_stopped(self):
        number = news_local.number_of("https://news.example.org/feed")
        for errors, told in ((2, 0), (3, 1), (4, 0)):
            news_local.sql("INSERT OR REPLACE INTO feed (id, errors, error, due) VALUES (?, ?, 'It says <b>404</b>', ?)", number, errors, self.now - 60 + 4 * 3600)
            got = self.ask("lately", self.now - 3600)
            self.assertEqual([h.words for h in got], ["Lake News stopped working: It says <b>404</b>"] * told)
            self.assertEqual(got, self.ask("lately", self.now - 7200))
        self.assertTrue(all(h.thing.outside for h in got))

    def test_miniflux(self):
        entry = lambda n, title, published, created, **more: {"id": n, "feed_id": 4, "title": title, "url": "x" * 2000, "published_at": iso(published), "created_at": iso(created), "status": "unread", "feed": {"title": "Pond Post"}, **more}
        entries = [entry(12, "B", self.hour - 9000, self.hour - 50), entry(11, "A", self.hour - 9999, self.hour - 60), entry(10, "From before you followed", self.hour - 90 * 86400, self.hour - 60),
                   entry(9, "Gone", self.hour - 50, self.hour - 50, status="removed"), {"id": 8}]
        feeds = [{"id": 4, "title": "Pond Post", "parsing_error_count": 0, "category": {"title": "Water"}}, {"id": 5, "title": "Broken", "parsing_error_count": 1, "parsing_error_message": "no", "checked_at": iso(self.now - 30)},
                 {"id": 6, "title": "Long broken", "parsing_error_count": 9, "checked_at": iso(self.now - 30)}]

        def miniflux(path, q, body):
            return feeds if path == "feeds" else entries[1] if path == "entries/11" else {"total": 5, "entries": entries}
        (DATA / "news-miniflux.json").write_text(json.dumps({"token": "k"}))
        with mock.patch.dict(world.APPS, miniflux=(miniflux, "v1/")), mock.patch.dict(os.environ, MINIFLUX_URL=f"{AT}/miniflux"):
            got = self.ask("lately", self.now - 7200)
            self.assertEqual(sorted((h.event, h.words) for h in got), [("new", "2 new articles in Pond Post"), ("stopped", "Broken stopped working: no")])
            self.assertEqual(self.ask("lately", self.now - 9000), got)
            self.assertEqual([t.key for t in self.ask("find", "b")], ["5", "6", "12", "11", "10"])
            self.assertEqual((register.get("article", "11", HERE).title, register.get("article", "11", HERE).at), ("A", {}))
            away.add("miniflux")
            self.assertEqual(register.find("x", HERE, apps=APPS), ({}, {"news": "didn't answer"}))

    def test_a_list_that_cant_be_read(self):
        (STORAGE / "News" / "feeds.opml").write_text("<opml><body>")
        self.assertEqual(register.find("x", HERE, apps=APPS), ({}, {"news": "didn't answer"}))


if __name__ == "__main__":
    unittest.main()
