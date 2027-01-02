"""Metrics: what's off isn't worked out, for no page and no tool, and nothing
is asked for it. What was kept stays until it's deleted. With everything on,
nothing is different from before."""
import contextlib
import json
import stat
import time
import unittest
from unittest import mock

from world import DATA, P, TODAY, World, Y, ZONE, asked, forget_kept

from features import calculations, calls, company, house_days, inside, kept_counts, lookback, metrics, metrics_page, music, places, shots, suggest, suggest_kept, time_spent, trips, year, years
from mcp.ask import Failed, get as as_a_tool, post as post_as_a_tool

DAY = {"from": f"{Y}-05-10", "to": f"{Y}-05-10", "tz": ZONE}
OWN = [m.id for m in metrics.ALL.values() if m.id != "time" and not m.id.startswith(metrics.KIND)]
WHERE = (("/api/lookback", lookback.PARTS, DAY), ("/api/year", year.PARTS, {"year": Y, "tz": ZONE}), ("/api/years/grown", years.GROWN, {"day": f"{Y}-06-01", "span": "month", "tz": ZONE}))


class Case(World):
    def setUp(self):
        super().setUp()
        suggest._found.clear()

    def turn(self, on, *ids):
        for i in ids:
            status, got = self.post("/api/metrics/turn", {"id": i, "on": on})
            self.assertEqual(status, 200, got)
        forget_kept()
        asked.clear()
        return got

    def metric(self, which):
        return next(m for g in self.get("/api/metrics")[1]["groups"] for m in g["metrics"] if m["id"] == which)

    def everything(self):
        """What every part says, by its address."""
        forget_kept()
        return {(path, part): self.get(path, part=part, **more) for path, parts, more in WHERE for part in parts}


