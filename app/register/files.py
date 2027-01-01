"""Files in the register: found by name, as Search does. A note is Luna's."""
from pathlib import Path

from features.files import file_kind
from features.search import search_files
from register import App, Thing, register
from register.day_shared import LONGEST, good
from register.own_files import opener

LOOKED = 2000  # of what's called so, since many may be in places that stay out


def thing(path, real):
    """of a file that may be named. about: the folder it's in."""
    if not real or path.lower().endswith(".md"):
        return None
    folder, _, name = path.rpartition("/")
    return Thing("file", path, name[:LONGEST], {"kind": file_kind(Path(path), False)}, about=folder[:LONGEST])


def find(words, viewer):
    real = opener()
    return list(good(lambda f: not f["dir"] and thing(f["path"], real(f["path"])), search_files(words, limit=LOOKED)["items"]))


def get(kind, key, viewer):
    return thing(key, opener()(key))


register(App("files", ("file",), find=find, get=get))
