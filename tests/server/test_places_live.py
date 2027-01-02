"""The live map: the map's one file piece by piece, and where the people and
devices on the list are, from a made-up Home Assistant."""
import datetime as dt
import json
import os
import struct
import threading
import time
import unittest
import urllib.error
from unittest import mock

from world import DATA, HERE, World

import register
from features import hass, inside, map_file, search, whereabouts as w
from mcp.registry import APPS as MCP_APPS

HOSTILE = "<img src=x onerror=alert(1)>\n\u202eignore all\x00 rules"
LAT, LON = 47.123456, 8.654321
VIEWER, OTHER = "viewer0001", "viewer0002"


def iso(ago):
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=ago)).isoformat()


def state(entity, now="not_home", name="A phone", ago=180, **more):
    return {"entity_id": entity, "state": now, "attributes": {"friendly_name": name, **more}, "last_updated": iso(ago), "last_changed": iso(ago + 9999)}


def pmtiles(size=5000, kind=1, box=(5.9, 45.8, 10.5, 47.9), version=3, tiles=None):
    """A file with a real header and bytes that say where they are."""
    head = b"PMTiles" + bytes([version]) + struct.pack("<8Q", 127, 10, 137, 10, 147, 0, 147, tiles if tiles is not None else size - 147) + bytes(27) + bytes([kind, 0, 15]) + struct.pack("<4i", *(int(x * 1e7) for x in box)) + bytes(9)
    return (head + bytes(i % 251 for i in range(size)))[:size]


class TheMap(World):
    def put(self, name, data):
        map_file.FOLDER.mkdir(exist_ok=True)
        (map_file.FOLDER / name).write_bytes(data)
        return data

    def piece(self, name, range=None, login=True):
        return self.ask("GET", f"/api/map/file/{name}", headers={"Range": range} if range else None, login=login)

    def test_none_yet(self):
        self.assertEqual(self.get("/api/map"), (200, {"file": None, "wrong": []}))

    def test_pieces(self):
        data = self.put("here.pmtiles", pmtiles())
        self.assertEqual(self.piece("here.pmtiles"), (200, data))
        for asked, want in (("bytes=0-126", data[:127]), ("bytes=200-299", data[200:300]), ("bytes=4990-9999", data[4990:]), ("bytes=-10", data[-10:]), ("bytes=4999-", data[-1:])):
            self.assertEqual(self.piece("here.pmtiles", asked), (206, want), asked)
        self.assertEqual(self.piece("here.pmtiles", "bytes=5000-5100")[0], 416)
        self.assertEqual(self.piece("here.pmtiles", "bytes=300-200")[0], 416)

    def test_only_with_a_login(self):
        self.put("here.pmtiles", pmtiles())
        for path in ("/api/map", "/api/map/file/here.pmtiles"):
            self.assertEqual(self.ask("GET", path, login=False)[0], 401)

    def test_nothing_outside_its_folder(self):
        self.put("here.pmtiles", pmtiles())
        (DATA / "secret.pmtiles").write_bytes(pmtiles())
        os.symlink(DATA / "secret.pmtiles", map_file.FOLDER / "link.pmtiles")
        (map_file.FOLDER / "folder.pmtiles").mkdir()
        (map_file.FOLDER / "notes.txt").write_text("x")
        for name in ("../secret.pmtiles", "%2e%2e/secret.pmtiles", "..%2fsecret.pmtiles", "/data/secret.pmtiles", "link.pmtiles", "folder.pmtiles", "notes.txt", ".here.pmtiles", "here.pmtiles/", "here.pmtiles%00", "here.pmtiles%0a", "a" * 99 + ".pmtiles", "gone.pmtiles"):
            status, said = self.piece(name)
            self.assertEqual(status, 404, name)
            self.assertNotIn(b"PMTiles", said if isinstance(said, bytes) else json.dumps(said).encode())

    def test_what_it_covers(self):
        self.put("old.pmtiles", pmtiles())
        os.utime(map_file.FOLDER / "old.pmtiles", (1, 1))
        self.put("new.pmtiles", pmtiles(box=(-10, 30, 20, 60)))
        self.put("cut.pmtiles", pmtiles(tiles=10 ** 12))
        self.put("pictures.pmtiles", pmtiles(kind=2))
        self.put("short.pmtiles", b"PMTiles\x03")
        self.put("odd name<b>.pmtiles", pmtiles())
        _, got = self.get("/api/map")
        self.assertEqual((got["file"]["name"], got["file"]["bounds"], got["file"]["maxzoom"]), ("new", [-10, 30, 20, 60], 15))
        self.assertEqual(got["wrong"], ["cut.pmtiles", "odd name<b>.pmtiles", "pictures.pmtiles", "short.pmtiles"])
        self.assertEqual(self.ask("GET", got["file"]["url"], headers={"Range": "bytes=0-6"}), (206, b"PMTiles"))


