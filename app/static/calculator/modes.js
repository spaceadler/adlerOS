// The Scientific calculator's modes beyond the plain line (window.js), after
// the fx-991EX: Base-N, matrices, vectors, statistics with seven regressions,
// distributions, a spreadsheet, tables, equations, inequalities and ratios.
// Uses cu, cuField, cuNumber, cuMath, cuShow, cuSaid, cuSave, cuEnv, cuResult,
// cuFull, cuDraw, cuFocus and calcEngine (window.js, engine.js), $, el, toast,
// openModal, closeModal.
"use strict";

const cuChoice = (list, now, pick, label) => {
  const s = el("select", { class: "cu-select", "aria-label": label }, ...list.map(([v, name]) => el("option", { value: v }, name)));
  s.value = now;
  s.addEventListener("change", () => pick(s.value));
  return s;
};
const cuButton = (label, run, cls = "secondary") => { const b = el("button", { type: "button", class: `mu-button ${cls}` }, label); b.addEventListener("click", run); return b; };
const cuTable = (head, rows, cls = "") => el("div", { class: `cu-scroll ${cls}` }, el("table", { class: "cu-table" }, el("thead", {}, el("tr", {}, ...head.map((h) => el("th", {}, h)))), el("tbody", {}, ...rows)));
const cuDecimal = (v) => (Number.isFinite(v) ? calcEngine.plainNumber(v, cu.setup.format) : "ERROR");
// A form's boxes keep what's in them, in cu.data[mode].
function cuKept(name, make = {}) { cu.data[name] = { ...make, ...cu.data[name] }; return cu.data[name]; }
function cuKeptField(keep, key, label, start = "") {
  const f = cuField(label, keep[key] ?? start);
  f.input.addEventListener("input", () => { keep[key] = f.input.value; });
  return f;
}

function cuPanel(box) {
  const draw = { base: cuBasePanel, matrix: (b) => cuStorePanel(b, "Mat"), vector: (b) => cuStorePanel(b, "Vct"), stat: cuStatPanel, dist: cuDistPanel, sheet: cuSheetPanel, table: cuTablePanel, eqn: cuEqnPanel, ineq: cuIneqPanel, ratio: cuRatioPanel }[cu.mode];
  if (draw) draw(box);
}
// A form's answers in one line, and what was put into it.
const cuNodesSaid = (nodes) => nodes.map((n) => {
  if (typeof n === "string" || n.said) return n.said || n;
  if (n.matches("dl")) return [...n.querySelectorAll("dt")].map((t) => `${t.textContent} ${t.nextElementSibling.textContent}`).join(", ");
  const inside = [...n.querySelectorAll("*")].map((c) => c.said).filter(Boolean);
  return n.matches(".cu-scroll") ? `${n.querySelectorAll("tbody tr").length} rows` : inside.join(", ") || n.textContent;
}).filter(Boolean).join(", ");
const cuFormText = (box) => [[...box.querySelectorAll("select")].map((s) => s.selectedOptions[0]?.textContent).filter(Boolean).join(", "), [...box.querySelectorAll("input.cu-field")].filter((f) => f.value.trim()).map((f) => `${f.getAttribute("aria-label")} ${f.value.trim()}`).join(", ")].filter(Boolean).join(": ");
// A form with an answer under it: go() gives nodes, or throws. quiet: true
// when a setting changed, false when it's worked out by itself on opening.
function cuForm(box, top, fields, go, label = "Solve") {
  const said = el("div", { class: "cu-said", role: "status" });
  let ran = false;
  const run = (quiet) => {
    if (quiet === true && !ran) return;
    ran = true;
    const text = cuFormText(box);
    try { const nodes = go(); said.replaceChildren(...nodes); if (quiet === undefined) cuKeep(text, cuNodesSaid(nodes)); } catch (e) { said.textContent = cuSaid(e); }
    cuSave();
  };
  cu.panelGo = run;
  box.replaceChildren(...top, ...fields, el("div", { class: "cu-row" }, cuButton(label, () => run(), "primary")), said);
}
const cuAnswer = (name, value, how) => el("div", { class: "cu-answer" }, cuMathSaid(["mrow", ["mi", name], ["mo", "="], calcEngine.show(value, cuEnv({ complex: true }), { mixed: cu.setup.mixed, polar: cu.setup.polar, decimal: !cu.setup.exact, ...how })]));

