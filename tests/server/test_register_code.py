"""Code in the register, from a made-up Gitea."""
import json
import time
import unittest
from unittest import mock

from world import APPS, HERE, World, Y, asked, at, away, utc, without

import register

HOSTILE = "x'); DROP TABLE code;-- <script>alert(1)</script> {by} {0}"
SECRET = "what the comment says"
REPOS = [{"full_name": "toni/kayak-log", "description": "Where the boat went", "owner": {"login": "toni"}, "updated_at": utc(f"{Y}-06-01"), "created_at": utc(f"{Y}-05-10", "09:00")},
         {"full_name": "toni/mirror", "description": HOSTILE, "mirror": True, "owner": {"login": "toni"}, "updated_at": utc(f"{Y}-06-01"), "created_at": utc("2020-01-01")}]
ISSUES = [{"number": 3, "title": HOSTILE, "state": "open", "user": {"login": "ravi"}, "created_at": utc(f"{Y}-05-10", "23:30"), "repository": {"full_name": "toni/kayak-log"}, "body": SECRET},
          {"number": 4, "title": "Boat leaks", "state": "closed", "user": {"login": "toni"}, "created_at": utc(f"{Y}-05-10"), "closed_at": utc(f"{Y}-05-11"), "repository": {"full_name": "toni/kayak-log"}}]
COMMITS = [{"sha": f"{n}" * 40, "commit": {"message": f"Boat {n}\nmore", "author": {"name": "toni", "date": utc(f"{Y}-05-10", f"1{n}:00")}}, "author": {"login": "toni"}} for n in (1, 2)]


class Code(World):
    def setUp(self):
        super().setUp()
        self.now = int(time.time())
        ago = lambda s: f"{time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(self.now - s))}Z"
        repo = {"full_name": "toni/kayak-log"}
        self.feed = [{"id": 90 - n, "op_type": op, "repo": repo, "act_user": {"login": by}, "created": ago(60 * (n + 1)), **more} for n, (op, by, more) in enumerate((
            ("comment_issue", "ravi", {"content": "3|x", "comment": {"body": SECRET}}), ("create_issue", "ravi", {"content": f"3|{HOSTILE}"}), ("star_repo", "ravi", {}), ("commit_repo", "toni", {"content": json.dumps({"Len": 2, "Commits": [{"Sha1": "a", "Message": "Paint it\nx"}]})}),
            ("push_tag", "toni", {"ref_name": "refs/tags/v1"}), ("create_repo", "toni", {"created": "broken"})))]
        p = mock.patch.dict(APPS, gitea=(self.gitea, "api/v1/"))
        p.start()
        self.addCleanup(p.stop)

    def gitea(self, path, q, body):
        if path.endswith("/activities/feeds"):
            return self.feed[(int(q["page"]) - 1) * 30:int(q["page"]) * 30]
        if path == "repos/issues/search":
            return [i for i in ISSUES if q.get("q", "").casefold() in i["title"].casefold()]
        return {"user": {"login": "toni", "full_name": "Toni"}, "user/emails": [], "user/starred": [], "users/toni/heatmap": [], "repos/search": {"data": REPOS}, "repos/toni/kayak-log": REPOS[0], "repos/toni/mirror": REPOS[1],
                "repos/toni/kayak-log/commits": COMMITS, "repos/toni/mirror/commits": [], "repos/toni/kayak-log/issues/3": {k: v for k, v in ISSUES[0].items() if k != "repository"}}[path]

    def look(self, what, *args):
        got, left = getattr(register, what)(*args, HERE, apps=("code",))
        self.assertEqual(left, {})
        return got["code"]

    def test_what_a_thing_says(self):
        a, b = self.look("find", "boat")
        self.assertEqual((a.kind, a.key, a.title, a.at, a.about, a.outside), ("repo", "toni/kayak-log", "kayak-log", {}, "Where the boat went", False))
        self.assertEqual((b.kind, b.key, b.title, b.at, b.start, b.names, b.about, b.outside), ("issue", "toni/kayak-log#4", "Boat leaks", {}, f"{Y}-05-10T12:00:00+02:00", ("toni",), "Issue in toni/kayak-log, closed", True))
        self.assertEqual(register.get("repo", a.key, HERE), a)
        mirror, issue = self.look("find", "drop table")
        self.assertEqual((mirror.about, mirror.outside, issue.title, issue.outside), (HOSTILE, True, HOSTILE, True))
        self.assertEqual(register.get("issue", "toni/kayak-log#3", HERE), issue)

    def test_what_isnt_there(self):
        asked.clear()
        self.assertEqual([register.get("repo", k, HERE) for k in ("toni/gone", "toni/..", "x", "", "a/b/c")], [None] * 5)
        self.assertEqual([register.get("issue", k, HERE) for k in ("toni/kayak-log#9", "toni/kayak-log", "../..#1", "toni/kayak-log#x", "")], [None] * 5)
        self.assertEqual([path for _, path, _ in asked], ["repos/toni/gone", "repos/toni/kayak-log/issues/9"])

    def test_days(self):
        got = self.look("between", f"{Y}-05-10", f"{Y}-05-10")
        self.assertEqual([(t.kind, t.key, t.about) for t in got], [("repo", "toni/kayak-log", "2 commits"), ("repo", "toni/kayak-log", "Made"), ("issue", "toni/kayak-log#4", "Opened"), ("issue", "toni/kayak-log#3", "Opened")])
        self.assertEqual([(t.key, t.about) for t in self.look("between", f"{Y}-05-11", f"{Y}-05-11") if t.kind == "issue"], [("toni/kayak-log#4", "Closed")])

    def test_what_happened(self):
        got = self.look("lately", self.now - 3600)
        self.assertEqual([(h.event, h.thing.kind, h.thing.key, h.words) for h in got], [("tagged", "repo", "toni/kayak-log", "toni tagged v1 in toni/kayak-log"), ("pushed", "repo", "toni/kayak-log", "toni pushed 2 commits to toni/kayak-log: Paint it"),
                                                                                       ("issue", "issue", "toni/kayak-log#3", f"ravi opened toni/kayak-log#3: {HOSTILE}"), ("said", "issue", "toni/kayak-log#3", "ravi wrote on toni/kayak-log#3")])
        self.assertTrue(all(h.thing.outside for h in got))
        self.assertEqual(self.look("lately", self.now - 3600), got)
        self.assertEqual([h.event for h in self.look("lately", self.now - 90)], ["said"])
        self.assertNotIn(SECRET, json.dumps([(h.words, h.thing.said()) for h in got]))

    def test_a_long_feed_is_read_back_to_then(self):
        repo = {"full_name": "toni/kayak-log"}
        self.feed = [{"id": n, "op_type": "create_repo", "repo": repo, "act_user": {"login": "toni"}, "created": f"{time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(self.now - 60 * n))}Z"} for n in range(1, 201)]
        self.assertEqual(len(self.look("lately", self.now - 60 * 45 - 1)), 45)
        self.assertEqual(len([1 for _, path, _ in asked if path.endswith("feeds")]), 2)

    def test_away(self):
        away.add("gitea")
        self.assertEqual(register.find("boat", HERE, apps=("code",)), ({}, {"code": "didn't answer"}))
        with without("GITEA_TOKEN"):
            self.assertEqual(register.lately(0, HERE, apps=("code",)), ({}, {"code": "not set up"}))


if __name__ == "__main__":
    unittest.main()