class Off(Case):
    def test_no_part_is_worked_out(self):
        """Each part's own function counts its calls, and the apps count theirs."""
        for which, m in metrics.ALL.items():
            if not m.parts:
                continue
            self.turn(False, which)
            for path, parts, more in WHERE:
                for part in set(parts) & set(m.parts) - ({"heard"} if path == "/api/lookback" else set()):
                    with self.subTest(part=part, path=path), mock.patch.dict(parts, {part: mock.Mock()}):
                        status, got = self.get(path, part=part, **more)
                        self.assertEqual(status, 409, got)
                        self.assertEqual(parts[part].call_count, 0)
                        self.assertEqual(asked, [])
            self.turn(True, which)

    def test_the_rest_stays_as_it_was(self):
        before = self.everything()
        self.turn(False, "photos")
        after = self.everything()
        self.assertEqual({k for k in before if before[k] != after[k]}, {("/api/lookback", "photos"), ("/api/year", "photos"), ("/api/years/grown", "photos")})

    def test_everything_on_is_as_before(self):
        before, files = self.everything(), {f.name for f in DATA.iterdir()}
        self.assertNotIn("metrics.json", files)
        self.turn(False, *OWN)
        self.turn(True, *OWN)
        self.assertEqual(self.everything(), before)
        self.assertEqual(json.loads((DATA / "metrics.json").read_text()), {"off": []})

    def test_everything_off(self):
        """Nothing is asked of any app, by any page that looks back, and none of them breaks."""
        for group in metrics.GROUPS:
            self.assertEqual(self.post("/api/metrics/turn", {"group": group, "on": False})[0], 200)
        forget_kept()
        asked.clear()
        self.assertEqual({status for status, _ in self.everything().values()}, {409})
        self.assertEqual(self.get("/api/years", tz=ZONE), (200, {"years": []}))
        self.assertEqual(self.get("/api/journal/numbers")[0], 409)
        self.assertEqual(self.get("/api/places", tz=ZONE)[0], 409)
        self.assertEqual(self.get("/api/places/day", day=f"{Y}-05-10", tz=ZONE)[0], 409)
        self.assertEqual(self.get("/api/contacts/together", part="over", name="Mira Falk", tz=ZONE)[0], 409)
        self.assertEqual(self.get("/api/contacts/together", part="photos", name="Mira Falk", tz=ZONE)[0], 409)
        self.assertEqual(self.get("/api/time", **{"from": f"{Y}-01-01", "to": f"{Y}-12-31"}), (200, {"on": False, "limits": {}, "rows": [], "since": None}))
        self.assertEqual(self.get("/api/time/plays", **{"from": f"{Y}-01-01", "to": f"{Y}-12-31"}), (200, {"plays": []}))
        status, got = self.get("/api/trips", tz=ZONE)  # the trips are yours and stay
        self.assertEqual((status, len(got["trips"]), got["maybe"]), (200, 3, []))
        self.assertEqual(self.get("/api/trips/part", id="t1", part="photos", tz=ZONE)[0], 409)
        self.assertEqual(asked, [])
        suggest.look(suggest.now())
        self.assertEqual((suggest._found, asked), ({}, []))

    def test_songs_and_the_rest_are_two(self):
        kinds = lambda: {p["kind"] for p in self.get("/api/lookback", part="heard", **DAY)[1]["items"]}
        self.assertEqual(kinds(), {"song", "podcast", "book", "video"})
        self.turn(False, "music")
        self.assertEqual(kinds(), {"podcast", "book", "video"})
        self.turn(True, "music")
        self.turn(False, "heard")
        self.assertEqual(kinds(), {"song"})
        self.turn(False, "music")
        self.assertEqual(self.get("/api/lookback", part="heard", **DAY)[0], 409)

    def test_no_place_in_a_search(self):
        inside._lists["places", ] = (time.monotonic(), {"places": []})
        self.turn(False, "places")
        self.assertEqual(inside._lists, {})
        with self.assertRaises(metrics.Off):
            inside.of_places("garden", lookback.ical.named_zone(ZONE))

    def test_people_without_calls(self):
        self.dialled()
        self.assertIn("calls", {h for _, _, _, h in company.with_you(f"{Y}-05-10", f"{Y}-05-12", lookback.ical.named_zone(ZONE))})
        self.turn(False, "calls")
        self.assertNotIn("calls", {h for _, _, _, h in company.with_you(f"{Y}-05-10", f"{Y}-05-12", lookback.ical.named_zone(ZONE))})

    def test_no_tool_gives_it(self):
        look = lambda: self.tool("you_look_back", **{"from": f"{Y}-05-10", "to": f"{Y}-05-10"})
        grown, whole = (lambda: self.tool("you_growth", span="month", day=f"{Y}-06-01")), (lambda: self.tool("you_year", year=Y))
        self.assertTrue({"photos", "calls", "mood"} <= set(look()) & set(whole()) & set(grown()))
        self.turn(False, "photos", "calls", "mood", "finished", "together", "people")
        for got in (look(), whole(), grown()):
            self.assertEqual(set(got) & {"photos", "calls", "mood", "tasks", "notes", "finished", "people"}, set())
            self.assertIn("events", got)
        self.assertFalse({"mail", "events", "photos", "over"} & set(self.tool("contacts_person", id=self.mira(), together=True)))
        self.turn(False, "time", "places")
        self.assertIn("turned off", self.tool("you_time"))
        self.assertIn("turned off", self.tool("you_places"))

    def mira(self):
        from world import card
        return card("Mira Falk")


