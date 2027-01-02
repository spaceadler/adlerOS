"""Journal: a folder of dated notes. Each folder in it is a part of the
journal (Diary, Dreams, Thoughts), each note in those an entry, named by
its day (2026-12-28.md) or month. They stay ordinary notes: Luna, Obsidian
and your sync see the same files, and nothing here is kept anywhere else.

A locked part is the exception: the browser encrypts its entries
(static/journal-lock.js) and what comes here is only ever ciphertext, in
2026-12-28.md.locked, with the wrapped key in the part's LOCK file. The
passphrase never reaches this server."""
import datetime
import json
import os
import posixpath
import re

from core.settings import load_settings, save_settings
from core.util import write_private
from features.files import WRITABLE, locate, place_path
from features.links import links_gone
from features.notes import LOCK, folder_note, note_facts, vault_list, vault_walk

ENTRY_DATE = re.compile(r"^(\d{4})-(\d{2})(?:-(\d{2}))?(?!\d)")
FRONT = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
LINE_MAX = 180
LOCKED = ".md.locked"
LOCKED_HEAD = b"adleros-journal-1\n"  # an encrypted entry's first line
LOCK_TEXT = re.compile(r"[A-Za-z0-9+/=]{16,200}")


def good_lock(lock):
    """A lock as the browser makes it, and nothing else in it."""
    return (isinstance(lock, dict) and set(lock) == {"v", "iterations", "salt", "iv", "key"} and lock["v"] == 1
            and type(lock["iterations"]) is int and 100_000 <= lock["iterations"] <= 10_000_000
            and all(isinstance(lock[k], str) and LOCK_TEXT.fullmatch(lock[k]) for k in ("salt", "iv", "key")))


def part_lock(folder):
    """A part's lock, None without one, False for one that can't be read."""
    try:
        lock = json.loads((folder / LOCK).read_text())
    except FileNotFoundError:
        return False if os.path.lexists(folder / LOCK) else None  # a link that leads nowhere
    except (OSError, ValueError):
        return False
    return lock if good_lock(lock) else False


def journal_folder():
    """The journal's path: the one you chose, else the first folder called
    Journal in your vaults (the least deep one), or None."""
    chosen = load_settings().get("journalFolder")
    if isinstance(chosen, str) and (lambda r: r and r.is_dir())(locate(chosen)[1]):
        return chosen
    for vault in vault_list():
        folders = vault_walk(locate(vault)[1])[0]
        named = sorted((f for f in folders if posixpath.basename(f).lower() == "journal"), key=lambda f: (f.count("/"), f))
        if named:
            return f"{vault}/{named[0]}"
    return None


def entry_date(stem):
    """'2026-12-28' from a note's name ('2026-12' for a month's), or None."""
    m = ENTRY_DATE.match(stem)
    if not m:
        return None
    try:
        datetime.date(int(m[1]), int(m[2]), int(m[3] or 1))
    except ValueError:
        return None
    return m[0]


def first_line(text):
    """An entry's first words, without its marks."""
    for line in FRONT.sub("", text, count=1).splitlines():
        line = re.sub(r"!?\[\[(?:[^\]|]*\|)?([^\]]*)\]\]", r"\1", re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line))
        line = re.sub(r"^[\s>#*+-]+(?:\[.\]\s*)?|[*_`=~]{1,3}(?=\S)|(?<=\S)[*_`=~]{1,3}", "", line).strip()
        if line:
            return line[:LINE_MAX]
    return ""


def shared_front(entries):
    """The properties a new entry starts with: those the last few have in
    common, {{name}} for an entry's own name (date: 2026-12-28). Only plain
    lines (key: value): anything longer is for you to write."""
    found = []
    for name, text in entries[:3]:
        m = FRONT.match(text)
        if not m:
            return ""
        lines = re.findall(r"^([\w][\w -]*):[ \t]*(\S.*?)[ \t]*$", m[1], re.M)
        found.append({k: v.replace(name, "{{name}}") for k, v in lines if v not in ("|", ">")})
    if not found:
        return ""
    kept = [f"{k}: {v}" for k, v in found[0].items() if all(f.get(k) == v for f in found)]
    return "---\n" + "\n".join(kept) + "\n---\n" if kept else ""


