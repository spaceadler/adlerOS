"""A place's page: whose home it is, and the tasks and notes that belong to it.
All of it is links (features/links.py), so it's on the other thing's page too.
A note for what you ate there is an ordinary note in your vault, which the page
writes (time-places.js); here is only which one it is."""
from features import people
from features.links import link_add, link_remove, links_of, links_with
from features.notes import vault_list
from features.places import called, opened
from features.tasks import tasks_by_id
from register import AWAY
from register.shared import line, opener

HOME, EATEN = "home", "eaten"  # what a link is for


def one(place):
    """(its name, its kind), or LookupError."""
    with opened() as db:
        row = db.execute("SELECT name, town, kind FROM places WHERE id = ?", (int(place),)).fetchone()
    if not row:
        raise LookupError("That place isn't there any more.")
    return called(row[0], row[1]), row[2]


def thing(place):
    return {"kind": "place", "key": str(int(place)), "title": one(place)[0], "at": {}}


def other(link, place):
    return link["b"] if (link["a"]["kind"], link["a"]["key"]) == ("place", str(place)) else link["a"]


def with_role(place, role):
    return [(x["id"], other(x, place)) for x in links_with(role) if ("place", str(place)) in ((x["a"]["kind"], x["a"]["key"]), (x["b"]["kind"], x["b"]["key"]))]


def lives(place):
    """[{id, name}] of whose home it is, the ones still in Contacts."""
    known = people.contacts()
    return [{"id": t["key"], "name": known.get(t["key"]) or t["title"], "link": link} for link, t in with_role(place, HOME) if t["kind"] == "person"]


def set_home(given):
    """{place, person, on}: somebody's home, or not any more. Nothing in
    Contacts changes."""
    place, person = given.get("place"), str(given.get("person") or "")
    if type(place) is not int:
        raise ValueError("Which place?")
    me, name = thing(place), people.contacts().get(person)
    if given.get("on") is False:
        for link, t in with_role(place, HOME):
            if t["key"] == person:
                link_remove(link)
        return {"home": lives(place)}
    if not name:
        raise LookupError("That contact isn't there any more.")
    relink(me, {"kind": "person", "key": person, "title": name, "at": {"number": "1"} if person.isdecimal() else {}}, HOME)
    return {"home": lives(place)}


def relink(a, b, role):
    """Linked for this. A link they have already becomes it."""
    for x in links_of(a["kind"], a["key"]):
        if (x["kind"], x["key"]) == (b["kind"], b["key"]):
            link_remove(x["id"])
    return link_add(a, b, role=role)


def set_note(given):
    """{place, path}: the note for what you ate there."""
    place, path = given.get("place"), str(given.get("path") or "")
    if type(place) is not int or not path.lower().endswith(".md") or not any(path.startswith(f"{v}/") for v in vault_list()):
        raise ValueError("Which note?")
    if not opener()(path):
        raise ValueError("That note can't be used for this.")
    me = thing(place)
    for link, t in with_role(place, EATEN):
        if t["key"] != path:
            link_remove(link)
    relink(me, {"kind": "note", "key": path, "title": path.rsplit("/", 1)[-1][:-3], "at": {}}, EATEN)
    return {"ok": True}


def page(place):
    """What's on a place's page besides its visits: {home, tasks, notes, eaten}.
    tasks says why there are none when Tasks is away."""
    name, kind = one(place)
    linked, out = links_of("place", str(place)), {"name": name, "kind": kind, "home": lives(place), "tasks": [], "notes": [], "eaten": "", "away": ""}
    may = opener()  # nothing of the journal, a locked part above all
    eaten = next((t["key"] for _, t in with_role(place, EATEN) if t["kind"] == "note"), "")
    out["eaten"] = eaten if eaten and may(eaten) else ""
    out["notes"] = [{"path": x["key"], "title": line(x["title"], 200)} for x in linked if x["kind"] == "note" and x["key"] != eaten and may(x["key"])]
    wanted = [x["key"] for x in linked if x["kind"] == "task"]
    try:
        there = tasks_by_id(wanted)
        out["tasks"] = sorted(({"id": t["id"], "project": t["project"], "title": t["title"], "done": t["done"], "due": t["due"]} for t in (there[i] for i in wanted if i in there)), key=lambda t: (t["done"], t["due"] or "9"))
    except AWAY:
        out["away"] = "Tasks didn't answer, so what's to do here is missing."
    return out
