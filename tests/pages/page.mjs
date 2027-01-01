// adlerOS's page without a browser: index.html read into a small stand-in for
// the DOM, and its scripts run in their order in one context, as the page does.
// The server is a function: answer(path, options) gives [status, body], and
// what was asked is in page.asked. Nothing here draws or measures anything.
import fs from "node:fs";
import path from "node:path";
import vm from "node:vm";

export const STATIC = path.resolve(import.meta.dirname, "../../app/static");
export const html = fs.readFileSync(path.join(STATIC, "index.html"), "utf8");
export const scripts = [...html.matchAll(/<script src="\/static\/([^"]+)"/g)].map((m) => m[1]);
const VOID = new Set(["area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"]);

// --------------------------------------------------------------- the DOM

class EventTarget_ {
  #on = {};
  addEventListener(type, run, options) { (this.#on[type] ||= []).push({ run, once: Boolean(options?.once) }); }
  removeEventListener(type, run) { this.#on[type] = (this.#on[type] || []).filter((l) => l.run !== run); }
  dispatchEvent(e) {
    e.target ||= this;
    for (let at = this; at; at = e.bubbles && !e.stopped ? at.parentNode : null) at.heard(e);
    return !e.defaultPrevented;
  }
  heard(e) {
    e.currentTarget = this;
    for (const l of [...(this.#on[e.type] || [])]) {
      if (l.once) this.removeEventListener(e.type, l.run);
      (typeof l.run === "function" ? l.run : l.run.handleEvent).call(this, e);
    }
    this[`on${e.type}`]?.(e);
  }
}

export class Event_ {
  constructor(type, more = {}) { Object.assign(this, { bubbles: false, defaultPrevented: false, stopped: false }, more, { type }); }
  preventDefault() { this.defaultPrevented = true; }
  stopPropagation() { this.stopped = true; }
  stopImmediatePropagation() { this.stopped = true; }
}

class Node_ extends EventTarget_ {
  parentNode = null;
  childNodes = [];
  get parentElement() { return this.parentNode instanceof Element_ ? this.parentNode : null; }
  get children() { return this.childNodes.filter((n) => n instanceof Element_); }
  get childElementCount() { return this.children.length; }
  get firstChild() { return this.childNodes[0] || null; }
  get lastChild() { return this.childNodes.at(-1) || null; }
  get firstElementChild() { return this.children[0] || null; }
  get lastElementChild() { return this.children.at(-1) || null; }
  beside(by) { const all = this.parentNode?.childNodes || []; return all[all.indexOf(this) + by] || null; }
  get nextSibling() { return this.beside(1); }
  get nextElementSibling() { const all = this.parentNode?.children || []; return all[all.indexOf(this) + 1] || null; }
  get previousElementSibling() { const all = this.parentNode?.children || []; return all[all.indexOf(this) - 1] || null; }
  get isConnected() { let at = this; while (at.parentNode) at = at.parentNode; return at instanceof Document_; }
  get textContent() { return this.childNodes.map((n) => n.textContent).join(""); }
  set textContent(text) { this.replaceChildren(...(text === "" || text == null ? [] : [String(text)])); }
  put(at, nodes) {
    const whole = nodes.flatMap((n) => (n instanceof Fragment_ ? [...n.childNodes] : [n instanceof Node_ ? n : new Text_(String(n))]));
    for (const n of whole) n.remove();
    this.childNodes.splice(Math.min(at, this.childNodes.length), 0, ...whole);
    for (const n of whole) n.parentNode = this;
  }
  append(...nodes) { this.put(this.childNodes.length, nodes); }
  prepend(...nodes) { this.put(0, nodes); }
  appendChild(n) { this.append(n); return n; }
  insertBefore(n, before) { n.remove(); this.put(before ? this.childNodes.indexOf(before) : this.childNodes.length, [n]); return n; }
  replaceChildren(...nodes) { for (const n of [...this.childNodes]) n.remove(); this.append(...nodes); }
  remove() { const all = this.parentNode?.childNodes; if (all) all.splice(all.indexOf(this), 1); this.parentNode = null; }
  before(...nodes) { this.parentNode.put(this.parentNode.childNodes.indexOf(this), nodes); }
  after(...nodes) { this.parentNode.put(this.parentNode.childNodes.indexOf(this) + 1, nodes); }
  replaceWith(...nodes) { this.before(...nodes); this.remove(); }
  contains(n) { for (let at = n; at; at = at.parentNode) if (at === this) return true; return false; }
  *within() { for (const n of this.children) { yield n; yield* n.within(); } }
  querySelectorAll(selector) { return [...this.within()].filter((n) => n.matches(selector, this)); }
  querySelector(selector) { for (const n of this.within()) if (n.matches(selector, this)) return n; return null; }
}

class Text_ extends Node_ {
  constructor(text) { super(); this.data = text; }
  get textContent() { return this.data; }
  set textContent(text) { this.data = text; }
}
class Fragment_ extends Node_ {}

const PLAIN = ["id", "href", "src", "type", "name", "title", "alt", "placeholder", "rel", "target", "min", "max", "step", "htmlFor", "action", "method", "download", "lang", "dir", "label"];
const YES = ["hidden", "disabled", "checked", "open", "required", "draggable", "inert", "autofocus", "multiple", "selected", "muted", "loop"];
const dashed = (k) => k.replace(/[A-Z]/g, (c) => `-${c.toLowerCase()}`);

class Element_ extends Node_ {
  attributes_ = new Map();
  scrollTop = 0; scrollLeft = 0; scrollHeight = 0; scrollWidth = 0; clientWidth = 0; clientHeight = 0; offsetWidth = 0; offsetHeight = 0; offsetTop = 0; offsetLeft = 0;
  constructor(tag) {
    super();
    this.localName = tag.toLowerCase();
    this.style = new Proxy({ setProperty(k, v) { this[k] = v; }, getPropertyValue(k) { return this[k] || ""; }, removeProperty(k) { delete this[k]; } }, { get: (t, k) => (k in t ? t[k] : "") });
    this.dataset = new Proxy({}, { get: (_, k) => (typeof k === "string" ? this.getAttribute(`data-${dashed(k)}`) ?? undefined : undefined), set: (_, k, v) => { this.setAttribute(`data-${dashed(k)}`, v); return true; }, has: (_, k) => this.hasAttribute(`data-${dashed(k)}`), deleteProperty: (_, k) => { this.removeAttribute(`data-${dashed(k)}`); return true; } });
    const node = this, names = () => this.className.split(/\s+/).filter(Boolean);
    this.classList = {
      contains: (c) => names().includes(c), add: (...c) => { this.className = [...new Set([...names(), ...c])].join(" "); }, remove: (...c) => { this.className = names().filter((n) => !c.includes(n)).join(" "); },
      toggle(c, on = !this.contains(c)) { on ? this.add(c) : this.remove(c); return Boolean(on); }, replace(a, b) { if (this.contains(a)) { this.remove(a); this.add(b); } }, get length() { return names().length; }, [Symbol.iterator]: () => names()[Symbol.iterator](), toString: () => node.className,
    };
  }
  get tagName() { return this.localName.toUpperCase(); }
  get nodeType() { return 1; }
  setAttribute(k, v) { this.attributes_.set(k, String(v)); }
  setAttributeNS(_, k, v) { this.setAttribute(k, v); }
  getAttribute(k) { return this.attributes_.get(k) ?? null; }
  hasAttribute(k) { return this.attributes_.has(k); }
  removeAttribute(k) { this.attributes_.delete(k); }
  toggleAttribute(k, on = !this.hasAttribute(k)) { on ? this.setAttribute(k, "") : this.removeAttribute(k); return on; }
  get className() { return this.getAttribute("class") || ""; }
  set className(v) { this.setAttribute("class", v); }
  get value() { return this.value_ ?? this.getAttribute("value") ?? (this.localName === "textarea" ? this.textContent : ""); }
  set value(v) { this.value_ = String(v); }
  get tabIndex() { return Number(this.getAttribute("tabindex") ?? -1); }
  set tabIndex(v) { this.setAttribute("tabindex", v); }
  get innerHTML() { return this.textContent; }
  set innerHTML(text) { this.replaceChildren(); read(text, this, this.ownerDocument); }
  insertAdjacentElement(where, n) { ({ beforebegin: () => this.before(n), afterbegin: () => this.prepend(n), beforeend: () => this.append(n), afterend: () => this.after(n) })[where](); return n; }
  matches(selector, root) { return fits(this, selector, root); }
  closest(selector) { for (let at = this; at instanceof Element_; at = at.parentNode) if (at.matches(selector)) return at; return null; }
  click() { if (!this.disabled) this.dispatchEvent(new Event_("click", { bubbles: true })); }
  focus() { if (this.ownerDocument) this.ownerDocument.activeElement = this; }
  blur() { if (this.ownerDocument?.activeElement === this) this.ownerDocument.activeElement = this.ownerDocument.body; }
  cloneNode(deep) { const n = this.ownerDocument.createElement(this.localName); for (const [k, v] of this.attributes_) n.setAttribute(k, v); if (deep) n.append(...this.childNodes.map((c) => (c instanceof Text_ ? c.data : c.cloneNode(true)))); return n; }
  getBoundingClientRect() { return { left: 0, top: 0, right: 0, bottom: 0, width: 0, height: 0, x: 0, y: 0 }; }
  getClientRects() { return []; }
  getContext() { return new Proxy({}, { get: (t, k) => t[k] ?? (() => ({ addColorStop() {}, width: 0, data: [] })), set: (t, k, v) => { t[k] = v; return true; } }); }
  getAnimations() { return []; }
  animate() { return { finished: Promise.resolve(), cancel() {}, addEventListener() {} }; }
  scrollIntoView() {} scrollTo() {} scrollBy() {} setPointerCapture() {} releasePointerCapture() {} select() {} setSelectionRange() {} load() {} pause() {} showModal() { this.open = true; } close() { this.open = false; }
  play() { return Promise.resolve(); }
  canPlayType() { return ""; }
}
for (const k of PLAIN) Object.defineProperty(Element_.prototype, k, { get() { return this.getAttribute(k === "htmlFor" ? "for" : k) ?? ""; }, set(v) { this.setAttribute(k === "htmlFor" ? "for" : k, v); } });
for (const k of YES) Object.defineProperty(Element_.prototype, k, { get() { return this.hasAttribute(k); }, set(v) { this.toggleAttribute(k, Boolean(v)); } });

class Document_ extends Node_ {
  hidden = false; visibilityState = "visible"; readyState = "interactive"; cookie = ""; title = ""; fullscreenElement = null;
  createElement(tag) { const n = new Element_(tag); n.ownerDocument = this; return n; }
  createElementNS(_, tag) { return this.createElement(tag); }
  createTextNode(text) { return new Text_(String(text)); }
  createDocumentFragment() { return new Fragment_(); }
  getElementById(id) { for (const n of this.within()) if (n.id === id) return n; return null; }
  getElementsByTagName(tag) { return this.querySelectorAll(tag); }
  get documentElement() { return this.querySelector("html"); }
  get head() { return this.querySelector("head"); }
  get body() { return this.querySelector("body"); }
  hasFocus() { return true; }
  elementFromPoint() { return null; }
  execCommand() { return false; }
  getSelection() { return { rangeCount: 0, isCollapsed: true, removeAllRanges() {}, addRange() {}, toString: () => "" }; }
}

// A selector as the page writes them: names, classes, ids, [attributes],
// :not(), :is(), :checked and the like, side by side, inside and after each other.
const cut = (text, at) => { const out = [""]; let deep = 0; for (const c of text) { deep += "([".includes(c) - ")]".includes(c); if (!deep && at.test(c)) out.push(""); else out[out.length - 1] += c; } return out.map((s) => s.trim()).filter(Boolean); };
const PART = /^(?:([\w-]+|\*)|\.([\w-]+)|#([\w-]+)|\[([\w-]+)(?:([~^$*|]?)=["']?([^"'\]]*)["']?)?\]|:(not|is|where|has)\(((?:[^()]|\([^()]*\))*)\)|::?([\w-]+(?:\([^)]*\))?))/;
function one(node, text, root) {
  while (text) {
    const m = PART.exec(text);
    if (!m) throw new Error(`the stand-in DOM doesn't know the selector ${text}`);
    const [all, tag, cls, id, attr, how, want, fn, inner, state] = m, has = attr && node.getAttribute(attr);
    text = text.slice(all.length);
    if (tag && tag !== "*" && tag.toLowerCase() !== node.localName || cls && !node.classList.contains(cls) || id && node.id !== id) return false;
    if (attr && (has === null || want !== undefined && !({ "": has === want, "^": has.startsWith(want), $: has.endsWith(want), "*": has.includes(want), "~": has.split(/\s+/).includes(want), "|": has === want || has.startsWith(`${want}-`) }[how]))) return false;
    if (fn === "has" ? !node.querySelector(inner.replace(/^>\s*/, "")) : fn && node.matches(inner, root) === (fn === "not")) return false;
    if (state && !({ checked: node.checked, disabled: node.disabled, "first-child": !node.previousElementSibling, "last-child": !node.nextElementSibling, scope: node === root, empty: !node.childNodes.length }[state])) return false;
  }
  return true;
}
function fits(node, selector, root) {
  return cut(selector, /,/).some((whole) => {
    const steps = cut(whole.replace(/\s*([>+~])\s*(?![^[]*\])/g, " $1 "), /\s/);
    const ends = (at, i) => {
      if (!one(at, steps[i], root)) return false;
      if (i === 0) return true;
      const how = ">+~".includes(steps[i - 1]) ? steps[i - 1] : " ", next = how === " " ? i - 1 : i - 2;
      if (next < 0) return at.parentNode === root;
      if (how === "+") return Boolean(at.previousElementSibling) && ends(at.previousElementSibling, next);
      if (how === "~") { for (let n = at.previousElementSibling; n; n = n.previousElementSibling) if (ends(n, next)) return true; return false; }
      for (let n = at.parentElement; n; n = how === ">" ? null : n.parentElement) if (ends(n, next)) return true;
      return false;
    };
    return ends(node, steps.length - 1);
  });
}

// HTML as index.html is written: well-formed, every tag closed.
function read(text, into, document) {
  let at = into;
  for (const [, , close, tag, attrs, words] of text.matchAll(/(<!--[\s\S]*?-->|<!doctype[^>]*>)|<(\/?)([\w-]+)((?:\s+[\w:@.-]+(?:=(?:"[^"]*"|'[^']*'|[^\s>]+))?)*)\s*\/?>|([^<]+)/gi).map((m) => [m[0], m[1], m[2], m[3], m[4], m[5]])) {
    if (words) { if (at !== document) at.append(words); continue; }
    if (!tag) continue;
    if (close) { at = at.parentNode || into; continue; }
    const node = document.createElement(tag);
    for (const [, k, a, b, c] of attrs.matchAll(/([\w:@.-]+)(?:=(?:"([^"]*)"|'([^']*)'|([^\s>]+)))?/g)) node.setAttribute(k, a ?? b ?? c ?? "");
    at.append(node);
    if (!VOID.has(node.localName) && !/\/>$/.test(attrs)) at = node;
  }
}

// -------------------------------------------------------------- the page

// Anything a browser has that no test looks at: may be read, called, made.
const thing = () => new Proxy(function () {}, { get: (_, k) => (k === Symbol.toPrimitive ? () => 0 : typeof k === "symbol" || k === "then" ? undefined : k === "length" ? 0 : thing()), apply: () => thing(), construct: () => thing(), set: () => true });
class Watcher { observe() {} unobserve() {} disconnect() {} takeRecords() { return []; } }

export class Page extends EventTarget_ {
  asked = [];
  timers = new Map();
  errors = [];
  answer = () => [404, {}];
  constructor() {
    super();
    this.document = new Document_();
    read(html, this.document, this.document);
    this.document.activeElement = this.document.body;
    const kept = new Map(), store = { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => kept.set(k, String(v)), removeItem: (k) => kept.delete(k), clear: () => kept.clear(), key: (i) => [...kept.keys()][i] ?? null, get length() { return kept.size; } };
    let n = 0;
    const later = (run, ms = 0, ...args) => { this.timers.set(++n, { run: () => run(...args), ms }); return n; };
    const never = (id) => this.timers.delete(id);
    const window = this.window = {
      document: this.document, localStorage: store, sessionStorage: store, innerWidth: 1280, innerHeight: 800, devicePixelRatio: 1, scrollX: 0, scrollY: 0, isSecureContext: true, name: "",
      console: { ...console, log() {}, info() {}, debug() {}, warn() {}, error: (...said) => this.errors.push(said.map(String).join(" ")) },
      setTimeout: later, setInterval: () => 0, clearTimeout: never, clearInterval: never, requestAnimationFrame: (run) => later(run, 16), cancelAnimationFrame: never, requestIdleCallback: (run) => later(run, 50), cancelIdleCallback: never, queueMicrotask,
      fetch: async (where, options = {}) => {
        const [status, body] = this.answer(where, options) || [404, {}];
        this.asked.push({ path: where, method: options.method || "GET", body: typeof options.body === "string" ? JSON.parse(options.body) : options.body });
        return { status, ok: status < 400, headers: new Headers(), json: async () => body, text: async () => JSON.stringify(body), blob: async () => new Blob([]) };
      },
      navigator: { userAgent: "tests", platform: "Linux", language: "en-GB", languages: ["en-GB"], onLine: true, maxTouchPoints: 0, clipboard: thing(), mediaSession: { setActionHandler() {}, metadata: null }, serviceWorker: undefined, mediaDevices: thing(), getGamepads: () => [], vibrate: () => false, sendBeacon: () => true },
      location: { href: "http://adleros.test/", origin: "http://adleros.test", protocol: "http:", host: "adleros.test", hostname: "adleros.test", port: "", pathname: "/", search: "", hash: "", reload() {}, assign() {}, replace() {} },
      history: { state: null, length: 1, pushState() {}, replaceState() {}, back() {} }, screen: { width: 1280, height: 800, orientation: { type: "landscape-primary", addEventListener() {} } },
      matchMedia: (media) => ({ matches: false, media, addEventListener() {}, removeEventListener() {}, addListener() {} }), getComputedStyle: () => ({ getPropertyValue: () => "" }), getSelection: () => this.document.getSelection(),
      addEventListener: (...a) => this.addEventListener(...a), removeEventListener: (...a) => this.removeEventListener(...a), dispatchEvent: (e) => this.dispatchEvent(e), open: () => null, scrollTo() {}, alert() {}, CSS: { escape: (s) => s, supports: () => false },
      ResizeObserver: Watcher, MutationObserver: Watcher, IntersectionObserver: Watcher, PerformanceObserver: Watcher, Event: Event_, CustomEvent: Event_, MouseEvent: Event_, KeyboardEvent: Event_, PointerEvent: Event_, Node: Node_, Element: Element_, HTMLElement: Element_, HTMLInputElement: Element_, Document: Document_, DocumentFragment: Fragment_, Text: Text_,
      performance, crypto, URL, URLSearchParams, AbortController, AbortSignal, TextEncoder, TextDecoder, Blob, FormData, Headers, atob, btoa, structuredClone,
    };
    for (const k of ["Image", "Audio", "WebSocket", "EventSource", "Notification", "BroadcastChannel", "MediaMetadata", "AudioContext", "MediaRecorder", "FileReader", "DOMParser", "XMLHttpRequest", "Worker", "Path2D", "DOMMatrix", "NodeFilter", "indexedDB", "caches", "visualViewport", "speechSynthesis"]) window[k] = thing();
    window.window = window.self = window.top = window.parent = window;
    vm.createContext(window);
  }
  /** Runs the page's scripts in their order; [what went wrong in which]. */
  load() {
    const wrong = [];
    for (const s of scripts) {
      try { vm.runInContext(fs.readFileSync(path.join(STATIC, s), "utf8"), this.window, { filename: s, timeout: 10000 }); } catch (e) { wrong.push(`${s}: ${e?.stack?.split("\n").slice(0, 4).join(" ") || e}`); }
    }
    return wrong;
  }
  /** Something of the page's own, by its name; or what an expression gives. */
  get(code) { return vm.runInContext(code, this.window); }
  /** Lets what was asked come back. */
  async settle() { for (let i = 0; i < 20; i++) await new Promise((r) => setImmediate(r)); }
  /** Runs what was put off, up to so many milliseconds. */
  async wait(ms) { for (const [id, t] of [...this.timers]) if (t.ms <= ms && this.timers.delete(id)) t.run(); await this.settle(); }
}
