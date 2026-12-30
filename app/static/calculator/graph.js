// The graphing calculator, after the fx-CG50: graphs of every kind with
// G-Solve, trace, zoom, sketching, sliders (its Dyna Graph) and a table;
// conics, recursion, statistics graphs, tests, more distributions, money and
// 3D graphs. Its Run-Matrix, Equation, Spreadsheet and Table are the
// Scientific one's (modes.js). The maths is in engine.js and more.js.
// Uses cu, cuTool, cuKey, cuKeysTop, cuKeysLow, cuField, cuNumber, cuMenu,
// cuViewMenu, cuMode, cuSaid, cuSave, cuEnv, cuFull, cuChoice, cuButton,
// cuTable, cuKept, cuKeptField, cuForm, cuDecimal, cuStatPanel, cuStatData,
// cuShow, cuLetters, cuDraw, calcEngine, calcMore, openMenu, $, el, svg, isOpen.
"use strict";

const CU_APPS = [["graph", "Graph", "∿"], ["table", "Table", "▤"], ["conic", "Conic Graphs", "⬭"], ["recur", "Recursion", "aₙ"], ["sgraph", "Statistics", "▂▅▇"], ["tests", "Tests and intervals", "H₀"], ["dists", "Distributions", "χ²"], ["money", "Financial", "$"], ["three", "3D Graph", "◫"],
  ["@complex", "Run (complex too)", "×÷"], ["@matrix", "Matrix", "[ ]"], ["@eqn", "Equation", "x=0"], ["@sheet", "Spreadsheet", "▦"]];
const CU_COLORS = ["#5ab0ff", "#ff6b6b", "#5fd38a", "#d58bff", "#ffc65c", "#4fd6d6", "#ff9ad0", "#c3c7d1"];
const CU_KINDS = [["y", "y ="], ["r", "r ="], ["p", "x(t), y(t)"], ["x", "x ="], [">", "y >"], ["<", "y <"], ["≥", "y ≥"], ["≤", "y ≤"]];
const CU_WIN = { x0: -6.3, x1: 6.3, y0: -3.1, y1: 3.1 };
let cuPlaying = null; // the slider that's moving by itself

function cuGraphDraw(box) {
  clearInterval(cuPlaying);
  cuPlaying = null;
  const keep = cuKept("gapp", { app: "graph", pad: true });
  const app = CU_APPS.find(([id]) => id === keep.app && id[0] !== "@") || CU_APPS[0];
  const panel = el("div", { class: "cu-panel", id: "cu-panel" });
  const menu = el("button", { type: "button", class: "cu-pick" }, app[1], " ▾");
  menu.addEventListener("click", cuGraphMenu);
  const unit = el("button", { type: "button", class: "cu-pick cu-unit", title: "Angle unit of the graphs" }, cuGraphAngle() === "R" ? "Rad" : "Deg");
  unit.addEventListener("click", () => { keep.angle = cuGraphAngle() === "R" ? "D" : "R"; cuDraw(); });
  const keys = el("button", { type: "button", class: "cu-pick", "aria-pressed": String(keep.pad) }, "Keys");
  keys.addEventListener("click", () => { keep.pad = !keep.pad; cuDraw(); });
  box.classList.toggle("padless", !keep.pad);
  box.replaceChildren(el("div", { class: "cu-screen formed" }, el("div", { class: "cu-tools" }, cuTool("switch", "Which calculator", cuViewMenu), menu, el("span", { class: "cu-status", id: "cu-status" }), unit, keys), panel),
    ...(keep.pad ? [el("div", { class: "cu-pad" }, el("div", { class: "cu-keys six" }, ...cuKeysTop().map(cuKey)), el("div", { class: "cu-keys five" }, ...cuKeysLow().map(cuKey)))] : []));
  ({ graph: cuGraphPanel, table: cuTablePanel, conic: cuConicPanel, recur: cuRecurPanel, sgraph: cuStatGraph, tests: cuTestsPanel, dists: cuDistsPanel, money: cuMoneyPanel, three: cuThreePanel })[app[0]](panel);
}
const cuGraphAngle = () => cu.data.gapp?.angle || "R";
function cuGraphMenu(e) {
  cuMenu(e, CU_APPS.map(([id, name]) => ({ label: id[0] === "@" ? `${name} (Scientific)` : name, checked: id === cu.data.gapp.app, run: () => { if (id[0] === "@") return cuMode(id.slice(1)); cu.data.gapp.app = id; cuDraw(); } })));
}

// ------------------------------------------------------------- the plot

