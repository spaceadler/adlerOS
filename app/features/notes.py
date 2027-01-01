"""Luna's vaults: which there are, a vault's index (notes, links,
backlinks, tags), search in it, and renames that keep links working."""
import json
import os
import posixpath
import re
import secrets
import threading
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from core.config import HOMELAB_MODE
from core.settings import install_setting, load_settings
from features.files import WRITABLE, locate
from features.links import links_moved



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
# A number or a word kept in a note, as Dataview writes it: "hours:: 3" on a
# line, or [mood:: good] inside one.
FIELD = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?([^\W\d][\w -]{0,40})::[ \t]+(\S[^\n]*?)[ \t]*$|[\[(]([^\W\d][\w -]{0,40})::[ \t]*([^\])\n]+)[\])]", re.M)
TICK = re.compile(r"^[ \t]*[-*+][ \t]+\[([ xX])\][ \t]+(\S.*?)[ \t]*$", re.M)
LOCK = ".journal-lock.json"  # in a locked part of the journal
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
    facts = note_facts_of(text)
    with _notes_lock:
        _notes_cache[str(real)] = (st.st_mtime, st.st_size, facts, text)
        if len(_notes_cache) > 50000:
            _notes_cache.clear()
    return facts, text


def note_facts_of(text):
    front = ""
    if text.startswith("---\n"):
        end = text.find("\n---", 4)
        if end > 0:
            front = text[4:end][:16384]
    body = CODE.sub(" ", text)
    links = [{"to": m[3], "embed": bool(m[1])} for m in LINK_MD.finditer(body)]
    links += [{"to": m[2] + (m[3] or ""), "wiki": True, "embed": bool(m[1])} for m in LINK_WIKI.finditer(body)]
    tags = sorted({m[1] for m in TAG.finditer(re.sub(r"^#+\s.*$", "", body, flags=re.M))})
    ticks = list(TICK.finditer(body))
    headings = [m[2].strip() for m in re.finditer(r"^(#{1,6})\s+(.+?)\s*#*$", body, re.M)][:200]
    return {"links": links[:2000], "tags": tags, "headings": headings, "front": front, "words": len(text.split()) - len(front.split()),
            "fields": {(m[1] or m[3]).strip(): (m[2] or m[4]).strip()[:200] for m in list(FIELD.finditer(body))[:40]},
            "ticks": [sum(m[1] != " " for m in ticks), sum(m[1] == " " for m in ticks)]}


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


def locked_away(folder, known):
    """Whether a folder is in a locked part of the journal, a lock that can't
    be read included. Readable notes in there (not encrypted yet, or put there
    by hand) are for the Journal window alone. known: {} to begin with, what
    was found so far."""
    if folder not in known:
        known[folder] = os.path.lexists(folder / LOCK) or folder.parent != folder and locked_away(folder.parent, known)
    return known[folder]


def vault_index(vault):
    """Everything Luna needs to know about a vault at once: its folders,
    its files (notes with their facts), its Obsidian settings."""
    place, top = locate(vault)
    if not top or not top.is_dir():
        return None
    folders, found = vault_walk(top)
    files, locked = [], {}
    for rel, real in found:
        try:
            st = real.stat()
        except OSError:
            continue
        entry = {"path": rel, "size": st.st_size, "mtime": st.st_mtime}
        if rel.lower().endswith(".md"):
            entry.update(note_facts_of("") if locked_away(real.parent, locked) else note_facts(real, st)[0])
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
    hits, locked = [], {}
    for rel, real in vault_walk(top)[1]:
        if not rel.lower().endswith(".md") or locked_away(real.parent, locked):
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


def folder_note(folder, names):
    """A folder's own page: the note in it named as it is (Uni: uni.md;
    Second-Year: second-year.md), or None."""
    def key(t):
        return "".join(c for c in unicodedata.normalize("NFKD", t).lower() if c.isalnum())
    if not folder:
        return None
    name = key(posixpath.basename(folder))
    return next((n for n in sorted(names) if posixpath.dirname(n) == folder and n.lower().endswith(".md")
                 and key(posixpath.basename(n)[:-3]) == name), None)


def page_of(path, names):
    """The page that lists a note, file or folder: its folder's own, or for
    that page itself, the one of the folder above."""
    folder = posixpath.dirname(path)
    page = folder_note(folder, names)
    return folder_note(posixpath.dirname(folder), names) if page == path else page


def page_lines(text):
    """A note's lines, as [line, its line end, (marker, link) or None]: a link
    alone on its line (in a list or not), the way a page lists others. Not one
    in the frontmatter or a code block, shown (an embed), or with a list of
    its own under it."""
    out, fence = [], None
    raw = re.findall(r"([^\r\n]*)(\r\n|\n|\r|$)", text)
    if raw and raw[-1] == ("", ""):
        raw.pop()
    front = bool(raw) and raw[0][0] == "---" and any(line == "---" for line, _ in raw[1:])
    for i, (line, nl) in enumerate(raw):
        found = None
        tick = re.match(r"\s*(```|~~~)", line)
        if front:
            front = not (i and line == "---")
        elif fence or tick:
            fence = fence if not tick else None if tick[1] == fence else fence or tick[1]
        else:
            mark = re.match(r"\s*(?:(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?)?", line)[0]
            link = line[len(mark):].strip()
            m = LINK_MD.fullmatch(link) or LINK_WIKI.fullmatch(link)
            below = raw[i + 1][0] if i + 1 < len(raw) else ""
            nested = below.strip() and len(below) - len(below.lstrip()) > len(line) - len(line.lstrip())
            if m and not m[1] and not nested:
                found = (mark, m)
        out.append([line, nl, found])
    return out


