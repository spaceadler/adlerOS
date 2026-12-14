"""Podcasts and audiobooks without Audiobookshelf: the folders in your
Media folder, their episodes in order, covers, and where you are
(data/podcasts-progress.json); and whether Audiobookshelf is connected."""
import calendar
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import musictags

from core.settings import install_setting
from core.util import write_private
from features.audiobookshelf import (ABS_ID_RE, PODS_FRESH, PODS_KEY_FILE, PODS_PROGRESS, PODS_SUFFIXES,
                                     _pods, _pods_lock, _pods_progress_lock, abs_conn, abs_json, abs_open,
                                     pods_text)
from features.files import INLINE_TYPES, locate, places_on


def pods_status():
    """Where Podcasts gets your books from (abs or local), and if it isn't
    Audiobookshelf, why."""
    url, key = abs_conn()
    roots = pods_roots()
    out = {"configured": bool(url and key), "local": [{"kind": k, "path": f"/user/{rel}"} for k, rel, _ in roots],
           "keyHere": PODS_KEY_FILE.is_file()}
    if not url:
        return {**out, "source": "local", "error": "noabs"}
    out["url"] = url
    if not key:
        return {**out, "source": "local", "error": "nokey"}
    try:
        me = abs_json("me", timeout=8)
        out.update(ok=True, source="abs", user=me.get("username") or "", admin=me.get("type") in ("admin", "root"),
                   canDownload=bool((me.get("permissions") or {}).get("download", True)))
    except urllib.error.HTTPError as e:
        out.update(source="local", error="refused" if e.code in (401, 403) else f"abs {e.code}")
    except (OSError, ValueError) as e:
        out.update(source="local", error="unreachable", why=str(e)[:160])
    return out


def pods_connect(token):
    """Tries the key; kept if Audiobookshelf takes it. An empty one: forget it."""
    if not token:
        try:
            PODS_KEY_FILE.unlink()
        except FileNotFoundError:
            pass
        return {"ok": True, "forgot": True}
    url, _ = abs_conn()
    if not url:
        return {"ok": False, "error": "Audiobookshelf isn't among your apps here: install it, or set ABS_URL in the settings file."}
    try:
        me = abs_json("me", timeout=10, token=token)
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": "Audiobookshelf didn't take that key." if e.code in (401, 403) else f"Audiobookshelf said {e.code}."}
    except (OSError, ValueError):
        return {"ok": False, "error": "Audiobookshelf didn't answer. Is it running?"}
    write_private(PODS_KEY_FILE, json.dumps({"token": token}))
    return {"ok": True, "user": me.get("username") or ""}


def pods_roots():
    """(kind, folder as adlerOS writes it under /user, its real folder)."""
    out = []
    for kind, key, default in (("book", "AUDIOBOOKS_DIR", "Media/Audiobooks"), ("podcast", "PODCASTS_DIR", "Media/Podcasts")):
        rel = install_setting(key, default).strip("/")
        if not places_on():
            continue
        _, real = locate(f"/user/{rel}")
        if real and real.is_dir():
            out.append((kind, rel, real))
    return out


def pods_natural(name):
    return [int(p) if p.isdigit() else p.casefold() for p in re.split(r"(\d+)", name)]


def pods_tags(path, st):
    key = str(path)
    got = _pods["tags"].get(key)
    if got and got[0] == st.st_size and got[1] == st.st_mtime:
        return got[2]
    tags = musictags.read_tags(path)
    _pods["tags"][key] = (st.st_size, st.st_mtime, tags)
    return tags


def pods_clean_title(stem):
    """A file's name as a chapter's: without its number in front."""
    return re.sub(r"^\s*\d{1,4}\s*[-._)]\s*", "", stem).strip() or stem