// A plane to draw on: axes, dragging, the wheel, two fingers. keep.win is
// what's in sight. paint(p) draws, p.X and p.Y turn numbers into places.
function cuPlot(keep, paint, { trace = null, still = false } = {}) {
  keep.win = { ...CU_WIN, ...keep.win };
  const canvas = el("canvas", { class: "cu-canvas", tabindex: "0", role: "img", "aria-label": "Graph" });
  const p = { canvas, get win() { return keep.win; } };
  let queued = false;
  p.draw = () => {
    if (queued) return;
    queued = true;
    requestAnimationFrame(() => { queued = false; if (canvas.isConnected) now(); });
  };
  function now() {
    const w = canvas.clientWidth, h = canvas.clientHeight, dpr = window.devicePixelRatio || 1, g = canvas.getContext("2d");
    if (!w || !h || !g) return;
    if (canvas.width !== Math.round(w * dpr) || canvas.height !== Math.round(h * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    g.clearRect(0, 0, w, h);
    const { x0, x1, y0, y1 } = keep.win;
    Object.assign(p, { g, w, h, X: (x) => ((x - x0) / (x1 - x0)) * w, Y: (y) => h - ((y - y0) / (y1 - y0)) * h, xAt: (px) => x0 + (px / w) * (x1 - x0), yAt: (py) => y0 + ((h - py) / h) * (y1 - y0) });
    cuAxes(p);
    paint(p);
  }
  const zoom = (k, px, py) => {
    const { x0, x1, y0, y1 } = keep.win, cx = px === undefined ? (x0 + x1) / 2 : p.xAt(px), cy = py === undefined ? (y0 + y1) / 2 : p.yAt(py);
    const next = { x0: cx - (cx - x0) * k, x1: cx + (x1 - cx) * k, y0: cy - (cy - y0) * k, y1: cy + (y1 - cy) * k };
    if (next.x1 - next.x0 < 1e-9 || next.x1 - next.x0 > 1e12) return;
    keep.win = next;
    p.draw();
    later();
  };
  let timer = null;
  const later = () => { clearTimeout(timer); timer = setTimeout(cuSave, 600); };
  p.zoom = zoom;
  p.look = (win) => { keep.win = { ...keep.win, ...win }; p.draw(); later(); };
  p.square = () => { const { x0, x1, y0, y1 } = keep.win, half = ((x1 - x0) * canvas.clientHeight) / canvas.clientWidth / 2, c = (y0 + y1) / 2; p.look({ y0: c - half, y1: c + half }); };
  if (still) { new ResizeObserver(p.draw).observe(canvas); return p; }
  const at = (e) => { const r = canvas.getBoundingClientRect(); return [((e.clientX - r.left) / r.width) * canvas.clientWidth, ((e.clientY - r.top) / r.height) * canvas.clientHeight]; };
  const down = new Map();
  canvas.addEventListener("wheel", (e) => { e.preventDefault(); e.stopPropagation(); if (p.g) zoom(e.deltaY > 0 ? 1.15 : 1 / 1.15, ...at(e)); }, { passive: false });
  canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture?.(e.pointerId); down.set(e.pointerId, at(e)); });
  canvas.addEventListener("pointermove", (e) => {
    if (!p.g) return;
    const here = at(e), was = down.get(e.pointerId);
    if (!was) return trace?.(p, here[0], here[1]);
    const other = [...down].find(([id]) => id !== e.pointerId)?.[1];
    if (other) {
      const d = (a) => Math.max(10, Math.hypot(a[0] - other[0], a[1] - other[1]));
      zoom(d(was) / d(here), (here[0] + other[0]) / 2, (here[1] + other[1]) / 2);
    } else {
      const { x0, x1, y0, y1 } = keep.win, dx = ((here[0] - was[0]) / p.w) * (x1 - x0), dy = ((here[1] - was[1]) / p.h) * (y1 - y0);
      p.look({ x0: x0 - dx, x1: x1 - dx, y0: y0 + dy, y1: y1 + dy });
    }
    down.set(e.pointerId, here);
  });
  for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, (e) => { down.delete(e.pointerId); if (t === "pointerup" && p.g) trace?.(p, ...at(e)); });
  canvas.addEventListener("keydown", (e) => {
    const step = { ArrowLeft: -1, ArrowRight: 1 }[e.key];
    if (step && trace && p.g) trace(p, null, null, step); else if (e.key === "+" || e.key === "-") zoom(e.key === "+" ? 0.8 : 1.25); else return;
    e.preventDefault();
    e.stopPropagation();
  });
  new ResizeObserver(p.draw).observe(canvas);
  return p;
}
const cuNice = (span, count) => { const raw = span / count, p = 10 ** Math.floor(Math.log10(raw)), m = raw / p; return (m < 1.5 ? 1 : m < 3.5 ? 2 : m < 7.5 ? 5 : 10) * p; };
function cuAxes({ g, w, h, X, Y, win: { x0, x1, y0, y1 } }) {
  const sx = cuNice(x1 - x0, w / 70), sy = cuNice(y1 - y0, h / 45), text = (v, s) => String(Number(v.toFixed(Math.max(0, Math.min(12, -Math.floor(Math.log10(s))))))).replace("-", "−");
  const ax = Math.min(Math.max(Y(0), 0), h), ay = Math.min(Math.max(X(0), 0), w);
  g.font = "11px system-ui, sans-serif";
  g.fillStyle = "rgb(255 255 255 / 0.5)";
  g.lineWidth = 1;
  g.strokeStyle = "rgb(255 255 255 / 0.09)";
  g.beginPath();
  for (let i = Math.ceil(x0 / sx); i * sx <= x1; i++) { const x = X(i * sx); g.moveTo(x, 0); g.lineTo(x, h); if (i) g.fillText(text(i * sx, sx), x + 3, Math.min(ax + 13, h - 4)); }
  for (let i = Math.ceil(y0 / sy); i * sy <= y1; i++) { const y = Y(i * sy); g.moveTo(0, y); g.lineTo(w, y); if (i) g.fillText(text(i * sy, sy), Math.min(ay + 4, w - 34), y - 3); }
  g.stroke();
  g.strokeStyle = "rgb(255 255 255 / 0.45)";
  g.beginPath();
  g.moveTo(0, ax); g.lineTo(w, ax); g.moveTo(ay, 0); g.lineTo(ay, h);
  g.stroke();
}
// y = f(x) (or x = f(y), sideways), broken where it has no value or jumps.
function cuCurve(p, f, color, { sideways = false, width = 2.2, dash = [] } = {}) {
  const { g, w, h } = p, long = sideways ? h : w, high = sideways ? w : h;
  const value = (t) => f(sideways ? p.yAt(t) : p.xAt(t)), place = (v) => (sideways ? p.X(v) : p.Y(v));
  g.strokeStyle = color; g.lineWidth = width; g.lineJoin = "round"; g.setLineDash(dash);
  g.beginPath();
  let last = null;
  for (let t = 0; t <= long; t++) {
    const v = value(t);
    let q = Number.isFinite(v) ? place(v) : null;
    if (q !== null) {
      let joined = last !== null;
      if (joined && Math.abs(q - last) > high / 2) { const m = place(value(t - 0.5)); joined = m >= Math.min(q, last) && m <= Math.max(q, last) && Math.abs(q - last) < high * 40; }
      q = Math.max(-high * 9, Math.min(high * 10, q));
      if (joined) g.lineTo(...(sideways ? [q, t] : [t, q])); else g.moveTo(...(sideways ? [q, t] : [t, q]));
    }
    last = q;
  }
  g.stroke();
  g.setLineDash([]);
}
function cuPath(p, x, y, from, to, color, steps = 1500) {
  const { g } = p;
  g.strokeStyle = color; g.lineWidth = 2.2; g.lineJoin = "round";
  g.beginPath();
  let on = false;
  for (let i = 0; i <= steps; i++) {
    const t = from + ((to - from) * i) / steps, a = p.X(x(t)), b = p.Y(y(t));
    if (!Number.isFinite(a) || !Number.isFinite(b) || Math.abs(a) > 1e6 || Math.abs(b) > 1e6) { on = false; continue; }
    if (on) g.lineTo(a, b); else g.moveTo(a, b);
    on = true;
  }
  g.stroke();
}
function cuDot(p, x, y, color = "#fff", r = 4) { const { g } = p; g.fillStyle = color; g.beginPath(); g.arc(p.X(x), p.Y(y), r, 0, 7); g.fill(); }
const cuAt = (x, y) => `(${cuDecimal(calcEngine.tidy(x, 10))}, ${cuDecimal(calcEngine.tidy(y, 10))})`;

// ------------------------------------------------------------- Graph

// θ and t mean the same as x in what r and x(t), y(t) are made from.
const cuAsX = (n) => (Array.isArray(n) ? (n[0] === "name" && (n[1] === "t" || n[1] === "θ") ? ["name", "x"] : n.map(cuAsX)) : n);
function cuFunction(text, vars) {
  if (!text?.trim()) return null;
  try { return calcEngine.fast(cuAsX(calcEngine.read(text)), { angle: cuGraphAngle(), vars }); } catch (e) { cuSaid(e); return undefined; }
}
const cuTurn = () => (cuGraphAngle() === "R" ? 2 * Math.PI : 360);

