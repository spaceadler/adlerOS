"""Setting your home up from Home: adding a device (Home Assistant's own
steps for it, with its own words, turned into plain fields for the page),
rooms, what things are called, and where the house is."""
import json
import re
import threading
import time
import urllib.error

from features.hass import ENTITY, _rooms, ask, favourite, service_for
from features.hass_socket import talking

DOMAIN = re.compile(r"[a-z0-9_]{1,80}")
FLOW = re.compile(r"[A-Za-z0-9_-]{1,64}")
FLOWS = "config/config_entries/flow"
BRANDS_FOR = 24 * 3600
DAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
# What a scene keeps of each kind, beside its state.
KEPT = {"light": ("brightness",), "switch": (), "input_boolean": (), "fan": ("percentage",), "cover": ("current_position",), "climate": ("temperature",), "humidifier": ("humidity",)}
_brands = {"at": 0.0, "got": None}
_lock = threading.Lock()


# --------------------------------------------------------- what there is

def names(ask_socket, domains):
    """What Home Assistant calls these integrations."""
    got = ask_socket("frontend/get_translations", language="en", category="title", integration=sorted(domains))["resources"] if domains else {}
    return {d: got.get(f"component.{d}.title") or d.replace("_", " ").capitalize() for d in domains}


def setup():
    """The house's settings, rooms, devices, what's added and what's been found."""
    config = ask("GET", "config")
    with talking() as s:
        areas, devices, entries = s("config/area_registry/list"), s("config/device_registry/list"), s("config_entries/get")
        found = [f for f in s("config_entries/flow/progress") if (f.get("context") or {}).get("source") not in ("user", "reauth", "reconfigure")]
        called = names(s, {f["handler"] for f in found} | {e["domain"] for e in entries})
    shown = [e for e in entries if e.get("source") not in ("system", "ignore")]
    return {
        "place": {"name": config.get("location_name") or "", "latitude": config.get("latitude"), "longitude": config.get("longitude"), "elevation": config.get("elevation"),
                  "timeZone": config.get("time_zone"), "units": "metric" if (config.get("unit_system") or {}).get("length") == "km" else "us_customary",
                  "fixed": config.get("config_source") == "yaml"},
        "rooms": sorted(({"id": a["area_id"], "name": a["name"]} for a in areas), key=lambda a: a["name"].lower()),
        "devices": sorted(({"id": d["id"], "name": d.get("name_by_user") or d.get("name") or "Unnamed", "room": d.get("area_id"), "entries": d.get("config_entries") or [],
                            "about": " ".join(x for x in (d.get("manufacturer"), d.get("model")) if x)}
                           for d in devices if d.get("entry_type") != "service" and not d.get("disabled_by")), key=lambda d: d["name"].lower()),
        "zigbee": any(e["domain"] == "zha" and e.get("state") == "loaded" for e in entries),
        "added": sorted(({"id": e["entry_id"], "name": called[e["domain"]], "title": e.get("title") or "", "off": bool(e.get("disabled_by")),
                          "problem": "" if e.get("state") in ("loaded", "not_loaded") else str(e.get("reason") or e.get("state") or "").replace("_", " ")} for e in shown), key=lambda e: e["name"].lower()),
        "found": [{"flow": f["flow_id"], "name": called[f["handler"]], "title": str(((f.get("context") or {}).get("title_placeholders") or {}).get("name") or "")} for f in found],
    }


def brands():
    """Everything that can be added: [{id, name}], asked once a day."""
    with _lock:
        if _brands["got"] is None or time.monotonic() - _brands["at"] > BRANDS_FOR:
            with talking() as s:
                known = s("integration/descriptions")
                flat = {}

                def take(domain, about, brand=""):
                    inner = about.get("integrations")
                    if inner:
                        for d, a in inner.items():
                            take(d, a, about.get("name") or "")
                    elif about.get("config_flow") or about.get("supported_by"):
                        flat[f"{domain}"] = {"id": about.get("supported_by") or domain, "name": about.get("name") or "", "brand": brand}
                for part in ("core", "custom"):
                    for domain, about in ((known.get(part) or {}).get("integration") or {}).items():
                        take(domain, about)
                better = names(s, {d for d, a in flat.items() if not a["name"] or a["name"] == d})
            out = [{"id": a["id"], "name": better.get(d) or a["name"], **({"brand": a["brand"]} if a["brand"] and a["brand"].lower() not in (better.get(d) or a["name"]).lower() else {})} for d, a in flat.items()]
            _brands.update(at=time.monotonic(), got=sorted(out, key=lambda b: b["name"].lower()))
        return _brands["got"]


