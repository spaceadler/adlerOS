"""Running automations: one thread that looks what happened (app/register/)
and what time it is, and does what yours say. It asks only the apps one that's
on needs.

Each happening is given to an automation once, and that's written down before
anything is done, so a crash in the middle never does it twice. Nothing from
before one was turned on counts. What an automation made never begins that one
again, nor one of those that led to it. It stops by itself when one runs too
often or keeps failing, and says so."""
import datetime as dt
import sys
import threading
import time
import traceback

import register
from features import ai_present, ai_rules, ai_undo
from features import automations_fields as fields
from features import automations_rules as rules
from features import automations_store as store
from features import automations_tools as tools
from features import automations_when as whens
from features.alerts import zone
from features.notifications import notify
from mcp.ask import Failed

TICK, LOOK = 20, 60      # seconds between looks at the clock, and at the apps
OVERLAP = 15 * 60        # an app can be late with something; what was there already is known by its id
BACK = 3600              # after adlerOS or an app was away, what happened up to an hour ago still counts
GRACE = 10 * 60          # a time of the day that's longer ago than this is missed
DEEP = 5                 # automations that lead to one another
WEEK, ROWS = 7 * 86400, 50
_acting = threading.Lock()  # one run or one Undo at a time
_last = {"time": time.time(), "look": 0.0}


def automations_keeper():
    for r in store.cut_off():  # what it may have made isn't known, so all from then in that app counts as its own
        for d in r["did"]:
            store.mark(tools.maybe(d["tool"], r["at"], r["at"] + 4 * tools.MOMENT), r["chain"])
    while True:
        try:
            tick()
        except Exception as e:  # noqa: BLE001 (the next look may work)
            print(f"automations: {e!r}"[:300], flush=True)
        time.sleep(TICK)


def tick():
    now, all_of_them = time.time(), store.switch()
    since, _last["time"] = _last["time"], now
    mine = [a for a in store.every() if a["on"]] if all_of_them["on"] else []
    here = zone()
    for a in mine:
        if a["when"]["kind"] == "time":
            for which, at in whens.times(a["when"], max(since, a["since"], all_of_them["since"], now - GRACE), now, here):
                begun(a, None, which, at)
    if now - _last["look"] >= LOOK:
        _last["look"] = now
        happenings([a for a in mine if a["when"]["kind"] == "event"], all_of_them["since"], now, here)


def happenings(mine, since, now, here):
    apps = {a["when"]["app"] for a in mine if a["when"]["app"] in register.APPS}
    if not apps:
        return
    looked = store.say("looked", {})
    from_ = {app: max(looked.get(app, now), now - BACK) - OVERLAP for app in apps}
    got, _ = register.lately(min(from_.values()), here, apps=apps)
    found = sorted(((h.at, app, h) for app, hs in got.items() for h in hs if h.at > from_[app]), key=lambda x: x[0])
    for _, app, h in found:
        for a in mine:
            if a["when"]["app"] == app and a["when"]["event"] == h.event and h.at > max(a["since"], since):
                begun(a, h, h.id, dt.datetime.fromtimestamp(h.at, here))
    store.put("looked", {**looked, **dict.fromkeys(got, now)})


def still(a):
    """Whether it's on and as it was when this look began."""
    try:
        return store.switch()["on"] and (lambda now: now["on"] and now["version"] == a["version"])(store.one(a["id"]))
    except LookupError:
        return False


def begun(a, happened, which, at):
    """One happening, or one time, for one automation."""
    if not still(a) or not store.claim(a["id"], which):
        return
    app = register.APPS[a["when"]["app"]] if happened else None
    because = (happened.words or happened.thing and happened.thing.title or "") if happened else f"It was {at:%H:%M}"
    try:
        if not all(whens.holds(c, happened, app, at) for c in a["if"]):
            return
    except (whens.Unknown, *register.AWAY) as e:
        return store.note(a, because, "skipped", f"It couldn't be said whether it should: {e}.")
    chain = store.chain_of(app.id, happened) if happened else []
    if a["id"] in chain or len(chain) >= DEEP:
        return store.note(a, because, "skipped", "This may be its own doing, so it didn't begin again." if a["id"] in chain else f"{DEEP} automations led to this already.")
    with _acting:
        run(a, happened, app, at, because, [*chain, a["id"]])


def off(a, why, because=""):
    """The engine turns one off, and says so."""
    store.turn(a["id"], False, why)
    store.note(a, because, "stopped", why)
    notify("automations", f"“{a['name']}” was turned off", why, "app:automations")


