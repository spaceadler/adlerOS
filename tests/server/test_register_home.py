"""The house in the register, from a made-up Home Assistant."""
import datetime as dt
import time
import unittest
import urllib.error
import urllib.parse
from unittest import mock

from world import HERE, World, card

import register
from features import hass
from register import home

HOSTILE = "x'); DROP TABLE states;--\n<b>"


def state(entity, now, name, **more):
    return {"entity_id": entity, "state": now, "attributes": {"friendly_name": name, **more}}


STATES = [state("light.desk", "on", "Desk lamp"), state("binary_sensor.front", "off", "Front door", device_class="door"), state("binary_sensor.attic", "on", "Attic", device_class="window"),
          state("binary_sensor.sink", "on", "Sink", device_class="moisture"), state("binary_sensor.stove", "off", "Stove", device_class="smoke"), state("sensor.remote", "9", "Remote", device_class="battery"),
          state("person.mira", "home", "Mira Falk"), state("person.guest", "Work", "Guest"), state("sensor.words", HOSTILE, HOSTILE), {"odd": 1}, state("alarm_control_panel.house", "disarmed", "House alarm")]


class Home(World):
    def setUp(self):
        super().setUp()
        self.now, self.asked, self.past = int(time.time()), [], {}
        for where in (hass, home):
            p = mock.patch.object(where, "ask", self.hass)
            p.start()
            self.addCleanup(p.stop)
        hass._rooms.update(at=0.0, got=None)

    def hass(self, method, path, body=None, timeout=20, conn=None):
        self.asked.append((method, path))
        if path == "states":
            return STATES
        if path == "template":
            return {"rooms": [{"id": "study", "name": "Study", "has": ["light.desk"]}], "hidden": ["binary_sensor.attic"]}
        if path.startswith("states/"):
            found = next((s for s in STATES if s.get("entity_id") == path[7:]), None)
            if not found:
                raise urllib.error.HTTPError(path, 404, "no", {}, None)
            return found
        start = dt.datetime.fromisoformat(path.split("?")[0].removeprefix("history/period/").replace("Z", "+00:00")).timestamp()
        out = []
        for entity in urllib.parse.parse_qs(path)["filter_entity_id"][0].split(","):
            points = self.past.get(entity, [])
            before = [p for p in points if p[0] <= start][-1:]
            rows = [{"last_changed": dt.datetime.fromtimestamp(max(at, start), dt.timezone.utc).isoformat(), "state": s} for at, s in before + [p for p in points if p[0] > start]]
            if rows:
                out.append([{**rows[0], "entity_id": entity}, *rows[1:]])  # only the first says whose they are
        return out

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("hass",))
        self.assertEqual(without, {})
        return got["hass"]

    def test_what_a_thing_says(self):
        with mock.patch.object(hass, "ask", lambda *a, **k: [s for s in STATES if "entity_id" in s] if a[1] == "states" else self.hass(*a, **k)):
            got, = self.ask("find", "study")
            self.assertEqual((got.kind, got.key, got.title, got.at, got.about), ("device", "light.desk", "Desk lamp", {}, "Study, on"))
            odd, = self.ask("find", "drop table")
            self.assertEqual((odd.title, odd.about), (HOSTILE, ""))
        self.assertEqual(register.get("device", "light.desk", HERE), got)
        self.assertEqual(register.get("device", "person.mira", HERE).who, (card("Mira Falk"),))
        self.assertEqual([register.get("device", k, HERE) for k in ("light.gone", "../config", "zone.home", "")], [None] * 4)

    def test_what_happened(self):
        t = self.now
        self.past = {"binary_sensor.front": [(t - 9000, "off"), (t - 3000, "on"), (t - 2990, "off"), (t - 2000, "unavailable"), (t - 1990, "off"), (t - 1000, "on"), (t - 900, "unavailable"), (t - 890, "on")],
                     "binary_sensor.attic": [(t - 9000, "off"), (t - 500, "on")], "binary_sensor.sink": [(t - 9000, "off"), (t - 400, "on")], "binary_sensor.stove": [(t - 9000, "on"), (t - 300, "off")],
                     "person.mira": [(t - 9000, "home"), (t - 800, "not_home"), (t - 700, "Work"), (t - 600, "home")], "alarm_control_panel.house": [(t - 9000, "disarmed"), (t - 200, "triggered")],
                     "sensor.remote": [(t - 9000, "40"), (t - 100, "15"), (t - 90, "16"), (t - 80, "14")]}
        got = self.ask("lately", t - 7200)
        self.assertEqual([(h.event, h.thing.key, int(h.at) - t) for h in got], [("opened", "binary_sensor.front", -3000), ("opened", "binary_sensor.front", -1000), ("left", "person.mira", -800), ("came", "person.mira", -600),
                                                                               ("water", "binary_sensor.sink", -400), ("alarm", "alarm_control_panel.house", -200), ("battery", "sensor.remote", -100)])
        self.assertEqual(got[3].words, "Mira Falk came home")
        self.assertEqual([h.id for h in self.ask("lately", t - 3600)], [h.id for h in got])
        self.assertEqual([h.event for h in self.ask("lately", t - 450)], ["water", "alarm", "battery"])
        self.assertTrue({h.event for h in got} <= set(register.APPS["hass"].events))
        self.assertEqual({m for m, p in self.asked if p != "template"}, {"GET"})
        self.assertEqual(sum(p.startswith("history") for _, p in self.asked), 3)  # one each time, not one a device

    def test_away(self):
        with mock.patch.object(home, "ask", side_effect=OSError("away")), mock.patch.object(hass, "ask", side_effect=OSError("away")):
            self.assertEqual(register.find("kayak", HERE, apps=("hass", "trips"))[1], {"hass": "didn't answer"})
            self.assertEqual(register.lately(0, HERE, apps=("hass",))[1], {"hass": "didn't answer"})


class NotSetUp(World):
    def test_it(self):
        self.assertEqual(register.find("lamp", HERE, apps=("hass",)), ({}, {"hass": "not set up"}))


if __name__ == "__main__":
    unittest.main()