// ------------------------------------------------------------- Base-N

const CU_BASES = [["DEC", "Decimal"], ["HEX", "Hexadecimal"], ["BIN", "Binary"], ["OCT", "Octal"]];
function cuBasePanel(box) {
  const pick = (b) => { cu.base = b; const e = $("cu-entry"); if (cu.done) { e.value = calcEngine.baseText(cu.baseAns, b).replace(/^0+(?=.)/, ""); } cuSave(); cuBasePanel(box); cuBaseShow(); };
  box.replaceChildren(el("div", { class: "cu-row" }, ...CU_BASES.map(([b]) => cuButton(b, () => pick(b), b === cu.base ? "primary" : "secondary"))),
    el("div", { class: "cu-row tight" }, ...[..."ABCDEF"].map((d) => { const k = cuButton(d, () => cuInsert(d)); k.classList.add("cu-tool-key", "cu-key"); k.disabled = cu.base !== "HEX"; return k; })));
}
function cuBaseEquals(text) {
  try { cu.baseAns = calcEngine.baseRun(text, cu.base, { ans: cu.baseAns }); } catch (e) { return cuBaseShow(cuSaid(e)); }
  cu.done = true;
  cu.value = null;
  const said = calcEngine.baseText(cu.baseAns, cu.base);
  cuKeep(text, `${said} (${cu.base})`, Number(cu.baseAns));
  cu.history = [{ view: "sci", text, said }, ...cu.history].slice(0, 40);
  cuSave();
  cuBaseShow();
}
function cuBaseShow(problem = "") {
  const out = $("cu-out");
  if (!out) return;
  $("cu-book").replaceChildren();
  out.classList.toggle("problem", Boolean(problem));
  if (problem || !cu.done) return out.replaceChildren(problem);
  out.replaceChildren(...CU_BASES.map(([b]) => el("div", { class: `cu-base${b === cu.base ? " on" : ""}` }, el("small", {}, b), el("span", {}, calcEngine.baseText(cu.baseAns, b).replace(b === "BIN" ? /(.{4})(?=.)/g : /$^/g, "$1 ")))));
}

// ------------------------------------------------------------- matrices and vectors

