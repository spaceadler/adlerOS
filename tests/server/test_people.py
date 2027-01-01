"""One person, one id: who an address, a number, a name or a face belongs to."""
import json
import unittest
from unittest import mock

from world import DATA, JONAS, MIRA, MIRA_AGAIN, NOBODY, STORAGE, World, asked, away, card, carddav, no_address_book, without

from features import faces, people

HOSTILE = "x'); DROP TABLE people;--\r\n<img src=x onerror=alert(1)>"


def book(more):
    """Some more cards in the address book."""
    with open(STORAGE / "Contacts" / "people.vcf", "a", newline="") as f:
        for uid, name, lines in more:
            f.write(f"BEGIN:VCARD\r\nVERSION:3.0\r\nUID:{uid}\r\nFN:{name}\r\n{lines}END:VCARD\r\n")
    carddav._carddav.update(key=None)
    people.forget()


class Who(World):
    def test_by_address_number_name_and_face(self):
        mira = card("Mira Falk")
        for kind, account in (("email", " MIRA@example.org "), ("number", "0795550101"), ("number", "+41 79 555 01 01"), ("name", "mira  falk"), ("face", MIRA)):
            self.assertEqual(people.who(kind, account), mira, (kind, account))
        self.assertEqual(people.who("face", JONAS), card("Jonas Brandt"))  # two spaces in Immich

    def test_nobody(self):
        for kind, account in (("email", "who@example.org"), ("number", "117"), ("number", ""), ("name", "Mira"), ("name", "Lena"), ("face", NOBODY), ("face", MIRA_AGAIN), ("whatsapp", "41795550101"), ("email", None), ("name", HOSTILE)):
            self.assertIsNone(people.who(kind, account), (kind, account))

    def test_what_two_have_is_nobodys(self):
        book([("card-home-1", "Ada Reed", "TEL:041 555 77 77\r\nEMAIL:family@example.org\r\n"), ("card-home-2", "Ben Reed", "TEL:+41 41 555 77 77\r\nEMAIL:family@example.org\r\n"), ("card-lena-3", "Lena Ott", "")])
        for kind, account in (("number", "0415557777"), ("email", "family@example.org"), ("name", "Lena Ott")):
            self.assertIsNone(people.who(kind, account), (kind, account))
            self.assertEqual(len(people.suggestions(kind, account)), 2, (kind, account))

    def test_the_face_you_picked(self):
        mira = card("Mira Falk")
        faces.pick(mira, MIRA_AGAIN)
        people.forget()
        self.assertEqual((people.who("face", MIRA_AGAIN), people.who("face", MIRA)), (mira, None))
        faces.pick(mira, "")
        people.forget()
        self.assertEqual((people.who("face", MIRA_AGAIN), people.who("face", MIRA)), (None, None))

    def test_monicas_people_without_an_address_book(self):
        no_address_book()
        people.forget()
        self.assertEqual((people.who("name", "Mira Falk"), people.who("face", MIRA), people.who("number", "0795550101")), ("1", "1", None))


class Confirmed(World):
    def test_it_beats_everything(self):
        mira, jonas = card("Mira Falk"), card("Jonas Brandt")
        people.confirm("email", "Mira@example.org", jonas)
        people.confirm("whatsapp", "41790000000@s", mira)
        people.confirm("name", "Mira", mira)
        people.confirm("number", "+41 79 555 01 01", "")
        self.assertEqual([people.who(*x) for x in (("email", "mira@example.org"), ("whatsapp", "41790000000@s"), ("name", "MIRA"), ("number", "0795550101"))], [jonas, mira, mira, None])
        self.assertEqual(people.suggestions("number", "0795550101"), [])  # you said nobody
        people.confirm("email", "mira@example.org", None)
        self.assertEqual(people.who("email", "mira@example.org"), mira)
        self.assertEqual((DATA / "people.json").stat().st_mode & 0o777, 0o600)

    def test_one_whose_contact_is_gone(self):
        (DATA / "people.json").write_text(json.dumps([{"kind": "email", "account": "mira@example.org", "person": "0" * 16}, 5, {"kind": "email"}]))
        people.forget()
        self.assertEqual(people.who("email", "mira@example.org"), card("Mira Falk"))

    def test_what_makes_no_sense(self):
        for given in (("E-mail", "a", None), ("email", "", None), ("email", "x" * 301, None), ("email", 5, None), ("number", "12", None), ("email", "a@example.org", "nobody")):
            with self.assertRaises(ValueError):
                people.confirm(*given)
        self.assertFalse((DATA / "people.json").exists())
        for wrong in ("{", "{}", "5"):
            (DATA / "people.json").write_text(wrong)
            self.assertEqual(people.confirmed(), {})

    def test_hostile_text_is_only_text(self):
        people.confirm("signal", HOSTILE, card("Mira Falk"))
        self.assertEqual(people.who("signal", HOSTILE), card("Mira Falk"))


class Asking(World):
    def test_once_for_many(self):
        with mock.patch.object(carddav, "carddav_books", wraps=carddav.carddav_books) as books:
            for n in range(200):
                people.who("email", f"{n}@example.org")
                people.who("face", f"{n}")
        self.assertEqual(books.call_count, 1)
        self.assertEqual(len([a for a in asked if a[:2] == ("immich", "people")]), 1)

    def test_apps_that_are_away(self):
        away.add("immich")
        for _ in range(5):
            self.assertIsNone(people.who("face", MIRA))
        self.assertEqual((len(asked), people.who("name", "Mira Falk")), (1, card("Mira Falk")))
        people.forget()
        with mock.patch.object(people.company, "carddav_state", side_effect=OSError("away")) as state:
            for _ in range(5):
                self.assertIsNone(people.who("name", "Mira Falk"))
            self.assertEqual(state.call_count, 1)

    def test_none_set_up(self):
        no_address_book()
        people.forget()
        with without("IMMICH_URL", "MONICA_URL"):
            self.assertEqual([people.who("name", "Mira Falk"), people.who("face", MIRA), people.contacts()], [None, None, {}])


class Found(World):
    def test_you_are_left_out(self):
        pairs = [("email", "toni@example.org", "Toni"), ("email", "jonas@example.org", ""), ("email", "jonas@example.org", "J"), ("email", "new@example.org", "New\r\nOne"), ("email", "", "")]
        self.assertEqual(people.found(pairs), ((card("Jonas Brandt"),), ("New One",)))

    def test_suggestions_are_never_answers(self):
        for kind, account, name, found in (("email", "mira.falk@example.net", "", "Mira Falk"), ("email", "m@example.net", "Mira Falk", "Mira Falk"), ("name", "Mira", "", "Mira Falk"), ("signal", "abc", "Jonas", "Jonas Brandt")):
            self.assertIsNone(people.who(kind, account))
            got = people.suggestions(kind, account, name)
            self.assertEqual([(s["id"], s["name"]) for s in got], [(card(found), found)], (kind, account))
        self.assertEqual(people.suggestions("email", "lena@example.net"), [])  # there are two
        self.assertEqual(people.suggestions("email", "mira@example.org"), [])  # known already
        self.assertEqual(people.suggestions("signal", "abc", HOSTILE), [])


if __name__ == "__main__":
    unittest.main()
