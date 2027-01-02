"""What an automation can do: the tools that change something (mcp/registry.py),
by the levels in ai_rules.py, and two of its own, a notification and a mail to
addresses you typed. And what each one makes, so that it never starts the
automation that made it.

A tool nobody gave a level isn't here, nor one of level 4."""
import secrets

from features import ai_rules
from features.automations_fields import MAIL, NOTIFY
from features.mail import MailError, accounts, addresses
from features.mail_send import compose, hand_over, keep_copy, recipients
from features.notifications import notify
from mcp import server  # noqa: F401  (it loads every tool)
from mcp.ask import Failed
from mcp.registry import APPS, TOOLS, Tool

KEY = {"id": "automations", "name": "Automations", "apps": list(APPS), "change": True, "yours": True}


def show(key, title, text=""):
    notify("automations", title[:300], text[:1000], "app:automations")
    return {"ok": True}


def account_of(address):
    """The account an address of yours is in."""
    for a in accounts():
        for x in addresses(a):
            if not address or x.casefold() == address.casefold():
                return a, x if address else a["email"]
    raise Failed(f"{address} isn't one of your addresses in Mail" if address else "Mail has no account to send from")


def send(key, to, subject, text, sender=""):
    """Once, and no out-of-office answers it. Once it's gone nothing here fails,
    or it would look as if it could be sent again."""
    try:
        a, own = account_of(sender)
        mail, own, everyone = compose(a, {"from": own, "to": to, "subject": subject, "text": text}, None)
        mail["Auto-Submitted"] = "auto-generated"
        data = mail.as_bytes()
        refused = hand_over(a, own, everyone, data)
    except MailError as e:
        raise Failed(str(e)) from None
    try:
        keep_copy(a, mail, data)
    except (MailError, OSError) as e:
        print(f"automations: no copy in Sent: {e!r}"[:200], flush=True)
    return {"ok": True, "message": str(mail["Message-ID"]), **({"refused": refused} if refused else {})}


MINE = {
    NOTIFY: (2, Tool(NOTIFY, "Show a notification", "", "Shows a notification in adlerOS.", {"title": ("text", "Its title"), "text?": ("text", "What it says")}, True, show)),
    MAIL: (3, Tool(MAIL, "Send a mail", "mail", "Sends a mail by itself, without showing it to you first.",
                   {"to": ("text", "Who to: addresses, with commas between"), "subject": ("text", "Its subject"), "text": ("text", "What it says"), "sender?": ("text", "Which of your addresses it's from. The first account's when left out")}, True, send)),
}


def tool_of(name):
    """An action's tool, or ValueError when there's none for an automation."""
    found = MINE[name][1] if name in MINE else TOOLS.get(name)
    if not found or not found.change or level(found) >= ai_rules.NEVER:
        raise ValueError("That can't be done by an automation.")
    return found


def level(tool, args=None):
    return MINE[tool.name][0] if tool.name in MINE else ai_rules.level(tool, args)


def every():
    """All there are, an automation's own first."""
    return [t for _, t in MINE.values()] + [t for t in TOOLS.values() if t.change and level(t) < ai_rules.NEVER]


def checked_mail(args):
    """The addresses a mail goes to, each of them typed by you."""
    try:
        to = [p.addr_spec for p in recipients(args["to"])]
        account_of(args.get("sender", ""))
    except (MailError, Failed) as e:
        raise ValueError(str(e)) from None
    if not to:
        raise ValueError("It needs someone to go to.")
    return to


# ------------------------------------------------- what an action leaves behind

MOMENT = 120  # seconds in which what happens in an app counts as an action's doing
NOTHING = ()
# tool: what of the register's it touches, from (its arguments, what it gave,
# what's kept to undo it, now): [(the kind or app, the key or "*", from, until)].
# until None: for good. The register tells nothing of the ones with NOTHING.
LEAVES = {
    "tasks_add": lambda a, got, kept, now: [("task", str(got["id"]), now, None)],
    "tasks_change": lambda a, got, kept, now: [("task", a["id"], now, None)],
    "calendar_add": lambda a, got, kept, now: [("event", got["uid"], now, None)],
    "calendar_plan_task": lambda a, got, kept, now: [("event", got["uid"], now, None)],
    "calendar_change": lambda a, got, kept, now: [("event", a["uid"], now, None)],
    "you_trip_mark": lambda a, got, kept, now: [("trip", got["id"], now, None)],
    "clock_add_alarm": lambda a, got, kept, now: [("alarm", kept["alarm"]["id"], now, None)],
    "news_follow": lambda a, got, kept, now: [("feed", str(got["feed"]), now, None)] if got.get("feed") else [],
    "home_do": lambda a, got, kept, now: [("hass", "*", now, now + MOMENT)],  # a scene can open and close others
    "tv_record": lambda a, got, kept, now: [("iptv", "*", now, recorded(a) + 7200)],  # a recording gets its number once it's made
    MAIL: lambda a, got, kept, now: [("mail", got["message"], now, None)],
    **dict.fromkeys(("notes_new", "notes_append", "mail_draft", "mail_mark", "contacts_add", "links_add", "music_make_playlist", "recipes_plan_add", "recipes_buy", "files_new", "news_mark",
                     "code_new_issue", "code_comment", "torrents_add", "torrents_pause", "torrents_resume", "sync_rescan", "sync_pause", NOTIFY), NOTHING),
}


def recorded(a):
    from mcp.shared import moment
    return moment(a["stop"]).timestamp()


# Where in the register the ones that leave something leave it.
WHERE = {"tasks_add": "tasks", "tasks_change": "tasks", "calendar_add": "calendar", "calendar_plan_task": "calendar", "calendar_change": "calendar", "you_trip_mark": "trips", "clock_add_alarm": "clock",
         "news_follow": "news", "home_do": "hass", "tv_record": "iptv", MAIL: "mail"}


def leaves(tool, args, got, kept, now):
    """What a run of a tool left."""
    how = LEAVES.get(tool)
    if how == NOTHING:
        return []
    try:
        return how(args, got, kept or {}, now)
    except (TypeError, KeyError, ValueError, AttributeError, Failed):
        return maybe(tool, now, now)


def maybe(tool, begun, now):
    """When it can't be told: all that happens in its app in the next moments.
    Of a tool nobody thought about, in every app."""
    return [] if LEAVES.get(tool) == NOTHING else [(WHERE.get(tool, "*"), "*", begun, now + MOMENT)]


def number():
    return secrets.token_hex(6)
