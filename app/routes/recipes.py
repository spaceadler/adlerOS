"""Recipes: Mealie's recipes, plan and shopping lists."""
import urllib.error

from core.config import ICON_CSP
from features import recipes
from web.router import get, post


def answered(req, find):
    try:
        return req.send_json(200, find())
    except LookupError as e:
        return req.send_json(409, {"error": str(e.args[0])})
    except urllib.error.HTTPError as e:
        said = {401: "Mealie refused the token.", 403: "Mealie doesn't allow that.", 404: "It isn't in Mealie any more."}
        return req.send_json(404 if e.code == 404 else 502, {"error": said.get(e.code, f"Mealie said {e.code}.")})
    except OSError:
        return req.send_json(502, {"error": "Mealie didn't answer."})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/recipes")
def all_recipes(req):
    return answered(req, recipes.everything)


@get("/api/recipes/status")
def status(req):
    return req.send_json(200, recipes.recipes_status())


@get("/api/recipes/one")
def one(req):
    """?slug=: its ingredients and steps."""
    return answered(req, lambda: recipes.recipe(req.arg("slug")))


@get("/api/recipes/photo")
def photo(req):
    """?id=&size=small|big: its picture."""
    try:
        kind, data = recipes.photo(req.arg("id"), req.arg("size") != "big")
    except (LookupError, OSError, ValueError):
        return req.send(404, b"no picture")
    if not kind.startswith("image/") or "svg" in kind:
        return req.send(404, b"no picture")
    return req.send(200, data, kind, [("Cache-Control", "private, max-age=86400")], csp=ICON_CSP)


@get("/api/recipes/plan")
def plan(req):
    """?from=&to=: what's planned."""
    return answered(req, lambda: recipes.plan(req.arg("from"), req.arg("to")))


@get("/api/recipes/shopping")
def shopping(req):
    return answered(req, recipes.shopping)


@post("/api/recipes/change")
def change(req):
    """{do: import|plan|unplan|list|buy|tick|unbuy|buy-recipe|made, …} (features/recipes.py)."""
    return answered(req, lambda: recipes.change(req.body))


@post("/api/recipes/connect")
def connect(req):
    """{key}: an API token of Mealie's, kept once it works; an empty one disconnects."""
    try:
        return req.send_json(200, recipes.recipes_connect(str(req.body.get("key") or "").strip()))
    except LookupError:
        return req.send_json(409, {"error": "Mealie isn't installed here. Give its address as MEALIE_URL in the settings file if it runs elsewhere."})
    except urllib.error.HTTPError as e:
        return req.send_json(400 if e.code in (401, 403) else 502, {"error": "Mealie refused that token." if e.code in (401, 403) else f"Mealie said {e.code}."})
    except ValueError as e:
        return req.send_json(400, {"error": str(e)})
    except OSError:
        return req.send_json(502, {"error": "Mealie didn't answer. Is it running?"})
