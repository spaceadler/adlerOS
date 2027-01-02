"""Books in the register, the folder's and Audiobookshelf's ebooks, by the id
Books has for each. When is the last time you read in it: the days before that
aren't kept. Titles and authors are as the files have them."""
import time

from features.books import books_dir, books_everywhere
from features.year_apps import READ
from register import THEIRS, App, Happened, Thing, register
from register.shared import LONGEST, good, keyed, line, matching, said, within


def every(viewer):
    """[(when last read, how much of it, the book)]."""
    found, online = books_everywhere(send=False)
    if online is None and not books_dir()[1]:
        raise LookupError("neither a folder nor Audiobookshelf")
    return list(good(lambda b: (b["at"], b["pct"], Thing("book", keyed(b["id"]), line(b["title"], LONGEST), start=said(b["at"], viewer), about=line(b["author"]))), found))


def find(words, viewer):
    return matching(words, [t for *_, t in every(viewer)])


def get(kind, key, viewer):
    return next((t for *_, t in every(viewer) if t.key == key), None)


def between(first, last, viewer):
    return sorted(within(first, last, [t for *_, t in every(viewer)]), key=lambda t: t.start)


def lately(since, viewer):
    """A book's end, once: looking into it again later isn't another one, so
    the id has no time in it."""
    now = time.time()
    return [Happened(f"books-finished-{t.key}", "finished", at, t, f"You finished {t.title}")
            for at, pct, t in sorted(every(viewer), key=lambda b: b[0]) if pct >= READ and since < at <= now]


register(App("books", ("book",), outside=THEIRS, find=find, get=get, between=between, lately=lately,
             events={"finished": "You finished a book"}))
