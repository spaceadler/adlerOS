"""Who you were with, and you and one person over the years."""
import unittest

from world import DATA, HERE, MIRA, MIRA_AGAIN, P, World, Y, ZONE, asked, away, card, company, event, more_events, no_address_book, options, photo, without, write
import world

EMAILS, PHONES = ["mira@example.org"], ["079 555 01 01"]


class With(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def days(self, first, last):
        return company.days(first, last, HERE)

    def test_days(self):
        got = self.days(f"{Y}-05-10", f"{Y}-05-16")
        self.assertEqual([(p["name"], p["id"], p["days"], p["how"]) for p in got["items"]], [("Mira Falk", card("Mira Falk"), 4, ["calls", "events", "photos", "together"]), ("Jonas Brandt", card("Jonas Brandt"), 3, ["events", "calls", "together"]),
                                                                                              ("Lena Ott", card("Lena Ott"), 1, ["events"]), ("Ravi Stone", None, 1, ["photos"])])
        self.assertEqual(got["total"], 4)

    def test_you_arent_company(self):
        self.assertNotIn("Toni Sample", [p["name"] for p in self.days(f"{Y}-05-01", f"{Y}-05-31")["items"]])
        write("mail.json", {"accounts": []})  # nothing says who you are any more
        self.assertIn("Toni Sample", [p["name"] for p in self.days(f"{Y}-05-01", f"{Y}-05-31")["items"]])

    def test_a_first_name_two_people_have_is_nobody(self):
        self.assertEqual(self.days(f"{Y}-05-13", f"{Y}-05-13")["total"], 0)

    def test_a_name_two_contacts_have_is_nobody(self):
        """Nor is an address two have; the first name they share isn't the one's either."""
        file = world.STORAGE / "Contacts" / "people.vcf"
        file.write_text(file.read_text() + "BEGIN:VCARD\r\nVERSION:3.0\r\nUID:card-mira-0002\r\nFN:Mira Falk\r\nEND:VCARD\r\nBEGIN:VCARD\r\nVERSION:3.0\r\nUID:card-office-0001\r\nFN:The Office\r\nEMAIL:jonas@example.org\r\nEND:VCARD\r\n", newline="")
        world.carddav._carddav.update(key=None)
        names = company.named(company.everybody())
        self.assertEqual((names.get(("mira", "falk")), names.get(("mira",)), names["toni",]), (None, None, (card("Toni Sample"), "Toni Sample")))
        got = company.with_you(f"{Y}-05-10", f"{Y}-05-12", HERE)
        self.assertEqual({who for _, who, name, how in got if how in ("photos", "events")}, {None})  # a face nobody is linked to
        self.assertEqual([x for x in got if x[3] == "events"], [])

    def test_a_birthday_isnt_being_with_them(self):
        self.assertEqual([p["name"] for p in self.days(f"{Y}-05-14", f"{Y}-05-14")["items"]], ["Jonas Brandt"])  # his call

    def test_an_event_after_midnight_is_the_new_day(self):
        more_events(event("ev-late-0001", "Supper with Mira", f"{Y}0525T003000", f"{Y}0525T013000"))
        self.assertEqual([self.days(f"{Y}-05-{d}", f"{Y}-05-{d}")["total"] for d in (24, 25, 26)], [0, 1, 0])
        self.assertEqual(company.with_you(f"{Y}-05-25", f"{Y}-05-25", HERE), [(f"{Y}-05-25", card("Mira Falk"), "Mira Falk", "events")])

    def test_what_hasnt_happened_yet_doesnt_count(self):
        soon = world.TODAY + world.dt.timedelta(days=2)
        self.assertEqual(self.days(soon.isoformat(), soon.isoformat())["total"], 0)

    def test_a_photo_after_midnight_is_the_new_day(self):
        self.assertEqual((self.days(f"{Y}-06-30", f"{Y}-06-30")["total"], self.days(f"{Y}-07-01", f"{Y}-07-01")["total"]), (0, 1))

    def test_photos_that_come_in_pages(self):
        options["page"] = 2
        self.assertEqual(self.days(f"{Y}-05-10", f"{Y}-05-16")["items"][0]["days"], 4)

    def test_a_face_you_linked_yourself(self):
        write("contacts-faces.json", {card("Lena Kern"): world.RAVI})
        self.assertIn(("Lena Kern", card("Lena Kern")), [(p["name"], p["id"]) for p in self.days(f"{Y}-05-11", f"{Y}-05-11")["items"]])

    def test_an_app_thats_away_leaves_the_others(self):
        away.add("immich")
        got = self.days(f"{Y}-05-10", f"{Y}-05-16")["items"]
        self.assertEqual([(p["name"], p["how"]) for p in got], [("Jonas Brandt", ["events", "calls", "together"]), ("Mira Falk", ["calls", "events", "together"]), ("Lena Ott", ["events"])])
        away.add("monica")
        world.forget_kept()
        self.assertEqual([(p["name"], p["days"]) for p in self.days(f"{Y}-05-10", f"{Y}-05-16")["items"]], [("Mira Falk", 2), ("Jonas Brandt", 1), ("Lena Ott", 1)])

    def test_only_photos(self):
        (DATA / "calls.db").unlink()
        with without("MONICA_URL"):
            self.assertEqual(self.days(f"{Y}-07-01", f"{Y}-07-01")["items"], [{"id": card("Jonas Brandt"), "name": "Jonas Brandt", "days": 1, "how": ["photos"]}])

    def test_year(self):
        got = company.year(f"{Y}-01-01", f"{Y}-12-31", HERE)
        self.assertEqual((got["total"], got["days"]), (4, 8))
        self.assertEqual(got["people"], [["Mira Falk", 5, card("Mira Falk")], ["Jonas Brandt", 4, card("Jonas Brandt")], ["Lena Ott", 1, card("Lena Ott")], ["Ravi Stone", 1, None]])
        self.assertEqual(got["eras"], {5: {"total": 4, "some": ["Mira Falk", "Jonas Brandt", "Lena Ott"]}, 7: {"total": 1, "some": ["Jonas Brandt"]}})
        self.assertIsNone(company.year(f"{P}-01-01", f"{P}-01-31", HERE))

    def test_year_and_a_trips_part_by_their_addresses(self):
        status, got = self.get("/api/year", part="people", year=Y, tz=ZONE)
        self.assertEqual((status, got["found"]["total"]), (200, 4))
        status, got = self.get("/api/trips/part", id="t1", part="people", tz=ZONE)
        self.assertEqual((status, [p[:2] for p in got["found"]["people"]]), (200, [["Mira Falk", 2], ["Ravi Stone", 1]]))


class Over(World):
    def setUp(self):
        super().setUp()
        self.dialled()

    def mira(self, emails=EMAILS, phones=PHONES):
        return company.over("Mira Falk", emails, HERE, card("Mira Falk"), phones)

    def test_years(self):
        got = self.mira()
        self.assertEqual(got["years"], [{"year": Y, "days": 5, "photos": 4, "events": 1, "calls": 2, "together": 1}, {"year": P, "days": 2, "photos": 1, "events": 0, "calls": 1, "together": 0}])
        self.assertEqual((got["since"], got["days"]), (f"{P}-08-02", 7))

    def test_trips_and_towns(self):
        got = self.mira()
        self.assertEqual(got["trips"], [{"id": "t1", "title": "Two lakes", "from": f"{Y}-05-09", "to": f"{Y}-05-11", "days": 2}, {"id": "t2", "title": "Old town", "from": f"{P}-08-02", "to": f"{P}-08-02", "days": 1}])
        self.assertEqual(got["towns"], [["Lucerne", 3], ["Bern", 1]])

    def test_only_their_photos_are_asked_for(self):
        self.mira()
        self.assertEqual([b["personIds"] for app, path, b in asked if path == "search/metadata"], [[MIRA]])

    def test_found_by_their_address_in_an_event(self):
        got = company.over("Jonas Brandt", ["jonas@example.org"], HERE, card("Jonas Brandt"), [])
        self.assertEqual(got["years"], [{"year": Y, "days": 4, "photos": 1, "events": 1, "calls": 1, "together": 1}])

    def test_an_app_thats_away_leaves_the_others(self):
        away.add("immich")
        self.assertEqual(self.mira()["years"], [{"year": Y, "days": 3, "events": 1, "calls": 2, "together": 1}, {"year": P, "days": 1, "events": 0, "calls": 1, "together": 0}])
        away.add("monica")
        world.forget_kept()
        self.assertEqual([y["days"] for y in self.mira()["years"]], [2, 1])

    def test_someone_who_is_in_immich_twice(self):
        write("contacts-faces.json", {card("Mira Falk"): MIRA_AGAIN})
        self.assertNotIn("photos", self.mira()["years"][0])
        with world.mock.patch.dict(world.NAMES, {MIRA_AGAIN: "MIRA  falk"}), world.mock.patch.object(world, "PHOTOS", [*world.PHOTOS, photo(8, f"{Y}-05-10", "14:00", [MIRA_AGAIN], "Bern"), photo(9, f"{Y}-05-10", "15:00", [MIRA, MIRA_AGAIN], "Bern")]):
            write("contacts-faces.json", {})
            world.forget_kept()
            self.assertEqual(self.mira()["years"][0]["photos"], 6)  # the one with both is one photo

    def test_monicas_person_without_an_address_book(self):
        no_address_book()
        got = company.over("Mira Falk", EMAILS, HERE, "1", PHONES)["years"][0]
        self.assertEqual({k: got[k] for k in got if k != "calls"}, {"year": Y, "days": 5, "photos": 4, "events": 1, "together": 1})

    def test_made_and_written_down_is_one_call_without_an_address_book(self):
        no_address_book()
        self.assertEqual(company.over("Mira Falk", EMAILS, HERE, "1", PHONES)["years"][0]["calls"], 2)

    def test_nobody_youve_met(self):
        self.assertEqual(company.over("Lena Kern", [], HERE, card("Lena Kern"), []), {"since": None, "days": 0, "years": [], "trips": [], "towns": []})


class Address(World):
    """/api/contacts/together, part=over."""

    def over(self, **query):
        return self.get("/api/contacts/together", **{"part": "over", "name": "Mira Falk", "tz": ZONE, **query})

    def test_over(self):
        self.dialled()
        status, got = self.over(key=card("Mira Falk"), emails="mira@example.org", phones="+41795550101,0315559999")
        self.assertEqual((status, got["days"], [y["year"] for y in got["years"]]), (200, 7, [Y, P]))

    def test_found_by_the_number_alone(self):
        self.dialled()
        no_address_book()
        status, got = self.over(key="99", phones="0315550909")
        self.assertEqual((status, got["years"][0]["calls"]), (200, 1))

    def test_bad_input(self):
        self.assertEqual(self.over(name=" ")[0], 400)
        self.assertEqual(self.over(part="everything")[0], 400)
        self.assertEqual(self.ask("GET", "/api/contacts/together", part="over")[0], 400)
        self.assertEqual(self.ask("GET", "/api/contacts/together", login=False, part="over", name="Mira Falk")[0], 401)

    def test_odd_input_is_answered(self):
        for odd in ({"key": "no such one"}, {"key": ""}, {"phones": ",,x,"}, {"emails": ",,"}, {"tz": "Nowhere/Town"}, {"phones": "9" * 5000}, {"name": "x" * 500}, {"name": "%_' \"<b>"}):
            with self.subTest(odd):
                status, got = self.over(**odd)
                self.assertEqual((status, set(got)), (200, {"since", "days", "years", "trips", "towns"}))

    def test_the_other_parts_still_answer(self):
        status, got = self.over(part="events", name="Jonas Brandt", emails="jonas@example.org")
        self.assertEqual((status, got["times"]), (200, 1))
        status, got = self.over(part="photos")
        self.assertEqual((status, got["person"], len(got["items"])), (200, MIRA, 5))


if __name__ == "__main__":
    unittest.main()