# --------------------------------------------------------- adding a device

def plain(text, holes=None):
    """Home Assistant's words without its Markdown, the {holes} filled in."""
    for k, v in (holes or {}).items():
        text = text.replace("{%s}" % k, str(v))
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r"\1 (\2)", text)
    return re.sub(r"[*`]{1,3}|<[^>]{1,80}>", "", text).strip()


def options(given, words):
    """Any of the ways options come, as [[value, label]]."""
    if isinstance(given, dict):
        return [[k, str(v)] for k, v in given.items()]
    out = []
    for o in given or []:
        if isinstance(o, dict):
            out.append([o.get("value"), str(o.get("label") or o.get("value"))])
        elif isinstance(o, (list, tuple)) and len(o) == 2:
            out.append([o[0], str(o[1])])
        else:
            out.append([o, words.get(str(o)) or str(o)])
    return out


def field(f, says, rooms, states):
    """One field of a step, for the page: kind is text, number, switch,
    choice, place, fixed, or other (one only Home Assistant's page can ask)."""
    name, chosen = f["name"], f.get("selector") or {}
    hint = (f.get("description") or {}).get("suggested_value") if isinstance(f.get("description"), dict) else None
    out = {"name": name, "label": says(f"data.{name}") or name.replace("_", " ").capitalize(), "help": says(f"data_description.{name}"),
           "required": bool(f.get("required")), "value": hint if hint is not None else f.get("default")}
    which, how = next(iter(chosen.items()), (f.get("type"), f))
    how = how if isinstance(how, dict) else {}
    many = bool(how.get("multiple"))
    if which in ("text", "string", "template", "serial_port", None):
        kind = {"kind": "text", "secret": how.get("type") == "password" or bool(f.get("secret")), "long": bool(how.get("multiline")) or which == "template", "many": many}
    elif which in ("integer", "float", "number", "positive_int"):
        kind = {"kind": "number", "min": how.get("min", f.get("valueMin")), "max": how.get("max", f.get("valueMax")), "step": 1 if f.get("type") == "integer" else how.get("step") or "any",
                "unit": how.get("unit_of_measurement") or "", "whole": f.get("type") == "integer"}
    elif which == "boolean":
        kind = {"kind": "switch"}
    elif which in ("select", "multi_select"):
        words = {o: says(f"{how['translation_key']}.options.{o}", "selector") for o in how.get("options") or [] if isinstance(o, str)} if how.get("translation_key") else {}
        kind = {"kind": "choice", "options": options(how.get("options"), words), "many": many or which == "multi_select", "free": bool(how.get("custom_value"))}
    elif which == "country" and how.get("countries"):
        kind = {"kind": "choice", "options": [[c, c] for c in how["countries"]], "names": "region"}
    elif which == "language" and how.get("languages"):
        kind = {"kind": "choice", "options": [[c, c] for c in how["languages"]], "names": "language"}
    elif which == "area":
        kind = {"kind": "choice", "options": [[r["area_id"], r["name"]] for r in rooms()], "many": many}
    elif which == "entity":
        wanted = [how, *(how.get("filter") if isinstance(how.get("filter"), list) else [how.get("filter") or {}])]
        domains = {d for w in wanted for d in (w.get("domain") if isinstance(w.get("domain"), list) else [w.get("domain")]) if d}
        kind = {"kind": "choice", "many": many, "options": [[s["entity_id"], (s.get("attributes") or {}).get("friendly_name") or s["entity_id"]] for s in states()
                                                            if not domains or s["entity_id"].split(".")[0] in domains]}
    elif which == "location":
        kind = {"kind": "place", "radius": bool(how.get("radius"))}
    elif which == "constant":
        kind = {"kind": "fixed", "value": how.get("value", f.get("value"))}
    else:
        kind = {"kind": "other"}
    return {**out, **kind}