def run(a, happened, app, at, because, chain):
    try:  # the same look as when it was saved
        right = rules.checked(a)
        if rules.missing(right, a["yes"]):
            return off(a, "What it does is more serious now than when you allowed it. Open it and save it again.", because)
    except ValueError as e:
        return off(a, f"It can't run as it is: {e}", because)
    try:
        said = fields.facts(happened, app, a["when"].get("event"), at)
    except register.AWAY as e:
        return store.note(a, because, "skipped", f"What happened couldn't be read: {e}.")
    try:
        number = store.begin(a, because, chain)
    except store.TooMany as e:
        if str(e) == "one":
            return off(a, f"It ran {store.AN_HOUR} times within an hour, and that's the most it may.", because)
        why = f"Together they ran {store.ALL_AN_HOUR} times within an hour, and that's the most they may."
        store.turn_all(False, why)
        store.note(a, because, "stopped", why)
        return notify("automations", "All automations were turned off", why, "app:automations")
    done, wrong = [], ""
    for one in right["do"]:
        if not still(a):
            wrong = "It was turned off or changed in the middle."
            break
        tool = tools.tool_of(one["tool"])
        done.append({"tool": tool.name, "args": one["args"], "state": "running", "error": "", "undo": None})
        store.did(number, done)
        done[-1].update(act(tool, one["args"], said, chain))
        store.did(number, done)
        if done[-1]["state"] == "failed":
            wrong = f"{tool.title}: {done[-1]['error']}"
            break
    failed = store.ended(number, a, "failed" if wrong else "done", wrong)
    if failed >= store.IN_A_ROW and still(a):
        off(a, f"It didn't work {failed} times in a row. The last time: {wrong}"[:500])


def act(tool, args, said, chain):
    """One action, really done: {args, state, error, undo}."""
    began, ready = time.time(), args
    try:
        ready = fields.filled(tool, args, said)
        level = tools.level(tool, ready)
        if level >= ai_rules.NEVER:
            raise Failed("That can't be done by an automation.")
        mine = tool.name in tools.MINE
        was = ai_present.present(tool.name, ready)[1] if level >= ai_rules.WIDE and not mine else None
        before = ai_present.attempt(lambda: (ai_undo.before(tool.name, ready),) if ai_undo.can(tool.name, ready, was) else None) if not mine else None
        got = tool.run(tools.KEY, **ready)
    except Exception as e:  # noqa: BLE001 (whatever an app does, the thread goes on)
        store.mark(tools.maybe(tool.name, began, time.time()), chain)  # it may have been done all the same
        if not isinstance(e, Failed):
            traceback.print_exc(file=sys.stderr)
        return {"args": ready, "state": "failed", "error": str(e)[:300] if isinstance(e, Failed) else "That app answered with something unexpected. It may have been done or not.", "undo": None}
    undo = ai_present.attempt(lambda: ai_undo.after(tool.name, ready, got, was, before[0])) if before else None
    store.mark(tools.leaves(tool.name, ready, got, undo, began), chain)
    return {"args": ready, "state": "done", "error": "", "undo": undo}


def undo(number, which):
    """Puts one action back, if it's still as it was left. Yours only."""
    with _acting:
        r = store.run_of(number)
        one = r["did"][which] if type(which) is int and 0 <= which < len(r["did"]) else None
        if not one or one["state"] != "done" or not one["undo"]:
            raise ValueError("That can't be undone.")
        try:
            ai_undo.back(one["tool"], one["args"], one["undo"])
        except Failed as e:
            raise ValueError(str(e)) from None
        one["state"] = "undone"
        store.did(number, r["did"])


# ------------------------------------------------------------- the test run

def test(given):
    """What one would have done in the last seven days. Nothing in here can run
    an action: it only fills in what each would be given."""
    a, here, now, kept = rules.checked(given), zone(), time.time(), {}
    if a["when"]["kind"] == "time":
        app, full, found = None, False, [(None, at) for _, at in whens.times(a["when"], now - WEEK, now, here)]
    else:
        app = register.APPS[a["when"]["app"]]
        got, without = register.lately(now - WEEK, here, apps=(app.id,))
        if without:
            raise ValueError(f"{fields.app_name(app)} didn't answer ({without[app.id]}), so there's nothing to try it on now.")
        full = len(got[app.id]) >= register.MOST
        found = [(h, dt.datetime.fromtimestamp(h.at, here)) for h in got[app.id] if h.event == a["when"]["event"]]

    def look(name, day, where):
        if (name, day) not in kept:
            kept[name, day] = whens.look(name, day, where)
        return kept[name, day]
    found.sort(key=lambda f: f[1])
    rows, unknown, own = [], 0, 0
    for h, at in found:
        try:
            if not all(whens.holds(c, h, app, at, look) for c in a["if"]):
                continue
        except (whens.Unknown, *register.AWAY):
            unknown += 1
            continue
        if h and given.get("id") in store.chain_of(app.id, h):
            own += 1
            continue
        said = fields.facts(h, app, a["when"].get("event"), at)
        rows.append({"at": at.timestamp(), "because": h.words if h else f"{at:%H:%M}", "outside": bool(h and h.outside), "do": [would(one, said) for one in a["do"]]})
    often = any(rows[i + store.AN_HOUR]["at"] - rows[i]["at"] < 3600 for i in range(len(rows) - store.AN_HOUR))
    return {"sentence": rules.sentence(a), "looked": len(found), "would": len(rows), "unknown": unknown, "own": own, "often": often, "full": full, "rows": rows[::-1][:ROWS]}


def would(one, said):
    tool = tools.tool_of(one["tool"])
    try:
        return {"title": tool.title, "app": tool.app, "fields": rules.shown(tool, fields.filled(tool, one["args"], said)), "wrong": ""}
    except Failed as e:
        return {"title": tool.title, "app": tool.app, "fields": [], "wrong": str(e)[:300]}
