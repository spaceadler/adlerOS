// Calculator: a plain one, and behind the button at its bottom left (as on
// an iPhone) a scientific one with the keys, menus and modes of a Casio
// fx-991EX and a graphing one after the fx-CG50 (graph.js).
// The line you type on is an ordinary text box, so a keyboard, the caret and
// copy and paste work as everywhere; the keys write into whichever box has
// the caret. Under it the calculation stands as in a textbook (MathML), and
// its result: exact where it can be, S⇔D for decimals. What works it out is
// engine.js; the 991EX's other modes are in modes.js. What you had is kept on
// this device: variables, Ans, matrices, settings, the last calculations. All
// of those go to adlerOS too, with their day (kept.js).
// Uses $, el, svg, toast, openMenu, openWindow, closeWindow, registerWindow,
// toggleWindow, isOpen, winLoad, winSave, calcEngine, cuKeep, cuForget.
"use strict";

const CU_KEY = "adleros.calculator";
const CU_VIEWS = [["basic", "Basic"], ["sci", "Scientific (fx-991EX)"], ["graph", "Graphing (fx-CG50)"]];
const cu = {
  built: false, view: "basic", mode: "calc", shift: false, alpha: false, storing: false,
  target: null, done: false, how: {}, value: null, panelGo: null, history: [], at: -1, text: {},
  setup: { angle: "D", format: { k: "norm1" }, exact: true, mixed: false, polar: false, symbols: false, separator: false, comma: false, freq: false },
  vars: {}, ans: null, preAns: null, stores: {}, base: "DEC", baseAns: 0n, data: {},
};

// ------------------------------------------------------------- what's kept
// BigInts (the exact numbers) as marked text: JSON has none.

const cuPack = (v) => JSON.parse(JSON.stringify(v, (_, x) => (typeof x === "bigint" ? `\u0001${x}` : x)));
const cuUnpack = (v) => (typeof v === "string" && v[0] === "\u0001" ? BigInt(v.slice(1)) : Array.isArray(v) ? v.map(cuUnpack) : v && typeof v === "object" ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, cuUnpack(x)])) : v);
function cuSave() {
  const { view, mode, setup, vars, ans, preAns, stores, base, baseAns, history, data } = cu;
  winSave(CU_KEY, cuPack({ view, mode, setup, vars, ans, preAns, stores, base, baseAns, history: history.slice(0, 40), data }));
}
function cuLoad() {
  const kept = winLoad(CU_KEY, null);
  if (!kept || typeof kept !== "object") return;
  try {
    const { setup, ...rest } = cuUnpack(kept);
    Object.assign(cu, rest);
    Object.assign(cu.setup, setup);
  } catch { /* from another version: start afresh */ }
}

const cuEnv = (more = {}) => ({ angle: cu.setup.angle, format: cu.setup.format, vars: cu.vars, ans: cu.ans, preAns: cu.preAns, stores: cu.stores, complex: cu.view === "sci" && cu.mode === "complex",
  stat: cu.view === "sci" && cu.mode === "stat" ? cuStat() : null, ...more });

// ------------------------------------------------------------- the window

function openCalculator(view) {
  cuBuild();
  if (CU_VIEWS.some(([id]) => id === view)) { cu.view = view; cuDraw(); }
  openWindow("calculator");
  cuFocus();
}
function toggleCalculator() { toggleWindow("calculator", () => openCalculator()); }
function closeCalculator() { cuSave(); closeWindow("calculator"); }

function cuBuild() {
  if (cu.built) return;
  cu.built = true;
  cuLoad();
  const close = el("button", { class: "sheet-close mu-close", type: "button", "aria-label": "Close Calculator" }, svg(["M18 6 6 18", "M6 6l12 12"]));
  close.addEventListener("click", closeCalculator);
  const section = el("section", { id: "calculator", class: "sheet calc-app", "aria-label": "Calculator", hidden: "" },
    el("div", { class: "sheet-bg", "aria-hidden": "true" }, el("div", { class: "sheet-wallpaper" }), el("div", { class: "sheet-tint" })),
    close, el("div", { class: "cu-frame" }, el("div", { class: "cu", id: "cu" })));
  document.body.insertBefore(section, $("modal"));
  // Right click: the result, the last calculations, which calculator.
  menuOn($("cu"), () => { const last = cu.history.filter((h) => h.view === cu.view).slice(0, 10); return [{ label: "Copy the result", run: cuCopy }, last.length && { label: "History", items: last.map((h) => ({ label: `${h.text} = ${h.said}`, run: () => copyText(h.said) })) },
    { label: "Which calculator", items: CU_VIEWS.map(([id, label]) => ({ label, checked: cu.view === id, run: () => cuPick(id) })) }]; });
  registerWindow("calculator", { title: "Calculator", close: closeCalculator, hide: () => closeWindow("calculator"), dock: "calculator", size: [440, 780] });
  // A key never takes the caret out of the box it writes in.
  section.addEventListener("pointerdown", (e) => { if (e.target.closest(".cu-key, .cu-tool")) e.preventDefault(); });
  section.addEventListener("focusin", (e) => { if (e.target.matches("input.cu-entry, input.cu-field")) cu.target = e.target; });
  cuDraw();
}

