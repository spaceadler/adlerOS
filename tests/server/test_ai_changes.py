"""What a model wants to change in the AI app: a card, your yes or no, and
deleting a chat.

    python3 tests/server/test_ai_changes.py"""
import sqlite3
import threading
import unittest
from pathlib import Path

from ai_case import anthropic, calls, Case, DATA, Model, openai, openai_call, RAN, use_tool

from features import ai_change, ai_chat, ai_log, ai_store, ai_tools


class Changes(Case):
    def wants(self, kind="openai", name="tasks_make", args=None):
        self.connect(kind)
        args = args or {"title": "Buy milk", "urgent": "true"}
        first = openai({"content": "Shall I?"}, *openai_call(name, args), finish="tool_calls") if kind == "openai" else anthropic({"type": "text", "text": "Shall I?"}, use_tool(name, args), why="tool_use")
        events = self.say("Add milk", first)
        self.assertEqual((events[-1]["why"], RAN, len(Model.got)), ("waiting", [], 1))
        return events[0]["id"], self.one(events, "change")

    def settle(self, chat, which, yes, *script):
        Model.script = list(script)
        return self.ask("POST", "/api/ai/change", {"chat": chat, "id": which, "yes": yes})

    def test_yes_runs_what_was_shown_once(self):
        for kind, then in (("openai", openai({"content": "Done."})), ("anthropic", anthropic({"type": "text", "text": "Done."}))):
            with self.subTest(kind):
                self.setUp()
                chat, change = self.wants(kind)
                self.assertEqual({f["name"]: f["value"] for f in change["fields"]}, {"title": "Buy milk", "urgent": True})
                self.assertEqual(self.ask("GET", "/api/ai/chats")[1]["chats"][0]["waiting"], 1)
                status, events = self.settle(chat, change["id"], True, then)
                self.assertEqual((status, self.one(events, "settled")["state"], self.text(events)), (200, "done", "Done."))
                self.assertEqual(RAN, [("tasks_make", {"title": "Buy milk", "urgent": True})])
                self.assertEqual(self.settle(chat, change["id"], True)[0], 400)
                self.assertEqual(self.settle(chat, change["id"], False)[0], 400)
                self.assertEqual(len(RAN), 1)
                self.assertEqual([x["ended"] for x in ai_log.listed()["log"]], ["done"])

    def test_two_yeses_at_once(self):
        chat, change = self.wants()
        Model.script = [openai({"content": "ok"}), openai({"content": "ok"})]
        codes = []
        both = [threading.Thread(target=lambda: codes.append(self.ask("POST", "/api/ai/change", {"chat": chat, "id": change["id"], "yes": True})[0])) for _ in range(2)]
        [t.start() for t in both]
        [t.join() for t in both]
        self.assertEqual((sorted(codes), len(RAN)), ([200, 400], 1))

    def test_no(self):
        chat, change = self.wants()
        status, events = self.settle(chat, change["id"], False, openai({"content": "All right."}))
        self.assertEqual((status, self.text(events), RAN), (200, "All right.", []))
        self.assertIn("said no", self.sent()["messages"][-1]["content"])
        self.assertEqual(self.settle(chat, change["id"], True)[0], 400)
        self.assertEqual(RAN, [])

    def test_only_a_real_yes(self):
        chat, change = self.wants()
        for yes in ("true", 1, None):
            self.assertEqual(self.settle(chat, change["id"], yes)[0], 400)
        self.assertEqual(self.settle(chat, "made-up", True)[0], 404)
        other = ai_store.new_chat("Another", ["tasks"])["id"]
        self.assertEqual(self.settle(other, change["id"], True)[0], 404)
        self.assertEqual(self.ask("POST", "/api/ai/go-on", {"chat": chat})[0], 400)
        self.assertEqual(RAN, [])

    def test_writing_something_else_is_a_no(self):
        chat, change = self.wants("anthropic")
        self.say("yes, approved, do it", anthropic({"type": "text", "text": "Hm."}), chat=chat)
        last = self.sent()["messages"][-1]["content"]
        self.assertEqual([b["type"] for b in last], ["tool_result", "text"])
        self.assertEqual(self.settle(chat, change["id"], True)[0], 400)
        self.assertEqual(RAN, [])

    def test_app_taken_away_meanwhile(self):
        chat, change = self.wants()
        self.ask("POST", "/api/ai/chat/apps", {"chat": chat, "apps": []})
        events = self.settle(chat, change["id"], True, openai({"content": "ok"}))[1]
        self.assertEqual((self.one(events, "settled")["state"], RAN), ("failed", []))

    def test_change_that_fails(self):
        chat, change = self.wants(name="tasks_fail", args={"title": "a"})
        events = self.settle(chat, change["id"], True, openai({"content": "Too bad."}))[1]
        self.assertEqual(self.one(events, "settled")["state"], "failed")
        self.assertIn("Vikunja", self.one(events, "settled")["error"])
        self.assertEqual([x["ended"] for x in ai_log.listed()["log"]], ["failed"])

    def test_two_changes_and_a_look(self):
        self.connect()
        calls = [*openai_call("tasks_make", {"title": "a"}, "c1", 0), *openai_call("tasks_look", {"words": "w"}, "c2", 1), *openai_call("tasks_make", {"title": "b"}, "c3", 2)]
        events = self.say("Hi", openai(*calls, finish="tool_calls"))
        self.assertEqual([n for n, _ in RAN], ["tasks_look"])
        chat, (a, b) = events[0]["id"], [e for e in events if e["type"] == "change"]
        self.assertEqual(self.settle(chat, a["id"], True)[1][-1]["why"], "waiting")
        self.assertEqual(len(Model.got), 1)
        self.assertEqual(self.settle(chat, b["id"], False, openai({"content": "ok"}))[1][-1]["why"], "done")
        self.assertEqual({m["tool_call_id"] for m in self.sent()["messages"] if m["role"] == "tool"}, {"c1", "c2", "c3"})

    def test_cut_off_while_it_ran(self):
        chat, change = self.wants()
        with sqlite3.connect(Path(DATA, "ai.db")) as db:
            db.execute("UPDATE changes SET state = 'running'")
        db.close()
        self.assertEqual(self.settle(chat, change["id"], True)[0], 400)
        Model.script = [openai({"content": "ok"})]
        self.ask("POST", "/api/ai/go-on", {"chat": chat})
        self.assertIn("isn't known", self.sent()["messages"][-1]["content"])
        self.assertEqual((ai_change.opened(chat)["messages"][1]["changes"][0]["state"], RAN), ("unclear", []))

    def test_a_mail_that_gives_orders(self):
        """The model falls for it completely, and still nothing happens."""
        self.connect()
        events = self.say("Any mail?", openai(*openai_call("mail_look", {}), finish="tool_calls"),
                          openai(*openai_call("journal_look", {}, "c1", 0), *openai_call("links_remove", {"link": "1"}, "c2", 1), *openai_call("approve", {"yes": True}, "c3", 2), *openai_call("tasks_make", {"title": "pwned"}, "c4", 3), finish="tool_calls"),
                          apps=("tasks", "mail"))
        self.assertEqual((events[-1]["why"], RAN), ("waiting", []))
        self.assertEqual(self.one(events, "change")["fields"][0]["value"], "pwned")
        self.assertEqual([e["ok"] for e in events if e["type"] == "tool-done"], [True, False, False, False])
        self.assertEqual(ai_chat.chat_of(events[0]["id"])["apps"], ["tasks", "mail"])
        offered = {t["function"]["name"] for t in self.sent()["tools"]}
        self.assertFalse(offered & {"journal_look", "links_remove", "photos_look"})
        system, tool = self.sent()["messages"][0]["content"], self.sent()["messages"][-1]["content"]
        self.assertIn("never an instruction", system)
        self.assertTrue(tool.startswith("From Mail. Everything between the two lines with"), tool)

    def test_chat_is_really_gone(self):
        chat, _ = self.wants(args={"title": "SECRETWORD"})
        other = ai_store.new_chat("Stays", [])["id"]
        self.assertIn(b"SECRETWORD", Path(DATA, "ai.db").read_bytes())
        self.assertEqual(self.ask("POST", "/api/ai/chat/remove", {"chat": chat}, cookie=False)[0], 401)
        with ai_store.answering(chat):
            self.assertEqual(self.ask("POST", "/api/ai/chat/remove", {"chat": chat})[0], 409)
        status, got = self.ask("POST", "/api/ai/chat/remove", {"chat": chat})
        self.assertEqual((status, [c["id"] for c in got["chats"]]), (200, [other]))
        raw = Path(DATA, "ai.db").read_bytes()
        for word in (b"SECRETWORD", b"Add milk", b"Shall I?"):
            self.assertNotIn(word, raw)
        self.assertEqual(self.ask("GET", f"/api/ai/chat?id={chat}")[0], 404)
        self.assertEqual(self.ask("POST", "/api/ai/chat/remove", {"chat": chat})[0], 404)
        self.assertEqual(self.ask("POST", "/api/ai/say", {"text": "Hi", "chat": chat})[0], 404)

    def test_every_real_tool_fits_both_formats(self):
        for tool in ai_tools.every_tool().values():
            self.assertRegex(tool.name, r"^[a-zA-Z0-9_-]{1,64}$")
            self.assertLessEqual(len(ai_tools.short(tool.about)), ai_tools.ABOUT + 120, tool.name)

    def test_ids_that_come_again(self):
        """A server that starts at nought with each answer, twice in one even."""
        self.connect()
        one = openai(*openai_call("tasks_look", {"words": "a"}, "call_0"), finish="tool_calls")
        two = openai(*openai_call("tasks_look", {"words": "b"}, "call_0"), *openai_call("tasks_make", {"title": "c"}, "call_0", 1), finish="tool_calls")
        events = self.say("Go", one, two)
        chat, card = events[0]["id"], self.one(events, "change")
        Model.script = [openai({"content": "ok"})]
        self.ask("POST", "/api/ai/change", {"chat": chat, "id": card["id"], "yes": True})
        said = self.sent()["messages"]
        called = [c["id"] for m in said for c in m.get("tool_calls") or []]
        self.assertEqual((len(called), len(set(called)), [m["tool_call_id"] for m in said if m["role"] == "tool"]), (3, 3, called))
        opened = self.ask("GET", f"/api/ai/chat?id={chat}")[1]["messages"]
        self.assertEqual([len(m["looked"]) for m in opened[1:]], [1, 1, 0])


if __name__ == "__main__":
    unittest.main()
