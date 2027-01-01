"""How you were, in the register: when and what you counted, never what you wrote."""
import json
import unittest
from unittest import mock

from world import HERE, World, Y, utc, write

import register
from features import mood

SECRET = "nobody's business"
HOSTILE = "x');DROP-TABLE <script>alert(1)</script>"


class Mood(World):
    def setUp(self):
        super().setUp()
        logs = [{"_id": "e1", "end": utc(f"{Y}-05-10"), "note": f"#mood(4) #exercise(00:30:00) #coffee @toni +lake {SECRET}"}, {"_id": "e2", "end": utc(f"{Y}-05-11", "00:30"), "note": "#mood(2.5)"},
                {"end": utc(f"{Y}-05-11"), "note": "#mood(1)"}, {"_id": "e3", "end": "once", "note": "#mood(1)"}, {"_id": "e4", "end": utc(f"{Y}-05-12"), "note": HOSTILE}]
        write(mood.OWN_FILE.name, {"trackers.json": mood.FIRST, f"{mood.BOOKS}{Y}-05-1": logs})

    def look(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("mood",))
        self.assertEqual(without, {})
        return got["mood"]

    def test_what_a_thing_says(self):
        got, = self.look("find", "toni")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.start, got.names, got.about), ("mood", "e1", f"Mood, 10 May {Y}", {}, f"{Y}-05-10T12:00:00+02:00", ("toni",), "Mood 4, Exercise 30 min, coffee 1"))
        self.assertEqual(register.get("mood", "e1", HERE), got)
        self.assertEqual([register.get("mood", k, HERE) for k in ("e3", "e9", "", "None")], [None] * 4)

    def test_days(self):
        self.assertEqual([t.key for t in self.look("between", f"{Y}-05-10", f"{Y}-05-10")], ["e1"])
        self.assertEqual([t.key for t in self.look("between", f"{Y}-05-11", f"{Y}-05-12")], ["e2", "e4"])

    def test_found_by_what_you_wrote_and_never_said(self):
        got = [*self.look("find", SECRET), *self.look("find", "lake"), *self.look("find", "drop-table"), *self.look("between", f"{Y}-05-01", f"{Y}-05-31")]
        self.assertEqual([t.key for t in got[:3]], ["e1", "e1", "e4"])
        said = json.dumps([t.said() for t in got])
        for word in (SECRET, "lake", "DROP", "script"):
            self.assertNotIn(word, said)

    def test_away(self):
        with mock.patch.object(mood, "documents", side_effect=OSError("away")):
            self.assertEqual(register.find("mood", HERE, apps=("mood",)), ({}, {"mood": "didn't answer"}))


if __name__ == "__main__":
    unittest.main()
