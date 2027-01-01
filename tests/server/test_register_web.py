"""Web's favourites in the register."""
import unittest

from world import HERE, World, write

import register
from features import websearch

HOSTILE = "x'); DROP TABLE web;-- <script>alert(1)</script>"


class Web(World):
    def setUp(self):
        super().setUp()
        write(websearch.KEPT.name, {"favourites": [{"url": "https://lake.example.org/a?b=1", "title": "Lake levels"}, {"url": "https://x.example.org/", "title": HOSTILE}, {"url": 5, "title": "example"}], "recent": [{"q": "a private search", "kind": "web"}]})

    def look(self, words):
        got, without = register.find(words, HERE, apps=("web",))
        self.assertEqual(without, {})
        return got["web"]

    def test_favourites(self):
        got, = self.look("lake")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.outside), ("page", "https://lake.example.org/a?b=1", "Lake levels", {}, True))
        self.assertEqual(register.get("page", got.key, HERE), got)
        self.assertEqual([t.title for t in self.look("drop table")], [HOSTILE])
        self.assertEqual(self.look("private"), [])

    def test_any_other_page_is_its_address(self):
        got = register.get("page", "https://other.example.org/", HERE)
        self.assertEqual((got.title, got.outside), ("https://other.example.org/", True))
        self.assertEqual([register.get("page", k, HERE) for k in ("javascript:alert(1)", "file:///etc/passwd", "x", "")], [None] * 4)

    def test_a_broken_one_leaves_the_others(self):
        self.assertEqual(len(self.look("example")), 2)


if __name__ == "__main__":
    unittest.main()