function cuPickStore(name) { cuKept("stores").open = name; cuPanel($("cu-panel")); $("cu-panel").querySelector(".cu-field")?.focus(); }
function cuStorePanel(box, kind) {
  const keep = cuKept("stores"), names = ["A", "B", "C", "D"].map((l) => kind + l), matrix = kind === "Mat";
  const open = names.includes(keep.open) ? keep.open : "";
  const chips = el("div", { class: "cu-row" }, ...names.map((n) => cuButton(cu.stores[n] ? `${n} ${matrix ? `${cu.stores[n].m.length}×${cu.stores[n].m[0].length}` : cu.stores[n].w.length}` : n, () => { keep.open = open === n ? "" : n; cuStorePanel(box, kind); }, n === open ? "primary" : "secondary")));
  if (!open) return box.replaceChildren(chips, el("p", { class: "cu-hint" }, `Open ${matrix ? "a matrix" : "a vector"} to set it, then write it in the line: ${matrix ? "MatA×MatB, MatA⁻¹" : "VctA×VctB (cross), VctA·VctB (dot, in OPTN)"}.`));
  const zero = calcEngine.int(0), now = cu.stores[open];
  const [r, c] = matrix ? [now?.m.length || 2, now?.m[0].length || 2] : [1, now?.w.length || 3];
  const cell = (i, j) => (matrix ? now?.m[i]?.[j] : now?.w[j]) || zero;
  const make = (rows, cols, at) => { cu.stores[open] = matrix ? { m: Array.from({ length: rows }, (_, i) => Array.from({ length: cols }, (__, j) => at(i, j))) } : { w: Array.from({ length: cols }, (_, j) => at(0, j)) }; cuSave(); };
  if (!now) make(r, c, () => zero);
  const sizes = (max, min, value, pick, label) => cuChoice(Array.from({ length: max - min + 1 }, (_, i) => [String(i + min), String(i + min)]), String(value), (v) => { pick(Number(v)); cuStorePanel(box, kind); }, label);
  const grid = el("div", { class: "cu-grid", style: `--n: ${c}` });
  for (let i = 0; i < r; i++) for (let j = 0; j < c; j++) {
    const v = cell(i, j);
    const f = cuField(`${open} row ${i + 1}, column ${j + 1}`, v.x ? calcEngine.line(calcEngine.show(calcEngine.sc(v), {}, {})).replace(/\//g, "⌟") : cuFull(v.v));
    f.input.addEventListener("change", () => { try { const n = cuNumber(f.input); const old = cu.stores[open]; make(r, c, (a, b) => (a === i && b === j ? n : matrix ? old.m[a][b] : old.w[b])); f.input.classList.remove("wrong"); } catch (e) { cuSaid(e); f.input.classList.add("wrong"); } });
    grid.append(f.input);
  }
  box.replaceChildren(chips, el("div", { class: "cu-row" }, ...(matrix ? [sizes(4, 1, r, (n) => make(n, c, cell), "Rows"), "×", sizes(4, 1, c, (n) => make(r, n, cell), "Columns")] : [sizes(3, 2, c, (n) => make(1, n, cell), "Dimension")]), cuButton("Done", () => { keep.open = ""; cuStorePanel(box, kind); cuFocus(); })), grid);
}

// ------------------------------------------------------------- statistics

function cuStatData() {
  const keep = cuKept("stat", { kind: "one", rows: [] });
  const two = keep.kind !== "one";
  const list = [];
  for (const row of keep.rows) {
    if (!row.some((c) => c?.trim())) continue;
    const at = (i, blank) => (row[i]?.trim() ? calcEngine.run(row[i], { ...cuEnv({ stat: null }) }).re.v : blank);
    list.push([at(0, 0), two ? at(1, 0) : null, cu.setup.freq ? at(2, 1) : 1]);
  }
  return [list, two ? Number(keep.kind) : 0];
}
// For the line: Σx, x̂ and the rest, worked out when first asked for.
function cuStat() {
  let known = null;
  return (name, x) => {
    if (!known) { const [list, kind] = cuStatData(); if (!list.length) calcEngine.fail("Math ERROR"); known = calcEngine.statOf(calcEngine.statistics(list, kind)); }
    return known(name, x);
  };
}
function cuStatPanel(box) {
  const keep = cuKept("stat", { kind: "one", rows: [] });
  const two = keep.kind !== "one";
  const columns = [["x", 0], ...(two ? [["y", 1]] : []), ...(cu.setup.freq ? [["Freq", 2]] : [])];
  const body = el("tbody");
  const said = el("div", { class: "cu-said" });
  const line = (i) => el("tr", {}, el("th", {}, String(i + 1)), ...columns.map(([name, c]) => {
    const f = cuField(`${name} ${i + 1}`, keep.rows[i]?.[c] || "");
    f.input.addEventListener("input", () => { (keep.rows[i] ||= ["", "", ""])[c] = f.input.value; if (i === body.children.length - 1) body.append(line(i + 1)); });
    f.input.addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); e.stopImmediatePropagation(); const all = [...body.querySelectorAll("input")]; all[all.indexOf(f.input) + columns.length]?.focus(); } }, true);
    return el("td", {}, f.input);
  }));
  for (let i = 0; i <= Math.max(3, keep.rows.length); i++) body.append(line(i));
  const show = () => { // whether there was something to work out
    let good = false;
    try {
      const [list, kind] = cuStatData();
      if (!list.length) return said.replaceChildren(el("p", { class: "cu-hint" }, "Type your data above first.")) || false;
      const { values } = calcEngine.statistics(list, kind);
      const order = two ? ["Rega", "Regb", "Regc", "Regr", ...Object.keys(values).filter((k) => !k.startsWith("Reg"))] : ["x̄", "Σx", "Σx²", "σ²x", "σx", "s²x", "sx", "StatN", "minX", "Q₁", "Med", "Q₃", "maxX"];
      said.replaceChildren(el("dl", { class: "cu-values" }, ...order.filter((k) => values[k] !== undefined).flatMap((k) => [el("dt", {}, { Rega: "a", Regb: "b", Regc: "c", Regr: "r", StatN: "n" }[k] || k), el("dd", {}, cuDecimal(values[k]))])));
      good = true;
    } catch (e) { said.textContent = cuSaid(e); }
    cuSave();
    return good;
  };
  box.replaceChildren(el("div", { class: "cu-row" }, cuChoice([["one", "1-Variable"], ...calcEngine.REGRESSIONS.map(([name], i) => [String(i), name])], keep.kind, (v) => { keep.kind = v; cuSave(); cuStatPanel(box); }, "What to work out"),
    cuButton("Results", () => { if (show()) cuKeep(`${two ? calcEngine.REGRESSIONS[Number(keep.kind)][0] : "1-Variable"}: ${keep.rows.filter((r) => r.some((c) => c?.trim())).map((r) => columns.map(([, c]) => r[c]?.trim() || "0").join(" ")).join(", ")}`, cuNodesSaid([...said.children])); }, "primary"), cuButton("Clear data", () => { keep.rows = []; cuSave(); cuStatPanel(box); })),
  el("div", { class: "cu-scroll short" }, el("table", { class: "cu-table" }, el("thead", {}, el("tr", {}, el("th"), ...columns.map(([n]) => el("th", {}, n)))), body)), said);
}

