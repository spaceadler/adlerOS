"""Links: kept in a small database, with the ones from links.json in it."""
import json
import os
import unittest

from world import DATA, World

from features import links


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
