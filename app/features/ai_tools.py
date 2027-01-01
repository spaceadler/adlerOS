"""The tools a model gets in a chat, and using one: in this process, as
mcp/server.py does. Which ones there are goes by the chat's picked apps, the
levels (ai_rules.py) and the one switch, and is looked at again at each use."""
import json
import sys
import traceback

from features import ai_connections, ai_rules
from mcp.ask import Failed
from mcp.registry import APPS, TOOLS, TYPES, allowed

RESULT = 12_000  # letters of one tool's answer
ABOUT = 200  # letters of a tool's description


def key_for(apps):
    """What a tool is called with, as if by a key with these apps."""
    return {"id": "ai-app", "name": "The AI app", "apps": list(apps), "change": True}


def tools_of(apps):
    """What a chat with these apps may use. Nothing of level 4, and nothing
    that changes something while the switch is off."""
    change = ai_connections.may_change()
    return {t.name: t for t in allowed(key_for(apps)) if t.name not in ai_rules.NOT_IN_A_CHAT and ai_rules.level(t) < ai_rules.NEVER and (change or not t.change)} if apps else {}


def every_tool():
    return tools_of(APPS)


def short(text):
    """A tool's description for a model: its first sentences, and of a very long
    one its first words."""
    while len(text) > ABOUT and ". " in text:
        text = text.rsplit(". ", 1)[0]
    if len(text) > ABOUT + 100:
        text = text[:ABOUT + 100].rsplit(" ", 1)[0].rstrip(",:;") + " and more"
    return text if text.endswith(".") else f"{text}."


def mended(tool, args):
    """A small model's usual slips: a number or a yes written as text, and
    optional ones left empty."""
    out, kinds = {}, {n.rstrip("?"): (kind, n.endswith("?")) for n, (kind, _) in tool.takes.items()}
    for name, value in args.items():
        kind, optional = kinds.get(name, (None, False))
        if value is None or optional and value == "":
            continue
        if kind and isinstance(value, str) and TYPES[kind] is int and value.strip().lstrip("-").isdecimal() and len(value) < 20:
            value = int(value)
        elif kind and isinstance(value, str) and TYPES[kind] is bool and value.strip().lower() in ("true", "false"):
            value = value.strip().lower() == "true"
        out[name] = value
    return out


def ready(call, tools):
    """The tool a model asked for and its checked arguments, or Failed with
    what to do about it."""
    tool = tools.get(call["name"])
    if not tool:
        other = TOOLS.get(call["name"])
        if other and ai_rules.level(other) >= ai_rules.NEVER:
            raise Failed("That can't be done from a chat.")
        if other and other.change and not ai_connections.may_change():
            raise Failed("The user has switched changes off for the AI. Only looking is possible now.")
        if other:
            raise Failed(f"{APPS[other.app][0] if other.app in APPS else 'That'} isn't picked for this chat. Only the user can pick it.")
        raise Failed(f"There's no tool {call['name']!r}. " + (f"There are: {', '.join(tools)}" if tools else "There are none in this chat."))
    if call.get("bad"):
        raise Failed(f"{tool.name}: {call['bad']}. Call it again with one like {json.dumps({n: '…' for n in tool.takes if not n.endswith('?')}, ensure_ascii=False)}")
    args = tool.checked(mended(tool, call["args"]))
    if ai_rules.level(tool, args) >= ai_rules.NEVER:
        raise Failed("That can't be done from a chat.")
    return tool, args


def ran(tool, apps, args):
    """(what it said, whether it went wrong, what it gave)."""
    if ai_rules.level(tool, args) >= ai_rules.NEVER:
        return "That can't be done from a chat.", True, None
    try:
        got = tool.run(key_for(apps), **args)
    except Failed as e:
        return str(e), True, None
    except Exception:  # noqa: BLE001 (whatever it is, the chat goes on)
        traceback.print_exc(file=sys.stderr)
        return "That app answered with something unexpected." + (" It may have been done or not: look before you try again." if tool.change else ""), True, None
    if isinstance(got, list) and any(isinstance(g, dict) and g.get("type") == "image" for g in got):
        return "a picture, which can't be shown here", True, None
    return json.dumps(got, ensure_ascii=False, separators=(",", ":"), default=str), False, got


def content(tool, text):
    """What a tool said, cut to fit, and marked as what it is."""
    return ai_rules.framed(tool.app, APPS[tool.app][0] if tool.app in APPS else "adlerOS", text[:RESULT], len(text) - RESULT)
