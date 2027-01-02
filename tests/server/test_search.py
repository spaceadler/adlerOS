"""Search inside trips, places, recipes, documents, code and torrents."""
import unittest

from world import World, Y, P, ZONE, asked, away, card, no_address_book, trips, without


class Search(World):
    def find(self, where, q):
        status, got = self.get("/api/search/inside", **{"in": where, "q": q, "tz": ZONE})
        self.assertEqual(status, 200, got)
        return got["items"]

    def test_trips_with_it_in_the_name_first(self):
        self.assertEqual(self.find("trips", "KAYAK"), [{"kind": "trip", "key": "t3", "title": "Kayak course", "sub": f"{Y}-03-03"}, {"kind": "trip", "key": "t1", "title": "Two lakes", "sub": f"{Y}-05-09 to {Y}-05-11"}])

    def test_trips_by_note_list_and_day(self):
        for q in ("red", "ferry", "lakes red tickets", f"{Y}-05-09"):
            with self.subTest(q):
                self.assertEqual([t["key"] for t in self.find("trips", q)], ["t1"])
        self.assertEqual([t["key"] for t in self.find("trips", str(P))], ["t2"])

    def test_a_trips_days_as_theyre_shown(self):
        self.assertEqual({t["key"] for t in self.find("trips", f"{Y}-05-09 to")}, {"t1"})

    def test_people(self):
        got = self.find("people", "MIRA")
        self.assertEqual((got[0]["id"], got[0]["name"], set(got[0])), (card("Mira Falk"), "Mira Falk", {"id", "name", "about"}))
        self.assertTrue(got[0]["about"])
        self.assertEqual(self.find("people", got[0]["about"])[0], got[0])

    def test_people_without_an_address_book_are_monicas(self):
        no_address_book()
        got = self.find("people", "mira")
        self.assertEqual([(type(p["id"]), p["about"]) for p in got], [(int, "")] * len(got))
        self.assertTrue(got)

    def test_places_but_no_hidden_ones(self):
        self.assertEqual(self.find("places", "boat"), [{"kind": "place", "key": "1", "title": "Boathouse", "sub": "Lucerne"}])
        self.assertEqual({p["title"] for p in self.find("places", "switzerland")}, {"Boathouse", "Corner bakery"})

    def test_recipes(self):
        self.assertEqual(self.find("recipes", "soup"), [{"kind": "recipe", "key": "lentil-soup", "title": "Lentil soup", "sub": "Dinner"}, {"kind": "recipe", "key": "barley-bowl", "title": "Barley bowl", "sub": ""}])
        self.assertEqual([r["key"] for r in self.find("recipes", "dessert sundays")], ["plum-cake"])

    def test_documents(self):
        self.assertEqual(self.find("documents", "kayak"), [{"kind": "document", "key": "42", "title": "Kayak receipt", "sub": f"{Y}-05-09"}])
        self.assertEqual(asked[-1][2]["page_size"], "6")

    def test_code(self):
        self.assertEqual([(r["kind"], r["key"], r["sub"]) for r in self.find("code", "kayak")], [("repo", "toni/kayak-log", "Where the boat went"), ("repo", "toni/garden", "Beds and a kayak rack")])

    def test_torrents(self):
        self.assertEqual(self.find("torrents", "tiny"), [{"kind": "torrent", "key": "a" * 40, "title": "tinylinux-12.iso", "sub": "systems"}])
        self.assertEqual([t["key"] for t in self.find("torrents", "small arm")], ["a" * 40])

    def test_every_word_has_to_be_there(self):
        for where, q in (("trips", "kayak moon"), ("places", "boat moon"), ("recipes", "soup moon"), ("code", "kayak moon"), ("torrents", "tiny moon"), ("documents", "moon")):
            with self.subTest(where):
                self.assertEqual(self.find(where, q), [])

    def test_six_at_most(self):
        trips.save({"trips": [{"id": f"m{n}", "title": f"Walk {n}", "from": f"{Y}-04-{n:02d}", "to": f"{Y}-04-{n:02d}", "note": "", "list": []} for n in range(1, 10)], "no": []})
        self.assertEqual([t["title"] for t in self.find("trips", "walk")], [f"Walk {n}" for n in range(9, 3, -1)])

    def test_a_list_is_kept_while_you_type(self):
        for where, app in (("recipes", "mealie"), ("code", "gitea"), ("torrents", "qbittorrent")):
            with self.subTest(where):
                self.find(where, "ta")
                asked.clear()
                self.find(where, "tas")
                self.assertEqual([a for a in asked if a[0] == app], [])

    def test_one_letter_finds_nothing_and_asks_nobody(self):
        asked.clear()
        self.assertEqual([self.find(w, " k ") for w in ("trips", "places", "recipes", "documents", "code", "torrents")], [[]] * 6)
        self.assertEqual(asked, [])

    def test_not_set_up_is_nothing_found(self):
        with without("MEALIE_URL", "PAPERLESS_URL", "GITEA_URL", "QBITTORRENT_URL"):
            for where in ("recipes", "documents", "code", "torrents"):
                with self.subTest(where):
                    self.assertEqual(self.find(where, "kayak"), [])

    def test_away_is_said_and_not_kept(self):
        away.update({"mealie", "paperless", "gitea", "qbittorrent"})
        for where in ("recipes", "documents", "code", "torrents"):
            with self.subTest(where):
                self.assertEqual(self.get("/api/search/inside", **{"in": where, "q": "kayak"})[0], 502)
        away.clear()
        self.assertEqual(len(self.find("code", "kayak")), 2)

    def test_no_such_place(self):
        self.assertEqual(self.get("/api/search/inside", **{"in": "wallet", "q": "kayak"})[0], 404)
        self.assertEqual(self.ask("GET", "/api/search/inside", login=False, **{"in": "trips", "q": "kayak"})[0], 401)


if __name__ == "__main__":
    unittest.main()