class Kept(Case):
    """Off stops adding to what's kept, and says nothing of it."""

    def rows(self, which):
        return metrics_page.kept(which)[0]()

    def test_what_the_page_tells(self):
        today = time.strftime("%Y-%m-%d")
        beat = {"day": today, "hour": 9, "device": "phone", "apps": {"luna": [60, 1]}, "plays": [{"at": int(time.time()) + n, "kind": k, "item": k, "title": k, "seconds": 60, "list": "A list"} for n, k in enumerate(("song", "podcast", "channel"))]}
        for which, left in (("music", {"podcast", "channel"}), ("heard", {"song", "channel"}), ("tv", {"song", "podcast"})):
            time_spent.forget()
            self.turn(False, which)
            self.assertEqual(self.post("/api/time/beat", beat)[0], 200)
            self.turn(True, which)
            self.assertEqual({p["kind"] for p in time_spent.played(today, today)}, left)
            self.assertEqual(time_spent.listed(today, today), {} if which == "music" else {"A list": 60})
        time_spent.forget()
        self.turn(False, "time")
        self.assertEqual(self.post("/api/time/beat", beat), (200, {"on": False, "today": {}}))
        self.assertFalse(time_spent.prefs()["on"])
        self.turn(True, "time")
        self.assertEqual(time_spent.spent(today, today)["rows"], [])

    def test_calls_sums_and_plays(self):
        self.turn(False, "calls", "calculator", "play-counts")
        self.dialled()
        one = {"id": "abcdefgh1", "at": int(time.time()), "day": time.strftime("%Y-%m-%d"), "hour": int(time.strftime("%H")), "view": "basic", "kind": "basic", "text": "2+3", "said": "5", "value": 5}
        self.assertEqual(self.post("/api/calculator/keep", {"items": [one]}), (200, {"ok": True}))  # so it isn't sent again
        music.music_played("s1")
        music.music_played_list("album", "a")
        self.assertEqual(music.music_plays(), {})
        self.turn(True, "calls", "calculator", "play-counts")
        self.assertFalse(self.rows("calls") or music.MUSIC_PLAYS.exists())
        self.assertEqual(calculations.made(one["day"], one["day"]), [])

    def test_nobody_looks_in_the_background(self):
        self.turn(False, "torrents", "synced", "photo-places", "places", "home")
        with mock.patch.object(house_days, "hass", lambda: ("x", "y")), mock.patch.object(house_days, "count_days") as house, mock.patch.object(places, "dawarich", lambda: ("x", "y")), mock.patch.object(places, "fetch") as points, \
                mock.patch.object(kept_counts.syncthing, "asked") as files, mock.patch.object(shots, "immich_json") as photos:
            self.assertEqual(kept_counts.count_all(), {})
            for keeper, module in ((house_days.house_keeper, house_days), (places.places_keeper, places), (shots.shots_keeper, shots), (kept_counts.counts_keeper, kept_counts)):
                with mock.patch.object(module.time, "sleep", side_effect=StopIteration), contextlib.suppress(StopIteration):
                    keeper()
            with self.assertRaises(metrics.Off):
                places.refresh()
            self.assertEqual([m.call_count for m in (house, points, files, photos)], [0, 0, 0, 0])
        self.assertEqual(asked, [])

    def test_torrents_count_again_what_is_still_there(self):
        self.turn(False, "torrents")
        kept_counts.count_all()
        self.assertFalse(self.rows("torrents"))
        self.turn(True, "torrents")
        self.assertEqual(self.get("/api/lookback", part="torrents", **DAY)[1]["total"], 1)

    def test_deleting_is_a_step_of_its_own(self):
        self.dialled()
        music.music_played("s1")
        kept_counts.count_all(("torrents",))
        with places.opened() as db:
            db.executescript(shots.TABLE)
            db.execute(f"INSERT INTO shots VALUES ('x', 1, '{Y}-05-10', 47, 8, 'Lucerne', '', 0)")
        some = ("music", "heard", "tv", "time", "play-counts", "places", "photo-places", "calls", "calculator", "home", "torrents", "synced")
        for which in some:
            with self.subTest(which):
                self.assertTrue(self.rows(which))
                self.assertEqual(self.post("/api/metrics/forget", {"id": which})[0], 400)  # it's on
                self.assertFalse(self.metric(which)["kept"])
                self.turn(False, which)
                self.assertTrue(self.rows(which) and self.metric(which)["kept"])  # off deletes nothing
        for n, which in enumerate(some):
            self.assertEqual(self.post("/api/metrics/forget", {"id": which})[0], 200)
            self.assertEqual([self.rows(x) for x in some], [False] * (n + 1) + [True] * (len(some) - n - 1), which)  # only its own
        self.assertEqual(self.post("/api/metrics/forget", {"id": "photos"})[0], 400)
        self.assertEqual(self.post("/api/metrics/forget", {"id": "nothing"})[0], 404)


