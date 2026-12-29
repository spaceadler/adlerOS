"""CalDAV: your calendar server, its calendars and their events, asked
the way CalDAV asks (PROPFIND, REPORT), and kept half a minute."""
import base64
import hashlib
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ElementTree

import ical

from core.config import HOMELAB_MODE
from core.settings import install_setting
from features import dav_folder
from features.apps import installed_apps


# Calendar: your calendars as your CalDAV server has them (Radicale, in a
# homelab), read and written: CALDAV_USER and CALDAV_PASSWORD, at CALDAV_URL, else
# Radicale at this machine's Tailscale address and its port. Found the way
# CalDAV says (the address's principal, its calendar home, the calendars in
# it); each calendar's events kept until its ctag (or sync token) changes,
# looked at again at most every CALDAV_FRESH seconds. The page never sees
# the password; it asks for days, in its own time zone, and gets each
# repeat worked out (ical.py). A change (calendar_write) is made to the
# item as the server has it now, sent only if nobody changed it meanwhile
# (If-Match), everything in it you didn't change kept as it was.
# Without a server, the calendars are a folder's (dav_folder.py).
DAV = {"d": "DAV:", "c": "urn:ietf:params:xml:ns:caldav", "cs": "http://calendarserver.org/ns/", "i": "http://apple.com/ns/ical/"}
CALDAV_FRESH = 30
BIRTHDAYS = "adleros-birthdays"  # the calendar birthdays.py keeps, by its address
CALDAV_MAX_DAYS = 430
_caldav = {"key": None, "home": None, "calendars": None, "at": 0, "events": {}}
_caldav_lock = threading.Lock()


def caldav():
    """(url, (user, password)): the server, or the folder that stands in for
    one; (url or None, None) with neither."""
    url, login = caldav_server()
    if not (url and login) and dav_folder.root(dav_folder.CALENDARS):
        return dav_folder.HOST, dav_folder.LOGIN
    return url, login


def caldav_server():
    """(url, (user, password)), or (url or None, None) without a login."""
    url = install_setting("CALDAV_URL").rstrip("/")
    if not url:
        host = install_setting("TS_IP") if HOMELAB_MODE else install_setting("ADLEROS_HOST")
        app = next((a for a in installed_apps() if a["id"] == "radicale"), None)
        url = f"http://{host}:{app['port']}" if host and app and app.get("port") else None
    user, password = install_setting("CALDAV_USER"), install_setting("CALDAV_PASSWORD")
    return url, ((user, password) if user and password else None)


