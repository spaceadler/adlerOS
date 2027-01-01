"""The same through the tools an AI gets, with only the apps its key may see."""
import unittest

from world import P, World, Y, ZONE, away, card, options, write


class Tools(World):
    def setUp(self):
        super().setUp()
        self.dialled()
        write("settings.json", {"tz": ZONE})

    def test_look_back(self):
        got = self.tool("you_look_back", **{"from": f"{Y}-05-10", "to": f"{Y}-05-11"})
        self.assertEqual((got["calls"]["total"], got["people"]["total"], got["trips"]["items"][0]["title"], [v["title"] for v in got["videos"]["items"]]), (2, 2, "Two lakes", ["Paper Moons", "Harbour Lights"]))

    def test_look_back_with_fewer_apps(self):
        got = self.tool("you_look_back", ("you",), **{"from": f"{Y}-05-10"})
        self.assertFalse({"calls", "people", "videos"} & set(got))
        self.assertIn("trips", got)

    def test_a_year(self):
        got = self.tool("you_year", year=Y)
        self.assertEqual((got["calls"]["found"]["total"], got["people"]["found"]["total"]), (4, 4))
        self.assertFalse({"calls", "people"} & set(self.tool("you_year", ("you",), year=Y)))

    def test_how_years_compare(self):
        got = self.tool("you_growth", ("you", "contacts", "media"), span="year", day=f"{Y}-12-31")
        self.assertEqual((got["calls"]["years"], got["people"]["years"], got["trips"]["years"], got["time"]["years"]), ([[P, 1], [Y, 4]], [[P, 1], [Y, 4]], [[P, 1], [Y, 4]], [[P, 40], [Y, 480]]))
        self.assertEqual(dict(got["videos"]["years"])[Y], 15000)
        self.assertFalse({"mail", "news", "torrents", "synced", "home", "recipes", "documents", "memos"} & set(got))

    def test_a_person_with_the_years(self):
        got = self.tool("contacts_person", id=card("Mira Falk"), together=True)
        self.assertEqual((got["name"], got["over"]["days"], [y["year"] for y in got["over"]["years"]]), ("Mira Falk", 7, [Y, P]))
        self.assertNotIn("over", self.tool("contacts_person", id=card("Mira Falk")))

    def test_a_person_with_fewer_apps(self):
        """The years say where your photos and events with them were, so a key needs those too."""
        for less in (("contacts",), ("contacts", "photos", "calendar"), ("contacts", "photos", "you"), ("contacts", "calendar", "you")):
            self.assertNotIn("over", self.tool("contacts_person", less, id=card("Mira Falk"), together=True), less)
        self.assertIn("over", self.tool("contacts_person", ("contacts", "photos", "calendar", "you"), id=card("Mira Falk"), together=True))

    def test_search_everything(self):
        got = self.tool("search_everything", words="kayak")
        self.assertEqual({k: len(got[k]) for k in ("trips", "places", "recipes", "documents", "code", "torrents")}, {"trips": 2, "places": 0, "recipes": 0, "documents": 1, "code": 2, "torrents": 0})

    def test_search_only_where_the_key_may(self):
        self.assertEqual(set(self.tool("search_everything", ("recipes", "code"), words="kayak")), {"recipes", "code"})

    def test_an_app_thats_away_leaves_the_others(self):
        away.add("gitea")
        got = self.tool("search_everything", ("you", "code"), words="kayak")
        self.assertEqual((len(got["trips"]), got["code"]), (2, "not to be had: it didn't answer"))

    def test_qbittorrent_refusing_leaves_the_others(self):
        options["login"] = b"Fails."
        got = self.tool("search_everything", ("you", "torrents"), words="kayak")
        self.assertEqual((len(got["trips"]), type(got["torrents"])), (2, str))

    def test_notifications_without_what_chats_told(self):
        write("notifications.json", {"items": [{"id": str(n), "time": 5, "kind": kind, "title": kind, "body": "words", "open": "", "read": False} for n, kind in enumerate(("chats", "tasks"))]})
        self.assertEqual([n["title"] for n in self.tool("machine_notifications", ("machine",))["notifications"]], ["tasks"])

    def test_bad_input(self):
        self.assertIn("isn't a day", self.tool("you_look_back", **{"from": "then"}))
        self.assertIn("month, season or year", self.tool("you_growth", span="week"))
        self.assertIn("needs words", self.tool("search_everything"))


if __name__ == "__main__":
    unittest.main()
