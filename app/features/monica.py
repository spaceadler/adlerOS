"""Contacts with Monica: its token, people, what you know about them and
your notes, and every change to them."""
import json
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from core.config import DATA
from core.settings import service_url
from core.util import write_private


# Contacts: the people in Monica (a personal CRM), read and written through
# its API with a token made in Monica (Settings, API) and pasted once in
# Contacts; it stays here, the page never sees it. Monica is at MONICA_URL,
# else this machine's address and its port.
CONTACTS_KEY_FILE = DATA / "contacts-monica.json"
CONTACT_ID = re.compile(r"[0-9]{1,12}")


def monica_conn():
    """(url or None, token or None)."""
    try:
        saved = json.loads(CONTACTS_KEY_FILE.read_text())
    except (OSError, ValueError):
        saved = None
    url = service_url("MONICA_URL", "monica")
    token = saved.get("token") if isinstance(saved, dict) else None
    return url, token if isinstance(token, str) and token else None


def monica_json(path, query=None, body=None, method="GET", token=None, timeout=20, form=None):
    """form: (content type, bytes) in place of a JSON body, for a file."""
    url, saved = monica_conn()
    token = token or saved
    if not url or not token:
        raise LookupError("Monica isn't connected")
    full = f"{url}/api/{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    kind, data = form or ("application/json", json.dumps(body).encode() if body is not None else None)
    req = urllib.request.Request(full, method=method, data=data,
                                 headers={"Authorization": f"Bearer {token}", "Accept": "application/json",
                                          **({"Content-Type": kind} if data is not None else {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read()
    finally:
        if method != "GET":
            monica_forget(path.split("/")[0])
    return json.loads(raw) if raw else {}


# Monica answers 60 questions a minute (unless told otherwise), and a person's
# page asks it up to a dozen, so an answer is kept for a short while. A change
# made here drops what it touches; one made on Monica's own pages shows after
# a minute at most.
_kept = {}
_kept_lock = threading.Lock()
_changes = 0  # an answer from before a change isn't kept


def monica_kept(path, query=None, seconds=60, only=lambda got: got):
    key, now = (monica_conn(), path, tuple(sorted((query or {}).items()))), time.monotonic()
    with _kept_lock:
        for k in [k for k, (until, _) in _kept.items() if until <= now]:
            del _kept[k]
        if key in _kept:
            return _kept[key][1]
        before = _changes
    got = only(monica_json(path, query))
    with _kept_lock:
        if _changes == before:
            _kept[key] = (now + seconds, got)
    return got


def monica_forget(kind):
    """After a change to that kind of thing. People themselves are dropped
    with it, and reminders, which Monica makes of dates by itself."""
    global _changes
    with _kept_lock:
        _changes += 1
        for key in list(_kept):
            parts = key[1].split("/")
            if parts[0] == "contacts" and len(parts) == 2 or "reminders" in parts or kind != "contacts" and kind in parts:
                del _kept[key]


def monica_contact(cid):
    """A person as Monica gives them, with how to reach them."""
    return monica_kept(f"contacts/{cid}", {"with": "contactfields"}, 10).get("data") or {}


def monica_notes(cid):
    return [{"id": n.get("id"), "body": n.get("body") or "", "at": (n.get("created_at") or "")[:10]}
            for n in monica_kept(f"contacts/{cid}/notes", {"limit": 100}).get("data") or []]


def monica_error(e):
    if isinstance(e, LookupError):
        return "Monica isn't connected"
    if isinstance(e, urllib.error.HTTPError):
        if e.code in (401, 403):
            return "Monica refused the token (made again, or deleted?)"
        if e.code == 429:
            return "Monica only takes so many questions a minute. Try again in a moment."
        try:
            said = json.loads(e.read() or b"{}")
            msg = said.get("error", {}).get("message") if isinstance(said.get("error"), dict) else said.get("message")
            if isinstance(msg, list):
                msg = " ".join(map(str, msg))
            if msg:
                return f"Monica: {msg}"
        except (OSError, ValueError, AttributeError):
            pass
        return f"Monica said {e.code}"
    return "Monica didn't answer. Is it running?"


def contacts_status():
    url, token = monica_conn()
    out = {"configured": bool(url and token), "url": url}
    if not url:
        return {**out, "error": "nomonica"}
    if not token:
        return {**out, "error": "nokey"}
    try:
        me = monica_json("me", timeout=8).get("data") or {}
        out.update(ok=True, user=" ".join(x for x in (me.get("first_name"), me.get("last_name")) if x))
    except urllib.error.HTTPError as e:
        out["error"] = "refused" if e.code in (401, 403) else f"monica {e.code}"
    except (OSError, ValueError) as e:
        out.update(error="unreachable", why=str(e)[:160])
    return out


def contacts_connect(token):
    """Tries the token; kept if Monica takes it. An empty one: forget it."""
    if not token:
        try:
            CONTACTS_KEY_FILE.unlink()
        except FileNotFoundError:
            pass
        return {"ok": True, "forgot": True}
    url, _ = monica_conn()
    if not url:
        return {"ok": False, "error": "Monica isn't among your apps here: install it from the App Store, or set MONICA_URL in the settings file."}
    try:
        me = monica_json("me", token=token, timeout=10).get("data") or {}
    except (urllib.error.HTTPError, OSError, ValueError) as e:
        return {"ok": False, "error": monica_error(e)}
    write_private(CONTACTS_KEY_FILE, json.dumps({"token": token}))
    return {"ok": True, "user": " ".join(x for x in (me.get("first_name"), me.get("last_name")) if x)}


def contact_card(c):
    """What the list needs of a contact."""
    info = c.get("information") or {}
    avatar = info.get("avatar") or {}
    return {"id": c.get("id"), "name": c.get("complete_name") or " ".join(x for x in (c.get("first_name"), c.get("last_name")) if x) or "?",
            "first": c.get("first_name") or "", "last": c.get("last_name") or "", "nickname": c.get("nickname") or "",
            "initials": c.get("initials") or "", "color": avatar.get("default_avatar_color") or "",
            "starred": bool(c.get("is_starred")), "partial": bool(c.get("is_partial")),
            "job": (info.get("career") or {}).get("job") or "", "company": (info.get("career") or {}).get("company") or ""}


def contacts_list(query="", page=1):
    q = {"limit": 100, "page": page}  # Monica sorts only by date: by name below
    if query:
        q["query"] = query[:100]
    got = monica_json("contacts", q)
    meta = got.get("meta") or {}
    people = sorted((contact_card(c) for c in got.get("data") or [] if not c.get("is_partial")), key=lambda c: c["name"].casefold())
    return {"contacts": people,
            "page": meta.get("current_page", page), "pages": meta.get("last_page", 1), "total": meta.get("total")}


def contact_detail(cid):
    c = monica_contact(cid)
    info = c.get("information") or {}
    birth = ((info.get("dates") or {}).get("birthdate") or {})
    return {**contact_card(c), "description": c.get("description") or "",
            "birthday": {"date": (birth.get("date") or "")[:10], "yearUnknown": bool(birth.get("is_year_unknown")),
                         "ageBased": bool(birth.get("is_age_based"))} if birth.get("date") else None,
            "fields": [{"id": f.get("id"), "value": f.get("content") or f.get("data") or "", "typeId": (f.get("contact_field_type") or {}).get("id"),
                        "type": (f.get("contact_field_type") or {}).get("name") or "",
                        "kind": (f.get("contact_field_type") or {}).get("type") or ""} for f in c.get("contactFields") or c.get("contact_fields") or []],
            "addresses": [", ".join(x for x in (a.get("street"), a.get("city"), a.get("province"), a.get("postal_code"),
                                                (a.get("country") or {}).get("name") if isinstance(a.get("country"), dict) else a.get("country")) if x)
                          for a in c.get("addresses") or []],
            "tags": [t.get("name") for t in c.get("tags") or [] if t.get("name")],
            "notes": monica_notes(cid),
            "url": monica_conn()[0] and f"{monica_conn()[0]}/people/{c.get('hash_id') or cid}"}


def contact_fields_body(body):
    """Monica's contact fields from the page's: names, nickname, description, birthday."""
    first = str(body.get("first") or "").strip()[:50]
    if not first:
        raise ValueError("A first name, at least.")
    about = str(body.get("description") or "").strip()
    if len(about) > 255:
        raise ValueError(f"Monica keeps up to 255 letters about someone, and this is {len(about)}. A note can be longer.")
    out = {"first_name": first, "last_name": str(body.get("last") or "").strip()[:100] or None,
           "nickname": str(body.get("nickname") or "").strip()[:100] or None,
           "description": about or None,
           "is_birthdate_known": False, "is_deceased": False, "is_deceased_date_known": False}
    bday = str(body.get("birthday") or "").strip()
    if bday:
        m = re.fullmatch(r"(?:(\d{4})-)?(\d{2})-(\d{2})", bday)
        if not m:
            raise ValueError("A birthday as YYYY-MM-DD (or MM-DD).")
        out.update(is_birthdate_known=True, birthdate_day=int(m[3]), birthdate_month=int(m[2]),
                   birthdate_year=int(m[1]) if m[1] else None, birthdate_is_age_based=False)
    return out


def contact_update(cid, body):
    """Names, description and birthday, changed. Monica takes them all as one
    and forgets what isn't sent, so what the page doesn't show goes along:
    that they died, a birthday known only by an age, and the yearly reminders."""
    new, was = contact_fields_body(body), monica_json(f"contacts/{cid}").get("data") or {}  # as it is now, not as kept
    dates = (was.get("information") or {}).get("dates") or {}
    birth, died = dates.get("birthdate") or {}, dates.get("deceased_date") or {}
    made = {(r.get("initial_date") or "")[5:10] for r in monica_json(f"contacts/{cid}/reminders", {"limit": 100}).get("data") or [] if not r.get("delible")}
    if new["is_birthdate_known"]:
        if birth.get("is_age_based") and str(body.get("birthday")).strip() == (birth.get("date") or "")[:10]:
            new.update(birthdate_is_age_based=True, birthdate_age=time.localtime().tm_year - int(birth["date"][:4]))
        new["birthdate_add_reminder"] = (birth.get("date") or "-")[5:10] in made
    if was.get("is_dead"):
        new["is_deceased"] = True
        if died.get("date"):
            y, m, d = map(int, died["date"][:10].split("-"))
            new.update(is_deceased_date_known=True, deceased_date_day=d, deceased_date_month=m, deceased_date_year=None if died.get("is_year_unknown") else y,
                       deceased_date_add_reminder=died["date"][5:10] in made)
    return monica_json(f"contacts/{cid}", body=new, method="PUT")


def contacts_write(what, body):
    cid = str(body.get("id") or "")
    if what in ("update", "delete", "field-add", "note-add") and not CONTACT_ID.fullmatch(cid):
        raise ValueError("no such contact")
    if what == "create":
        made = monica_json("contacts", body=contact_fields_body(body), method="POST").get("data") or {}
        return {"ok": True, "id": made.get("id")}
    if what == "update":
        contact_update(cid, body)
        return {"ok": True, "id": int(cid)}
    if what == "delete":
        monica_json(f"contacts/{cid}", method="DELETE")
        return {"ok": True}
    if what == "field-add":
        kind = str(body.get("kind") or "")
        value = str(body.get("value") or "").strip()[:255]
        if not value:
            raise ValueError("Nothing to add.")
        types = monica_json("contactfieldtypes", {"limit": 100}).get("data") or []
        t = next((t for t in types if (t.get("type") or "").lower() == kind or (t.get("name") or "").lower() == kind), None)
        if not t:
            raise ValueError(f"Monica has no field for {kind}.")
        monica_json("contactfields", body={"contact_field_type_id": t["id"], "contact_id": int(cid), "data": value}, method="POST")
        return {"ok": True}
    if what in ("field-delete", "note-delete"):
        fid = str(body.get("fieldId") or body.get("noteId") or "")
        if not CONTACT_ID.fullmatch(fid):
            raise ValueError("no such field")
        monica_json(f"{'contactfields' if what == 'field-delete' else 'notes'}/{fid}", method="DELETE")
        return {"ok": True}
    if what == "note-add":
        text = str(body.get("body") or "").strip()[:20000]
        if not text:
            raise ValueError("An empty note.")
        monica_json("notes", body={"body": text, "contact_id": int(cid), "is_favorited": False}, method="POST")
        return {"ok": True}
    raise ValueError("unknown")
