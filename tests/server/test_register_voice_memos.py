"""Voice memos in the register."""
import os
import time
import unittest

from world import HERE, STORAGE, World, Y

import register

APPS = ("voice-memos",)


class Memos(World):
    def test_find_get_and_between(self):
        one, = register.find("IDEA", HERE, apps=APPS)[0]["voice-memos"]
        self.assertEqual((one.kind, one.key, one.title, one.start, one.outside), ("memo", "/user/Voice Memos/Idea.m4a", "Idea", f"{Y}-05-10T12:00:00+02:00", True))
        self.assertEqual(register.get("memo", one.key, HERE), one)
        self.assertIsNone(register.get("memo", "/user/Voice Memos/../News/feeds.opml", HERE))
        self.assertEqual([t.title for t in register.between(f"{Y}-01-01", f"{Y}-12-31", HERE, apps=APPS)[0]["voice-memos"]], ["Song", "Idea"])

    def test_lately(self):
        name, now = "'; DROP TABLE x;--\n<img src=x>", time.time()
        new = STORAGE / "Voice Memos" / f"{name}.m4a"
        new.write_bytes(b"x")
        os.utime(new, (now - 60, now - 60))
        got, = register.lately(now - 3600, HERE, apps=APPS)[0]["voice-memos"]
        self.assertEqual((got.event, got.thing.title, got.thing.key), ("recorded", "'; DROP TABLE x;-- <img src=x>", f"/user/Voice Memos/{name}.m4a"))
        self.assertEqual(register.lately(now - 7200, HERE, apps=APPS)[0]["voice-memos"], [got])
        self.assertEqual(register.lately(now - 30, HERE, apps=APPS)[0]["voice-memos"], [])

    def test_no_folder(self):
        for f in (STORAGE / "Voice Memos").iterdir():
            f.unlink()
        (STORAGE / "Voice Memos").rmdir()
        self.assertEqual(register.find("x", HERE, apps=APPS), ({"voice-memos": []}, {}))


if __name__ == "__main__":
    unittest.main()
