"""A day, a week and how the years compare: the parts that are new in 2.15."""
import unittest

from world import P, World, Y, ZONE, asked, away, event, kept_counts, lookback, more_events, options, without


class Days(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def look(self, part, first=f"{Y}-05-10", last=f"{Y}-05-11"):
        return self.get("/api/lookback", **{"part": part, "from": first, "to": last, "tz": ZONE})

    def test_calls(self):
        status, got = self.look("calls")
        self.assertEqual((status, got["total"], [c["name"] for c in got["items"]]), (200, 2, ["Mira Falk", "0315550909"]))

    def test_people(self):
        status, got = self.look("people")
        self.assertEqual((status, [(p["name"], p["days"]) for p in got["items"]]), (200, [("Mira Falk", 2), ("Ravi Stone", 1)]))

    def test_trips(self):
        two_lakes = {"id": "t1", "title": "Two lakes", "from": f"{Y}-05-09", "to": f"{Y}-05-11"}
        self.assertEqual(self.look("trips"), (200, {"items": [two_lakes]}))
        self.assertEqual(self.look("trips", f"{Y}-05-11", f"{Y}-05-20"), (200, {"items": [two_lakes]}))
        self.assertEqual(self.look("trips", f"{Y}-05-12", f"{Y}-05-20"), (200, {"items": []}))

    def test_videos_but_for_what_played_in_adleros(self):
        self.assertEqual(self.look("videos"), (200, {"items": [{"kind": "film", "title": "Paper Moons", "times": 1}, {"kind": "series", "title": "Harbour Lights", "times": 2}]}))
        self.assertEqual(self.look("videos", f"{Y}-08-01", f"{Y}-08-01"), (200, {"items": []}))

    def test_videos_without_jellyfin_or_with_it_away(self):
        with without("JELLYFIN_URL"):
            self.assertEqual(self.look("videos")[0], 409)
        away.add("jellyfin")
        self.assertEqual(self.look("videos")[0], 502)

    def test_the_days_have_to_be_days(self):
        for part in ("calls", "people", "trips", "videos"):
            with self.subTest(part):
                self.assertEqual(self.look(part, f"{Y}-05-11", f"{Y}-05-10")[0], 400)
                self.assertEqual(self.look(part, f"{Y}-01-01", f"{Y}-02-01")[0], 400)
                self.assertEqual(self.look(part, "then", "now")[0], 400)
        self.assertEqual(self.look("nothing")[0], 404)

    def test_an_event_after_midnight_is_the_new_day(self):
        more_events(event("ev-late-0001", "Night swim", f"{Y}0525T003000", f"{Y}0525T013000"))
        self.assertEqual([[e["title"] for e in lookback.lookback("events", f"{Y}-05-{d}", f"{Y}-05-{d}", ZONE)["items"]] for d in (24, 25, 26)], [[], ["Night swim"], []])


class Grown(World):
    """Each number for a whole year, and the year before it."""
    SAYS = {"people": (4, 1), "calls": (4, 1), "trips": (4, 1), "heard": (1800, 0), "videos": (15000, 60), "tv": (900, 0), "books": (1, 0), "news": (2, 1), "mail": (3, 0), "documents": (2, 0), "recipes": (2, 0), "memos": (2, 1),
            "calculator": (3, 1), "home": (5, 2), "torrents": (2, 0), "synced": (7, 1), "time": (480, 40)}

    def grown(self, part, day=f"{Y}-12-31", span="year"):
        return self.get("/api/years/grown", part=part, day=day, span=span, tz=ZONE)

    def test_every_new_number(self):
        self.dialled()
        for part, (this, before) in self.SAYS.items():
            with self.subTest(part):
                status, got = self.grown(part)
                self.assertEqual(status, 200, got)
                years = dict(got["years"])
                self.assertEqual((years.get(Y), years.get(P, 0)), (this, before))

    def test_only_the_days_up_to_that_one(self):
        self.dialled()
        for part, (day, span, much) in {"calls": (f"{Y}-05-11", "month", 2), "time": (f"{Y}-05-31", "month", 180), "trips": (f"{Y}-05-09", "season", 2), "people": (f"{Y}-07-01", "month", 1), "torrents": (f"{Y}-05-31", "month", 1)}.items():
            with self.subTest(part):
                self.assertEqual(dict(self.grown(part, day, span)[1]["years"])[Y], much)

    def test_kept_for_the_next_time(self):
        self.grown("documents")
        asked.clear()
        self.grown("documents")
        self.assertEqual(asked, [])

    def test_not_set_up_away_or_not_a_part(self):
        with without("PAPERLESS_URL"):
            self.assertEqual(self.grown("documents")[0], 409)
        away.add("mealie")
        self.assertEqual(self.grown("recipes")[0], 502)
        self.assertEqual(self.grown("nothing")[0], 404)
        self.assertEqual(self.grown("calls", span="week")[0], 404)
        self.assertEqual(self.grown("calls", day="then")[0], 400)

    def test_nothing_at_all(self):
        self.assertEqual(self.grown("books", f"{P}-03-01", "month"), (200, {"years": []}))


class Refused(World):
    """qBittorrent doesn't take the login: each address still says something."""

    def test_answers(self):
        options["login"] = b"Fails."
        for path, query in (("/api/lookback", {"part": "torrents", "from": f"{Y}-05-10", "to": f"{Y}-05-10"}), ("/api/years/grown", {"part": "torrents", "day": f"{Y}-12-31", "span": "year"}), ("/api/search/inside", {"in": "torrents", "q": "linux"})):
            with self.subTest(path):
                self.assertIn(self.get(path, tz=ZONE, **query)[0], (409, 502))

    def test_counting_goes_on(self):
        """What counts torrents and synced files every few minutes mustn't stop for it."""
        options["login"] = b"Fails."
        self.assertEqual(set(kept_counts.count_all()), {"torrents", "synced"})  # neither is there


if __name__ == "__main__":
    unittest.main()
