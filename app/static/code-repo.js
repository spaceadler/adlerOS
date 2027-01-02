// Code's repository: its README, files, commits and releases, a file to read,
// and what a commit changed. Markdown is drawn as in Notepad (markdown.js).
// Uses gt and its helpers (code.js), mdRender, normalizePath, copyText, el, svg,
// menuOn, tdLine, moMany, lkItem, lkRepo, gtIssueRows (code-issues.js),
// lkSection.
"use strict";

const GT_TABS = [["", "Files"], ["commits", "Commits"], ["issues", "Issues"], ["pulls", "Pull requests"], ["releases", "Releases"]];
const gtPicture = (repo, path, ref) => `/api/code/picture?${new URLSearchParams({ repo, path, ref: ref || "" })}`;
const gtSize = (n) => (n < 1024 ? `${n} B` : n < 1048576 ? `${Math.round(n / 1024)} KB` : `${(n / 1048576).toFixed(1)} MB`);

// Markdown from a repository. dir: the folder it's in, where its links start.
// null for an issue's words, whose links start at Gitea.
function gtMarkdown(text, repo, ref = "", dir = null) {
  const way = (href) => { let clean = href.split(/[#?]/)[0]; try { clean = decodeURIComponent(clean); } catch { /* as it's written */ } return normalizePath(clean.startsWith("/") ? clean : `${dir}/${clean}`).slice(1); };
  const shown = (src) => (dir !== null && /\.(png|jpe?g|gif|webp|avif|bmp|ico)$/i.test(way(src)) ? gtPicture(repo, way(src), ref) : null);
  const view = el("div", { class: "md-view gt-md", dir: "auto" }, mdRender(text, {
    properties: false,
    resolve: (href) => (dir === null ? { path: href, exists: true } : { path: way(href), exists: true }),
    open: ({ href, external }) => {
      if (external) return window.open(href, "_blank", "noopener,noreferrer");
      if (href.startsWith("#")) return [...view.querySelectorAll(".md-h")].find((h) => mdSlug(h.textContent) === href.slice(1).toLowerCase())?.scrollIntoView({ behavior: "smooth" });
      if (dir === null) return window.open(new URL(href, `${gt.status.url}/`).href, "_blank", "noopener,noreferrer");
      gtGo({ view: "file", repo, path: way(href), ref });
    },
    embed: (target, opts) => { const src = shown(target); return src && el("img", { class: "md-embed-image", src, alt: opts.alt || "", loading: "lazy", ...(opts.width ? { width: opts.width } : {}) }); },
    media: shown,
  }));
  for (const frame of view.querySelectorAll("iframe")) frame.remove(); // another site's page has no place in a README
  return view;
}

function gtFiles(repo, files, ref) {
  return files.map((f) => {
    const go = () => gtGo({ view: "file", repo, path: f.path, ref });
    return tdLine({ title: f.name, side: f.dir || f.type !== "file" ? "" : gtSize(f.size), mark: el("span", { class: `gt-kind${f.dir ? " dir" : ""}`, "aria-hidden": "true" }, svg(f.dir ? ["M3 7a2 2 0 0 1 2-2h4l2 2.5h8a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"] : ["M6 3h8l4 4v14H6z", "M14 3v4h4"])), run: go,
      menu: () => [{ label: "Open", run: go }, { label: "Its commits", run: () => gtGo({ view: "repo", repo, tab: "commits", ref, path: f.path }) }, { label: "Copy its path", run: () => copyText(f.path) }] });
  });
}

// at: {repo, ref, tab, path} (path: only the commits that touched it)
async function gtRepo(at) {
  const r = await gtAsk("repo", { repo: at.repo, ref: at.ref }), ref = at.ref || r.branch, tab = at.tab || "", redraw = () => { if (gt.at === at) gtLoad(); };
  const star = gtButton("", () => gtStar(r, redraw), `chip-button gt-star${r.starred ? " on" : ""}`);
  star.append(svg(GT_STAR), String(r.stars));
  star.setAttribute("aria-pressed", String(r.starred));
  star.setAttribute("aria-label", r.starred ? "Take your star away" : "Star it");
  const branch = el("select", { class: "field-input gt-branch", "aria-label": "Branch or tag" }, ...[["Branches", r.branches], ["Tags", r.tags]].filter(([, l]) => l.length).map(([name, list]) => el("optgroup", { label: name }, ...list.map((b) => el("option", { value: b, ...(b === ref ? { selected: "" } : {}) }, b)))));
  if (![...r.branches, ...r.tags].includes(ref)) branch.prepend(el("option", { value: ref, selected: "" }, ref.slice(0, 12)));
  branch.addEventListener("change", () => gtTurn({ ref: branch.value }));
  const count = { issues: r.issues, pulls: r.pulls, releases: r.releases };
  const tabs = el("div", { class: "lp-views gt-tabs", role: "group", "aria-label": "Its parts" }, ...GT_TABS.map(([id, name]) => { const b = gtButton(count[id] ? `${name} ${count[id]}` : name, () => gtTurn({ tab: id, path: "", page: 1 }), ""); b.setAttribute("aria-pressed", String(tab === id)); return b; }));
  const head = gtHead(gtShort(r.name), [r.name.split("/")[0], r.private && "Private", r.archived && "Archived", r.fork && "Fork", r.mirror && "Mirror"].filter(Boolean).join(" · "), star, gtMore(() => gtRepoMenu(r, redraw)));
  const about = [r.about && el("p", { class: "gt-about", dir: "auto" }, r.about), r.topics.length && el("p", { class: "gt-note" }, r.topics.join(", "))].filter(Boolean);
  if (r.empty && !["issues", "pulls"].includes(tab)) return [head, ...about, tabs, el("p", { class: "td-none" }, "It's empty. Push something to it and it's here.")];
  const bar = el("div", { class: "gt-bar" }, tabs, ["", "commits"].includes(tab) ? branch : "");
  const part = { "": () => gtTop(r, at), commits: () => gtCommits(at, ref), issues: () => gtIssueRows(at, "issues"), pulls: () => gtIssueRows(at, "pulls"), releases: () => gtReleases(r) }[tab];
  return [head, ...about, bar, ...await part(), ...(tab ? [] : [el("section", { class: "td-part" }, lkSection(lkRepo(r), { seen: true }))])];
}

function gtTop(r, at) {
  return [el("div", { class: "td-part gt-rows" }, ...gtFiles(r.name, r.files, at.ref)), ...(r.readme ? [el("section", { class: "td-part gt-readme", "aria-label": "README" }, /\.(md|markdown)$/i.test(r.readme.path) ? gtMarkdown(r.readme.text, r.name, at.ref, "") : el("pre", { class: "gt-plain", dir: "auto" }, r.readme.text))] : [])];
}

// ----------------------------------------------------------------- a file

async function gtFile(at) {
  const f = await gtAsk("look", { repo: at.repo, path: at.path, ref: at.ref }), parts = at.path.split("/").filter(Boolean), dir = parts.slice(0, -1).join("/");
  const way = el("p", { class: "gt-way" }, ...[gtButton(gtShort(at.repo), () => gtGo({ view: "repo", repo: at.repo, ref: at.ref }), ""), ...parts.slice(0, -1).map((p, i) => gtButton(p, () => gtGo({ view: "file", repo: at.repo, path: parts.slice(0, i + 1).join("/"), ref: at.ref }), ""))].flatMap((b, i) => (i ? [" / ", b] : [b])));
  const more = () => [f.text && f.kind === "text" && { label: "Copy its text", run: () => copyText(f.text) }, { label: "Copy its path", run: () => copyText(at.path) }, { label: "Its commits", run: () => gtGo({ view: "repo", repo: at.repo, tab: "commits", ref: at.ref, path: at.path }) }, gtWeb(f.url)];
  const md = f.kind === "text" && /\.(md|markdown)$/i.test(f.name), flip = md && gtButton(at.source ? "Read" : "Source", () => gtTurn({ source: !at.source }));
  const head = gtHead(parts.at(-1) || gtShort(at.repo), way, ...(md ? [flip] : []), gtMore(more));
  if (f.kind === "folder") return [head, el("div", { class: "td-part gt-rows" }, ...gtFiles(at.repo, f.files, at.ref))];
  if (f.kind === "picture") return [head, el("div", { class: "td-part gt-shown" }, el("img", { src: gtPicture(at.repo, at.path, at.ref), alt: f.name }))];
  if (f.kind !== "text") return [head, el("p", { class: "td-none" }, { submodule: `Another repository, at ${f.text}`, symlink: `A link to ${f.text}` }[f.kind] || `It isn't text (${gtSize(f.size)}). Open it in Gitea to download it.`)];
  const body = md && !at.source ? el("section", { class: "td-part gt-readme" }, gtMarkdown(f.text, at.repo, at.ref, dir)) : gtText(f.text);
  return [head, el("p", { class: "gt-note" }, `${moMany(gtLines(f.text), "line")}, ${gtSize(f.size)}${f.cut ? ". Only the first part is shown." : ""}`), body];
}
const gtLines = (text) => (text ? text.split("\n").length - (text.endsWith("\n") ? 1 : 0) : 0);
function gtText(text) {
  return el("div", { class: "td-part gt-code", tabindex: "0", role: "region", "aria-label": "The file's text" }, el("pre", { class: "gt-numbers", "aria-hidden": "true" }, Array.from({ length: gtLines(text) }, (_, i) => i + 1).join("\n")), el("pre", { dir: "ltr" }, text));
}

// ----------------------------------------------------------------- commits

function gtCommitLine(repo, c) {
  const go = () => gtGo({ view: "commit", repo, sha: c.sha });
  return tdLine({ title: c.title || c.sha.slice(0, 10), sub: [c.by, c.sha.slice(0, 10)].filter(Boolean).join(" · "), side: gtWhen(c.at), run: go, menu: () => [{ label: "Open", run: go }, { label: "Copy its ID", run: () => copyText(c.sha) }, { label: "The files as they were", run: () => gtGo({ view: "repo", repo, ref: c.sha }) }] });
}
async function gtCommits(at, ref) {
  const get = async (page) => { const got = await gtAsk("commits", { repo: at.repo, ref, path: at.path, page }); return { more: got.more, rows: got.commits.map((c) => gtCommitLine(at.repo, c)) }; };
  const first = await get(1), only = at.path ? [el("p", { class: "gt-note" }, `Only those that changed ${at.path}. `, gtButton("Show all", () => gtTurn({ path: "" }), "gt-word"))] : [];
  return [...only, ...(first.rows.length ? gtPaged(first, get) : [el("p", { class: "td-none" }, "No commits.")])];
}

async function gtCommit(at) {
  const c = await gtAsk("commit", { repo: at.repo, sha: at.sha });
  return [gtHead(c.title || c.sha.slice(0, 10), `${at.repo} · ${c.sha.slice(0, 10)}`, gtMore(() => [{ label: "Copy its ID", run: () => copyText(c.sha) }, { label: "The files as they were", run: () => gtGo({ view: "repo", repo: at.repo, ref: c.sha }) }, ...c.parents.map((p, i) => ({ label: c.parents.length > 1 ? `The commit before (${i + 1})` : "The commit before", run: () => gtGo({ view: "commit", repo: at.repo, sha: p }) })), gtWeb(c.url)])),
    el("p", { class: "gt-note" }, [c.by, gtLong(c.at)].filter(Boolean).join(", "), " ", ...gtSum(c)), ...(c.more ? [el("pre", { class: "gt-plain gt-more", dir: "auto" }, c.more)] : []), ...gtDiff(c)];
}
const gtSum = (c) => [el("span", { class: "gt-plus" }, `+${c.added}`), " ", el("span", { class: "gt-minus" }, `−${c.gone}`)];

// A diff as Git writes it, each file folded on its own. The lines of one are
// made when it's opened, since a diff can have thousands.
function gtDiffFiles(diff) {
  const files = [];
  let file = null, body = false;
  for (const line of diff.replace(/\n$/, "").split("\n")) {
    if (line.startsWith("diff --git ")) { files.push(file = { name: / b\/(.*)$/.exec(line)?.[1] || line.slice(11), how: "", lines: [], added: 0, gone: 0 }); body = false; continue; }
    if (!file) continue;
    if (line.startsWith("@@")) body = true;
    if (!body) {
      const to = /^\+\+\+ (?:"?b\/)(.*?)"?\t?$/.exec(line), from = /^rename from (.*)$/.exec(line);
      if (to) file.name = to[1];
      if (from) file.how = `was ${from[1]}`;
      if (line.startsWith("new file")) file.how = "new";
      if (line.startsWith("deleted file")) file.how = "deleted";
      if (/^(Binary files|GIT binary patch)/.test(line)) file.how = [file.how, "not text"].filter(Boolean).join(", ");
      continue;
    }
    if (line[0] === "+") file.added++;
    if (line[0] === "-") file.gone++;
    file.lines.push(line);
  }
  return files;
}
function gtDiff({ diff, cut }) {
  const files = gtDiffFiles(diff);
  let lines = 0;
  const boxes = files.map((f) => {
    const pre = el("pre", { class: "gt-diff", dir: "ltr", tabindex: "0", "aria-label": `What changed in ${f.name}` }), box = el("details", { class: "td-part gt-changed" }, el("summary", {}, el("b", { dir: "auto" }, f.name), f.how ? el("small", { dir: "auto" }, f.how) : "", el("span", {}, ...gtSum(f))), f.lines.length ? pre : "");
    const fill = () => { if (box.open && !pre.childElementCount) pre.append(...f.lines.map((l) => el("span", { class: { "+": "add", "-": "del", "@": "at" }[l[0]] || "" }, l || " "))); };
    box.addEventListener("toggle", fill);
    lines += f.lines.length;
    if (lines < 1500) { box.open = true; fill(); }
    return box;
  });
  return [...(files.length ? [el("p", { class: "gt-note" }, `${moMany(files.length, "file")} changed`)] : [el("p", { class: "td-none" }, "It changes no files.")]), ...boxes, ...(cut ? [el("p", { class: "td-none" }, "It's long, so only the first part is shown. Gitea has all of it.")] : [])];
}

// ---------------------------------------------------------------- releases

async function gtReleases(r) {
  const got = await gtAsk("releases", { repo: r.name }), files = (tag) => gtButton("The files", () => gtGo({ view: "repo", repo: r.name, ref: tag }));
  return [...got.releases.map((x) => el("section", { class: "td-part gt-release" }, el("header", {}, el("div", {}, el("h2", { dir: "auto" }, x.name), el("p", { class: "gt-note" }, [x.tag, x.early && "Early version", x.draft && "Draft", gtLong(x.at)].filter(Boolean).join(" · "))), files(x.tag)), x.text ? gtMarkdown(x.text, r.name) : "",
    ...x.files.filter((f) => /^https?:/.test(f.url)).map((f) => el("a", { class: "gt-get", href: f.url, target: "_blank", rel: "noopener noreferrer" }, f.name, el("small", {}, gtSize(f.size)))))),
    ...(got.tags.length ? [el("div", { class: "td-part gt-rows" }, el("h2", { class: "lb-title" }, "Tags"), ...got.tags.map((t) => tdLine({ title: t.name, sub: t.text, side: t.sha.slice(0, 10), run: () => gtGo({ view: "commit", repo: r.name, sha: t.sha }), menu: () => [{ label: "The files as they were", run: () => gtGo({ view: "repo", repo: r.name, ref: t.name }) }, { label: "Copy its ID", run: () => copyText(t.sha) }] })))] : []),
    ...(got.releases.length || got.tags.length ? [] : [el("p", { class: "td-none" }, "No releases yet.")])];
}