function cuGraphPanel(box) {
  const keep = cuKept("graph", { list: [{ kind: "y", text: "", on: true }], letters: {}, sketch: [] });
  const said = el("div", { class: "cu-said small", role: "status" });
  const vars = () => Object.fromEntries(Object.entries(keep.letters).map(([k, v]) => [k, calcEngine.sc({ v, x: null })]));
  let made = [], marks = [], shade = null, traced = null;
  const color = (i) => CU_COLORS[i % CU_COLORS.length];
  let make = () => { const v = { ...cu.vars, ...vars() }; made = keep.list.map((f) => ({ ...f, f: cuFunction(f.text, v), f2: f.kind === "p" ? cuFunction(f.text2, v) : null })); };
  // Those that are y of x: what G-Solve works on.
  const ofX = () => made.map((m, i) => ({ ...m, i })).filter((m) => m.on && m.f && !["r", "p", "x"].includes(m.kind));

  const plot = cuPlot(keep, (p) => {
    const { g, w, h } = p;
    made.forEach((m, i) => {
      if (!m.on || !m.f) return;
      const c = color(i);
      if (m.kind === "r") { const k = (2 * Math.PI) / cuTurn(); return cuPath(p, (t) => m.f(t) * Math.cos(t * k), (t) => m.f(t) * Math.sin(t * k), 0, cuTurn() * (keep.turns || 1), c, 2000 * (keep.turns || 1)); }
      if (m.kind === "p") return m.f2 && cuPath(p, m.f, m.f2, keep.t0 ?? 0, keep.t1 ?? cuTurn(), c, 2000);
      if (m.kind === "x") return cuCurve(p, m.f, c, { sideways: true });
      if (m.kind !== "y") {
        g.fillStyle = c; g.globalAlpha = 0.2;
        for (let t = 0; t < w; t += 2) { const v = m.f(p.xAt(t + 1)); if (Number.isFinite(v)) { const y = Math.max(0, Math.min(h, p.Y(v))); if (">≥".includes(m.kind)) g.fillRect(t, 0, 2, y); else g.fillRect(t, y, 2, h - y); } }
        g.globalAlpha = 1;
      }
      cuCurve(p, m.f, c, { dash: m.kind === ">" || m.kind === "<" ? [6, 5] : [] });
    });
    for (const s of keep.sketch) {
      if (s.inverse !== undefined) { const m = made[s.inverse]; if (m?.f) cuCurve(p, m.f, "#fff", { sideways: true, width: 1.4, dash: [4, 4] }); }
      else if (s.slope === null) { g.strokeStyle = "#fff"; g.lineWidth = 1.4; g.beginPath(); g.moveTo(p.X(s.x), 0); g.lineTo(p.X(s.x), h); g.stroke(); }
      else cuCurve(p, (x) => s.y + s.slope * (x - s.x), "#fff", { width: 1.4 });
    }
    if (shade) {
      g.fillStyle = "#fff"; g.globalAlpha = 0.25;
      const a = p.X(Math.min(shade.a, shade.b)), b = p.X(Math.max(shade.a, shade.b)), zero = p.Y(0);
      for (let t = Math.max(0, a); t < Math.min(w, b); t++) { const y = p.Y(shade.f(p.xAt(t))); if (Number.isFinite(y)) g.fillRect(t, Math.min(y, zero), 1, Math.abs(y - zero)); }
      g.globalAlpha = 1;
    }
    for (const [x, y] of marks) cuDot(p, x, y);
    if (traced) { cuDot(p, traced.x, traced.y, color(traced.i), 5); $("cu-status").textContent = cuAt(traced.x, traced.y); }
  }, { trace: (p, px, py, step) => {
    const list = ofX();
    if (!list.length) return;
    if (step) { const t = traced || { i: list[0].i, x: (keep.win.x0 + keep.win.x1) / 2 }, m = made[t.i]?.f ? t.i : list[0].i, x = t.x + (step * (keep.win.x1 - keep.win.x0)) / 200; traced = { i: m, x, y: made[m].f(x) }; }
    else {
      const x = p.xAt(px), best = list.map((m) => ({ i: m.i, x, y: m.f(x) })).filter((m) => Number.isFinite(m.y)).sort((a, b) => Math.abs(p.Y(a.y) - py) - Math.abs(p.Y(b.y) - py))[0];
      if (!best) return;
      traced = best;
    }
    p.draw();
  } });

  const answer = (title, list, note = "") => { // points found: marked, and written down
    // 0 is 0, not the 10⁻¹¹ that rounding leaves, measured against what's in sight.
    const w = keep.win, zero = (v, span) => (Math.abs(v) < span * 1e-9 ? 0 : v);
    list = list.map((r) => (r.at ? { ...r, at: [zero(r.at[0], w.x1 - w.x0), zero(r.at[1], w.y1 - w.y0)] } : r));
    marks = list.map((r) => r.at).filter(Boolean);
    if (list.length) cuKeep(`${title}: ${ofX().map((m) => m.text).join(", ")}`, list.map((r) => r.text || cuAt(...r.at)).join(", "));
    said.replaceChildren(el("b", {}, title), ...(list.length ? list.map((r) => el("div", { class: "cu-found" }, ...(r.i === undefined ? [] : [cuSwatch(color(r.i))]), r.text || cuAt(...r.at))) : [el("span", { class: "cu-hint" }, "None in sight. Zoom out, or move there.")]), ...(note ? [el("p", { class: "cu-hint" }, note)] : []));
    plot.draw();
  };
  const range = () => [keep.win.x0, keep.win.x1];
  const every = (find) => ofX().flatMap((m) => find(m.f, ...range()).map((x) => ({ at: [x, m.f(x)], i: m.i })));
  const which = (e, go) => { const list = ofX(); if (!list.length) return answer("Nothing to work on", [], "Write a function of x first."); if (list.length === 1) return go(list[0]); openMenu(e.x, e.y, list.map((m) => ({ label: `y${m.i + 1} = ${m.text}`, run: () => go(m) }))); };
  // A question or two under the graph, answered in place.
  const ask = (names, go) => {
    const fields = names.map(([label, v]) => cuField(label, v));
    const run = () => { try { go(...fields.map((f) => cuNumber(f.input).v)); } catch (e) { said.append(el("p", { class: "cu-hint" }, cuSaid(e))); } };
    cu.panelGo = (quiet) => { if (quiet !== true) run(); };
    said.replaceChildren(el("div", { class: "cu-three" }, ...fields.map((f) => f.row), cuButton("Go", run, "primary")));
    fields[0].input.focus();
  };
  const solveMenu = (e) => {
    const r = e.currentTarget.getBoundingClientRect(), here = { x: r.left, y: r.bottom + 4 };
    shade = null;
    cuMenu(e, [
      { label: "ROOT: where it's zero", run: () => answer("Roots", every(calcMore.zeros)) }, { label: "MAX: high points", run: () => answer("Maxima", every((f, a, b) => calcMore.turns(f, a, b, -1))) }, { label: "MIN: low points", run: () => answer("Minima", every((f, a, b) => calcMore.turns(f, a, b, 1))) },
      { label: "Y-ICEPT: at x = 0", run: () => answer("Crossing the y-axis", ofX().map((m) => ({ at: [0, m.f(0)], i: m.i })).filter((m) => Number.isFinite(m.at[1]))) },
      { label: "ISECT: where they meet", run: () => { const l = ofX(); answer("Intersections", l.flatMap((a, i) => l.slice(i + 1).flatMap((b) => calcMore.zeros((x) => a.f(x) - b.f(x), ...range()).map((x) => ({ at: [x, a.f(x)] }))))); } },
      { label: "Y-CAL: y at an x", run: () => ask([["x", "1"]], (x) => answer(`At x = ${cuDecimal(x)}`, ofX().map((m) => ({ at: [x, m.f(x)], i: m.i })).filter((m) => Number.isFinite(m.at[1])))) },
      { label: "X-CAL: x at a y", run: () => ask([["y", "1"]], (y) => answer(`At y = ${cuDecimal(y)}`, every((f, a, b) => calcMore.zeros((x) => f(x) - y, a, b)))) },
      { label: "∫dx: the area", run: () => which(here, (m) => ask([["Lower", "0"], ["Upper", "1"]], (a, b) => { const v = calcEngine.tidy(calcEngine.integrate(m.f, a, b), 11); shade = { f: m.f, a, b }; answer(`∫ of y${m.i + 1}, from ${cuDecimal(a)} to ${cuDecimal(b)}`, [{ text: `= ${cuDecimal(v)}`, i: m.i }]); })) },
    ]);
  };
  const sketchMenu = (e) => {
    const r = e.currentTarget.getBoundingClientRect(), here = { x: r.left, y: r.bottom + 4 };
    const line = (normal) => which(here, (m) => ask([["At x", traced ? cuFull(calcEngine.tidy(traced.x, 4)) : "1"]], (x) => {
      const d = calcEngine.derive(m.f, x), slope = normal ? (d ? -1 / d : null) : d, y = m.f(x);
      keep.sketch.push({ x, y, slope });
      answer(normal ? "Normal" : "Tangent", [{ at: [x, y], i: m.i, text: slope === null ? `x = ${cuDecimal(x)}` : `y = ${cuDecimal(calcEngine.tidy(slope, 10))}x ${y - slope * x < 0 ? "−" : "+"} ${cuDecimal(calcEngine.tidy(Math.abs(y - slope * x), 10))}` }]);
      cuSave();
    }));
    cuMenu(e, [{ label: "Tangent", run: () => line(false) }, { label: "Normal", run: () => line(true) }, { label: "Inverse", run: () => which(here, (m) => { keep.sketch.push({ inverse: m.i }); cuSave(); plot.draw(); }) },
      { label: "Vertical line", run: () => ask([["x", "1"]], (x) => { keep.sketch.push({ x, slope: null }); cuSave(); plot.draw(); }) }, { label: "Clear the sketch", destructive: true, run: () => { keep.sketch = []; marks = []; shade = null; said.replaceChildren(); cuSave(); plot.draw(); } }]);
  };
  const fit = () => {
    const ys = ofX().flatMap((m) => Array.from({ length: 200 }, (_, i) => m.f(keep.win.x0 + ((keep.win.x1 - keep.win.x0) * i) / 199))).filter(Number.isFinite).sort((a, b) => a - b);
    if (!ys.length) return;
    // The outermost few left out, so a pole doesn't flatten the rest.
    const lo = ys[Math.floor(ys.length * 0.02)], hi = ys[Math.ceil(ys.length * 0.98) - 1], pad = (hi - lo || 2) * 0.12;
    plot.look({ y0: lo - pad, y1: hi + pad });
  };
  const zoomMenu = (e) => cuMenu(e, [{ label: "In", run: () => plot.zoom(0.5) }, { label: "Out", run: () => plot.zoom(2) }, { label: "Auto: fit the height", run: fit }, { label: "Square: circles look round", run: plot.square }, { label: "Standard (−10 to 10)", run: () => plot.look({ x0: -10, x1: 10, y0: -10, y1: 10 }) }, { label: "Initial", run: () => plot.look(CU_WIN) },
    { label: "Trig", run: () => plot.look({ x0: -1.5 * cuTurn(), x1: 1.5 * cuTurn(), y0: -1.6, y1: 1.6 }) }, { label: "V-Window: type it", run: () => ask([["Xmin", cuFull(calcEngine.tidy(keep.win.x0, 6))], ["Xmax", cuFull(calcEngine.tidy(keep.win.x1, 6))], ["Ymin", cuFull(calcEngine.tidy(keep.win.y0, 6))], ["Ymax", cuFull(calcEngine.tidy(keep.win.y1, 6))]], (x0, x1, y0, y1) => { if (!(x1 > x0 && y1 > y0)) calcEngine.fail("Range ERROR"); plot.look({ x0, x1, y0, y1 }); }) },
    ...(keep.list.some((f) => f.kind === "p") ? [{ label: "T from and to", run: () => ask([["Tmin", cuFull(keep.t0 ?? 0)], ["Tmax", cuFull(calcEngine.tidy(keep.t1 ?? cuTurn(), 10))]], (a, b) => { keep.t0 = a; keep.t1 = b; cuSave(); plot.draw(); }) }] : []),
    ...(keep.list.some((f) => f.kind === "r") ? [{ label: "Turns of θ", items: [1, 2, 3, 6, 12].map((n) => ({ label: String(n), checked: (keep.turns || 1) === n, run: () => { keep.turns = n; cuSave(); plot.draw(); } })) }] : [])]);

  // The functions, and a slider for each letter in them.
  const list = el("div", { class: "cu-functions" }), sliders = el("div", { class: "cu-sliders" });
  const changed = () => { make(); marks = []; shade = null; plot.draw(); cuSave(); letters(); };
  function letters() {
    const used = [...new Set(keep.list.filter((f) => f.on).flatMap((f) => [f.text, f.kind === "p" ? f.text2 : ""]).flatMap((t) => { try { return t?.trim() ? cuLetters(calcEngine.read(t)) : []; } catch { return []; } }))].filter((l) => !["x", "y", "z"].includes(l)).sort();
    if (sliders.dataset.for === used.join("")) return;
    sliders.dataset.for = used.join("");
    sliders.replaceChildren(...used.map((l) => {
      keep.letters[l] ??= cu.vars[l]?.re.v || 1;
      const show = el("output", {}, cuDecimal(keep.letters[l])), slide = el("input", { type: "range", min: "-10", max: "10", step: "0.1", "aria-label": l });
      slide.value = keep.letters[l];
      const set = (v) => { keep.letters[l] = v; show.textContent = cuDecimal(v); make(); marks = []; plot.draw(); };
      slide.addEventListener("input", () => set(Number(slide.value)));
      slide.addEventListener("change", cuSave);
      const play = el("button", { type: "button", class: "cu-tool", title: `Move ${l} by itself`, "aria-label": `Move ${l} by itself` }, "▶");
      play.addEventListener("click", () => {
        const mine = play.textContent === "⏸";
        clearInterval(cuPlaying);
        for (const b of sliders.querySelectorAll("button")) b.textContent = "▶";
        if (mine) return cuSave();
        let by = 0.1;
        play.textContent = "⏸";
        cuPlaying = setInterval(() => { if (!slide.isConnected || !isOpen("calculator")) return clearInterval(cuPlaying); let v = calcEngine.tidy(keep.letters[l] + by, 6); if (Math.abs(v) > 10) { by = -by; v = calcEngine.tidy(keep.letters[l] + by, 6); } slide.value = v; set(v); }, 60);
      });
      return el("label", { class: "cu-slider" }, el("b", {}, l), slide, show, play);
    }));
  }
  const row = (f, i) => {
    const kind = cuChoice(CU_KINDS, f.kind, (v) => { f.kind = v; rows(); changed(); }, "Kind of graph");
    const text = cuField(`Function ${i + 1}`, f.text, { placeholder: { r: "with θ (the x key)", p: "x(t), with t (the x key)", x: "with y" }[f.kind] || "x²−2" });
    const check = () => { const t = f.kind === "x" ? f.text.replace(/y/g, "x") : f.text; text.input.classList.toggle("wrong", Boolean(t.trim()) && cuFunction(t, {}) === undefined); };
    text.input.addEventListener("input", () => { f.text = text.input.value; check(); changed(); });
    const second = f.kind === "p" ? cuField(`Function ${i + 1}, y(t)`, f.text2 || "", { placeholder: "y(t)" }) : null;
    // Written, not while it's being typed: a graph drawn.
    const drew = () => { if (f.on && cuFunction(f.kind === "x" ? f.text.replace(/y/g, "x") : f.text, {}) && (!second || f.text2?.trim())) cuKeep(second ? `x(t) = ${f.text}, y(t) = ${f.text2}` : `${CU_KINDS.find(([k]) => k === f.kind)[1]} ${f.text.trim()}`, ""); };
    for (const x of [text, second]) x?.input.addEventListener("change", drew);
    second?.input.addEventListener("input", () => { f.text2 = second.input.value; changed(); });
    const on = el("button", { type: "button", class: `cu-swatch${f.on ? "" : " off"}`, title: f.on ? "Hide it" : "Show it", "aria-label": f.on ? "Hide it" : "Show it", style: `--c: ${color(i)}` });
    on.addEventListener("click", () => { f.on = !f.on; rows(); changed(); });
    const off = el("button", { type: "button", class: "cu-tool", title: "Take it out", "aria-label": "Take it out" }, svg(["M18 6 6 18", "M6 6l12 12"]));
    off.addEventListener("click", () => { keep.list.splice(i, 1); keep.sketch = []; if (!keep.list.length) keep.list.push({ kind: "y", text: "", on: true }); rows(); changed(); });
    check();
    return el("div", { class: "cu-function" }, on, kind, text.input, ...(second ? [second.input] : []), off);
  };
  const add = cuButton("Add a function", () => { if (keep.list.length >= 20) return; keep.list.push({ kind: "y", text: "", on: true }); rows(); changed(); list.querySelectorAll(".cu-function:last-child .cu-field")[0]?.focus(); });
  function rows() { list.replaceChildren(...keep.list.map(row)); }
  // x = f(y): written with y, worked out like any other.
  const plain = make;
  make = () => { plain(); made.forEach((m, i) => { if (m.kind === "x") m.f = cuFunction(keep.list[i].text.replace(/y/g, "x"), { ...cu.vars, ...vars() }); }); };
  const table = () => { cu.data.table = { ...cuKept("table"), f: ofX()[0]?.text || "", g: ofX()[1]?.text || "" }; cu.data.gapp.app = "table"; cuDraw(); };
  box.replaceChildren(plot.canvas, el("div", { class: "cu-row" }, cuButton("G-Solv", solveMenu), cuButton("Zoom", zoomMenu), cuButton("Sketch", sketchMenu), cuButton("Table", table)), said, sliders, list, el("div", { class: "cu-row" }, add));
  cu.panelGo = () => plot.draw();
  rows();
  make();
  letters();
  plot.draw();
}
const cuSwatch = (c) => el("i", { class: "cu-dot", style: `--c: ${c}` });

