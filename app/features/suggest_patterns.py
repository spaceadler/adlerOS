"""Two things side by side: how you were on days with something, and on days
without. Only ever "together": nothing here knows what comes from what.

With thirty things and five numbers some pair always looks like something. So
a pair has to get past all of this:
- fourteen days on each side, and a difference worth a word (a third of how much
  the number usually moves);
- each day is measured against the four weeks around it, so a good summer isn't
  put down to whatever else there was that summer;
- it goes the same way in the first half of the time and in the second;
- the weeks are shuffled 199 times, which keeps weekdays and good weeks as they
  are and takes away any real connection. Each time the strongest of ALL pairs
  is noted. A pair is only shown when at most 3 of those 199 were as strong: so
  it's about one chance in fifty that there's anything at all in pure noise,
  however many pairs there were. Moods and habits that each go on for weeks can
  still fall together by themselves more often than that, about one in seventeen
  when it was tried."""
import datetime as dt
import random
import statistics
import time
from collections import defaultdict, namedtuple
from operator import itemgetter

from features import chats_sync, metrics, people, texting
from features.mood import entries, trackers
from features.suggest_facts import TOUCH, Shot
from features.suggest_kinds import MOST, Away, NotThere, Suggestion, kind
from features.year_music import listens
from register import AWAY
from register.shared import line

SIDE, WEEKS, YEAR = 14, 10, 364        # days on each side, weeks it takes at least, days looked at
SHUFFLES, AS_STRONG, SEED = 199, 3, 27
AROUND, WORTH = 14, 0.33               # days before and after one, and of a standard deviation
TRIED = 12                             # people and places, the ones with the most days
NUMBERS = ("hours_slept", "sleep")     # besides the ones on a scale
Found = namedtuple("Found", "one other strong here there with_it without")


def evened(values):
    """{day number: value}, each against the four weeks around it."""
    return {i: v - statistics.fmean(values[j] for j in range(i - AROUND, i + AROUND + 1) if j in values) for i, v in values.items()}


def columns(values, days):
    """(is there one, it, its square) for each of the days: sums of these are quick,
    and the Pi has thousands of them to do."""
    return [float(i in values) for i in range(days)], [values.get(i, 0.0) for i in range(days)], [values.get(i, 0.0) ** 2 for i in range(days)]


def strength(table, with_it, known):
    """Welch's t between the days with it and the others. Both are itemgetters of
    days, known is None for all of them."""
    n, s, q = (sum(with_it(c)) for c in table)
    m, r, p = (sum(c if known is None else known(c)) for c in table)
    m, r, p = m - n, r - s, p - q
    if n < SIDE / 2 or m < SIDE / 2:
        return 0.0
    spread = max(0.0, q / n - (s / n) ** 2) / (n - 1) + max(0.0, p / m - (r / m) ** 2) / (m - 1)
    return (s / n - r / m) / spread ** 0.5 if spread > 1e-12 else 0.0


def sides(values, with_it, known):
    here = {i: v for i, v in values.items() if known is None or i in known}
    return {i: v for i, v in here.items() if i in with_it}, {i: v for i, v in here.items() if i not in with_it}


