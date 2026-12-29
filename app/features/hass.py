"""Home with Home Assistant: its token, your rooms, what's in them and how
it is, and switching it. Home Assistant talks to the devices; adlerOS shows
them and asks it for the few changes listed in DO, nothing else."""
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

from core.config import DATA, HOMELAB_MODE
from core.settings import install_setting
from core.util import write_private
from features.apps import installed_apps

HASS_FILE = DATA / "home-assistant.json"
FAVOURITES = DATA / "home-favourites.json"
ANSWER_MAX = 30 * 1024 * 1024
ENTITY = re.compile(r"[a-z_]{1,40}\.[a-z0-9_]{1,250}")

# What's shown of each kind, beside its name and state.
SHOWN = {
    "light": ("brightness", "color_temp_kelvin", "min_color_temp_kelvin", "max_color_temp_kelvin", "supported_color_modes", "rgb_color"),
    "switch": (), "input_boolean": (), "siren": (), "fan": ("percentage", "percentage_step"),
    "humidifier": ("humidity", "current_humidity", "min_humidity", "max_humidity"),
    "cover": ("current_position", "device_class", "supported_features"), "valve": ("current_valve_position", "supported_features"), "lock": (),
    "climate": ("temperature", "current_temperature", "min_temp", "max_temp", "target_temp_step", "hvac_modes", "hvac_action", "preset_modes", "preset_mode"),
    "water_heater": ("temperature", "current_temperature", "min_temp", "max_temp", "target_temp_step"),
    "media_player": ("media_title", "media_artist", "app_name", "volume_level", "source_list", "source", "supported_features"),
    "vacuum": ("battery_level", "supported_features"), "lawn_mower": ("supported_features",),
    "number": ("min", "max", "step", "unit_of_measurement"), "input_number": ("min", "max", "step", "unit_of_measurement"),
    "select": ("options",), "input_select": ("options",), "button": (), "input_button": (), "scene": ("id",), "script": (), "automation": ("id", "last_triggered"),
    "update": ("installed_version", "latest_version", "in_progress", "supported_features"),
    "sensor": ("unit_of_measurement", "device_class"), "binary_sensor": ("device_class",), "camera": (), "alarm_control_panel": ("code_format", "code_arm_required", "supported_features"),
    "person": (), "weather": ("temperature", "temperature_unit", "humidity"),
}
SWITCHED = ("light", "switch", "input_boolean", "siren", "fan", "humidifier", "media_player", "automation")

# (kind, what's done) -> (Home Assistant's service, the field its value goes in)
DO = {**{(kind, do): (f"turn_{do}", None) for kind in SWITCHED for do in ("on", "off")},
      ("light", "brightness"): ("turn_on", "brightness_pct"), ("light", "kelvin"): ("turn_on", "color_temp_kelvin"), ("light", "color"): ("turn_on", "rgb_color"),
      ("fan", "speed"): ("set_percentage", "percentage"), ("humidifier", "humidity"): ("set_humidity", "humidity"),
      ("cover", "open"): ("open_cover", None), ("cover", "close"): ("close_cover", None), ("cover", "stop"): ("stop_cover", None), ("cover", "position"): ("set_cover_position", "position"),
      ("valve", "open"): ("open_valve", None), ("valve", "close"): ("close_valve", None),
      ("lock", "lock"): ("lock", None), ("lock", "unlock"): ("unlock", None),
      ("climate", "temperature"): ("set_temperature", "temperature"), ("climate", "mode"): ("set_hvac_mode", "hvac_mode"), ("water_heater", "temperature"): ("set_temperature", "temperature"),
      ("media_player", "play"): ("media_play", None), ("media_player", "pause"): ("media_pause", None), ("media_player", "next"): ("media_next_track", None),
      ("media_player", "previous"): ("media_previous_track", None), ("media_player", "volume"): ("volume_set", "volume_level"),
      ("vacuum", "start"): ("start", None), ("vacuum", "pause"): ("pause", None), ("vacuum", "dock"): ("return_to_base", None),
      ("lawn_mower", "start"): ("start_mowing", None), ("lawn_mower", "pause"): ("pause", None), ("lawn_mower", "dock"): ("dock", None),
      ("number", "set"): ("set_value", "value"), ("input_number", "set"): ("set_value", "value"),
      ("select", "choose"): ("select_option", "option"), ("input_select", "choose"): ("select_option", "option"),
      ("button", "press"): ("press", None), ("input_button", "press"): ("press", None), ("scene", "press"): ("turn_on", None), ("script", "press"): ("turn_on", None), ("automation", "press"): ("trigger", None),
      ("climate", "preset"): ("set_preset_mode", "preset_mode"), ("media_player", "source"): ("select_source", "source"), ("update", "install"): ("install", None),
      ("alarm_control_panel", "home"): ("alarm_arm_home", "code"), ("alarm_control_panel", "away"): ("alarm_arm_away", "code"),
      ("alarm_control_panel", "night"): ("alarm_arm_night", "code"), ("alarm_control_panel", "disarm"): ("alarm_disarm", "code")}
