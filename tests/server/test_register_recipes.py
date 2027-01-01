"""Recipes and the meals you planned, in the register."""
import unittest
from unittest import mock

from world import APPS, HERE, RECIPES, World, Y, asked, away, without

import register

HOSTILE = "x'); DROP TABLE recipes;-- <script>alert(1)</script>"
ALL = [*RECIPES, {"id": "r4", "slug": "odd-one", "name": HOSTILE, "orgURL": "https://food.example.org/odd"}, {"id": "r5", "slug": None, "name": "No address"}]
PLAN = [{"id": 7, "date": f"{Y}-05-10", "entryType": "dinner", "recipe": ALL[0]}, {"id": 8, "date": f"{Y}-05-11", "entryType": "lunch", "title": "Leftovers", "recipe": None},
        {"id": 9, "date": f"{Y}-05-11", "entryType": "dinner", "recipe": ALL[3]}, {"id": 10, "date": "soon", "title": "Broken"}]


def mealie(path, q, body):
    if path == "recipes":
        return {"items": ALL}
    if path == "households/mealplans":
        return {"items": [p for p in PLAN if p["date"] == "soon" or q["start_date"] <= p["date"] <= q["end_date"]]}
    return next(x for where, rows, k in (("recipes/", ALL, "slug"), ("households/mealplans/", PLAN, "id")) for x in rows if path == f"{where}{x[k]}")


class Recipes(World):
    def setUp(self):
        super().setUp()
        p = mock.patch.dict(APPS, mealie=(mealie, "api/"))
        p.start()
        self.addCleanup(p.stop)

    def look(self, what, *args):
        got, left = getattr(register, what)(*args, HERE, apps=("recipes",))
        self.assertEqual(left, {})
        return got["recipes"]

    def test_what_a_thing_says(self):
        got, = self.look("find", "lentil")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.about, got.outside, got.start), ("recipe", "lentil-soup", "Lentil soup", {}, "Dinner", False, ""))
        self.assertEqual(register.get("recipe", "lentil-soup", HERE), got)
        got, = self.look("find", "drop table")
        self.assertEqual((got.title, got.outside), (HOSTILE, True))  # taken from a website
        self.assertEqual(self.look("find", "address"), [])
        asked.clear()
        self.assertEqual([register.get("recipe", k, HERE) for k in ("gone", "..", "a/b", "")], [None] * 4)
        self.assertEqual(len(asked), 1)

    def test_a_planned_meal(self):
        got = self.look("between", f"{Y}-05-10", f"{Y}-05-11")
        self.assertEqual([(t.kind, t.key, t.title, t.start, t.about, t.outside) for t in got],
                         [("meal", "7", "Lentil soup", f"{Y}-05-10", "Dinner", False), ("recipe", "lentil-soup", "Lentil soup", f"{Y}-05-10", "Cooked", False),
                          ("meal", "8", "Leftovers", f"{Y}-05-11", "Lunch", False), ("meal", "9", HOSTILE, f"{Y}-05-11", "Dinner", True)])
        self.assertEqual(register.get("meal", "7", HERE), got[0])
        self.assertEqual([register.get("meal", k, HERE) for k in ("70", "x", "7/..", "")], [None] * 4)

    def test_away(self):
        away.add("mealie")
        self.assertEqual(register.find("soup", HERE, apps=("recipes",)), ({}, {"recipes": "didn't answer"}))
        with without("MEALIE_TOKEN"):
            self.assertEqual(register.between(f"{Y}-05-10", f"{Y}-05-11", HERE, apps=("recipes",)), ({}, {"recipes": "not set up"}))


if __name__ == "__main__":
    unittest.main()