// ------------------------------------------------------------- conics

function cuConicPanel(box) {
  const keep = cuKept("conic", { kind: "e", eA: "3", eB: "2", eH: "0", eK: "0" });
  const names = calcMore.CONICS[keep.kind][1];
  const fields = names.map((n) => cuKeptField(keep, keep.kind + n, n, n === "A" || n === "B" || n === "R" ? "1" : "0"));
  let it = null;
  const plot = cuPlot(keep, (p) => {
    if (!it) return;
    for (const [m, x, y] of it.lines) cuCurve(p, (t) => y + m * (t - x), "rgb(255 255 255 / 0.4)", { width: 1.2, dash: [5, 5] });
    for (const c of it.curves) cuPath(p, c.x, c.y, c.from, c.to, CU_COLORS[0], 3000);
    for (const [, v] of it.facts) if (Array.isArray(v)) for (const [x, y] of Array.isArray(v[0]) ? v : [v]) cuDot(p, x, y);
  });
  cuForm(box, [plot.canvas, cuChoice(Object.entries(calcMore.CONICS).map(([k, [name]]) => [k, name]), keep.kind, (v) => { keep.kind = v; cuConicPanel(box); }, "Kind of conic")], [el("div", { class: "cu-three" }, ...fields.map((f) => f.row))], () => {
    it = null;
    plot.draw();
    it = calcMore.conic(keep.kind, fields.map((f) => cuNumber(f.input).v), Math.max(50, 3 * (keep.win.x1 - keep.win.x0)));
    return [el("dl", { class: "cu-values two" }, ...it.facts.flatMap(([n, v]) => [el("dt", {}, n), el("dd", {}, Array.isArray(v) ? (Array.isArray(v[0]) ? v.map((q) => cuAt(...q)).join(", ") : cuAt(...v)) : typeof v === "string" ? v.replaceAll("-", "−") : cuDecimal(v))]))];
  }, "Draw");
  box.querySelector(".cu-row").append(cuButton("Square", plot.square));
  cu.panelGo(false);
}

