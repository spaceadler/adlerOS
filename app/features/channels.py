"""Live TV, looked back on: which channels were on, for how long and when.
Counted with what else plays (time_spent.py), in Live TV's window, on a TV
and in the car."""
import datetime as dt
from collections import defaultdict

from features.time_spent import played

TOP = 5


def watched(first, last):
    return [p for p in played(first, last) if p["kind"] == "channel"]


def by_channel(plays):
    """Each channel with how long, how often and when first and last, the
    longest first."""
    found = {}
    for p in plays:
        one = found.setdefault(p["item"], {"item": p["item"], "title": p["title"], "seconds": 0, "times": 0, "from": p["at"], "last": p["at"]})
        one.update(title=p["title"], seconds=one["seconds"] + p["seconds"], times=one["times"] + 1, last=p["at"])
    return sorted(found.values(), key=lambda c: -c["seconds"])


def days(first, last, viewer):
    plays = watched(first, last)
    return {"items": by_channel(plays)[:12], "seconds": sum(p["seconds"] for p in plays)}


def year(first, last, viewer):
    plays = watched(first, last)
    if not plays:
        return None
    on, hours, week, by_month, channels = defaultdict(int), [0] * 24, [0] * 7, defaultdict(list), by_channel(plays)
    for p in plays:
        on[p["day"]] += p["seconds"]
        hours[p["hour"]] += p["seconds"]
        week[dt.date.fromisoformat(p["day"]).weekday()] += p["seconds"]
        by_month[int(p["day"][5:7])].append(p)
    return {"seconds": sum(on.values()), "channels": channels[:TOP], "different": len(channels), "days": len(on), "hours": hours, "week": week,
            "busiest": list(max(on.items(), key=lambda x: x[1])), "months": [sum(p["seconds"] for p in by_month[m]) for m in range(1, 13)],
            "eras": {m: {"seconds": sum(p["seconds"] for p in x), "channel": by_channel(x)[0]["title"]} for m, x in by_month.items() if x}}
