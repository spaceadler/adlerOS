"""What an automation may be: looked at the same way when it's saved and every
time before it runs, so a tool that became dangerous since, or a line changed
by hand, doesn't get through. It's made in the page only.

An action of level 3, and a mail, needs a yes of its own. The yes is to exactly
that: the same beginning, conditions, arguments and level. When any of it is
different, it's asked again."""
import datetime as dt
import hashlib
import json

import register
from features import ai_present, ai_rules
from features import automations_fields as fields
from features import automations_tools as tools
from features import automations_when as whens
from mcp.ask import Failed
from mcp.registry import APPS, TYPES

ACTIONS, NAME, TYPED, LINES = 5, 120, 5000, 200


class NeedsYes(Exception):
    """asks: each thing that has to be allowed, as asks() gives it."""

    def __init__(self, asks):
        super().__init__("This needs your yes first.")
        self.asks = asks


def checked(given):
    """{name, when, if, do} as it's kept, or ValueError with what's wrong."""
    when = whens.checked_when(given.get("when"))
    happened = when["kind"] == "event"
    ifs = whens.checked_if(given.get("if") or [], happened)
    does = given.get("do")
    if not isinstance(does, list) or not 0 < len(does) <= ACTIONS:
        raise ValueError(f"Do: one to {ACTIONS} actions.")
    does = [action(d, happened) for d in does]
    name = given.get("name") or ""
    if not isinstance(name, str):
        raise ValueError("The name has to be text.")
    return {"name": fields.clean(name, NAME) or sentence({"when": when, "if": ifs, "do": does})[:NAME], "when": when, "if": ifs, "do": does}


def action(given, happened):
    whens.only(given, "tool", "args")
    if not isinstance(given.get("tool"), str) or not isinstance(given.get("args", {}), dict):
        raise ValueError("Do: pick what has to be done.")
    tool = tools.tool_of(given["tool"])
    kinds = {n.rstrip("?"): k for n, (k, _) in tool.takes.items()}
    args = {k: v for k, v in given.get("args", {}).items() if v is not None and v != "" and v != []}
    for name, value in args.items():
        if name not in kinds:
            raise ValueError(f"{tool.title} doesn't take {str(name)[:40]}.")
        if TYPES[kinds[name]] is str and isinstance(value, str) and len(value) > TYPED or isinstance(value, list) and len(value) > LINES:
            raise ValueError(f"{tool.title}, {name}: that's too long.")
        fields.fits(tool.name, name, kinds[name], value, happened)
        if kinds[name] in ("day", "time"):
            in_time(tool, name, kinds[name], value)
    try:
        args = tool.checked(args)
    except Failed as e:
        raise ValueError(f"{tool.title}: {e}") from None
    if tools.level(tool, args) >= ai_rules.NEVER:
        raise ValueError("That can't be done by an automation.")
    if tool.name == fields.MAIL:
        tools.checked_mail(args)
    return {"tool": tool.name, "args": args}


def in_time(tool, name, kind, value):
    """A day or a time that's typed has to be one, also with its fields in."""
    day = {**dict.fromkeys(fields.DAYS, "2027-01-02"), "time": "10:00"}
    value = fields.fill(tool.name, name, value, day) if isinstance(value, str) else ""
    for read in (dt.date.fromisoformat,) if kind == "day" else (dt.date.fromisoformat, dt.datetime.fromisoformat, dt.time.fromisoformat):
        try:
            read(value)
            return
        except ValueError:
            pass
    raise ValueError(f"{tool.title}, {name}: write it as 2026-12-31" + ("" if kind == "day" else ", 2026-12-31T15:00 or 07:30") + ".")


# ------------------------------------------------------------ what needs a yes

def yes_to(a, one, level):
    """What a yes stands for."""
    return hashlib.sha256(json.dumps([a["when"], a["if"], one, level], sort_keys=True, ensure_ascii=False).encode("utf-8", "replace")).hexdigest()