function cuDraw() {
  const box = $("cu");
  box.className = `cu ${cu.view}`;
  Object.assign(cu, { shift: false, alpha: false, storing: false, done: false, value: null, how: {}, at: -1, panelGo: null, target: null });
  if (cu.view === "basic") cuBasic(box);
  else if (cu.view === "sci") cuSci(box);
  else cuGraphDraw(box);
  cuSave();
}
function cuFocus() {
  const box = $("cu-entry") || document.querySelector("#cu .cu-field");
  if (box && isOpen("calculator") && matchMedia("(pointer: fine)").matches) box.focus({ preventScroll: true });
  if (box) cu.target ||= box;
}
function cuPick(view) {
  if (cu.view === view) return;
  cu.view = view;
  cuDraw();
  cuFocus();
}
const cuViewMenu = (e) => cuMenu(e, CU_VIEWS.map(([id, label]) => ({ label, checked: cu.view === id, run: () => cuPick(id) })));
function cuMenu(e, items) {
  const r = e.currentTarget.getBoundingClientRect();
  openMenu(r.left, r.bottom + 4, items);
}

// ------------------------------------------------------------- maths on the page

const CU_NS = "http://www.w3.org/1998/Math/MathML";
function cuDress(text) { // a number's own look: 1 234 567 or 1,5
  if (!/^−?\d/.test(text) || !(cu.setup.separator || cu.setup.comma || cu.view === "basic")) return text;
  let [whole, part] = text.split(".");
  if ((cu.setup.separator || cu.view === "basic") && /^−?\d{4,}$/.test(whole)) whole = whole.replace(/\B(?=(\d{3})+$)/g, cu.view === "basic" && !cu.setup.comma ? "," : "\u2009");
  return part === undefined ? whole : `${whole}${cu.setup.comma ? "," : "."}${part}`;
}
function cuMathNode(t) {
  if (typeof t === "string") return document.createTextNode(t);
  const node = document.createElementNS(CU_NS, t[0]);
  for (const k of t.slice(1)) node.append(typeof k === "string" ? (t[0] === "mn" ? cuDress(k) : k) : cuMathNode(k));
  return node;
}
function cuMath(tree) {
  const math = document.createElementNS(CU_NS, "math");
  math.append(cuMathNode(tree));
  return math;
}
const cuHow = (how = cu.how) => ({ mixed: cu.setup.mixed, polar: cu.setup.polar, symbols: cu.setup.symbols, decimal: !cu.setup.exact, ...how });
// A value as a node, and its text to copy.
// (said: what a node says, in one line.)
const cuMathSaid = (tree) => Object.assign(cuMath(tree), { said: calcEngine.line(tree) });
const cuShow = (value, how, env = cuEnv()) => cuMathSaid(calcEngine.show(value, env, cuHow(how)));
const cuPlain = (value, how) => calcEngine.line(calcEngine.show(value, cuEnv(), cuHow(how)));
const cuSaid = (e) => { if (!(e instanceof calcEngine.CalcError)) throw e; return e.message; };

// ------------------------------------------------------------- typing

