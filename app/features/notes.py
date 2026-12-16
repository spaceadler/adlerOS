"""Luna's vaults: which there are, a vault's index (notes, links,
backlinks, tags), search in it, and renames that keep links working."""
import json
import os
import posixpath
import re
import secrets
import threading
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from core.config import HOMELAB_MODE
from core.settings import install_setting, load_settings
from features.files import WRITABLE, locate



# Luna's vaults: folders of notes, Obsidian's way, so a vault Obsidian
# keeps works here and back (its .obsidian settings are read, never
# written). The first is NOTES_DIR in your storage (a homelab's Notes, by
# default); you add more from Luna.
VAULT_MAX = 20000  # files listed in one vault
NOTE_MAX = 2 * 1024 * 1024
OBSIDIAN_FILES = ("app.json", "appearance.json", "graph.json", "daily-notes.json", "templates.json", "bookmarks.json")
_notes_cache = {}  # real path -> (mtime, size, facts, text)
_notes_lock = threading.Lock()
LINK_MD = re.compile(r"(!?)\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
LINK_WIKI = re.compile(r"(!?)\[\[([^\]\n|#^]*)([#^][^\]\n|]*)?(?:\|([^\]\n]*))?\]\]")
TAG = re.compile(r"(?<![\w/#&])#([A-Za-z_][\w/-]*|[0-9]+[A-Za-z_/-][\w/-]*)")
CODE = re.compile(r"^(```|~~~).*?^\1[^\n]*$|`[^`\n]*`", re.M | re.S)


def default_vault():
    """NOTES_DIR (in your storage), if it's there: the vault that's always offered."""
    rel = install_setting("NOTES_DIR", "Notes" if HOMELAB_MODE else "").strip("/")
    if not rel:
        return None
    _, real = locate(f"/user/{rel}")
    return f"/user/{rel}" if real and real.is_dir() else None


def vault_list():
    """[vault paths]: the default first, then the ones you added that are still there."""
    found = [v for v in [default_vault()] if v]
    saved = load_settings().get("vaults")
    for v in saved if isinstance(saved, list) else []:
        if isinstance(v, str) and v not in found and (lambda r: r and r.is_dir())(locate(v)[1]):
            found.append(v)
    return found


def note_facts(real, st):
    """What a note says about itself: its links, embeds, tags, headings and
    frontmatter (as written; Luna reads it). Kept until it changes."""
    with _notes_lock:
        cached = _notes_cache.get(str(real))
    if cached and cached[0] == st.st_mtime and cached[1] == st.st_size:
        return cached[2], cached[3]
    try:
        text = real.read_bytes()[:NOTE_MAX].decode("utf-8", "replace")
    except OSError:
        return {}, ""
    front = ""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end > 0:
            front = text[4:end][:16384]
    body = CODE.sub(" ", text)
    links = [{"to": m[3], "embed": bool(m[1])} for m in LINK_MD.finditer(body)]
    links += [{"to": m[2] + (m[3] or ""), "wiki": True, "embed": bool(m[1])} for m in LINK_WIKI.finditer(body)]
    tags = sorted({m[1] for m in TAG.finditer(re.sub(r"^#+\s.*$", "", body, flags=re.M))})
    headings = [m[2].strip() for m in re.finditer(r"^(#{1,6})\s+(.+?)\s*#*$", body, re.M)][:200]
    facts = {"links": links[:2000], "tags": tags, "headings": headings, "front": front}
    with _notes_lock:
        _notes_cache[str(real)] = (st.st_mtime, st.st_size, facts, text)
        if len(_notes_cache) > 50000:
            _notes_cache.clear()
    return facts, text


def vault_walk(top):
    """(folders, files) in a vault, as paths inside it; hidden ones (.obsidian,
    .trash) left out."""
    folders, files = [], []
    for dirpath, dirnames, filenames in os.walk(top):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith("."))
        rel = os.path.relpath(dirpath, top)
        rel = "" if rel == "." else rel.replace(os.sep, "/")
        if rel:
            folders.append(rel)
        for name in sorted(filenames):
            if name.startswith("."):
                continue
            files.append((f"{rel}/{name}" if rel else name, Path(dirpath) / name))
            if len(files) >= VAULT_MAX:
                return folders, files
    return folders, files


def vault_index(vault):
    """Everything Luna needs to know about a vault at once: its folders,
    its files (notes with their facts), its Obsidian settings."""
    place, top = locate(vault)
    if not top or not top.is_dir():
        return None
    folders, found = vault_walk(top)
    files = []
    for rel, real in found:
        try:
            st = real.stat()
        except OSError:
            continue
        entry = {"path": rel, "size": st.st_size, "mtime": st.st_mtime}
        if rel.lower().endswith(".md"):
            entry.update(note_facts(real, st)[0])
        files.append(entry)
    obsidian = {}
    for name in OBSIDIAN_FILES:
        f = top / ".obsidian" / name
        try:
            if f.is_file() and f.stat().st_size < 256 * 1024:
                obsidian[name[:-5]] = json.loads(f.read_text())
        except (OSError, ValueError):
            continue
    writable = place in WRITABLE
    return {"vault": vault, "name": top.name, "folders": folders, "files": files, "obsidian": obsidian,
            "writable": writable, "full": len(found) >= VAULT_MAX}


