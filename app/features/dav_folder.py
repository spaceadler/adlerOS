"""Calendars and contacts without a server: folders of plain files, asked as
if one were there, so Calendar and Contacts are the same either way.

Calendars (CALENDARS_DIR) has a folder a calendar, an .ics an event, as
Radicale and vdirsyncer keep them, with the name and color in files called
displayname and color. An .ics straight in it is a calendar too: what other
apps export. Contacts (CONTACTS_DIR) has the .vcf files, one person in each or
many. A file with many is changed only where you changed something."""
import hashlib
import os
import re
import secrets
import shutil
import threading
import urllib.error
import urllib.parse

import ical
from core.settings import install_setting
from features.files import locate, places_on

HOST = "http://folder.invalid"  # never asked for: a name that can't exist
LOGIN = ("folder", "folder")
CALENDARS, CONTACTS = "calendars", "contacts"
WHERE = {CALENDARS: ("CALENDARS_DIR", "Calendars", ".ics"), CONTACTS: ("CONTACTS_DIR", "Contacts", ".vcf")}
COLORS = ("#4c9aff", "#34c759", "#ff9f0a", "#af52de", "#ff375f", "#30b0c7", "#ffd60a", "#a2845e")
FILE_LIMIT = 20 * 1024 * 1024
CARD = re.compile(r"^BEGIN:VCARD[ \t]*\r?\n.*?^END:VCARD[ \t]*(?:\r?\n|\Z)", re.S | re.M | re.I)
_lock = threading.RLock()


def shown(kind):
    """Its folder, as My Computer says it."""
    key, default, _ = WHERE[kind]
    return "/user/" + install_setting(key, default).strip("/")


def root(kind):
    """The real folder, there or not yet; None without a storage."""
    return locate(shown(kind), must_exist=False)[1] if places_on() else None


def there(kind):
    top = root(kind)
    return bool(top and top.is_dir())


def is_folder(url):
    return str(url or "").startswith(HOST)


def stop(url, code, why):
    raise urllib.error.HTTPError(url, code, why, None, None)


# ------------------------------------------------------------- the files

def quote(name):
    return urllib.parse.quote(name, safe="")


def listed(folder, suffix):
    try:
        return sorted((f for f in folder.iterdir() if not f.name.startswith(".") and f.suffix.lower() == suffix and f.is_file() and not f.is_symlink()),
                      key=lambda f: f.name.casefold())
    except OSError:
        return []


def read(file):
    if file.stat().st_size > FILE_LIMIT:
        raise ValueError(f"{file.name} is too big")
    return file.read_bytes().decode("utf-8-sig")


def write(file, text):
    file.parent.mkdir(parents=True, exist_ok=True)
    tmp = file.with_name(f".{file.name}.{secrets.token_hex(4)}.tmp")
    try:
        with open(tmp, "x", encoding="utf-8", newline="") as f:
            f.write(text)
        if file.exists():
            shutil.copymode(file, tmp)
        os.replace(tmp, file)
    finally:
        tmp.unlink(missing_ok=True)


def key_of(uid):
    """A UID as a file's name."""
    name = uid.split("@")[0]
    return name if re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{7,99}", name) else hashlib.sha1(uid.encode()).hexdigest()


def uid_of(comp):
    return ical.prop(comp, "UID")[1] or ""


def events_apart(text):
    """{uid: its item} of an .ics: the event, its changed days, the zones."""
    out = {}
    for vcal in ical.parse(text):
        if vcal["name"] != "VCALENDAR":
            continue
        zones = [c for c in vcal["children"] if c["name"] == "VTIMEZONE"]
        for comp in vcal["children"]:
            if comp["name"] == "VEVENT":
                mine = out.setdefault(uid_of(comp), {**vcal, "children": list(zones)})
                mine["children"].append(comp)
    return {uid: ical.serialize([vcal]) for uid, vcal in out.items()}


def card_uid(text):
    """A card's UID; one without is told by all that's in it."""
    m = re.search(r"^(?:[\w-]+\.)?UID(?:;[^:\r\n]*)?:(.*(?:\r?\n[ \t].*)*)", text, re.M | re.I)
    return re.sub(r"\r?\n[ \t]", "", m[1]).strip() if m and m[1].strip() else hashlib.sha1(text.encode()).hexdigest()


