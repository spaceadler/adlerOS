"""The rest of what Monica knows about a person, read and changed: the people
around them, what you did together, calls and conversations, reminders, tasks,
gifts, debts, events in their life, how you met, pets, addresses, tags, photos
and papers. A thing has the same names coming (below) and going (BUILD)."""
import base64
import binascii
import datetime as dt
import re
import urllib.error
import uuid
from concurrent.futures import ThreadPoolExecutor

import ical
from features.carddav import CARD_ID, card_by_id, carddav_state, contacts_links, monica_for
from features.monica import CONTACT_ID, monica_conn, monica_contact, monica_error, monica_json, monica_kept

# What a relationship is called: in general, for a man, for a woman.
RELATIONS = {
    "partner": ("Partner",), "spouse": ("Spouse", "Husband", "Wife"), "date": ("Date",), "lover": ("Lover",), "inlovewith": ("In love with",),
    "lovedby": ("Loved by",), "ex": ("Ex-partner", "Ex-boyfriend", "Ex-girlfriend"), "ex_husband": ("Ex-spouse", "Ex-husband", "Ex-wife"),
    "parent": ("Parent", "Father", "Mother"), "child": ("Child", "Son", "Daughter"), "sibling": ("Sibling", "Brother", "Sister"),
    "grandparent": ("Grandparent", "Grandfather", "Grandmother"), "grandchild": ("Grandchild", "Grandson", "Granddaughter"),
    "uncle": ("Uncle or aunt", "Uncle", "Aunt"), "nephew": ("Nephew or niece", "Nephew", "Niece"), "cousin": ("Cousin",),
    "godfather": ("Godparent", "Godfather", "Godmother"), "godson": ("Godchild", "Godson", "Goddaughter"),
    "stepparent": ("Step-parent", "Stepfather", "Stepmother"), "stepchild": ("Stepchild", "Stepson", "Stepdaughter"),
    "friend": ("Friend",), "bestfriend": ("Best friend",), "colleague": ("Colleague",), "boss": ("Boss",), "subordinate": ("Works for them",),
    "mentor": ("Mentor",), "protege": ("Protégé",),
}
# Two lists Monica's API doesn't give, in the order Monica makes them in: pets
# are the same everywhere, the events are each account's own (see event_type).
PETS = ("reptile", "bird", "cat", "dog", "fish", "hamster", "horse", "rabbit", "rat", "small_animal", "other")
EVENTS = ("new_job", "retirement", "new_school", "study_abroad", "volunteer_work", "published_book_or_paper", "military_service", "new_relationship",
          "engagement", "marriage", "anniversary", "expecting_a_baby", "new_child", "new_family_member", "new_pet", "end_of_relationship",
          "loss_of_a_loved_one", "moved", "bought_a_home", "home_improvement", "holidays", "new_vehicle", "new_roommate", "overcame_an_illness",
          "quit_a_habit", "new_eating_habits", "weight_loss", "wear_glass_or_contact", "broken_bone", "removed_braces", "surgery", "dentist", "new_sport",
          "new_hobby", "new_instrument", "new_language", "tattoo_or_piercing", "new_license", "travel", "achievement_or_award", "changed_beliefs",
          "first_word", "first_kiss")
EVERY = ("one_time", "week", "month", "year")
FILES = 20 * 1024 * 1024
MANY = 100


def words(key):
    return (key or "").replace("_", " ").capitalize()


def relation(name, gender=None):
    said = RELATIONS.get(name) or (words(name),)
    return said[{"M": 1, "F": 2}.get(gender, 0) if len(said) == 3 else 0]


def on(value):
    return (value or "")[:10]


# ------------------------------------------------------------- who's who

