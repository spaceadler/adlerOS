"""The calls: kept when Phone's list is saved, forgotten when you say so, and counted."""
import json
import stat
import unittest

from world import DATA, DIALLED, P, STORAGE, World, Y, ZONE, HERE, at, away, calls, card, carddav, no_address_book, without

from features.clock import SYNCED, clock_set


def kept():
    with calls._kept as db:
        return db.execute("SELECT at, number, name FROM calls ORDER BY at").fetchall()


class Keeping(World):
    def test_kept_when_phones_list_is_saved(self):
        self.assertEqual(self.post("/api/phone", {"at": 5, "data": {"favorites": [], "recents": DIALLED[:2]}})[0], 200)
        self.assertEqual(kept(), [(at(f"{Y}-05-10", "09:00"), "+41795550101", "Mira F."), (at(f"{Y}-05-11", "18:00"), "0315550909", "")])

    def test_each_once_and_still_there_when_recents_move_on(self):
        clock_set({"at": 5, "data": {"recents": DIALLED[:2]}}, SYNCED["phone"])
        clock_set({"at": 6, "data": {"recents": DIALLED[1:3]}}, SYNCED["phone"])
        self.assertEqual(len(kept()), 3)

    def test_an_older_list_or_the_clocks_adds_nothing(self):
        clock_set({"at": 9, "data": {"recents": []}}, SYNCED["phone"])
        clock_set({"at": 5, "data": {"recents": DIALLED}}, SYNCED["phone"])
        clock_set({"at": 5, "data": {"recents": DIALLED}})
        self.assertEqual(kept(), [])

    def test_what_makes_no_sense_is_left_out(self):
        calls.keep([None, 5, {}, {"at": True, "number": "1"}, {"at": "5", "number": "1"}, {"at": 0, "number": "1"}, {"at": 5e12, "number": "1"}, {"at": 5000, "number": ""}, {"at": 5000, "number": 79}, {"at": 5000, "number": "1", "name": None}])
        self.assertEqual(kept(), [(5, "1", "")])

    def test_only_yours_to_read(self):
        self.dialled()
        self.assertEqual(stat.S_IMODE((DATA / "calls.db").stat().st_mode), 0o600)


class Whose(World):
    def test_a_number_two_contacts_have_is_nobodys(self):
        file = STORAGE / "Contacts" / "people.vcf"
        home = "TEL;TYPE=HOME:+41 44 555 07 07\n"
        file.write_text(file.read_text().replace("FN:Mira Falk\n", f"FN:Mira Falk\n{home}TEL;TYPE=WORK:0795550101\n").replace("FN:Lena Ott\n", f"FN:Lena Ott\n{home}"))
        carddav._carddav.update(key=None)
        got = calls.numbers()
        self.assertNotIn(calls.tail("0445550707"), got)
        self.assertEqual(got[calls.tail("0795550101")], (card("Mira Falk"), "Mira Falk"))  # twice on one card is still hers
        calls.keep([{"at": at(f"{Y}-05-10", "09:00") * 1000, "number": "0445550707", "name": "Lake house"}])
        self.assertEqual([(c["person"], c["name"]) for c in calls.made(f"{Y}-05-10", f"{Y}-05-10", HERE)], [(None, "Lake house")])


