// AI: what a model wrote, drawn. It's a stranger's text, maybe a mail's that
// talked it into something, so nothing in it loads, runs or looks like a part
// of adlerOS: pictures are only named, HTML is shown as it's written, and a
// link is a button with its real address on it that does nothing until you
// press it. (Luna's markdown.js shows pictures and pages, which is right for
// your own notes and wrong here.)
// Uses $, el, copyText, menuOn.
"use strict";

// --------------------------------------------- characters that hide something

// Ones that can't be seen, or turn the direction of what's around them, so a
// line can read differently from what it is.
const AC_HIDDEN = /[\u0000-\u0008\u000b-\u001f\u007f-\u009f\u00ad\u034f\u061c\u115f\u1160\u17b4\u17b5\u180b-\u180f\u200b-\u200f\u2028-\u202e\u2060-\u206f\u3164\ufe00-\ufe0e\ufeff\uffa0\ufff0-\ufffb]|[\u{1d173}-\u{1d17a}\u{e0000}-\u{e0fff}]|[\ud800-\udfff]/gu;
// The two that join letters: some scripts and emoji need them, plain letters don't.
const acJoins = (c, before, after) => (c === "\u200c" || c === "\u200d") && before > "\u00a0" && after > "\u00a0";

// Text with each of those shown by its number, as nodes.
function acPlain(text) {
  const out = [], said = String(text ?? "").replace(/\r\n/g, "\n");
  let at = 0;
  for (const m of said.matchAll(AC_HIDDEN)) {
    if (acJoins(m[0], said[m.index - 1] || "", said[m.index + 1] || "")) continue;
    if (m.index > at) out.push(said.slice(at, m.index));
    out.push(el("span", { class: "ac-hidden", title: "A character you can't see, or one that turns the direction of the text" }, `U+${m[0].codePointAt(0).toString(16).toUpperCase().padStart(4, "0")}`));
    at = m.index + m[0].length;
  }
  if (at < said.length) out.push(said.slice(at));
  return out;
}

// ------------------------------------------------------------------ links

// The address as the browser would really go to it, or null for one that isn't
// a link here: only the web and mail, and none with a login in it, which is how
// one address is made to look like another.
function acAddress(given) {
  let url;
  try { url = new URL(String(given).trim()); } catch { return null; }
  if (!["http:", "https:", "mailto:"].includes(url.protocol) || url.username || url.password) return null;
  return url.href.length <= 2000 ? url.href : null;
}
// No <a>: a browser may look an address up before anybody clicks on it.
function acLink(address, words) {
  const node = el("button", { type: "button", class: "ac-link", role: "link", title: `Open ${address}` }, ...(words ? [el("span", {}, ...words), " "] : []), el("small", {}, ...acPlain(address)));
  node.addEventListener("click", () => window.open(address, "_blank", "noopener,noreferrer"));
  return menuOn(node, () => [{ label: "Open", run: () => node.click() }, { label: "Copy the address", run: () => copyText(address) }]);
}

// ------------------------------------------------------------ inside a line

// One after the other, the first that fits. Each part has a limit, so a text
// made to be slow isn't.
const AC_INLINE = new RegExp([
  "\\\\([!-/:-@\\[-`{-~])", // 1: a sign that's only itself
  "(`{1,3})([^`\\n](?:[^\\n]{0,2000}?[^`\\n])?)\\2(?!`)", // 2, 3: code
  "(!?)\\[([^\\[\\]\\n]{0,500})\\]\\(\\s{0,3}<?([^\\s()<>]{1,2000}(?:\\([^\\s()<>]{0,200}\\)[^\\s()<>]{0,500})?)>?(?:\\s{1,3}[\"'(][^\\n\"]{0,300}[\"')])?\\s{0,3}\\)", // 4, 5, 6: a picture or a link
  "<((?:https?:\\/\\/|mailto:)[^\\s<>]{1,2000})>", // 7
  "(https?:\\/\\/[^\\s<>\"'`]{1,2000})", // 8
  "\\*\\*(?=\\S)([^\\n]{0,1000}?\\S)\\*\\*", // 9
  "\\b__(?=\\S)([^\\n]{0,1000}?\\S)__\\b", // 10
  "~~(?=\\S)([^\\n]{0,1000}?\\S)~~", // 11
  "\\*(?=[^\\s*])([^*\\n]{0,1000}?[^\\s*])\\*", // 12
  "\\b_(?=[^\\s_])([^_\\n]{0,1000}?[^\\s_])_\\b", // 13
].join("|"), "g");

