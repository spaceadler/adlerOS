"""Podcasts and audiobooks in the register."""
import os
import time
import unittest
import urllib.error
from unittest import mock

import world
from world import AT, HERE, STORAGE, World, Y, asked, at, away, time_db

import register
from features import podcasts_local

APPS, DAY = ("podcasts",), f"{Y}-05-10"
SHOW, BOOK, EBOOK = (f"{n * 8}-aaaa-4aaa-8aaa-aaaaaaaaaaaa" for n in "123")
NASTY = "'; DROP TABLE plays;--\n<script>x</script>"


class Podcasts(World):
    def setUp(self):
        super().setUp()
        now = time.time()
        self.now = now
        meta = lambda title, by: {"metadata": {"title": title, "authorName": by, "author": by}, "duration": 100}
        episodes = [{"id": "ep1", "libraryItemId": SHOW, "title": NASTY, "publishedAt": (now - 9000) * 1000, "addedAt": (now - 600) * 1000, "podcast": meta("Pond Talk", "")},
                    {"id": "ep2", "libraryItemId": SHOW, "title": "Old one", "publishedAt": (now - 90 * 86400) * 1000, "addedAt": (now - 500) * 1000, "podcast": meta("Pond Talk", "")}, {"title": "broken"}]
        self.progress = [{"libraryItemId": SHOW, "episodeId": "ep1", "startedAt": (now - 400) * 1000, "lastUpdate": (now - 300) * 1000, "currentTime": 5},
                         {"libraryItemId": BOOK, "startedAt": (at(DAY) - 50) * 1000, "finishedAt": (now - 200) * 1000, "isFinished": True, "lastUpdate": at(DAY) * 1000},
                         {"libraryItemId": EBOOK, "startedAt": (now - 100) * 1000, "lastUpdate": 0}, {"libraryItemId": SHOW, "episodeId": "ep7", "startedAt": (now - 90) * 1000, "finishedAt": (now - 90) * 1000, "isFinished": True}, None]

        def audiobookshelf(path, q, body):
            return {"libraries": {"libraries": [{"id": "p", "mediaType": "podcast"}, {"id": "b", "mediaType": "book"}]},
                    "libraries/p/items": {"results": [{"id": SHOW, "media": meta("Pond Talk", "Toni")}]},
                    "libraries/b/items": {"results": [{"id": BOOK, "media": meta("Reed Boats", "Ida Holm")}, {"id": EBOOK, "media": {"metadata": {"title": "Only an ebook"}}}]},
                    "libraries/p/recent-episodes": {"episodes": episodes}, "me": {"mediaProgress": [p for p in self.progress if p]},
                    f"items/{SHOW}": {"id": SHOW, "mediaType": "podcast", "media": {**meta("Pond Talk", "Toni"), "episodes": episodes[:2]}}, f"items/{BOOK}": {"id": BOOK, "mediaType": "book", "media": meta("Reed Boats", "Ida Holm")}}[path]
        for patch in (mock.patch.dict(world.APPS, abs=(audiobookshelf, "api/")), mock.patch.dict(os.environ, ABS_URL=f"{AT}/abs", ABS_TOKEN="k")):
            patch.start()
            self.addCleanup(patch.stop)
        with time_db() as db:
            db.execute("INSERT INTO plays VALUES (?, ?, 20, 'podcast', ?, 'Long ago', 'Toni', 'Pond Talk', 600)", (at(DAY, "20:00"), DAY, f"{SHOW}/ep5"))
        podcasts_local._pods.update(items=None, files={}, at=0)

    def test_find_and_get(self):
        find = lambda w: [(t.kind, t.key, t.at) for t in register.find(w, HERE, apps=APPS)[0]["podcasts"]]
        self.assertEqual(find("reed"), [("audiobook", BOOK, {})])
        self.assertEqual(find("drop table"), [("episode", f"{SHOW}|ep1", {"show": SHOW})])
        self.assertEqual(find("long ago"), [("episode", f"{SHOW}|ep5", {"show": SHOW})])  # not among the newest, but it played here
        self.assertEqual(find("only an ebook"), [])
        asked.clear()
        find("pond")
        self.assertEqual(asked, [])  # kept while you type
        one = register.get("episode", f"{SHOW}|ep1", HERE)
        self.assertEqual((one.title, one.about, one.outside), (" ".join(NASTY.split()), "Pond Talk", True))
        self.assertEqual(register.get("audiobook", BOOK, HERE).start[:10], DAY)
        for kind, key in (("episode", f"{SHOW}|ep9"), ("audiobook", SHOW), ("episode", "../me|1")):
            self.assertIsNone(register.get(kind, key, HERE))

    def test_what_you_listened_to(self):
        got = register.between(DAY, DAY, HERE, apps=APPS)[0]["podcasts"]
        self.assertEqual([(t.title, t.start[11:16]) for t in got], [("Reed Boats", "12:00"), ("Long ago", "20:00")])

    def test_lately(self):
        ask = lambda since: register.lately(since, HERE, apps=APPS)[0]["podcasts"]
        got = ask(self.now - 3600)
        self.assertEqual([(h.event, h.thing.key) for h in got], [("new", f"{SHOW}|ep1"), ("started", f"{SHOW}|ep1"), ("finished", BOOK), ("finished", f"{SHOW}|ep7")])
        self.assertEqual(ask(self.now - 7200), got)
        self.assertEqual(ask(self.now - 250), got[2:])
        self.assertTrue(all(h.thing.outside for h in got))

    def test_away(self):
        away.add("abs")
        self.assertEqual(register.find("x", HERE, apps=APPS), ({}, {"podcasts": "didn't answer"}))
        with self.assertRaises(urllib.error.HTTPError):
            register.get("audiobook", BOOK, HERE)

    def test_the_folders_without_it(self):
        with mock.patch.dict(os.environ, ABS_TOKEN=""):
            self.assertEqual(register.find("x", HERE, apps=APPS)[1], {"podcasts": "not set up"})
            show = STORAGE / "Media" / "Podcasts" / "Pond Talk"
            show.mkdir(parents=True)
            (show / "01 - Frogs.mp3").write_bytes(b"x")
            podcasts_local._pods.update(items=None, at=0)
            one, = register.find("frogs", HERE, apps=APPS)[0]["podcasts"]
            self.assertEqual((one.key, one.title), ("Media/Podcasts/Pond Talk|01 - Frogs.mp3", "Frogs"))
            podcasts_local.pods_progress_set(one.key, t=0, d=10, done=True)
            got = register.lately(self.now - 60, HERE, apps=APPS)[0]["podcasts"]
            self.assertEqual([h.event for h in got], ["new", "finished"])
            self.assertEqual(register.get("episode", one.key, HERE).start[:4], str(Y + 1))


if __name__ == "__main__":
    unittest.main()
