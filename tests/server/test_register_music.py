"""Music in the register."""
import json
import unittest
from unittest import mock

from world import DATA, HERE, STORAGE, World, Y, at, time_db

import register
from features import music

APPS, DAY = ("music",), f"{Y}-05-10"
NASTY = "Oars - '; DROP TABLE plays;-- <script>x<script>.mp3"


class Music(World):
    def setUp(self):
        super().setUp()
        top = STORAGE / "Media" / "Music"
        for name in ("Lake/Élan - One.mp3", "Lake/Élan - Two.mp3", "Lake/Élan - Three.mp3", f"Shore/{NASTY}"):
            (top / name).parent.mkdir(parents=True, exist_ok=True)
            (top / name).write_bytes(b"not sound")
        (top / "Rowing.m3u8").write_text("Lake/Élan - One.mp3\nhttps://example.org/stream\n")
        with time_db() as db:
            db.executemany("INSERT INTO plays VALUES (?, ?, 13, 'song', ?, ?, '', '', ?)", [
                (at(DAY, "13:00"), DAY, "Lake/Élan - One.mp3", "One", 200), (at(DAY, "14:00"), DAY, "Lake/Élan - One.mp3", "One", 200), (at(DAY, "13:10"), DAY, "Lake/Élan - Two.mp3", "Two", 200),
                (at(DAY, "13:20"), DAY, "Lake/Élan - Three.mp3", "Three", 200), (at(DAY, "13:30"), DAY, "Gone.mp3", "Gone", 200)])
        (DATA / "music-plays.json").write_text(json.dumps({"last": {"Lake/Élan - One.mp3": at(DAY, "14:00")}}))
        music._music.update(songs=None, playlists=[], dir=None, at=0, scanning=False, tags=None)
        music.music_scan()

    def test_keys_are_musics_own(self):
        got = {t.title: t for t in register.find("élan", HERE, apps=APPS)[0]["music"]}
        self.assertEqual((got["One"].kind, got["One"].key, got["One"].at, got["One"].about, got["One"].start), ("song", "Lake/Élan - One.mp3", {}, "Élan, Lake", f"{DAY}T14:00:00+02:00"))
        self.assertEqual((got["Lake"].kind, got["Lake"].key, got["Lake"].start), ("album", "elan\x01lake", f"{DAY}T14:00:00+02:00"))  # as musicAlbumKey makes it
        self.assertEqual(got["Two"].start, "")
        lists, = register.find("rowing", HERE, apps=APPS)[0]["music"]
        self.assertEqual((lists.kind, lists.key, lists.about), ("playlist", "Rowing.m3u8", "1 song"))
        for t in (got["One"], got["Lake"], lists):
            self.assertEqual(register.get(t.kind, t.key, HERE), t)
        self.assertIsNone(register.get("song", "Rowing.m3u8", HERE))

    def test_somebody_elses_words_stay_words(self):
        song = register.find("drop table", HERE, apps=APPS)[0]["music"][0]
        self.assertEqual((song.title, song.outside), ("'; DROP TABLE plays;-- <script>x<script>", True))

    def test_what_played(self):
        got = register.between(DAY, DAY, HERE, apps=APPS)[0]["music"]
        self.assertEqual([(t.kind, t.title, t.start[11:16]) for t in got], [("album", "Lake", "13:00"), ("song", "One", "13:00"), ("song", "Two", "13:10"), ("song", "Three", "13:20")])
        self.assertEqual(register.between(f"{Y}-05-11", f"{Y}-05-12", HERE, apps=APPS)[0]["music"], [])

    def test_still_looking_or_no_folder(self):
        with mock.patch("register.music.music_library", return_value={"songs": None, "playlists": []}):
            self.assertEqual(register.find("x", HERE, apps=APPS)[1], {"music": "didn't answer"})
        with mock.patch.dict("os.environ", MUSIC_DIR="Nowhere"):
            self.assertEqual(register.find("x", HERE, apps=APPS)[1], {"music": "not set up"})
        self.assertEqual(register.lately(0, HERE, apps=APPS), ({}, {}))


if __name__ == "__main__":
    unittest.main()
