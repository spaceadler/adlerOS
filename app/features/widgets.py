"""The desktop's widgets: which there are, which you chose, and what
each shows right now."""
import json

from core.config import WIDGET_CATALOG
from core.settings import load_settings
from features.apps import installed_apps
from features.device import backups_info, device_info
from features.status import app_status



def widget_catalog():
    try:
        catalog = json.loads(WIDGET_CATALOG.read_text())
    except (OSError, ValueError):
        return {"max": 4, "default": [], "ids": set()}
    return {"max": int(catalog.get("max", 4)), "default": catalog.get("default", []),
            "ids": {w["id"] for w in catalog.get("widgets", []) if isinstance(w, dict) and "id" in w}}


def selected_widgets():
    """Your widgets in order; the catalog's defaults until you pick your own."""
    catalog = widget_catalog()
    chosen = load_settings().get("widgets")
    if not isinstance(chosen, list):
        chosen = catalog["default"]
    return [w for w in chosen if w in catalog["ids"]][:catalog["max"]]


def widget_data():
    """Everything the widgets show, in one go: they poll it every few seconds."""
    apps = installed_apps()
    status = app_status(apps)
    offline = [a["name"] for a in apps if not status[a["id"]]]
    device = device_info()
    return {
        "system": {k: device.get(k) for k in ("cpu", "cpus", "memory", "disk", "temperature", "uptime", "load", "source", "history", "beszel")},
        "apps": {"total": len(apps), "up": len(apps) - len(offline), "offline": offline},
        "backups": backups_info(),
    }
