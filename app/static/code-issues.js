// Code's issues and pull requests: a repository's or all of them, one with
// what was said, a comment, closing and opening it, and a new issue.
// Uses gt and its helpers (code.js), gtMarkdown, gtDiff, gtSum (code-repo.js),
// el, tdLine, toast, copyText, moMany, lkItem, lkIssue, lkSection.
"use strict";

const GT_STATES = [["open", "Open"], ["closed", "Closed"], ["all", "All"]];
const gtState = (i) => (i.merged ? "Merged" : i.open ? "Open" : "Closed");
const gtLabels = (i) => i.labels.map((l) => el("span", { class: "gt-label", style: `--label: #${l.color}`, dir: "auto" }, l.name));

async function gtOpenClose(i, then) {
  const open = !i.open;
  if (!await gtChange({ do: "state", repo: i.repo, n: i.n, open })) return;
  toast(`${i.pull ? "The pull request" : "The issue"} is ${open ? "open again" : "closed"}.`, { label: "Undo", run: async () => { if (await gtChange({ do: "state", repo: i.repo, n: i.n, open: !open })) then(); } });
  then();
}
const gtIssueMenu = (i, then) => [!i.merged && { label: i.open ? "Close it" : "Open it again", run: () => gtOpenClose(i, then) }, { label: "Copy its address", run: () => copyText(i.url) }, lkItem(lkIssue(i)), ...(i.open ? twItems(lkIssue(i)) : []), gtWeb(i.url)];

function gtIssueLine(i, everywhere) {
  const go = () => gtGo({ view: "issue", repo: i.repo, n: i.n });
  return tdLine({ title: i.title, sub: [everywhere && i.repo, `#${i.n}`, i.by, i.comments && moMany(i.comments, "comment"), i.labels.map((l) => l.name).join(", "), i.due && `due ${new Date(i.due).toLocaleDateString([], { day: "numeric", month: "short" })}`].filter(Boolean).join(" · "), side: gtWhen(i.updated), mark: el("i", { class: `gt-dot ${gtState(i).toLowerCase()}`, title: gtState(i) }), run: go, menu: () => [{ label: "Open", run: go }, ...gtIssueMenu(i, gtLoad)] });
}

// The list with its search and Open, Closed, All. at.repo: only that one's.
async function gtIssueRows(at, kind) {
  const state = at.state || "open", get = async (page) => { const got = await gtAsk("issues", { repo: at.repo, kind, state, q: at.q, page }); return { more: got.more, rows: got.issues.map((i) => gtIssueLine(i, !at.repo)) }; };
  const first = await get(1), name = kind === "pulls" ? "pull requests" : "issues";
  const find = el("input", { class: "field-input lp-find", type: "search", placeholder: `Search ${name}`, "aria-label": `Search ${name}`, spellcheck: "false", value: at.q || "" });
  find.addEventListener("keydown", (e) => { if (e.key === "Enter") gtTurn({ q: find.value.trim() }); });
  find.addEventListener("search", () => { if (find.value.trim() !== (at.q || "")) gtTurn({ q: find.value.trim() }); });
  const states = el("div", { class: "lp-views gt-states", role: "group", "aria-label": "Which" }, ...GT_STATES.map(([id, says]) => { const b = gtButton(says, () => gtTurn({ state: id }), ""); b.setAttribute("aria-pressed", String(state === id)); return b; }));
  return [el("div", { class: "gt-find" }, find, states, kind === "issues" ? gtButton("New issue", () => gtNew(at.repo)) : ""), ...(first.rows.length ? gtPaged(first, get) : [el("p", { class: "td-none" }, at.q ? `No ${name} with that.` : state === "open" ? `No open ${name}.` : `No ${name}.`)])];
}
async function gtIssues(at) {
  const kind = at.view === "pulls" ? "pulls" : "issues";
  return [gtHead(kind === "pulls" ? "Pull requests" : "Issues", "In all your repositories"), ...await gtIssueRows(at, kind)];
}