// Writes at the caret of the box you're in. After a result, a digit starts
// afresh and an operator goes on from it.
function cuInsert(text) {
  const box = cu.target?.isConnected ? cu.target : $("cu-entry");
  if (!box || !text) return;
  if (box.id === "cu-entry") cuFresh(text);
  const a = box.selectionStart ?? box.value.length, b = box.selectionEnd ?? a;
  box.setRangeText(text, a, b, "end");
  // The caret goes inside what has empty places: Σ(■,1,…).
  cuCaret(box);
  box.dispatchEvent(new Event("input", { bubbles: true }));
}
const CU_GOES_ON = /^(?:[+−×÷*/^⌟!%²³·∠)]|⁻¹|\^\(|ˣ√|nPr|nCr|‹|°|[^▸]*▸|-)/;
function cuFresh(text) {
  if (!cu.done) return;
  cu.done = false;
  cu.how = {};
  const box = $("cu-entry");
  box.value = CU_GOES_ON.test(text) && cu.value ? (cu.view === "basic" ? cuFull(cu.value.re.v) : "Ans") : "";
  box.setSelectionRange(box.value.length, box.value.length);
}
// Every digit there is, so 1÷3 then ×3 is 1.
const cuFull = (v) => { const [m, e] = Number(v.toPrecision(15)).toExponential().split("e"); const n = Number(e); return (Math.abs(n) < 15 ? Number(v.toPrecision(15)).toFixed(Math.max(0, m.replace(/\D/g, "").length - 1 - n)) : `${m}ᴇ${n}`).replaceAll("-", "−"); };
function cuCaret(box) { if (document.activeElement !== box && matchMedia("(pointer: fine)").matches) box.focus({ preventScroll: true }); }
// Back by one piece: a whole sin( at once.
function cuDelete() {
  const box = cu.target?.isConnected ? cu.target : $("cu-entry");
  if (!box) return;
  cu.done = false;
  let a = box.selectionStart, b = box.selectionEnd;
  if (a === b) {
    if (!a) return;
    const before = box.value.slice(0, a);
    let size = 1;
    try { const last = calcEngine.pieces(before).at(-1); if (last && last.t !== "num" && last.at + last.s.length === a) size = last.s.length; } catch { /* half a name: a letter at a time */ }
    a = b - size;
  }
  box.setRangeText("", a, b, "end");
  cuCaret(box);
  box.dispatchEvent(new Event("input", { bubbles: true }));
}
function cuClear() {
  const box = cu.target?.isConnected ? cu.target : $("cu-entry");
  if (box) { box.value = ""; box.dispatchEvent(new Event("input", { bubbles: true })); }
  Object.assign(cu, { done: false, value: null, how: {}, at: -1, storing: false });
  cuResult();
}
function cuMove(by) {
  const box = cu.target?.isConnected ? cu.target : $("cu-entry");
  if (!box) return;
  cu.done = false;
  const at = box.selectionStart + by;
  const to = at < 0 ? box.value.length : at > box.value.length ? 0 : at;
  box.setSelectionRange(to, to);
  cuCaret(box);
}
// Up and down: the calculations before this one, or the next box of a form.
function cuStep(by) {
  if (cu.target && cu.target.id !== "cu-entry" && cu.target.isConnected) {
    const all = [...$("cu").querySelectorAll(".cu-field")];
    return all[all.indexOf(cu.target) + by]?.focus();
  }
  const list = cu.history.filter((h) => h.view === cu.view);
  const at = Math.max(-1, Math.min(list.length - 1, cu.at - by));
  const box = $("cu-entry");
  if (!box || at === cu.at) return;
  cu.at = at;
  cu.done = false;
  box.value = at < 0 ? "" : list[at].text;
  cu.value = null;
  box.setSelectionRange(box.value.length, box.value.length);
  cuResult();
}
function cuEntry(attrs = {}) {
  const box = el("input", { class: "cu-entry", id: "cu-entry", type: "text", "aria-label": "Calculation", autocomplete: "off", autocapitalize: "off", spellcheck: "false", ...(matchMedia("(pointer: fine)").matches ? {} : { inputmode: "none" }), ...attrs });
  box.addEventListener("beforeinput", (e) => { if (e.inputType === "insertText" && e.data) cuFresh(e.data); else cu.done = false; });
  box.addEventListener("input", () => { cu.done = false; cu.text[cu.view === "sci" ? cu.mode : cu.view] = box.value; cuResult(); });
  box.addEventListener("keydown", (e) => {
    const run = { Enter: cuEquals, "=": cu.view === "basic" ? cuEquals : null, ArrowUp: () => cuStep(-1), ArrowDown: () => cuStep(1), Escape: box.value || cu.value ? cuClear : null }[e.key];
    if (!run || e.isComposing || e.ctrlKey || e.altKey || e.metaKey) return;
    e.preventDefault();
    e.stopPropagation();
    run();
  });
  return box;
}

// ------------------------------------------------------------- working it out

function cuEquals() {
  if (cu.panelGo && cu.target?.id !== "cu-entry") return cu.panelGo();
  const box = $("cu-entry");
  const text = box?.value.trim();
  if (!text) return;
  if (cu.view === "sci" && cu.mode === "base") return cuBaseEquals(text);
  let value;
  const again = cu.done && cu.value; // = once more on the same line
  try {
    for (const part of text.split(":")) {
      value = calcEngine.run(part, cuEnv({ percent: cu.view === "basic" }));
      if (cu.view === "sci" || value.re) cu.preAns = cu.ans || cu.preAns;
      if (value.re) cu.ans = calcEngine.sc(value.re, value.im);
      if (value.m) cu.stores.MatAns = { m: value.m };
      if (value.w) cu.stores.VctAns = { w: value.w };
      if (value.pair) { cu.vars.x = calcEngine.sc(value.pair[0][1]); cu.vars.y = calcEngine.sc(value.pair[1][1]); }
    }
  } catch (e) { cu.value = null; return cuResult(cuSaid(e)); }
  Object.assign(cu, { value, done: true, how: {}, at: -1 });
  const said = cuPlain(value, cu.view === "basic" ? { decimal: true } : {});
  if (!again || said !== cu.history[0]?.said) cuKeep(text, said, value.re && !value.im ? value.re.v : null);
  cu.history = [{ view: cu.view, text, said }, ...cu.history.filter((h) => h.text !== text || h.view !== cu.view)].slice(0, 40);
  cuSave();
  cuResult();
}