class Switches(Case):
    def test_only_the_logged_in_page(self):
        for method, path, body in (("GET", "/api/metrics", None), ("GET", "/api/metrics/texting", None), ("POST", "/api/metrics/turn", {"id": "photos", "on": False}), ("POST", "/api/metrics/forget", {"id": "calls"})):
            self.assertIn(self.ask(method, path, body, login=False)[0], (401, 403), path)
            with self.assertRaises(Failed):  # as every tool, key and automation asks
                post_as_a_tool(path, **body) if body else as_a_tool(path)
        with self.assertRaises(Failed):
            post_as_a_tool("/api/time/change", on=False)
        self.assertTrue(metrics.on("photos") and metrics.on("time"))

    def test_the_file_is_only_yours(self):
        self.turn(False, "photos")
        self.assertEqual(stat.S_IMODE((DATA / "metrics.json").stat().st_mode), 0o600)
        self.assertEqual(json.loads((DATA / "metrics.json").read_text()), {"off": ["photos"]})

    def test_a_file_that_cant_be_read_turns_nothing_on(self):
        for text in ("{", "[]", '{"off": 3}', ""):
            (DATA / "metrics.json").write_text(text)
            self.assertFalse(any(metrics.on(i) for i in OWN), text)
        self.turn(True, "photos")
        self.assertEqual([i for i in OWN if metrics.on(i)], ["photos"])

    def test_one_truth_with_the_other_pages(self):
        self.turn(False, "suggest:birthday", "time")
        self.assertEqual(suggest_kept.off(), {"birthday"})
        self.assertFalse(next(k for k in suggest.page()["kinds"] if k["id"] == "birthday")["on"])
        self.assertFalse(time_spent.prefs()["on"])
        self.post("/api/suggest/kind", {"kind": "birthday", "on": True})
        self.post("/api/time/change", {"on": True})
        self.assertTrue(self.metric("suggest:birthday")["on"] and self.metric("time")["on"])
        self.assertFalse((DATA / "metrics.json").exists())

    def test_a_group_and_what_needs_another(self):
        status, got = self.post("/api/metrics/turn", {"group": "suggest", "on": False})
        self.assertEqual((status, suggest_kept.off()), (200, set(suggest.KINDS) - {"pattern"}))
        self.turn(False, "mood")
        self.assertEqual([self.metric(i)["without"] for i in ("mood-tells", "mood-texting", "suggest:pattern")], [["Mood"]] * 3)
        self.assertFalse(metrics.on("mood-texting"))
        self.assertTrue(metrics.switch("mood-texting"))  # its own is as it was
        for body in ({"id": "nothing", "on": True}, {"group": "nothing", "on": True}, {"id": None, "on": True}, {"id": ["photos"], "on": True}):
            self.assertEqual(self.post("/api/metrics/turn", body)[0], 404, body)
        for body in ({"id": "photos"}, {"id": "photos", "on": "no"}, []):
            self.assertEqual(self.post("/api/metrics/turn", body)[0], 400, body)

    def test_what_suggestions_had_in_memory_goes(self):
        for name in ("chats", "phone", "places", "mail"):
            suggest._past.rows[name, 1] = (time.monotonic(), frozenset())
        self.turn(False, "calls", "places")
        self.assertEqual({k for k, _ in suggest._past.rows}, {"chats", "mail"})
        suggest._past.__init__()


if __name__ == "__main__":
    unittest.main()
