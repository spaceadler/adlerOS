"""What an automation may fill in, and where. An action's values are typed by
you, or hold fields of what happened, like "Answer: {title}". Most of those can
be a stranger's words (a mail's subject, a song's name), so the arguments that
take them are listed here for each tool: only text that's shown to you, as a
title or a note. Never who gets something, an address, a path, which thing is
changed, a device or a command. A tool that isn't listed takes none.

It's looked at when an automation is saved and again each time it runs."""
import datetime as dt
import functools
import re
import unicodedata

from features import ai_rules, people
from mcp.ask import Failed

# name: (what it is, whether it can be somebody else's words)
FIELDS = {
    "title": ("Its title", True),
    "about": ("The line about it, like who a mail is from", True),
    "where": ("Where it is", True),
    "who": ("Who it's with", True),
    "starts": ("Its own day and time", True),
    "app": ("The app", False),
    "event": ("What happened, in adlerOS's words", False),
    "day": ("The day it happened", False),
    "tomorrow": ("The day after", False),
    "next_week": ("A week after", False),
    "time": ("The time it happened", False),
}
DAYS = ("day", "tomorrow", "next_week")
ALWAYS = (*DAYS, "time")  # there's one of these without anything having happened, too
OWN = tuple(f for f, (_, outside) in FIELDS.items() if not outside)  # adlerOS makes them itself
MAIL, NOTIFY = "automation_mail", "automation_notify"  # an automation's own actions (automations_tools.py)

# The arguments that may hold words from outside. All of it is text you read in
# its app. What isn't here on purpose: a calendar event's place (it's looked up
# as an address), a playlist's and a file's name, a file's text (it could be a
# script), an issue's or a comment's text (others read it), a link's names, and
# new words in place of ones that are there.
TEXT = {
    "tasks_add": ("title", "description"),
    "calendar_add": ("title", "notes"),
    "notes_new": ("text",),
    "notes_append": ("text",),
    "mail_draft": ("subject", "text"),
    "clock_add_alarm": ("label",),
    "contacts_add": ("text",),
    "recipes_plan_add": ("title",),
    "recipes_buy": ("text",),
    "you_trip_mark": ("title", "note"),
    NOTIFY: ("title", "text"),
}
MARKDOWN = {("notes_new", "text"), ("notes_append", "text")}  # Luna draws pictures and pages in these
DATED = {"notes_new": ("path",), "files_new": ("path",)}  # a day in a new file's name, which is digits
SENT = {MAIL: ("subject", "text")}  # it leaves the house, so only what adlerOS says itself

A_FIELD = re.compile(r"\{([A-Za-z_]{1,30})\}")
LONG = {"title": 200, "about": 300, "where": 200, "who": 200, "starts": 40}
# Letters that look like nothing, beside the ones Unicode has as such.
NOTHING = re.compile("[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164\ufe00-\ufe0f\uffa0\U000e0000-\U000e0fff]")
# Inside a link, a picture's address or HTML: what's filled in there would be a part of it.
INSIDE = re.compile(r"(\]\(|<|\[\[|://)[^)\]>\s]*$")


def may_fill(tool, name, kind):
    """The fields an argument may hold. tool: its name. kind: as in mcp/registry.py."""
    if name in SENT.get(tool, ()):
        return OWN
    if tool in ai_rules.OUT or tool in SENT:
        return ()
    if name in TEXT.get(tool, ()):
        return tuple(FIELDS)
    if name in DATED.get(tool, ()) or kind == "day":
        return DAYS
    return ALWAYS if kind == "time" else ()


def used(value):
    """The fields a typed value asks for, known or not."""
    return A_FIELD.findall(value) if isinstance(value, str) else [f for v in value for f in A_FIELD.findall(v)] if isinstance(value, list) else []


def fits(tool, name, kind, value, happened):
    """ValueError when this argument can't hold what was typed. happened: it
    begins with something that happened, not at a time."""
    for field in used(value):
        if field not in FIELDS:
            raise ValueError(f"{name}: there's no field {{{field}}}")
        if field not in may_fill(tool, name, kind):
            raise ValueError(f"{name}: {{{field}}} can't be filled in here" + (". It can be somebody else's words" if FIELDS[field][1] else ""))
        if not happened and field not in ALWAYS:
            raise ValueError(f"{name}: at a time of the day there's no {{{field}}}")
    if (tool, name) in MARKDOWN and isinstance(value, str):
        for m in A_FIELD.finditer(value):
            if INSIDE.search(value[:m.start()]):
                raise ValueError(f"{name}: {{{m[1]}}} can't be inside a link, a picture or HTML")


def clean(value, most):
    """Somebody's words as one plain line: nothing that can't be seen or turns
    the direction of the text, and not too long."""
    text = NOTHING.sub("", str(value or "")[:20_000])
    text = "".join(" " if unicodedata.category(c) in ("Zl", "Zp", "Zs") or c in "\t\r\n" else "" if unicodedata.category(c)[0] == "C" else c for c in text)
    text = " ".join(text.split())
    return text if len(text) <= most else f"{text[:most - 1].rstrip()}…"


def plain_markdown(text):
    """The same words with nothing in them that Markdown or HTML would act on."""
    return text.translate(str.maketrans("[]<>`\\|$", "()‹›' / ")).replace("://", ": //").lstrip("-#+*=~:%>! ")


def facts(happened, app, event, at):
    """{field: its words} of one happening. app, event: the register's App and
    its event, or None at a time of the day. at: the moment, in your zone."""
    said = {"day": at.date().isoformat(), "tomorrow": (at.date() + dt.timedelta(days=1)).isoformat(), "next_week": (at.date() + dt.timedelta(days=7)).isoformat(), "time": f"{at:%H:%M}"}
    if not happened:
        return said
    t = happened.thing
    called = people.contacts() if t and t.who else {}
    raw = {"title": t.title if t else happened.words, "about": t.about if t else "", "where": ", ".join(p.name for p in t.where) if t else "",
           "who": ", ".join([*(called[i] for i in t.who if i in called), *t.names]) if t else "", "starts": t.start[:16].replace("T", " ") if t else ""}
    return {**said, "app": app_name(app), "event": app.events[event], **{k: clean(v, LONG[k]) for k, v in raw.items()}}


@functools.cache
def names():
    from features.home import own_apps
    return {a["id"]: a["name"] for a in own_apps()}


def app_name(app):
    return names().get(app.id, app.id)


def fill(tool, name, value, said):
    """A typed value with its fields. Once over it: braces in what's filled in
    are only braces."""
    def one(text):
        put = lambda m: plain_markdown(said.get(m[1], "")) if (tool, name) in MARKDOWN and FIELDS[m[1]][1] else said.get(m[1], "")  # noqa: E731
        return A_FIELD.sub(put, text)
    return one(value) if isinstance(value, str) else value


def filled(tool, args, said):
    """All of an action's arguments, ready for the tool, or Failed."""
    done = {}
    for name, value in args.items():
        kind = {n.rstrip("?"): k for n, (k, _) in tool.takes.items()}.get(name)
        if any(f not in may_fill(tool.name, name, kind) for f in used(value)):  # also when it was saved some other way
            raise Failed(f"{name}: that can't be filled in")
        value = fill(tool.name, name, value, said)
        if value != "" or f"{name}?" not in tool.takes:
            done[name] = value
    return tool.checked(done)