// ------------------------------------------------------------- recursion

function cuRecurPanel(box) {
  const keep = cuKept("recur", { kind: "1", text1: "A÷2+1", a0: "8", a1: "1", from: "0", to: "10" });
  const kinds = [["0", "aₙ ="], ["1", "aₙ₊₁ ="], ["2", "aₙ₊₂ ="]];
  const field = (k, l, s) => cuKeptField(keep, k, l, s);
  const text = field(`text${keep.kind}`, kinds[Number(keep.kind)][1], ["x²", "A÷2+1", "A+B"][Number(keep.kind)]);
  const starts = keep.kind === "0" ? [] : [field("a0", "First value"), ...(keep.kind === "2" ? [field("a1", "Second value")] : [])], range = [field("from", "n from"), field("to", "n to")];
  let points = [];
  const plot = cuPlot(keep, (p) => { p.g.strokeStyle = "rgb(90 176 255 / 0.45)"; p.g.lineWidth = 1.4; p.g.beginPath(); points.forEach(([n, a], i) => (i ? p.g.lineTo(p.X(n), p.Y(a)) : p.g.moveTo(p.X(n), p.Y(a)))); p.g.stroke(); for (const [n, a] of points) cuDot(p, n, a, CU_COLORS[0], 3.5); });
  cuForm(box, [plot.canvas, cuChoice(kinds.map(([k, l]) => [k, `${l} …`]), keep.kind, (v) => { keep.kind = v; cuRecurPanel(box); }, "Kind"), el("p", { class: "cu-hint" }, ["Write n with the x key.", "Write aₙ as A, and n with the x key.", "Write aₙ₊₁ as A, aₙ as B, and n with the x key."][Number(keep.kind)])],
    [text.row, el("div", { class: "cu-three" }, ...[...starts, ...range].map((f) => f.row))], () => {
      const E = calcEngine, tree = E.read(text.input.value), [from, to] = range.map((f) => cuNumber(f.input).v);
      if (!Number.isInteger(from) || !Number.isInteger(to) || to < from || to - from > 500) E.fail("Argument ERROR");
      const at = (n, A, B) => { const v = E.run(tree, cuEnv({ vars: { ...cu.vars, x: E.sc(E.int(n)), ...(A ? { A: E.sc(A) } : {}), ...(B ? { B: E.sc(B) } : {}) } })); if (!v.re || v.im) E.fail("Math ERROR"); return v.re; };
      const got = starts.map((f) => cuNumber(f.input));
      for (let n = from; got.length < to - from + 1; n++) got.push(keep.kind === "0" ? at(n) : keep.kind === "1" ? at(n, got.at(-1)) : at(n, got.at(-1), got.at(-2)));
      let sum = E.int(0);
      const rows = got.slice(0, to - from + 1).map((a, i) => { sum = E.add(sum, a); return [from + i, a, sum]; });
      points = rows.map(([n, a]) => [n, a.v]);
      const ys = points.map((q) => q[1]), lo = Math.min(...ys, 0), hi = Math.max(...ys, 0), pad = (hi - lo || 1) * 0.1;
      plot.look({ x0: from - (to - from || 1) * 0.06, x1: to + (to - from || 1) * 0.06, y0: lo - pad, y1: hi + pad });
      return [cuTable(["n", "aₙ", "Σaₙ"], rows.map(([n, a, s]) => el("tr", {}, el("td", {}, String(n)), el("td", {}, cuShow(E.sc(a), {})), el("td", {}, cuShow(E.sc(s), {})))))];
    }, "Work it out");
}

// ------------------------------------------------------------- statistics graphs

