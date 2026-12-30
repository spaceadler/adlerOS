"""The journal in numbers, for Journal's own page and Your Year: how often
you wrote, how much and when, by part, and what your entries are tagged.
Your Year also gets a few entries' beginnings, to remember them by. A locked
part is encrypted, so nothing of it is counted or shown."""
import datetime as dt
import re
from collections import Counter, defaultdict

from features.journal import FRONT, first_line, sections
from features.notes import note_facts_of

START = 420  # letters of an entry to remember it by
FEW, SEEN = 8, 3  # a property says something with this many answers at most, each a few times


def beginning(text, most=START):
    """How an entry starts, as plain words."""
    said = ""
    for line in FRONT.sub("", text, count=1).splitlines():
        line = first_line(line)
        said += f"{line}\n" if line else ""
        if len(said) > most:
            return said[:most].rsplit(" ", 1)[0].rstrip() + "…"
    return said.strip()


def remembered(first, last):
    """Entries to look at again: the first you wrote then, the longest of
    each part, one with the tag you used most, and each month's longest."""
    found = [(p, e, len(FRONT.sub("", e["text"], count=1).split()), {t.lower() for t in (*properties(e["text"])[1], *note_facts_of(e["text"])["tags"])})
             for p in sections()[3] if not p.get("lock") for e in p["entries"] if e["date"] and len(e["date"]) == 10 and first <= e["date"] <= last and not e["locked"]]
    found = [x for x in found if x[2]]
    # A tag nearly every entry of a part has only says which part it is.
    of_part, all_tags = Counter(p["id"] for p, *_ in found), Counter()
    here = Counter((p["id"], t) for p, _, _, tags in found for t in tags)
    for (part, t), n in here.items():
        all_tags[t] += n if n < 0.8 * of_part[part] else 0
    shape = lambda x, why: {"why": why, "path": x[1]["path"], "date": x[1]["date"], "part": x[0]["name"], "words": x[2], "text": beginning(x[1]["text"])}
    picked, eras = [], {}
    for part in of_part:
        picked.append(("longest", max((x for x in found if x[0]["id"] == part), key=lambda x: x[2])))
    picked.sort(key=lambda x: -x[1][2])
    picked = picked[:4]
    if found:
        picked.insert(0, ("first", min(found, key=lambda x: x[1]["date"])))
    tag = next((t for t, n in all_tags.most_common(1) if n > 1), "")
    if tag:
        picked.append((f"#{tag}", max((x for x in found if tag in x[3]), key=lambda x: x[1]["date"])))
    for x in found:
        month = int(x[1]["date"][5:7])
        if month not in eras or x[2] > eras[month][2]:
            eras[month] = x
    seen, out = set(), []
    for why, x in picked:
        if x[1]["path"] not in seen:
            seen.add(x[1]["path"])
            out.append(shape(x, why))
    return out, {m: shape(x, "longest") for m, x in eras.items()}


def properties(text):
    """The plain ones of an entry (mood: good), and its tags."""
    m = FRONT.match(text)
    plain, tags, inside = {}, [], False
    for line in m[1].splitlines() if m else ():
        item = re.match(r"\s*-\s+(.+)", line)
        if inside and item:
            tags.append(item[1])
            continue
        found = re.match(r"([\w][\w -]*):[ \t]*(.*?)[ \t]*$", line)
        inside = bool(found) and found[1].lower() in ("tags", "tag")
        if inside:
            tags += re.split(r"[\s,]+", found[2].strip("[]"))
        elif found and found[2] and len(found[2]) <= 40:
            plain[found[1]] = found[2].strip("\"'")
    return plain, [t.strip("\"'# ") for t in tags if t.strip("\"'# ")]


def streak(days):
    """The most days in a row among these."""
    best = run = 0
    before = None
    for d in sorted(dt.date.fromisoformat(d) for d in set(days)):
        run = run + 1 if before and (d - before).days == 1 else 1
        best, before = max(best, run), d
    return best


def since(days, today):
    """How many days in a row until today (or yesterday: today isn't over)."""
    day = today if today.isoformat() in days else today - dt.timedelta(days=1)
    n = 0
    while day.isoformat() in days:
        n, day = n + 1, day - dt.timedelta(days=1)
    return n


def numbers(first="", last="9999", today=None):
    """Between two days, or of all of it. None with no entries."""
    days, tags, parts, locked = defaultdict(int), Counter(), [], []
    said, longest = defaultdict(Counter), None
    entries = words = 0
    for part in sections()[3]:
        if part.get("lock"):
            locked.append(part["name"])
            continue
        n = w = 0
        for e in part["entries"]:
            if e["locked"] or (first and not e["date"]) or (e["date"] and not first <= e["date"] <= last):
                continue
            count = len(FRONT.sub("", e["text"], count=1).split())
            n, w = n + 1, w + count
            if e["date"] and len(e["date"]) == 10:
                days[e["date"]] += count
            if count and (not longest or count > longest["words"]):
                longest = {"words": count, "name": e["name"], "part": part["name"], "path": e["path"]}
            plain, own = properties(e["text"])
            tags.update({t.lower() for t in (*own, *note_facts_of(e["text"])["tags"])})
            for k, v in plain.items():
                said[k][v] += 1
        if n:
            parts.append({"name": part["name"], "entries": n, "words": w})
        entries, words = entries + n, words + w
    if not entries:
        return {"entries": 0, "locked": locked}
    week, months, month_words = [0] * 7, [0] * 12, [0] * 12
    for d, n in days.items():
        date = dt.date.fromisoformat(d)
        week[date.weekday()] += 1
        months[date.month - 1] += 1
        month_words[date.month - 1] += n
    tells = [[k, [list(x) for x in v.most_common(3)]] for k, v in sorted(said.items()) if 2 <= len(v) <= FEW and max(v.values()) >= SEEN]
    return {"entries": entries, "words": words, "days": len(days), "streak": streak(days), "now": since(days, today) if today else 0, "months": months, "monthWords": month_words, "week": week,
            "parts": sorted(parts, key=lambda p: -p["entries"]), "tags": [list(t) for t in tags.most_common(8)], "longest": longest, "says": tells[:4], "locked": locked, "written": dict(days)}
