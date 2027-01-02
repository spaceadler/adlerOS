"""The whole register: every app is in it or left out for a reason, the private
ones say so, each thing can be linked, and nothing in it changes anything."""
import ast
import re
import unittest
from pathlib import Path

from world import HERE, STORAGE, World, Y, write

import register
from features import links, mood, search, websearch
from features.home import own_apps
from register import Thing, home, sync

LEFT_OUT = {
    "app-store": "which apps there are to install, nothing of yours",
    "settings": "how adlerOS is set up is nobody's to read or connect",
    "live-usage": "numbers of this moment",
    "terminal": "what's typed there is a secret, and it can change everything",
    "today": "shows what the others have",
    "ai": "reads the register itself, and its chats are about the others' things",
    "calculator": "a sum has no name to find it by and nothing to connect it to; looking back at a day shows them",
    "notepad": "its texts are files",
    "automations": "reads the register itself, and what it did is among the others' things",
    "chats": "comes once each account in a chat is known for the contact it belongs to",
}
PRIVATE = {"mail", "journal", "torrents", "places", "mood", "phone", "chats"}
# Whose words its things hold, as each app says it in its file. Strangers' is the answer when in doubt.
WHOSE = {register.THEIRS: {"mail", "documents", "torrents", "news", "web", "music", "videos", "podcasts", "books", "iptv", "gallery", "voice-memos", "files", "chats"},
         register.SOME: {"calendar", "code", "sync", "hass", "phone"}, register.TAKEN: {"tasks", "luna", "clock", "trips", "recipes", "contacts"}, register.NONE: {"journal", "places", "mood"}}
FILES = sorted(Path(register.__file__).parent.glob("*.py"))

# Names of functions that change something, here and in adlerOS's own features.
CHANGES = re.compile(r"(re)?(add|accept|change|choose|clear|confirm|connect|create|delete|disconnect|drop|edit|empty|forget|ignore|insert|install|keep|kept_as|lock|make|mark|move|new|notify|pause|post|put|relock|remember|remove|rename|rescan|resume|rewrite|"
                     r"rmtree|run|save|seal|sealed|send|set|share|start|stop|tell|to_trash|trash|unlink|unignore|update|upload|write|mkdir|rmdir|touch|chmod|executemany|executescript|urlopen|system|Popen)(_.*)?|.*_(add|change|choose|connect|create|delete|forget|move|new|remove|rename|save|send|set|start|write)")
HARMLESS = {"set"}  # Python's own


def things():
    """One of each kind, made by the apps themselves."""
    (STORAGE / "Notes" / "Journal" / "Diary").mkdir(parents=True)
    for path in ("Notes/Boat.md", f"Notes/Journal/Diary/{Y}-05-10.md", "boat plan.pdf"):
        (STORAGE / path).write_text("About the boat")
    write("settings.json", {"vaults": ["/user/Notes"], "journalFolder": "/user/Notes/Journal"})
    write(mood.OWN_FILE.name, {"trackers.json": mood.FIRST, f"{mood.BOOKS}{Y}-05-1": [{"_id": "e1", "end": f"{Y}-05-10T10:00:00Z", "note": "#mood(4)"}]})
    write(websearch.KEPT.name, {"favourites": [{"url": "https://lake.example.org/", "title": "Boat"}]})
    paths, keys = search.index_places()
    search._search.update(paths=paths, keys=keys, at=1.0)
    for app in register.APPS.values():
        for what, args in (("find", ("boat",)), ("find", ("a",)), ("between", (f"{Y}-05-09", f"{Y}-05-16"))):
            yield from getattr(register, what)(*args, HERE, apps=(app.id,))[0].get(app.id, ())


