"""Code: Gitea's repositories, issues, what happened lately and notifications."""
import datetime as dt
import json
import urllib.error

import ical
from core.config import ICON_CSP
from features import gitea
from web.router import get, post


def answered(req, find):
    try:
        return req.send_json(200, find())
    except LookupError as e:
        return req.send_json(409, {"error": "Gitea isn't connected."}) if not isinstance(e, (KeyError, IndexError)) else req.send_json(502, {"error": "Gitea answered something else than expected."})
    except urllib.error.HTTPError as e:
        said = {401: "Gitea refused the token.", 403: "The token isn't allowed to do that. Make one with more permissions in Gitea.", 404: "It isn't in Gitea, or the token can't see it.", 410: "That's turned off in this repository.", 423: "It's locked, or the repository is archived."}
        return req.send_json(404 if e.code == 404 else 502, {"error": said.get(e.code, f"Gitea said {e.code}.")})
    except OSError:
        return req.send_json(502, {"error": "Gitea didn't answer."})
    except (ValueError, TypeError) as e:
        return req.send_json(400, {"error": str(e)[:200]})


@get("/api/code/status")
def status(req):
    return req.send_json(200, gitea.gitea_status())


@get("/api/code/repos")
def repos(req):
    return answered(req, gitea.repositories)


@get("/api/code/repo")
def repo(req):
    """?repo=owner/name&ref=: its page, with the README."""
    return answered(req, lambda: gitea.repository(req.arg("repo"), req.arg("ref")))


@get("/api/code/look")
def look(req):
    """?repo=&path=&ref=: a folder's files, or a file's text."""
    return answered(req, lambda: gitea.look(req.arg("repo"), req.arg("path"), req.arg("ref")))


@get("/api/code/picture")
def picture(req):
    """?repo=&path=&ref=: a picture that's in it."""
    try:
        kind, data = gitea.picture(req.arg("repo"), req.arg("path"), req.arg("ref"))
    except (LookupError, OSError, ValueError):
        return req.send(404, b"no picture")
    return req.send(200, data, kind, [("Cache-Control", "private, max-age=600")], csp=ICON_CSP)


@get("/api/code/commits")
def commits(req):
    """?repo=&ref=&path=&page=: 30 of them."""
    return answered(req, lambda: gitea.commits(req.arg("repo"), req.arg("ref"), req.arg("path"), req.arg("page") or 1))


@get("/api/code/commit")
def commit(req):
    """?repo=&sha=: one, with what it changed."""
    return answered(req, lambda: gitea.commit(req.arg("repo"), req.arg("sha")))


@get("/api/code/releases")
def releases(req):
    """?repo=: its releases and tags."""
    return answered(req, lambda: gitea.releases(req.arg("repo")))


@get("/api/code/issues")
def issues(req):
    """?repo=&kind=issues|pulls|both&state=open|closed|all&q=&page=: a repository's, or all of them."""
    return answered(req, lambda: gitea.issues(req.arg("repo"), req.arg("kind") or "issues", req.arg("state") or "open", req.arg("q"), req.arg("page") or 1))


@get("/api/code/issue")
def issue(req):
    """?repo=&n=: one, or a pull request, with what was said."""
    return answered(req, lambda: gitea.issue(req.arg("repo"), req.arg("n")))


@get("/api/code/pull-diff")
def pull_diff(req):
    """?repo=&n=: what a pull request changes."""
    return answered(req, lambda: gitea.pull_diff(req.arg("repo"), req.arg("n")))


@get("/api/code/lately")
def lately(req):
    """?tz=&page=: what happened, and the last year's days."""
    return answered(req, lambda: gitea.lately(ical.named_zone(req.arg("tz")[:64]) or dt.timezone.utc, gitea.number(req.arg("page") or 1)))


@get("/api/code/notifications")
def notifications(req):
    return answered(req, gitea.notifications)


@post("/api/code/change", body=262144)
def change(req):
    """{do: issue|comment|state|star|read|read-all, …} (features/gitea.py)."""
    return answered(req, lambda: gitea.change(req.body))


@post("/api/code/connect")
def connect(req):
    """{key, url?}: an access token of Gitea's, kept once it works; an empty one disconnects."""
    try:
        return req.send_json(200, gitea.gitea_connect(str(req.body.get("key") or "").strip(), str(req.body.get("url") or "")))
    except LookupError as e:
        return req.send_json(409, {"error": str(e.args[0])})
    except urllib.error.HTTPError as e:
        said = {401: "Gitea refused that token.", 403: "That token can't read who you are. Give it Read for user, too.", 404: "Something answers there, but it isn't Gitea."}
        return req.send_json(400 if e.code in said else 502, {"error": said.get(e.code) or ("That address sends on to another one. Give the one Gitea ends up at in your browser." if 300 <= e.code < 400 else f"Gitea said {e.code}.")})
    except OSError:
        return req.send_json(502, {"error": "Gitea didn't answer at that address."})
    except ValueError as e:
        return req.send_json(400, {"error": "Something answers there, but it isn't Gitea." if isinstance(e, json.JSONDecodeError) else str(e)})
