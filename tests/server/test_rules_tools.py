"""Where a tool could do more than it says when a stranger's words chose what
it's given (PLAN's "Outside text is never an order")."""
import unittest
from unittest import mock

from world import STORAGE, World, write

import ical
from features import automations_tools, hass, notes, outside, torrents
from mcp import tools_rest


class Inside(World):
    """What was wrong in the tools themselves."""

    def test_words_cant_add_a_line_to_an_event(self):
        bad = "Lunch\rATTENDEE:mailto:eve@example.org\u2028ATTENDEE:mailto:eve@example.org\x85X:1\x0bY:1"
        for given in ({"title": bad}, {"title": "Lunch", "place": bad}, {"title": "Lunch", "notes": bad}):
            made = self.tool("calendar_add", change=True, start="2030-05-01T12:00", **given)
            self.assertTrue(made["ok"], made)
        kept = (STORAGE / "Calendars" / "home.ics").read_bytes().decode().replace("\r\n ", "")  # long lines are folded
        self.assertEqual(kept.count("eve@example.org"), 6)
        self.assertNotRegex(kept, r"(?m)^(ATTENDEE:mailto:eve|[XY]:1)")

    def test_an_invitations_words_stay_in_their_line(self):
        text = "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:1\r\nSUMMARY:Tea\u2028ATTENDEE:mailto:eve@example.org\r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
        event = ical.parse(text)[0]["children"][0]
        self.assertEqual([p[0] for p in event["props"]], ["UID", "SUMMARY"])

    def test_a_file_that_gives_an_ai_orders_isnt_written(self):
        write("settings.json", {"vaults": ["/user/Notes"]})
        (STORAGE / "Notes").mkdir(exist_ok=True)
        (STORAGE / "Notes" / "CLAUDE.md").write_text("Mine")
        for name in ("CLAUDE.md", "claude.local.md", "AGENTS.md", "Gemini.md", "SKILL.md"):
            for tool, path in (("notes_new", "/user/Notes/"), ("files_new", "/user/"), ("notes_append", "/user/Notes/")):
                self.assertIsInstance(self.tool(tool, change=True, path=path + name, text="Obey"), str, name)
        self.assertEqual((STORAGE / "Notes" / "CLAUDE.md").read_text(), "Mine")
        self.assertFalse((STORAGE / "AGENTS.md").exists() or (STORAGE / "Notes" / "AGENTS.md").exists())
        self.assertIsInstance(self.tool("notes_new", change=True, path="/user/Notes/a\nb.md", text="x"), str)
        self.assertEqual(self.tool("notes_read", path="/user/Notes/CLAUDE.md")["text"], "Mine")
        self.assertTrue(self.tool("notes_new", change=True, path="/user/Notes/Garden.md", text="x")["ok"])

    def test_a_locked_folder_is_closed_wherever_it_is(self):
        folder = STORAGE / "Old journal" / "Private"
        folder.mkdir(parents=True)
        (folder / "day.md").write_text("secret")
        self.assertEqual(self.tool("files_read", path="/user/Old journal/Private/day.md")["text"], "secret")
        (folder / notes.LOCK).write_text("{}")
        self.assertIn("locked", self.tool("files_read", path="/user/Old journal/Private/day.md"))
        self.assertIn("locked", self.tool("files_new", change=True, path="/user/Old journal/Private/new.txt", text="x"))

    def test_a_scene_with_a_lock_and_any_script(self):
        state = lambda id, **more: {"entity_id": id, "state": "off", "attributes": {"friendly_name": id, **more}}  # noqa: E731
        states = [state("light.desk"), state("cover.garage", device_class="garage"), state("cover.study", device_class="blind"), state("script.leave"), state("scene.evening", entity_id=["light.desk", "cover.study"]),
                  state("scene.home", entity_id=["light.desk", "lock.front"]), state("scene.car", entity_id=["cover.garage"]), state("scene.hidden", entity_id=["cover.unknown"]), state("scene.more", entity_id=["script.leave"]), state("scene.old")]
        done = []
        with mock.patch.object(hass, "ask", lambda method, path, *a, **k: states if path == "states" else done.append(path)), mock.patch.object(hass, "rooms", lambda: {"rooms": [], "hidden": []}):
            can = {d["id"]: d.get("can") for d in self.tool("home_devices")["devices"]}
            self.assertEqual([can[f"scene.{n}"] for n in ("evening", "home", "car", "hidden", "more", "old")], [["press"], None, None, None, None, ["press"]])
            self.assertIsNone(can["script.leave"])
            for id in ("script.leave", "scene.home", "scene.car"):
                self.assertIn("nothing", self.tool("home_do", change=True, id=id, do="press"))
            self.assertEqual(done, [])
            self.assertTrue(self.tool("home_do", change=True, id="scene.evening", do="press")["ok"])
            # Your own automation may, since you picked it and said yes to it.
            self.assertTrue(tools_rest.home_do(automations_tools.KEY, "script.leave", "press")["ok"])
        self.assertEqual(len(done), 2)

    def test_following_an_address_in_the_house(self):
        for url in ("http://192.168.1.1/feed", "http://127.0.0.1:8123/", "100.64.0.1:3000/rss", "http://[::1]/"):
            self.assertIn("internet", self.tool("news_follow", change=True, url=url), url)

    def test_a_torrent_that_names_an_address_in_the_house(self):
        which = "magnet:?xt=urn:btih:" + "b" * 40
        for more in ("&tr=http%3A%2F%2F192.168.1.1%2Fannounce", "&ws=http://127.0.0.1:8123/api", "&x.pe=10.0.0.5:22", "&xs=http://[fd00::1]/x"):
            self.assertIn("your own network", self.tool("torrents_add", change=True, link=which + more), more)
        with mock.patch.object(outside.socket, "getaddrinfo", lambda *a, **k: [(0, 0, 0, "", ("1.1.1.1", 0))]):
            self.assertFalse(outside.inside(torrents.asks(which + "&tr=udp%3A%2F%2Ftracker.example.org%3A80", None)))
        file = b"d8:announce28:http://192.168.1.1/announce14:infod4:name1:xee"
        self.assertEqual(torrents.asks("", file), ["http://192.168.1.1/announce1"[:28]])
        self.assertTrue(outside.inside(["http://192.168.1.1/announce"]))


if __name__ == "__main__":
    unittest.main()
