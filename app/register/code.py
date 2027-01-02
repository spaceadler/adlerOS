"""Code in the register: the repositories in Gitea, their issues and pull
requests, and what happened in them. Who writes an issue, a comment or a
commit can be anybody, so those are somebody else's words. What a comment
says isn't here, only that there is one."""
import datetime as dt
import re
import urllib.error
from collections import defaultdict

from features import gitea
from register import SOME, App, Happened, Thing, register
from register.shared import LONGEST, good, has, line, moment

ISSUE = re.compile(r"([\w.-]{1,100}/[\w.-]{1,100})#([1-9]\d{0,9})")
PAGES = 5  # of the feed, 30 things each
DID = {"opened": "Opened", "closed": "Closed", "merged": "Merged"}
SAYS = {"made": "{by} made {repo}", "tagged": "{by} tagged {ref} in {repo}", "released": "{by} released {title} of {repo}", "issue": "{by} opened {repo}#{n}: {title}", "pull": "{by} opened the pull request {repo}#{n}: {title}",
        "said": "{by} wrote on {repo}#{n}", "closed": "{by} closed {repo}#{n}: {title}", "reopened": "{by} opened {repo}#{n} again: {title}", "merged": "{by} merged {repo}#{n}: {title}", "approved": "{by} approved {repo}#{n}"}


def repo(r):
    """A mirror's or a fork's own line is somebody else's."""
    return Thing("repo", r["name"], r["name"].split("/")[1], about=line(r["about"]), outside=r["mirror"] or r["fork"])


def issue(i, viewer):
    state = "merged" if i["merged"] else "open" if i["open"] else "closed"
    return Thing("issue", f"{i['repo']}#{i['n']}", line(i["title"], LONGEST), start=moment(i["at"], viewer).isoformat(timespec="seconds") if i["at"] else "", names=(line(i["by"]),) if i["by"] else (),
                 about=line(f"{'Pull request' if i['pull'] else 'Issue'} in {i['repo']}, {state}"), outside=True)


def find(words, viewer):
    repos = [r for r in gitea.repositories()["repos"] if has(words, r["name"], r["about"])]
    return [*good(repo, sorted(repos, key=lambda r: not has(words, r["name"]))), *good(lambda i: issue(i, viewer), gitea.issues(kind="both", state="all", q=words)["issues"])]


def get(kind, key, viewer):
    named = ISSUE.fullmatch(key)
    name = named[1] if kind == "issue" and named else key if kind == "repo" else ""
    try:
        at = gitea.real(name)
    except ValueError:  # no repository is called that
        return None
    try:
        return issue(gitea.issue_lite(gitea.asked(f"{at}/issues/{named[2]}"), name), viewer) if kind == "issue" else repo(gitea.lite(gitea.asked(at)))
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def between(first, last, viewer):
    """What you did: a repository once a day with how many commits, and the
    issues and pull requests you opened, closed or merged."""
    got, commits, out = gitea.days(first, last, viewer), defaultdict(int), []
    for c in got["items"]:
        commits[moment(c["at"], viewer).date().isoformat(), c["repo"]] += 1
    out += good(lambda x: Thing("repo", x[0][1], x[0][1].split("/")[1], start=x[0][0], about=f"{x[1]} commit{'' if x[1] == 1 else 's'}"), commits.items())

    def done(d):
        at = moment(d["at"], viewer).isoformat(timespec="seconds")
        if "n" in d:
            return Thing("issue", f"{d['repo']}#{int(d['n'])}", line(d["title"], LONGEST), start=at, about=DID[d["kind"].partition("-")[2]], outside=True)
        return Thing("repo", d["repo"], d["repo"].split("/")[1], start=at, about="Made" if d["kind"] == "repo" else line(f"Released {d['title']}"))
    return sorted([*out, *good(done, got["did"])], key=lambda t: t.start)


def lately(since, viewer):
    feed, more, page = [], True, 0
    while more and page < PAGES:
        page += 1
        got = gitea.lately(viewer, page)
        feed, more = feed + got["feed"], got["more"] and not any(at <= since for at in good(lambda h: moment(h["at"], viewer).timestamp(), got["feed"]))

    def happened(h):
        at, said = moment(h["at"], viewer).timestamp(), {**{"title": "", "n": ""}, **h}
        if h["kind"] == "pushed":
            words = f"{h['by']} pushed {h['total']} commit{'' if h['total'] == 1 else 's'} to {h['repo']}" + (f": {h['commits'][0]['title']}" if h["commits"] else "")
        else:
            words = SAYS[h["kind"]].format(**said)
        one = Thing("issue", f"{h['repo']}#{h['n']}", line(h["title"], LONGEST) or f"{h['repo']}#{h['n']}", outside=True) if "n" in h else Thing("repo", h["repo"], h["repo"].split("/")[1], outside=True)
        return since < at <= dt.datetime.now(viewer).timestamp() and Happened(f"code-{h['id']}", h["kind"], at, one, line(words, 400))
    return sorted({h.id: h for h in good(happened, feed)}.values(), key=lambda h: h.at)


register(App("code", ("repo", "issue"), outside=SOME, find=find, get=get, between=between, lately=lately,
             events={"pushed": "Somebody pushed commits", "issue": "A new issue", "pull": "A new pull request", "said": "A comment on an issue or a pull request", "closed": "An issue or a pull request was closed", "reopened": "One was opened again",
                     "merged": "A pull request was merged", "approved": "A pull request was approved", "tagged": "A new tag", "released": "A new release", "made": "A new repository"}))