def daily_template(vault, folder):
    """The vault's daily note template, if its daily notes go in this folder."""
    _, top = locate(vault)
    try:
        cfg = json.loads((top / ".obsidian" / "daily-notes.json").read_text())
        if not isinstance(cfg, dict) or str(cfg.get("folder") or "").strip("/") != folder or not cfg.get("template"):
            return None
        name = re.sub(r"\.md$", "", str(cfg["template"]).strip("/"), flags=re.I) + ".md"
        real = locate(f"{vault}/{name}")[1]
        return real.read_text("utf-8") if real and real.stat().st_size < 65536 else None
    except (OSError, ValueError, AttributeError):
        return None


def sections():
    """(folder, vault or None, writable, [part]): a part's entries with their
    text, newest first, the undated ones after."""
    folder = journal_folder()
    if not folder:
        return None, None, False, []
    place, top = locate(folder)
    folder = place_path(place, top)
    vault = next((v for v in sorted(vault_list(), key=len, reverse=True) if folder == v or folder.startswith(v + "/")), None)
    folders, files = vault_walk(top)
    names = {rel for rel, _ in files}
    pages = {folder_note(f, names) for f in folders}
    parts = {f: [] for f in folders if "/" not in f}
    for rel, real in files:
        # The journal's own page (Journal/Journal.md) isn't an entry either.
        locked = rel.endswith(LOCKED)
        if not (rel.lower().endswith(".md") or locked) or rel in pages or rel.lower() == f"{top.name.lower()}.md":
            continue
        try:
            st = real.stat()
            text = "" if locked else note_facts(real, st)[1]
        except OSError:
            continue
        stem = posixpath.basename(rel)[:-len(LOCKED) if locked else -3]
        parts.setdefault(rel.split("/")[0] if "/" in rel else "", []).append(
            {"path": f"{folder}/{rel}", "name": stem, "date": entry_date(stem), "mtime": st.st_mtime, "text": text, "locked": locked})
    out = []
    for name, entries in sorted(parts.items(), key=lambda p: (p[0] == "", p[0].lower())):
        dated = sorted((e for e in entries if e["date"]), key=lambda e: (e["date"], e["name"]), reverse=True)
        plain = sorted((e for e in entries if not e["date"]), key=lambda e: e["name"].lower())
        out.append({"id": name, "name": name.replace("-", " ") or "Entries", "folder": f"{folder}/{name}".rstrip("/"), "entries": dated + plain, "lock": part_lock(top / name) if name else None,
                    "monthly": bool(dated) and all(len(e["date"]) == 7 for e in dated)})
    return folder, vault, place in WRITABLE, out


def open_entries():
    """(part, entry) of what may be read outside the Journal window: nothing
    of a part with a lock, nor of one whose lock can't be read, even if its
    file there is readable."""
    return [(p, e) for p in sections()[3] if p["lock"] is None for e in p["entries"] if not e["locked"]]


def journal():
    """Everything the window lists: no entry's text, only how it starts."""
    folder, vault, writable, parts = sections()
    said = []
    for p in parts:
        dated = [(e["name"], e["text"]) for e in p["entries"] if e["date"] and not e["locked"]]
        template = daily_template(vault, p["folder"][len(vault) + 1:]) if vault else None
        said.append({**p, "template": template if template is not None else shared_front(dated),
                     "entries": [{**{k: v for k, v in e.items() if k != "text"}, "line": first_line(e["text"]),
                                  "words": len(FRONT.sub("", e["text"], count=1).split())} for e in p["entries"]]})
    return {"folder": folder, "vault": vault, "writable": writable, "parts": said}


