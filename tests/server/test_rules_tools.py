"""Where a tool could do more than it says when a stranger's words chose what
it's given (PLAN's "Outside text is never an order")."""
import unittest

from world import STORAGE, World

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


if __name__ == "__main__":
    unittest.main()