def calls(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            yield node, node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""


class Whole(World):
    def test_every_app_is_in_it_or_left_out_for_a_reason(self):
        own, there = {a["id"] for a in own_apps()}, set(register.APPS)
        self.assertEqual(own - there - set(LEFT_OUT), set(), "an app that isn't in the register: write its file, or say here why not")
        self.assertEqual((set(LEFT_OUT) & there, there - own), (set(), set()))
        self.assertLessEqual(set(LEFT_OUT), own)

    def test_private_and_outside_are_marked(self):
        for app in register.APPS.values():
            self.assertEqual(app.private, app.id in PRIVATE, app.id)
            self.assertIn(app.id, WHOSE[app.outside], "whose words does it hold? Say it in its file, and here")

    def test_an_app_that_doesnt_say_whose_words_isnt_taken(self):
        for said in ({}, {"outside": None}, {"outside": "maybe"}):
            with self.assertRaises(ValueError):
                register.register(register.App("new", ("new",), **said))
        self.assertNotIn("new", register.APPS)

    def test_what_says_its_all_yours_never_gives_a_strangers(self):
        for file in FILES:
            app = next((a for a in register.APPS.values() if (a.find or a.get).__module__ == f"register.{file.stem}"), None)
            if app and app.outside is register.NONE:
                self.assertNotIn("outside=", file.read_text().split("register(App(")[0], file.name)
        with self.assertRaises(ValueError):
            register.marked(register.APPS["journal"], Thing("entry", "k", "x", outside=True))

    def test_every_kind_can_be_linked(self):
        found = {}
        for t in things():
            found.setdefault(t.kind, t)
        # The made-up life has no mail server, no songs and no Syncthing, say: theirs are made here, or their keys
        # are as their own tests have them.
        found.setdefault("device", home.thing({"id": "light.desk", "name": "Desk", "kind": "light", "state": "on"}))
        found.setdefault("syncfolder", sync.folder({"id": "notes-1", "label": "Notes"}))
        found.setdefault("syncdevice", sync.device({"deviceID": "-".join(["AAAAAAA"] * 8), "name": "Laptop"}))
        for kind, key, at in (("mail", "m1|<a.b+c@example.org>", {"folder": "INBOX"}), ("task", "12", {"project": "1"}), ("alarm", "a1", {}), ("issue", "toni/kayak-log#4", {}), ("meal", "7", {}), ("song", "Lake/Élan - One.mp3", {}), ("album", "elan\x01lake", {}),
                              ("playlist", "Rowing.m3u8", {}), ("episode", "Media/Podcasts/Pond Talk|01 - Frogs.mp3", {"show": "Media/Podcasts/Pond Talk"}), ("audiobook", "li_1", {}), ("book", "a/Reed Boats - Ida Holm.epub", {}), ("film", "v1", {}),
                              ("series", "s1", {}), ("recording", "5", {}), ("article", "9", {"url": "https://news.example.org/9"}), ("feed", "2", {}), ("memo", "/user/Voice Memos/Idea.m4a", {}), ("photo", "00000001-1111-4111-8111-111111111111", {})):
            found.setdefault(kind, Thing(kind, key, "x", at))
        mine = {k for a in register.APPS.values() for k in a.kinds}
        self.assertEqual(mine - set(found), set())
        for kind, t in found.items():
            kept = links.thing({"kind": kind, "key": t.key, "title": t.title, "at": t.at})
            self.assertEqual((kept["kind"], kept["key"], kept["title"], kept["at"]), (t.kind, t.key, t.title, t.at))
            self.assertIsInstance(t.key, str)

    def test_every_kind_has_one_app(self):
        kinds = [k for a in register.APPS.values() for k in a.kinds]
        self.assertEqual((len(kinds), set(kinds) - set(links.KINDS)), (len(set(kinds)), set()))


class NothingChanges(unittest.TestCase):
    """Read from the files themselves: a call that changes something would have
    to be named otherwise than all of them are, which a person sees."""

    def wrong_in(self, text):
        tree, out = ast.parse(text), []
        own = {n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)} | {n.arg for n in ast.walk(tree) if isinstance(n, ast.arg)}
        mine = {t.id for n in ast.walk(tree) if isinstance(n, ast.Assign) for at in n.targets for t in ast.walk(at) if isinstance(t, ast.Name)}  # lists and dicts of its own
        brought = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) for a in n.names}
        out += [f"brings {name}" for name in brought - HARMLESS if CHANGES.fullmatch(name)]
        for node, name in calls(tree):
            on = node.func.value.id if isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name) else ""
            if name in ("open", "fdopen") or name == "replace" and on == "os" or CHANGES.fullmatch(name) and name not in own and on not in mine and name not in HARMLESS:
                out.append(f"calls {name}")
            said = [a.value for a in (*node.args, *(k.value for k in node.keywords)) if isinstance(a, ast.Constant) and isinstance(a.value, str)]
            if name == "immich_json" and said[:1] and said[0].startswith("search/"):
                continue  # how Immich takes a question
            if {"POST", "PUT", "PATCH", "DELETE"} & set(said) or {"body", "data", "method"} & {k.arg for k in node.keywords}:
                out.append(f"{name} sends something")
            if name == "execute" and not (said and said[0].startswith("SELECT")):
                out.append("changes a database")
        return out

    def test_no_file_of_the_register_changes_or_deletes(self):
        for file in FILES:
            self.assertEqual(self.wrong_in(file.read_text()), [], file.name)

    def test_it_would_see_one(self):
        for text in ("from features.calls import forget", "from features import calls\ncalls.forget()", "from features.contacts import contact_delete", "ask('POST', 'x')", "gitea.asked('x', body={})", "immich_json('assets', body={}, method='PUT')", "db.execute('DELETE FROM x')",
                     "db.execute(sql)", "real.unlink()", "open('x', 'w')", "os.replace('a', 'b')", "shutil.rmtree('x')", "path.write_text('x')", "torrents.change({})", "people.confirm('a', 'b', 'c')"):
            self.assertNotEqual(self.wrong_in(text), [], text)


if __name__ == "__main__":
    unittest.main()