def journal_search(q, window=False):
    """The entries with every word of q in them, and the line that has one.
    window: for the Journal window, which looks in a locked part's readable
    files too. What's encrypted the browser looks through itself."""
    words = q.lower().split()[:10]
    hits = []
    found = [] if not words else [(p, e) for p in sections()[3] for e in p["entries"] if not e["locked"]] if window else open_entries()
    for _, e in found:
        body = FRONT.sub("", e["text"], count=1)
        low = f"{e['name']}\n{body}".lower()
        if all(w in low for w in words):
            line = next((x.strip() for x in body.splitlines() if any(w in x.lower() for w in words)), "")
            hits.append({"path": e["path"], "line": line[:LINE_MAX]})
    return hits


def journal_choose(path):
    """Another folder as the journal: {ok, folder} or {error}."""
    place, real = locate(path)
    if not real or not real.is_dir() or place not in WRITABLE:
        return {"error": "a folder in your Desktop or User"}
    save_settings({"journalFolder": place_path(place, real)})
    return {"ok": True, "folder": place_path(place, real)}


def journal_start():
    """A new journal: a Journal folder in your vault (or in User), with a
    Diary in it. One that's there already is used as it is."""
    base = next(iter(vault_list()), "/user")
    place, top = locate(base)
    if not top or place not in WRITABLE:
        return {"error": "your storage can't be changed here"}
    (top / "Journal" / "Diary").mkdir(parents=True, exist_ok=True)
    return journal_choose(place_path(place, top / "Journal"))


def journal_part(name, lock=None):
    """A new part (a folder in the journal), locked if it comes with a lock:
    {ok, id} or {error}."""
    folder = journal_folder()
    place, top = locate(folder) if folder else (None, None)
    if not top or place not in WRITABLE:
        return {"error": "there's no journal to add it to"}
    try:
        (top / name).mkdir()
    except FileExistsError:
        return {"error": "there's one by that name already"}
    if lock:
        write_private(top / name / LOCK, json.dumps(lock))
    return {"ok": True, "id": name}


def journal_lock(name, lock):
    """A lock for a part that has none. Its entries are readable until the
    browser has encrypted each and says so (journal_sealed)."""
    folder = journal_folder()
    place, top = locate(folder) if folder else (None, None)
    if not top or place not in WRITABLE or not (top / name).is_dir() or (top / name).is_symlink():
        return {"error": "there's no such part"}
    if part_lock(top / name) is not None:
        return {"error": "it has a lock already"}
    write_private(top / name / LOCK, json.dumps(lock))
    return {"ok": True}


def journal_sealed(path, mtime):
    """The readable file of an entry that's encrypted now goes, for good: in
    the Trash it could still be read. Only with its encrypted one beside it,
    in a locked part, and if nobody changed it since the browser read it."""
    folder = journal_folder()
    top = locate(folder)[1] if folder else None
    place, real = locate(path)
    if not top or not real or place not in WRITABLE or not real.is_file() or real.suffix.lower() != ".md" or not real.is_relative_to(top):
        return {"error": "that isn't an entry"}
    inside = real.relative_to(top).parts
    if len(inside) < 2 or not part_lock(top / inside[0]):
        return {"error": "its part isn't locked"}
    try:
        with open(real.with_name(real.name[:-3] + LOCKED), "rb") as f:
            sealed = f.read(len(LOCKED_HEAD)) == LOCKED_HEAD
    except OSError:
        sealed = False
    if not sealed:
        return {"error": "there's no encrypted one yet"}
    if not isinstance(mtime, (int, float)) or abs(real.stat().st_mtime - mtime) > 0.001:
        return {"error": "it was changed meanwhile"}
    real.unlink()
    for kind in ("note", "file", "entry"):  # a link keeps the title, which would still be readable
        links_gone(kind, path)
    return {"ok": True}


def journal_relock(name, lock, was):
    """A locked part's key under a new passphrase; was: the wrapped key it
    replaces, so two devices at once can't leave a lock nobody can open."""
    folder = journal_folder()
    place, top = locate(folder) if folder else (None, None)
    now = part_lock(top / name) if top and place in WRITABLE and (top / name).is_dir() else None
    if not now or now["key"] != was:
        return {"error": "its passphrase was changed somewhere else, or it isn't locked"}
    write_private(top / name / LOCK, json.dumps(lock))
    return {"ok": True}