def step(got):
    """A step of Home Assistant's, as the page shows it."""
    if got.get("type") in ("external_done", "progress_done", "show_progress_done"):
        got = ask("GET", f"{FLOWS}/{got['flow_id']}")
    handler, holes = got.get("handler") or "", got.get("description_placeholders") or {}
    asked, cache = f"component.{handler}", {}
    with talking() as s:
        words = {**s("frontend/get_translations", language="en", category="config", integration=[handler])["resources"],
                 **s("frontend/get_translations", language="en", category="selector", integration=[handler])["resources"]}
        name = names(s, {handler})[handler]

        def text(key):
            return plain(words.get(f"{asked}.{key}") or "", holes)

        def says(key, category=None):
            return text(f"selector.{key}") if category else text(f"config.step.{got.get('step_id')}.{key}")

        def rooms():
            return cache.setdefault("rooms", None) or cache.update(rooms=s("config/area_registry/list")) or cache["rooms"]

        def states():
            return cache.setdefault("states", None) or cache.update(states=ask("GET", "states")) or cache["states"]

        out = {"type": got["type"], "flow": got.get("flow_id"), "name": name, "title": says("title") or name, "text": says("description")}
        if got["type"] == "form":
            fields = []
            for f in got.get("data_schema") or []:
                if f.get("type") == "expandable":
                    section = f["name"]
                    inside = [field(x, lambda key, category=None, section=section: says(f"sections.{section}.{key}") if not category else says(key, category), rooms, states) for x in f.get("schema") or []]
                    fields += [{**x, "section": section, "sectionName": says(f"sections.{section}.name") or section.replace("_", " ").capitalize()} for x in inside]
                else:
                    fields.append(field(f, says, rooms, states))
            out["fields"] = fields
            out["errors"] = {k: text(f"config.error.{v}") or str(v).replace("_", " ").capitalize() for k, v in (got.get("errors") or {}).items()}
        elif got["type"] == "menu":
            given = got.get("menu_options") or []
            out["menu"] = [[k, plain(str(v), holes)] for k, v in given.items()] if isinstance(given, dict) else [[k, says(f"menu_options.{k}") or k.replace("_", " ").capitalize()] for k in given]
        elif got["type"] == "external":
            out["url"] = got.get("url") or ""
        elif got["type"] == "progress":
            out["text"] = text(f"config.progress.{got.get('progress_action')}") or out["text"]
        elif got["type"] == "abort":
            reason = got.get("reason") or ""
            out["text"] = ("This one needs an account with its maker's developer site first. That part is only on Home Assistant's own page."
                           if reason == "missing_credentials" else text(f"config.abort.{reason}") or reason.replace("_", " ").capitalize())
            out["reason"] = reason
        elif got["type"] == "create_entry":
            result = got.get("result")
            out.update(entry=result.get("entry_id") if isinstance(result, dict) else result, title=got.get("title") or name)
            _rooms.update(at=0.0, got=None)
    return out


def flow_error(e):
    """What Home Assistant says about an answer it didn't take."""
    try:
        said = json.loads(e.read(65536))
    except (ValueError, OSError):
        return ""
    wrong = said.get("errors") if isinstance(said, dict) else None
    if isinstance(wrong, dict):
        return "; ".join(f"{str(k).replace('_', ' ')}: {v if isinstance(v, str) else ', '.join(map(str, v)) if isinstance(v, list) else 'not right'}" for k, v in wrong.items())[:300]
    return str(said.get("message") or "")[:300] if isinstance(said, dict) else ""


def add_start(handler):
    if not isinstance(handler, str) or not DOMAIN.fullmatch(handler):
        raise ValueError("no such brand")
    return step(ask("POST", FLOWS, {"handler": handler, "show_advanced_options": False}, timeout=90))


