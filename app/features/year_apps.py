"""What more apps have of a year, for Your Year: what you ticked off in your
notes, films and series, books you finished, articles you read, mail,
documents and voice memos. Each is asked for its own counts; of a message
only who it was to is read, never what it says."""
import datetime as dt
import posixpath
import re
import urllib.error
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor

from features import mail as post
from features import news_local
from features.audiobookshelf import abs_conn, abs_item, abs_json
from features.books import book_names, books_state
from features.documents import paperless_json
from features.files import locate
from features.news import ask, news_alone, news_on
from features.notes import CODE, TICK, note_facts, vault_list, vault_walk
from features.ready import MEMOS
from features.videos import jf_json, jf_user

TOP, WRITTEN = 5, 1500  # WRITTEN: of your messages, how many are looked at for who they were to
READ = 0.98  # of an ebook: finished
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
ON_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def top(counts, n=TOP):
    return [[k, v] for k, v in sorted(counts.items(), key=lambda x: (-x[1], str(x[0]))) if v and k][:n]


def by_month(days):
    count = Counter(int(d[5:7]) for d in days)
    return [count[m] for m in range(1, 13)]


def ticked(first, last):
    """[(day, what)]: what's ticked in your notes, on the day it says ("(closed
    2026-12-30)", "✅ 2026-12-30"; the last date in it), else the day the note
    is named by. The same thing in several notes counts once."""
    found = {}
    for vault in vault_list():
        for rel, real in vault_walk(locate(vault)[1])[1]:
            if not rel.lower().endswith(".md"):
                continue
            try:
                facts, text = note_facts(real, real.stat())
            except OSError:
                continue
            if not (facts.get("ticks") or [0])[0]:
                continue
            named = re.match(r"\d{4}-\d{2}-\d{2}", real.name)
            for m in TICK.finditer(CODE.sub(" ", text)):
                said = ON_DAY.findall(m[2])
                day = said[-1] if said else named[0] if named else ""
                what = re.sub(r"\s*(\([^()]*\d{4}-\d{2}-\d{2}[^()]*\)|[✅📅⏳🛫➕]\ufe0f?\s*\d{4}-\d{2}-\d{2})", "", m[2])
                what = re.sub(r"!?\[\[(?:[^\]|]*\|)?([^\]]*)\]\]|!?\[([^\]]*)\]\([^)]*\)", lambda x: x[1] or x[2] or "", what)
                what = re.sub(r"\*\*|__|`|~~", "", what).strip()
                if m[1] != " " and what and first <= day <= last:
                    found.setdefault(what.casefold(), (day, what[:200]))
    return sorted(found.values())


def notes(first, last, viewer):
    done = ticked(first, last)
    if not done:
        return None
    eras = defaultdict(list)
    for day, what in done:
        eras[int(day[5:7])].append(what)
    return {"total": len(done), "months": by_month(d for d, _ in done), "busiest": top(Counter(d for d, _ in done), 1)[0], "eras": {m: {"total": len(x), "some": x[-3:]} for m, x in eras.items()}}


def videos(first, last, viewer):
    got = jf_json("/Items", {"userId": jf_user(), "recursive": "true", "includeItemTypes": "Movie,Episode", "filters": "IsPlayed", "sortBy": "DatePlayed", "sortOrder": "Descending", "limit": 5000}).get("Items") or []
    films, series, eras, seconds = [], Counter(), defaultdict(list), 0
    for i in got:
        at = str((i.get("UserData") or {}).get("LastPlayedDate") or "")
        try:
            day = dt.datetime.fromisoformat(re.sub(r"\.\d+", "", at).replace("Z", "+00:00")).astimezone(viewer).date().isoformat()
        except ValueError:
            continue
        if not first <= day <= last:
            continue
        seconds += int((i.get("RunTimeTicks") or 0) / 1e7)
        if i.get("Type") == "Episode":
            series[i.get("SeriesName") or ""] += 1
        else:
            films.append([day, i.get("Name") or ""])
        eras[int(day[5:7])].append(i.get("SeriesName") or i.get("Name") or "")
    if not films and not series:
        return None
    return {"films": len(films), "episodes": series.total(), "seconds": seconds, "some": [n for _, n in sorted(films)[-TOP:]], "series": top(series), "eras": {m: {"some": list(dict.fromkeys(x))[:3]} for m, x in eras.items()}}


def books(first, last, viewer):
    """The books and audiobooks you finished, the first one first."""
    found, day_of = {}, lambda at: dt.datetime.fromtimestamp(at, viewer).date().isoformat()
    for book_id, seen in books_state().items():
        if (seen.get("pct") or 0) >= READ and seen.get("at"):
            title, by = book_names(posixpath.splitext(posixpath.basename(book_id))[0])
            found[title.casefold()] = (day_of(seen["at"]), title, by)
    if all(abs_conn()):
        for p in abs_json("me").get("mediaProgress") or []:
            if not p.get("isFinished") or not p.get("finishedAt") or p.get("episodeId") or not first <= day_of(p["finishedAt"] / 1000) <= last:
                continue
            try:
                b = abs_item(p["libraryItemId"])
            except urllib.error.HTTPError:
                continue  # not in the library any more
            found[b["title"].casefold()] = (day_of(p["finishedAt"] / 1000), b["title"], b["author"])
    done = sorted(b for b in found.values() if first <= b[0] <= last)
    eras = defaultdict(list)
    for day, title, _ in done:
        eras[int(day[5:7])].append(title)
    return {"total": len(done), "books": [[t, by, d] for d, t, by in done[-8:]], "eras": {m: {"some": x[:3]} for m, x in eras.items()}} if done else None


