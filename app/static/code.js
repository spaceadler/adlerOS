// Code: what's in Gitea (or Forgejo). Your repositories with their files,
// commits, releases, issues and pull requests (code-repo.js, code-issues.js),
// what happened lately, and notifications. It reads, and writes issues and
// comments. It never deletes, merges or pushes.
// Uses $, el, svg, api, toast, openWindow, closeWindow, toggleWindow, registerWindow,
// openMenu, menuOn, copyText, openModal, closeModal, tdLine, tdYmd, tdAgo, lkGet,
// lkItem, lkRepo, lkIssue, lkZone, storeHas, moMany, gtRepo, gtFile, gtCommit, gtIssues,
// gtIssue, gtNew, CAL_FIRST, LB_ICONS, WR_ICONS.
"use strict";

const GT_VIEWS = [["repos", "Repositories"], ["issues", "Issues"], ["pulls", "Pull requests"], ["lately", "Lately"], ["news", "Notifications"]];
const GT_STAR = ["m12 3.6 2.6 5.3 5.8.8-4.2 4.1 1 5.8-5.2-2.7-5.2 2.7 1-5.8L3.6 9.7l5.8-.8z"];
// at: the page you're on. trail: the ones before it, for Back.
const gt = { built: false, at: { view: "repos" }, trail: [], status: null, all: null, q: "", starred: false, ask: 0 };

// view: one of GT_VIEWS. repo: its page, with n an issue's, with sha a commit's.
function openCode({ view = "", repo = "", n = 0, sha = "" } = {}) {
  gtBuild();
  gt.trail = [];
  gt.at = repo ? { view: n ? "issue" : sha ? "commit" : "repo", repo, n, sha } : { view: view || "repos" };
  openWindow("code");
  gtLoad();
}
function closeCode() { closeWindow("code"); }
function toggleCode() { toggleWindow("code", openCode); }

function gtBuild() {
  if (gt.built) return;
  gt.built = true;
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Code" }, svg(LB_ICONS.close));
  close.addEventListener("click", closeCode);
  document.body.insertBefore(el("section", { id: "code", class: "sheet music-app today-app code-app", "aria-label": "Code", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })), close, el("main", { class: "td-main", id: "gt-main", tabindex: "-1" })), $("modal"));
  registerWindow("code", { title: "Code", close: closeCode, hide: closeCode, dock: "code", size: [1060, 800] });
}

// ------------------------------------------------------------ asking, going

