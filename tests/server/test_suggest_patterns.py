"""Patterns: a real one is found, and noise gives none, however many pairs there are."""
import datetime as dt
import random
import unittest
from unittest import mock

from suggest_world import DAY, EVIL, HOME, Life, Place, Thing, kinds, on

from features import suggest_patterns as patterns
from features.mood import FIRST

DAYS = 364


def noise(chance, keep=0.0):
    """A year of numbers; keep: how much of each day's is still there the next."""
    n, out = 0.0, {}
    for i in range(DAYS):
        n = keep * n + chance.gauss(0, 1)
        out[i] = 3 + n
    return out


def some(chance, share, keep=0.0):
    """Days with something: each by itself, or in stretches."""
    out, is_on = set(), False
    for i in range(DAYS):
        if chance.random() >= keep:
            is_on = chance.random() < share
        if is_on:
            out.add(i)
    return out


class Noise(unittest.TestCase):
    def found(self, seed, keep, runs=30, many=12):
        """In how many random years there's a pattern."""
        chance, false = random.Random(seed), 0
        for _ in range(runs):
            numbers = {n: noise(chance, keep) for n in ("mood", "energy")}
            others = {f"o{n}": (some(chance, chance.uniform(0.1, 0.6), keep), None) for n in range(many)}
            false += bool(patterns.beside(numbers, others))
        return false

    def test_thirty_random_years(self):
        """Two dozen pairs each time. About one year in fifty may show something; the
        same seed always gives the same years."""
        self.assertLessEqual(self.found(1, 0.0), 2)

    def test_moods_that_last_for_days(self):
        self.assertLessEqual(self.found(2, 0.6), 3)

    def test_without_the_guard_there_would_be_many(self):
        with mock.patch.object(patterns, "AS_STRONG", patterns.SHUFFLES), mock.patch.object(patterns, "WORTH", 0):
            self.assertGreater(self.found(1, 0.0, 10), 7)


class Real(unittest.TestCase):
    def setUp(self):
        self.chance = random.Random(5)
        self.numbers = {"mood": noise(self.chance, 0.3), "energy": noise(self.chance)}
        self.others = {f"o{n}": (some(self.chance, 0.3), None) for n in range(20)}

    def test_found(self):
        for i in self.others["o3"][0]:
            self.numbers["mood"][i] += 1
        one, = patterns.beside(self.numbers, self.others)
        self.assertEqual((one.one, one.other, one.with_it, one.with_it + one.without), ("mood", "o3", len(self.others["o3"][0]), DAYS))
        self.assertGreater(one.here, one.there + 0.5)

    def test_fourteen_days_on_each_side(self):
        for n, much in ((13, 0), (14, 1)):
            days = set(range(5, 5 + 20 * n, 20))
            numbers = {"mood": {i: v / 4 + (3 if i in days else 0) for i, v in noise(random.Random(3)).items()}}
            self.assertEqual(len(patterns.beside(numbers, {"o": (days, None)})), much, n)
            self.assertEqual(len(patterns.beside(numbers, {"o": (set(range(DAYS)) - days, None)})), much, n)

    def test_a_good_summer_isnt_put_down_to_it(self):
        summer = {i for i in range(150, 240)}
        numbers = {"mood": {i: v + (2 if i in summer else 0) for i, v in noise(random.Random(4)).items()}}
        self.assertEqual(patterns.beside(numbers, {"ice cream": ({i for i in summer if self.chance.random() < 0.6}, None)}), [])

    def test_only_half_of_the_time(self):
        for i in self.others["o3"][0]:
            self.numbers["mood"][i] += 2.5 if i < DAYS / 2 else -0.8
        self.assertNotIn("o3", [p.other for p in patterns.beside(self.numbers, self.others)])

    def test_nothing_moves_or_nothing_there(self):
        self.assertEqual(patterns.beside({"mood": {i: 3.0 for i in range(DAYS)}}, self.others), [])
        self.assertEqual(patterns.beside({}, {}), [])
        self.assertEqual(patterns.beside({"mood": {1: 2.0}}, {"o": (set(), set())}), [])