// ------------------------------------------------------------- distributions

const CU_DISTS = {
  npd: ["Normal PD", ["x", "σ", "μ"], (x, s, m) => calcEngine.normalPdf((x - m) / s) / s], ncd: ["Normal CD", ["Lower", "Upper", "σ", "μ"], (a, b, s, m) => (a > m ? calcEngine.normalCdf((m - a) / s) - calcEngine.normalCdf((m - b) / s) : calcEngine.normalCdf((b - m) / s) - calcEngine.normalCdf((a - m) / s))],
  inv: ["Inverse Normal", ["Area", "σ", "μ"], (p, s, m) => m + s * calcEngine.normalInverse(p)],
  bpd: ["Binomial PD", ["x", "N", "p"], (x, n, p) => calcEngine.binomialPdf(x, n, p)], bcd: ["Binomial CD", ["x", "N", "p"], (x, n, p) => calcEngine.cumulative((k) => calcEngine.binomialPdf(k, n, p), Math.min(x, n))],
  ppd: ["Poisson PD", ["x", "λ"], (x, l) => calcEngine.poissonPdf(x, l)], pcd: ["Poisson CD", ["x", "λ"], (x, l) => calcEngine.cumulative((k) => calcEngine.poissonPdf(k, l), Math.min(x, 1e5))],
};
function cuDistPanel(box) {
  const keep = cuKept("dist", { kind: "npd", "σ": "1", "μ": "0" });
  const [, names, f] = CU_DISTS[keep.kind];
  const list = names[0] === "x"; // several x at once, a list on the Casio
  const fields = names.map((n) => cuKeptField(keep, n, n === "x" ? "x (or several, with commas)" : n));
  cuForm(box, [cuChoice(Object.entries(CU_DISTS).map(([k, [name]]) => [k, name]), keep.kind, (v) => { keep.kind = v; cuDistPanel(box); }, "Distribution")], fields.map((x) => x.row), () => {
    const rest = fields.slice(list ? 1 : 0).map((x) => cuNumber(x.input).v);
    if (names.includes("σ") && !(rest[names.indexOf("σ") - (list ? 1 : 0)] > 0)) calcEngine.fail("Math ERROR");
    if (!list) return [cuAnswer(keep.kind === "inv" ? "xInv" : "P", calcEngine.sc(calcEngine.asReal(f(...rest), 12)), { decimal: true })];
    const xs = (fields[0].input.value.trim() || "0").split(",").slice(0, 45).map((t) => calcEngine.run(t, cuEnv()).re.v);
    if (xs.length === 1) return [cuAnswer("P", calcEngine.sc(calcEngine.asReal(f(xs[0], ...rest), 12)), { decimal: true })];
    return [cuTable(["x", "P"], xs.map((x) => el("tr", {}, el("td", {}, cuDecimal(x)), el("td", {}, cuDecimal(f(x, ...rest))))))];
  }, "Calculate");
}

// ------------------------------------------------------------- tables