def news(first, last, viewer):
    """The articles marked read, and the feeds you read most of."""
    if not news_on():
        raise LookupError("not set up")
    if news_alone():
        rows = news_local.sql("SELECT feed, COUNT(*) n FROM entry WHERE read=1 AND substr(at, 1, 10) BETWEEN ? AND ? GROUP BY feed", first, last)
        names = {i: f["title"] for i, f in news_local.followed()[0].items()}
        count = Counter({names.get(r["feed"], ""): r["n"] for r in rows})
        return {"total": count.total(), "feeds": top(count)} if count else None
    after, before = (int(dt.datetime.combine(dt.date.fromisoformat(d) + dt.timedelta(days=n), dt.time(), viewer).timestamp()) for d, n in ((first, 0), (last, 1)))
    query = {"status": "read", "limit": 1, "changed_after": after, "changed_before": before}
    total = ask("GET", "/entries", query=query).get("total") or 0
    if not total:
        return None
    feeds = (ask("GET", "/feeds") or [])[:100]
    with ThreadPoolExecutor(max_workers=4) as pool:
        each = pool.map(lambda f: (f.get("title") or "", ask("GET", f"/feeds/{f['id']}/entries", query=query).get("total") or 0), feeds)
    return {"total": total, "feeds": top(dict(each))}


def one_mailbox(account_id, first, last):
    """(received, written, who to) of an account."""
    a, b = dt.date.fromisoformat(first), dt.date.fromisoformat(last) + dt.timedelta(days=1)
    said = [f"{d.day}-{MONTHS[d.month - 1]}-{d.year}" for d in (a, b)]

    def work(box):
        found = post.folders_in(post.good(box.conn.list(), "list the folders"))
        everything = next((f for f in found if f["kind"] == "all"), None)  # Gmail's: each message once, yours too
        got = sent = 0
        people = Counter()
        for f in found[:40]:
            if not (f["kind"] == "sent" or f is everything or (not everything and f["kind"] in ("inbox", "archive", ""))):
                continue
            post.choose(box, f["id"])
            uids = (post.good(box.conn.uid("SEARCH", "UNDELETED", "SENTSINCE", said[0], "SENTBEFORE", said[1]), "search")[0] or b"").split()
            if f["kind"] != "sent":
                got += len(uids)
                continue
            sent += len(uids)
            if uids:
                data = post.good(box.conn.uid("FETCH", b",".join(uids[-WRITTEN:]).decode(), "(UID FLAGS BODY.PEEK[HEADER.FIELDS (TO DATE)])"), "read the list")
                for m in post.fetched(data):
                    facts = post.listed(*m)
                    people.update({(p.get("email") or "").lower(): p.get("name") or "" for p in (facts or {}).get("to") or []}.keys())
        return (max(0, got - sent) if everything else got), sent, people
    return post.with_box(account_id, work)


def mail(first, last, viewer):
    every = post.accounts()
    if not every:
        raise LookupError("not set up")
    with ThreadPoolExecutor(max_workers=3) as pool:
        asked = [pool.submit(one_mailbox, a["id"], first, last) for a in every]
    got, sent, people, failed = 0, 0, Counter(), None
    for one in asked:
        try:
            g, s, who = one.result()
        except (post.MailError, OSError) as e:
            failed = e
            continue
        got, sent = got + g, sent + s
        people.update(who)
    if failed and not got and not sent:
        raise OSError(str(failed))
    mine = {a["email"].lower() for a in every}
    try:
        from features.carddav import carddav_state
        names = {str(m.get("value") if isinstance(m, dict) else m).lower(): c["name"] for c in carddav_state()[1] for m in c.get("emails") or []}
    except (LookupError, OSError):
        names = {}
    to = Counter()
    for address, n in people.items():
        if address and address not in mine:
            to[names.get(address, address)] += n
    return {"got": got, "sent": sent, "to": top(to)} if got or sent else None


def documents(first, last, viewer):
    """What Paperless took in, and the memos you said."""
    added, who = [], Counter()
    try:
        names, page = {c["id"]: c["name"] for c in paperless_json("correspondents/", {"page_size": 500}).get("results") or []}, 1
        while page and page <= 20:
            got = paperless_json("documents/", {"page": page, "page_size": 250, "added__date__gte": first, "added__date__lte": last, "fields": "id,added,correspondent"})
            for d in got.get("results") or []:
                added.append(str(d.get("added") or "")[:10])
                who[names.get(d.get("correspondent"), "")] += 1
            page = page + 1 if got.get("next") else 0
    except LookupError:
        pass
    real = locate(MEMOS)[1]
    memos = [f for f in real.rglob("*") if f.is_file() and not any(p.startswith(".") for p in f.relative_to(real).parts) and f.suffix.lower() in (".m4a", ".mp3", ".ogg", ".opus", ".webm", ".wav", ".flac")
             and first <= dt.datetime.fromtimestamp(f.stat().st_mtime, viewer).date().isoformat() <= last] if real and real.is_dir() else []
    return {"total": len(added), "months": by_month(d for d in added if len(d) == 10), "from": top(who), "memos": len(memos)} if added or memos else None


APPS = {"notes": notes, "videos": videos, "books": books, "news": news, "mail": mail, "documents": documents}