def needed(a):
    """[(the action, its tool, its level, its yes)] of the ones that need one."""
    found = []
    for one in a["do"]:
        tool = tools.tool_of(one["tool"])
        level = tools.level(tool, one["args"])
        if level >= ai_rules.WIDE:
            found.append((one, tool, level, yes_to(a, one, level)))
    return found


def missing(a, yes):
    return [n for n in needed(a) if n[3] not in yes]


def asks(a, yes=()):
    """What the page shows before a yes: what it will do, what it touches now,
    what depends on it and whether it can be put back."""
    return [ask(a, *n) for n in missing(a, yes)]


def ask(a, one, tool, level, key):
    mine, args = tool.name in tools.MINE, one["args"]
    found = {} if mine else ai_present.attempt(lambda: ai_present.facts(tool, args)) or {}
    return {"yes": key, "tool": tool.name, "title": tool.title, "app": tool.app, "level": level, "why": ai_rules.LEVELS[tool.name][1] if tool.name in ai_rules.LEVELS else "it goes out at once, and nobody can take it back",
            "fields": shown(tool, args, found.get("names")), "present": found.get("present") or ai_present.UNKNOWN, "depends": found.get("depends") or {"known": False, "links": []},
            "undoable": bool(found.get("undoable")), "mail": tools.checked_mail(args) if tool.name == fields.MAIL else [], "out": tool.name in ai_rules.OUT or tool.name == fields.MAIL, "anyone": anyone(a["when"])}


def anyone(when):
    """Whether somebody else can set it off, by writing you for one."""
    return when["kind"] == "event" and register.APPS[when["app"]].outside in (register.THEIRS, register.SOME)


def shown(tool, args, names=None):
    """An action's arguments for the page. says: what an id is called."""
    about = {n.rstrip("?"): says for n, (_, says) in tool.takes.items()}
    return [{"name": k, "about": about.get(k, ""), "value": v, **({"says": names[k]} if names and names.get(k) else {})} for k, v in args.items()]


# --------------------------------------------------------------- in words

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
SAID = {"is": "is", "has": "has", "one_of": "is one of", "before": "is before", "after": "is after"}
NOT = {"is": "isn't", "has": "doesn't have", "one_of": "isn't one of", "before": "isn't before", "after": "isn't after"}


def small(text):
    return text[:1].lower() + text[1:]


def listed(names, last="and"):
    return names[0] if len(names) == 1 else f"{', '.join(names[:-1])} {last} {names[-1]}"


def sentence(a):
    """"When a mail came in and its title has “invoice”, add a task"."""
    did = listed([small(tools.tool_of(d["tool"]).title) for d in a["do"]])
    return f"{begins(a['when'])}{''.join(f' and {goes(c)}' for c in a['if'])}, {did}"


def begins(when):
    if when["kind"] == "event":
        what = register.APPS[when["app"]].events[when["event"]]
        return f"When {small(what)}" if what.split()[0] in ("A", "An", "Somebody", "You", "New", "It's") else f"When there's {small(what)}"
    if when["how"] == "hours":
        return "Every hour" if when["every"] == 1 else f"Every {when['every']} hours"
    if when["how"] == "date":
        return f"On {when['day']} at {when['at']}"
    days = when["days"]
    which = "Every day" if len(days) == 7 else "On weekdays" if days == [0, 1, 2, 3, 4] else f"Every {listed([WEEKDAYS[d] for d in days])}"
    return f"{which} at {when['at']}"


def goes(c):
    off, what = c.get("not", False), whens.FACTS[c["what"]][0]
    if c["what"] == "now":
        there = c["to"] != off
        return f"there's {'something' if there else 'nothing'} in {fields.app_name(register.APPS[c['app']])} then" + (f" with “{c['word']}”" if c.get("word") else "")
    if c["what"] == "outside":
        return what if c["to"] != off else "it's in your own words"
    to = c["to"] if isinstance(c["to"], list) else [c["to"]]
    return f"{what} {(NOT if off else SAID)[c['how']]} {listed([WEEKDAYS[x] if c['what'] == 'weekday' else f'“{x}”' if whens.FACTS[c['what']][1] == 'text' else str(x) for x in to], 'or')}"


