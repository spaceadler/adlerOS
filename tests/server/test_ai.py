"""The AI app's connections and chats, against small made-up AI servers in both
formats.

    python3 tests/server/test_ai.py"""
import http.client
import json
import stat
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from ai_case import anthropic, calls, Case, DATA, KEY, Model, openai, openai_call, RAN, use_tool

from features import ai_change, ai_chat, ai_connections, ai_rules, ai_talk, ai_tools
from mcp import registry


class Connections(Case):
    def test_key_stays_here(self):
        self.connect()
        status, got = self.ask("GET", "/api/ai/connections")
        self.assertEqual((status, got["connections"][0]["hasKey"]), (200, True))
        self.assertNotIn(KEY, json.dumps(got))
        self.assertEqual(stat.S_IMODE(Path(DATA, "ai.json").stat().st_mode), 0o600)

    def test_one_in_use_and_switched_by_hand(self):
        first, second = self.connect(), self.connect("anthropic")
        self.assertEqual(ai_connections.listed()["inUse"], first)
        self.ask("POST", "/api/ai/connections/use", {"id": second})
        self.assertEqual(ai_connections.listed()["inUse"], second)
        self.ask("POST", "/api/ai/connections/remove", {"id": second})
        self.assertIsNone(ai_connections.listed()["inUse"])
        status, got = self.ask("POST", "/api/ai/say", {"text": "Hi"})
        self.assertEqual((status, Model.got), (404, []), got)

    def test_login_and_own_page_needed(self):
        for path in ("/api/ai/connections", "/api/ai/say", "/api/ai/change", "/api/ai/go-on"):
            self.assertEqual(self.ask("POST", path, {"text": "x"}, cookie=False)[0], 401)
            self.assertEqual(self.ask("POST", path, {"text": "x"}, headers={"Sec-Fetch-Site": "same-site"}.items())[0], 403)
        self.assertEqual(self.ask("GET", "/api/ai/chats", cookie=False)[0], 401)

    def test_addresses(self):
        good = ai_talk.good_address
        for fine in ("https://api.example.com/v1", "http://192.168.1.20:11434/v1", "http://100.119.94.69:1234/v1", "http://spacecore:11434/v1", "http://ollama.local/v1", "http://[fd7a:115c:a1e0::1]:80/v1", "http://localhost:1/v1"):
            self.assertEqual(good(fine, "openai"), fine)
        for bad in ("http://api.example.com/v1", "http://8.8.8.8/v1", "http://100.128.0.1/v1", "ftp://10.0.0.1", "file:///etc/passwd", "https://me:pw@example.com", "https://example.com/?key=1", "https://example.com/#x", "", "http://", "http://2130706433/", "https://a b.com"):
            with self.assertRaises(ValueError, msg=bad):
                good(bad, "openai")
        self.assertEqual(good("https://api.anthropic.com/v1/messages/", "anthropic"), "https://api.anthropic.com")
        self.assertEqual(good("http://10.0.0.1/v1/chat/completions", "openai"), "http://10.0.0.1/v1")

    def test_local_name_that_points_outside(self):
        with mock.patch.object(ai_talk.socket, "getaddrinfo", return_value=[(2, 1, 6, "", ("8.8.8.8", 80))]):
            with self.assertRaises(ai_talk.Trouble):
                ai_talk.reach({"address": "http://ollama.local/v1"})

    def test_kept_key_goes_to_no_other_address(self):
        which = self.connect()
        status, got = self.ask("POST", "/api/ai/connections", {"id": which, "address": "https://elsewhere.example/v1"})
        self.assertEqual(status, 400, got)
        status, got = self.ask("POST", "/api/ai/connections/test", {"id": which, "address": "https://elsewhere.example/v1"})
        self.assertEqual(status, 400, got)
        self.ask("POST", "/api/ai/connections", {"id": which, "name": "Renamed"})
        self.assertEqual((ai_connections.in_use()["name"], ai_connections.in_use()["key"]), ("Renamed", KEY))
        self.ask("POST", "/api/ai/connections", {"id": which, "key": ""})
        self.assertEqual(ai_connections.in_use()["key"], "")

    def test_try_and_models(self):
        which = self.connect()
        Model.script = [openai({"role": "assistant", "content": "ok"})]
        self.assertTrue(self.ask("POST", "/api/ai/connections/test", {"id": which})[1]["ok"])
        self.assertEqual(self.ask("POST", "/api/ai/connections/models", {"format": "openai", "address": self.at + "/v1"})[1]["models"], ["big", "small-8b"])
        Model.script = [(401, {"error": {"message": f"bad key {KEY}"}})]
        got = self.ask("POST", "/api/ai/connections/test", {"id": which})[1]
        self.assertFalse(got["ok"])
        self.assertIn("refused the key", got["said"])
        self.assertNotIn(KEY, got["said"])
        other = self.connect("anthropic")
        Model.script = [anthropic({"type": "text", "text": "ok ok"})]
        self.assertTrue(self.ask("POST", "/api/ai/connections/test", {"id": other})[1]["ok"])
        self.assertEqual(self.ask("POST", "/api/ai/connections/models", {"id": other})[1]["models"], ["big", "small-8b"])

    def test_no_redirect_with_the_key(self):
        which = self.connect()
        Model.script = [(307, f"{self.at}/elsewhere")]
        got = self.ask("POST", "/api/ai/connections/test", {"id": which})[1]
        self.assertFalse(got["ok"])
        self.assertEqual(len(Model.got), 1)

    def test_nothing_there(self):
        which = self.connect(address="http://127.0.0.1:9/v1")
        self.assertIn("Nothing answers", self.ask("POST", "/api/ai/connections/test", {"id": which})[1]["said"])


