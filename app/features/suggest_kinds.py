"""What a kind of suggestion is, for features/suggest.py and the kinds in
suggest_*.py. A kind is a function with a line above it that says what it
reads, where it shows and for how long. It looks at facts only: a day, a
count, a known person. What somebody else wrote may be in a sentence, as
text, and never decides whether there is one.

A kind raises NotThere when an app it can't do without isn't set up, and Away
when one didn't answer. Either way it has nothing to say this time."""
import re
from dataclasses import dataclass, field
from typing import Callable

from register import APPS
from register.shared import line

# What a suggestion's one button opens. The page has each (suggest.js), and
# every one of them only opens a place with things filled in.
DOES = ("open", "task", "plan", "trip", "photos", "links", "link", "meal", "mood")
MOST = 5           # suggestions of one kind
WORDS, REASON = 200, 500
KEY = 1000

KINDS = {}


class NotThere(LookupError):
    """The app isn't set up."""


class Away(OSError):
    """The app didn't answer, or not all of it is known yet."""


@dataclass(frozen=True)
class Suggestion:
    key: str                       # the same for the same thing, however often it's worked out
    what: str
    why: str                       # one or two sentences with the facts
    say: str                       # the button
    do: str = "open"               # one of DOES
    fill: dict = field(default_factory=dict)  # what the button fills in, text only
    about: tuple = ()              # of the register's Things, the first is what opens
    person: str = ""               # the contact it suggests, for "Never suggest them"
    by: str = ""                   # the day it's too late after
    strong: float = 0.0            # 0 to 1, among those of its kind
    since: str = ""                # the day this began: a "Not this one" from before it is over


@dataclass(frozen=True)
class Kind:
    id: str
    name: str
    about: str                     # a line on when it shows
    reads: tuple                   # the register's apps
    find: Callable                 # (facts) -> [Suggestion]
    app: str                       # the app it has its line in
    past: tuple = ()               # of suggest_facts.PAST
    good: int = 3                  # on so many days it's shown, then it rests for a month
    useful: int = 2                # 1 to 3
    every: float = 1               # hours until it's worked out again
    limit: int = 20                # seconds it may take
    page_only: bool = False        # never in Your Day or in an app
    in_app: bool = True            # False when its app shows the same by itself
    thing: str = ""                # what its key is, of the register's kinds
    called: Callable = None        # or its name, from the key

    @property
    def private(self):
        return any(APPS[a].private for a in self.reads)


def kind(id, **said):
    """Above the function that finds them."""
    def claim(find):
        if id in KINDS or not set(said["reads"]) <= set(APPS) or said["app"] not in APPS:
            raise ValueError(f"{id}: there already, or about an app nobody knows")
        KINDS[id] = Kind(id=id, find=find, **said)
        return find
    return claim


def checked(one):
    """A suggestion as it may be shown, or ValueError."""
    texts = {k: v for k, v in one.fill.items() if isinstance(k, str) and isinstance(v, str)}
    if one.do not in DOES or texts != one.fill or not isinstance(one.key, str) or not 0 < len(one.key) <= KEY or not one.what or not one.why:
        raise ValueError("that's no suggestion")
    if one.by and not re.fullmatch(r"\d{4}-\d\d-\d\d", one.by):
        raise ValueError("by: a day")
    return Suggestion(**{**vars(one), "what": line(one.what, WORDS), "why": line(one.why, REASON), "fill": {k: v[:WORDS] for k, v in texts.items()}})