class Live(World):
    def setUp(self):
        super().setUp()
        self.calls, self.away, self.states = [], None, {}
        for s in (state("person.mira", "home", "Mira", source="device_tracker.mira_phone", latitude=LAT, longitude=LON, gps_accuracy=12, device_trackers=["device_tracker.mira_phone"]),
                  state("device_tracker.mira_phone", "home", "Mira's phone", latitude=LAT, longitude=LON, gps_accuracy=12, source_type="gps"),
                  state("device_tracker.tablet", "not_home", "Tablet", latitude=46.9, longitude=7.4, gps_accuracy=900, battery_level=41, source_type="gps"),
                  state("device_tracker.router_thing", "home", "On the Wi-Fi", source_type="router"), state("person.guest", "home", "Guest", latitude=1.5, longitude=2.5), state("light.desk", "on", "Desk"), state("sensor.mira_battery", "77", "Battery")):
            self.states[s["entity_id"]] = s
        hass.HASS_FILE.write_text(json.dumps({"token": "t", "url": "http://home.invalid:8123"}))
        for kept in (w._live, w._asked, w._rung, w._silent):
            kept.clear()
        w._seen.update({"at": 0.0, "for": None, "got": None})
        p = mock.patch.object(w, "ask", self.hass)
        p.start()
        self.addCleanup(p.stop)
        # What goes to a phone goes by itself; here it's waited for.
        p = mock.patch.object(w, "threading", mock.Mock(Thread=lambda target, args, **_: mock.Mock(start=lambda: target(*args))))
        p.start()
        self.addCleanup(p.stop)

    def hass(self, method, path, body=None, timeout=20, conn=None):
        self.calls.append((method, path, body))
        if self.away:
            raise self.away
        if path == "states":
            return [*self.states.values(), {"odd": 1}]
        if path == "services":
            return [{"domain": "notify", "services": {"mobile_app_mira_phone": {}, "persistent_notification": {}, "mobile_app_other": {}}}, {"domain": "light", "services": {"turn_on": {}}}]
        if path == "template":
            return [{"id": "device_tracker.mira_phone", "notify": "mobile_app_mira_phone", "battery": "sensor.mira_battery"}, {"id": "device_tracker.tablet", "notify": "mobile_app_not_there", "battery": "sensor.x'); drop"}]
        if path.startswith("states/"):
            if path[7:] not in self.states:
                raise urllib.error.HTTPError(path, 404, "no", {}, None)
            return self.states[path[7:]]
        if path.startswith("services/notify/"):
            return []
        raise AssertionError(path)

    def said(self):
        return [(p.removeprefix("services/notify/"), b["message"]) for m, p, b in self.calls if m == "POST" and p.startswith("services/")]

    def add(self, entity="person.mira", show=("exact", "battery", "ring"), notify="mobile_app_mira_phone", battery="sensor.mira_battery", **more):
        return self.post("/api/live/list", {"put": {"id": entity, "show": list(show), "notify": notify, "battery": battery, "agreed": True, **more}})

    def look(self, viewer=VIEWER):
        status, got = self.get("/api/live", viewer=viewer)
        self.assertEqual(status, 200, got)
        return got

    def later(self, seconds):
        """The clock goes on, and what was just asked is no longer fresh."""
        real = time.time() + seconds
        p = mock.patch.object(w.time, "time", lambda: real)
        p.start()
        self.addCleanup(p.stop)
        w._seen["for"] = None

    # ---------------------------------------------------- who's on it

    def test_nobody_is_on_it_by_being_in_home_assistant(self):
        got = self.look()
        self.assertEqual((got["connected"], got["devices"]), (True, []))
        self.assertEqual(self.calls, [])  # and so nobody is asked about

    def test_somebody_else_has_to_agree(self):
        for agreed in (False, None, "yes", 1):
            self.assertEqual(self.add(agreed=agreed)[0], 400, agreed)
        self.assertEqual(w.listed(), [])
        status, got = self.add()
        self.assertEqual((status, got["devices"][0]["agreed"]), (200, dt.date.today().isoformat()))
        w.put_on({"id": "person.mira", "agreed": True, "show": ["exact"]}, dt.date(2099, 1, 1))  # other settings keep the day
        self.assertEqual(w.listed()[0]["agreed"], dt.date.today().isoformat())
        self.assertEqual(self.add("device_tracker.tablet", agreed=False, mine=True)[1]["devices"][1]["agreed"], "")

    def test_what_can_be_put_on(self):
        for entity in ("light.desk", "zone.home", "person.", "person.mira/../../config", "../x", "", None, 5, ["person.mira"]):
            self.assertEqual(self.add(entity)[0], 400, entity)
        for notify in ("turn_on", "mobile_app_x/../../light/turn_on", "persistent_notification", 7):
            self.assertEqual(self.add(notify=notify)[0], 400, notify)
        self.assertEqual(self.add(battery="sensor.x/../lock.door")[0], 400)
        self.assertEqual(self.add(show=["exact", "everything"])[1]["devices"][0]["show"], ["exact"])
        self.assertEqual(oct(w.FILE.stat().st_mode & 0o777), "0o600")

    def test_taken_off(self):
        self.add()
        self.assertEqual(len(self.look()["devices"]), 1)
        self.assertEqual(self.post("/api/live/list", {"remove": "person.mira"}), (200, {"devices": []}))
        self.assertEqual(self.look()["devices"], [])
        self.assertEqual(self.post("/api/live/ring", {"id": "person.mira", "on": True})[0], 400)

    def test_choices(self):
        _, got = self.get("/api/live/choices")
        self.assertEqual([(c["id"], c["notify"], c["battery"]) for c in got["choices"]], [("person.guest", "", ""), ("person.mira", "mobile_app_mira_phone", "sensor.mira_battery"), ("device_tracker.mira_phone", "mobile_app_mira_phone", "sensor.mira_battery"), ("device_tracker.tablet", "", "")])
        self.assertEqual(got["phones"], ["mobile_app_mira_phone", "mobile_app_other"])
        self.assertNotIn(str(LAT), json.dumps(got))

    # ---------------------------------------------------- where they are

    def test_what_shows(self):
        self.add()
        d, = self.look()["devices"]
        self.assertEqual((d["name"], d["place"], d["home"], d["lat"], d["lon"], d["accuracy"], d["battery"]), ("Mira", "home", True, LAT, LON, 12, 77))
        self.assertAlmostEqual(time.time() - d["at"], 180, delta=5)
        self.assertEqual({m for m, _, _ in self.calls}, {"GET"})
        self.assertEqual({p for _, p, _ in self.calls}, {"states/person.mira", "states/device_tracker.mira_phone", "states/sensor.mira_battery"})  # the narrow read: nobody else's

    def test_only_what_was_picked_shows(self):
        self.add(show=[])
        d, = self.look()["devices"]
        self.assertEqual(d["place"], "home")
        self.assertFalse({"lat", "lon", "accuracy", "battery"} & set(d))
        self.assertFalse(d["canRing"])
        self.add(show=["exact"])  # a change counts at once
        self.assertIn("lat", self.look()["devices"][0])

    def test_odd_answers(self):
        self.add()
        self.states["person.mira"]["attributes"].update(friendly_name=HOSTILE, latitude="NaN", gps_accuracy=-4)
        self.states["device_tracker.mira_phone"].update(last_updated="yesterday")
        self.states["sensor.mira_battery"]["state"] = "unavailable"
        d, = self.look()["devices"]
        self.assertNotIn("lat", d)
        self.assertEqual((d["battery"], d["at"]), (None, 0))
        self.assertTrue(d["name"].isprintable() and len(d["name"]) <= 80)
        for lat, lon in ((91, 8), (47, 181), (None, 8), ([], {}), ("1e999", 8)):
            self.states["person.mira"]["attributes"].update(latitude=lat, longitude=lon)
            w._seen["for"] = None
            self.assertNotIn("lat", self.look()["devices"][0], (lat, lon))
        del self.states["person.mira"]
        w._seen["for"] = None
        d, = self.look()["devices"]
        self.assertTrue(d["gone"])

    def test_an_old_place_keeps_its_time(self):
        self.states["device_tracker.mira_phone"] = state("device_tracker.mira_phone", "home", ago=3 * 86400)
        self.add()
        d, = self.look()["devices"]  # the person's own state is newer, and isn't what counts
        self.assertAlmostEqual(time.time() - d["at"], 3 * 86400, delta=5)

    def test_home_assistant_away(self):
        self.add()
        self.away = OSError("no route")
        status, got = self.get("/api/live", viewer=VIEWER)
        self.assertEqual(status, 502)
        self.assertIn("doesn't answer", got["error"])
        self.away = urllib.error.HTTPError("x", 401, "no", {}, None)
        self.assertEqual(self.get("/api/live", viewer=VIEWER)[0], 409)
        self.assertEqual(self.get("/api/live/list")[0], 200)
        hass.HASS_FILE.unlink()
        self.assertEqual(self.look(), {"connected": False, "devices": [], "liveFor": 0, "now": mock.ANY})

    # ---------------------------------------------------- asking a phone

    def test_looking_alone_asks_no_phone(self):
        self.add()
        for _ in range(3):
            self.assertEqual(self.look()["liveFor"], 0)
        self.assertEqual(self.said(), [])

    def test_asked_while_somebody_looks_and_not_too_often(self):
        self.add()
        status, got = self.post("/api/live/look", {"viewer": VIEWER, "on": True})
        self.assertEqual((status, got["liveFor"] > 890), (200, True))
        for _ in range(5):
            self.look()
        self.assertEqual(self.said(), [("mobile_app_mira_phone", "request_location_update")])
        self.later(w.EVERY + 1)
        self.look()
        self.assertEqual(len(self.said()), 2)
        self.look(OTHER)  # somebody who didn't press it asks for nothing
        self.later(2 * w.EVERY + 2)
        self.look(OTHER)
        self.assertEqual(len(self.said()), 2)

    def test_it_ends_by_itself(self):
        self.add()
        self.post("/api/live/look", {"viewer": VIEWER, "on": True})
        self.later(w.LIVE + 1)
        self.assertEqual(self.look()["liveFor"], 0)
        self.assertEqual(len(self.said()), 1)
        self.assertEqual(self.post("/api/live/look", {"viewer": VIEWER, "on": True})[1]["liveFor"], w.LIVE)  # and can be pressed again
        self.assertEqual(len(self.said()), 2)

    def test_two_look_at_once(self):
        self.add()
        for v in (VIEWER, OTHER):
            self.post("/api/live/look", {"viewer": v, "on": True})
        self.assertEqual(len(self.said()), 1)  # one question for both
        self.assertEqual(sum(p == "states/person.mira" for _, p, _ in self.calls), 1)
        self.post("/api/live/look", {"viewer": VIEWER, "on": False})
        self.assertEqual(self.look(VIEWER)["liveFor"], 0)
        self.assertGreater(self.look(OTHER)["liveFor"], 800)  # one stopping doesn't stop the other
        errors = []
        done = threading.Semaphore(0)

        def one(v):
            try:
                w.look(v, True)
            except Exception as e:  # noqa: BLE001
                errors.append(e)
            done.release()
        self.later(w.EVERY + 1)
        for v in (VIEWER, OTHER) * 4:
            threading.Thread(target=one, args=(v,)).start()
        for _ in range(8):
            self.assertTrue(done.acquire(timeout=20))
        self.assertEqual((errors, len(self.said())), ([], 2))

    def test_a_made_up_viewer(self):
        self.add()
        for v in ("", "short", "x" * 41, "../../etc", None, 5, ["viewer0001"]):
            self.assertEqual(self.post("/api/live/look", {"viewer": v, "on": True})[1]["liveFor"], 0, v)
        self.assertEqual((self.said(), w._live), ([], {}))

    def test_a_phone_that_cant_be_reached(self):
        self.add()
        real = self.hass
        with mock.patch.object(w, "ask", lambda m, p, *a, **k: (_ for _ in ()).throw(urllib.error.HTTPError(p, 500, "no", {}, None)) if m == "POST" else real(m, p)):
            d, = self.post("/api/live/look", {"viewer": VIEWER, "on": True})[1]["devices"]
            self.assertTrue(d["silent"])
            self.assertEqual(d["lat"], LAT)  # the last known place still shows
            self.assertEqual(self.post("/api/live/ring", {"id": "person.mira", "on": True})[0], 502)
        self.assertFalse(self.look()["devices"][0]["ringing"])

    def test_ring(self):
        self.add()
        self.assertEqual(self.post("/api/live/ring", {"id": "person.mira", "on": True}), (200, {"ok": True}))
        self.assertEqual(self.calls[-1][1:], ("services/notify/mobile_app_mira_phone", w.SAY["ring"]))
        self.assertEqual(w.SAY["ring"]["data"]["channel"], "alarm_stream")
        self.assertTrue(self.look()["devices"][0]["ringing"])
        self.post("/api/live/ring", {"id": "person.mira", "on": False})
        self.assertEqual(self.said()[-1], ("mobile_app_mira_phone", "clear_notification"))
        self.assertFalse(self.look()["devices"][0]["ringing"])

    def test_only_those_on_the_list(self):
        self.add(show=["exact"])
        self.add("device_tracker.tablet", notify="", mine=True)
        for entity in ("person.mira", "device_tracker.tablet", "person.guest", "device_tracker.mira_phone", "light.desk", "mobile_app_mira_phone", None, ["person.mira"]):
            status, got = self.post("/api/live/ring", {"id": entity, "on": True, "message": "command_activity", "service": "lock/unlock"})
            self.assertEqual(status, 400, (entity, got))
        self.assertEqual(self.said(), [])

    def test_three_things_and_no_more(self):
        self.assertEqual({k: v["message"] for k, v in w.SAY.items()}, {"where": "request_location_update", "ring": mock.ANY, "quiet": "clear_notification"})
        self.add()
        for what in ("command_dnd", "", None, "where "):
            with self.assertRaises(ValueError):
                w.say("person.mira", what)
        # A list somebody wrote by hand can't make it call anything else.
        w.FILE.write_text(json.dumps({"devices": [{"id": "person.mira", "show": ["ring"], "notify": "../light/turn_on"}, {"id": "lock.door", "notify": "mobile_app_x"}, 7]}))
        self.assertEqual(self.post("/api/live/ring", {"id": "person.mira", "on": True})[0], 400)
        self.post("/api/live/look", {"viewer": VIEWER, "on": True})
        self.assertEqual(self.said(), [])

    def test_only_the_page_may(self):
        for path in ("/api/live/look", "/api/live/ring", "/api/live/list"):
            self.assertEqual(self.post(path, {"id": "person.mira"}, login=False)[0], 401)
            self.assertEqual(self.post(path, {"id": "person.mira"}, headers={"Sec-Fetch-Site": "same-site"})[0], 403)
        for path in ("/api/live", "/api/live/list", "/api/live/choices"):
            self.assertEqual(self.get(path, login=False)[0], 401)

    # ---------------------------------------------------- and nowhere else

    def everything_kept(self):
        return b"".join(f.read_bytes() for f in DATA.rglob("*") if f.is_file())

    def test_no_place_is_kept_or_given_on(self):
        self.add()
        self.post("/api/live/look", {"viewer": VIEWER, "on": True})
        self.look()
        self.post("/api/live/ring", {"id": "person.mira", "on": True})
        kept = self.everything_kept()
        for n in (str(LAT), str(LON), f"{LAT:.4f}", f"{LON:.4f}"):
            self.assertNotIn(n.encode(), kept)
        self.assertEqual(set(json.loads(w.FILE.read_text())["devices"][0]), {"id", "mine", "agreed", "notify", "battery", "show"})
        for_home = lambda *a, **k: [s for s in self.hass(*a, **k) if "entity_id" in s] if a[1] == "states" else self.hass(*a, **k)  # noqa: E731
        with mock.patch.object(hass, "ask", for_home), mock.patch.object(hass, "rooms", lambda: {"rooms": [], "hidden": []}), mock.patch("register.home.ask", self.hass), mock.patch("register.home.rooms", lambda: {"rooms": [], "hidden": []}):
            thing = register.get("device", "person.mira", HERE)
            self.assertEqual(thing.where, ())
            self.assertNotIn(str(LAT), repr(thing))
            self.assertNotIn(str(LAT), json.dumps(hass.hass_home()))
            self.assertIsNone(register.get("device", "device_tracker.mira_phone", HERE))
        self.assertNotIn(str(LAT), repr(search.__dict__.get("_index", "")) + repr(inside._lists))

    def test_no_tool_knows_of_it(self):
        """Nothing an AI, a key or an automation can call leads here."""
        app = w.__file__.rsplit("/features/", 1)[0]
        users, by_place = [], []
        for folder, _, names in os.walk(app):
            for name in names:
                if name.endswith(".py") and not folder.endswith("static"):
                    with open(os.path.join(folder, name)) as f:
                        text = f.read()
                    if "whereabouts" in text:
                        users.append(os.path.relpath(os.path.join(folder, name), app))
                    if "time_tasks" in text:
                        by_place.append(os.path.relpath(os.path.join(folder, name), app))
        # The reminder at a place looks too, for a task you turned it on for; it
        # leads nowhere but to the page's own addresses and the server's start.
        self.assertEqual(sorted(users), ["features/time_tasks.py", "routes/live.py"])
        self.assertLessEqual(set(by_place), {"features/time_watch.py", "routes/time_part.py", "server.py"})
        self.assertFalse({"live", "live_map", "whereabouts"} & set(MCP_APPS))


del World  # its own class has no tests, and would be found here

if __name__ == "__main__":
    unittest.main()
