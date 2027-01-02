"""Photos a jammed signal put somewhere else, and your own list of airports for it."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import world  # noqa: F401 (app/ on the path)
from features import shots

TOWN, AIRPORT = (10.0, 10.0), (20.0, 20.0)


def photo(id, at, spot):
    return (id, at, "2030-01-01", *spot)


class Jammed(unittest.TestCase):
    def setUp(self):
        self.file = Path(tempfile.mkdtemp()) / "jammed.json"
        patch = mock.patch.object(shots, "JAMMED", self.file)
        patch.start()
        self.addCleanup(patch.stop)
        # As often at one as at the other, so only the list tells which is wrong.
        self.rows = [photo("a", 1000, TOWN), photo("b", 1060, AIRPORT)]

    def test_one_at_an_airport_on_your_list_is_wrong_whichever_it_is(self):
        for spot, wrong in ((AIRPORT, "b"), (TOWN, "a")):
            self.file.write_text(json.dumps([spot]))
            self.assertEqual(shots.wrong_ones(self.rows), {wrong})

    def test_without_a_list_or_with_a_broken_one_the_other_rules_decide(self):
        self.assertEqual(shots.jammed(), [])
        self.assertEqual(len(shots.wrong_ones(self.rows)), 1)
        for text in ("", "{", "5", "[1, 2]", '[["x", 1]]', "null"):
            self.file.write_text(text)
            self.assertEqual(shots.jammed(), [], text)


if __name__ == "__main__":
    unittest.main()
