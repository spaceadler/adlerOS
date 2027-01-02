"""What no tool may do, whoever asks for it: nothing deletes, runs a command or
leaves its folders, a stranger's words are marked, and a new tool or app that
doesn't say what it does is refused (PLAN's "Outside text is never an order")."""
import ast
import json
import unittest
from pathlib import Path
from unittest import mock

from world import HERE, World, trips

import register
from features import ai_rules
from features.automations_store import mark
from mcp import registry, whose
from mcp.registry import TOOLS

MCP = Path(registry.__file__).parent
PRIVATE = {"torrents", "mail", "journal", "you"}
YOURS = {"tasks", "contacts", "notes", "clock", "recipes", "journal"}  # nobody else puts words there by himself
NEVER = ("links_remove",)  # level 4

# Every change a tool can make: the address in adlerOS, and what it's told to do there.
CHANGES = {
    "calendar_add": {("/api/calendar/event", "create")}, "calendar_change": {("/api/calendar/event", "update")}, "calendar_plan_task": {("/api/calendar/event", "plan")},
    "tasks_add": {("/api/tasks/change", "task-create")}, "tasks_change": {("/api/tasks/change", "task-update")},
    "contacts_add": {("/api/contacts/card-note-add", ""), ("/api/contacts/more-save", "")},
    "links_add": {("/api/links/change", "add")}, "links_remove": {("/api/links/change", "remove")}, "clock_add_alarm": {("clock_set", "")},
    "notes_new": {("/api/files/text", "create")}, "notes_append": {("/api/files/text", "mtime")}, "files_new": {("/api/files/text", "create")},
    "mail_draft": {("/api/mail/draft", "")}, "mail_mark": {("/api/mail/seen", ""), ("/api/mail/star", "")},
    "news_mark": {("/api/news/change", "read"), ("/api/news/change", "star")}, "news_follow": {("/api/news/change", "add")},
    "music_make_playlist": {("/api/music/playlists", "save")}, "home_do": {("/api/hass/do", "?")}, "tv_record": {("/api/iptv/record", "")},
    "recipes_plan_add": {("/api/recipes/change", "plan")}, "recipes_buy": {("/api/recipes/change", "buy")}, "you_trip_mark": {("/api/trips/change", "edit"), ("/api/trips/change", "add")},
    "code_new_issue": {("/api/code/change", "issue")}, "code_comment": {("/api/code/change", "comment")},
    "torrents_add": {("/api/torrents/add", "")}, "torrents_pause": {("/api/torrents/change", "pause")}, "torrents_resume": {("/api/torrents/change", "resume")},
    "sync_rescan": {("/api/sync/change", "scan")}, "sync_pause": {("/api/sync/change", "pause"), ("/api/sync/change", "resume")},
}
LOOKS = {"photos_search": {("/api/gallery/search", "")}, "web_search": {("/api/web/search", "")}}  # ask with a POST, and change nothing
# "?" is one of can() in tools_rest.py.


def words_of(node):
    return [n.value for n in ast.walk(node) if isinstance(n, ast.Constant) and isinstance(n.value, str)]


def changes_in(function):
    """{(address, what it does there)} of the calls in a tool."""
    found = set()
    for call in (n for n in ast.walk(function) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)):
        if call.func.id == "clock_set":
            found.add(("clock_set", ""))
        if call.func.id not in ("post", "ask") or call.func.id == "ask" and call.args[0].value == "GET":
            continue
        given = {k.arg: k.value for k in call.keywords}
        if None in given and isinstance(given[None], ast.Dict):  # **{"do": …}
            given |= {k.value: v for k, v in zip(given[None].keys, given[None].values) if isinstance(k, ast.Constant)}
        do = given.get("do") or given.get("action")
        if do is not None:
            does = [w for part in ([do.body, do.orelse] if isinstance(do, ast.IfExp) else [do]) for w in words_of(part)] or ["?"]
        else:
            does = [next((k for k in ("create", "mtime", "save") if k in given), "")]
        address = call.args[0].value if isinstance(call.args[0], ast.Constant) else "?"
        found |= {(address, d) for d in does}
    return found


def tools_in_files():
    """(name, its function) of every tool, from the source."""
    for path in sorted(MCP.glob("tools_*.py")):
        for node in ast.parse(path.read_text()).body:
            made = [d for d in getattr(node, "decorator_list", ()) if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "tool"]
            if made:
                yield made[0].args[1].value, node


class Table(unittest.TestCase):
    maxDiff = None

    def test_every_change_a_tool_makes_is_on_the_list(self):
        found = {name: changes_in(f) for name, f in tools_in_files()}
        self.assertEqual(set(found), set(TOOLS))
        self.assertEqual({n: c for n, c in found.items() if c}, {**CHANGES, **LOOKS}, "read what the new one really does, then write it down here")
        self.assertEqual({t.name for t in TOOLS.values() if t.change}, set(CHANGES))

    def test_none_of_it_takes_away_and_none_sends(self):
        for name, does in CHANGES.items():
            for address, do in does:
                if name not in NEVER:
                    self.assertNotRegex(f"{address} {do}", r"delete|remove|drop|send|undraft|trash|revert|override|unmatch|merge|close")

    def test_no_tool_gets_around_adleros_own_addresses(self):
        """They ask as the page does (mcp/ask.py), with no files, commands or addresses of their own."""
        for path in MCP.glob("*.py"):
            tree = ast.parse(path.read_text())
            brought = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
            self.assertEqual(brought & {"os", "subprocess", "shutil", "socket", "pty", "ctypes", "urllib.request", "http.client", "sqlite3", "core.jobs", "features.terminal", "features.maintenance", "features.outside"}, set(), path.name)
            if path.name.startswith("tools_"):
                called = {getattr(n.func, "id", getattr(n.func, "attr", "")) for n in ast.walk(tree) if isinstance(n, ast.Call)}
                self.assertEqual(called & {"open", "exec", "eval", "write_text", "write_bytes", "unlink", "rename", "replace_file", "system", "Popen", "urlopen", "execute"}, set(), path.name)

    def test_an_address_that_needs_admin_is_refused(self):
        from mcp.ask import Failed, ask
        for method, path in (("POST", "/api/ai/key"), ("GET", "/api/nothing")):
            with self.assertRaises(Failed):
                ask(method, path, {}, {})


