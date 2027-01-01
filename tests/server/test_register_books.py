"""Books in the register."""
import json
import os
import time
import unittest
from unittest import mock

import world
from world import AT, BOOKS_STATE, HERE, STORAGE, World, Y, asked, at, away

import register
from features import books

APPS, DAY = ("books",), f"{Y}-05-10"
ONLINE = "44444444-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
NASTY = "'; DROP TABLE books;-- <b>x<b>.pdf"


class Books(World):
    def setUp(self):
        super().setUp()
        self.now = time.time()
        top = STORAGE / "Media" / "Books"
        top.mkdir(parents=True)
        for name in ("Reed Boats - Ida Holm.pdf", "Half Read - Ida Holm.pdf", NASTY):
            (top / name).write_bytes(b"x")
        BOOKS_STATE.write_text(json.dumps({"Reed Boats - Ida Holm.pdf": {"pct": 1, "at": self.now - 60}, "Half Read - Ida Holm.pdf": {"pct": 0.5, "at": at(DAY)}}))
        books._books_abs.update(at=0, items=None)
        self.addCleanup(books._books_abs.update, at=0, items=None)

    def test_the_folder(self):
        one, = register.find("half holm", HERE, apps=APPS)[0]["books"]
        self.assertEqual((one.kind, one.key, one.at, one.title, one.about, one.start), ("book", "Half Read - Ida Holm.pdf", {}, "Half Read", "Ida Holm", f"{DAY}T12:00:00+02:00"))
        self.assertEqual(register.get("book", one.key, HERE), one)
        self.assertIsNone(register.get("book", "../../News/feeds.opml", HERE))
        self.assertEqual(register.between(DAY, DAY, HERE, apps=APPS)[0]["books"], [one])
        odd, = register.find("drop table", HERE, apps=APPS)[0]["books"]
        self.assertEqual((odd.key, odd.start, odd.outside), (NASTY, "", True))

    def test_finished(self):
        ask = lambda since: register.lately(since, HERE, apps=APPS)[0]["books"]
        got = ask(self.now - 3600)
        self.assertEqual([(h.event, h.words) for h in got], [("finished", "You finished Reed Boats")])
        self.assertEqual((ask(self.now - 7200), ask(self.now - 30)), (got, []))

    def test_audiobookshelf_too_and_nothing_is_sent(self):
        book = {"id": ONLINE, "relPath": "Far.epub", "isFile": True, "size": 9, "addedAt": 1000, "media": {"metadata": {"title": "Far Shores", "authorName": "Lena Ott"}, "ebookFile": {"metadata": {"ext": ".epub", "filename": "Far.epub", "size": 9}}}}

        def audiobookshelf(path, q, body):
            return {"me": {"mediaProgress": [{"libraryItemId": ONLINE, "ebookProgress": 0.2, "lastUpdate": at(DAY, "18:00") * 1000}]}, "libraries": {"libraries": [{"id": "b", "mediaType": "book"}]}, "libraries/b/items": {"results": [book], "total": 1}}[path]
        books.BOOKS_ABS_PENDING.write_text(json.dumps({ONLINE: {"pct": 0.3}}))
        with mock.patch.dict(world.APPS, abs=(audiobookshelf, "api/")), mock.patch.dict(os.environ, ABS_URL=f"{AT}/abs", ABS_TOKEN="k"), mock.patch.object(books, "books_abs_flush") as sent:
            one, = register.find("far", HERE, apps=APPS)[0]["books"]
            self.assertEqual((one.key, one.about, one.start), (f"abs:{ONLINE}", "Lena Ott", f"{DAY}T18:00:00+02:00"))
            self.assertEqual({p for _, p, _ in asked}, {"me", "libraries", "libraries/b/items"})
            sent.assert_not_called()
            status, page = self.get("/api/books/list", fresh="1")
            self.assertEqual((status, page["online"], len(page["books"]), sent.call_count), (200, True, 4, 1))
            books._books_abs.update(at=0, items=None)
            away.add("abs")
            self.assertEqual(len(register.find("holm", HERE, apps=APPS)[0]["books"]), 2)  # the folder is still there

    def test_neither(self):
        with mock.patch.dict(os.environ, BOOKS_DIR="Nowhere"):
            self.assertEqual(register.find("x", HERE, apps=APPS), ({}, {"books": "not set up"}))


if __name__ == "__main__":
    unittest.main()