function cuStatGraph(box) {
  const keep = cuKept("sgraph", { draw: "scatter" });
  const data = el("div", { class: "cu-panel" }), said = el("div", { class: "cu-said small" });
  let paint = null;
  const plot = cuPlot(keep, (p) => paint?.(p));
  const kinds = [["scatter", "Scatter, with its regression"], ["line", "xy line"], ["hist", "Histogram"], ["box", "Box"], ["normal", "Normal curve"]];
  const go = () => {
    said.replaceChildren();
    let list, kind;
    try { [list, kind] = cuStatData(); if (!list.length) return; } catch (e) { said.textContent = cuSaid(e); return; }
    const xs = list.map((r) => r[0]), ys = list.map((r) => r[1]), two = ys[0] !== null, one = !["scatter", "line"].includes(keep.draw);
    if (!one && !two) { said.textContent = "That needs two variables: choose a regression above."; return; }
    const frame = (x0, x1, y0, y1) => { const px = (x1 - x0 || 2) * 0.1, py = (y1 - y0 || 2) * 0.12; plot.look({ x0: x0 - px, x1: x1 + px, y0: y0 - py, y1: y1 + py }); };
    const lo = Math.min(...xs), hi = Math.max(...xs);
    try {
      if (!one) {
        const s = keep.draw === "scatter" && list.length > 1 ? calcEngine.statistics(list, kind) : null;
        paint = (p) => {
          if (s) cuCurve(p, (x) => { try { return s.estimate("ŷ", x); } catch { return NaN; } }, CU_COLORS[1]);
          else if (keep.draw === "line") { p.g.strokeStyle = CU_COLORS[0]; p.g.lineWidth = 2; p.g.beginPath(); list.forEach((r, i) => (i ? p.g.lineTo(p.X(r[0]), p.Y(r[1])) : p.g.moveTo(p.X(r[0]), p.Y(r[1])))); p.g.stroke(); }
          for (const r of list) cuDot(p, r[0], r[1], CU_COLORS[0]);
        };
        if (s) said.textContent = `${calcEngine.REGRESSIONS[kind][0]}: a = ${cuDecimal(s.values.Rega)}, b = ${cuDecimal(s.values.Regb)}${s.values.Regc === undefined ? "" : `, c = ${cuDecimal(s.values.Regc)}`}${s.values.Regr === undefined ? "" : `, r = ${cuDecimal(s.values.Regr)}`}`;
        return frame(lo, hi, Math.min(...ys), Math.max(...ys));
      }
      const v = calcEngine.statistics(list.map((r) => [r[0], null, r[2]])).values;
      if (keep.draw === "hist") {
        const w = cuNice(hi - lo || 1, Math.max(3, Math.min(12, Math.sqrt(v.StatN) * 1.5))), start = Math.floor(lo / w) * w, bars = new Map();
        for (const r of list) { const k = Math.floor((r[0] - start) / w + 1e-9); bars.set(k, (bars.get(k) || 0) + r[2]); }
        paint = (p) => { for (const [k, n] of bars) { const a = p.X(start + k * w), b = p.X(start + (k + 1) * w); p.g.fillStyle = "rgb(90 176 255 / 0.7)"; p.g.fillRect(a + 1, p.Y(n), b - a - 2, p.Y(0) - p.Y(n)); } };
        said.textContent = `Each bar is ${cuDecimal(w)} wide.`;
        return frame(start, start + (Math.max(...bars.keys()) + 1) * w, 0, Math.max(...bars.values()));
      }
      if (keep.draw === "box") {
        if (v.Med === undefined) calcEngine.fail("Math ERROR");
        paint = (p) => {
          const { g } = p, X = p.X, m = p.Y(0.5), a = p.Y(0.75), h = p.Y(0.25) - a;
          g.strokeStyle = CU_COLORS[0]; g.lineWidth = 2;
          g.beginPath(); g.rect(X(v["Q₁"]), a, X(v["Q₃"]) - X(v["Q₁"]), h);
          for (const x of [v.minX, v.Med, v.maxX]) { g.moveTo(X(x), a); g.lineTo(X(x), a + h); }
          g.moveTo(X(v.minX), m); g.lineTo(X(v["Q₁"]), m); g.moveTo(X(v["Q₃"]), m); g.lineTo(X(v.maxX), m); g.stroke();
        };
        said.textContent = `minX ${cuDecimal(v.minX)}, Q₁ ${cuDecimal(v["Q₁"])}, Med ${cuDecimal(v.Med)}, Q₃ ${cuDecimal(v["Q₃"])}, maxX ${cuDecimal(v.maxX)}`;
        return frame(lo, hi, 0, 1);
      }
      const m = v["x̄"], s = v["σx"];
      if (!s) calcEngine.fail("Math ERROR");
      paint = (p) => cuCurve(p, (x) => calcEngine.normalPdf((x - m) / s) / s, CU_COLORS[0]);
      said.textContent = `Mean ${cuDecimal(m)}, σ ${cuDecimal(s)}`;
      frame(m - 3.5 * s, m + 3.5 * s, 0, 0.4 / s);
    } catch (e) { said.textContent = cuSaid(e); }
  };
  cuStatPanel(data);
  box.replaceChildren(plot.canvas, el("div", { class: "cu-row" }, cuChoice(kinds, keep.draw, (v) => { keep.draw = v; cuSave(); go(); }, "Kind of graph"), cuButton("Draw", () => drawn(), "primary")), said, data);
  const drawn = () => { paint = null; go(); if (paint) cuKeep(kinds.find(([k]) => k === keep.draw)[1], said.textContent); };
  cu.panelGo = (quiet) => { if (quiet !== true) drawn(); };
  go();
}

// ------------------------------------------------------------- tests, distributions