def dav(method, url, login, body=None, depth=None, timeout=20):
    """(the URL it answered at, its body). Redirects followed here (urllib
    won't, for PROPFIND), only on the same server: the login goes nowhere else."""
    headers = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode(),
               "Content-Type": "application/xml; charset=utf-8"}
    if depth is not None:
        headers["Depth"] = depth
    origin = urllib.parse.urlsplit(url)
    for _ in range(5):
        request = urllib.request.Request(url, data=body.encode() if body else None, method=method, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as r:
                return r.geturl(), r.read(20 * 1024 * 1024)
        except urllib.error.HTTPError as e:
            target = e.headers.get("Location") if e.code in (301, 302, 303, 307, 308) else None
            if not target:
                raise
            nxt = urllib.parse.urlsplit(urllib.parse.urljoin(url, target))
            if nxt.hostname != origin.hostname or nxt.scheme not in (origin.scheme, "https"):
                raise
            url = nxt.geturl()
    raise OSError("too many redirects")


def dav_responses(data):
    """A multistatus: [(href, {tag: element})], each response's found props."""
    out = []
    for response in ElementTree.fromstring(data).findall("d:response", DAV):
        href = response.findtext("d:href", "", DAV).strip()
        found = {}
        for stat in response.findall("d:propstat", DAV):
            if " 200" not in (stat.findtext("d:status", "", DAV) or " 200"):
                continue
            for p in stat.find("d:prop", DAV) if stat.find("d:prop", DAV) is not None else []:
                found[p.tag] = p
        out.append((href, found))
    return out


def dav_href(element):
    return (element.findtext("d:href", "", DAV) if element is not None else "").strip()


def caldav_home(url, login):
    """Its calendar home: the principal's, found from the address (or from
    /.well-known/caldav, if the address isn't the server's DAV root)."""
    if dav_folder.is_folder(url):
        return f"{dav_folder.HOST}/{dav_folder.CALENDARS}/"
    ask = ('<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop>'
           '<d:current-user-principal/><c:calendar-home-set/></d:prop></d:propfind>')
    for start in (url + "/", urllib.parse.urljoin(url + "/", "/.well-known/caldav")):
        try:
            at, data = dav("PROPFIND", start, login, ask, "0")
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise
            continue
        found = (dav_responses(data) or [("", {})])[0][1]
        home = dav_href(found.get(f"{{{DAV['c']}}}calendar-home-set"))
        if home:
            return urllib.parse.urljoin(at, home)
        principal = dav_href(found.get(f"{{{DAV['d']}}}current-user-principal"))
        if principal:
            at, data = dav("PROPFIND", urllib.parse.urljoin(at, principal), login, ask, "0")
            home = dav_href((dav_responses(data) or [("", {})])[0][1].get(f"{{{DAV['c']}}}calendar-home-set"))
            if home:
                return urllib.parse.urljoin(at, home)
    raise LookupError("no calendars there")


def caldav_calendars(home, login):
    """The calendars in a home that hold events: [{id, href, name, color, tag}]."""
    if dav_folder.is_folder(home):
        return dav_folder.calendars(BIRTHDAYS)
    ask = ('<d:propfind xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav" xmlns:cs="http://calendarserver.org/ns/" '
           'xmlns:i="http://apple.com/ns/ical/"><d:prop><d:resourcetype/><d:displayname/><i:calendar-color/><i:calendar-order/>'
           '<c:supported-calendar-component-set/><cs:getctag/><d:sync-token/></d:prop></d:propfind>')
    at, data = dav("PROPFIND", home, login, ask, "1")
    out = []
    for href, found in dav_responses(data):
        kind = found.get(f"{{{DAV['d']}}}resourcetype")
        if kind is None or kind.find("c:calendar", DAV) is None:
            continue
        comps = found.get(f"{{{DAV['c']}}}supported-calendar-component-set")
        if comps is not None and len(comps) and not any(c.get("name", "").upper() == "VEVENT" for c in comps):
            continue  # tasks only (or journal): not Calendar's
        full = urllib.parse.urljoin(at, href)
        color = (found.get(f"{{{DAV['i']}}}calendar-color").text or "").strip() if f"{{{DAV['i']}}}calendar-color" in found else ""
        name = (found[f"{{{DAV['d']}}}displayname"].text or "").strip() if f"{{{DAV['d']}}}displayname" in found else ""
        tag = "".join((found[k].text or "") for k in (f"{{{DAV['cs']}}}getctag", f"{{{DAV['d']}}}sync-token") if k in found)
        order = (found[f"{{{DAV['i']}}}calendar-order"].text or "").strip() if f"{{{DAV['i']}}}calendar-order" in found else ""
        out.append({"id": hashlib.sha1(full.encode()).hexdigest()[:12], "href": full,
                    "name": name or urllib.parse.unquote(href.rstrip("/").rsplit("/", 1)[-1]),
                    "color": color if re.fullmatch(r"#[0-9a-fA-F]{3,8}", color) else "", "tag": tag,
                    "order": int(order) if order.lstrip("-").isdigit() else 10 ** 6})
    # In the order your calendar apps put them (calendar-order), else by name.
    # Birthdays last: a new event goes into the first one.
    return sorted(out, key=lambda c: (c["href"].rstrip("/").endswith(f"/{BIRTHDAYS}"), c["order"], c["name"].lower()))


def caldav_events(cal, login):
    """A calendar's items, from one REPORT: [{path, etag, events}], each
    event read (ical.events) and knowing its item's path."""
    items = []
    if dav_folder.is_folder(cal["href"]):
        for path, _, text in dav_folder.items(cal["href"]):
            try:
                items.append(caldav_item(path, text))
            except (ValueError, IndexError, KeyError, TypeError):
                continue
        return items
    ask = ('<c:calendar-query xmlns:d="DAV:" xmlns:c="urn:ietf:params:xml:ns:caldav"><d:prop><d:getetag/><c:calendar-data/>'
           '</d:prop><c:filter><c:comp-filter name="VCALENDAR"><c:comp-filter name="VEVENT"/></c:comp-filter></c:filter></c:calendar-query>')
    at, data = dav("REPORT", cal["href"], login, ask, "1", timeout=60)
    for href, found in dav_responses(data):
        item = found.get(f"{{{DAV['c']}}}calendar-data")
        if item is None or not item.text:
            continue
        items.append(caldav_item(urllib.parse.urlsplit(urllib.parse.urljoin(at, href)).path, item.text))
    return items


def caldav_item(path, text):
    events = []
    for vcal in ical.parse(text):
        if vcal["name"] == "VCALENDAR":
            events += [{**e, "href": path} for e in ical.events(vcal)]
    return {"path": path, "events": events}


def calendar_state():
    """The calendars, their events up to date (asked again after
    CALDAV_FRESH seconds; a calendar's events only when its tag moved)."""
    url, login = caldav()
    if not url or not login:
        raise LookupError("not set up")
    with _caldav_lock:
        key = (url, login)
        if _caldav["key"] != key:
            _caldav.update(key=key, home=None, calendars=None, at=0, events={})
        if _caldav["calendars"] is None or time.time() - _caldav["at"] > CALDAV_FRESH:
            if not _caldav["home"]:
                _caldav["home"] = caldav_home(url, login)
            calendars = caldav_calendars(_caldav["home"], login)
            kept = {}
            for cal in calendars:
                old = _caldav["events"].get(cal["href"])
                kept[cal["href"]] = old if old and old[0] == cal["tag"] and cal["tag"] else (cal["tag"], caldav_events(cal, login))
            _caldav.update(calendars=calendars, events=kept, at=time.time())
        return _caldav["calendars"], _caldav["events"]


# Writing: one item (an .ics: an event, its moved or changed occurrences)
# fetched as it is now, changed, and put back if it hasn't changed since.
def dav_raw(method, url, login, body=None, headers=None, timeout=30):
    """(status, headers, body) of one request; an HTTPError as it comes."""
    if dav_folder.is_folder(url):
        return dav_folder.ask(method, url, body, headers)
    h = {"Authorization": "Basic " + base64.b64encode(f"{login[0]}:{login[1]}".encode()).decode(), **(headers or {})}
    request = urllib.request.Request(url, data=body.encode() if isinstance(body, str) else body, method=method, headers=h)
    with urllib.request.urlopen(request, timeout=timeout) as r:
        return r.status, r.headers, r.read(5 * 1024 * 1024)