def add_step(flow, answer=None):
    """The step a flow is at, or with an answer, the one after it."""
    if not isinstance(flow, str) or not FLOW.fullmatch(flow):
        raise ValueError("no such step")
    if answer is None:
        return step(ask("GET", f"{FLOWS}/{flow}", timeout=90))
    if not isinstance(answer, dict):
        raise ValueError("expected the step's fields")
    try:
        return step(ask("POST", f"{FLOWS}/{flow}", answer, timeout=120))
    except urllib.error.HTTPError as e:
        if e.code != 400:
            raise
        raise ValueError(flow_error(e) or "Home Assistant didn't take that") from None


def add_cancel(flow):
    if isinstance(flow, str) and FLOW.fullmatch(flow):
        ask("DELETE", f"{FLOWS}/{flow}")


# --------------------------------------------------------- automations, scenes

def automation(b):
    """An automation made in Home, as Home Assistant keeps it: one thing that
    sets it off, the days and hours it's for, and what's done. What the page
    sent stays in it (variables), so the page can open it again."""
    when, then = b.get("when"), b.get("then")
    if not isinstance(when, dict) or not isinstance(then, list) or not 0 < len(then) <= 30:
        raise ValueError("expected when, and what to do")
    kind = when.get("kind")
    if kind == "time":
        trigger = {"trigger": "time", "at": clock(when.get("at"))}
    elif kind in ("sunset", "sunrise"):
        minutes = int(number(when.get("offset") or 0, -720, 720))
        trigger = {"trigger": "sun", "event": kind, **({"offset": minutes * 60} if minutes else {})}
    elif kind == "state":
        trigger = {"trigger": "state", "entity_id": entity(when.get("id")), "to": word(when.get("to"))}
        if when.get("for"):
            trigger["for"] = {"minutes": int(number(when["for"], 1, 1440))}
    elif kind in ("above", "below"):
        trigger = {"trigger": "numeric_state", "entity_id": entity(when.get("id")), kind: number(when.get("than"), -1e9, 1e9)}
    else:
        raise ValueError("no such trigger")
    conditions = []
    days = b.get("days") or []
    if days:
        if not isinstance(days, list) or any(d not in DAYS for d in days):
            raise ValueError("expected days")
        conditions.append({"condition": "time", "weekday": days})
    if b.get("after") or b.get("before"):
        conditions.append({"condition": "time", **({"after": clock(b["after"])} if b.get("after") else {}), **({"before": clock(b["before"])} if b.get("before") else {})})
    actions = []
    for t in then:
        if not isinstance(t, dict):
            raise ValueError("expected what to do")
        domain, service, fields = service_for(t.get("id"), t.get("do"), t.get("value"))
        actions.append({"action": f"{domain}.{service}", "target": {"entity_id": t["id"]}, **({"data": fields} if fields else {})})
    kept = {k: b[k] for k in ("when", "days", "after", "before", "then") if b.get(k)}
    return {"alias": word(b.get("name")), "description": "Made in adlerOS", "triggers": [trigger], "conditions": conditions, "actions": actions, "mode": "single",
            "variables": {"adleros": json.dumps(kept)}}


def clock(value):
    if not isinstance(value, str) or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
        raise ValueError("expected a time, like 07:30")
    return f"{value}:00"


def entity(value):
    if not isinstance(value, str) or not ENTITY.fullmatch(value):
        raise ValueError("no such device")
    return value


def automation_open(number_):
    """An automation as the page made it, or None for one made elsewhere."""
    got = ask("GET", f"config/automation/config/{known(number_)}")
    try:
        return {"name": got.get("alias") or "", **json.loads(got["variables"]["adleros"])}
    except (KeyError, TypeError, ValueError):
        return None


