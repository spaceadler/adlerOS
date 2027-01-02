"""The tools there are: each belongs to an app, says what it takes, and
whether it changes something. The files tools_*.py add theirs with @tool."""
from dataclasses import dataclass
from typing import Callable

from features import ai_rules
from mcp.ask import Failed

# id -> (its name, what a key with it may see). Whose words each holds, and
# which are private, is in mcp/whose.py.
APPS = {
    "calendar": ("Calendar", "Your events, free time, and what to have ready"),
    "tasks": ("Tasks", "Your projects and to-dos"),
    "contacts": ("Contacts", "People, their numbers and addresses, and birthdays"),
    "notes": ("Notes", "Luna's vaults, without your journal"),
    "links": ("Links", "What's linked to what, among the apps it may see"),
    "files": ("Files", "Your Desktop and User folders, without your journal and hidden files"),
    "documents": ("Documents", "Papers in Paperless, and the dates they set"),
    "news": ("News", "The sites you follow and their articles"),
    "photos": ("Photos", "Searching your photos, and looking at one"),
    "music": ("Music", "Songs, playlists and radio stations"),
    "media": ("Books, podcasts and videos", "What you have, and what you're in the middle of"),
    "tv": ("Live TV", "What's on, the TV guide and recordings, from ViniPlay"),
    "home": ("Home", "Your rooms and devices. It can't open a lock, a door or an alarm system"),
    "clock": ("Clock", "Your alarms"),
    "recipes": ("Recipes", "Recipes, the week's meals and the shopping lists, in Mealie"),
    "web": ("Web", "Searching the web, with your 4get"),
    "code": ("Code", "Your repositories in Gitea, private ones too, with their files, commits, issues and pull requests"),
    "torrents": ("Torrents", "What's in qBittorrent, how far it is and its files. It can add and pause, never delete"),
    "sync": ("Sync", "The folders and devices in Syncthing, what changed and the conflicts. It can pause and rescan"),
    "machine": ("This machine", "Your apps, how the machine is doing, and notifications"),
    "mail": ("Mail", "Your email. It can write drafts and never sends"),
    "journal": ("Journal", "What you wrote, except in locked parts"),
    "you": ("Your Time and places", "Where your time goes, where you were, and looking back"),
}
TYPES = {"text": str, "day": str, "time": str, "number": int, "yes": bool, "words": list}
TOOLS = {}


@dataclass(frozen=True)
class Tool:
    name: str
    title: str
    app: str
    about: str
    takes: dict
    change: bool
    run: Callable

    def schema(self):
        """What it takes, as JSON Schema."""
        kinds = {"text": {"type": "string"}, "day": {"type": "string", "format": "date"}, "time": {"type": "string"}, "number": {"type": "integer"},
                 "yes": {"type": "boolean"}, "words": {"type": "array", "items": {"type": "string"}}}
        # Optional ones end in "?".
        return {"type": "object", "properties": {name.rstrip("?"): {**kinds[kind], "description": says} for name, (kind, says) in self.takes.items()},
                "required": [n for n in self.takes if not n.endswith("?")], "additionalProperties": False}

    def listed(self):
        return {"name": self.name, "title": self.title, "description": self.about, "inputSchema": self.schema(),
                "annotations": {"title": self.title, "readOnlyHint": not self.change, "destructiveHint": False, "openWorldHint": False}}

    def checked(self, given):
        if not isinstance(given, dict):
            raise Failed("arguments: an object")
        kinds = {n.rstrip("?"): kind for n, (kind, _) in self.takes.items()}
        for name, value in given.items():
            if name not in kinds:
                raise Failed(f"{self.name} doesn't take {name!r}. It takes: {', '.join(kinds) or 'nothing'}")
            wanted = TYPES[kinds[name]]
            if value is not None and (not isinstance(value, wanted) or wanted is int and isinstance(value, bool)):
                raise Failed(f"{name}: {self.schema()['properties'][name]['type']}")
            if wanted is str and value and len(value) > 200_000 or wanted is list and value and not all(isinstance(v, str) for v in value):
                raise Failed(f"{name}: too long, or not text")
        for name in self.takes:
            if not name.endswith("?") and given.get(name) in (None, ""):
                raise Failed(f"{self.name} needs {name}")
        return {k: v for k, v in given.items() if v is not None}


def tool(app, name, title, about, /, change=False, **takes):
    """@tool(app, name, title, what it does, optional_="…"). A name in takes
    that ends in "_" is optional."""
    def add(run):
        if name in TOOLS or app not in (*APPS, "all"):
            raise ValueError(name)
        TOOLS[name] = Tool(name, title, app, about, {n[:-1] + "?" if n.endswith("_") else n: v for n, v in takes.items()}, change, run)
        return run
    return add


def allowed(key, app=None):
    """The tools a key has, on the server for one app or for all of them. None
    of level 4 (features/ai_rules.py), which is also one nobody gave a level."""
    return [t for t in TOOLS.values() if t.app in (*key["apps"], "all") and (key["change"] or not t.change) and ai_rules.level(t) < ai_rules.NEVER and (not app or t.app == app)]
