"""Luna's notes and the files in the register, and the ones that never are."""
import json
import os
import unittest
from unittest import mock

from world import HERE, STORAGE, World, Y, at

import register
from core.settings import save_settings
from features import search
from register import notes

HOSTILE = "x'); DROP TABLE notes;-- <script>alert(1)</script>"
SECRET = "marmalade"


class Yours(World):
    def setUp(self):
        super().setUp()
        for path, text in (("Notes/Boat.md", f"# Boat\nPaint the boat red\n{HOSTILE}"), ("Notes/Lake/Trip.md", "By boat"), ("Notes/Bank password.md", "boat marmalade"), ("Notes/.hidden/Old.md", "boat marmalade"),
                           (f"Notes/Journal/Diary/{Y}-05-10.md", "boat marmalade"), (f"Notes/Journal/Dreams/{Y}-05-10.md", "boat marmalade"), ("Notes/Journal/Dreams/.journal-lock.json", "{"), ("Notes/Journal/boat.jpg", "x"),
                           ("Notes/Old journal/Dreams/2020-01-01.md", "boat marmalade"), ("Notes/Old journal/Dreams/.journal-lock.json", "{}"), ("Papers/boat plan.pdf", "x"), ("Papers/boat.env", "x"), ("Papers/boat.key", "x"), ("Papers/secret/boat.txt", "x")):
            (STORAGE / path).parent.mkdir(parents=True, exist_ok=True)
            (STORAGE / path).write_text(text)
            os.utime(STORAGE / path, (at(f"{Y}-05-10"),) * 2)
        os.symlink(STORAGE / "Papers" / "boat.key", STORAGE / "Papers" / "boat picture.png")
        os.symlink("/etc/passwd", STORAGE / "Papers" / "boat list.txt")
        save_settings({"vaults": ["/user/Notes", "/user/Notes/Lake"]})
        paths, keys = search.index_places()
        p = mock.patch.dict(search._search, paths=[*paths, "/root/boat.pdf"], keys=[*keys, "boat pdf"], at=1.0)
        p.start()
        self.addCleanup(p.stop)

    def look(self, app, what, *args):
        got, without = getattr(register, what)(*args, HERE, apps=(app,))
        self.assertEqual(without, {})
        return got[app]

    def test_notes(self):
        a, b = self.look("luna", "find", "boat")
        self.assertEqual((a.kind, a.key, a.title, a.at, a.start, a.outside), ("note", "/user/Notes/Boat.md", "Boat", {}, f"{Y}-05-10T12:00:00+02:00", False))
        self.assertEqual((b.key, b.about), ("/user/Notes/Lake/Trip.md", "By boat"))
        self.assertEqual(self.look("luna", "find", "drop table")[0].about, HOSTILE)
        self.assertEqual(register.get("note", a.key, HERE).title, "Boat")
        self.assertEqual([t.title for t in self.look("luna", "between", f"{Y}-05-10", f"{Y}-05-10")], ["Boat", "Trip"])
        self.assertEqual(self.look("luna", "between", f"{Y}-05-11", f"{Y}-05-20"), [])

    def test_what_never_is(self):
        said = [self.look("luna", "find", SECRET), self.look("luna", "between", f"{Y}-05-10", f"{Y}-05-10"), self.look("files", "find", "boat")]
        self.assertNotIn(SECRET, json.dumps([t.said() for list_ in said for t in list_]))
        self.assertEqual(said[0], [])
        for path in ("/user/Notes/Bank password.md", "/user/Notes/.hidden/Old.md", f"/user/Notes/Journal/Diary/{Y}-05-10.md", "/user/Notes/Old journal/Dreams/2020-01-01.md", "/user/Notes/Gone.md", "/user/Notes", "/user/../etc/x.md", "x.md", ""):
            self.assertIsNone(register.get("note", path, HERE), path)
        for path in ("/user/Papers/boat.env", "/user/Papers/boat.key", "/user/Papers/boat picture.png", "/user/Papers/boat list.txt", "/user/Papers/secret/boat.txt", "/user/Notes/Journal/boat.jpg", "/user/Notes/Boat.md", "/user/Papers", "/root/boat.pdf", "/user/gone.pdf", "x\0"):
            self.assertIsNone(register.get("file", path, HERE), path)

    def test_files(self):
        got, = self.look("files", "find", "boat")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.about), ("file", "/user/Papers/boat plan.pdf", "boat plan.pdf", {"kind": "pdf"}, "/user/Papers"))
        self.assertEqual(register.get("file", got.key, HERE), got)

    def test_none_and_away(self):
        with mock.patch.object(notes, "vault_list", lambda: []):
            self.assertEqual(register.find("boat", HERE, apps=("luna",)), ({}, {"luna": "not set up"}))
        with mock.patch.object(notes, "vault_search", side_effect=OSError("disk")):
            self.assertEqual(register.find("boat", HERE, apps=("luna", "files"))[1], {"luna": "didn't answer"})


if __name__ == "__main__":
    unittest.main()