def pods_scan():
    """Every book and podcast in the folders: (items, {id: (folder, files)})."""
    items, files = [], {}
    seen = set()
    for kind, rel, root in pods_roots():
        try:
            entries = sorted(root.iterdir(), key=lambda p: pods_natural(p.name))
        except OSError:
            continue
        for entry in entries:
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                found = [p for p in entry.rglob("*") if p.suffix.lower() in PODS_SUFFIXES and not any(x.startswith(".") for x in p.relative_to(entry).parts)]
            elif entry.suffix.lower() in PODS_SUFFIXES:
                found = [entry]
            else:
                continue
            if not found:
                continue
            listed = []
            for p in found:
                try:
                    st = p.stat()
                except OSError:
                    continue
                listed.append((p, st, pods_tags(p, st)))
            if not listed:
                continue
            item_id = f"{rel}/{entry.name}"
            if item_id in seen:
                continue
            seen.add(item_id)
            genres = [str(t.get("genre") or "").lower() for _, _, t in listed]
            is_pod = kind == "podcast" or sum(g == "podcast" for g in genres) * 2 > len(genres)
            first = listed[0][2]
            albums = {t.get("album") for _, _, t in listed if t.get("album")}
            artists = [t.get("albumArtist") or (t.get("artists") or [None])[0] for _, _, t in listed]
            author = max(set(a for a in artists if a), key=artists.count, default="")
            title = entry.name if entry.is_dir() else (first.get("title") or entry.stem)
            if entry.is_dir() and len(albums) == 1 and not is_pod:
                title = albums.pop() or title
            if is_pod:
                listed.sort(key=lambda x: pods_episode_date(x[0], x[2], x[1]), reverse=True)
            else:
                listed.sort(key=lambda x: (x[2].get("disc") or 1, x[2].get("track") or 99999, pods_natural(str(x[0].relative_to(entry if entry.is_dir() else entry.parent)))))
            cover = any(t.get("cover") for _, _, t in listed) or (entry.is_dir() and any(
                c.stem.lower() in musictags.COVER_NAMES and c.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp") for c in entry.iterdir()))
            items.append({"id": item_id, "kind": "podcast" if is_pod else "book", "title": title, "author": author,
                          "duration": round(sum(t.get("duration") or 0 for _, _, t in listed), 1), "cover": bool(cover),
                          "added": max(st.st_mtime for _, st, _ in listed), "count": len(listed)})
            files[item_id] = (entry, listed)
    return items, files


def pods_episode_date(path, tags, st):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", path.name)
    if m:
        try:
            return calendar.timegm((int(m[1]), int(m[2]), int(m[3]), 12, 0, 0))
        except (ValueError, OverflowError):
            pass
    return st.st_mtime


def pods_local():
    with _pods_lock:
        if _pods["items"] is None or time.time() - _pods["at"] > PODS_FRESH:
            _pods["items"], _pods["files"] = pods_scan()
            _pods["at"] = time.time()
        return _pods["items"], _pods["files"]


def pods_rel(entry, path):
    return str(path.relative_to(entry)) if entry.is_dir() else path.name


def pods_local_episode(item_id, entry, p, st, t):
    return {"id": item_id, "ep": pods_rel(entry, p), "title": t.get("title") or pods_clean_title(p.stem),
            "date": pods_episode_date(p, t, st), "duration": t.get("duration") or 0}


def pods_local_library():
    items, files = pods_local()
    episodes = []
    by_id = {i["id"]: i for i in items}
    for item_id, (entry, listed) in files.items():
        if by_id[item_id]["kind"] != "podcast":
            continue
        for p, st, t in listed[:10]:
            episodes.append({**pods_local_episode(item_id, entry, p, st, t), "show": by_id[item_id]["title"]})
    episodes.sort(key=lambda e: e["date"] or 0, reverse=True)
    return {"items": items, "episodes": episodes[:40], "progress": pods_progress(), "libraries": []}


def pods_local_item(item_id):
    items, files = pods_local()
    item = next((i for i in items if i["id"] == item_id), None)
    if not item:
        return None
    entry, listed = files[item_id]
    out = {**item, "description": "", "narrator": "", "year": ""}
    first = listed[0][2]
    out["year"] = str(first.get("year") or "")[:4]
    if item["kind"] == "book":
        at, chapters = 0.0, []
        for p, _, t in listed:
            d = t.get("duration") or 0
            chapters.append({"title": t.get("title") or pods_clean_title(p.stem), "start": round(at, 2), "end": round(at + d, 2)})
            at += d
        out["chapters"] = chapters
        out["description"] = pods_text(musictags.read_comment(listed[0][0]) or "")
    else:
        eps = []
        for p, st, t in listed:
            e = pods_local_episode(item_id, entry, p, st, t)
            e["description"] = pods_text(musictags.read_comment(p) or "")[:1500] if len(eps) < 150 else ""
            eps.append(e)
        out["episodes"] = eps
    return out


def pods_local_file(item_id, name):
    """The real file of a book's chapter or a podcast's episode, or None."""
    _, files = pods_local()
    if item_id not in files:
        return None
    entry, listed = files[item_id]
    return next((p for p, _, _ in listed if pods_rel(entry, p) == name), None)


def pods_local_play(item_id, ep):
    _, files = pods_local()
    if item_id not in files:
        raise LookupError("no such book")
    entry, listed = files[item_id]
    q = urllib.parse.quote
    track = lambda p, t, start: {"url": f"/api/podcasts/file?id={q(item_id, safe='')}&f={q(pods_rel(entry, p), safe='')}",
                                 "start": round(start, 2), "duration": t.get("duration") or 0, "title": t.get("title") or pods_clean_title(p.stem)}
    if ep:
        found = next(((p, t) for p, _, t in listed if pods_rel(entry, p) == ep), None)
        if not found:
            raise LookupError("no such episode")
        tracks = [track(found[0], found[1], 0)]
        chapters = []
    else:
        tracks, at = [], 0.0
        for p, _, t in listed:
            tracks.append(track(p, t, at))
            at += t.get("duration") or 0
        chapters = [{"title": x["title"], "start": x["start"], "end": round(x["start"] + x["duration"], 2)} for x in tracks]
    progress = pods_progress().get(f"{item_id}|{ep}", {})
    duration = round(sum(x["duration"] for x in tracks), 2)
    current = 0 if progress.get("done") else progress.get("t") or 0
    return {"session": None, "tracks": tracks, "chapters": chapters, "duration": duration, "current": current}


def pods_progress():
    try:
        data = json.loads(PODS_PROGRESS.read_text())
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def pods_progress_set(key, **change):
    with _pods_progress_lock:
        data = pods_progress()
        now = {**data.get(key, {}), **change, "at": time.time()}
        data[key] = now
        write_private(PODS_PROGRESS, json.dumps(data, separators=(",", ":")))
        return now


def pods_cover(item_id, width):
    """(mime, bytes) of a book's or a podcast's picture, or None."""
    if ABS_ID_RE.match(item_id):
        try:
            with abs_open(f"items/{item_id}/cover", {"width": width, "format": "webp"}, timeout=20) as r:
                ctype = (r.headers.get("Content-Type") or "").split(";")[0].strip().lower()
                return (ctype, r.read(8 * 1024 * 1024)) if ctype.startswith("image/") else None
        except (urllib.error.HTTPError, OSError, LookupError):
            return None
    _, files = pods_local()
    if item_id not in files:
        return None
    entry, listed = files[item_id]
    if entry.is_dir():
        try:
            for child in sorted(entry.iterdir()):
                if child.stem.lower() in musictags.COVER_NAMES and child.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                    return INLINE_TYPES[child.suffix.lower()], child.read_bytes()
        except OSError:
            pass
    for p, _, t in listed:
        if t.get("cover"):
            found = musictags.read_cover(p)
            if found:
                return found
    return None