def scene(name, ids):
    """A scene of how these are now."""
    if not isinstance(ids, list) or not 0 < len(ids) <= 200:
        raise ValueError("nothing to keep in it")
    wanted, kept = {entity(i) for i in ids}, {}
    for s in ask("GET", "states"):
        kind, a = s["entity_id"].split(".")[0], s.get("attributes") or {}
        if s["entity_id"] not in wanted or kind not in KEPT or s.get("state") in ("unavailable", "unknown"):
            continue
        keep = list(KEPT[kind])
        if kind == "light":
            keep += {"color_temp": ["color_temp_kelvin"]}.get(a.get("color_mode"), ["rgb_color"] if a.get("rgb_color") else [])
        kept[s["entity_id"]] = {"state": s["state"], **{k: a[k] for k in keep if a.get(k) is not None}}
    if not kept:
        raise ValueError("nothing here can be kept in a scene")
    return {"name": word(name), "entities": kept}


# --------------------------------------------------------- changes

def word(value, most=100):
    value = value.strip() if isinstance(value, str) else ""
    if not value or len(value) > most:
        raise ValueError("expected a name")
    return value


def known(value):
    if not isinstance(value, str) or not FLOW.fullmatch(value):
        raise ValueError("no such thing")
    return value


def number(value, low, high):
    if type(value) not in (int, float) or not low <= value <= high:
        raise ValueError(f"expected a number from {low} to {high}")
    return value


def change(do, b):
    """One change to how the home is set up."""
    if do in ("entry-remove", "entry-reload"):
        entry = f"config/config_entries/entry/{known(b.get('id'))}"
        ask("DELETE" if do == "entry-remove" else "POST", entry if do == "entry-remove" else f"{entry}/reload", timeout=60)
    elif do == "favourite":
        favourite(b.get("id"), b.get("on") is True)
        return {"ok": True}
    elif do == "automation-save":
        ask("POST", f"config/automation/config/{known(b['id']) if b.get('id') else str(time.time_ns() // 1_000_000)}", automation(b))
    elif do == "scene-save":
        ask("POST", f"config/scene/config/{time.time_ns() // 1_000_000}", scene(b.get("name"), b.get("ids")))
    elif do in ("automation-remove", "scene-remove"):
        ask("DELETE", f"config/{do.split('-')[0]}/config/{known(b.get('id'))}")
    elif do == "pair":
        ask("POST", "services/zha/permit", {"duration": 60})
    elif do == "restart":
        checked = ask("POST", "config/core/check_config", timeout=90)
        if checked.get("result") != "valid":
            raise ValueError(f"its settings have a mistake, so it stays as it is: {str(checked.get('errors'))[:200]}")
        try:
            ask("POST", "services/homeassistant/restart", {}, timeout=20)
        except (TimeoutError, ConnectionError, urllib.error.URLError) as e:
            if isinstance(e, urllib.error.HTTPError) and e.code not in (502, 503, 504):
                raise  # else it's going down, as asked
    else:
        with talking() as s:
            if do == "room-add":
                return {"ok": True, "id": s("config/area_registry/create", name=word(b.get("name")))["area_id"]}
            if do == "room-rename":
                s("config/area_registry/update", area_id=known(b.get("id")), name=word(b.get("name")))
            elif do == "room-remove":
                s("config/area_registry/delete", area_id=known(b.get("id")))
            elif do == "device":
                what = {**({"name_by_user": word(b["name"])} if "name" in b else {}), **({"area_id": known(b["room"]) if b["room"] else None} if "room" in b else {})}
                if what:
                    s("config/device_registry/update", device_id=known(b.get("id")), **what)
            elif do == "place":
                what = {}
                if "name" in b:
                    what["location_name"] = word(b["name"])
                if "latitude" in b or "longitude" in b:
                    what.update(latitude=number(b.get("latitude"), -90, 90), longitude=number(b.get("longitude"), -180, 180))
                if b.get("elevation") is not None:
                    what["elevation"] = round(number(b["elevation"], -500, 9000))
                if "timeZone" in b:
                    what["time_zone"] = word(b["timeZone"])
                if "units" in b:
                    if b["units"] not in ("metric", "us_customary"):
                        raise ValueError("metric or us_customary")
                    what["unit_system"] = b["units"]
                if what:
                    s("config/core/update", **what)
            else:
                raise ValueError("no such change")
    _rooms.update(at=0.0, got=None)
    return {"ok": True}