// The screen under the line: the calculation as in a book, and its result.
function cuResult(problem = "") {
  const out = $("cu-out"), book = $("cu-book"), box = $("cu-entry");
  if (!out || !box) return;
  const text = box.value.trim();
  if (cu.view === "basic") {
    let value = cu.done ? cu.value : null;
    if (!value && text) try { value = calcEngine.run(text.replace(/[+−×÷*/-]+$/, ""), cuEnv({ percent: true })); } catch { /* not finished yet */ }
    const shown = value?.re ? cuShow(value, { decimal: true }) : null;
    out.classList.toggle("faint", !cu.done);
    return out.replaceChildren(problem || shown || (text ? "" : "0"));
  }
  if (cu.mode === "base") return cuBaseShow(problem);
  let tree = null;
  try { if (text) tree = calcEngine.tree(calcEngine.read(text.split(":")[0])); } catch { /* not finished yet */ }
  book.replaceChildren(...(tree ? [cuMath(tree)] : []));
  out.classList.toggle("problem", Boolean(problem));
  if (problem || !cu.done || !cu.value) return out.replaceChildren(problem);
  if (cu.how.factors) return out.replaceChildren(cuMath(["mrow", ...cu.how.factors.flatMap(([f, k], i) => [...(i ? [["mo", "×"]] : []), k > 1 ? ["msup", ["mn", String(f)], ["mn", String(k)]] : ["mn", String(f)]])]));
  out.replaceChildren(cuShow(cu.value));
}
function cuResultWay(change) { // S⇔D, ENG, °′″: another way of writing the same
  if (!cu.done || !cu.value) return false;
  cu.how = change(cu.how) || {};
  cuResult();
  return true;
}
async function cuCopy() {
  const text = cu.done && cu.value ? cuPlain(cu.value, cu.view === "basic" ? { decimal: true } : cu.how) : "";
  if (!text) return;
  try { await navigator.clipboard.writeText(text); toast("Copied."); } catch { toast("The browser didn't let it copy."); }
}
const cuClearView = () => cuForget(cu.view, `the ${cu.view === "basic" ? "Basic" : "Scientific"} calculator's history`);
const cuHistoryMenu = (e) => cuMenu(e, cu.history.some((h) => h.view === cu.view)
  ? [...cu.history.filter((h) => h.view === cu.view).slice(0, 15).map((h) => ({ label: `${h.text} = ${h.said}`, run: () => { const box = $("cu-entry"); if (!box) return; box.value = h.text; cu.done = false; cuResult(); cuFocus(); } })),
    { label: "Clear history", destructive: true, run: cuClearView }]
  : [{ label: "No calculations yet", muted: true, run: () => {} }, { label: "Clear what's kept", destructive: true, run: cuClearView }]);
const CU_ICONS = { history: ["M3 12a9 9 0 1 0 3-6.7L3 8", "M3 3v5h5", "M12 7v5l3 2"], copy: ["M9 9h11v11H9z", "M5 15H4V4h11v1"], switch: ["M6 3h12v18H6z", "M9 7h6", "M9 12h.01", "M12 12h.01", "M15 12h.01", "M9 16h.01", "M12 16h.01", "M15 16h.01"] };
const cuTool = (icon, label, run) => { const b = el("button", { type: "button", class: "cu-tool", title: label, "aria-label": label }, svg(CU_ICONS[icon])); b.addEventListener("click", run); return b; };

// ------------------------------------------------------------- Basic

function cuBasic(box) {
  const screen = el("div", { class: "cu-screen" }, el("div", { class: "cu-tools" }, cuTool("history", "History", cuHistoryMenu), cuTool("copy", "Copy the result", cuCopy)),
    cuEntry(), el("output", { class: "cu-out", id: "cu-out", "aria-live": "polite" }, "0"));
  const key = (label, run, cls = "", name = "") => { const b = el("button", { type: "button", class: `cu-key ${cls}`, ...(name ? { "aria-label": name } : {}) }, label); b.addEventListener("click", run); return b; };
  const put = (t, cls, name) => key(t, () => cuInsert(t), cls, name);
  const keys = el("div", { class: "cu-keys" },
    key("AC", cuClear, "grey", "Clear"), key("⌫", cuDelete, "grey", "Delete"), put("%", "grey", "Percent"), put("÷", "op", "Divide"),
    ..."789".split("").map((d) => put(d)), put("×", "op", "Multiply"), ..."456".split("").map((d) => put(d)), put("−", "op", "Minus"), ..."123".split("").map((d) => put(d)), put("+", "op", "Plus"),
    key(svg(CU_ICONS.switch), cuViewMenu, "", "Which calculator"), put("0"), key(".", () => cuInsert(".")), key("=", cuEquals, "op", "Equals"));
  const sign = key("±", cuSign, "grey small", "Change the sign");
  screen.querySelector(".cu-tools").append(sign);
  box.replaceChildren(screen, keys);
}
// The last number's sign: 5 and (−5).
function cuSign() {
  const box = $("cu-entry");
  if (cu.done && cu.value) { cu.done = false; box.value = cuFull(cu.value.re.v); }
  const v = box.value;
  const m = /\(−([\d.]+)\)$/.exec(v) || /^−([\d.]+)$/.exec(v);
  if (m) box.value = v.slice(0, m.index) + m[1];
  else { const n = /[\d.]+$/.exec(v); box.value = n ? `${v.slice(0, n.index)}${n.index ? `(−${n[0]})` : `−${n[0]}`}` : `${v}−`; }
  box.setSelectionRange(box.value.length, box.value.length);
  cuResult();
}

// ------------------------------------------------------------- Scientific

const CU_MODES = [["calc", "Calculate", "×÷"], ["complex", "Complex", "i"], ["base", "Base-N", "2 8 16"], ["matrix", "Matrix", "[ ]"], ["vector", "Vector", "→"], ["stat", "Statistics", "x̄"],
  ["dist", "Distribution", "∩"], ["sheet", "Spreadsheet", "▦"], ["table", "Table", "f(x)"], ["eqn", "Equation/Func", "x=0"], ["ineq", "Inequality", "x>0"], ["ratio", "Ratio", "A:B"]];
