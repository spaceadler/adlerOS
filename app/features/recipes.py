"""Recipes, from Mealie: its address, its token (pasted once, kept here, never
sent to the page), the recipes, the plan for the week and the shopping lists.
What the page changes is changed in Mealie."""
import datetime as dt
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict

from core.config import DATA
from core.settings import install_setting, service_url
from core.util import write_private

KEY_FILE = DATA / "mealie.json"
MEALS = ("breakfast", "lunch", "dinner", "side", "snack", "drink", "dessert")
ID, SLUG = re.compile(r"[0-9a-fA-F-]{32,36}"), re.compile(r"[\w%.-]{1,300}")


def mealie():
    """(url or None, token or None)."""
    try:
        key = json.loads(KEY_FILE.read_text()).get("key")
    except (OSError, ValueError, AttributeError):
        key = None
    return service_url("MEALIE_URL", "mealie"), key or install_setting("MEALIE_TOKEN") or None


def asked(path, query=None, body=None, method=None, key=None, raw=False):
    url, kept = mealie()
    key = key or kept
    if not url or not key:
        raise LookupError("Mealie isn't connected")
    request = urllib.request.Request(f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else ""), method=method, data=None if body is None else json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Accept": "*/*" if raw else "application/json", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=40 if method == "POST" else 20) as r:
        if raw:
            return r.headers.get_content_type(), r.read(12 * 1024 * 1024)
        return json.loads(r.read() or b"null")


def recipes_status():
    url, key = mealie()
    out = {"url": url, "configured": bool(url and key), "ok": False}
    if not out["configured"]:
        return {**out, "error": "nokey" if url else "noapp"}
    try:
        asked("users/self")
        return {**out, "ok": True}
    except urllib.error.HTTPError as e:
        return {**out, "error": "refused" if e.code in (401, 403) else f"it said {e.code}"}
    except (OSError, ValueError):
        return {**out, "error": "unreachable"}


def recipes_connect(key):
    """Keeps a token that works; an empty one disconnects."""
    if not key:
        KEY_FILE.unlink(missing_ok=True)
        return recipes_status()
    if not key.isascii() or not key.isprintable() or len(key) > 2000:
        raise ValueError("That doesn't look like an API token.")
    asked("users/self", key=key)
    write_private(KEY_FILE, json.dumps({"key": key}))
    return recipes_status()


def lite(r):
    return {"id": r.get("id"), "slug": r.get("slug"), "name": r.get("name") or r.get("slug") or "", "photo": bool(r.get("image")), "about": (r.get("description") or "")[:300], "time": r.get("totalTime") or r.get("performTime") or "",
            "tags": [t["name"] for t in (r.get("recipeCategory") or []) + (r.get("tags") or []) if isinstance(t, dict) and t.get("name")], "rating": r.get("rating") or 0, "made": r.get("lastMade") or "", "added": r.get("dateAdded") or "", "web": bool(r.get("orgURL"))}


def everything():
    got = asked("recipes", {"page": 1, "perPage": -1, "orderBy": "name", "orderDirection": "asc"})
    return {"recipes": [lite(r) for r in got.get("items") or []]}


def slug_of(slug):
    if not SLUG.fullmatch(slug or "") or slug in (".", ".."):
        raise ValueError("a recipe's slug")
    return urllib.parse.quote(slug, safe="")


def named(x):
    return (x or {}).get("name") or "" if isinstance(x, dict) else ""


def recipe(slug):
    r = asked(f"recipes/{slug_of(slug)}")
    parts = []
    for i in r.get("recipeIngredient") or []:
        unit = i.get("unit") if isinstance(i.get("unit"), dict) else {}
        parts.append({"title": i.get("title") or "", "quantity": i.get("quantity"), "unit": (unit.get("useAbbreviation") and unit.get("abbreviation")) or named(unit), "food": named(i.get("food")), "note": i.get("note") or "", "display": i.get("display") or i.get("originalText") or i.get("note") or ""})
    return {**lite(r), "about": r.get("description") or "", "servings": r.get("recipeServings") or 0, "yield": r.get("recipeYield") or "", "prep": r.get("prepTime") or "", "cook": r.get("cookTime") or r.get("performTime") or "", "from": r.get("orgURL") or "",
            "ingredients": parts, "steps": [{"title": s.get("title") or s.get("summary") or "", "text": s.get("text") or ""} for s in r.get("recipeInstructions") or []], "notes": [{"title": n.get("title") or "", "text": n.get("text") or ""} for n in r.get("notes") or []]}


def photo(recipe_id, small):
    if not ID.fullmatch(recipe_id or ""):
        raise ValueError("a recipe's id")
    return asked(f"media/recipes/{recipe_id}/images/{'min-original' if small else 'original'}.webp", raw=True)


def meal(p):
    return {"id": p["id"], "day": p["date"], "meal": p.get("entryType") or "dinner", "title": named(p.get("recipe")) or p.get("title") or p.get("text") or "", "recipe": lite(p["recipe"]) if p.get("recipe") else None}


def planned(number):
    """One meal of the plan, by its number in Mealie."""
    return meal(asked(f"households/mealplans/{int(number)}"))


def plan(first, last):
    for d in (first, last):
        dt.date.fromisoformat(d)
    got = asked("households/mealplans", {"start_date": first, "end_date": last, "page": 1, "perPage": -1})
    order = {m: i for i, m in enumerate(MEALS)}
    return {"plan": sorted(map(meal, got.get("items") or []), key=lambda p: (p["day"], order.get(p["meal"], 9)))}


def cooked(first, last, viewer):
    """[(day, recipe)]: the recipes last made in these days, the first one first.
    Mealie keeps one date for each, the last time."""
    out = []
    for r in everything()["recipes"]:
        try:
            day = dt.datetime.fromisoformat(str(r["made"]).replace("Z", "+00:00"))
        except ValueError:
            continue  # never made
        day = (day if day.tzinfo else day.replace(tzinfo=dt.timezone.utc)).astimezone(viewer).date().isoformat()
        if first <= day <= last:
            out.append((day, r))
    return sorted(out, key=lambda x: x[0])


def days(first, last, viewer):
    """What was cooked and what was on the meal plan."""
    return {"items": [{"slug": r["slug"], "title": r["name"], "day": day} for day, r in cooked(first, last, viewer)][:40],
            "plan": [{"title": p["title"], "day": p["day"], "meal": p["meal"], "slug": (p["recipe"] or {}).get("slug") or ""} for p in plan(first, last)["plan"]][:60]}


def year(first, last, viewer):
    made, planned = cooked(first, last, viewer), [p for p in plan(first, last)["plan"] if p["title"]]
    if not made and not planned:
        return None
    by_month, meals, on = defaultdict(list), Counter(p["title"] for p in planned), Counter(p["meal"] for p in planned)
    for day, r in made:
        by_month[int(day[5:7])].append(r["name"])
    for p in planned:
        by_month[int(p["day"][5:7])].append(p["title"])
    return {"made": len(made), "planned": len(planned), "some": [[r["name"], r["slug"], day] for day, r in made[-5:]], "often": [x for x in meals.most_common(3) if x[1] > 1], "meals": on.most_common(3),
            "tags": Counter(t for _, r in made for t in r["tags"]).most_common(3), "eras": {m: {"total": len(x), "some": list(dict.fromkeys(x))[-3:]} for m, x in by_month.items()}}


def shopping():
    """Every list with what's on it, what's ticked last."""
    lists = asked("households/shopping/lists", {"page": 1, "perPage": -1}).get("items") or []
    items = asked("households/shopping/items", {"page": 1, "perPage": -1, "orderBy": "position", "orderDirection": "asc"}).get("items") or [] if lists else []
    line = lambda i: {"id": i["id"], "text": i.get("display") or i.get("note") or named(i.get("food")), "done": bool(i.get("checked")), "label": named(i.get("label"))}
    return {"lists": [{"id": l["id"], "name": l.get("name") or "Shopping", "items": sorted((line(i) for i in items if i.get("shoppingListId") == l["id"]), key=lambda i: i["done"])} for l in lists]}


def real(given, what):
    if not ID.fullmatch(str(given or "")):
        raise ValueError(f"{what}: its id")
    return str(given)


def words(given, what, most=500):
    if not isinstance(given, str) or not given.strip() or len(given) > most:
        raise ValueError(f"{what}: up to {most} letters")
    return given.strip()


def change(given):
    """do: import (url), plan (day, meal, recipe or title), unplan (id), buy
    (list, text), tick (id, done), unbuy (id), buy-recipe (list, recipe, times),
    list (name), made (slug)."""
    do = given.get("do")
    if do == "import":
        url = words(given.get("url"), "url", 2000)
        if not re.match(r"https?://", url):
            raise ValueError("url: an address that starts with https://")
        return {"slug": asked("recipes/create/url", body={"url": url, "includeTags": True}, method="POST")}
    if do == "plan":
        meal = given.get("meal") if given.get("meal") in MEALS else "dinner"
        body = {"date": dt.date.fromisoformat(str(given.get("day"))).isoformat(), "entryType": meal}
        body |= {"recipeId": real(given["recipe"], "recipe")} if given.get("recipe") else {"title": words(given.get("title"), "title")}
        asked("households/mealplans", body=body, method="POST")
    elif do == "unplan":
        asked(f"households/mealplans/{int(given.get('id'))}", method="DELETE")
    elif do == "list":
        asked("households/shopping/lists", body={"name": words(given.get("name"), "name", 100)}, method="POST")
    elif do == "buy":
        asked("households/shopping/items", body={"shoppingListId": real(given.get("list"), "list"), "note": words(given.get("text"), "text"), "quantity": 0}, method="POST")
    elif do == "tick":
        path = f"households/shopping/items/{real(given.get('id'), 'id')}"
        asked(path, body={**asked(path), "checked": bool(given.get("done"))}, method="PUT")
    elif do == "unbuy":
        asked(f"households/shopping/items/{real(given.get('id'), 'id')}", method="DELETE")
    elif do == "buy-recipe":
        times = given.get("times", 1)
        if not isinstance(times, (int, float)) or not 0 < times <= 100:
            raise ValueError("times: up to 100")
        asked(f"households/shopping/lists/{real(given.get('list'), 'list')}/recipe", body=[{"recipeId": real(given.get("recipe"), "recipe"), "recipeIncrementQuantity": times}], method="POST")
    elif do == "made":
        asked(f"recipes/{slug_of(given.get('slug'))}/last-made", body={"timestamp": dt.datetime.now(dt.timezone.utc).isoformat()}, method="PATCH")
    else:
        raise ValueError("there's no such change")
    return {"ok": True}
