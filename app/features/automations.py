"""Automations: when something happens, if this is so, do that, over all your
apps. What the page asks for; the rest is in automations_*.py:

    _fields   what may be filled in, and in which argument of which tool
    _tools    what can be done, and what each action leaves behind
    _when     the clock and the conditions
    _rules    what an automation may be, and what needs a yes
    _store    what's kept (data/automations.db)
    _run      the thread, a run, Undo and the test run

There's no tool for any of this, so an AI can't make, change, turn on or run
one, and nothing of level 4 or that deletes can be in one."""
from features import automations_run as run
from features import automations_rules as rules
from features import automations_store as store
from features import automations_tools as tools
from mcp.registry import APPS


def listed():
    last = store.last_runs()
    return {"all": store.switch(), "automations": [one(a, last.get(a["id"])) for a in store.every()]}


def one(a, last=None):
    """An automation as the page has it. problem: why it couldn't run as it is."""
    try:
        said, problem = rules.sentence(a), ""
        if rules.missing(rules.checked(a), a["yes"]):
            problem = "It needs your yes again."
    except (ValueError, KeyError) as e:  # an app or a tool that isn't there any more
        said, problem = a["name"], str(e) if isinstance(e, ValueError) else "Something it needs isn't there any more."
    return {**{k: a[k] for k in ("id", "name", "on", "when", "if", "do", "why")}, "sentence": said, "problem": problem, "last": last and ended(last)}


def save(given):
    """A new one, or with an id that one changed. NeedsYes with what has to be
    allowed first; yes: the ones you said yes to."""
    yes = given.get("yes") or []
    if not isinstance(yes, list) or not all(isinstance(y, str) for y in yes) or not isinstance(given.get("on"), bool):
        raise ValueError("on: true or false, yes: a list")
    a = rules.checked(given)
    had = store.one(given["id"])["yes"] if given.get("id") else []
    left = rules.asks(a, [*had, *yes])
    if left:
        raise rules.NeedsYes(left)
    if given["on"]:
        room(given.get("id"))
    store.keep({**a, "on": given["on"], "yes": [key for *_, key in rules.needed(a)]}, given.get("id"))
    return listed()


def room(which):
    minutes = store.full(which) if which else 0
    if minutes:
        raise ValueError(f"It ran as often as it may within an hour. It can go on in {minutes} minute{'s' if minutes > 1 else ''}.")


def turn(given):
    """{id, on}, or without an id all of them at once."""
    on, which = given.get("on"), given.get("id")
    if not isinstance(on, bool):
        raise ValueError("on: true or false")
    if which is None:
        if on and store.full():
            raise ValueError(f"They ran as often as they may within an hour. They can go on in {store.full()} minutes.")
        store.turn_all(on)
        return listed()
    a = store.one(which)
    if on:
        left = rules.asks(rules.checked(a), a["yes"])
        if left:
            raise rules.NeedsYes(left)
        room(a["id"])
    store.turn(a["id"], on)
    return listed()


def remove(which):
    """Yours to take away. Its lines in the history stay, and all it did."""
    store.remove(which)
    return listed()


def history(which=None, before=None):
    found = store.history(which, before, 51)
    return {"runs": [ended(r) for r in found[:50]], "more": len(found) > 50, "days": store.KEPT // 86400}


def ended(r):
    """A run for the page, without what's kept to undo it."""
    return {**{k: r[k] for k in ("id", "automation", "name", "at", "because", "state", "said")}, "depth": len(r["chain"]), "did": [step(d) for d in r["did"]]}


def step(d):
    tool = tools.TOOLS.get(d["tool"]) or tools.MINE.get(d["tool"], (0, None))[1]
    return {"title": tool.title if tool else d["tool"], "app": tool.app if tool and tool.app in APPS else "", "state": d["state"], "error": d["error"], "undo": bool(d["undo"]) and d["state"] == "done",
            "fields": rules.shown(tool, d["args"]) if tool else []}


def undo(given):
    run.undo(given.get("run"), given.get("which"))
    return ended(store.run_of(given["run"]))
