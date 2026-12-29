"""Home: your rooms and devices from Home Assistant, switching them, a
camera's picture, and setting the home up (adding devices, rooms, where it is)."""
import functools
import json
import re
import urllib.error

from web.router import get, post
from web.upstream import content_type

from features.hass import hass_connect, hass_do, hass_history, hass_home, hass_picture, hass_status
from features.house import change as change_rules, rules
from features.hass_setup import add_cancel, add_start, add_step, automation_open, brands, change, setup


def home(answer):
    """A route that asks Home Assistant: what goes wrong there, said the same way."""
    @functools.wraps(answer)
    def asking(req):
        try:
            return answer(req)
        except (KeyError, TypeError, json.JSONDecodeError):
            return req.send_json(502, {"error": "Home Assistant's answer wasn't what Home expects"})
        except LookupError:
            return req.send_json(409, {"error": "Home Assistant isn't connected"})
        except urllib.error.HTTPError as e:
            if e.code == 401:
                return req.send_json(409, {"error": "Home Assistant no longer takes the token", "refused": True})
            return req.send_json(502, {"error": {404: "Home Assistant doesn't have that any more", 400: "Home Assistant didn't take that", 500: "The device didn't do it"}.get(e.code, f"Home Assistant said {e.code}")})
        except PermissionError:
            return req.send_json(409, {"error": "Home Assistant no longer takes the token", "refused": True})
        except OSError:
            return req.send_json(502, {"error": "Home Assistant doesn't answer right now"})
        except ValueError as e:
            return req.send_json(400, {"error": str(e)})
    return asking


@get("/api/hass/status")
def status(req):
    return req.send_json(200, hass_status())


@post("/api/hass/connect")
def connect(req):
    token, url = str(req.body.get("token") or "").strip(), str(req.body.get("url") or "").strip()
    if not re.fullmatch(r"[A-Za-z0-9_=.-]{0,1000}", token) or len(url) > 500:
        return req.send_json(400, {"error": "That doesn't look like a Home Assistant token."})
    return req.send_json(200, hass_connect(token, url))


@get("/api/hass/home")
@home
def everything(req):
    return req.send_json(200, hass_home())


@post("/api/hass/do")
@home
def do(req):
    hass_do(req.body.get("id"), req.body.get("do"), req.body.get("value"))
    return req.send_json(200, {"ok": True})


@get("/api/hass/rules")
def by_calendar(req):
    """What the house does with your calendar and your alarm."""
    return req.send_json(200, {"rules": rules()})


@post("/api/hass/rules")
@home
def by_calendar_change(req):
    """{add: rule}, {remove: id} or {id, on}."""
    return req.send_json(200, {"rules": change_rules(req.body)})


@get("/api/hass/camera")
@home
def camera(req):
    with hass_picture(req.arg("id")) as r:
        kind = content_type(r)
        if not kind.startswith("image/") or "svg" in kind:
            return req.send(404, b"")
        req.pass_on(r, kind, cache="no-store")


@get("/api/hass/setup")
@home
def set_up(req):
    return req.send_json(200, setup())


@get("/api/hass/brands")
@home
def all_brands(req):
    return req.send_json(200, {"brands": brands()})


@post("/api/hass/add", body=256 * 1024)
@home
def add(req):
    """{"start": brand}, {"flow": id} for the step it's at, with "answer" for
    the next one, or with "cancel": true."""
    b = req.body
    if b.get("start"):
        return req.send_json(200, add_start(b["start"]))
    if b.get("cancel"):
        add_cancel(b.get("flow"))
        return req.send_json(200, {"ok": True})
    return req.send_json(200, add_step(b.get("flow"), b.get("answer")))


@post("/api/hass/change", body=16 * 1024)
@home
def changes(req):
    return req.send_json(200, change(req.body.get("do"), req.body))


@get("/api/hass/history")
@home
def history(req):
    return req.send_json(200, {"points": hass_history(req.arg("id"))})


@get("/api/hass/automation")
@home
def automation(req):
    return req.send_json(200, {"automation": automation_open(req.arg("id"))})
