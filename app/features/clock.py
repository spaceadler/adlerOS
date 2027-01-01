"""The Clock's alarms and timers and the Phone's lists, kept here so every
device has the same; and where a time zone's city is, for StandBy's
world clock map."""
import json
import re
import threading
from pathlib import Path

from core.config import DATA
from core.util import write_private
from features.calls import keep



def standby_where(tz):
    """Where a time zone's city is (zone1970.tab, as tzdata has it): for
    StandBy's World clock, which marks it on the map. The browser can't be
    asked over plain HTTP, and a time zone is close enough for a map."""
    if not re.fullmatch(r"[A-Za-z_+-]+(/[A-Za-z0-9_+-]+){0,2}", tz or ""):
        return {"tz": tz, "found": False}
    try:
        for line in Path("/usr/share/zoneinfo/zone1970.tab").read_text().splitlines():
            parts = line.split("\t")
            if line.startswith("#") or len(parts) < 3 or tz not in parts[2].split(","):
                continue
            m = re.fullmatch(r"([+-])(\d{2})(\d{2})(\d{2})?([+-])(\d{3})(\d{2})(\d{2})?", parts[1])
            if not m:
                break
            lat = (int(m[2]) + int(m[3]) / 60 + int(m[4] or 0) / 3600) * (1 if m[1] == "+" else -1)
            lon = (int(m[6]) + int(m[7]) / 60 + int(m[8] or 0) / 3600) * (1 if m[5] == "+" else -1)
            return {"tz": tz, "found": True, "lat": round(lat, 2), "lon": round(lon, 2), "city": tz.split("/")[-1].replace("_", " ")}
    except OSError:
        pass
    return {"tz": tz, "found": False}


# Clock's alarms, timers, stopwatch and cities (clock.js), one copy for every
# device: each page sends what it changed and asks for others' every few
# seconds. "at" is when it last changed (the page's clock, ms); the newer wins.
CLOCK_FILE = DATA / "clock.json"
_clock_lock = threading.Lock()


# The same for Phone's favorites and recents (phone.js).
SYNCED = {"clock": CLOCK_FILE, "phone": DATA / "phone.json"}


def clock_get(file=CLOCK_FILE):
    try:
        got = json.loads(file.read_text())
        return got if isinstance(got, dict) and isinstance(got.get("data"), dict) else {"at": 0, "data": None}
    except (OSError, ValueError):
        return {"at": 0, "data": None}


def clock_set(body, file=CLOCK_FILE):
    data, at = body.get("data"), body.get("at")
    if not isinstance(data, dict) or not isinstance(at, (int, float)):
        return None
    for key in ("cities", "alarms", "recents", "timers", "favorites"):
        if key in data and not isinstance(data[key], list):
            return None
    with _clock_lock:
        now = clock_get(file)
        if at >= (now.get("at") or 0):  # an older change doesn't undo a newer one
            now = {"at": at, "data": data}
            write_private(file, json.dumps(now))
            if file == SYNCED["phone"]:
                keep(data.get("recents") or [])
        return now
