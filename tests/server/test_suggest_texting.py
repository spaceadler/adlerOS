"""How much you texted, in the patterns: the days with more messages than usual,
with everybody and with one contact, next to how you were. And with these
columns too, noise gives no pattern."""
import random
import statistics
import unittest
from unittest import mock

from suggest_world import DAY, NOW, Life, kinds, on
from test_suggest_patterns import noise, some

from features import chats_sync, metrics, suggest_patterns as patterns, texting
from features.mood import FIRST

DAYS, PEOPLE = 364, 12


def wrote(chance, keep):
    """A year of messages with somebody: {day: how many}, from a few to hundreds."""
    much = chance.uniform(1, 4)
    return {i: max(1, round(chance.lognormvariate(much, 0.9))) for i in some(chance, chance.uniform(0.1, 0.8), keep)}


def columns(chance, keep, amounts):
    """What there is to compare in a made-up year: whether you were in touch with
    each of a dozen people, a few places and things, and with `amounts` how much
    you texted with them, as texted() has it."""
    people = [wrote(chance, keep) for _ in range(PEOPLE)]
    others = {f"person:{n}": (set(on), set(range(DAYS))) for n, on in enumerate(people)}
    others |= {f"o{n}": (some(chance, chance.uniform(0.1, 0.6), keep), None) for n in range(8)}
    if amounts:
        every = {i: sum(on.get(i, 0) for on in people) for i in range(DAYS)}
        for key, on in (("all", every), *enumerate(people)):
            usual = statistics.median([n for n in on.values() if n] or [0])
            others[f"texts:{key}"] = ({i for i, n in on.items() if n > usual}, set(range(DAYS)))
    return others


def rate(seed, keep, runs, amounts):
    """In how many random years there's a pattern, and in how many one about texting."""
    chance, found, texts = random.Random(seed), 0, 0
    for _ in range(runs):
        numbers = {n: noise(chance, keep) for n in ("mood", "energy")}
        got = patterns.beside(numbers, columns(chance, keep, amounts))
        found += bool(got)
        texts += any(p.other.startswith("texts:") for p in got)
    return found, texts


class Noise(unittest.TestCase):
    def test_random_years(self):
        """Sixty-six pairs each time, and still two or three years in a hundred,
        as it is without them (measured over a thousand years of each). The
        same seed always gives the same years."""
        self.assertLessEqual(rate(11, 0.0, 8, True)[0], 1)

    def test_habits_that_last_for_days(self):
        self.assertLessEqual(rate(12, 0.6, 8, True)[0], 1)


class Texted(Life):
    def setUp(self):
        super().setUp()
        chance = random.Random(8)
        self.much = {n for n in range(1, 120) if chance.random() < 0.4}
        self.entries = [{"day": on(-n), "values": [["mood", 3 + (n in self.much) + chance.gauss(0, 0.4)]]} for n in range(1, 120)]
        self.swap(patterns, "entries", lambda first, last, viewer: self.entries)
        self.swap(patterns, "trackers", lambda: [dict(FIRST["mood"])])
        self.swap(patterns, "listens", lambda *_: ([],))
        # A few messages every day, and many on some: in touch or not says nothing here.
        self.by = {self.mira: {on(-n): [20, 21] if n in self.much else [2, 1] for n in range(1, 130)}}
        self.asked = []
        self.swap(texting, "daily", lambda first, last: self.asked.append((first, last)) or self.by)
        self.reading = False
        self.swap(chats_sync, "reading", lambda: self.reading)

    def test_how_much_and_not_only_whether(self):
        one, = self.of("pattern")
        self.assertEqual(one.key.split(":")[0], "mood|texts")  # and the same days with Mira aren't said twice
        n = len(self.much)
        self.assertRegex(one.why, rf"^On days with more than 3 messages with (your contacts|Mira Falk) \({n} days\), Mood was 4\.\d on average\. On days without \({119 - n} days\), it was [23]\.\d\. They go together, and that says nothing about why\.$")
        self.assertNotIn("because", one.why)
        self.assertEqual(self.asked[-1], ((NOW.date() - patterns.YEAR * DAY).isoformat(), on(-1)))

    def test_with_one_person(self):
        chance = random.Random(3)
        self.by[self.jonas] = {on(-n): [round(chance.uniform(1, 200)), 0] for n in range(1, 130)}
        one, = self.of("pattern")
        self.assertEqual((one.key, one.person), (f"mood|texts:{self.mira}", self.mira))
        self.assertIn("more than 3 messages with Mira Falk", one.why)
        self.assertEqual(patterns.title(one.key), "Mood and messages with Mira Falk")
        self.assertEqual(patterns.title("mood|texts:all"), "Mood and messages with your contacts")
        self.assertEqual(patterns.title("mood|texts:gone"), "")

    def test_never_and_gone_are_in_neither(self):
        self.assertEqual(self.of("pattern", never=(self.mira,)), [])
        self.by[self.jonas] = {on(-n): [1, 0] for n in range(1, 130)}
        with mock.patch("features.suggest_facts.gone", lambda: {self.mira}):
            self.assertEqual(self.of("pattern"), [])

    def test_off_reads_nothing(self):
        metrics.keep({"mood-texting"})
        self.assertEqual(self.of("pattern"), [])
        metrics.keep({"texts"})
        self.assertEqual(self.of("pattern"), [])
        self.assertEqual(self.asked, [])
        metrics.keep({"mood"})
        with self.assertRaises(metrics.Off):
            self.of("pattern")

    def test_not_while_the_past_is_still_read(self):
        self.reading = True
        with self.assertRaises(kinds.Away):
            self.of("pattern")

    def test_too_few_days_with_many(self):
        self.by = {self.mira: {on(-n): [50, 50] if n < 13 else [1, 1] for n in range(1, 130)}}
        self.assertEqual(self.of("pattern"), [])


if __name__ == "__main__":
    unittest.main()