const gtAsk = (path, more) => lkGet(`/api/code/${path}${more ? `?${new URLSearchParams(Object.entries(more).filter(([, v]) => v))}` : ""}`);
// Gives what it says, or null after saying why not. error: where to say it, in a dialog.
async function gtChange(what, error = null) {
  const { status, body } = await api("/api/code/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(what) }).catch(() => ({ status: 0 }));
  if (status === 200) return body;
  const why = body?.error || "adlerOS's server didn't answer.";
  if (error) error.textContent = why; else toast(why);
  return null;
}
const gtButton = (label, run, cls = "chip-button") => { const b = el("button", { type: "button", class: cls }, label); b.addEventListener("click", run); return b; };
const gtWeb = (url) => /^https?:/.test(url || "") && { label: "Open in Gitea", run: () => window.open(url, "_blank", "noopener,noreferrer") };
const gtWhen = (at) => (at ? tdAgo(at) : "");
const gtLong = (at) => (at ? new Date(at).toLocaleString([], { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "");
const gtShort = (repo) => repo.split("/")[1];

function gtGo(at) { gt.trail.push(gt.at); gt.at = at; gtLoad(); }
function gtTurn(more) { Object.assign(gt.at, more); gtLoad(); } // the same page, another part of it
function gtBack() { gt.at = gt.trail.pop() || { view: "repos" }; gtLoad(); }

async function gtLoad() {
  const main = $("gt-main"), ask = ++gt.ask, at = gt.at;
  main.scrollTop = 0;
  if (!main.childElementCount) main.replaceChildren(el("p", { class: "td-none" }, "Looking…"));
  main.setAttribute("aria-busy", "true");
  try {
    if (!gt.status?.ok) gt.status = await gtAsk("status");
    const made = !gt.status.configured ? gtEmpty() : await { repos: gtRepos, issues: gtIssues, pulls: gtIssues, lately: gtLately, news: gtNews, repo: gtRepo, file: gtFile, commit: gtCommit, issue: gtIssue }[at.view](at);
    if (ask === gt.ask) main.replaceChildren(...made);
  } catch (e) {
    if (ask !== gt.ask) return;
    gt.status = null; // asked again next time
    main.replaceChildren(gtHead("Code", ""), el("p", { class: "td-none" }, e.message), gtButton("Try again", gtLoad));
  }
  if (ask === gt.ask) main.removeAttribute("aria-busy");
}

function gtEmpty() {
  const absent = gt.status.error === "noapp";
  return [el("header", { class: "td-head" }, el("div", {}, el("h1", {}, "Code"))), el("div", { class: "td-part wr-empty" },
    el("p", {}, absent ? `Code shows what's in Gitea or Forgejo, your repositories on a machine of your own.${storeHas("gitea") ? " Install it from the App Store, or connect one that's somewhere else." : " It isn't among your apps here, so connect it with its address."}` : "Gitea is installed. With an access token, Code shows your repositories, issues and what happened lately."),
    gtButton("Connect Gitea", gtConnect), ...(absent ? [gtButton("Look again", gtLoad)] : []))];
}

// The top of a page: the way back on one you went to, the five views otherwise.
function gtHead(title, small, ...buttons) {
  const inside = !GT_VIEWS.some(([id]) => id === gt.at.view), before = gt.trail.at(-1);
  const views = inside ? "" : el("div", { class: "lp-views", role: "group", "aria-label": "Show" }, ...GT_VIEWS.map(([id, name]) => { const b = gtButton(name, () => { gt.trail = []; gt.at = { view: id }; gtLoad(); }, ""); b.setAttribute("aria-pressed", String(gt.at.view === id)); return b; }));
  const says = !before ? "Repositories" : before.view === "repo" ? gtShort(before.repo) : before.view === "issue" ? `#${before.n}` : before.view === "file" ? before.path.split("/").pop() || "Files" : before.view === "commit" ? "Commit" : GT_VIEWS.find(([id]) => id === before.view)[1];
  return el("header", { class: "td-head" }, inside ? gtButton(`‹ ${says}`, gtBack) : "", el("div", {}, small instanceof Node ? small : el("p", { dir: "auto" }, small), el("h1", { dir: "auto" }, title)), ...buttons, views);
}
function gtMore(items) {
  const more = el("button", { type: "button", class: "mu-icon", title: "More", "aria-label": "More" }, svg(WR_ICONS.more));
  more.addEventListener("click", () => { const b = more.getBoundingClientRect(); openMenu(b.left, b.bottom + 4, items().filter(Boolean)); });
  return more;
}
// Rows that come 30 at a time. get(page) gives {rows, more}, first is page one's.
function gtPaged(first, get) {
  const box = el("div", { class: "td-part gt-rows" }, ...first.rows), end = gtButton("Show more", async () => {
    end.disabled = true;
    try { const got = await get(++page); box.append(...got.rows); end.hidden = !got.more; } catch (e) { page--; toast(e.message); }
    end.disabled = false;
  });
  let page = 1;
  end.hidden = !first.more;
  return [box, end];
}

// ------------------------------------------------------------ repositories

async function gtStar(r, then) {
  if (!await gtChange({ do: "star", repo: r.name, on: !r.starred })) return;
  r.starred = !r.starred;
  r.stars += r.starred ? 1 : -1;
  const kept = gt.all?.find((x) => x.name === r.name);
  if (kept && kept !== r) Object.assign(kept, { starred: r.starred, stars: r.stars });
  then();
}
const gtRepoMenu = (r, then) => [{ label: r.starred ? "Take the star away" : "Star", run: () => gtStar(r, then) }, !r.archived && { label: "New issue…", run: () => gtNew(r.name) }, r.clone && { label: "Copy the clone address", run: () => copyText(r.clone) }, r.ssh && { label: "Copy the SSH address", run: () => copyText(r.ssh) }, lkItem(lkRepo(r)), gtWeb(r.url)];

async function gtRepos() {
  gt.all = (await gtAsk("repos")).repos;
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: "Search your repositories", "aria-label": "Search your repositories", spellcheck: "false", value: gt.q }), grid = el("div", { class: "gt-grid" });
  const only = gtButton("Starred", () => { gt.starred = !gt.starred; draw(); }, "chip-button gt-only");
  const draw = () => {
    const words = gt.q.trim().toLowerCase().split(/\s+/).filter(Boolean), found = gt.all.filter((r) => (!gt.starred || r.starred) && words.every((w) => `${r.name} ${r.about} ${r.language}`.toLowerCase().includes(w)));
    only.setAttribute("aria-pressed", String(gt.starred));
    grid.replaceChildren(...found.map((r) => {
      const go = () => gtGo({ view: "repo", repo: r.name }), kind = [r.private && "Private", r.archived && "Archived", r.fork && "Fork", r.mirror && "Mirror"].filter(Boolean).join(", ");
      const b = gtButton("", go, "gt-card");
      b.append(el("span", { class: "gt-card-top" }, el("b", { dir: "auto" }, gtShort(r.name)), r.stars || r.starred ? el("span", { class: `gt-stars${r.starred ? " on" : ""}`, title: r.starred ? "With your star" : "" }, svg(GT_STAR), String(r.stars)) : ""), el("small", { dir: "auto" }, [r.name.split("/")[0], kind].filter(Boolean).join(" · ")), el("p", { dir: "auto" }, r.about),
        el("small", {}, [r.language, r.updated && gtWhen(r.updated), r.issues && moMany(r.issues, "issue"), r.pulls && moMany(r.pulls, "pull request")].filter(Boolean).join(" · ")));
      return menuOn(b, () => [{ label: "Open", run: go }, ...gtRepoMenu(r, draw)]);
    }), ...(found.length ? [] : [el("p", { class: "td-none" }, !gt.all.length ? "No repositories yet. Make one in Gitea and it's here." : gt.starred && !words.length ? "None has your star yet. Right click a repository to give it one." : "No repository has that.")]));
  };
  find.addEventListener("input", () => { gt.q = find.value; draw(); });
  draw();
  return [gtHead("Code", moMany(gt.all.length, "repository", "repositories")), el("div", { class: "gt-find" }, find, only), grid];
}

// ------------------------------------------------------------- what happened

const GT_DID = { made: "Made the repository", tagged: "Tagged", closed: "Closed", reopened: "Reopened", merged: "Merged", released: "Released", starred: "Starred it", renamed: "Renamed the repository", approved: "Approved" };
function gtDid(h) {
  const it = h.pull ? "pull request" : "issue", of = h.n ? `#${h.n}${h.title ? ` ${h.title}` : ""}` : "";
  const says = h.kind === "pushed" ? `${moMany(h.total, "commit")} to ${h.ref}` : h.kind === "issue" || h.kind === "pull" ? `New ${it} ${of}` : h.kind === "said" ? `Comment on ${of}` : h.n ? `${GT_DID[h.kind]} ${it} ${of}` : `${GT_DID[h.kind]}${h.kind === "tagged" || h.kind === "released" ? ` ${h.ref || h.title || ""}` : ""}`;
  const go = () => gtGo(h.n ? { view: "issue", repo: h.repo, n: h.n } : h.total === 1 && h.commits[0]?.sha ? { view: "commit", repo: h.repo, sha: h.commits[0].sha } : { view: "repo", repo: h.repo, tab: h.kind === "pushed" ? "commits" : h.kind === "tagged" || h.kind === "released" ? "releases" : "", ref: h.kind === "pushed" ? h.ref : "" });
  return tdLine({ title: says, sub: [h.repo, h.by !== gt.status.user && h.by, h.said || (h.commits || []).map((c) => c.title).join(", ")].filter(Boolean).join(" · "), side: gtWhen(h.at), run: go,
    menu: () => [{ label: "Open the repository", run: () => gtGo({ view: "repo", repo: h.repo }) }, h.n && lkItem(lkIssue({ ...h, title: h.title || of }))] });
}

// A square for each day of the last year, darker with more. days: {day: how many}.
function gtYear(days) {
  const today = new Date(), first = new Date(today.getFullYear(), today.getMonth(), today.getDate() - 364), most = Math.max(4, ...Object.values(days)), squares = [];
  first.setDate(first.getDate() - ((first.getDay() - CAL_FIRST + 7) % 7));
  for (const d = new Date(first); d <= today; d.setDate(d.getDate() + 1)) {
    const n = days[tdYmd(d)] || 0;
    squares.push(el("i", { title: `${n || "Nothing"} on ${d.toLocaleDateString([], { weekday: "long", day: "numeric", month: "long" })}`, ...(n ? { "data-n": String(Math.ceil((n / most) * 4)) } : {}) }));
  }
  const all = Object.values(days).reduce((a, b) => a + b, 0), on = Object.keys(days).length;
  const map = el("div", { class: "gt-year", role: "img", "aria-label": `${all} things done in Gitea in the last year, on ${moMany(on, "day")}` }, ...squares);
  requestAnimationFrame(() => { map.scrollLeft = map.scrollWidth; });
  return el("section", { class: "td-part" }, el("h2", { class: "lb-title" }, "The last year"), map, el("p", { class: "gt-note" }, `${moMany(all, "thing")} done on ${moMany(on, "day")}, with commits, issues and comments counted.`));
}

async function gtLately() {
  const get = async (page) => { const got = await gtAsk("lately", { tz: lkZone(), page }); return { ...got, rows: got.feed.map(gtDid) }; };
  const first = await get(1);
  return [gtHead("Lately", `As ${gt.status.user}`), gtYear(first.days), ...(first.rows.length ? gtPaged(first, get) : [el("p", { class: "td-none" }, "Nothing has happened yet.")])];
}

// ------------------------------------------------------------ notifications

async function gtNews() {
  const { items } = await gtAsk("notifications");
  const read = async (n) => { if (await gtChange({ do: "read", id: n.id })) gtLoad(); };
  const rows = items.map((n) => {
    const go = () => { gtChange({ do: "read", id: n.id }); gtGo(n.n ? { view: "issue", repo: n.repo, n: n.n } : n.sha ? { view: "commit", repo: n.repo, sha: n.sha } : { view: "repo", repo: n.repo }); };
    return tdLine({ title: n.title || n.repo, sub: [n.repo, { Issue: "Issue", Pull: "Pull request", Commit: "Commit", Repository: "Repository", Release: "Release" }[n.type], n.n && `#${n.n}`].filter(Boolean).join(" · "), side: gtWhen(n.at), run: go, menu: () => [{ label: "Open", run: go }, { label: "Mark as read", run: () => read(n) }] });
  });
  return [gtHead("Notifications", items.length ? `${items.length} unread` : "", ...(rows.length ? [gtButton("Mark all as read", async () => { if (await gtChange({ do: "read-all" })) gtLoad(); })] : [])),
    rows.length ? el("div", { class: "td-part gt-rows" }, ...rows) : el("p", { class: "td-none" }, "Nothing new for you.")];
}

// ---------------------------------------------------------------- dialogs

// done(error): true once it worked. error: where to say why it didn't.
function gtDialog(title, about, fields, go, done) {
  const error = el("p", { class: "error", role: "alert" }), send = el("button", { type: "submit", class: "button-primary wide" }, go);
  const form = el("form", {}, ...fields, error, el("div", { class: "dialog-actions" }, gtButton("Cancel", closeModal, "button-secondary"), send));
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (send.disabled) return;
    send.disabled = true;
    error.textContent = "";
    if (await done(error)) closeModal();
    send.disabled = false;
  });
  openModal(el("div", { class: "dialog material gt-dialog", role: "dialog", "aria-modal": "true", "aria-label": title }, el("h2", { dir: "auto" }, title), about ? el("p", {}, about) : "", form));
  fields[0].focus();
}

async function gtConnect() {
  const now = await gtAsk("status").catch(() => ({}));
  const key = el("input", { class: "field-input wide-input", type: "password", placeholder: "Access token", "aria-label": "Gitea's access token", autocomplete: "off", spellcheck: "false" });
  const url = el("input", { class: "field-input wide-input", type: "url", placeholder: "https://git.example.org", "aria-label": "Gitea's address", spellcheck: "false" });
  gtDialog("Connect Gitea", "Make a token in Gitea, in your settings under Applications. Give it Read for user and repository, and Read and write for issue and notification. For stars, user needs Read and write too. adlerOS keeps it on your server and doesn't show it again.", now.url ? [key] : [key, url], "Connect", async (error) => {
    if (!key.value.trim()) { key.focus(); return false; }
    const { status, body } = await api("/api/code/connect", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ key: key.value.trim(), url: url.value.trim() }) }).catch(() => ({ status: 0 }));
    if (status !== 200) { error.textContent = body?.error || "adlerOS can't be reached."; return false; }
    toast("Gitea is connected.");
    gt.status = null;
    if (isOpen("code")) gtLoad();
    return true;
  });
}