class Kind(Life):
    """From what was kept to the sentence."""

    def setUp(self):
        super().setUp()
        chance = random.Random(8)
        self.ran = {n for n in range(1, 120) if chance.random() < 0.4}
        self.entries = [{"day": on(-n), "values": [["mood", 3 + (n in self.ran) + chance.gauss(0, 0.4)], *([["exercise", 1800]] if n in self.ran else [])]} for n in range(1, 120)]
        self.swap(patterns, "entries", lambda first, last, viewer: [e for e in self.entries if first <= e["day"] <= last])
        self.kept = [dict(FIRST["mood"]), dict(FIRST["exercise"])]
        self.swap(patterns, "trackers", lambda: self.kept)
        self.songs = []
        self.swap(patterns, "listens", lambda *_: (self.songs,))

    def test_the_sentence(self):
        one, = self.of("pattern")
        n = len(self.ran)
        self.assertEqual((one.key, one.what, one.do), ("mood|exercise", "Mood and Exercise", "mood"))
        self.assertRegex(one.why, rf"^On days with Exercise \({n} days\), Mood was 4\.\d on average\. On days without \({119 - n} days\), it was [23]\.\d\. They go together, and that says nothing about why\.$")
        self.assertNotIn("because", one.why)

    def test_only_on_the_page(self):
        k = kinds.KINDS["pattern"]
        self.assertTrue(k.page_only and k.private)
        self.assertEqual(sum(k.page_only for k in kinds.KINDS.values()), 1)

    def test_too_few_days(self):
        self.entries = self.entries[:60]
        self.assertEqual(self.of("pattern"), [])

    def test_a_person_and_a_place(self):
        for e in self.entries:
            e["values"] = e["values"][:1]
        self.things["places"] = [Thing("place", "9" if n in self.ran else "1", EVIL, start=on(-n, "12:00"), where=(Place("x", "9", *HOME),), about="Bern, Switzerland") for n in range(1, 364)]
        one, = self.of("pattern")
        self.assertIn(one.key, ("mood|place:9", "mood|place:1"))  # there or at home: one of the two
        self.assertIn(EVIL.split("\u202e")[0], one.why)
        self.things["places"] = []
        self.chat(*self.ran)
        one, = self.of("pattern")
        self.assertEqual((one.key, one.person), (f"mood|person:{self.mira}", self.mira))
        self.assertIn("On days with Mira Falk (in touch, or together)", one.why)
        self.assertEqual(self.of("pattern", never=(self.mira,)), [])

    def test_music(self):
        for e in self.entries:
            e["values"] = e["values"][:1]
        self.songs = [{"at": (self.now - n * DAY).timestamp(), "seconds": 6000 if n in self.ran else 600} for n in range(1, 120)]
        one, = self.of("pattern")
        self.assertEqual(one.key, "mood|music:much")
        self.assertIn("On days with more than 10 minutes of music", one.why)

    def test_away_gives_nothing(self):
        for what, error in ((LookupError("x"), kinds.NotThere), (OSError("x"), kinds.Away)):
            with mock.patch.object(patterns, "entries", side_effect=what), self.assertRaises(error):
                self.of("pattern")
        with self.assertRaises(kinds.Away):
            self.of("pattern", away=("chats",))

    def test_by_the_days_here(self):
        """Late in the evening is still that day, in your zone."""
        late = dt.datetime.fromisoformat(f"{on(-3)}T23:59:00+02:00")
        self.assertEqual(late.astimezone(self.now.tzinfo).date().isoformat(), on(-3))

    def test_its_name_when_its_said_no_to(self):
        self.assertEqual((patterns.title("mood|exercise"), patterns.title(f"mood|person:{self.mira}"), patterns.title("mood|gone")), ("Mood and Exercise", "Mood and Mira Falk", ""))


if __name__ == "__main__":
    unittest.main()