class Forgetting(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def test_one(self):
        gone = DIALLED[0]
        self.assertEqual(self.post("/api/phone/forget", {"at": gone["at"], "number": gone["number"]}), (200, {"ok": True}))
        self.assertEqual(len(kept()), 3)
        self.assertNotIn(gone["number"], [n for _, n, _ in kept()])

    def test_another_number_at_that_time_stays(self):
        self.post("/api/phone/forget", {"at": DIALLED[0]["at"], "number": "000"})
        self.assertEqual(len(kept()), 4)

    def test_all(self):
        self.assertEqual(self.post("/api/phone/forget", {"all": True}), (200, {"ok": True}))
        self.assertEqual(kept(), [])

    def test_one_with_a_very_long_number(self):
        """A number with its pauses and codes, as Phone dials it."""
        long = {"at": 7000, "number": "0315550909," + "1234567890#," * 6, "name": "A conference"}
        calls.keep([long])
        self.post("/api/phone/forget", {"at": long["at"], "number": long["number"]})
        self.assertEqual(len(kept()), 4)

    def test_bad_input_forgets_nothing(self):
        for body in ({}, {"all": "yes"}, {"all": 1}, {"at": 5}, {"number": "1"}, {"at": "5", "number": "1"}, {"at": None, "number": "1"}, {"at": 5, "number": ""}):
            with self.subTest(body):
                self.assertEqual(self.post("/api/phone/forget", body)[0], 400)
        for raw in ("", "[]", "all", '{"all": true', json.dumps({"all": True, "more": "x" * 1100})):
            with self.subTest(raw[:20]):
                self.assertEqual(self.post("/api/phone/forget", raw=raw)[0], 400)
        self.assertEqual(len(kept()), 4)

    def test_a_time_that_isnt_one_is_refused(self):
        for raw in ("1e30", "Infinity", "NaN"):
            with self.subTest(raw):
                self.assertEqual(self.post("/api/phone/forget", raw=f'{{"at": {raw}, "number": "1"}}')[0], 400)
        self.assertEqual(len(kept()), 4)

    def test_only_from_your_own_page(self):
        self.assertEqual(self.post("/api/phone/forget", {"all": True}, login=False)[0], 401)
        self.assertEqual(self.post("/api/phone/forget", {"all": True}, headers={"Sec-Fetch-Site": "same-site"})[0], 403)
        self.assertEqual(len(kept()), 4)


class Counting(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def days(self, first, last):
        return calls.days(first, last, HERE)

    def test_days(self):
        got = self.days(f"{Y}-05-10", f"{Y}-05-14")
        self.assertEqual([(c["day"][5:], c["name"], c["person"], c["them"], c["text"]) for c in got["items"]], [("05-10", "Mira Falk", card("Mira Falk"), False, ""), ("05-11", "0315550909", None, False, ""), ("05-12", "Mira Falk", card("Mira Falk"), False, "About the boat"), ("05-14", "Jonas Brandt", card("Jonas Brandt"), True, "")])
        self.assertEqual(got["total"], 4)

    def test_made_and_written_down_is_one_call(self):
        self.assertEqual(self.days(f"{Y}-05-12", f"{Y}-05-12")["total"], 1)
        calls.keep([{**DIALLED[2], "at": DIALLED[2]["at"] + 3600_000}])  # called again: that one wasn't written down
        self.assertEqual(self.days(f"{Y}-05-12", f"{Y}-05-12")["total"], 2)

    def test_a_day_ends_where_you_are(self):
        self.assertEqual(self.days(f"{P}-12-31", f"{P}-12-31")["total"], 1)
        self.assertEqual(self.days(f"{Y}-01-01", f"{Y}-01-01")["total"], 0)

    def test_most_are_counted_and_the_last_ones_shown(self):
        calls.keep([{"at": (at(f"{Y}-08-01") + n) * 1000, "number": f"031555{n:04d}"} for n in range(50)])
        got = self.days(f"{Y}-08-01", f"{Y}-08-01")
        self.assertEqual((got["total"], len(got["items"]), got["items"][-1]["number"]), (50, calls.SHOWN, "0315550049"))

    def test_year(self):
        got = calls.year(f"{Y}-01-01", f"{Y}-12-31", HERE)
        self.assertEqual((got["total"], got["them"], got["people"][0], got["months"]), (4, 1, ("Mira Falk", 2), [0, 0, 0, 0, 4, 0, 0, 0, 0, 0, 0, 0]))
        self.assertEqual(got["eras"], {5: {"total": 4, "some": ["Mira Falk", "0315550909", "Jonas Brandt"]}})
        self.assertEqual(got["busiest"][1], 1)
        self.assertIsNone(calls.year(f"{P}-01-01", f"{P}-02-01", HERE))

    def test_year_by_its_address(self):
        status, got = self.get("/api/year", part="calls", year=Y, tz=ZONE)
        self.assertEqual((status, got["found"]["total"]), (200, 4))

    def test_without_monica(self):
        with without("MONICA_URL"):
            self.assertEqual([c["day"][5:] for c in self.days(f"{Y}-01-01", f"{Y}-12-31")["items"]], ["05-10", "05-11", "05-12"])

    def test_monica_away(self):
        away.add("monica")
        self.assertEqual(self.days(f"{Y}-01-01", f"{Y}-12-31")["total"], 3)

    def test_without_an_address_book_it_says_the_name_it_was_called_by(self):
        no_address_book()
        got = self.days(f"{Y}-05-10", f"{Y}-05-14")["items"]
        self.assertEqual([(c["name"], c["person"]) for c in got if c["day"] in (f"{Y}-05-10", f"{Y}-05-14")], [("Mira F.", None), ("Jonas Brandt", 2)])


if __name__ == "__main__":
    unittest.main()