WORDS = ("hvac_mode", "option", "preset_mode", "source")  # the fields that take a word; "code" may be left out, "rgb_color" takes three numbers, the rest one

ROOMS = ('{"rooms": [{% for a in areas() %}{{ {"id": a, "name": area_name(a), "has": area_entities(a)} | tojson }}{% if not loop.last %},{% endif %}{% endfor %}],'
         ' "hidden": {{ states | map(attribute="entity_id") | select("is_hidden_entity") | list | tojson }}}')
ROOMS_FOR = 60  # seconds the rooms are kept: they rarely change, the devices do
_rooms = {"at": 0.0, "got": None}
_lock = threading.Lock()


class Stay(urllib.request.HTTPRedirectHandler):
    """The token goes to the address you gave and nowhere it points on to."""
    def redirect_request(self, *_):
        return None


_open = urllib.request.build_opener(Stay).open


def hass():
    """(address or None, its token or None)."""
    try:
        saved = json.loads(HASS_FILE.read_text())
    except (OSError, ValueError):
        saved = {}
    saved = saved if isinstance(saved, dict) else {}
    return install_setting("HOMEASSISTANT_URL").rstrip("/") or saved.get("url") or found_hass(), saved.get("token")


def found_hass():
    """Home Assistant among your apps, by its port here."""
    host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
    app = next((a for a in installed_apps() if a["id"] == "home-assistant" or a.get("known") == "home-assistant"), None)
    return f"http://{host}:{app['port']}" if host and app and app.get("port") else None


def ask_open(method, path, body=None, timeout=20, conn=None):
    url, token = conn or hass()
    if not url or not token:
        raise LookupError("not set up")
    data = json.dumps(body).encode() if body is not None else None
    return _open(urllib.request.Request(f"{url}/api/{path}", data=data, method=method, headers={
        "Authorization": f"Bearer {token}", **({"Content-Type": "application/json"} if data else {})}), timeout=timeout)


def ask(method, path, body=None, timeout=20, conn=None):
    with ask_open(method, path, body, timeout, conn) as r:
        return json.loads(r.read(ANSWER_MAX))


def hass_status():
    url, token = hass()
    return {"connected": bool(url and token), "url": url or "", "found": bool(url), "fixed": bool(install_setting("HOMEASSISTANT_URL"))}


def hass_connect(token, url=""):
    """{ok, name} or {error}. An empty token disconnects."""
    _rooms.update(at=0.0, got=None)
    if not token:
        HASS_FILE.unlink(missing_ok=True)
        return {"ok": True}
    if url and not re.fullmatch(r"https?://[^\s/?#@]+(/[^\s?#]*)?", url):
        return {"error": "The address starts with http:// or https://, as in your browser."}
    url = url.rstrip("/")
    at = install_setting("HOMEASSISTANT_URL").rstrip("/") or url or found_hass()
    if not at:
        return {"error": "Home Assistant isn't among your apps here, so give its address too."}
    try:
        config = ask("GET", "config", conn=(at, token), timeout=15)
        name = str(config["location_name"])
        config["components"]  # nothing else answers with both
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return {"error": "That address sends on to another one. Give the one Home Assistant ends up at in your browser."}
        return {"error": {401: "Home Assistant doesn't take that token.", 403: "Home Assistant has blocked this machine, after too many wrong tries.",
                          400: "Home Assistant refused the request. Behind a proxy it needs trusted_proxies in its configuration.",
                          404: "Something answers there, but it isn't Home Assistant."}.get(e.code, f"Home Assistant said {e.code}.")}
    except (ValueError, KeyError, TypeError):
        return {"error": "Something answers there, but it isn't Home Assistant."}
    except OSError:
        return {"error": "Home Assistant doesn't answer at that address."}
    write_private(HASS_FILE, json.dumps({"token": token, **({"url": url} if url else {})}))
    return {"ok": True, "name": name}


