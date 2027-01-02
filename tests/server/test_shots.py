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

    def test_a_known_airport_is_wrong_without_a_list(self):
        for known in shots.KNOWN:
            self.assertEqual(shots.wrong_ones([photo("a", 1000, TOWN), photo("b", 1060, known)]), {"b"})
            self.assertEqual(shots.wrong_ones([photo("b", 1000, known), photo("a", 1060, TOWN)]), {"b"})

    def test_one_at_a_known_airport_stays_when_nothing_contradicts_it(self):
        self.assertEqual(shots.wrong_ones([photo("a", 1000, TOWN), photo("b", 1000 + 86400, shots.KNOWN[0])]), set())

    def test_who_lives_near_a_known_airport_keeps_their_photos(self):
        home = [(f"h{n}", n * 86400, f"day {n}", *shots.KNOWN[0]) for n in range(shots.OFTEN)]
        end = home[-1][1]
        self.assertEqual(shots.wrong_ones([*home, photo("b", end + 60, TOWN)]), {"b"})
        self.file.write_text(json.dumps([shots.KNOWN[0]]))  # unless they say so themselves
        self.assertNotIn("b", shots.wrong_ones([*home, photo("b", end + 60, TOWN)]))

    def test_each_known_airport_is_there_once_and_on_the_earth(self):
        for n, (lat, lon) in enumerate(shots.KNOWN):
            self.assertTrue(-90 < lat < 90 and -180 < lon < 180)
            self.assertFalse([k for k in shots.KNOWN[n + 1:] if shots.metres(k, (lat, lon)) < 5000])


if __name__ == "__main__":
    unittest.main()