// [face, what SHIFT makes it, what ALPHA makes it, and what each does]: text
// to write, or a function.
const cuKeysTop = () => [
  ["SHIFT", "", "", () => cuLayer("shift"), null, null, "shift"], ["ALPHA", "", "", () => cuLayer("alpha"), null, null, "alpha"], ["◀", "", "", () => cuMove(-1)], ["▶", "", "", () => cuMove(1)],
  ["MENU", "SETUP", "", cuModeMenu, cuSetupMenu], ["ON", "", "", () => { cuClear(); if (cu.view === "sci" && cu.mode !== "calc" && !$("cu-entry")) cuMode("calc"); }],
  ["OPTN", "", "", cuOptions], ["CALC", "SOLVE", "=", cuCalcAsk, cuSolveAsk, "="], ["▲", "", "", () => cuStep(-1)], ["▼", "", "", () => cuStep(1)], ["∫", "d/dx", ":", "∫(", "d/dx(", ":"], ["x", "Σ", "Π", "x", "Σ(", "Π("],
  ["▫/▫", "▪▫/▫", "÷R", "⌟", "⌟", "÷R"], ["√", "∛", "", "√(", "∛("], ["x²", "x³", "", "²", "³"], ["xⁿ", "ⁿ√", "", "^(", "ˣ√("], ["log▫", "10ⁿ", "", "log(", "10^("], ["ln", "eⁿ", "", "ln(", "e^("],
  ["(−)", "log", "A", "−", "log(", "A"], ["°′″", "FACT", "B", () => cuResultWay((h) => (h.dms ? {} : { dms: true })) || cuInsert("°"), cuFactors, "B"], ["x⁻¹", "x!", "C", "⁻¹", "!", "C"],
  ["sin", "sin⁻¹", "D", "sin(", "sin⁻¹(", "D"], ["cos", "cos⁻¹", "E", "cos(", "cos⁻¹(", "E"], ["tan", "tan⁻¹", "F", "tan(", "tan⁻¹(", "F"],
  ["STO", "RECALL", "", cuStore, cuRecall], ["ENG", "←", "i", () => cuEng(1), () => cuEng(-1), "i"], ["(", "Abs", "x", "(", "Abs(", "x"], [")", ",", "y", ")", ",", "y"],
  ["S⇔D", "a b/c", "", () => cuResultWay((h) => ({ decimal: !(h.decimal ?? !cu.setup.exact) })), () => cuResultWay((h) => ({ decimal: false, mixed: !(h.mixed ?? cu.setup.mixed) }))], ["M+", "M−", "M", () => cuMemory(1), () => cuMemory(-1), "M"],
];
const cuKeysLow = () => [
  ["7", "CONST", "", "7", cuConstants], ["8", "CONV", "", "8", cuConversions], ["9", "RESET", "", "9", cuReset], ["DEL", "", "", cuDelete, null, null, "red"], ["AC", "", "", cuClear, null, null, "red"],
  ["4", "", "", "4"], ["5", "", "", "5"], ["6", "", "", "6"], ["×", "nPr", "GCD", "×", "nPr", "GCD("], ["÷", "nCr", "LCM", "÷", "nCr", "LCM("],
  ["1", "", "", "1"], ["2", "", "", "2"], ["3", "", "", "3"], ["+", "Pol", "Int", "+", "Pol(", "Int("], ["−", "Rec", "Intg", "−", "Rec(", "Intg("],
  ["0", "Rnd", "", "0", "Rnd("], [".", "Ran#", "RanInt", ".", "Ran#", "RanInt#("], ["×10ⁿ", "π", "e", "ᴇ", "π", "e"], ["Ans", "%", "PreAns", "Ans", "%", "PreAns"], ["=", "≈", "", cuEquals, () => { cuEquals(); cuResultWay(() => ({ decimal: true })); }, null, "op"],
];
function cuKey([face, shifted, alpha, main, shiftRun, alphaRun, cls = ""]) {
  const b = el("button", { type: "button", class: `cu-key ${cls} ${/^[\d.]$/.test(face) ? "num" : ""}` }, el("small", {}, el("i", {}, shifted), el("i", {}, alpha)), el("span", {}, face));
  b.addEventListener("click", (e) => {
    const layer = cu.shift ? "shift" : cu.alpha ? "alpha" : "";
    if (cu.storing && alphaRun && /^[A-FMxy]$/.test(alphaRun)) return cuStoreIn(alphaRun);
    if (cu.storing && face === "x") return cuStoreIn("x");
    if (cls !== "shift" && cls !== "alpha") cuLayer("");
    if (face !== "STO") cuStoring(false);
    const run = layer === "shift" ? shiftRun : layer === "alpha" ? alphaRun : main;
    if (typeof run === "function") run(e); else if (run) cuInsert(run);
  });
  return b;
}
function cuLayer(which) {
  cu.shift = which === "shift" && !cu.shift;
  cu.alpha = which === "alpha" && !cu.alpha;
  $("cu").classList.toggle("shifted", cu.shift);
  $("cu").classList.toggle("alphaed", cu.alpha);
}

