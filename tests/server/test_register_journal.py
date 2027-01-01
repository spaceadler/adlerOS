"""The journal in the register: days, never words."""
import json
import unittest
from unittest import mock

from world import HERE, STORAGE, World, Y

import register
from core.settings import save_settings
from register import journal

SECRET = "nobody reads this"
LOCK = {"v": 1, "iterations": 200000, "salt": "A" * 24, "iv": "A" * 16, "key": "A" * 64}


class Journal(World):
    def setUp(self):
        super().setUp()
        top = STORAGE / "Journal"
        for path, text in ((f"Diary/{Y}-05-10.md", f"---\nmood: {SECRET}\n---\nRowed today, {SECRET}"), (f"Diary/{Y}-05-11 {SECRET}.md", "'); DROP TABLE x;--"), (f"Diary/{SECRET}.md", SECRET), (f"Months/{Y}-02.md", SECRET),
                           (f"Dreams/{Y}-05-10.md", f"left open, {SECRET}"), (f"Dreams/{Y}-05-11.md.locked", "adleros-journal-1\nxx"), ("Dreams/.journal-lock.json", json.dumps(LOCK)),
                           (f"Broken/{Y}-05-10.md", SECRET), ("Broken/.journal-lock.json", "{")):
            (top / path).parent.mkdir(parents=True, exist_ok=True)
            (top / path).write_text(text)
        save_settings({"journalFolder": "/user/Journal"})

    def ask(self, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=("journal",))
        self.assertEqual(without, {})
        return got["journal"]

    def test_days_and_no_words(self):
        got = self.ask("between", f"{Y}-01-01", f"{Y}-12-31")
        self.assertEqual([(t.title, t.start, t.end, t.about) for t in got], [(f"Months, February {Y}", f"{Y}-02-01", f"{Y}-02-{29 if Y % 4 == 0 else 28}", "3 words"), (f"Diary, 10 May {Y}", f"{Y}-05-10", "", "5 words"), (f"Diary, 11 May {Y}", f"{Y}-05-11", "", "4 words")])
        self.assertEqual(got[1].key, f"/user/Journal/Diary/{Y}-05-10.md")
        for t in got + self.ask("find", "nobody reads") + self.ask("find", "rowed"):
            said = t.said()
            self.assertNotIn(SECRET, json.dumps({k: v for k, v in said.items() if k != "key"}))
            self.assertNotIn("Rowed", json.dumps(said))
            self.assertEqual(register.get("entry", t.key, HERE), t)
        self.assertTrue(register.APPS["journal"].private)

    def test_nothing_from_a_locked_part(self):
        everything = json.dumps([t.said() for t in self.ask("between", f"{Y}-01-01", f"{Y}-12-31") + self.ask("find", "nobody") + self.ask("find", "dreams") + self.ask("find", "broken") + self.ask("find", str(Y))])
        self.assertNotIn("Dreams", everything)
        self.assertNotIn("Broken", everything)
        for part in ("Dreams", "Broken"):
            self.assertIsNone(register.get("entry", f"/user/Journal/{part}/{Y}-05-10.md", HERE))
        self.assertIsNone(register.get("entry", f"/user/Journal/Dreams/{Y}-05-11.md.locked", HERE))

    def test_away_or_none(self):
        with mock.patch.object(journal, "sections", side_effect=OSError("away")):
            self.assertEqual(register.find("kayak", HERE, apps=("journal", "trips"))[1], {"journal": "didn't answer"})
        with mock.patch.object(journal, "sections", lambda: (None, None, False, [])):
            self.assertEqual(register.find("kayak", HERE, apps=("journal",)), ({}, {"journal": "not set up"}))


if __name__ == "__main__":
    unittest.main()
