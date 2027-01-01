"""Alarms in the register."""
import datetime as dt
import json
import time
import unittest

from world import DATA, HERE, World

import register


class Clock(World):
    def keep(self, *alarms):
        (DATA / "clock.json").write_text(json.dumps({"at": 1, "data": {"alarms": list(alarms)}}))

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("clock",))
        self.assertEqual(without, {})
        return got["clock"]

    def test_all_it_gives(self):
        rang = dt.datetime.now(HERE).replace(second=0, microsecond=0) - dt.timedelta(minutes=10)
        set_then = rang - dt.timedelta(minutes=7)
        minute = lambda t: int(t.timestamp() // 60)
        self.keep({"id": "a", "h": rang.hour, "m": rang.minute, "on": True, "days": [1, 2], "label": "Row <b>", "lastRang": minute(rang)}, {"id": "b", "h": rang.hour, "m": rang.minute, "on": False, "lastRang": minute(set_then)},
                  {"id": "c"}, 5, {"id": "d", "h": "x", "m": None, "lastRang": "y"})
        got, = self.ask("lately", time.time() - 3600)
        self.assertEqual((got.event, got.at, got.thing.key, got.thing.title), ("rang", rang.timestamp(), "a", "Row <b>"))
        self.assertEqual([got.id], [h.id for h in self.ask("lately", time.time() - 7200)])
        self.assertEqual(self.ask("lately", time.time() - 60), [])
        self.assertEqual([t.key for t in self.ask("find", "row")], ["a"])
        self.assertEqual(register.get("alarm", "b", HERE).about, f"{rang:%H:%M}, off")
        self.assertIsNone(register.get("alarm", "z", HERE))

    def test_none_yet_or_a_broken_file(self):
        self.assertEqual(self.ask("find", "alarm"), [])
        (DATA / "clock.json").write_text('{"at": 1, "data": {"alarms": 5}}')
        self.assertEqual((self.ask("find", "alarm"), self.ask("lately", 0)), ([], []))


if __name__ == "__main__":
    unittest.main()
