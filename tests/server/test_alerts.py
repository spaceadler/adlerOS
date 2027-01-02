"""The morning's birthdays, which the register knows (register/contacts.py)."""
import datetime as dt
import unittest
from unittest import mock

from world import HERE, STORAGE, World, carddav

from features import alerts

BOOK = (("Ada Early", "1990-02-28"), ("Ada Early", "1990-02-28"), ("Leap Year", "2000-02-29"), ("No Year", "--02-28"), ("Old Book", "1800-02-28"), ("Other Day", "1990-03-01"), ("No Day", ""))


class Birthdays(World):
    def told(self, *day):
        said, kept = [], set()
        with mock.patch.object(alerts, "now", lambda: dt.datetime(*day, 9, tzinfo=HERE)), mock.patch.object(alerts, "carddav", lambda: ("http://book", "x")), \
                mock.patch.object(alerts, "was_told", kept.__contains__), mock.patch.object(alerts, "once", lambda k: k not in kept and not kept.add(k)), mock.patch.object(alerts, "notify", lambda *a: said.append(a)):
            alerts.check_contacts()
            alerts.check_contacts()
        return said

    def setUp(self):
        super().setUp()
        for f in (STORAGE / "Contacts").rglob("*.vcf"):
            f.unlink()
        folder = next(d for d in (STORAGE / "Contacts", *(STORAGE / "Contacts").iterdir()) if d.is_dir())
        for n, (name, born) in enumerate(BOOK):
            (folder / f"c{n}.vcf").write_text(f"BEGIN:VCARD\r\nVERSION:3.0\r\nUID:c{n}\r\nFN:{name}\r\n{f'BDAY:{born}' if born else 'NOTE:x'}\r\nEND:VCARD\r\n", newline="")
        carddav._carddav.update(key=None)

    def test_each_once_with_the_age(self):
        self.assertEqual(self.told(2027, 2, 28), [("contacts", f"It's {n}'s birthday", t, "app:contacts") for n, t in (("Ada Early", "Turning 37 today"), ("Leap Year", "Turning 27 today"), ("No Year", "Today"), ("Old Book", "Today"))])

    def test_29_february_in_its_own_year(self):
        self.assertEqual([w[1] for w in self.told(2028, 2, 28)], ["It's Ada Early's birthday", "It's No Year's birthday", "It's Old Book's birthday"])
        self.assertEqual([w[1:3] for w in self.told(2028, 2, 29)], [("It's Leap Year's birthday", "Turning 28 today")])

    def test_nobody(self):
        self.assertEqual(self.told(2027, 6, 1), [])


if __name__ == "__main__":
    unittest.main()
