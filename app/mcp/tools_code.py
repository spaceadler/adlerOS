"""What an AI may do with Code: read the repositories in Gitea, their files,
commits, issues and pull requests, and write an issue or a comment. It can't
delete, merge, push or close."""
from mcp.ask import get, post
from mcp.registry import tool
from mcp.shared import short, tz

LONG = 60000  # letters of a file or a diff in one answer
REPO = ("text", "The repository, as owner/name")


def clipped(text):
    return text if len(text) <= LONG else text[:LONG] + "\n[the rest is left out]"


@tool("code", "code_repositories", "Repositories", "Your repositories, the latest first, by words in their name or what they're about. All of them without any.", words_=("text", "What to look for"))
def code_repositories(key, words=""):
    said = words.lower().split()
    return {"repositories": [short(r, "name", "about", "language", "updated", "issues", "pulls", "private", "starred") for r in get("/api/code/repos")["repos"] if all(w in f"{r['name']} {r['about']} {r['language']}".lower() for w in said)][:100]}


@tool("code", "code_read", "Read a repository", "A repository's README and the files at its top. With a path, that folder's files or that file's text.",
      repo=REPO, path_=("text", "A folder or file in it"), ref_=("text", "A branch, tag or commit. The main branch when left out"))
def code_read(key, repo, path="", ref=""):
    if path:
        got = get("/api/code/look", repo=repo, path=path, ref=ref)
        if got["kind"] == "folder":
            return {"files": [f["path"] + ("/" if f["dir"] else "") for f in got["files"]]}
        return {**short(got, "path", "size", "kind"), "text": clipped(got["text"] or "")}
    got = get("/api/code/repo", repo=repo, ref=ref)
    return {**short(got, "name", "about", "branch", "branches", "tags", "updated"), "files": [f["path"] + ("/" if f["dir"] else "") for f in got["files"]], "readme": clipped((got["readme"] or {}).get("text") or "")}


@tool("code", "code_commits", "Commits", "A repository's latest commits. With a commit's id, that one and what it changed.",
      repo=REPO, commit_=("text", "One commit's id"), ref_=("text", "A branch or tag"), path_=("text", "Only those that changed this file or folder"))
def code_commits(key, repo, commit="", ref="", path=""):
    if commit:
        got = get("/api/code/commit", repo=repo, sha=commit)
        return {**short(got, "sha", "title", "more", "at", "by", "added", "gone"), "diff": clipped(got["diff"])}
    return {"commits": [short(c, "sha", "title", "at", "by") for c in get("/api/code/commits", repo=repo, ref=ref, path=path)["commits"]]}


@tool("code", "code_issues", "Issues and pull requests", "Open issues and pull requests, in one repository or all of them, the 30 newest. With a number, that one with what was said.",
      repo_=REPO, number_=("number", "One issue's or pull request's number, with its repository"), state_=("text", "open, closed or all. Open when left out"), words_=("text", "What to look for"))
def code_issues(key, repo="", number=0, state="open", words=""):
    if number:
        got = get("/api/code/issue", repo=repo, n=number)
        return {**short(got, "repo", "n", "title", "pull", "open", "merged", "by", "at", "due", "text", "from", "into"), "labels": [l["name"] for l in got["labels"]], "comments": got["said"]}
    return {"issues": [{**short(i, "repo", "n", "title", "pull", "open", "by", "updated", "comments"), "labels": [l["name"] for l in i["labels"]]} for i in get("/api/code/issues", repo=repo, kind="both", state=state, q=words)["issues"]]}


@tool("code", "code_lately", "What happened lately", "What happened lately in your repositories: commits pushed, issues, comments and releases. And your unread notifications.")
def code_lately(key):
    return {"lately": [{k: v for k, v in h.items() if k != "id"} for h in get("/api/code/lately", tz=tz())["feed"]], "unread": [short(n, "repo", "title", "type", "n", "at") for n in get("/api/code/notifications")["items"]]}


@tool("code", "code_new_issue", "Write an issue", "Makes a new issue in a repository.", change=True, repo=REPO, title=("text", "Its title"), text_=("text", "What it's about, in Markdown"))
def code_new_issue(key, repo, title, text=""):
    return post("/api/code/change", do="issue", repo=repo, title=title, text=text)


@tool("code", "code_comment", "Write a comment", "Adds a comment to an issue or a pull request.", change=True, repo=REPO, number=("number", "Its number"), text=("text", "The comment, in Markdown"))
def code_comment(key, repo, number, text):
    return post("/api/code/change", do="comment", repo=repo, n=number, text=text)