const cuValues = (list) => el("dl", { class: "cu-values two" }, ...list.flatMap(([n, v]) => [el("dt", {}, n), el("dd", {}, v === null || v === undefined ? "none" : cuDecimal(calcEngine.tidy(v, 11)))]));
const cuList = (text) => text.split(",").filter((t) => t.trim()).map((t) => calcEngine.run(t, cuEnv()).re?.v ?? calcEngine.fail("Math ERROR"));
function cuTestsPanel(box) {
  const keep = cuKept("tests", { kind: "z1", tail: "≠", pool: "no" });
  const kinds = [...Object.entries(calcMore.TESTS).map(([k, [name]]) => [k, name]), ["gof", "χ² goodness of fit"], ["two", "χ² two-way table"], ["anova", "One-way ANOVA"], ["reg", "Linear regression t test"]];
  const t = calcMore.TESTS[keep.kind], lists = { gof: ["Observed", "Expected"], two: ["Row 1", "Row 2", "Row 3", "Row 4"], anova: ["Group 1", "Group 2", "Group 3", "Group 4", "Group 5"], reg: ["x", "y"] }[keep.kind];
  const fields = (t ? t[1] : lists).map((n) => cuKeptField(keep, keep.kind + n, n, n === "C-Level" ? "0.95" : ""));
  const extra = [...(t?.[2] ? [cuChoice([["≠", "H₁: ≠"], ["<", "H₁: <"], [">", "H₁: >"]], keep.tail, (v) => { keep.tail = v; cu.panelGo(true); }, "The other hypothesis")] : []), ...(["t2", "ti2"].includes(keep.kind) ? [cuChoice([["no", "Not pooled"], ["yes", "Pooled"]], keep.pool, (v) => { keep.pool = v; cu.panelGo(true); }, "Pooled")] : [])];
  cuForm(box, [cuChoice(kinds, keep.kind, (v) => { keep.kind = v; cuTestsPanel(box); }, "Test"), ...(lists ? [el("p", { class: "cu-hint" }, "Lists, with commas between.")] : [])], [el("div", { class: t ? "cu-three" : "cu-panel" }, ...fields.map((f) => f.row)), ...(extra.length ? [el("div", { class: "cu-row" }, ...extra)] : [])], () => {
    if (t) return [cuValues(t[3](fields.map((f) => cuNumber(f.input).v), keep.tail, keep.pool === "yes"))];
    const l = fields.map((f) => cuList(f.input.value)).filter((x) => x.length);
    if (keep.kind === "gof") return [cuValues(calcMore.chiGof(l[0] || [], l[1] || []))];
    if (keep.kind === "two") return [cuValues(calcMore.chiTwoWay(l))];
    if (keep.kind === "anova") return [cuValues(calcMore.anova(l))];
    if (l.length < 2 || l[0].length !== l[1].length || l[0].length < 3) calcEngine.fail("Dimension ERROR");
    const { Rega: a, Regb: b, Regr: r } = calcEngine.statistics(l[0].map((x, i) => [x, l[1][i], 1])).values, n = l[0].length, tv = r * Math.sqrt((n - 2) / (1 - r * r));
    return [cuValues([["t", tv], ["p", Number.isFinite(tv) ? 2 * calcMore.tUpper(Math.abs(tv), n - 2) : 0], ["df", n - 2], ["a", a], ["b", b], ["r", r], ["r²", r * r]])];
  }, "Calculate");
}
function cuDistsPanel(box) {
  const M = calcMore, E = calcEngine, sum = (pdf, x) => E.cumulative(pdf, Math.min(x, 1e5));
  const all = {
    tpd: ["Student t PD", ["x", "df"], M.tPdf], tcd: ["Student t CD", ["Lower", "Upper", "df"], (a, b, v) => (a > 0 ? M.tUpper(a, v) - M.tUpper(b, v) : M.tUpper(-b, v) - M.tUpper(-a, v))], tin: ["Inverse t", ["Area to the right", "df"], M.tAbove],
    cpd: ["χ² PD", ["x", "df"], M.chiPdf], ccd: ["χ² CD", ["Lower", "Upper", "df"], (a, b, v) => M.chiUpper(a, v) - M.chiUpper(b, v)], cin: ["Inverse χ²", ["Area to the right", "df"], M.chiAbove],
    fpd: ["F PD", ["x", "n:df", "d:df"], M.fPdf], fcd: ["F CD", ["Lower", "Upper", "n:df", "d:df"], (a, b, n, d) => M.fUpper(a, n, d) - M.fUpper(b, n, d)], fin: ["Inverse F", ["Area to the right", "n:df", "d:df"], M.fAbove],
    gpd: ["Geometric PD", ["x", "p"], M.geoPdf], gcd: ["Geometric CD", ["x", "p"], (x, p) => sum((k) => M.geoPdf(k, p), x)], hpd: ["Hypergeometric PD", ["x", "n", "M", "N"], M.hyperPdf], hcd: ["Hypergeometric CD", ["x", "n", "M", "N"], (x, n, m, t) => sum((k) => M.hyperPdf(k, n, m, t), Math.min(x, n))],
  };
  const keep = cuKept("dists", { kind: "tcd" });
  const [, names, f] = all[keep.kind], fields = names.map((n) => cuKeptField(keep, keep.kind + n, n));
  cuForm(box, [cuChoice(Object.entries(all).map(([k, [name]]) => [k, name]), keep.kind, (v) => { keep.kind = v; cuDistsPanel(box); }, "Distribution"), el("p", { class: "cu-hint" }, "Normal, binomial and Poisson are in the Scientific calculator's Distribution mode.")], [el("div", { class: "cu-three" }, ...fields.map((x) => x.row))],
    () => [cuValues([[keep.kind.endsWith("in") ? "xInv" : "p", f(...fields.map((x) => cuNumber(x.input).v))]])], "Calculate");
}

// ------------------------------------------------------------- money

function cuMoneyPanel(box) {
  const keep = cuKept("money", { kind: "tvm", want: "PMT", when: "end", way: "sl", "tvmn": "360", tvmI: "6", tvmPV: "100000", tvmPMT: "", tvmFV: "0", PY: "12", CY: "12" });
  const kinds = [["tvm", "Compound interest"], ["amt", "Loan payments (amortization)"], ["smpl", "Simple interest"], ["cash", "Cash flow"], ["cnvt", "Interest rates (APR, EFF)"], ["cost", "Cost, selling price, margin"], ["days", "Days between dates"], ["depr", "Depreciation"]];
  const F = (k, l = k, s = "") => cuKeptField(keep, k, l, s), n = (f) => cuNumber(f.input).v;
  const three = (list) => el("div", { class: "cu-three" }, ...list.map((f) => f.row));
  const start = (top, fields, go, label = "Calculate") => cuForm(box, [cuChoice(kinds, keep.kind, (v) => { keep.kind = v; cuMoneyPanel(box); }, "What to work out"), ...top], fields, go, label);
  const hint = (t) => el("p", { class: "cu-hint" }, t), money = "Money you pay out is negative, what you get is positive.";
  if (keep.kind === "tvm") {
    const names = [["n", "n (payments)"], ["I", "I % a year"], ["PV", "PV (now)"], ["PMT", "PMT (each payment)"], ["FV", "FV (at the end)"]], f = Object.fromEntries(names.map(([k, l]) => [k, F(`tvm${k}`, l)])), py = F("PY", "Payments a year"), cy = F("CY", "Compoundings a year");
    const when = cuChoice([["end", "Paid at the end"], ["begin", "Paid at the start"]], keep.when, (v) => { keep.when = v; cu.panelGo(true); }, "When it's paid");
    return start([hint(money)], [three([...Object.values(f), py, cy]), el("div", { class: "cu-row" }, "Work out", cuChoice(names.map(([k]) => [k, k]), keep.want, (v) => { keep.want = v; }, "What to work out"), when)], () => {
      const v = Object.fromEntries(names.filter(([k]) => k !== keep.want).map(([k]) => [k, n(f[k])]));
      const got = calcMore.tvm(keep.want, { ...v, PY: n(py), CY: n(cy), begin: keep.when === "begin" });
      f[keep.want].input.value = keep[`tvm${keep.want}`] = cuFull(calcEngine.tidy(got, 12));
      return [cuValues([[keep.want, got]])];
    });
  }
  if (keep.kind === "amt") {
    const f = [F("tvmI", "I % a year"), F("tvmPV", "PV (the loan)"), F("tvmPMT", "PMT (each payment)"), F("PM1", "From payment", "1"), F("PM2", "To payment", "12"), F("PY", "Payments a year"), F("CY", "Compoundings a year")];
    return start([hint(money)], [three(f)], () => { const [I, PV, PMT, a, b, PY, CY] = f.map(n); return [cuValues(calcMore.amortize({ I, PV, PMT, PY, CY }, a, b))]; });
  }
  if (keep.kind === "smpl") { const f = [F("sn", "Days", "365"), F("sI", "I % a year", "5"), F("sPV", "PV", "-1000"), F("sYear", "Days in a year", "365")]; return start([hint(money)], [three(f)], () => { const [d, I, PV, y] = f.map(n), si = (-d / y) * PV * (I / 100); return [cuValues([["Interest", si], ["In all", si - PV]])]; }); }
  if (keep.kind === "cash") { const i = F("cI", "I %", "10"), l = F("cList", "Cash flows, with commas", "−1000, 500, 500, 500"); return start([hint(`The first is now, then one a year. ${money}`)], [i.row, l.row], () => [cuValues(calcMore.cash(n(i), cuList(l.input.value)))]); }
  if (keep.kind === "cnvt") { const k = F("nK", "Compoundings a year", "12"), r = F("nR", "Rate %", "6"); return start([], [three([k, r])], () => { const [c, i] = [n(k), n(r)]; if (!(c > 0)) calcEngine.fail("Math ERROR"); return [cuValues([["EFF, if that's the APR", ((1 + i / 100 / c) ** c - 1) * 100], ["APR, if that's the EFF", ((1 + i / 100) ** (1 / c) - 1) * c * 100]])]; }); }
  if (keep.kind === "cost") { const f = [F("mC", "Cost"), F("mS", "Selling price"), F("mM", "Margin %")]; return start([hint("Fill in two, leave the third empty.")], [three(f)], () => {
    const empty = f.findIndex((x) => !x.input.value.trim());
    if (empty < 0 || f.filter((x) => !x.input.value.trim()).length > 1) calcEngine.fail("Leave one empty");
    const [c, s, m] = f.map(n), v = [s * (1 - m / 100), c / (1 - m / 100), ((s - c) / s) * 100][empty];
    if (!Number.isFinite(v)) calcEngine.fail("Math ERROR");
    return [cuValues([[["Cost", "Selling price", "Margin %"][empty], v]])];
  }); }
  if (keep.kind === "days") {
    const date = (k, l) => { const i = el("input", { type: "date", class: "cu-field", value: keep[k] || new Date().toLocaleDateString("sv"), "aria-label": l }); i.addEventListener("input", () => { keep[k] = i.value; }); return { input: i, row: el("label", { class: "cu-line" }, el("span", {}, l), i) }; };
    const a = date("d1", "From"), b = date("d2", "To");
    return start([], [a.row, b.row], () => { const d = calcMore.days(a.input.value, b.input.value); return [cuValues([["Days", d], ["Weeks", d / 7]])]; });
  }
  const f = [F("dC", "Cost", "1000"), F("dS", "Left at the end", "100"), F("dN", "Years", "5"), ...(["fp", "db"].includes(keep.way) ? [F(keep.way === "fp" ? "dR" : "dF", keep.way === "fp" ? "Rate %" : "Factor %", keep.way === "fp" ? "30" : "200")] : [])];
  return start([cuChoice([["sl", "Straight line"], ["fp", "Fixed percentage"], ["syd", "Sum of the years' digits"], ["db", "Declining balance"]], keep.way, (v) => { keep.way = v; cuMoneyPanel(box); }, "Way")], [three(f)], () => {
    const [cost, salvage, years, rate] = f.map(n);
    return [cuTable(["Year", "Written off", "Left"], calcMore.depreciate(keep.way, { cost, salvage, years, rate }).map((r) => el("tr", {}, ...r.map((v) => el("td", {}, cuDecimal(calcEngine.tidy(v, 11)))))))];
  });
}

