"""Web in the register: your favourites. Any other page is known by its address
alone, and isn't asked for. What you searched for stays in Web."""
from features.websearch import address, kept
from register import THEIRS, App, Thing, register
from register.shared import LONGEST, good, has, line


def thing(url, title=""):
    """title: the site's own words, mostly."""
    return Thing("page", url, line(title or url, LONGEST), outside=True)


def find(words, viewer):
    found = [f for f in kept()["favourites"] if has(words, f["title"], f["url"])]
    return list(good(lambda f: thing(address(f["url"]), f["title"]), sorted(found, key=lambda f: not has(words, f["title"]))))


def get(kind, key, viewer):
    try:
        url = address(key)
    except ValueError:
        return None
    return thing(key, next((f["title"] for f in kept()["favourites"] if f["url"] == url), ""))


register(App("web", ("page",), outside=THEIRS, find=find, get=get))
