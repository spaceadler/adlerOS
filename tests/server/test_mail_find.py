"""Finding a mail again by its ID."""
import email
import unittest

import world  # noqa: F401  (adlerOS's folders, made up)

from features import mail
from features.mail_find import its_id


class Ids(unittest.TestCase):
    def test_one_it_can_ask_for(self):
        for raw, says in ((b"Message-ID:  <a@b.example>\n\n", "<a@b.example>"), ("Message-ID: <ä@b.example>\n\n".encode(), ""), (b"Subject: x\n\n", "")):
            self.assertEqual(its_id(email.message_from_bytes(raw)), says)

    def test_a_date_without_a_zone_is_utc(self):
        self.assertEqual(mail.when("Thu, 01 Jan 2026 10:00:00 -0000"), mail.when("Thu, 01 Jan 2026 10:00:00 +0000"))


if __name__ == "__main__":
    unittest.main()