def cards_apart(text):
    return {card_uid(m[0]): m[0] for m in CARD.finditer(text)}


def apart(file):
    """{the item's key: (uid, its text)} of a file with any number of them."""
    split = events_apart if file.suffix.lower() == ".ics" else cards_apart
    out = {}
    for uid, text in split(read(file)).items():
        key = key_of(uid)
        out[key if key not in out else hashlib.sha1(uid.encode()).hexdigest()] = (uid, text)
    return out


def one_changed(file, uid, text):
    """The file's text with that item as given: changed, added, or (None) gone."""
    whole = read(file)
    if file.suffix.lower() == ".vcf":
        found = next((m for m in CARD.finditer(whole) if card_uid(m[0]) == uid), None)
        new = text or ""
        if found:
            return whole[:found.start()] + new + whole[found.end():]
        return whole + ("" if not whole or whole.endswith("\n") else "\r\n") + new
    calendars = ical.parse(whole)
    first = next((c for c in calendars if c["name"] == "VCALENDAR"), None)
    if first is None:
        raise ValueError(f"{file.name} isn't a calendar")
    for vcal in calendars:
        vcal["children"] = [c for c in vcal["children"] if not (c["name"] == "VEVENT" and uid_of(c) == uid)]
    for vcal in ical.parse(text or ""):
        have = {ical.prop(c, "TZID")[1] for c in first["children"] if c["name"] == "VTIMEZONE"}
        first["children"][:0] = [c for c in vcal["children"] if c["name"] == "VTIMEZONE" and ical.prop(c, "TZID")[1] not in have]
        first["children"] += [c for c in vcal["children"] if c["name"] == "VEVENT"]
    return ical.serialize(calendars)


# --------------------------------------------------- what's asked of a server

def files_in(place, suffix):
    return [place] if place.is_file() else listed(place, suffix)


def tag(files, extra=""):
    marks = [extra]
    for f in files:
        try:
            st = f.stat()
            marks.append(f"{f.name} {st.st_size} {st.st_mtime_ns}")
        except OSError:
            continue
    return hashlib.sha1("\n".join(marks).encode()).hexdigest()


def note(folder, name):
    try:
        return (folder / name).read_text(errors="replace")[:200].strip()
    except OSError:
        return ""


def calendars(last):
    """As caldav_calendars gives them. last: the name of the one that never
    is your first (Birthdays). Without any there's one, made with its first event."""
    top = root(CALENDARS)
    try:
        found = sorted((p for p in top.iterdir() if not p.name.startswith(".") and not p.is_symlink()
                        and (p.is_dir() or p.is_file() and p.suffix.lower() == ".ics")), key=lambda p: p.name.casefold()) if top else []
    except OSError:
        found = []
    if not any(p.name != last for p in found) and top:
        found.insert(0, top / "Personal")
    out = []
    for i, p in enumerate(sorted(found, key=lambda p: p.name == last)):
        href = f"{HOST}/{CALENDARS}/{quote(p.name)}/"
        color = note(p, "color")
        out.append({"id": hashlib.sha1(href.encode()).hexdigest()[:12], "href": href, "order": i,
                    "name": note(p, "displayname") or (p.stem if p.is_file() else p.name),
                    "color": color if re.fullmatch(r"#[0-9a-fA-F]{3,8}", color) else COLORS[i % len(COLORS)], "tag": tag(files_in(p, ".ics"))})
    return out


def books():
    top = root(CONTACTS)
    return [{"href": f"{HOST}/{CONTACTS}/", "name": top.name if top else "Contacts", "tag": tag(listed(top, ".vcf") if top else [])}]


def place_of(url):
    """(the calendar or the address book, the rest of the address's names)."""
    path = urllib.parse.urlsplit(url).path
    names = [urllib.parse.unquote(n) for n in path.strip("/").split("/")]
    if any(n.startswith(".") or "/" in n or "\0" in n or not n for n in names) or names[0] not in WHERE:
        stop(url, 404, "no such address")
    top = root(names[0])
    if top is None:
        raise OSError("no storage")
    rest = names[1:]
    if names[0] == CALENDARS:
        if not rest:
            stop(url, 404, "no such calendar")
        top, rest = top / rest[0], rest[1:]
        if top.is_symlink():
            stop(url, 404, "no such calendar")
    return top, rest, WHERE[names[0]][2]