// ------------------------------------------------------------- 3D

function cuThreePanel(box) {
  const keep = cuKept("three", { text: "sin(x)cos(y)", x0: "−3", x1: "3", y0: "−3", y1: "3", turn: 0.7, tilt: 0.5, near: 1 });
  const f = cuKeptField(keep, "text", "z ="), range = [["x0", "x from"], ["x1", "x to"], ["y0", "y from"], ["y1", "y to"]].map(([k, l]) => cuKeptField(keep, k, l));
  const canvas = el("canvas", { class: "cu-canvas tall", tabindex: "0", role: "img", "aria-label": "3D graph" }), N = 32;
  let grid = null, low = 0, high = 1;
  const draw = () => requestAnimationFrame(() => {
    const w = canvas.clientWidth, h = canvas.clientHeight, dpr = window.devicePixelRatio || 1, g = canvas.getContext("2d");
    if (!grid || !w || !g) return;
    canvas.width = w * dpr; canvas.height = h * dpr;
    g.setTransform(dpr, 0, 0, dpr, 0, 0);
    const size = Math.min(w, h * 1.4) * 0.42 * keep.near, [ct, st, cv, sv] = [Math.cos(keep.turn), Math.sin(keep.turn), Math.cos(keep.tilt), Math.sin(keep.tilt)];
    // −1 to 1 each way, turned, then tilted: [across, down, how far]
    const put = (x, y, z) => { const a = x * ct - y * st, b = x * st + y * ct; return [w / 2 + a * size, h / 2 + (b * sv - z * 0.6 * cv) * size, b * cv + z * 0.6 * sv]; };
    const tall = (z) => ((z - low) / (high - low || 1)) * 2 - 1, faces = [];
    for (let i = 0; i < N; i++) for (let j = 0; j < N; j++) {
      const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [a, b, grid[a][b]]);
      if (c.some((q) => !Number.isFinite(q[2]))) continue;
      const at = c.map(([a, b, z]) => put((a / N) * 2 - 1, (b / N) * 2 - 1, Math.max(-1.2, Math.min(1.2, tall(z)))));
      faces.push([at.reduce((s, q) => s + q[2], 0), at, c.reduce((s, q) => s + tall(q[2]), 0) / 4]);
    }
    for (const [, at, z] of faces.sort((a, b) => a[0] - b[0])) {
      g.beginPath(); at.forEach((q, i) => (i ? g.lineTo(q[0], q[1]) : g.moveTo(q[0], q[1]))); g.closePath();
      g.fillStyle = `hsl(${220 - Math.max(-1, Math.min(1, z)) * 100} 70% 55%)`; g.fill();
      g.strokeStyle = "rgb(0 0 0 / 0.35)"; g.lineWidth = 0.7; g.stroke();
    }
    g.font = "13px system-ui, sans-serif"; g.fillStyle = "#fff"; g.strokeStyle = "rgb(255 255 255 / 0.5)"; g.lineWidth = 1;
    const o = put(-1, 1, -1);
    for (const [name, to] of [["x", put(1.15, 1, -1)], ["y", put(-1, -1.15, -1)], ["z", put(-1, 1, 1.2)]]) { g.beginPath(); g.moveTo(o[0], o[1]); g.lineTo(to[0], to[1]); g.stroke(); g.fillText(name, to[0] + 3, to[1]); }
  });
  const turn = (dx, dy) => { keep.turn += dx; keep.tilt = Math.max(-0.2, Math.min(1.5, keep.tilt + dy)); draw(); };
  let was = null;
  canvas.addEventListener("pointerdown", (e) => { canvas.setPointerCapture?.(e.pointerId); was = [e.clientX, e.clientY]; });
  canvas.addEventListener("pointermove", (e) => { if (!was) return; turn(-(e.clientX - was[0]) / 120, (e.clientY - was[1]) / 120); was = [e.clientX, e.clientY]; });
  for (const t of ["pointerup", "pointercancel"]) canvas.addEventListener(t, () => { was = null; cuSave(); });
  canvas.addEventListener("wheel", (e) => { e.preventDefault(); keep.near = Math.max(0.3, Math.min(4, keep.near * (e.deltaY > 0 ? 0.9 : 1.1))); draw(); }, { passive: false });
  canvas.addEventListener("keydown", (e) => { const by = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key]; if (by) { e.preventDefault(); e.stopPropagation(); turn(...by); } });
  new ResizeObserver(draw).observe(canvas);
  cuForm(box, [canvas], [f.row, el("div", { class: "cu-three" }, ...range.map((r) => r.row))], () => {
    const [x0, x1, y0, y1] = range.map((r) => cuNumber(r.input).v);
    if (!(x1 > x0 && y1 > y0)) calcEngine.fail("Range ERROR");
    const run = calcEngine.fast(calcEngine.read(f.input.value), { angle: cuGraphAngle(), vars: cu.vars });
    const cells = Array.from({ length: N + 1 }, () => []);
    for (let j = 0; j <= N; j++) { run(y0 + ((y1 - y0) * j) / N, "y"); for (let i = 0; i <= N; i++) cells[i][j] = run(x0 + ((x1 - x0) * i) / N); }
    grid = cells;
    const all = grid.flat().filter(Number.isFinite).sort((a, b) => a - b);
    if (!all.length) calcEngine.fail("Math ERROR");
    low = all[Math.floor(all.length * 0.01)]; high = all[Math.ceil(all.length * 0.99) - 1];
    draw();
    return [el("p", { class: "cu-hint" }, `z from ${cuDecimal(calcEngine.tidy(all[0], 8))} to ${cuDecimal(calcEngine.tidy(all.at(-1), 8))}. Drag to turn it, scroll to come closer.`)];
  }, "Draw");
  cu.panelGo(false);
}