# ------------------------------------------------------ what there is to pick

def picked_from(tool, name):
    """The kind of thing an argument is the id of, when the register can look for it."""
    kind = ai_present.IDS.get(tool.name, {}).get(name)
    app = register.app_of(kind) if kind and kind != "mail" else None  # Mail's tool knows a mail by another id
    return kind if app and app.find else None


def parts():
    """Everything the form is made of, as the register and the tools say it of
    themselves: a new app or tool is in it without a word here."""
    from mcp.tools_rest import CAN
    hints = {("home_do", "do"): sorted({x for can in CAN.values() for x in can} | {"open", "close"})}
    return {
        "apps": [{"id": a.id, "name": fields.app_name(a), "private": a.private, "outside": a.outside is register.THEIRS, "events": a.events if a.lately else {}, "between": bool(a.between)} for a in register.APPS.values()],
        "fields": [{"id": f, "says": says, "outside": outside, "always": f in fields.ALWAYS} for f, (says, outside) in fields.FIELDS.items()],
        "facts": [{"id": f, "says": says, "kind": kind, "how": whens.COMPARED[kind], "always": f in whens.ALWAYS} for f, (says, kind) in whens.FACTS.items()],
        "hours": list(whens.HOURS),
        "tools": [{"id": t.name, "title": t.title, "app": t.app, "appName": APPS[t.app][0] if t.app in APPS else "", "about": t.about, "level": tools.level(t), "private": t.app in ai_rules.PRIVATE,
                   "takes": [{"name": n.rstrip("?"), "kind": kind, "about": says, "needed": not n.endswith("?"), "fields": list(fields.may_fill(t.name, n.rstrip("?"), kind)), "pick": picked_from(t, n.rstrip("?")),
                              "hints": hints.get((t.name, n.rstrip("?")), [])} for n, (kind, says) in t.takes.items()]} for t in tools.every()],
        "starts": [s for s in STARTS if fine(s)],
    }


def fine(start):
    """Whether its app and tool are there."""
    try:
        return bool(checked(start))
    except ValueError:
        return False


STARTS = (
    {"name": "Pay what comes by mail", "when": {"kind": "event", "app": "mail", "event": "new"}, "if": [{"what": "title", "how": "has", "to": "invoice"}], "do": [{"tool": "tasks_add", "args": {"title": "Pay: {title}", "due": "{next_week}", "description": "{about}"}}]},
    {"name": "Go over a lecture", "when": {"kind": "event", "app": "calendar", "event": "ends"}, "if": [{"what": "title", "how": "has", "to": "lecture"}], "do": [{"tool": "tasks_add", "args": {"title": "Go over {title}", "due": "{tomorrow}"}}]},
    {"name": "Change the battery", "when": {"kind": "event", "app": "hass", "event": "battery"}, "if": [], "do": [{"tool": "tasks_add", "args": {"title": "Battery: {title}", "due": "{next_week}"}}]},
    {"name": "Plan the week", "when": {"kind": "time", "how": "daily", "at": "18:00", "days": [6]}, "if": [{"what": "now", "how": "is", "app": "trips", "to": False}], "do": [{"tool": "tasks_add", "args": {"title": "Plan the week", "due": "{day}"}}]},
    {"name": "Back from a trip", "when": {"kind": "event", "app": "trips", "event": "ends"}, "if": [], "do": [{"tool": "tasks_add", "args": {"title": "Unpack after {title}", "due": "{tomorrow}"}}, {"tool": fields.NOTIFY, "args": {"title": "{title} is over", "text": "Your photos and places of it are on its page in Trips."}}]},
)
