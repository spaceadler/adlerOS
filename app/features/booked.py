"""The reservations a mail says for programs to read: schema.org's flights,
trains, buses and hotels, as JSON in the message or as marks in its HTML. Only
what's written there, and only as plain text."""
import datetime as dt
import json
from html.parser import HTMLParser

from features.chats_clean import plain

MOST, ROOM, DEEP = 12, 400_000, 12  # reservations, letters of HTML, levels
KINDS = {"flightreservation": "flight", "trainreservation": "train", "busreservation": "bus", "lodgingreservation": "hotel"}
EMPTY = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}


class Marks(HTMLParser):
    """scripts: the JSON-LD in it. things: its microdata, as the same kind of dicts."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.scripts, self.things, self.inside = [], [], False
        self.open = []  # [(tag, its thing or None, (owner, property) whose words are being read or None)]

    def owner(self):
        return next((thing for _, thing, _ in reversed(self.open) if thing is not None), None)

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "script":
            self.inside = a.get("type", "").strip().lower() == "application/ld+json"
            if self.inside:
                self.scripts.append("")
            return
        owner, prop, thing, reading = self.owner(), a.get("itemprop", "").split(" ")[0][:60], None, None
        if "itemscope" in a and len(self.open) < 200:
            thing = {"@type": a.get("itemtype", "").rsplit("/", 1)[-1][:60]}
            if owner is not None and prop:
                owner.setdefault(prop, thing)
            else:
                self.things.append(thing)
        elif owner is not None and prop:
            given = next((a[k] for k in ("content", "datetime", "href", "src") if k in a), None)
            if given is not None:
                owner.setdefault(prop, given[:500])
            elif tag not in EMPTY:
                owner.setdefault(prop, "")
                reading = owner, prop
        if tag not in EMPTY and len(self.open) < 500:
            self.open.append((tag, thing, reading))

    def handle_endtag(self, tag):
        if tag == "script":
            self.inside = False
            return
        at = next((i for i in range(len(self.open) - 1, -1, -1) if self.open[i][0] == tag), None)
        if at is not None:
            del self.open[at:]

    def handle_data(self, data):
        if self.inside:
            self.scripts[-1] += data
            return
        for _, _, reading in self.open:
            if reading and isinstance(reading[0].get(reading[1]), str) and len(reading[0][reading[1]]) < 500:
                reading[0][reading[1]] += data


def kind_of(thing):
    given = thing.get("@type")
    for one in given if isinstance(given, list) else [given]:
        if isinstance(one, str) and one.rsplit("/", 1)[-1].lower() in KINDS:
            return KINDS[one.rsplit("/", 1)[-1].lower()]
    return ""


def walk(value, deep=0):
    """Every reservation in it, however it's wrapped."""
    if deep > DEEP:
        return
    if isinstance(value, list):
        for one in value[:100]:
            yield from walk(one, deep + 1)
    elif isinstance(value, dict):
        if kind_of(value):
            yield value
        else:
            for one in list(value.values())[:100]:
                if isinstance(one, (dict, list)):
                    yield from walk(one, deep + 1)


def as_dict(value):
    value = value[0] if isinstance(value, list) and value else value
    return value if isinstance(value, dict) else {}


def words(value, most=120):
    value = value[0] if isinstance(value, list) and value else value
    if isinstance(value, dict):
        value = value.get("name") or value.get("@value")
    return plain(str(value), most) if isinstance(value, (str, int, float)) and not isinstance(value, bool) else ""


def day(value):
    """The day of a time, as it's written there: where it happens. A time
    without a real date is none."""
    text = words(value, 40)
    try:
        return dt.date.fromisoformat(text[:10]).isoformat()
    except ValueError:
        return ""


def address(value):
    """A PostalAddress on one line."""
    if isinstance(value, str):
        return plain(value, 200)
    a = as_dict(value)
    town = " ".join(x for x in (words(a.get("postalCode"), 20), words(a.get("addressLocality"))) if x)
    return plain(", ".join(x for x in (words(a.get("streetAddress")), town, words(a.get("addressCountry"), 60)) if x), 200)


def told(thing):
    """One reservation for the page, or None when it names no day."""
    kind, about = kind_of(thing), as_dict(thing.get("reservationFor"))
    number, where = words(thing.get("reservationNumber") or thing.get("reservationId"), 40), ""
    status = words(thing.get("reservationStatus"), 80).lower()
    if kind == "hotel":
        first, last = (day(next((thing[k] for k in keys if thing.get(k)), "")) for keys in (("checkinTime", "checkinDate", "checkInTime"), ("checkoutTime", "checkoutDate", "checkOutTime")))
        title, where = words(about) or "A place to stay", address(about.get("address"))
    else:
        first, last = day(about.get("departureTime") or about.get("departureDay")), day(about.get("arrivalTime"))
        ends = {"flight": ("departureAirport", "arrivalAirport"), "train": ("departureStation", "arrivalStation"), "bus": ("departureBusStop", "arrivalBusStop")}[kind]
        a, b = (words(about.get(k)) or words(as_dict(about.get(k)).get("iataCode"), 8) for k in ends)
        line = as_dict(about.get("airline") or about.get("provider"))
        called = {"flight": f"{words(line.get('iataCode'), 4)}{words(about.get('flightNumber'), 12).removeprefix(words(line.get('iataCode'), 4) or ' ')}",
                  "train": words(about.get("trainNumber"), 30) or words(about.get("trainName"), 60), "bus": words(about.get("busNumber"), 30)}[kind]
        title = " ".join(x for x in ({"flight": "Flight", "train": "Train", "bus": "Bus"}[kind], called) if x) + (f", {a} to {b}" if a and b else "")
    if not first:
        return None
    return {"kind": kind, "title": title, "number": number, "from": first, "to": max(first, last or first), "address": where, "cancelled": "cancel" in status}


def reservations(message):
    """[{kind, title, number, from, to, address}] of a mail (mail_message.Message), the cancelled ones left out."""
    found, seen = [], set()
    for part in message.leaves:
        if part.get_content_type() != "text/html" or message.is_file(part):
            continue
        marks = Marks()
        try:
            marks.feed(message.words(part)[:ROOM])
            marks.close()
        except (ValueError, AssertionError):
            continue
        given = []
        for script in marks.scripts[:20]:
            try:
                given.append(json.loads(script.strip().removeprefix("<!--").removesuffix("-->")))
            except (ValueError, RecursionError):
                continue
        for thing in walk([given, marks.things]):
            one = told(thing)
            key = one and (one["kind"], one["title"], one["number"], one["from"])
            if one and not one.pop("cancelled") and key not in seen:
                seen.add(key)
                found.append(one)
            if len(found) >= MOST:
                return found
    return found
