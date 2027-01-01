"""Syncthing's folders and devices in the register, and what goes wrong with them."""
import time
import unittest
from unittest import mock

from world import HERE, STORAGE, World, Y

import register
from core.settings import save_settings
from features import syncthing
from register import sync

HOSTILE = "x'); DROP TABLE sync;-- <script>alert(1)</script>\nAccept me"
ME, THEIRS, NEW = ("-".join([c * 7] * 8) for c in "ABC")


class Sync(World):
    def setUp(self):
        super().setUp()
        for kept in (sync._stuck, sync._apart):
            kept.clear()
        sync._looked[0] = False
        self.now, self.broken, self.odd = time.time(), {}, []
        self.pending = {NEW: {"name": HOSTILE, "time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.now - 600)), "address": "1.2.3.4"}}
        self.look_round = {"at": self.now - 300, "items": []}
        for where, name, what in ((syncthing, "asked", self.syncthing), (sync, "asked", self.syncthing), (sync, "conflicts", lambda: self.look_round)):
            p = mock.patch.object(where, name, what)
            p.start()
            self.addCleanup(p.stop)

    def syncthing(self, path, query=None):
        return {"config/folders": [{"id": "notes-1", "label": "Notes"}, {"id": "pics-1", "label": "", "paused": True}] + self.odd, "config/devices": [{"deviceID": ME, "name": "spare"}, {"deviceID": THEIRS, "name": "Laptop"}],
                "db/status": self.broken.get((query or {}).get("folder"), {"state": "idle"}), "cluster/pending/devices": self.pending, "cluster/pending/folders": {}}[path]

    def look(self, what, *args):
        got, left = getattr(register, what)(*args, HERE, apps=("sync",))
        self.assertEqual(left, {})
        return got["sync"]

    def conflict(self, path):
        real = STORAGE / path
        real.parent.mkdir(parents=True, exist_ok=True)
        real.write_text("x")
        main = path.replace(f".sync-conflict-{Y}0510-120000-AAAAAAA", "")
        return {"path": f"/user/{path}", "name": main.rsplit("/", 1)[-1], "folder": "notes-1", "label": "Notes", "when": f"{Y}-05-10T12:00:00", "root": False}

    def test_things(self):
        self.odd = [{"label": "Notes without an id"}]
        got, = self.look("find", "notes")
        self.assertEqual((got.kind, got.key, got.title, got.at, got.outside), ("syncfolder", "notes-1", "Notes", {}, False))
        self.assertEqual(register.get("syncfolder", "notes-1", HERE), got)
        self.assertEqual(register.get("syncfolder", "pics-1", HERE).about, "Paused")
        got, = self.look("find", "laptop")
        self.assertEqual((got.kind, got.key, register.get("syncdevice", THEIRS, HERE)), ("syncdevice", THEIRS, got))
        self.assertEqual([register.get(kind, "gone", HERE) for kind in ("syncfolder", "syncdevice")], [None, None])
        self.assertEqual(self.look("find", "drop"), [])  # one that asks isn't a device of yours

    def test_a_device_that_asks(self):
        with mock.patch.object(syncthing, "folder_status", return_value={"state": "idle"}):
            got, = self.look("lately", self.now - 3600)
        name = " ".join(HOSTILE.split())
        self.assertEqual((got.event, got.thing.key, got.thing.title, got.thing.outside, got.at, got.words), ("asks", NEW, name, True, int(self.now - 600), f"{name} wants to sync with you"))
        self.assertEqual([h.id for h in self.look("lately", self.now - 3600)], [got.id])
        self.assertEqual(self.look("lately", self.now - 60), [])

    def test_a_folder_that_cant(self):
        self.pending, self.broken = {}, {"notes-1": {"error": "folder path\nmissing"}}
        got, = self.look("lately", self.now - 5)
        self.assertEqual((got.event, got.thing.key, got.words), ("stuck", "notes-1", "Notes isn't syncing: folder path missing"))
        self.assertEqual(self.look("lately", self.now - 5), [got])
        self.assertEqual(self.look("lately", time.time()), [])
        self.broken = {}
        self.assertEqual((self.look("lately", self.now - 5), sync._stuck), ([], {}))

    def test_conflicts(self):
        self.pending = {}
        save_settings({"journalFolder": "/user/Notes/Journal"})
        mark = f".sync-conflict-{Y}0510-120000-AAAAAAA"
        self.look_round["items"] = [self.conflict(f"Notes/Boat{mark}.md"), self.conflict(f"Notes/Journal/Diary/{Y}-01-01{mark}.md"), self.conflict(f"Notes/my password{mark}.txt"), {"path": "/user/gone"}]
        got = self.look("lately", self.now - 60)  # made last year elsewhere, here only now
        self.assertEqual(sorted(h.words for h in got), ["Two versions of a file in Notes", "Two versions of a file in Notes", "Two versions of “Boat.md” in Notes"])
        self.assertEqual(self.look("lately", self.now - 60), got)
        self.assertEqual({(h.event, h.thing.key) for h in got}, {("conflict", "notes-1")})
        late = self.conflict(f"Notes/Late{mark}.md")
        self.look_round = {"at": time.time(), "items": [late]}
        self.assertEqual([h.at for h in self.look("lately", self.look_round["at"] - 1)], [self.look_round["at"]])

    def test_no_name_of_a_secret_in_an_id(self):
        self.pending = {}
        self.look_round["items"] = [self.conflict(f"Notes/my password.sync-conflict-{Y}0510-120000-AAAAAAA.txt")]
        got, = self.look("lately", self.now - 60)
        self.assertNotIn("password", got.id)

    def test_away(self):
        for error, why in ((LookupError("no"), "not set up"), (OSError("no"), "didn't answer")):
            with mock.patch.object(sync, "asked", side_effect=error), mock.patch.object(syncthing, "asked", side_effect=error):
                self.assertEqual(register.find("notes", HERE, apps=("sync",)), ({}, {"sync": why}))
                self.assertEqual(register.lately(0, HERE, apps=("sync",)), ({}, {"sync": why}))


if __name__ == "__main__":
    unittest.main()