def vault_search(vault, q, limit=100):
    """Notes with every word of q in them, and the lines that have them."""
    words = [w for w in q.lower().split() if w][:10]
    place, top = locate(vault)
    if not words or not top or not top.is_dir():
        return []
    hits = []
    for rel, real in vault_walk(top)[1]:
        if not rel.lower().endswith(".md"):
            continue
        try:
            st = real.stat()
        except OSError:
            continue
        text = note_facts(real, st)[1]
        low = text.lower()
        name_hit = all(w in rel.lower() for w in words)
        if not name_hit and not all(w in low for w in words):
            continue
        lines = [line.strip() for line in text.splitlines() if any(w in line.lower() for w in words)][:3]
        hits.append({"path": rel, "lines": [line[:240] for line in lines], "name": name_hit})
        if len(hits) >= limit:
            break
    hits.sort(key=lambda h: (not h["name"], h["path"]))
    return hits


def link_target(note_rel, href, wiki, names):
    """The file a link in note_rel points at (a path in the vault), and how it
    was written (relative, absolute, or by name), Obsidian's way: from the
    note's folder, then from the vault's top, then by name."""
    target = urllib.parse.unquote(href.split("#", 1)[0].split("^", 1)[0]).strip()
    if not target or re.match(r"[a-z][a-z0-9+.-]*:", target, re.I):
        return None, None
    here = posixpath.dirname(note_rel)
    tries = [] if wiki else [("relative", posixpath.normpath(posixpath.join(here, target)))]
    tries += [("absolute", posixpath.normpath(target.lstrip("/")))]
    for style, cand in tries:
        for c in (cand, f"{cand}.md"):
            if c in names:
                return c, style
    base = posixpath.basename(target).lower()
    matches = sorted((n for n in names if posixpath.basename(n).lower() in (base, f"{base}.md")), key=len)
    return (matches[0], "name") if matches else (None, None)


def link_href(note_rel, target, style, names):
    """How a link to target is written from note_rel in that style, spaces as %20."""
    if style == "relative":
        path = posixpath.relpath(target, posixpath.dirname(note_rel) or ".")
    elif style == "name" and sum(posixpath.basename(n) == posixpath.basename(target) for n in names) == 1:
        path = posixpath.basename(target)
    else:
        path = target
    return urllib.parse.quote(path, safe="/-_.~!*'&=+,;@$")  # ( ) too: a ) would end the link


def note_rewrite(real, text):
    """A note's new text, put in its place in one go."""
    tmp = real.with_name(f".{real.name}.{secrets.token_hex(4)}.saving")
    tmp.write_bytes(text.encode("utf-8"))
    os.chmod(tmp, real.stat().st_mode & 0o7777)
    os.replace(tmp, real)


def vault_rename(vault, old, new, links=True):
    """Rename (or move) a note, file or folder in a vault, and every link in
    the vault that points into it (and the moved notes' own relative links),
    as Obsidian does with Automatically update internal links. {updated: n}."""
    place, top = locate(vault)
    if not top or place not in WRITABLE:
        return {"error": "that vault can't be changed here"}
    old, new = posixpath.normpath(old.strip("/")), posixpath.normpath(new.strip("/"))
    src, dst = top / old, top / new
    if ".." in old.split("/") or ".." in new.split("/") or not old or not new or old == new:
        return {"error": "a path in the vault"}
    if not src.exists() or dst.exists() or not dst.parent.is_dir():
        return {"error": "it's gone, there's one by that name already, or its folder isn't there"}
    before = [rel for rel, _ in vault_walk(top)[1]]
    moved = lambda rel: rel == old or rel.startswith(old + "/")  # noqa: E731
    after_of = lambda rel: new + rel[len(old):] if moved(rel) else rel  # noqa: E731
    names_before, names_after = set(before), {after_of(r) for r in before}
    os.rename(src, dst)
    updated = 0
    for rel in before if links else []:
        if not rel.lower().endswith(".md"):
            continue
        now = after_of(rel)
        real = top / now
        try:
            text = real.read_bytes().decode("utf-8")  # as it is: its line ends too
        except (OSError, UnicodeDecodeError):
            continue

        def fix_md(m, rel=rel, now=now):
            target, style = link_target(rel, m[3], False, names_before)
            if not target or (not moved(target) and now == rel):
                return m[0]
            frag = m[3][len(m[3].split("#", 1)[0]):] if "#" in m[3] else ""
            href = link_href(now, after_of(target), style, names_after) + frag
            return m[0].replace(f"({m[3]}", f"({href}", 1).replace(f"(<{m[3]}>", f"(<{href}>", 1)

        def fix_wiki(m, rel=rel):
            target, _ = link_target(rel, m[2], True, names_before)
            if not target or not moved(target):
                return m[0]
            to = after_of(target)
            unique = sum(posixpath.basename(n) == posixpath.basename(to) for n in names_after) == 1
            name = posixpath.splitext(posixpath.basename(to))[0] if unique else posixpath.splitext(to)[0]
            return f"{m[1]}[[{name}{m[3] or ''}{'|' + m[4] if m[4] is not None else ''}]]"

        fixed = LINK_WIKI.sub(fix_wiki, LINK_MD.sub(fix_md, text))
        if fixed != text:
            note_rewrite(real, fixed)
            updated += 1
    return {"ok": True, "updated": updated, "path": new}
