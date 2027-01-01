"""Which of your files the register may name, for Files and Luna: the same ones
as for an AI (mcp/shared.py). In the Desktop or User folder, nothing hidden,
nothing named like a secret, and nothing of the journal or a locked part of
one, which has its own file here."""
from features.files import WRITABLE, locate, place_path
from features.journal import journal_folder
from features.notes import locked_away
from mcp.shared import SECRET


def opener():
    """real(path) for a list of them: the real path of a file that may be
    named, else None. The journal is looked up once."""
    found, known = journal_folder(), {}
    journal = locate(found)[1] if found else None

    def real(path):
        place, at = locate(path)
        if place not in WRITABLE or not at.is_file():
            return None
        # As it's asked for and as it is: a link could lead to something else.
        parts = [p for way in (path, place_path(place, at)) for p in way.split("/") if p]
        if any(p.startswith(".") or SECRET.search(p) for p in parts) or journal and at.is_relative_to(journal) or locked_away(at.parent, known):
            return None
        return at
    return real