def items(url):
    """[(path, etag, text)] of a calendar or the address book."""
    top, _, suffix = place_of(url)
    base = urllib.parse.urlsplit(url).path.rstrip("/")
    out = []
    with _lock:
        for f in files_in(top, suffix):
            try:
                found = apart(f)
            except (OSError, ValueError, IndexError, KeyError):
                continue  # one that isn't what it says doesn't hide the rest
            whole = f != top and len(found) == 1
            for key, (_, text) in found.items():
                path = f"{base}/{quote(f.name)}" if whole else f"{base}/{quote(key)}{suffix}" if f == top else f"{base}/{quote(f.name)}/{quote(key)}{suffix}"
                out.append((path, etag_of(text), text))
    return out


def etag_of(text):
    return f'"{hashlib.sha1(text.encode()).hexdigest()}"'


def find(url):
    """(its file, there or not; its uid; its text, None if it isn't there;
    whether it shares its file)."""
    top, rest, suffix = place_of(url)
    if not rest or len(rest) > 2 or not rest[-1].lower().endswith(suffix):
        stop(url, 404, "no such item")
    file = top if top.is_file() else top / rest[0]
    if file.is_symlink() or len(rest) == 2 and (top.is_file() or not file.is_file()):
        stop(url, 404, "no such item")
    if not file.exists():
        return file, None, None, False
    found = apart(file)
    if len(rest) == 1 and file != top:
        if len(found) != 1:
            stop(url, 409, "that file has changed")
        uid, text = next(iter(found.values()))
        return file, uid, text, False
    uid, text = found.get(rest[-1][:-len(suffix)], (None, None))
    return file, uid, text, True


def ask(method, url, body=None, headers=None):
    """dav_raw's answer, from the folder."""
    given = {k.lower(): v for k, v in (headers or {}).items()}
    with _lock:
        try:
            return answer(method, url, body.decode() if isinstance(body, bytes) else body, given)
        except ValueError as e:
            stop(url, 409, str(e))


def answer(method, url, body, given):
    if method == "MKCALENDAR":
        top, _, _ = place_of(url)
        top.mkdir(parents=True, exist_ok=True)
        for name, element in (("displayname", "displayname"), ("color", "calendar-color")):
            m = re.search(rf"<(?:\w+:)?{element}>([^<]*)<", body or "")
            if m:
                write(top / name, m[1] + "\n")
        return 201, {}, b""
    top, rest, _ = place_of(url)
    if method == "DELETE" and not rest:  # an empty calendar only
        for name in ("displayname", "color"):
            if top.is_dir() and not listed(top, ".ics"):
                (top / name).unlink(missing_ok=True)
        try:
            top.rmdir()
        except OSError:
            pass
        return 204, {}, b""
    file, uid, text, shares = find(url)
    if method == "GET":
        if text is None:
            stop(url, 404, "gone")
        return 200, {"ETag": etag_of(text)}, text.encode()
    if "if-match" in given and (text is None or given["if-match"] != etag_of(text)) or given.get("if-none-match") == "*" and text is not None:
        stop(url, 412, "it changed meanwhile")
    if method == "PUT":
        if shares and uid and file.suffix.lower() == ".vcf" and not re.search(r"^(?:[\w-]+\.)?UID[;:]", body, re.M | re.I):
            body = re.sub(r"^END:VCARD", lambda _: f"UID:{uid}\r\nEND:VCARD", body, count=1, flags=re.M | re.I)  # told by it from now on
        if shares:
            parts = cards_apart(body) if file.suffix.lower() == ".vcf" else events_apart(body)
            write(file, one_changed(file, uid if uid is not None else next(iter(parts)), body))
        else:
            write(file, body)
        return 201, {}, b""
    if method == "DELETE":
        if text is None:
            stop(url, 404, "gone")
        if shares:
            write(file, one_changed(file, uid, None))
        else:
            file.unlink()
        return 204, {}, b""
    stop(url, 405, "not here")
