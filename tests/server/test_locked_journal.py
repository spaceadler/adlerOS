"""A locked part of the journal, and one whose lock can't be read: readable
files left in it are for the Journal window and nobody else."""
import json
import os
import unittest

from world import HERE, STORAGE, World, Y

import register
from core.settings import save_settings
from features import lookback, year_apps, years
from features.journal import journal_search, sections
from features.journal_numbers import numbers, remembered

SECRET, DAY = "marmalade", f"{Y}-05-10"
LOCK = {"v": 1, "iterations": 200000, "salt": "A" * 24, "iv": "A" * 16, "key": "A" * 64}
TEXT = f"---\nmood: {SECRET}\ntags: {SECRET}\n---\n# {SECRET}\n- [x] Hid the {SECRET}\n\nAbout {SECRET}, at length"


class Locked(World):
    def setUp(self):
        super().setUp()
        top = STORAGE / "Notes" / "Journal"
        for path, text in ((f"Diary/{DAY}.md", "- [x] Oiled the oars\n\nRowed"), (f"Dreams/{DAY}.md", TEXT), (f"Dreams/deeper/{DAY}.md", TEXT), ("Dreams/.journal-lock.json", json.dumps(LOCK)), (f"Broken/{DAY}.md", TEXT), ("Broken/.journal-lock.json", "{"), (f"Lost/{DAY}.md", TEXT)):
            (top / path).parent.mkdir(parents=True, exist_ok=True)
            (top / path).write_text(text)
        os.symlink("nowhere", top / "Lost" / ".journal-lock.json")
        save_settings({"journalFolder": "/user/Notes/Journal", "vaults": ["/user/Notes"]})

    def quiet(self, said, what):
        said = json.dumps(said, default=str)
        for word in (SECRET, "Dreams", "Broken", "Lost"):
            self.assertNotIn(word, said, what)

    def test_the_window_still_has_them(self):
        locks = {p["id"]: p["lock"] for p in sections()[3]}
        self.assertEqual((locks["Diary"], locks["Dreams"], locks["Broken"], locks["Lost"]), (None, LOCK, False, False))
        self.assertEqual(len(self.get("/api/journal/search", q=SECRET)[1]["hits"]), 4)

    def test_your_year_and_looking_back(self):
        got = numbers(f"{Y}-01-01", f"{Y}-12-31")
        self.assertEqual((got["entries"], sorted(got.pop("locked"))), (1, ["Broken", "Dreams", "Lost"]))  # that they're locked is all it says
        self.quiet(got, "numbers")
        self.quiet(remembered(f"{Y}-01-01", f"{Y}-12-31"), "remembered")
        self.assertEqual(lookback.lookback("journal", DAY, DAY, str(HERE))["entries"], 1)
        self.assertEqual(year_apps.ticked(DAY, DAY), [(DAY, "Oiled the oars")])
        (STORAGE / "Notes" / "Journal" / "Broken" / "1990-01-01.md").write_text("x")
        self.assertEqual(next(iter(years.firsts()))(), DAY)

    def test_search_and_luna(self):
        self.assertEqual(self.get("/api/search/inside", q=SECRET, tz=str(HERE), **{"in": "notes"})[1]["items"], [])
        self.assertEqual(self.get("/api/notes/search", vault="/user/Notes", q=SECRET)[1]["hits"], [])
        self.assertEqual(len(self.get("/api/notes/search", vault="/user/Notes", q="rowed")[1]["hits"]), 1)
        files = {f["path"]: f for f in self.get("/api/notes/index", vault="/user/Notes")[1]["files"]}
        self.assertEqual(files[f"Journal/Diary/{DAY}.md"]["ticks"], [1, 0])
        self.assertEqual((files[f"Journal/Dreams/{DAY}.md"]["front"], files[f"Journal/Dreams/{DAY}.md"]["headings"], files[f"Journal/Dreams/{DAY}.md"]["words"]), ("", [], 0))
        self.assertNotIn(SECRET, json.dumps(files))

    def test_an_ai_and_the_register(self):
        self.assertEqual(journal_search(SECRET), [])
        self.assertEqual(self.tool("journal_search", words=SECRET)["entries"], [])
        self.assertEqual(len(self.tool("journal_search", words="rowed")["entries"]), 1)
        got = self.tool("journal_entries", **{"from": DAY, "to": DAY})["entries"]
        self.assertEqual([e["part"] for e in got], ["Diary"])
        self.assertEqual(register.find(SECRET, HERE, apps=("journal",))[0], {"journal": []})
        self.assertEqual(len(register.between(DAY, DAY, HERE, apps=("journal",))[0]["journal"]), 1)


if __name__ == "__main__":
    unittest.main()