function cuTablePanel(box) {
  const keep = cuKept("table", { f: "x²", g: "", from: "1", to: "5", step: "1" });
  const f = cuKeptField(keep, "f", "f(x) ="), g = cuKeptField(keep, "g", "g(x) ="), range = [["from", "Start"], ["to", "End"], ["step", "Step"]].map(([k, l]) => cuKeptField(keep, k, l));
  cuForm(box, [], [f.row, g.row, el("div", { class: "cu-three" }, ...range.map((r) => r.row))], () => {
    const [from, to, step] = range.map((r) => cuNumber(r.input));
    const both = g.input.value.trim(), n = Math.floor((to.v - from.v) / step.v + 1e-9) + 1;
    if (!step.v || !(n >= 1) || n > (both ? 30 : 45)) calcEngine.fail(n > 30 ? "Range ERROR" : "Argument ERROR");
    const trees = [f, g].filter((k) => k.input.value.trim()).map((k) => calcEngine.read(k.input.value));
    const rows = [];
    for (let i = 0, x = from; i < n; i++, x = calcEngine.add(x, step)) {
      rows.push(el("tr", {}, el("td", {}, cuShow(calcEngine.sc(x), {})), ...trees.map((t) => { let v; try { v = cuShow(calcEngine.run(t, cuEnv({ vars: { ...cu.vars, x: calcEngine.sc(x) } })), {}); } catch (e) { v = cuSaid(e) && "ERROR"; } return el("td", {}, v); })));
    }
    return [cuTable(["x", "f(x)", ...(both ? ["g(x)"] : [])], rows)];
  }, "Make the table");
}

// ------------------------------------------------------------- equations

const CU_LETTERS = ["x", "y", "z", "t"];
function cuCoefficients(keep, id, labels, n) { // a row of boxes, kept under id
  const rows = labels.map((names, i) => names.map((name, j) => { const f = cuKeptField(keep, `${id}${i}${j}`, name); f.input.placeholder = "0"; return f; }));
  return [rows, el("div", { class: "cu-grid", style: `--n: ${n}` }, ...rows.flat().map((f) => f.row))];
}
const cuPowerNames = (n) => Array.from({ length: n + 1 }, (_, i) => (n - i > 1 ? `x${"⁰¹²³⁴"[n - i]}` : n - i ? "x" : "number"));
function cuEqnPanel(box) {
  const keep = cuKept("eqn", { kind: "s2" });
  const n = Number(keep.kind[1]), poly = keep.kind[0] === "p";
  const [rows, grid] = poly ? cuCoefficients(keep, keep.kind, [cuPowerNames(n)], n + 1) : cuCoefficients(keep, keep.kind, Array.from({ length: n }, () => [...CU_LETTERS.slice(0, n), "="]), n + 1);
  const kinds = [...[2, 3, 4].map((k) => [`s${k}`, `Simultaneous, ${k} unknowns`]), ...[2, 3, 4].map((k) => [`p${k}`, `Polynomial, degree ${k}`])];
  cuForm(box, [cuChoice(kinds, keep.kind, (v) => { keep.kind = v; cuEqnPanel(box); }, "Kind of equation"), el("p", { class: "cu-hint" }, poly ? "What stands before each power, adding up to 0." : "One equation a row: what stands before each letter, then what it equals.")], [grid], () => {
    const c = rows.map((r) => r.map((f) => cuNumber(f.input)));
    if (!poly) {
      const s = calcEngine.simultaneous(c);
      return typeof s === "string" ? [s] : s.map((v, i) => cuAnswer(CU_LETTERS[i], calcEngine.sc(v)));
    }
    if (!c[0][0].v) calcEngine.fail("Math ERROR");
    const out = calcEngine.roots(c[0]).map((r, i) => cuAnswer(`x${"₁₂₃₄"[i]}`, r));
    // Where it turns: a quadratic's one point, a cubic's two.
    if (n < 4) {
      const E = calcEngine, slope = c[0].slice(0, -1).map((k, i) => E.mul(k, E.int(n - i)));
      const at = E.roots(slope).filter((r) => !r.im).map((r) => r.re);
      if (n === 2 || (at.length === 2 && at[0].v !== at[1].v)) for (const x of at) {
        const y = c[0].reduce((s, k) => E.add(E.mul(s, x), k), E.int(0));
        const low = n === 2 ? c[0][0].v > 0 : (x === at[0]) === (c[0][0].v > 0);
        out.push(el("div", { class: "cu-extreme" }, el("small", {}, `Local ${low ? "minimum" : "maximum"}`), cuAnswer("x", E.sc(x)), cuAnswer("y", E.sc(y))));
      }
    }
    return out;
  });
}