def app_ids():
    """A function: a person of Monica's (as it gives them) → their id in
    Contacts, or None for one who's only in Monica while there's an address
    book, or who's only a name there."""
    try:
        cards = carddav_state()[1]
    except LookupError:  # no address book: Monica's people are the contacts
        return lambda c: None if c.get("is_partial") else c.get("id")
    except (OSError, ValueError):
        cards = []
    by_uid = {c["uid"] or c["id"]: c["id"] for c in cards}
    linked = {str(mid): by_uid[uid] for uid, mid in contacts_links().items() if uid in by_uid}
    names = {}
    for c in cards:
        names.setdefault(c["name"].casefold(), []).append(c["id"])

    def find(c):
        if c.get("is_partial"):
            return None
        same = names.get((c.get("complete_name") or "").casefold(), [])
        return linked.get(str(c.get("id"))) or (same[0] if len(same) == 1 else None)
    return find


def who(c, find):
    out = {"id": c.get("id"), "name": c.get("complete_name") or c.get("first_name") or "?", "in": find(c)}
    if not out["in"] and not c.get("is_partial") and c.get("hash_id"):
        out["url"] = f"{monica_conn()[0]}/people/{c['hash_id']}"
    return out


def person_of(ref, make=False):
    """Monica's id for someone the page names: by Monica's id, or by their
    card's (with make, someone who isn't in Monica yet is put there)."""
    ref = str(ref or "")
    if CONTACT_ID.fullmatch(ref):
        return int(ref)
    card = card_by_id(ref) if CARD_ID.fullmatch(ref) else None
    if not card:
        raise ValueError("Pick them from the list as you type their name.")
    mid = monica_for(card, make=make)
    if not mid:
        raise LookupError("not in Monica")
    return int(mid)


# --------------------------------------------------------------- reading