// linked: these are the words of a link, and there's none inside another.
function acInline(text, deep = 0, linked = false) {
  if (deep > 4) return acPlain(text);
  const out = [], more = (t, inLink = linked) => acInline(t, deep + 1, inLink);
  let at = 0;
  for (const m of text.matchAll(AC_INLINE)) {
    if (m.index > at) out.push(...acPlain(text.slice(at, m.index)));
    at = m.index + m[0].length;
    if (m[1]) out.push(...acPlain(m[1]));
    else if (m[2]) out.push(el("code", {}, ...acPlain(m[3])));
    else if (m[6]) {
      const address = acAddress(m[6]), words = m[5].trim();
      if (m[4]) out.push(el("span", { class: "ac-picture" }, ...acPlain(`Picture, not loaded: ${words || "no name"}`)), " ");
      if (!address || linked) out.push(...acPlain(m[4] ? `(${m[6]})` : m[0]));
      else out.push(acLink(address, !m[4] && words && words !== m[6] ? more(words, true) : null));
    } else if (m[7] || m[8]) {
      // What closes a sentence isn't a part of the address in it.
      const tail = m[8] ? m[8].match(/[.,;:!?)\]}*_~]*$/)[0] : "", given = (m[7] || m[8]).slice(0, (m[7] || m[8]).length - tail.length), address = acAddress(given);
      out.push(...(address && !linked ? [acLink(address, null)] : acPlain(given)), ...acPlain(tail));
    } else if (m[9] || m[10]) out.push(el("strong", {}, ...more(m[9] || m[10])));
    else if (m[11]) out.push(el("s", {}, ...more(m[11])));
    else out.push(el("em", {}, ...more(m[12] || m[13])));
  }
  if (at < text.length) out.push(...acPlain(text.slice(at)));
  return out;
}

// -------------------------------------------------------------- the blocks

const AC_ITEM = /^(\s{0,40})(?:([-*+])|(\d{1,9})[.)])\s+(.*)$/;
const AC_ROW = (line) => line.replace(/\\\|/g, "\u0000").trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim().replaceAll("\u0000", "|"));

// The text in parts that stand for themselves: {kind, src, …}. While an answer
// comes, only the parts that changed are drawn again.
// A headline without the #s some put after it. By hand, since a pattern for it
// takes minutes on a line made of nothing but #s.
function acBare(text) {
  let end = text.trimEnd().length;
  while (end && text[end - 1] === "#") end--;
  return (end && /\S/.test(text[end - 1]) ? text : text.slice(0, end)).trim();  // F# keeps its own
}

