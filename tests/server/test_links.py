"""Links: kept in a small database, with the ones from links.json in it."""
import json
import os
import unittest
from unittest import mock

from world import DATA, STORAGE, World

from core.settings import save_settings
from features import ai_present, journal, links
from features.lookback import PARTS as LOOKBACK
from mcp import tools_plan
from mcp.registry import TOOLS


def end(kind, key, title="x", **at):
    return {"kind": kind, "key": key, "title": title, "at": at}


class Links(World):
    def setUp(self):
        super().setUp()
        for name in ("links.db", "links.json"):
            (DATA / name).unlink(missing_ok=True)

    def both(self):
        return [(x["a"]["key"], x["b"]["key"]) for x in links.load()]

    def test_the_old_ones_come_along_once(self):
        was = [{"id": "1", "a": end("task", "1", "Töne", project="2"), "b": end("note", "/user/a.md"), "made": "2026-01-01"},
               {"id": "2", "a": end("event", "e"), "b": end("person", "p", number="1"), "made": "2026-01-02", "role": "matched"}]
        file = DATA / "links.json"
        file.write_text(json.dumps([*was, {"id": "3"}, None]))
        before = file.read_bytes()
        self.assertEqual(links.load(), was)
        links.link_remove("1")
        self.assertEqual(links.load(), was[1:])  # and it doesn't come back
        self.assertEqual(file.read_bytes(), before)
        self.assertEqual(os.stat(DATA / "links.db").st_mode & 0o777, 0o600)

    def test_a_file_that_cant_be_read_is_tried_again(self):
        (DATA / "links.json").write_text("[{")
        self.assertEqual(links.load(), [])
        links.link_add(end("task", "1"), end("task", "2"))
        (DATA / "links.json").write_text(json.dumps([{"id": "1", "a": end("task", "3"), "b": end("task", "4"), "made": ""}]))
        self.assertEqual(sorted(self.both()), [("1", "2"), ("3", "4")])

    def test_both_ways_and_once(self):
        one = links.link_add(end("task", "1"), end("note", "n", "N"))
        self.assertEqual(links.link_add(end("note", "n"), end("task", "1")), one)
        two = links.link_add(end("song", "1"), end("task", "1"), role="plan")
        self.assertEqual([(x["id"], x["kind"]) for x in links.links_of("task", "1")], [(two, "song"), (one, "note")])
        self.assertEqual(links.links_of("note", "n"), [{"id": one, **end("task", "1")}])
        self.assertEqual([x["id"] for x in links.links_with("plan")], [two])
        for bad in ((end("task", "1"), end("task", "1")), (end("cow", "1"), end("task", "1")), (end("task", ""), end("task", "1"))):
            self.assertRaises(ValueError, links.link_add, *bad)
        self.assertRaises(KeyError, links.link_remove, "'; DROP TABLE links; --")
        self.assertEqual(len(links.load()), 2)

    def test_no_ai_and_no_key_hears_of_a_chat(self):
        links.link_add(end("task", "1"), end("chat", "!secret:example.org", "Ann Private"))
        links.link_add(end("task", "1"), end("document", "41", "N"))
        self.assertEqual(len(self.get("/api/links", kind="task", key="1")[1]["links"]), 2)  # yours to see
        self.assertEqual([x["kind"] for x in self.tool("links_of", kind="task", of="1")["links"]], ["document"])
        for said in (self.tool("links_of", kind="chat", of="!secret:example.org"), json.dumps([t.listed() for t in TOOLS.values()])):
            self.assertNotIn("Private", said)
            self.assertNotIn("secret:example", said)
        self.assertNotIn("chat", tools_plan.KINDS)
        with mock.patch.dict(ai_present.THING, {"x": lambda a: ("task", "1")}):
            self.assertEqual({(x["kind"], x["title"]) for x in ai_present.depends("x", {})["links"]}, {("chat", ""), ("document", "N")})
        for tool in TOOLS.values():
            self.assertNotEqual(tool.app, "chats")
        self.assertNotIn("chats", LOOKBACK)  # /api/lookback is a tool's, too

    def test_an_entry_in_a_locked_part_leaves_no_title_behind(self):
        for kind in ("entry", "note", "file"):
            with self.assertRaises(ValueError):
                links.link_add(end(kind, "/user/Notes/Journal/Dreams/2030-05-10.md.locked"), end("task", "1"))
        top = STORAGE / "Notes" / "Journal"
        (top / "Dreams").mkdir(parents=True)
        entry = top / "Dreams" / "2030-05-10.md"
        entry.write_text("About marmalade")
        save_settings({"journalFolder": "/user/Notes/Journal", "vaults": ["/user/Notes"]})
        path = "/user/Notes/Journal/Dreams/2030-05-10.md"
        for kind in ("entry", "note", "file"):
            links.link_add(end(kind, path, "About marmalade"), end("task", kind))
        links.link_add(end("entry", "/user/Notes/Journal/Diary/2030-05-10.md", "Another"), end("task", "1"))
        lock = {"v": 1, "iterations": 200000, "salt": "A" * 24, "iv": "A" * 24, "key": "A" * 64}
        self.assertEqual(journal.journal_lock("Dreams", lock), {"ok": True})
        entry.with_name(entry.name[:-3] + journal.LOCKED).write_bytes(journal.LOCKED_HEAD + b"x")
        self.assertEqual(journal.journal_sealed(path, entry.stat().st_mtime), {"ok": True})
        self.assertEqual([x["a"]["title"] for x in links.load()], ["Another"])

    def test_gone_matched_and_one_from_two(self):
        links.link_add(end("person", "old"), end("task", "1"))
        links.link_add(end("person", "new"), end("task", "1"))
        links.link_add(end("person", "old"), end("person", "new"))
        links.link_add(end("person", "old"), end("task", "2"), role=links.MATCHED)
        links.links_became("person", "old", "new")
        self.assertEqual(self.both(), [("new", "1"), ("new", "2")])
        links.links_unmatch()
        self.assertEqual(self.both(), [("new", "1")])
        links.links_gone("task", 1)
        self.assertEqual(links.load(), [])

    def test_moved_with_odd_names(self):
        for kind, key in (("note", "/user/a_b/x.md"), ("file", "/user/aXb/x.md"), ("memo", "/user/a_b"), ("entry", "/user/a_bc/x.md"), ("song", "/user/a_b/x")):
            links.link_add(end(kind, key), end("task", "1"))
        links.links_moved("/user/a_b", "/user/50%_ö")
        self.assertEqual([a for a, _ in self.both()], ["/user/50%_ö/x.md", "/user/aXb/x.md", "/user/50%_ö", "/user/a_bc/x.md", "/user/a_b/x"])


if __name__ == "__main__":
    unittest.main()