def next_day(first, every, number, today):
    """When a reminder comes next; None for one that's over."""
    day = dt.date.fromisoformat(first)
    if day >= today or every == "one_time":
        return day if day >= today else None
    number = max(1, number or 1)
    if every == "week":
        return today + dt.timedelta(-(today - day).days % (7 * number))
    step = number * (12 if every == "year" else 1)
    n = max(0, ((today.year - day.year) * 12 + today.month - day.month) // step - 1)
    while True:
        months = day.month - 1 + n * step
        year, month = day.year + months // 12, months % 12 + 1
        last = (dt.date(year + month // 12, month % 12 + 1, 1) - dt.timedelta(1)).day
        at = dt.date(year, month, min(day.day, last))
        if at >= today:
            return at
        n += 1


def read_reminder(r, find, today):
    after = next_day(on(r["initial_date"]), r.get("frequency_type"), r.get("frequency_number"), today)
    return {"title": r.get("title") or "", "date": on(r["initial_date"]), "every": r.get("frequency_type") or "one_time", "number": r.get("frequency_number") or 1,
            "text": r.get("description") or "", "next": after.isoformat() if after else "", "own": bool(r.get("delible"))}


def read_conversation(c, find, today):
    way = c.get("contact_field_type") or {}
    return {"date": on(c.get("happened_at")), "way": way.get("id"), "wayName": way.get("name") or "",
            "messages": [{"id": m.get("id"), "me": bool(m.get("written_by_me")), "text": m.get("content") or ""} for m in c.get("messages") or []]}


def read_event(e, find, today):
    kind = e.get("life_event_type") or {}
    key = kind.get("default_life_event_type_key") or ""
    return {"date": on(e.get("happened_at")), "event": key or str(kind.get("id")), "label": kind.get("name") or words(key), "name": e.get("name") or "", "text": e.get("note") or ""}


def amount(x):
    return {"amount": str(x.get("amount") or ""), "money": x.get("amount_with_currency") or ""}


# kind: (its part of the page, how Monica's becomes ours, Monica's count of them if it keeps one)
READ = {
    "calls": (lambda c, find, today: {"date": on(c.get("called_at")), "them": bool(c.get("contact_called")), "text": c.get("content") or ""}, "calls"),
    "activities": (lambda a, find, today: {"date": on(a.get("happened_at")), "title": a.get("summary") or "", "text": a.get("description") or "",
                                           "type": (a.get("activity_type") or {}).get("id"), "typeName": words((a.get("activity_type") or {}).get("name")),
                                           "people": [who(c, find) for c in (a.get("attendees") or {}).get("contacts") or []]}, "activities"),
    "conversations": (read_conversation, None),
    "reminders": (read_reminder, "reminders"),
    "tasks": (lambda t, find, today: {"title": t.get("title") or "", "text": t.get("description") or "", "done": bool(t.get("completed"))}, "tasks"),
    "gifts": (lambda g, find, today: {"title": g.get("name") or "", "status": g.get("status") or "idea", "date": on(g.get("date")), "text": g.get("comment") or "",
                                      "url": g.get("url") or "", **amount(g)}, "gifts"),
    "debts": (lambda d, find, today: {"mine": d.get("in_debt") == "yes", "done": d.get("status") != "inprogress", "text": d.get("reason") or "", **amount(d)}, "debts"),
    "pets": (lambda p, find, today: {"pet": (p.get("pet_category") or {}).get("name") or "other", "label": words((p.get("pet_category") or {}).get("name")),
                                     "name": p.get("name") or ""}, None),
    "photos": (lambda p, find, today: {"name": p.get("original_filename") or ""}, None),
    "documents": (lambda d, find, today: {"name": d.get("original_filename") or "?", "size": d.get("filesize") or 0,
                                          "url": f"{monica_conn()[0]}/store/{d.get('new_filename')}"}, None),
}


def light(got):
    """Monica puts every photo whole in their list: not kept in memory."""
    for p in got.get("data") or []:
        p.pop("dataUrl", None)
    return got


def about(c, find):
    """What a person's own answer has beyond contact_detail's."""
    info, dates = c.get("information") or {}, (c.get("information") or {}).get("dates") or {}
    met, died = info.get("how_you_met") or {}, dates.get("deceased_date") or {}
    met_on, through = met.get("first_met_date") or {}, met.get("first_met_through_contact")
    family = []
    for group in ("love", "family", "friend", "work"):
        for r in ((info.get("relationships") or {}).get(group) or {}).get("contacts") or []:
            name = (r.get("relationship") or {}).get("name")
            family.append({"id": (r.get("relationship") or {}).get("id"), "type": name, "group": group,
                           "label": relation(name, (r.get("contact") or {}).get("gender_type")), "person": who(r.get("contact") or {}, find)})
    said = {"date": "" if met_on.get("is_age_based") else on(met_on.get("date")), "text": met.get("general_information") or "", "through": who(through, find) if through else None}
    return {
        "relationships": family, "met": said if any(said.values()) else None, "food": info.get("food_preferences") or "",
        "job": (info.get("career") or {}).get("job") or "", "company": (info.get("career") or {}).get("company") or "",
        "tags": [{"id": t.get("id"), "name": t.get("name")} for t in c.get("tags") or [] if t.get("name")],
        "fields": [{"id": f.get("id"), "value": f.get("content") or "", "way": (f.get("contact_field_type") or {}).get("id"),
                    "label": (f.get("contact_field_type") or {}).get("name") or "", "kind": (f.get("contact_field_type") or {}).get("type") or ""}
                   for f in c.get("contactFields") or []],
        "addresses": [{"id": a.get("id"), "name": a.get("name") or "", **{k: a.get(k) or "" for k in ("street", "city", "province")}, "postal": a.get("postal_code") or "",
                       "country": (a.get("country") or {}).get("iso") or "", "countryName": (a.get("country") or {}).get("name") or ""} for a in c.get("addresses") or []],
        "starred": bool(c.get("is_starred")), "dead": bool(c.get("is_dead")), "died": on(died.get("date")), "diedYearUnknown": bool(died.get("is_year_unknown")),
        "touch": {"every": c["stay_in_touch_frequency"], "next": on(c.get("stay_in_touch_trigger_date"))} if c.get("stay_in_touch_frequency") else None,
    }


def day_in(zone):
    return dt.datetime.now(ical.named_zone(zone) or dt.timezone.utc).date()


def person_more(ref, zone=""):
    """Everything about someone, each kind asked for only if there's any. One
    that didn't answer is named in missing, and the rest is still shown."""
    mid = person_of(ref)
    c, today, find = monica_contact(mid), day_in(zone), app_ids()
    counts = c.get("statistics") or {}
    out = {"id": mid, "missing": [], "url": f"{monica_conn()[0]}/people/{c.get('hash_id') or mid}", **about(c, find)}

    def ask(kind):
        read, counted = READ[kind]
        if counted and not counts.get(f"number_of_{counted}", 1):
            return []
        got = monica_kept(f"contacts/{mid}/{kind}", {"limit": MANY}, **({"only": light} if kind == "photos" else {}))
        return [{"id": x["id"], **read(x, find, today)} for x in got.get("data") or []]

    def life():  # they're only listed all together
        found = []
        for page in range(1, 11):
            got = monica_kept("lifeevents", {"limit": MANY, "page": page})
            found += got.get("data") or []
            if page >= ((got.get("meta") or {}).get("last_page") or 1):
                break
        return [{"id": e["id"], **read_event(e, find, today)} for e in found if (e.get("contact") or {}).get("id") == mid]

    def tried(kind):
        try:
            return kind, life() if kind == "events" else ask(kind)
        except (urllib.error.HTTPError, OSError, ValueError) as e:
            out["missing"].append(kind)
            out["why"] = monica_error(e)
            return kind, []
    with ThreadPoolExecutor(4) as pool:
        out.update(pool.map(tried, [*READ, "events"]))
    for kind in ("calls", "activities", "conversations", "events"):
        out[kind].sort(key=lambda x: (x["date"], x["id"]), reverse=True)
    birthday = on(((c.get("information") or {}).get("dates") or {}).get("birthdate", {}).get("date"))
    # Monica's own yearly one for the birthday, which the page shows anyway.
    out["reminders"] = sorted((r for r in out["reminders"] if r["own"] or not birthday or r["date"][5:] != birthday[5:]), key=lambda r: r["next"] or "9")
    return out


def choices():
    """What the forms offer: the kinds of relationship, activity and field there are."""
    def every(path):
        return monica_kept(path, {"limit": MANY}, 3600).get("data") or []
    groups = {g.get("id"): g.get("name") for g in every("relationshiptypegroups")}
    countries = every("countries")
    return {
        "relations": [{"id": t["id"], "label": relation(t.get("name")), "type": t.get("name"), "group": groups.get(t.get("relationship_type_group_id")) or ""} for t in every("relationshiptypes")],
        "activities": [{"id": t["id"], "label": words(t.get("name"))} for t in every("activitytypes")],
        "ways": [{"id": t["id"], "label": t.get("name") or "", "kind": t.get("type") or ""} for t in every("contactfieldtypes")],
        "countries": sorted(([x.get("iso"), x.get("name")] for x in (countries.values() if isinstance(countries, dict) else countries)), key=lambda x: x[1] or ""),
        "pets": [[p, words(p)] for p in PETS], "events": [[e, words(e)] for e in EVENTS],
    }


def reminders_soon(zone, days):
    """Monica's reminders of the coming days, except birthdays (Overview has those itself)."""
    if not all(monica_conn()):
        raise LookupError("Monica isn't connected")
    today, find, found = day_in(zone), app_ids(), []
    for page in range(1, 6):
        got = monica_kept("reminders", {"limit": MANY, "page": page}, 300)
        for r in got.get("data") or []:
            c = r.get("contact") or {}
            birthday = on(((c.get("information") or {}).get("birthdate") or {}).get("date"))
            said = read_reminder(r, find, today)
            if said["next"] and (dt.date.fromisoformat(said["next"]) - today).days < days and (said["own"] or not birthday or said["date"][5:] != birthday[5:]):
                found.append({"id": r["id"], "title": said["title"], "day": said["next"], "person": who(c, find)})
        if page >= ((got.get("meta") or {}).get("last_page") or 1):
            break
    return {"items": sorted(found, key=lambda r: (r["day"], r["title"].casefold()))}


# -------------------------------------------------------------- changing

def text(b, key, limit=20000, need=""):
    v = b.get(key)
    v = "" if v is None else v
    if not isinstance(v, str) or len(v) > limit:
        raise ValueError(f"{key}: text, up to {limit} letters")
    if need and not v.strip():
        raise ValueError(need)
    return v.strip() or None


def date(b, key="date", need=True):
    v = str(b.get(key) or "").strip()
    if not v and not need:
        return None
    try:
        return dt.date.fromisoformat(v).isoformat()
    except ValueError:
        raise ValueError("Which day was it?" if not v else "A day as YYYY-MM-DD.") from None


def number(b, key, need="", least=0, most=10 ** 9):
    v = str(b.get(key) if b.get(key) is not None else "").strip().replace(",", ".")
    if not v and not need:
        return None
    if not re.fullmatch(r"\d{1,10}(\.\d{1,2})?", v) or not least <= float(v) <= most:
        raise ValueError(need or f"{key}: a number")
    return float(v) if "." in v else int(v)


def one_of(b, key, allowed, need):
    if b.get(key) not in allowed:
        raise ValueError(need)
    return b[key]


def an_id(b, key, need=""):
    v = str(b.get(key) or "")
    if not CONTACT_ID.fullmatch(v):
        if need or v:
            raise ValueError(need or f"{key}: no such thing")
        return None
    return int(v)


def build_activity(b, mid):
    others = b.get("people") or []
    if not isinstance(others, list) or len(others) > 50:
        raise ValueError("people: up to 50")
    title, day = text(b, "title", 255, "What did you do?"), date(b)
    return {"summary": title, "happened_at": day, "description": text(b, "text"), "activity_type_id": an_id(b, "type"),
            "contacts": list(dict.fromkeys([mid, *(person_of(p, make=True) for p in others)]))}


# kind: (Monica's address for them, what it takes)
BUILD = {
    "calls": ("calls", lambda b, mid: {"called_at": date(b), "contact_called": bool(b.get("them")), "content": text(b, "text")}),
    "activities": ("activities", build_activity),
    "conversations": ("conversations", lambda b, mid: {"happened_at": date(b), "contact_field_type_id": an_id(b, "way", "Where did you write?")}),
    "reminders": ("reminders", lambda b, mid: {"title": text(b, "title", 255, "What to be reminded of?"), "initial_date": date(b), "description": text(b, "text"),
                                               "frequency_type": one_of(b, "every", EVERY, "once, or every week, month or year"),
                                               "frequency_number": number({"number": b.get("number") or 1}, "number", "Every how many?", 1, 100)}),
    "tasks": ("tasks", lambda b, mid: {"title": text(b, "title", 255, "What's to do?"), "description": text(b, "text"), "completed": bool(b.get("done"))}),
    "gifts": ("gifts", lambda b, mid: {"name": text(b, "title", 255, "What is it?"), "status": one_of(b, "status", ("idea", "offered", "received"), "an idea, given or received"),
                                       "amount": number(b, "amount"), "date": date(b, need=False), "comment": text(b, "text"), "url": text(b, "url", 2000)}),
    "debts": ("debts", lambda b, mid: {"in_debt": "yes" if b.get("mine") else "no", "status": "completed" if b.get("done") else "inprogress",
                                       "amount": number(b, "amount", "How much?"), "reason": text(b, "text")}),
    "pets": ("pets", lambda b, mid: {"pet_category_id": PETS.index(one_of(b, "pet", PETS, "Which animal?")) + 1, "name": text(b, "name", 255)}),
    "addresses": ("addresses", lambda b, mid: {"name": text(b, "name", 255), "street": text(b, "street", 255), "city": text(b, "city", 255), "province": text(b, "province", 255),
                                               "postal_code": text(b, "postal", 255), "country": text(b, "country", 3)}),
    "fields": ("contactfields", lambda b, mid: {"contact_field_type_id": an_id(b, "way", "What kind is it?"), "data": text(b, "value", 255, "Nothing to add.")}),
    "events": ("lifeevents", lambda b, mid: {"happened_at": date(b), "name": text(b, "name", 255), "note": text(b, "text"), "has_reminder": bool(b.get("remind")),
                                             "happened_at_month_unknown": False, "happened_at_day_unknown": False}),
}


def event_types():
    """{key: id} for the events seen in this account. Monica makes an account's
    all at once and in one order, so one that's known says the others."""
    found = {}
    for e in monica_kept("lifeevents", {"limit": MANY, "page": 1}).get("data") or []:
        kind = e.get("life_event_type") or {}
        key = kind.get("default_life_event_type_key") or str(kind.get("id"))
        found[key] = kind.get("id")
    return found


def save_event(b, body, item):
    key, seen = str(b.get("event") or ""), event_types()
    if key not in EVENTS and key not in seen:
        raise ValueError("What happened?")
    at = seen.get(key)
    if at is None:
        base = next((i - EVENTS.index(k) for k, i in seen.items() if k in EVENTS), None)
        at = EVENTS.index(key) + (1 if base is None else base)
    try:
        for _ in range(2):
            got = monica_json(f"lifeevents/{item}" if item else "lifeevents", body={**body, "life_event_type_id": at}, method="PUT" if item else "POST").get("data") or {}
            kind = got.get("life_event_type") or {}
            said = kind.get("default_life_event_type_key")
            if key not in EVENTS or said == key:
                return got.get("id")
            item = got.get("id")  # another account's numbering: right the second time
            if said not in EVENTS:
                break
            at = kind["id"] - EVENTS.index(said) + EVENTS.index(key)
    except urllib.error.HTTPError as e:
        if e.code not in (404, 422) or seen:
            raise
    raise ValueError("Monica doesn't tell apps its kinds of events. Add the first one on its own page, and the next ones work from here.")


def relate(b, mid, item):
    kind = an_id(b, "relation", "What are they to each other?")
    if item:
        return monica_json(f"relationships/{item}", body={"relationship_type_id": kind}, method="PUT")
    other = b.get("person") if isinstance(b.get("person"), dict) else {}
    made = None
    if other.get("id"):
        their = person_of(other["id"], make=True)
        if their == mid:
            raise ValueError("That's the same person.")
    else:  # only a name, as Monica keeps a friend's children
        name = text(other, "name", 50, "Who?")
        their = made = (monica_json("contacts", body={"first_name": name, "is_partial": True, "is_birthdate_known": False, "is_deceased": False,
                                                      "is_deceased_date_known": False}, method="POST").get("data") or {}).get("id")
    try:
        return monica_json("relationships", body={"contact_is": mid, "of_contact": their, "relationship_type_id": kind}, method="POST")
    except (urllib.error.HTTPError, OSError):
        if made:  # nobody left behind without anyone
            monica_json(f"contacts/{made}", method="DELETE")
        raise


def say_messages(b, mid, conversation, day):
    """A conversation's messages as the page has them: new, changed and gone ones."""
    want = b.get("messages") or []
    if not isinstance(want, list) or len(want) > 200 or not all(isinstance(m, dict) for m in want):
        raise ValueError("messages: up to 200")
    want = [{"id": an_id(m, "id"), "me": bool(m.get("me")), "text": text(m, "text")} for m in want]
    want = [m for m in want if m["text"]]
    had = {m["id"]: m for m in (monica_json(f"conversations/{conversation}").get("data") or {}).get("messages") or []}
    for gone in set(had) - {m["id"] for m in want}:
        monica_json(f"conversations/{conversation}/messages/{gone}", method="DELETE")
    for m in want:
        was = had.get(m["id"])
        body = {"contact_id": mid, "written_at": day, "written_by_me": m["me"], "content": m["text"]}
        if not was:
            monica_json(f"conversations/{conversation}/messages", body=body, method="POST")
        elif (was.get("content"), bool(was.get("written_by_me")), on(was.get("written_at"))) != (m["text"], m["me"], day):
            monica_json(f"conversations/{conversation}/messages/{m['id']}", body=body, method="PUT")


def meet(b, mid):
    day, through = date(b, need=False), b.get("through") if isinstance(b.get("through"), dict) else {}
    body = {"general_information": text(b, "text"), "is_date_known": bool(day), "is_age_based": False, "add_reminder": bool(day and b.get("remind")),
            "met_through_contact_id": person_of(through["id"], make=True) if through.get("id") else None}
    if through.get("name"):
        person_of(None)  # typed, not picked
    if day:
        body.update(zip(("year", "month", "day"), map(int, day.split("-"))))
    if body["met_through_contact_id"] == mid:
        raise ValueError("That's the same person.")
    return monica_json(f"contacts/{mid}/introduction", body=body, method="PUT")


# One of each to a person, so there's nothing to add or take away.
ONE = {
    "met": meet,
    "food": lambda b, mid: monica_json(f"contacts/{mid}/food", body={"food_preferences": text(b, "text")}, method="PUT"),
    "work": lambda b, mid: monica_json(f"contacts/{mid}/work", body={"job": text(b, "job", 255), "company": text(b, "company", 255)}, method="PUT"),
}


def more_save(b):
    """{id, kind, item?, …}: adds one, or changes the item it names."""
    kind, item = b.get("kind"), an_id(b, "item")
    if kind not in BUILD and kind not in ONE and kind not in ("relationships", "tags"):
        raise ValueError("unknown kind")
    if kind in BUILD and kind != "activities":
        BUILD[kind][1](b, 0)  # what's wrong with it is said before anyone is put into Monica for it
    mid = person_of(b.get("id"), make=True)
    if kind in ONE:
        ONE[kind](b, mid)
    elif kind == "tags":
        monica_json(f"contacts/{mid}/setTags", body={"tags": [text(b, "name", 100, "Which tag?")]}, method="POST")
    elif kind == "relationships":
        item = (relate(b, mid, item).get("data") or {}).get("id")
    else:
        path, build = BUILD[kind]
        body = {**build(b, mid), "contact_id": mid}
        if kind == "addresses" and not any(body[k] for k in ("street", "city", "province", "postal_code", "country")):
            raise ValueError("Where is it?")
        if kind == "events":
            item = save_event(b, body, item)
        else:
            got = monica_json(f"{path}/{item}" if item else path, body=body, method="PUT" if item else "POST")
            item = item or (got.get("data") or {}).get("id")
        if kind == "conversations":
            say_messages(b, mid, item, body["happened_at"])
    return {"ok": True, "id": mid, "item": item}


def more_delete(b):
    kind, item = b.get("kind"), an_id(b, "item", "no such thing")
    if kind == "tags":
        monica_json(f"contacts/{person_of(b.get('id'))}/unsetTag", body={"tags": [item]}, method="POST")
    elif kind in BUILD or kind in ("relationships", "photos", "documents"):
        monica_json(f"{BUILD[kind][0] if kind in BUILD else kind}/{item}", method="DELETE")
    else:
        raise ValueError("unknown kind")
    return {"ok": True}


# --------------------------------------------------------- photos, papers

def file_add(b):
    """{id, kind: photos or documents, name, data: base64}."""
    kind = one_of(b, "kind", ("photos", "documents"), "a photo or a document")
    name = re.sub(r'[\x00-\x1f"\\/]', "_", text(b, "name", 200, "a file's name"))
    try:
        data = base64.b64decode(b.get("data") or "", validate=True)
    except (binascii.Error, TypeError, ValueError):
        raise ValueError("That file didn't arrive whole.") from None
    if not 0 < len(data) <= FILES:
        raise ValueError(f"Up to {FILES >> 20} MB." if data else "An empty file.")
    mid, edge = person_of(b.get("id"), make=True), uuid.uuid4().hex
    parts = (f'--{edge}\r\nContent-Disposition: form-data; name="contact_id"\r\n\r\n{mid}\r\n--{edge}\r\nContent-Disposition: form-data; '
             f'name="{kind[:-1]}"; filename="{name}"\r\nContent-Type: application/octet-stream\r\n\r\n').encode()
    got = monica_json(kind, form=(f"multipart/form-data; boundary={edge}", parts + data + f"\r\n--{edge}--\r\n".encode()), method="POST", timeout=60)
    return {"ok": True, "id": mid, "item": (got.get("data") or {}).get("id")}


def photo(pid):
    """(content type, bytes) of one of Monica's photos."""
    said = (monica_json(f"photos/{pid}").get("data") or {}).get("dataUrl") or ""
    m = re.match(r"data:(image/(?:jpeg|png|gif|webp));base64,", said)
    if not m:
        raise KeyError(pid)
    return m[1], base64.b64decode(said[m.end():])
