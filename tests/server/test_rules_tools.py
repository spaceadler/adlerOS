"""Where a tool could do more than it says when a stranger's words chose what
it's given (PLAN's "Outside text is never an order")."""
import unittest

from world import STORAGE, World, write

import ical
from features import notes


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


if __name__ == "__main__":
    unittest.main()