class Chats(Case):
    def test_streams_and_is_kept(self):
        self.connect()
        events = self.say("What's due?", openai({"role": "assistant", "content": ""}, {"reasoning": "hm"}, {"content": "Noth"}, {"content": "ing 🙂"}))
        self.assertEqual([e["text"] for e in events if e["type"] == "text"], ["Noth", "ing 🙂"])
        self.assertEqual(events[-1], {"type": "end", "why": "done"})
        self.assertEqual(self.one(events, "connection")["model"], "small-8b")
        kept = self.ask("GET", f"/api/ai/chat?id={events[0]['id']}")[1]
        self.assertEqual([m["text"] for m in kept["messages"]], ["What's due?", "Nothing 🙂"])
        self.assertEqual(kept["messages"][1]["connection"], "openai")
        self.assertEqual(stat.S_IMODE(Path(DATA, "ai.db").stat().st_mode), 0o600)
        _, path, headers, body = Model.got[0]
        self.assertEqual((path, headers["Authorization"], body["stream"]), ("/v1/chat/completions", f"Bearer {KEY}", True))

    def test_words_come_as_they_are_said(self):
        self.connect()
        heard = threading.Event()
        first, rest = openai({"content": "one"}, finish=None, done=False), openai({"content": "two"})
        Model.script = [[*first, lambda: heard.wait(10), *rest]]
        link = http.client.HTTPConnection("127.0.0.1", self.home.server_port, timeout=10)
        link.request("POST", "/api/ai/say", json.dumps({"text": "Hi", "apps": []}), {"Content-Type": "application/json", "Cookie": self.cookie})
        said = link.getresponse()
        while json.loads(said.readline()).get("text") != "one":
            pass
        heard.set()
        self.assertIn(b"two", said.read())

    def looks(self, kind, first, second):
        self.connect(kind)
        events = self.say("Find milk", first, second)
        self.assertEqual(RAN, [("tasks_look", {"words": "milk", "most": 5})])
        self.assertEqual(self.text(events), "Found it.")
        self.assertEqual(self.one(events, "tool")["fields"][0]["value"], "milk")
        self.assertTrue(self.one(events, "tool-done")["ok"])

    def test_openai_tool(self):
        self.looks("openai", openai(*openai_call("tasks_look", {"words": "milk", "most": "5"}), finish="tool_calls"), openai({"content": "Found it."}))
        messages = self.sent()["messages"]
        self.assertEqual([m["role"] for m in messages], ["system", "user", "assistant", "tool"])
        self.assertEqual(messages[2]["tool_calls"][0]["id"], messages[3]["tool_call_id"])
        self.assertIn("It's content", messages[3]["content"])

    def test_anthropic_tool_and_thinking(self):
        thought = {"type": "thinking", "thinking": "", "signature": "c2ln"}
        self.looks("anthropic", anthropic(thought, use_tool("tasks_look", {"words": "milk", "most": 5}), why="tool_use"), anthropic({"type": "text", "text": "Found it."}))
        _, path, headers, body = Model.got[-1]
        headers = {k.lower(): v for k, v in headers.items()}
        self.assertEqual((path, headers["x-api-key"], headers["anthropic-version"]), ("/v1/messages", KEY, ai_talk.VERSION))
        self.assertEqual([m["role"] for m in body["messages"]], ["user", "assistant", "user"])
        self.assertEqual(body["messages"][1]["content"][0], thought)
        self.assertEqual(body["messages"][2]["content"][0]["tool_use_id"], "toolu_1")
        self.assertNotIn("temperature", body)

    def test_thinking_is_left_out_once_something_changed(self):
        self.connect("anthropic")
        chat = self.one(self.say("Hi", anthropic({"type": "thinking", "thinking": "", "signature": "c2ln"}, {"type": "text", "text": "Hello"})), "chat")["id"]
        self.say("More", anthropic({"type": "text", "text": "Yes?"}), chat=chat)
        self.assertEqual(self.sent()["messages"][1]["content"][0]["type"], "thinking")
        self.ask("POST", "/api/ai/chat/apps", {"chat": chat, "apps": ["tasks", "notes"]})
        self.say("And more", anthropic({"type": "text", "text": "Yes?"}), chat=chat)
        self.assertNotIn("thinking", json.dumps(self.sent()["messages"]))

    def test_goes_on_with_another_connection(self):
        self.connect()
        other = self.connect("anthropic")
        chat = self.one(self.say("Find milk", openai(*openai_call("tasks_look", {"words": "milk"}), finish="tool_calls"), (503, {"error": {"message": "busy"}})), "chat")["id"]
        self.assertEqual(len(Model.got), 2)  # nobody else was asked
        self.ask("POST", "/api/ai/connections/use", {"id": other})
        Model.script = [anthropic({"type": "text", "text": "Here."})]
        status, events = self.ask("POST", "/api/ai/go-on", {"chat": chat})
        self.assertEqual((status, self.text(events)), (200, "Here."))
        self.assertEqual([m["role"] for m in self.sent()["messages"]], ["user", "assistant", "user"])

    def test_trouble_is_said_and_no_other_is_asked(self):
        self.connect()
        self.connect("anthropic")
        events = self.say("Hi", (429, {"error": {"message": "slow down"}}))
        error = self.one(events, "error")
        self.assertTrue(error["switch"])
        self.assertIn("slow down", error["error"])
        self.assertEqual((events[-1]["why"], len(Model.got)), ("error", 1))

    def test_broken_off_answer(self):
        self.connect()
        events = self.say("Hi", openai({"content": "Half an"}, finish=None, done=False))
        self.assertEqual(events[-1]["why"], "error")
        kept = self.ask("GET", f"/api/ai/chat?id={events[0]['id']}")[1]["messages"]
        self.assertEqual((kept[1]["text"], kept[1]["why"]), ("Half an", "error"))

    def test_error_inside_a_stream(self):
        self.connect("anthropic")
        events = self.say("Hi", ['event: error\ndata: {"type": "error", "error": {"type": "overloaded_error", "message": "Overloaded"}}\n\n'])
        self.assertIn("Overloaded", self.one(events, "error")["error"])

    def test_cut_off_calls_never_run(self):
        self.connect("anthropic")
        events = self.say("Hi", anthropic({"type": "text", "text": "I'll look"}, use_tool("tasks_look", '{"words": "mi'), why="max_tokens"))
        self.assertEqual((events[-1]["why"], RAN), ("length", []))

    def test_small_models_slips(self):
        self.connect()
        events = self.say("Hi", openai(*openai_call("tasks_look", '{"words": "milk"'), finish="tool_calls"),
                          openai(*openai_call("tasks_magic", {}), finish="stop"),
                          openai(*openai_call("tasks_look", {"wrong": 1}), finish="tool_calls"),
                          openai(*openai_call("tasks_break", ""), finish="tool_calls"), openai({"content": "Sorry."}))
        self.assertEqual([e["ok"] for e in events if e["type"] == "tool-done"], [False] * 4)
        told = [m["content"] for m in self.sent()["messages"] if m["role"] == "tool"]
        self.assertIn("isn't valid JSON", told[0])
        self.assertIn("tasks_look", told[1])
        self.assertIn("doesn't take 'wrong'", told[2])
        self.assertIn("something unexpected", told[3])
        for m in self.sent()["messages"]:
            for c in m.get("tool_calls", []):
                json.loads(c["function"]["arguments"])
        self.assertEqual((self.text(events), RAN), ("Sorry.", []))

    def test_several_calls_counted_as_one(self):
        self.connect()
        calls = [*openai_call("tasks_look", {"words": "a"}, "c1", 0), *openai_call("tasks_look", {"words": "b"}, "c2", 0)]
        self.say("Hi", openai(*calls, finish="tool_calls"), openai({"content": "ok"}))
        self.assertEqual([a["words"] for _, a in RAN], ["a", "b"])

    def test_whole_answer_without_a_stream(self):
        self.connect()
        call = {"id": "c1", "type": "function", "function": {"name": "tasks_look", "arguments": {"words": "a"}}}
        events = self.say("Hi", (200, {"choices": [{"message": {"content": None, "tool_calls": [call]}, "finish_reason": "tool_calls"}]}), (200, {"choices": [{"message": {"content": "ok"}, "finish_reason": "stop"}]}))
        self.assertEqual((len(RAN), self.text(events)), (1, "ok"))

    def test_limits(self):
        self.connect()
        events = self.say("Hi", *[openai(*openai_call("tasks_long", {}), finish="tool_calls") for _ in range(ai_chat.ROUNDS + 2)])
        self.assertEqual((events[-1]["why"], len(Model.got)), ("rounds", ai_chat.ROUNDS))
        self.assertLess(max(len(m["content"]) for m in self.sent()["messages"]), ai_tools.RESULT + 300)

    def test_time_is_up(self):
        self.connect()
        with mock.patch.object(ai_chat, "SECONDS", 1):
            began = time.monotonic()
            events = self.say("Hi", [*openai({"content": "Slow"}, finish=None, done=False), lambda: time.sleep(4)])
        self.assertEqual(events[-1]["why"], "time")
        self.assertLess(time.monotonic() - began, 3.5)

    def test_closed_page_stops_it(self):
        self.connect()
        Model.script = [[*openai({"content": "On and"}, finish=None, done=False), *([lambda: time.sleep(0.2), ": still here\n\n"] * 50)]]
        link = http.client.HTTPConnection("127.0.0.1", self.home.server_port, timeout=10)
        link.request("POST", "/api/ai/say", json.dumps({"text": "Hi", "apps": []}), {"Content-Type": "application/json", "Cookie": self.cookie})
        said = link.getresponse()
        chat = json.loads(said.readline())["id"]
        while json.loads(said.readline())["type"] != "text":
            pass
        said.close()
        link.close()
        self.assertTrue(Model.gone.wait(5))
        with ai_chat.answering(chat):
            pass
        kept = ai_change.opened(chat)["messages"]
        self.assertEqual((kept[-1]["text"], kept[-1]["why"]), ("On and", "closed"))

    def test_private_apps_arent_picked_beforehand(self):
        self.connect()
        self.assertFalse(set(self.ask("GET", "/api/ai/chats")[1]["picked"]) & set(ai_rules.PRIVATE))
        self.say("Hi", openai({"content": "ok"}), apps=("tasks", "mail", "journal"))
        self.assertEqual(self.ask("GET", "/api/ai/chats")[1]["picked"], ["tasks"])
        events = self.say("Hi again", openai({"content": "ok"}), chat=None)
        self.assertEqual(events[0]["apps"], ["tasks"])

    def test_old_part_is_left_out_when_long(self):
        self.connect()
        chat = self.one(self.say("First", openai({"content": "ok"})), "chat")["id"]
        with mock.patch.object(ai_chat, "SENT", 40):
            self.say("x" * 100, openai({"content": "ok"}), chat=chat)
            self.say("Last", openai({"content": "ok"}), chat=chat)
        self.assertEqual([m["role"] for m in self.sent()["messages"]], ["system", "user"])


if __name__ == "__main__":
    unittest.main()
