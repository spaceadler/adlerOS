"""Luna in the register: the notes in your vaults, with the line that has the
words, and the day each was last changed. Never one of the journal's."""
from features.files import locate
from features.notes import vault_list, vault_search, vault_walk
from register import TAKEN, App, Thing, register
from register.shared import LONGEST, good, line, midnight, opener, said, taken


def thing(path, real, viewer, theirs, about=""):
    return real and Thing("note", path, path.rsplit("/", 1)[-1][:-3][:LONGEST], start=said(real.stat().st_mtime, viewer), about=line(about), outside=path in theirs)


def vaults():
    found = vault_list()
    if not found:
        raise LookupError("there's no vault")
    return found


def find(words, viewer):
    real, theirs, found = opener(), taken("note"), {}
    for vault in vaults():
        for h in vault_search(vault, words, limit=5000):
            found.setdefault(f"{vault}/{h['path']}", h)  # a vault can be inside another
    rows = sorted(found.items(), key=lambda f: not f[1]["name"])
    return list(good(lambda f: thing(f[0], real(f[0]), viewer, theirs, next(iter(f[1]["lines"]), "")), rows))


def get(kind, key, viewer):
    return thing(key, opener()(key), viewer, taken("note")) if key.lower().endswith(".md") else None


def between(first, last, viewer):
    """The ones last changed on these days."""
    real, theirs, found = opener(), taken("note"), {}
    a, z = midnight(first, viewer).timestamp(), midnight(last, viewer, 1).timestamp()

    def changed(row):
        path, at = row
        return a <= at.stat().st_mtime < z and thing(path, real(path), viewer, theirs)
    for vault in vaults():
        found |= {f"{vault}/{rel}": at for rel, at in vault_walk(locate(vault)[1])[1] if rel.lower().endswith(".md")}
    return sorted(good(changed, found.items()), key=lambda t: t.start)


register(App("luna", ("note",), outside=TAKEN, find=find, get=get, between=between))