def page_links(page, text, names):
    """The files a note links to anywhere in it."""
    body = CODE.sub(" ", text)
    return ({link_target(page, m[3], False, names)[0] for m in LINK_MD.finditer(body)}
            | {link_target(page, m[2], True, names)[0] for m in LINK_WIKI.finditer(body)})


def page_add(page, text, links):
    """Links put on a page, each on its own line: after the last one it lists,
    written as that one is (its bullet or number, the spaces it ends with),
    else at the end."""
    lines = page_lines(text)
    nl = "\r\n" if "\r\n" in text else "\n"
    listed = [i for i, (_, _, found) in enumerate(lines) if found]
    at = listed[-1] + 1 if listed else len(lines)
    ends = [re.search(r"[ \t]*$", lines[i][0])[0] for i in listed]
    end = next((e for e in ends if len(e) > 1), "")
    mark = re.sub(r"\[[xX]\]", "[ ]", lines[at - 1][2][0]) if listed else ""
    if at and not lines[at - 1][1]:
        lines[at - 1][1] = nl  # the page's last line had no line end
    if listed and not mark.strip() and end:
        lines[at - 1][0] = lines[at - 1][0].rstrip() + end  # else the two would run together
    if not listed and at and lines[at - 1][0].strip():
        lines.append(["", nl, None])
        at += 1
    new = []
    for link in links:
        mark = re.sub(r"\d+", lambda m: str(int(m[0]) + 1), mark, count=1) if re.match(r"\s*\d", mark) else mark
        new.append([f"{mark}{link}{end}", nl, None])
    lines[at:at] = new
    return "".join(line + e for line, e, _ in lines)


def page_link(page, target, title, names, app):
    """A new link on a page, as the vault writes them (app.json)."""
    wanted = app.get("newLinkFormat") or "shortest"
    style = {"relative": "relative", "absolute": "absolute"}.get(wanted, "name")
    if app.get("useMarkdownLinks"):
        return f"[{title}]({link_href(page, target, style, names)})"
    path = urllib.parse.unquote(link_href(page, target, style, names))
    path = path[:-3] if path.lower().endswith(".md") else path
    return f"[[{path}]]" if title == path else f"[[{path}|{title}]]"


def page_take(page, text, inside, names):
    """The links a page lists to what's inside(path): (the page without those
    lines, [(target, how it was written, the link)])."""
    kept, taken = [], []
    for line, nl, found in page_lines(text):
        m = found and found[1]
        wiki = bool(m) and m.re is LINK_WIKI
        target, style = link_target(page, m[2] if wiki else m[3], wiki, names) if m else (None, None)
        if target and inside(target):
            taken.append((target, style, m))
        else:
            kept.append(line + nl)
    return "".join(kept), taken


def page_list(top, path, names, was=None):
    """Put what's at path (a note, file or folder) on its folder's page, if it
    has one: was, the page that listed it before a move, gives up its lines
    for it. The page it's newly on, or None."""
    page = page_of(path, names)
    if not page or page == was:
        return None

    def inside(target):
        return target == path or target.startswith(path + "/")

    try:
        text = (top / page).read_bytes().decode("utf-8")
        before = (top / was).read_bytes().decode("utf-8") if was else ""
        app = json.loads((top / ".obsidian" / "app.json").read_text()) if (top / ".obsidian" / "app.json").is_file() else {}
    except (OSError, ValueError):  # not text, or settings that aren't JSON
        return None
    app = app if isinstance(app, dict) else {}
    left, taken = page_take(was, before, inside, names) if was else (before, [])
    listed = {target for target, _, _ in page_take(page, text, lambda _: True, names)[1]}
    links = []
    for target, style, m in taken:
        if target in listed:
            continue
        listed.add(target)
        if m.re is LINK_WIKI:
            links.append(m[0])  # by name, or from the vault's top: the same from any note
        else:
            frag = m[3][len(m[3].split("#", 1)[0]):]
            links.append(f"[{m[2]}]({link_href(page, target, style, names)}{frag})")
    own = path if path in names else folder_note(path, names)
    if own and not taken and own not in page_links(page, text, names):
        stem = posixpath.basename(path)
        title = posixpath.splitext(stem)[0] if path in names else stem.replace("-", " ")
        links.append(page_link(page, own, title, names, app))
    if links:
        note_rewrite(top / page, page_add(page, text, links))
    if taken:
        note_rewrite(top / was, left)
    return page if links or taken else None


def vault_list_note(vault, path):
    """A new note put on its folder's page (a daily note on Diary's).
    {page: where its link went, or None}."""
    place, top = locate(vault)
    if not top or place not in WRITABLE:
        return {"error": "that vault can't be changed here"}
    names = {rel for rel, _ in vault_walk(top)[1]}
    if path not in names:
        return {"error": "it isn't in the vault"}
    return {"ok": True, "page": page_list(top, path, names)}


def vault_rename(vault, old, new, links=True):
    """Rename (or move) a note, file or folder in a vault, and every link in
    the vault that points into it (and the moved notes' own relative links),
    as Obsidian does with Automatically update internal links. Moved to another
    folder, its link goes from the old folder's page to the new one's, too.
    {updated: n, page: the page its link is on now, or None}."""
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
    links_moved(f"{vault}/{old}", f"{vault}/{new}")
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
    page = None
    if links and posixpath.dirname(old) != posixpath.dirname(new):
        page = page_list(top, new, names_after, was=page_of(old, names_before))
    return {"ok": True, "updated": updated, "path": new, "page": page}