function cuSci(box) {
  const mode = CU_MODES.find(([id]) => id === cu.mode) || CU_MODES[0];
  cu.mode = mode[0];
  const lined = ["calc", "complex", "base", "matrix", "vector", "stat"].includes(cu.mode); // the others are forms
  const panel = el("div", { class: "cu-panel", id: "cu-panel" });
  const switcher = cuTool("switch", "Which calculator", cuViewMenu);
  box.replaceChildren(el("div", { class: `cu-screen ${lined ? "" : "formed"}` },
    el("div", { class: "cu-tools" }, switcher, el("span", { class: "cu-status", id: "cu-status" }), cuTool("history", "History", cuHistoryMenu), cuTool("copy", "Copy the result", cuCopy)),
    panel, ...(lined ? [cuEntry({ value: cu.text[cu.mode] || "" }), el("div", { class: "cu-book", id: "cu-book" }), el("output", { class: "cu-out", id: "cu-out", "aria-live": "polite" })] : [])),
  el("div", { class: "cu-pad" }, el("div", { class: "cu-keys six" }, ...cuKeysTop().map(cuKey)), el("div", { class: "cu-keys five" }, ...cuKeysLow().map(cuKey))));
  cuStatus();
  cuPanel(panel);
  cuResult();
}
function cuMode(id) { cu.mode = id; cu.view = "sci"; cuDraw(); cuFocus(); }
function cuStatus() {
  const s = $("cu-status");
  if (!s) return;
  const { k, n } = cu.setup.format;
  s.textContent = [CU_MODES.find(([id]) => id === cu.mode)?.[1], cu.setup.angle, ...(k === "fix" ? [`Fix ${n}`] : k === "sci" ? [`Sci ${n}`] : []), ...(cu.vars.M?.re.v ? ["M"] : []), ...(cu.storing ? ["STO: which letter?"] : [])].join("  ");
}
function cuModeMenu(e) {
  if (cu.view === "graph") return cuGraphMenu(e);
  const grid = el("div", { class: "cu-modes" }, ...CU_MODES.map(([id, name, sign], i) => {
    const b = el("button", { type: "button", class: `cu-mode${id === cu.mode ? " on" : ""}` }, el("b", {}, sign), el("span", {}, `${"123456789ABC"[i]}: ${name}`));
    b.addEventListener("click", () => cuMode(id));
    return b;
  }));
  $("cu").querySelector(".cu-screen").replaceChildren(grid);
  grid.querySelector(".on")?.focus();
}
function cuSet(changes) { Object.assign(cu.setup, changes); cuSave(); cuStatus(); cuResult(); cu.panelGo?.(true); }
function cuSetupMenu(e) {
  const s = cu.setup;
  const digits = (k, from, to) => Array.from({ length: to - from + 1 }, (_, i) => ({ label: `${k === "fix" ? "Fix" : "Sci"} ${from + i}`, checked: s.format.k === k && s.format.n === from + i, run: () => cuSet({ format: { k, n: from + i } }) }));
  cuMenu(e, [
    { label: "Angle unit", items: [["D", "Degree"], ["R", "Radian"], ["G", "Gradian"]].map(([a, label]) => ({ label, checked: s.angle === a, run: () => cuSet({ angle: a }) })) },
    { label: "Number format", items: [{ label: "Fix (decimal places)", items: digits("fix", 0, 9) }, { label: "Sci (significant digits)", items: digits("sci", 1, 10) },
      { label: "Norm 1 (powers below 0.01)", checked: s.format.k === "norm1", run: () => cuSet({ format: { k: "norm1" } }) }, { label: "Norm 2 (powers below 10⁻⁹)", checked: s.format.k === "norm2", run: () => cuSet({ format: { k: "norm2" } }) }] },
    { label: "Exact results (fractions, roots, π)", checked: s.exact, run: () => cuSet({ exact: !s.exact }) },
    { label: "Mixed fractions", checked: s.mixed, run: () => cuSet({ mixed: !s.mixed }) },
    { label: "Complex results as r∠θ", checked: s.polar, run: () => cuSet({ polar: !s.polar }) },
    { label: "Engineer symbols (k, M, m…)", checked: s.symbols, run: () => cuSet({ symbols: !s.symbols }) },
    { label: "Digit separator", checked: s.separator, run: () => cuSet({ separator: !s.separator }) },
    { label: "Comma as decimal mark", checked: s.comma, run: () => cuSet({ comma: !s.comma }) },
    { label: "Frequency column in Statistics", checked: s.freq, run: () => { cuSet({ freq: !s.freq }); if (cu.mode === "stat") cuDraw(); } },
  ]);
}

// ------------------------------------------------------------- memory

function cuStoring(on) { cu.storing = on; cuStatus(); }
function cuStore() {
  if (!cu.done) cuEquals();
  if (cu.done && cu.value?.re) cuStoring(true);
  else toast("Work something out first, then store it.");
}
function cuStoreIn(name) {
  cu.vars[name] = calcEngine.sc(cu.value.re, cu.value.im);
  cuStoring(false);
  cuSave();
  toast(`${name} = ${cuPlain(cu.vars[name])}`);
}
const cuRecall = (e) => cuMenu(e, [..."ABCDEFMxy"].map((v) => ({ label: `${v} = ${cu.vars[v] ? cuPlain(cu.vars[v]) : "0"}`, run: () => cuInsert(v) })));
function cuMemory(sign) {
  if (!cu.done) cuEquals();
  if (!cu.done || !cu.value?.re) return;
  const v = cu.value.re, m = cu.vars.M?.re || calcEngine.int(0);
  cu.vars.M = calcEngine.sc(sign > 0 ? calcEngine.add(m, v) : calcEngine.sub(m, v));
  cuSave();
  cuStatus();
  toast(`M = ${cuPlain(cu.vars.M)}`);
}
const cuEng = (by) => cuResultWay((h) => ({ eng: h.eng === undefined ? (by > 0 ? 0 : -1) : h.eng + by }));
function cuFactors() {
  if (!cu.done) cuEquals();
  if (!cu.done || !cu.value?.re || cu.value.im) return;
  try { const factors = calcEngine.factorize(cu.value.re.v); cuResultWay((h) => (h.factors ? {} : { factors })); } catch (e) { toast(`${cuSaid(e)}. Only whole numbers from 1 to 10 digits.`); }
}
const cuReset = (e) => cuMenu(e, [
  { label: "Setup data", run: () => cuSet({ angle: "D", format: { k: "norm1" }, exact: true, mixed: false, polar: false, symbols: false, separator: false, comma: false, freq: false }) },
  { label: "Memory (letters, Ans, matrices, vectors)", run: () => { Object.assign(cu, { vars: {}, ans: null, preAns: null, stores: {} }); cuDraw(); cuFocus(); } },
  { label: "Everything, history and tables too", destructive: true, run: async () => { if (!await cuForget(null, "everything in Calculator")) return; Object.assign(cu, { vars: {}, ans: null, preAns: null, stores: {}, history: [], data: {}, text: {}, baseAns: 0n }); cuSet({ angle: "D", format: { k: "norm1" }, exact: true, mixed: false, polar: false, symbols: false, separator: false, comma: false, freq: false }); cuDraw(); cuFocus(); } },
]);

