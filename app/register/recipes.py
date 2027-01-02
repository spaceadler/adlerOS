"""Recipes in the register: the ones in Mealie, and the meals you planned. A
recipe taken from a website is that website's words."""
import datetime as dt
import urllib.error

from features import recipes
from register import TAKEN, App, Thing, register
from register.shared import LONGEST, good, has, line


def thing(r, day=""):
    return r["slug"] and Thing("recipe", r["slug"], line(r["name"], LONGEST), start=day, about="Cooked" if day else line(", ".join(r["tags"])), outside=r["web"])


def meal(p):
    return Thing("meal", str(p["id"]), line(p["title"], LONGEST), start=dt.date.fromisoformat(p["day"]).isoformat(), about=line(p["meal"]).capitalize(), outside=bool(p["recipe"] and p["recipe"]["web"]))


def find(words, viewer):
    found = [r for r in recipes.everything()["recipes"] if has(words, r["name"], r["about"], *r["tags"])]
    return list(good(thing, sorted(found, key=lambda r: not has(words, r["name"]))))


def get(kind, key, viewer):
    try:
        if kind == "meal":
            return meal(recipes.planned(key)) if key.isascii() and key.isdigit() else None
        return thing(recipes.recipe(key)) if recipes.SLUG.fullmatch(key) and key not in (".", "..") else None
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def between(first, last, viewer):
    """What was planned, and what was cooked: Mealie knows the last time of each."""
    found = [*good(meal, recipes.plan(first, last)["plan"]), *good(lambda x: thing(x[1], x[0]), recipes.cooked(first, last, viewer))]
    return sorted(found, key=lambda t: t.start)


register(App("recipes", ("recipe", "meal"), outside=TAKEN, find=find, get=get, between=between))
