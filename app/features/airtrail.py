"""AirTrail, where your flights are logged: its address, its API key (pasted
once, kept here, never sent to the page) and the flights. Optional: Trips
shows a trip's flights from it (features/trips.py)."""
import datetime as dt
import json
import urllib.error
import urllib.request

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private
from features.places import metres

KEY_FILE = DATA / "airtrail.json"


def airtrail():
    """(url or None, key or None)."""
    try:
        key = json.loads(KEY_FILE.read_text()).get("key")
    except (OSError, ValueError, AttributeError):
        key = None
    return service_url("AIRTRAIL_URL", "airtrail"), key or install_setting("AIRTRAIL_API_KEY") or None


def fetch(key=None):
    url, kept = airtrail()
    key = key or kept
    if not url or not key:
        raise LookupError("AirTrail isn't connected")
    for path in ("api/flight/list", "api/v1/flights"):  # the old address, and the one that takes over
        request = urllib.request.Request(f"{url}/{path}", headers={"Authorization": f"Bearer {key}", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=20) as r:
                got = json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code in (404, 410) and path == "api/flight/list":
                continue
            raise
        return (got.get("flights") or got.get("data") or []) if isinstance(got, dict) else got
    return []


def airtrail_status():
    url, key = airtrail()
    out = {"url": url, "configured": bool(url and key), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nokey" if url else "noapp"}
    try:
        return {**out, "ok": True, "flights": len(fetch())}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except (OSError, ValueError):
        return {**out, "error": "unreachable"}


def airtrail_connect(key):
    """Keeps a key that works; an empty one disconnects."""
    if not key:
        KEY_FILE.unlink(missing_ok=True)
        return airtrail_status()
    if not key.isascii() or not key.isprintable() or len(key) > 300:
        raise ValueError("That doesn't look like an API key.")
    fetch(key)
    write_private(KEY_FILE, json.dumps({"key": key}))
    return airtrail_status()


def named(end):
    """An airport, short: its code and its name."""
    end = end if isinstance(end, dict) else {}
    return {"code": end.get("iata") or end.get("icao") or "", "name": end.get("name") or "", "lat": end.get("lat"), "lon": end.get("lon")}


def flights(first, last):
    """The flights between two days, in order."""
    found = []
    for f in fetch():
        day = str(f.get("date") or f.get("departure") or "")[:10]
        if not first <= day <= last:
            continue
        a, b, line = named(f.get("from")), named(f.get("to")), f.get("airline")
        try:
            seconds = (dt.datetime.fromisoformat(f["arrival"].replace("Z", "+00:00")) - dt.datetime.fromisoformat(f["departure"].replace("Z", "+00:00"))).total_seconds()
        except (KeyError, TypeError, ValueError, AttributeError):
            seconds = 0
        far = metres((a["lat"], a["lon"]), (b["lat"], b["lon"])) if None not in (a["lat"], a["lon"], b["lat"], b["lon"]) else 0
        found.append({"day": day, "from": a, "to": b, "number": f.get("flightNumber") or "", "airline": (line.get("name") if isinstance(line, dict) else line) or "", "seconds": max(0, round(seconds)), "metres": round(far), "at": str(f.get("departure") or "")})
    return {"flights": sorted(found, key=lambda f: (f["day"], f["at"]))}