// ------------------------------------------------------------- menus of things to write

const cuPut = (label, text = label) => ({ label, run: () => cuInsert(text) });
const cuConstants = (e) => cuMenu(e, calcEngine.CONSTANTS.map(([group, list]) => ({ label: group, items: list.map(([s, name]) => cuPut(`${s}: ${name}`, `[${s}]`)) })));
const cuConversions = (e) => cuMenu(e, calcEngine.CONVERSIONS.map(([group, list]) => ({ label: group, items: list.flatMap(([a, b]) => [cuPut(`${a} ▸ ${b}`, `${a}▸${b}`), cuPut(`${b} ▸ ${a}`, `${b}▸${a}`)]) })));
const cuHyperbolic = { label: "Hyperbolic", items: ["sinh", "cosh", "tanh", "sinh⁻¹", "cosh⁻¹", "tanh⁻¹"].map((f) => cuPut(f, `${f}(`)) };
const cuAngles = { label: "Angle unit (° ʳ ᵍ)", items: [cuPut("Degrees °", "ᵈ"), cuPut("Radians ʳ", "ʳ"), cuPut("Gradians ᵍ", "ᵍ")] };
const cuSymbols = { label: "Engineer symbol", items: ["m", "μ", "n", "p", "f", "k", "M", "G", "T", "P", "E"].map((s) => cuPut(`${s} (10^${calcEngine.SYMBOLS[s]})`.replace("-", "−"), `‹${s}›`)) };
function cuOptions(e) {
  const own = {
    complex: [cuPut("∠"), ...["Arg", "Conjg", "ReP", "ImP"].map((f) => cuPut(f, `${f}(`)), cuPut("▸r∠θ"), cuPut("▸a+bi")],
    matrix: [...["MatA", "MatB", "MatC", "MatD"].map((m) => ({ label: `Define ${m}`, run: () => cuPickStore(m) })), { label: "Write a matrix", items: ["MatA", "MatB", "MatC", "MatD", "MatAns"].map((m) => cuPut(m)) },
      ...[["Determinant", "Det("], ["Transposition", "Trn("], ["Identity", "Identity("], ["Row echelon form", "Ref("], ["Reduced row echelon form", "Rref("]].map((p) => cuPut(...p))],
    vector: [...["VctA", "VctB", "VctC", "VctD"].map((m) => ({ label: `Define ${m}`, run: () => cuPickStore(m) })), { label: "Write a vector", items: ["VctA", "VctB", "VctC", "VctD", "VctAns"].map((m) => cuPut(m)) },
      ...[["Dot product", "·"], ["Angle", "Angle("], ["Unit vector", "UnitV("]].map((p) => cuPut(...p))],
    stat: [{ label: "Summation", items: ["Σx", "Σx²", "Σy", "Σy²", "Σxy", "Σx³", "Σx²y", "Σx⁴"].map((s) => cuPut(s)) }, { label: "Variable", items: ["x̄", "σ²x", "σx", "s²x", "sx", "StatN", "ȳ", "σ²y", "σy", "s²y", "sy"].map((s) => cuPut(s === "StatN" ? "n" : s, s)) },
      { label: "Min, Max, quartiles", items: ["minX", "Q₁", "Med", "Q₃", "maxX", "minY", "maxY"].map((s) => cuPut(s)) }, { label: "Regression", items: [["a", "Rega"], ["b", "Regb"], ["c", "Regc"], ["r", "Regr"], ["x̂"], ["x̂₁"], ["x̂₂"], ["ŷ"]].map((p) => cuPut(...p)) },
      { label: "Normal distribution", items: [["P(", "P("], ["Q(", "Q("], ["R(", "R("], ["▸t"]].map((p) => cuPut(...p)) }],
    base: [...["and", "or", "xor", "xnor", "Not(", "Neg("].map((s) => cuPut(s, s.endsWith("(") ? s : ` ${s} `)), cuPut("d (decimal)", "ᵈ"), cuPut("h (hexadecimal)", "ʰ"), cuPut("b (binary)", "ᵇ"), cuPut("o (octal)", "ᵒ")],
    sheet: [...["Sum", "Mean", "Min", "Max"].map((f) => cuPut(f, `${f}(`)), cuPut("$"), cuPut(":"), cuPut("="), { label: "Fill formula", run: () => cuSheetFill() }, { label: "Delete all", destructive: true, run: () => { cu.data.sheet = {}; cuDraw(); } }],
  }[cu.mode] || [];
  cuMenu(e, cu.mode === "base" ? own : [...own, cuHyperbolic, cuAngles, cuSymbols]);
}