def rooms():
    """{rooms: [{id, name, has: [entity]}], hidden: [entity]}, kept for a
    minute. Only an administrator's token may ask; without, no rooms."""
    with _lock:
        if _rooms["got"] is None or time.monotonic() - _rooms["at"] > ROOMS_FOR:
            try:
                got = ask("POST", "template", {"template": ROOMS})
            except urllib.error.HTTPError as e:
                if e.code not in (400, 401, 403):
                    raise
                got = {"rooms": [], "hidden": []}
            _rooms.update(at=time.monotonic(), got=got)
        return _rooms["got"]


def device(state, room):
    kind, a = state["entity_id"].split(".")[0], state.get("attributes") or {}
    return {"id": state["entity_id"], "kind": kind, "name": str(a.get("friendly_name") or state["entity_id"]), "state": state.get("state"), "room": room,
            **{"uid" if k == "id" else k: a[k] for k in SHOWN[kind] if a.get(k) is not None}}


def hass_home():
    """Your rooms and everything in the house that Home shows."""
    states = ask("GET", "states")
    got = rooms()
    where = {e: r["id"] for r in got["rooms"] for e in r["has"]}
    hidden = set(got["hidden"])
    devices = [device(s, where.get(s["entity_id"])) for s in states if s["entity_id"].split(".")[0] in SHOWN and s["entity_id"] not in hidden]
    return {"rooms": sorted(({"id": r["id"], "name": r["name"]} for r in got["rooms"]), key=lambda r: r["name"].lower()),
            "devices": sorted(devices, key=lambda d: d["name"].lower()), "favourites": favourites()}


def service_for(entity, do, value=None):
    """(kind, service, its fields) for one change. ValueError for any not in DO."""
    if not isinstance(entity, str) or not ENTITY.fullmatch(entity):
        raise ValueError("no such device")
    kind = entity.split(".")[0]
    service, field = DO.get((kind, do) if isinstance(do, str) else None, (None, None))
    if not service:
        raise ValueError("that can't be done with it")
    if field == "rgb_color":
        good = isinstance(value, list) and len(value) == 3 and all(type(v) is int and 0 <= v <= 255 for v in value)
    elif field == "code":
        good = value is None or isinstance(value, str) and re.fullmatch(r"[^\s]{1,32}", value)
    elif field in WORDS:
        good = isinstance(value, str) and 0 < len(value) <= 255
    else:
        good = value is None if field is None else type(value) in (int, float) and abs(value) < 1e9
    if not good:
        raise ValueError("that value can't be used")
    return kind, service, {field: value} if field and value is not None else {}


def hass_do(entity, do, value=None):
    """One change, one Home Assistant service."""
    kind, service, fields = service_for(entity, do, value)
    ask("POST", f"services/{kind}/{service}", {"entity_id": entity, **fields}, timeout=300 if kind == "update" else 30)


def hass_history(entity):
    """How something was over the last day: [[when, state]], at most 400."""
    if not ENTITY.fullmatch(entity):
        raise ValueError("no such device")
    since = datetime.now(timezone.utc) - timedelta(days=1)
    got = ask("GET", f"history/period/{since:%Y-%m-%dT%H:%M:%SZ}?" + urllib.parse.urlencode({"filter_entity_id": entity, "minimal_response": "", "no_attributes": ""}))
    points = [[datetime.fromisoformat(p["last_changed"]).timestamp(), p["state"]] for p in (got[0] if got else []) if p.get("state") not in (None, "unknown", "unavailable")]
    return points[::max(1, len(points) // 400 + (len(points) > 400))]


def favourites():
    try:
        got = json.loads(FAVOURITES.read_text())
    except (OSError, ValueError):
        return []
    return [e for e in got if isinstance(e, str)] if isinstance(got, list) else []


def favourite(entity, on):
    if not isinstance(entity, str) or not ENTITY.fullmatch(entity):
        raise ValueError("no such device")
    with _lock:
        write_private(FAVOURITES, json.dumps([e for e in favourites() if e != entity] + ([entity] if on else [])))


def hass_picture(entity):
    """A camera's picture now: the open answer."""
    if not ENTITY.fullmatch(entity) or not entity.startswith("camera."):
        raise ValueError("no such camera")
    return ask_open("GET", f"camera_proxy/{entity}")
