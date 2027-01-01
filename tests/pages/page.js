// A small page for the tests: enough of a document for adlerOS's own scripts,
// which only make nodes through el(). Anything that would take HTML as text
// (innerHTML and its like) isn't there, so a script that used it would fail.
// Needs nothing but node.
"use strict";
const fs = require("node:fs"), path = require("node:path"), vm = require("node:vm");
const STATIC = path.resolve(__dirname, "../../app/static");

class Node {
  constructor() { this.childNodes = []; this.parentNode = null; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes.at(-1) || null; }
  get isConnected() { let n = this; while (n.parentNode) n = n.parentNode; return n.top === true; }
  get textContent() { return this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(text) { this.replaceChildren(...(text === "" ? [] : [String(text)])); }
  remove() { if (!this.parentNode) return; const all = this.parentNode.childNodes; all.splice(all.indexOf(this), 1); this.parentNode = null; }
  insertBefore(node, before) {
    if (!(node instanceof Node)) node = new Text(String(node));
    node.remove();
    const at = before ? this.childNodes.indexOf(before) : this.childNodes.length;
    if (at < 0) throw new Error("not a child of it");
    this.childNodes.splice(at, 0, node);
    node.parentNode = this;
    return node;
  }
  append(...nodes) { for (const n of nodes) this.insertBefore(n, null); }
  replaceChildren(...nodes) { for (const n of [...this.childNodes]) n.remove(); this.append(...nodes); }
  contains(node) { for (let n = node; n; n = n.parentNode) if (n === this) return true; return false; }
}
class Text extends Node {
  constructor(text) { super(); this.data = text; }
  get textContent() { return this.data; }
}
class Element extends Node {
  constructor(tag) { super(); this.tagName = tag.toUpperCase(); this.attrs = {}; this.on = {}; this.dataset = {}; this.style = {}; this.value = ""; this.checked = false; this.disabled = false; this.scrollTop = this.scrollHeight = this.clientHeight = 0; }
  setAttribute(k, v) { this.attrs[k] = String(v); if (k === "value") this.value = String(v); if (k === "selected" && this.parentNode) this.parentNode.value = this.attrs.value; }
  getAttribute(k) { return this.attrs[k] ?? null; }
  get id() { return this.attrs.id || ""; }
  get className() { return this.attrs.class || ""; }
  set className(v) { this.attrs.class = String(v); }
  get title() { return this.attrs.title || ""; }
  set title(v) { this.attrs.title = String(v); }
  get hidden() { return "hidden" in this.attrs; }
  set hidden(v) { if (v) this.attrs.hidden = ""; else delete this.attrs.hidden; }
  get childElementCount() { return this.childNodes.filter((n) => n instanceof Element).length; }
  get classList() {
    const all = () => this.className.split(/\s+/).filter(Boolean);
    const set = (names) => { this.className = names.join(" "); };
    return { contains: (c) => all().includes(c), add: (...c) => set([...new Set([...all(), ...c])]), remove: (...c) => set(all().filter((x) => !c.includes(x))), toggle: (c, on = !all().includes(c)) => { set(all().filter((x) => x !== c).concat(on ? c : [])); return on; } };
  }
  append(...nodes) { super.append(...nodes); if (this.tagName === "SELECT") this.value = (this.childNodes.find((o) => "selected" in (o.attrs || {})) || this.childNodes[0])?.attrs.value ?? ""; }
  addEventListener(type, run) { (this.on[type] ||= []).push(run); }
  fire(type, more = {}) { const e = { type, target: this, currentTarget: this, prevented: false, preventDefault() { this.prevented = true; }, stopPropagation() {}, ...more }; for (const run of this.on[type] || []) run(e); return e; }
  click() { if (!this.disabled) this.fire("click"); }
  requestSubmit() { this.fire("submit"); }
  focus() {}
  getBoundingClientRect() { return { left: 0, top: 0, bottom: 0, right: 0, width: 0, height: 0 }; }
  all() { return this.childNodes.flatMap((n) => (n instanceof Element ? [n, ...n.all()] : [])); }
  matches(one) { const m = one.match(/^([a-z0-9]*)((?:[.#][\w-]+)*)$/i); if (!m) throw new Error(`the test page doesn't know ${one}`); return (!m[1] || this.tagName === m[1].toUpperCase()) && (m[2].match(/[.#][\w-]+/g) || []).every((p) => (p[0] === "#" ? this.id === p.slice(1) : this.classList.contains(p.slice(1)))); }
  closest(one) { let n = this; while (n) { if (n.matches?.(one)) return n; n = n.parentNode; } return null; }
  querySelectorAll(selector) { const parts = selector.split(" "), last = parts.pop(); return this.all().filter((n) => { if (!n.matches(last)) return false; let up = n.parentNode; for (const p of [...parts].reverse()) { up = up?.closest?.(p); if (!up) return false; up = up.parentNode; } return true; }); }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
}

// One function or const of a script, as it's written there.
function piece(file, start) {
  const code = fs.readFileSync(path.join(STATIC, file), "utf8"), from = code.indexOf(`\n${start}`);
  if (from < 0) throw new Error(`${file} has no ${start}`);
  return code.slice(from, code.indexOf("\n}", from) + 2);
}

// A page with these scripts on it, in one scope as in the browser.
function page(scripts, given = {}) {
  const body = new Element("body");
  body.top = true;
  const document = { body, activeElement: body, createElement: (t) => new Element(t), createElementNS: (_, t) => new Element(t) };
  const modal = new Element("div");
  modal.setAttribute("id", "modal");
  body.append(modal);
  const sandbox = { document, console, URL, TextDecoder, TextEncoder, AbortController, setTimeout, clearTimeout, setInterval: () => 0, performance, $: (id) => body.all().find((n) => n.id === id) || null, matchMedia: () => ({ matches: false }), ...given };
  sandbox.window = sandbox;
  const context = vm.createContext(sandbox);
  vm.runInContext(piece("home/base.js", "function el(") + piece("home/base.js", "function svg("), context);
  for (const s of scripts) vm.runInContext(fs.readFileSync(path.join(STATIC, s), "utf8"), context, { filename: s });
  return { ...sandbox, body, modal, run: (code) => vm.runInContext(code, context), context };
}

module.exports = { page, Element, Text, STATIC };