// ------------------------------------------------------------- CALC and SOLVE

const cuLetters = (tree) => [...new Set(tree.flat(Infinity).filter((t, i, all) => typeof t === "string" && /^[A-FMxyz]$/.test(t) && all[i - 1] === "name"))];
function cuAsk(title, rows, go, done) {
  const boxes = rows.map(([label, value]) => cuField(label, value));
  const said = el("div", { class: "cu-said", role: "status" });
  const run = () => { try { const nodes = go(boxes.map((b) => cuNumber(b.input))); said.replaceChildren(...nodes); cuKeep([done, ...rows.map(([label], i) => (label.endsWith("first guess") ? "" : `${label} = ${boxes[i].input.value}`))].filter(Boolean).join(", "), cuNodesSaid(nodes.slice(0, 1))); cuSave(); } catch (e) { said.textContent = cuSaid(e); } };
  const back = el("button", { type: "button", class: "mu-button secondary" }, "Back");
  back.addEventListener("click", () => { cu.panelGo = null; cuDraw(); if ($("cu-entry")) { $("cu-entry").value = done; cuResult(); } cuFocus(); });
  const ok = el("button", { type: "button", class: "mu-button primary" }, title);
  ok.addEventListener("click", run);
  $("cu").querySelector(".cu-screen").replaceChildren(el("div", { class: "cu-panel" }, cuMath(calcEngine.tree(calcEngine.read(done))), ...boxes.map((b) => b.row), el("div", { class: "cu-row" }, ok, back), said));
  cu.panelGo = (quiet) => { if (quiet !== true) run(); };
  boxes[0]?.input.focus();
}
function cuReadEntry() {
  const text = $("cu-entry")?.value.trim();
  if (!text || !["calc", "complex"].includes(cu.mode)) { toast(text ? "That's for Calculate and Complex." : "Write a calculation with letters in it first."); return null; }
  try { return [text, calcEngine.read(text)]; } catch (e) { cuResult(cuSaid(e)); return null; }
}
// CALC: asks for each letter and works it out.
function cuCalcAsk() {
  const got = cuReadEntry();
  if (!got) return;
  const [text, tree] = got, names = cuLetters(tree);
  if (!names.length) return cuEquals();
  if (tree[0] === "equals") return cuSolveAsk();
  cuAsk("Calculate", names.map((n) => [n, cu.vars[n] ? cuFull(cu.vars[n].re.v) : "0"]), (values) => {
    names.forEach((n, i) => { cu.vars[n] = calcEngine.sc(values[i]); });
    const v = calcEngine.run(tree, cuEnv());
    cu.preAns = cu.ans; cu.ans = calcEngine.sc(v.re, v.im);
    return [cuShow(v)];
  }, text);
}
// SOLVE: one letter, from a first guess, by Newton's way.
function cuSolveAsk() {
  const got = cuReadEntry();
  if (!got) return;
  const [text, tree] = got, names = cuLetters(tree);
  if (!names.length) return toast("There's no letter to solve for.");
  const ask = (name) => cuAsk(`Solve for ${name}`, names.map((n) => [n === name ? `${n}, a first guess` : n, cu.vars[n] ? cuFull(cu.vars[n].re.v) : n === name ? "1" : "0"]), (values) => {
    names.forEach((n, i) => { cu.vars[n] = calcEngine.sc(values[i]); });
    const { x, diff } = calcEngine.solve(tree, name, values[names.indexOf(name)].v, cuEnv());
    const v = calcEngine.sc(calcEngine.real(x));
    cu.vars[name] = v;
    cu.preAns = cu.ans; cu.ans = v;
    return [cuMathSaid(["mrow", ["mi", name], ["mo", "="], calcEngine.show(v, cuEnv(), { decimal: true })]), el("small", {}, `L − R = ${calcEngine.plainNumber(diff)}`)];
  }, text);
  if (names.length === 1) return ask(names[0]);
  openMenu(innerWidth / 2 - 90, innerHeight / 3, names.map((n) => ({ label: `Solve for ${n}`, run: () => ask(n) })));
}

// ------------------------------------------------------------- boxes of a form

function cuField(label, value = "", attrs = {}) {
  const input = el("input", { class: "cu-field", type: "text", value, autocomplete: "off", autocapitalize: "off", spellcheck: "false", "aria-label": label, ...(matchMedia("(pointer: fine)").matches ? {} : { inputmode: "none" }), ...attrs });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.isComposing) { e.preventDefault(); e.stopPropagation(); cu.panelGo ? cu.panelGo() : input.blur(); } });
  return { input, row: el("label", { class: "cu-line" }, el("span", {}, label), input) };
}
// What's in a box, as a number: any calculation will do. Empty is 0.
const cuNumber = (input) => {
  const v = calcEngine.run(input.value.trim() || "0", cuEnv());
  if (!v.re || v.im) calcEngine.fail("Math ERROR");
  return v.re;
};