def steady(a, z):
    """The same way in both halves of the time."""
    days = sorted([*a, *z])
    middle, signs = days[len(days) // 2], []
    for half in (lambda i: i < middle, lambda i: i >= middle):
        x, y = [v for i, v in a.items() if half(i)], [v for i, v in z.items() if half(i)]
        if len(x) < 4 or len(y) < 4:
            return False
        signs.append(statistics.fmean(x) > statistics.fmean(y))
    return signs[0] == signs[1]


def beside(numbers, others, pause=0.0):
    """numbers: {name: {day number: value}}, others: {name: (the days with it, the days
    it's known for or None for all)}. The pairs that get past it all, the strongest first."""
    numbers = {one: v for one, v in numbers.items() if v}
    weeks = -(-(max((max(v) for v in numbers.values()), default=0) + 1) // 7)
    flat = {one: columns(evened(v), weeks * 7 + 1) for one, v in numbers.items()}
    inside = lambda days: None if days is None else itemgetter(*[i for i in days if 0 <= i < weeks * 7], weeks * 7, weeks * 7)  # the last one is always empty: it takes two to get a list
    asked = {other: (inside(with_it & (known or with_it)), inside(known)) for other, (with_it, known) in others.items()}
    order, pairs = list(numbers), []
    for one in numbers:
        for other, (with_it, known) in others.items():
            a, z = sides(numbers[one], with_it, known)
            # A pair of two numbers once, and never one with itself.
            if min(len(a), len(z)) < SIDE or other in order and order.index(other) <= order.index(one):
                continue
            pairs.append((one, other, a, z, strength(flat[one], *asked[other])))
    if not pairs:
        return []
    chance, top, mixed = random.Random(SEED), [], list(range(weeks))
    for _ in range(SHUFFLES):
        chance.shuffle(mixed)
        moved = {one: [[v for w in mixed for v in c[w * 7:w * 7 + 7]] + [0.0] for c in table] for one, table in flat.items()}
        top.append(max(abs(strength(moved[one], *asked[other])) for one, other, *_ in pairs))
        time.sleep(pause)  # a page that asks meanwhile goes first
    out = []
    for one, other, a, z, t in pairs:
        x, y = statistics.fmean(a.values()), statistics.fmean(z.values())
        moves = statistics.pstdev([*a.values(), *z.values()])
        if sum(s >= abs(t) for s in top) <= AS_STRONG and (x > y) == (t > 0) and moves > 0 and abs(x - y) >= WORTH * moves and steady(a, z):
            out.append((Found(one, other, abs(t), x, y, len(a), len(z)), set(a), set(z)))
    shown = []
    for p, a, z in sorted(out, key=lambda x: (-x[0].strong, x[0].one, x[0].other)):
        # At home or away is one pattern, not two.
        if not any(p.one == q.one and max(len(a & b) + len(z & y), len(a & y) + len(z & b)) >= 0.9 * max(len(a) + len(z), len(b) + len(y)) for q, b, y in shown):
            shown.append((p, a, z))
    return [p for p, *_ in shown]


# --------------------------------------------------- what there is to compare

def gathered(f):
    """(numbers, others, {name: how it's said}). Day 0 is a year ago."""
    start = f.today - dt.timedelta(days=YEAR)
    nth = lambda day: (dt.date.fromisoformat(day[:10]) - start).days
    try:
        kept, wrote = {t["tag"]: t for t in trackers()}, entries(start.isoformat(), (f.today - dt.timedelta(days=1)).isoformat(), f.viewer)
    except LookupError as e:
        raise NotThere("mood: not set up") from e
    except AWAY as e:
        raise Away("mood: didn't answer") from e
    daily = defaultdict(lambda: defaultdict(list))
    for e in wrote:
        for tag, n in e["values"]:
            if tag in kept and isinstance(n, (int, float)):
                daily[tag][nth(e["day"])].append(n)
    value = {tag: {i: statistics.fmean(v) if kept[tag]["math"] == "mean" else sum(v) for i, v in on.items()} for tag, on in daily.items()}
    numbers = {tag: value[tag] for tag in sorted(value, key=lambda t: (t != "mood", t)) if (kept[tag]["type"] == "range" or tag in NUMBERS) and len(value[tag]) >= 2 * SIDE}
    if not numbers:
        return {}, {}, {}
    asked, others, says = set().union(*numbers.values()), {}, {}
    for tag, on in value.items():
        label = line(kept[tag]["label"], 60)
        says[tag] = label
        if tag not in numbers and len(asked - set(on)) >= SIDE:
            others[tag] = (set(on), None)
        else:
            usual = statistics.median(on.values())
            others[tag] = ({i for i, v in on.items() if v > usual}, set(on))
            says[tag, "much"] = f"{label} above {said(usual)}"
    others.update(music(f, start, nth, says))
    others.update(touched(f, nth, says))
    others.update(texted(f, start, nth, says))
    others.update(visited(f, nth, says))
    return numbers, others, says


def said(n):
    return f"{n:.1f}".removesuffix(".0")


def music(f, start, nth, says):
    try:
        played = listens(start.isoformat(), (f.today - dt.timedelta(days=1)).isoformat(), f.viewer)[0]
    except LookupError:
        return {}
    except AWAY as e:
        raise Away("music: didn't answer") from e
    on = defaultdict(float)
    for p in played:
        on[nth(dt.datetime.fromtimestamp(p["at"], f.viewer).date().isoformat())] += p["seconds"] / 60
    if not on:
        return {}
    known = set(range(max(0, min(on)), YEAR))
    usual = statistics.median(on.get(i, 0) for i in known)
    says["music:much"] = f"more than {round(usual)} minutes of music" if usual >= 1 else "music"
    return {"music:much": ({i for i in known if on.get(i, 0) > max(usual, 0.5)}, known)}


def touched(f, nth, says):
    """Who you were in touch with or saw, over the days every one of those apps is known for."""
    on, since = defaultdict(set), 0
    for name in TOUCH:
        try:
            first, rows = f.past(name)
        except NotThere:
            continue
        since = max(since, nth(first.isoformat()))
        for p, day in (r for r in rows if not isinstance(r, Shot)):
            on[p].add(nth(day))
    known, out = set(range(since, YEAR)), {}
    for p in sorted(on, key=lambda p: (-len(on[p] & known), p)):
        who = f.person(p) if len(out) < TRIED and len(on[p] & known) >= SIDE else None
        if who:
            out[f"person:{p}"], says[f"person:{p}"] = (on[p] & known, known), f"{who.title} (in touch, or together)"
    return out


def texted(f, start, nth, says):
    """The days with more messages than usual, with all of your contacts and with
    one: how much, where touched() only has whether. Who isn't there any more or
    is never to be suggested is in neither."""
    if not metrics.on("mood-texting"):
        return {}
    try:
        by = texting.daily(start.isoformat(), (f.today - dt.timedelta(days=1)).isoformat())
        if by and chats_sync.reading():
            raise Away("Your older messages are still being counted.")
    except LookupError:
        return {}
    except AWAY as e:
        raise e if isinstance(e, Away) else Away("chats: didn't answer") from e
    out_of_it = f.never | f.gone()
    by = {p: {nth(day): sum(both) for day, both in on.items()} for p, on in by.items() if p not in out_of_it}
    if not any(by.values()):
        return {}
    every, known, out = defaultdict(int), set(range(max(0, min(i for on in by.values() for i in on)), YEAR)), {}
    for on in by.values():
        for i, n in on.items():
            every[i] += n
    for key, name, on in (("all", "your contacts", every), *((p, None, by[p]) for p in sorted(by, key=lambda p: (-sum(by[p].values()), p)))):
        usual = texting.usual(on)
        much = {i for i, n in on.items() if n > usual} & known
        if len(out) > TRIED or len(much) < SIDE:
            continue
        who = name or getattr(f.person(key), "title", "")
        if who:
            out[f"texts:{key}"], says[f"texts:{key}"] = (much, known), f"more than {round(usual)} messages with {who}"
    return out


def visited(f, nth, says):
    try:
        _, rows = f.past("places")
    except NotThere:
        return {}
    on, name = defaultdict(set), {}
    for s in rows:
        on[s.place].add(nth(s.day))
        name[s.place] = s.says
    known, out = {i for days in on.values() for i in days if 0 <= i < YEAR}, {}
    for p in sorted(on, key=lambda p: (-len(on[p] & known), p))[:TRIED]:
        out[f"place:{p}"], says[f"place:{p}"] = (on[p] & known, known), f"a visit to {line(name[p], 60)}"
    return out


def whose(other):
    """The contact it's about, for "Never suggest them"."""
    kind, _, who = other.partition(":")
    return who if kind in ("person", "texts") and who != "all" else ""


def title(key):
    """What a pattern you said no to was about, by the names there are now."""
    one, _, other = key.partition("|")
    try:
        labels = {t["tag"]: t["label"] for t in trackers()}
        what, _, which = other.partition(":")
        name = {"person": lambda: people.contacts().get(which), "music": lambda: "music", "texts": lambda: "messages with " + (people.contacts().get(which) or "") if which != "all" else "messages with your contacts", "place": lambda: "a place"}.get(what, lambda: labels.get(other))()
    except AWAY:
        return ""
    return line(f"{labels.get(one, one)} and {name}", 200) if name else ""


@kind("pattern", name="Side by side", about="How you were on days with something and on days without, when the difference is more than chance. Together, not why",
      reads=("mood", "music", "places", "chats", "phone", "mail", "calendar", "gallery", "contacts"), past=(*TOUCH, "places"), app="mood", every=24, limit=120, useful=1, page_only=True, called=title)
def pattern(f):
    metrics.need("mood")
    for name in (*TOUCH, "places"):
        try:
            f.past(name)  # one that didn't answer says so here
        except NotThere:
            continue
    if not f.whole((*TOUCH, "places")):
        raise Away("The past year is still being read.")
    numbers, others, says = gathered(f)
    if not numbers or max(max(v) for v in numbers.values()) - min(min(v) for v in numbers.values()) < WEEKS * 7:
        return []
    out = []
    for p in beside(numbers, others, 0.01)[:MOST]:
        one, other = says[p.one], says.get((p.other, "much"), says[p.other])
        out.append(Suggestion(f"{p.one}|{p.other}", f"{one} and {says[p.other].partition(' (')[0]}",
                              f"On days with {other} ({p.with_it} days), {one} was {p.here:.1f} on average. On days without ({p.without} days), it was {p.there:.1f}. They go together, and that says nothing about why.",
                              "Open Mood", "mood", person=whose(p.other), strong=min(1, p.strong / 10)))
    return out