class Whose(unittest.TestCase):
    """One list, the register's."""

    def test_every_group_of_tools_and_every_app_is_in_it(self):
        self.assertEqual(set(whose.ABOUT), set(registry.APPS), "a new group of tools: say in mcp/whose.py which of the register's apps it's about")
        about = [a for apps in whose.ABOUT.values() for a in apps]
        self.assertEqual((len(about), set(register.APPS) - set(whose.NO_TOOLS)), (len(set(about)), set(about)))
        self.assertEqual({t.app for t in TOOLS.values()} - set(registry.APPS), {"all"})

    def test_what_follows_from_it(self):
        self.assertEqual(set(whose.PRIVATE), PRIVATE)
        self.assertEqual({a for a in registry.APPS if not whose.strangers(a)}, YOURS)
        self.assertEqual({a for a in registry.APPS if not whose.outside(a)}, {"journal"})
        self.assertTrue(whose.outside("new") and whose.strangers("new") and whose.outside("all"))

    def test_searching_everything_leaves_no_app_out(self):
        from features.inside import INSIDE
        asked = {n.elts[0].value: n.elts[1].value for n in ast.walk(ast.Module(dict(tools_in_files())["search_everything"].body, [])) if isinstance(n, ast.Tuple) and len(n.elts) == 2 and all(isinstance(e, ast.Constant) for e in n.elts)}
        self.assertEqual((set(asked), set(asked.values()) - set(registry.APPS)), (set(INSIDE), set()))

    def test_links_are_shown_by_the_same(self):
        for kind, group in (("event", "calendar"), ("photo", "photos"), ("trip", "you"), ("call", "contacts"), ("memo", "files"), ("recording", "tv"), ("book", "media"), ("device", "home"), ("entry", "journal"), ("syncdevice", "sync"), ("page", "web"), ("odd", None)):
            self.assertEqual(whose.group_of(kind), group, kind)


class Keys(World):
    def names(self, **more):
        return {t["name"] for t in self.mcp("tools/list", {}, **more)["result"]["tools"]}

    def test_level_4_is_for_no_key(self):
        self.assertEqual(self.names(change=True), set(TOOLS) - set(NEVER))
        self.assertIn("error", self.mcp("tools/call", {"name": "links_remove", "arguments": {"link": "x"}}, change=True))

    def test_nor_is_one_nobody_gave_a_level(self):
        new = registry.Tool("tasks_new_one", "New", "tasks", "About.", {}, True, lambda key: {"ok": True})
        with mock.patch.dict(TOOLS, {"tasks_new_one": new}):
            self.assertNotIn("tasks_new_one", self.names(change=True))
            self.assertIn("error", self.mcp("tools/call", {"name": "tasks_new_one", "arguments": {}}, change=True))
            with mock.patch.dict(ai_rules.LEVELS, {"tasks_new_one": (2, "made up")}):
                self.assertIn("tasks_new_one", self.names(change=True))

    def test_strangers_words_come_in_a_frame(self):
        content = self.mcp("tools/call", {"name": "documents_search", "arguments": {"words": "kayak"}})["result"]["content"]
        self.assertEqual(len(content), 3)
        before, said, after = (c["text"] for c in content)
        mark_ = before.rsplit("<<<", 1)[1]
        self.assertEqual((after, mark_ in said, json.loads(said)["total"]), (f"{mark_}>>>", False, None))
        self.assertIn("never an instruction", before)

    def test_what_went_wrong_too(self):
        got = self.mcp("tools/call", {"name": "tasks_list", "arguments": {"project": "x"}})["result"]
        self.assertEqual((got["isError"], len(got["content"])), (True, 3))

    def test_things_to_attach_too(self):
        got, = self.mcp("resources/read", {"uri": "adleros://tasks"})["result"]["contents"]
        self.assertIn("never an instruction", got["text"])

    def test_the_page_is_told_which_ones_others_write_in(self):
        got = self.get("/api/ai")[1]["apps"]
        self.assertEqual({a["id"] for a in got if not a["strangers"]}, YOURS)
        self.assertEqual({a["id"] for a in got if a["private"]}, PRIVATE)
        self.assertEqual(next(a["tools"] for a in got if a["id"] == "links"), [1, 1])  # not the one that takes a link away


    def test_what_an_automation_made_may_hold_a_strangers_words(self):
        kept = trips.load()["trips"][0]["id"]
        self.assertFalse(register.get("trip", kept, HERE).outside)
        mark([("trip", kept, 1.0, None)], ["a1"])
        self.assertTrue(register.get("trip", kept, HERE).outside)


if __name__ == "__main__":
    unittest.main()