// ------------------------------------------------------------- inequalities, ratios

function cuIneqPanel(box) {
  const keep = cuKept("ineq", { n: "2", op: ">" });
  const n = Number(keep.n);
  const [rows, grid] = cuCoefficients(keep, `d${n}`, [cuPowerNames(n)], n + 1);
  cuForm(box, [el("div", { class: "cu-row" }, cuChoice(["2", "3", "4"].map((d) => [d, `Degree ${d}`]), keep.n, (v) => { keep.n = v; cuIneqPanel(box); }, "Degree"), cuChoice([">", "<", "≥", "≤"].map((o) => [o, `${o} 0`]), keep.op, (v) => { keep.op = v; cu.panelGo(true); }, "Compared with 0"))], [grid], () => {
    const co = rows[0].map((f) => cuNumber(f.input));
    if (!co[0].v) calcEngine.fail("Math ERROR");
    const s = calcEngine.inequality(co, keep.op);
    if (typeof s === "string") return [s];
    const less = ["mo", keep.op === ">" || keep.op === "<" ? "<" : "≤"], one = (v) => calcEngine.show(calcEngine.sc(v), cuEnv(), { decimal: !cu.setup.exact });
    return s.map(({ from, to }) => el("div", { class: "cu-answer" }, cuMath(from && to && from.v === to.v ? ["mrow", ["mi", "x"], ["mo", "="], one(from)] : ["mrow", ...(from ? [one(from), less] : []), ["mi", "x"], ...(to ? [less, one(to)] : [])])));
  });
}
function cuRatioPanel(box) {
  const keep = cuKept("ratio", { kind: "d" });
  const last = keep.kind === "d" ? "D" : "C";
  const f = ["A", "B", last].map((k) => cuKeptField(keep, k, k));
  cuForm(box, [cuChoice([["d", "A : B = X : D"], ["c", "A : B = C : X"]], keep.kind, (v) => { keep.kind = v; cuRatioPanel(box); }, "Ratio")], f.map((x) => x.row), () => {
    const [a, b, c] = f.map((x) => cuNumber(x.input)), E = calcEngine;
    if (!a.v || !b.v || !c.v) E.fail("Math ERROR");
    return [cuAnswer("X", E.sc(keep.kind === "d" ? E.div(E.mul(a, c), b) : E.div(E.mul(b, c), a)))];
  });
}

// ------------------------------------------------------------- the spreadsheet