async function gtIssue(at) {
  const i = await gtAsk("issue", { repo: at.repo, n: at.n }), again = () => { if (gt.at === at) gtLoad(); };
  const said = (by, when, text) => el("article", { class: "td-part gt-said" }, el("header", {}, el("b", { dir: "auto" }, by), el("small", { title: gtLong(when) }, gtWhen(when))), text.trim() ? gtMarkdown(text, i.repo) : el("p", { class: "gt-note" }, "No words with it."));
  const words = el("textarea", { class: "field-input gt-words", rows: "4", placeholder: "Write a comment", "aria-label": "Write a comment", dir: "auto" }), send = gtButton("Comment", async () => {
    if (!words.value.trim()) return words.focus();
    send.disabled = true;
    at.draft = "";
    if (await gtChange({ do: "comment", repo: i.repo, n: i.n, text: words.value })) again();
    else { at.draft = words.value; send.disabled = false; }
  }, "button-primary");
  words.value = at.draft || "";
  words.addEventListener("input", () => { at.draft = words.value; }); // there again after a look elsewhere
  const change = i.pull ? el("details", { class: "gt-changes" }, el("summary", {}, `What it changes in ${moMany(i.files, "file")} `, ...gtSum(i))) : "";
  if (change) change.addEventListener("toggle", async () => {
    if (!change.open || change.childElementCount > 1) return;
    const box = change.appendChild(el("div", {}, el("p", { class: "td-none" }, "Looking…")));
    try { box.replaceChildren(...gtDiff(await gtAsk("pull-diff", { repo: i.repo, n: i.n }))); } catch (e) { box.remove(); change.open = false; toast(e.message); }
  });
  return [gtHead(i.title, `${i.repo} · #${i.n}`, gtMore(() => gtIssueMenu(i, again))),
    el("p", { class: "gt-facts" }, el("span", { class: `gt-state ${gtState(i).toLowerCase()}` }, i.draft && i.open ? "Draft" : gtState(i)), ...gtLabels(i), el("span", {}, [i.pull && `${i.from} into ${i.into}`, i.for.length && `For ${i.for.join(", ")}`, i.due && `Due ${new Date(i.due).toLocaleDateString([], { day: "numeric", month: "long" })}`].filter(Boolean).join(" · "))),
    said(i.by, i.at, i.text), change, ...i.said.map((c) => said(c.by, c.at, c.text)),
    el("div", { class: "td-part gt-answer" }, words, el("div", {}, i.merged ? "" : gtButton(i.open ? "Close it" : "Open it again", () => gtOpenClose(i, again)), send)), lkSection(lkIssue(i))];
}

// repo: the one it's for. Without, you pick it.
async function gtNew(repo = "") {
  if (!repo && !gt.all) try { gt.all = (await gtAsk("repos")).repos; } catch (e) { return toast(e.message); }
  const pick = el("select", { class: "field-input wide-input", "aria-label": "In which repository" }, ...(repo ? [] : gt.all.filter((r) => !r.archived)).map((r) => el("option", { value: r.name }, r.name)));
  const title = el("input", { class: "field-input wide-input", placeholder: "Title", "aria-label": "Title", maxlength: "255", dir: "auto" }), text = el("textarea", { class: "field-input wide-input gt-words", rows: "7", placeholder: "What it's about", "aria-label": "What it's about", dir: "auto" });
  gtDialog("New issue", repo ? `In ${repo}` : "", repo ? [title, text] : [pick, title, text], "Make it", async (error) => {
    if (!title.value.trim()) { title.focus(); return false; }
    const at = repo || pick.value, made = await gtChange({ do: "issue", repo: at, title: title.value, text: text.value }, error);
    if (!made) return false;
    if (isOpen("code")) gtGo({ view: "issue", repo: at, n: made.n }); else openCode({ repo: at, n: made.n });
    return true;
  });
}