function acBlocks(text) {
  const lines = String(text).replace(/\r\n?/g, "\n").split("\n"), out = [];
  let i = 0;
  const take = (kind, from, more = {}) => out.push({ kind, src: lines.slice(from, i).join("\n"), ...more });
  while (i < lines.length) {
    const from = i, line = lines[i];
    if (!line.trim()) { i++; continue; }
    const fence = line.match(/^\s{0,3}(`{3,}|~{3,})\s*([^`]{0,40})/);
    if (fence) {
      i++;
      while (i < lines.length && !(lines[i].trim().startsWith(fence[1]) && !lines[i].trim().replaceAll(fence[1][0], ""))) i++;
      const code = lines.slice(from + 1, i).join("\n");
      i++;
      take("code", from, { code, says: fence[2].trim() });
      continue;
    }
    const head = line.match(/^\s{0,3}(#{1,6})\s(.*)$/);
    if (head) { i++; take("head", from, { level: head[1].length, text: acBare(head[2]) }); continue; }
    if (/^\s{0,3}([-*_])(\s*\1){2,}\s*$/.test(line)) { i++; take("line", from); continue; }
    if (/^\s{0,3}>/.test(line)) {
      while (i < lines.length && /^\s{0,3}>/.test(lines[i])) i++;
      take("quote", from, { text: lines.slice(from, i).map((l) => l.replace(/^\s{0,3}>\s?/, "")).join("\n") });
      continue;
    }
    if (line.includes("|") && /^\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?$/.test((lines[i + 1] || "").trim()) && AC_ROW(line).length === AC_ROW(lines[i + 1]).length) {
      i += 2;
      while (i < lines.length && lines[i].includes("|") && lines[i].trim()) i++;
      take("table", from, { rows: [line, ...lines.slice(from + 2, i)].map(AC_ROW) });
      continue;
    }
    const item = line.match(AC_ITEM);
    if (item) {
      i++;
      // To the end of the list: an item, what's indented, and a blank line between them.
      while (i < lines.length && (AC_ITEM.test(lines[i]) || /^\s{2,}\S/.test(lines[i]) || !lines[i].trim() && (AC_ITEM.test(lines[i + 1] || "") || /^\s{2,}\S/.test(lines[i + 1] || "")))) i++;
      take("list", from);
      continue;
    }
    i++;
    while (i < lines.length && lines[i].trim() && !/^\s{0,3}(#{1,6}\s|>|`{3,}|~{3,})/.test(lines[i]) && !AC_ITEM.test(lines[i])) i++;
    take("text", from);
  }
  return out;
}

const acLines = (text) => text.split("\n").flatMap((l, n) => [...(n ? [el("br")] : []), ...acInline(l.trim())]);

function acListOf(src, deep) {
  const lines = src.split("\n"), first = lines[0].match(AC_ITEM), edge = first[1].length, items = [];
  for (const line of lines) {
    const m = line.match(AC_ITEM);
    if (m && m[1].length <= edge + 1) items.push({ text: [m[4]], rest: [] });
    else if (items.at(-1).rest.length || m || !line.trim()) items.at(-1).rest.push(line);
    else items.at(-1).text.push(line.trim());
  }
  const list = el(first[3] ? "ol" : "ul", first[3] && first[3] !== "1" ? { start: first[3] } : {});
  for (const { text, rest } of items) {
    const box = text[0].match(/^\[([ xX])\]\s+(.*)$/), inner = rest.filter((l) => l.trim());
    const less = inner.length ? Math.min(...inner.map((l) => l.match(/^\s*/)[0].length)) : 0;
    const words = box ? [box[1] === " " ? "\u2610 " : "\u2611 ", ...acInline([box[2], ...text.slice(1)].join(" "))] : acInline(text.join(" "));
    list.append(el("li", {}, ...words, ...(inner.length ? acParts(rest.map((l) => l.slice(less)).join("\n"), deep + 1) : [])));
  }
  return list;
}

function acBlock(b, deep = 0) {
  if (b.kind === "head") return el(`h${Math.min(6, b.level + 2)}`, {}, ...acInline(b.text));
  if (b.kind === "line") return el("hr");
  if (b.kind === "quote") return el("blockquote", {}, ...acParts(b.text, deep + 1));
  if (b.kind === "list") return acListOf(b.src, deep);
  if (b.kind === "table") {
    const row = (cells, tag) => el("tr", {}, ...b.rows[0].map((_, n) => el(tag, {}, ...acInline(cells[n] || ""))));
    return el("div", { class: "ac-table" }, el("table", {}, el("thead", {}, row(b.rows[0], "th")), el("tbody", {}, ...b.rows.slice(1).map((r) => row(r, "td")))));
  }
  if (b.kind === "code") {
    const copy = el("button", { type: "button", class: "ac-copy" }, "Copy");
    copy.addEventListener("click", () => copyText(b.code));
    return el("div", { class: "ac-code" }, el("div", { class: "ac-code-head" }, el("span", {}, ...acPlain(b.says || "Text")), copy), el("pre", { tabindex: "0" }, el("code", {}, ...acPlain(b.code))));
  }
  return el("p", {}, ...acLines(b.src));
}
// Deeper than six, it's only text.
const acParts = (text, deep = 0) => (deep > 6 ? [el("p", {}, ...acPlain(text))] : acBlocks(text).map((b) => acBlock(b, deep)));

// Draws text into a node, keeping the parts that are as they were.
function acDraw(node, text) {
  const had = node.acParts || [], parts = acBlocks(text);
  let same = 0;
  while (same < had.length && same < parts.length && had[same].src === parts[same].src && had[same].kind === parts[same].kind) same++;
  for (const old of had.slice(same)) old.node.remove();
  node.acParts = [...had.slice(0, same), ...parts.slice(same).map((b) => ({ src: b.src, kind: b.kind, node: acBlock(b) }))];
  node.append(...node.acParts.slice(same).map((p) => p.node));
}