const CU_COLS = "ABCDE", CU_ROWS = 45;
// A cell's number: text starting with = is a formula over other cells.
function cuCell(cells, name, seen = new Set(), known = new Map()) {
  if (known.has(name)) return known.get(name);
  if (seen.has(name)) calcEngine.fail("Circular ERROR");
  const text = (cells[name] || "").trim();
  if (!text) return null;
  const inside = new Set(seen).add(name);
  const number = (ref) => { const v = cuCell(cells, ref, inside, known); return v === null ? 0 : v; };
  const put = (v) => `(${cuFull(v)})`;
  let formula = text.replace(/^=/, "");
  if (text[0] === "=") {
    formula = formula.replace(/\$?([A-E])\$?(\d{1,2}):\$?([A-E])\$?(\d{1,2})/g, (_, c1, r1, c2, r2) => {
      const out = [];
      for (let c = CU_COLS.indexOf(c1); c <= CU_COLS.indexOf(c2); c++) for (let r = Number(r1); r <= Number(r2) && r <= CU_ROWS; r++) if ((cells[CU_COLS[c] + r] || "").trim()) out.push(put(number(CU_COLS[c] + r)));
      return out.join(",") || "0";
    }).replace(/\$?([A-E])\$?(\d{1,2})(?!\d)/g, (_, c, r) => { if (Number(r) < 1 || Number(r) > CU_ROWS) calcEngine.fail("Range ERROR"); return put(number(c + r)); });
  }
  const v = calcEngine.run(formula, cuEnv({ stat: null }));
  if (!v.re || v.im) calcEngine.fail("Math ERROR");
  known.set(name, v.re.v);
  return v.re.v;
}
// A formula moved by so many columns and rows: A1 moves along, $A$1 stays.
const cuShift = (text, dc, dr) => text.replace(/(\$?)([A-E])(\$?)(\d{1,2})/g, (_, fc, c, fr, r) => {
  const col = fc ? CU_COLS.indexOf(c) : CU_COLS.indexOf(c) + dc, line = fr ? Number(r) : Number(r) + dr;
  if (!CU_COLS[col] || line < 1 || line > CU_ROWS) calcEngine.fail("Range ERROR");
  return `${fc}${CU_COLS[col]}${fr}${line}`;
});
function cuSheetPanel(box) {
  const cells = cuKept("sheet");
  const boxes = new Map();
  const formula = el("div", { class: "cu-hint", id: "cu-cell" }, "A formula starts with =, as in =A1+2 or =Sum(A1:A5).");
  const draw = () => {
    const known = new Map();
    for (const [name, input] of boxes) {
      if (input === document.activeElement) continue;
      let shown = "", bad = false;
      if (cells[name]) try { shown = cuDecimal(cuCell(cells, name, new Set(), known)); } catch (e) { shown = cuSaid(e).replace(" ERROR", ""); bad = true; }
      input.value = shown;
      input.classList.toggle("wrong", bad);
    }
  };
  const row = (r) => el("tr", {}, el("th", {}, String(r)), ...[...CU_COLS].map((c, i) => {
    const name = c + r, f = cuField(name);
    f.input.addEventListener("focus", () => { f.input.value = cells[name] || ""; formula.textContent = name; });
    f.input.addEventListener("input", () => { if (f.input.value.trim()) cells[name] = f.input.value; else delete cells[name]; });
    f.input.addEventListener("change", () => { if (cells[name]?.trim()[0] === "=") try { const v = cuCell(cells, name); cuKeep(cells[name].trim(), cuDecimal(v), v); } catch { /* not a sum yet */ } });
    f.input.addEventListener("blur", () => { cuSave(); setTimeout(draw); });
    f.input.addEventListener("keydown", (e) => {
      const by = { Enter: [0, 1], ArrowDown: [0, 1], ArrowUp: [0, -1] }[e.key];
      if (!by) return;
      e.preventDefault();
      e.stopImmediatePropagation();
      boxes.get((CU_COLS[i + by[0]] || c) + (r + by[1]))?.focus();
    }, true);
    boxes.set(name, f.input);
    return el("td", {}, f.input);
  }));
  box.replaceChildren(formula, cuTable(["", ...CU_COLS], Array.from({ length: CU_ROWS }, (_, i) => row(i + 1)), "tall sheet-grid"));
  cu.panelGo = () => draw();
  draw();
}
function cuSheetFill() {
  const text = el("input", { class: "field-input", type: "text", placeholder: "=A1×2", "aria-label": "Formula or value" }), range = el("input", { class: "field-input", type: "text", placeholder: "B1:B10", "aria-label": "Cells to fill" });
  const said = el("p", { class: "cu-hint" }, "Written for the first cell; it moves along for the others, unless $ holds it.");
  const form = el("form", {}, text, range, said, el("div", { class: "dialog-actions" }, cuButton("Cancel", closeModal), el("button", { type: "submit", class: "mu-button primary" }, "Fill")));
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const m = /^([A-E])(\d{1,2}):([A-E])(\d{1,2})$/.exec(range.value.trim().toUpperCase());
    if (!m || !text.value.trim()) { said.textContent = "Cells like B1:B10, please."; return; }
    const cells = cuKept("sheet"), made = {};
    try {
      for (let c = CU_COLS.indexOf(m[1]); c <= CU_COLS.indexOf(m[3]); c++) for (let r = Number(m[2]); r <= Math.min(Number(m[4]), CU_ROWS); r++) made[CU_COLS[c] + r] = text.value.trim()[0] === "=" ? cuShift(text.value.trim(), c - CU_COLS.indexOf(m[1]), r - Number(m[2])) : text.value.trim();
    } catch (err) { said.textContent = cuSaid(err); return; }
    Object.assign(cells, made);
    cuSave();
    closeModal();
    cuDraw();
  });
  openModal(el("div", { class: "dialog material cu-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Fill formula" }, el("h2", {}, "Fill formula"), form));
  text.focus();
}
