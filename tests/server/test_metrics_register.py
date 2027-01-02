"""The list in features/metrics.py is whole: everything that looks back, counts a
year or compares them, every kind of suggestion and every file in data/ is
either a metric or said here to be something else. Whoever adds one and
doesn't declare it fails here."""
import re
import sqlite3
import unittest
from pathlib import Path

from world import DATA, MCP_APPS, World

from features import calls, chats_sync, lookback, metrics, metrics_page, shots, suggest, time_spent, time_watch, year, years
from mcp import registry
from mcp.tools_rest import PART_OF

APP = Path(__file__).resolve().parents[2] / "app"
YOURS = "what you made or chose yourself"
LOGIN = "how to reach an app"
COPY = "a copy of something, to have it sooner"
# Files in data/ that count nothing about you.
NOT_COUNTED = {
    **dict.fromkeys(("addresses.json", "agent", "gitea.json", "airtrail.json", "books-abs.json", "contacts-monica.json", "dawarich.json", "home-assistant.json", "iptv.json", "mail.json", "matrix.json", "mcp.json", "mealie.json", "music.json", "news-miniflux.json",
                     "nomie.json", "podcasts-abs.json", "qbittorrent.json", "syncthing.json", "tasks.json", "videos-jellyfin.json", "viniplay.json", "ai.json", "books.json"), LOGIN),
    **dict.fromkeys(("ai.db", "automations.db", "birthdays.json", "call-notes.db", "car-places.json", "chats-before.json", "clock.json", "contacts-faces.json", "contacts-links.json", "gifts.db", "home-favourites.json", "house.json", "jammed.json", "links.db", "links.json", "live-map.json", "mail-pins.json", "metrics.json",
                     "mood.json", "music-favorites.json", "people.json", "radio-stations.json", "settings.json", "share-links.json", "trips.json", "alerts.json", "web.json"), YOURS),
    **dict.fromkeys(("books", "icons", "maps", "radio-logos", "videos-cache"), COPY),
    **dict.fromkeys(("podcasts-progress.json", "videos-progress.json"), "where you were in something, to go on there"),
    "news.db": "the articles, and which you read", "phone.json": "Phone's own list of the last calls", "notifications.json": "what the bell shows",
    "logins.json": "who logged in to adlerOS", "mcp-log.json": "what an AI or a key asked for",
}
# Every table of the databases that do.
TABLES = {
    "time.db": {"spent", "plays", "lists"}, "calls.db": {"calls"}, "calculator.db": {"made"}, "house.db": {"did", "counted"}, "counts.db": {"torrents", "synced", "seen"},
    "chats.db": {"days", "sides", "calm", "gaps", "here"}, "places.db": {"points", "places", "spots", "stays", "shots", "shots_asked"}, "suggestions.db": {"no", "off", "shown"}, "later.db": {"watches", "rings", "plans"},
}
SAY = "say it in features/metrics.py, or why it isn't one in this test"


class Declared(World):
    def test_every_part_has_a_metric(self):
        for where in (lookback.PARTS, year.PARTS, years.PARTS):
            self.assertEqual(set(where) - set(metrics.PARTS), set(), SAY)
        self.assertEqual(set(metrics.PARTS) - {*lookback.PARTS, *year.PARTS, *years.PARTS}, set())
        self.assertEqual(len(metrics.PARTS), sum(len(m.parts) for m in metrics.ALL.values()))

    def test_every_kind_of_suggestion_has_its_switch(self):
        every = metrics.every()
        self.assertEqual({i.removeprefix(metrics.KIND) for i in every if i.startswith(metrics.KIND)}, set(suggest.KINDS))
        for m in every.values():
            self.assertTrue(m.name and m.about and m.reads and m.shows and m.again, m.id)
            self.assertIn(m.group, metrics.GROUPS)
            self.assertTrue(set(m.needs) <= set(every) and set(m.ai) <= set(registry.APPS), m.id)

    def test_every_file_in_data(self):
        named = {n for f in APP.rglob("*.py") for n in re.findall(r'DATA / "([^"]+)"', f.read_text())}
        declared = {file for m in metrics.every().values() for file, _ in m.stored}
        self.assertEqual(named - declared - set(NOT_COUNTED), set(), SAY)
        self.assertEqual(declared - named, set())
        self.assertEqual(declared & set(NOT_COUNTED), set())
        self.assertEqual({f for f in declared if f.endswith(".db")}, set(TABLES))

    def test_every_table(self):
        shots.any_kept()
        for store in (calls._kept, chats_sync._kept, suggest.kept._db, time_spent.opened(), time_watch.opened()):
            with store:
                pass
        for file, tables in TABLES.items():
            db = sqlite3.connect(DATA / file)
            there = {n for n, in db.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")}
            db.close()
            self.assertEqual(there, tables, f"{file}: {SAY}")

    def test_what_is_kept_can_be_deleted(self):
        for m in metrics.every().values():
            self.assertEqual(bool(m.stored), metrics_page.kept(m.id)[1] is not None, m.id)

    def test_which_keys_get_it(self):
        for m in metrics.ALL.values():
            if m.parts:
                self.assertEqual({PART_OF.get(p, "you") for p in m.parts}, set(m.ai), m.id)
        for which in ("texts", "waiting", "mood-texting", "mood-tells", "note-numbers", "play-counts", *(i for i in metrics.every() if i.startswith(metrics.KIND))):
            self.assertEqual(metrics.every()[which].ai, (), which)

    def test_no_tool_knows_the_switches(self):
        for t in registry.TOOLS.values():
            self.assertNotIn("metric", f"{t.name} {t.title}".casefold())
        for f in (APP / "mcp").glob("*.py"):
            self.assertNotIn("/api/metrics", f.read_text(), f.name)
        for f in APP.glob("features/automations*.py"):
            self.assertNotIn("metrics", f.read_text(), f.name)

    def test_the_words(self):
        text = str(metrics_page.listed())
        self.assertNotIn("\u2014", text)
        self.assertNotRegex(text.casefold(), r"\block(ed|s)?\b.*journal|journal[^']*\block(ed|s)?\b")
        self.assertEqual(len(MCP_APPS), len(registry.APPS))


if __name__ == "__main__":
    unittest.main()
