// The maths behind the graphing calculator (graph.js), without a page, so it
// can be tested alone: where curves cross zero, turn and meet, conic
// sections, the t, χ² and F distributions, tests and intervals, and money.
// Uses calcEngine (engine.js).
"use strict";

const calcMore = (() => {
  const E = typeof calcEngine === "undefined" ? require("./engine.js") : calcEngine;
  const { fail, lgamma, gammaP, normalCdf, normalInverse, tidy } = E;
  const MATH = "Math ERROR", ARG = "Argument ERROR";

  // ----------------------------------------------------------- curves

  function bisect(f, a, b) {
    let fa = f(a);
    for (let i = 0; i < 200; i++) {
      const m = (a + b) / 2, fm = f(m);
      if (fm === 0 || m === a || m === b) return m;
      if (fa * fm < 0) b = m; else { a = m; fa = fm; }
    }
    return (a + b) / 2;
  }
  function golden(f, a, b) { // the lowest point between a and b
    const g = (Math.sqrt(5) - 1) / 2;
    let c = b - g * (b - a), d = a + g * (b - a);
    for (let i = 0; i < 100 && Math.abs(b - a) > 1e-11 * Math.max(1, Math.abs(a)); i++) {
      if (f(c) < f(d)) b = d; else a = c;
      c = b - g * (b - a); d = a + g * (b - a);
    }
    return (a + b) / 2;
  }
  // A lowest point better than its values can say: where the slope is zero.
  function turnAt(f, x, w) {
    const h = Math.max(w * 0.05, 1e-4 * Math.max(1, Math.abs(x)));
    const slope = (t) => (f(t - 2 * h) - 8 * f(t - h) + 8 * f(t + h) - f(t + 2 * h)) / (12 * h);
    const a = x - w * 0.2, b = x + w * 0.2;
    return slope(a) * slope(b) < 0 ? bisect(slope, a, b) : x;
  }
  const near = (list, w) => list.sort((a, b) => a - b).filter((x, i, l) => !i || x - l[i - 1] > w);
  const N = 800;
  function turns(f, a, b, sign) { // sign 1: minima, -1: maxima
    const w = (b - a) / N, g = (x) => sign * f(x), out = [];
    let y = Array.from({ length: N + 1 }, (_, i) => g(a + i * w));
    for (let i = 1; i < N; i++) {
      if (!(y[i] <= y[i - 1] && y[i] <= y[i + 1]) || (y[i] === y[i - 1] && y[i] === y[i + 1])) continue;
      const x = golden(g, a + (i - 1) * w, a + (i + 1) * w), t = turnAt(g, x, w);
      const at = Math.abs(g(t) - g(x)) < 1e-6 * Math.max(1, Math.abs(g(x))) ? t : x;
      // A pole isn't a turning point: it falls without end.
      if (Number.isFinite(g(at)) && Math.abs(g(at)) < 1e6 * Math.max(1, Math.abs(y[i - 1]), Math.abs(y[i + 1]))) out.push(tidy(at, 9));
    }
    return near(out, w);
  }
  function zeros(f, a, b) {
    const w = (b - a) / N, out = [];
    let x0 = a, y0 = f(a);
    if (y0 === 0) out.push(a);
    for (let i = 1; i <= N; i++) {
      const x = a + i * w, y = f(x);
      if (y === 0) out.push(x);
      else if (y0 * y < 0) { const r = bisect(f, x0, x); if (Math.abs(f(r)) < 1e-6 * Math.max(1, Math.abs(y0), Math.abs(y))) out.push(r); } // else a jump
      x0 = x; y0 = y;
    }
    // Those that only touch: turning points at zero.
    for (const s of [1, -1]) for (const t of turns(f, a, b, s)) if (Math.abs(f(t)) < 1e-9) out.push(t);
    return near(out.map((x) => tidy(x, 11)), w * 0.6);
  }

  // Conic sections: {curves: [{x(t), y(t), from, to}], facts: [[name, text or
  // [x, y]]], lines: [[slope or null, through x, y]]} from Casio's nine forms.
  const CONICS = {
    px: ["x = A(y−K)²+H", ["A", "K", "H"]], pxg: ["x = Ay²+By+C", ["A", "B", "C"]], py: ["y = A(x−H)²+K", ["A", "H", "K"]], pyg: ["y = Ax²+Bx+C", ["A", "B", "C"]],
    c: ["(x−H)²+(y−K)² = R²", ["H", "K", "R"]], cg: ["Ax²+Ay²+Bx+Cy+D = 0", ["A", "B", "C", "D"]], e: ["(x−H)²/A² + (y−K)²/B² = 1", ["A", "B", "H", "K"]],
    hx: ["(x−H)²/A² − (y−K)²/B² = 1", ["A", "B", "H", "K"]], hy: ["(y−K)²/A² − (x−H)²/B² = 1", ["A", "B", "H", "K"]],
  };
  function conic(kind, v, reach = 100) {
    if (kind === "pxg" || kind === "pyg") {
      const [a, b, c] = v;
      if (!a) fail(MATH);
      const s = -b / (2 * a), at = c - (b * b) / (4 * a);
      return conic(kind === "pxg" ? "px" : "py", [a, s, at], reach);
    }
    if (kind === "cg") {
      const [a, b, c, d] = v;
      if (!a) fail(MATH);
      const h = -b / (2 * a), k = -c / (2 * a), r2 = h * h + k * k - d / a;
      if (!(r2 > 0)) fail(MATH);
      return conic("c", [h, k, Math.sqrt(r2)], reach);
    }
    const TAU = 2 * Math.PI;
    if (kind === "px" || kind === "py") {
      const a = v[0], [h, k] = kind === "px" ? [v[2], v[1]] : [v[1], v[2]];
      if (!a) fail(MATH);
      const p = 1 / (4 * a);
      if (kind === "px") return { curves: [{ x: (t) => a * (t - k) ** 2 + h, y: (t) => t, from: k - reach, to: k + reach }], facts: [["Vertex", [h, k]], ["Focus", [h + p, k]], ["Directrix", `x = ${tidy(h - p, 10)}`], ["Axis", `y = ${tidy(k, 10)}`], ["Latus rectum", Math.abs(1 / a)]], lines: [] };
      return { curves: [{ x: (t) => t, y: (t) => a * (t - h) ** 2 + k, from: h - reach, to: h + reach }], facts: [["Vertex", [h, k]], ["Focus", [h, k + p]], ["Directrix", `y = ${tidy(k - p, 10)}`], ["Axis", `x = ${tidy(h, 10)}`], ["Latus rectum", Math.abs(1 / a)]], lines: [] };
    }
    if (kind === "c") {
      const [h, k, r] = v;
      if (!r) fail(MATH);
      return { curves: [{ x: (t) => h + r * Math.cos(t), y: (t) => k + r * Math.sin(t), from: 0, to: TAU }], facts: [["Center", [h, k]], ["Radius", Math.abs(r)], ["Area", Math.PI * r * r]], lines: [] };
    }
    const [a, b, h, k] = v;
    if (!a || !b) fail(MATH);
    if (kind === "e") {
      const c = Math.sqrt(Math.abs(a * a - b * b)), wide = Math.abs(a) >= Math.abs(b);
      return { curves: [{ x: (t) => h + a * Math.cos(t), y: (t) => k + b * Math.sin(t), from: 0, to: TAU }],
        facts: [["Center", [h, k]], ["Focus 1", wide ? [h - c, k] : [h, k - c]], ["Focus 2", wide ? [h + c, k] : [h, k + c]], ["Eccentricity", c / Math.max(Math.abs(a), Math.abs(b))]], lines: [] };
    }
    const c = Math.hypot(a, b), across = kind === "hx", T = Math.asinh(reach / Math.min(Math.abs(a), Math.abs(b)));
    const branch = (s) => (across ? { x: (t) => h + s * a * Math.cosh(t), y: (t) => k + b * Math.sinh(t), from: -T, to: T } : { x: (t) => h + b * Math.sinh(t), y: (t) => k + s * a * Math.cosh(t), from: -T, to: T });
    const m = across ? b / a : a / b;
    return { curves: [branch(1), branch(-1)], facts: [["Center", [h, k]], ["Vertices", across ? [[h - a, k], [h + a, k]] : [[h, k - a], [h, k + a]]], ["Focus 1", across ? [h - c, k] : [h, k - c]], ["Focus 2", across ? [h + c, k] : [h, k + c]],
      ["Asymptotes", `slope ±${tidy(Math.abs(m), 10)}`], ["Eccentricity", c / Math.abs(a)]], lines: [[m, h, k], [-m, h, k]] };
  }

  // ----------------------------------------------------------- distributions

  function betaI(x, a, b) { // the regularized incomplete beta function
    if (x <= 0) return 0;
    if (x >= 1) return 1;
    if (x > (a + 1) / (a + b + 2)) return 1 - betaI(1 - x, b, a);
    const front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log1p(-x)) / a;
    let c = 1, d = 1 / (1 - ((a + b) * x) / (a + 1) || 1e-300), h = d;
    for (let m = 1; m < 5000; m++) {
      for (const n of [(m * (b - m) * x) / ((a + 2 * m - 1) * (a + 2 * m)), (-(a + m) * (a + b + m) * x) / ((a + 2 * m) * (a + 2 * m + 1))]) {
        d = 1 / (1 + n * d || 1e-300);
        c = 1 + n / c || 1e-300;
        h *= d * c;
      }
      if (Math.abs(d * c - 1) < 1e-16) break;
    }
    return front * h;
  }
  const need = (...df) => { if (df.some((d) => !(d > 0))) fail(MATH); };
  const tUpper = (t, v) => { need(v); const p = betaI(v / (v + t * t), v / 2, 0.5) / 2; return t >= 0 ? p : 1 - p; };
  const tPdf = (t, v) => { need(v); return Math.exp(lgamma((v + 1) / 2) - lgamma(v / 2) - ((v + 1) / 2) * Math.log1p((t * t) / v)) / Math.sqrt(v * Math.PI); };
  const chiUpper = (x, v) => { need(v); return gammaP(v / 2, x / 2)[1]; };
  const chiPdf = (x, v) => { need(v); return x < 0 ? 0 : x === 0 ? (v === 2 ? 0.5 : v > 2 ? 0 : fail(MATH)) : Math.exp((v / 2 - 1) * Math.log(x) - x / 2 - (v / 2) * Math.LN2 - lgamma(v / 2)); };
  const fUpper = (x, n, d) => { need(n, d); return x <= 0 ? 1 : betaI(d / (d + n * x), d / 2, n / 2); };
  const fPdf = (x, n, d) => { need(n, d); return x <= 0 ? 0 : Math.exp(lgamma((n + d) / 2) - lgamma(n / 2) - lgamma(d / 2) + (n / 2) * Math.log(n / d) + (n / 2 - 1) * Math.log(x) - ((n + d) / 2) * Math.log1p((n * x) / d)); };
  // The value with this much above it.
  function above(upper, p, low) {
    if (!(p > 0 && p < 1)) fail(MATH);
    let a = low, b = 1;
    if (low < 0) for (a = -1; upper(a) < p; a *= 2);
    while (upper(b) > p) { b *= 2; if (b > 1e15) fail(MATH); }
    return bisect((x) => upper(x) - p, a, b);
  }
  const tAbove = (p, v) => above((x) => tUpper(x, v), p, -1);
  const choose = (n, k) => Math.exp(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1));
  const geoPdf = (x, p) => { if (!(p > 0 && p <= 1)) fail(MATH); return Number.isInteger(x) && x >= 1 ? p * (1 - p) ** (x - 1) : 0; };
  const hyperPdf = (x, n, M, N0) => { if (![n, M, N0].every(Number.isInteger) || n < 0 || M < 0 || n > N0 || M > N0) fail(MATH); return Number.isInteger(x) && x >= Math.max(0, n + M - N0) && x <= Math.min(n, M) ? (choose(M, x) * choose(N0 - M, n - x)) / choose(N0, n) : 0; };

  // ----------------------------------------------------------- tests, intervals
  // Each: its name, what it asks for, and what it answers as [[name, value]].
  // tail: "≠", "<" or ">", what the other hypothesis says.

  const tails = (up, tail) => (tail === "≠" ? 2 * Math.min(up, 1 - up) : tail === ">" ? up : 1 - up);
  const zTail = (z, tail) => tails(normalCdf(-z), tail), tTail = (t, v, tail) => tails(tUpper(t, v), tail);
  const okN = (...n) => { if (n.some((k) => !(k > 0))) fail(MATH); };
  const pooled = (s1, n1, s2, n2, pool) => {
    if (pool) { const v = n1 + n2 - 2; return [Math.sqrt((((n1 - 1) * s1 * s1 + (n2 - 1) * s2 * s2) / v) * (1 / n1 + 1 / n2)), v]; }
    const a = (s1 * s1) / n1, b = (s2 * s2) / n2;
    return [Math.sqrt(a + b), (a + b) ** 2 / ((a * a) / (n1 - 1) + (b * b) / (n2 - 1))];
  };
  const between = (m, e) => [["Lower", m - e], ["Upper", m + e], ["Margin", e]];
  const level = (c) => { const p = c > 1 ? c / 100 : c; if (!(p > 0 && p < 1)) fail(MATH); return p; };
  const TESTS = {
    z1: ["1-Sample Z test", ["μ₀", "σ", "x̄", "n"], true, ([m0, s, x, n], tail) => { okN(s, n); const z = (x - m0) / (s / Math.sqrt(n)); return [["z", z], ["p", zTail(z, tail)]]; }],
    z2: ["2-Sample Z test", ["σ₁", "σ₂", "x̄₁", "n₁", "x̄₂", "n₂"], true, ([s1, s2, a, n1, b, n2], tail) => { okN(s1, s2, n1, n2); const z = (a - b) / Math.sqrt((s1 * s1) / n1 + (s2 * s2) / n2); return [["z", z], ["p", zTail(z, tail)]]; }],
    p1: ["1-Prop Z test", ["p₀", "x", "n"], true, ([p0, x, n], tail) => { okN(p0, 1 - p0, n); const z = (x / n - p0) / Math.sqrt((p0 * (1 - p0)) / n); return [["z", z], ["p", zTail(z, tail)], ["p̂", x / n]]; }],
    p2: ["2-Prop Z test", ["x₁", "n₁", "x₂", "n₂"], true, ([x1, n1, x2, n2], tail) => { okN(n1, n2); const p = (x1 + x2) / (n1 + n2), z = (x1 / n1 - x2 / n2) / Math.sqrt(p * (1 - p) * (1 / n1 + 1 / n2)); return [["z", z], ["p", zTail(z, tail)], ["p̂₁", x1 / n1], ["p̂₂", x2 / n2], ["p̂", p]]; }],
    t1: ["1-Sample t test", ["μ₀", "x̄", "sx", "n"], true, ([m0, x, s, n], tail) => { okN(s, n - 1); const t = (x - m0) / (s / Math.sqrt(n)); return [["t", t], ["p", tTail(t, n - 1, tail)], ["df", n - 1]]; }],
    t2: ["2-Sample t test", ["x̄₁", "s₁", "n₁", "x̄₂", "s₂", "n₂"], true, ([a, s1, n1, b, s2, n2], tail, pool) => { okN(s1, s2, n1 - 1, n2 - 1); const [e, v] = pooled(s1, n1, s2, n2, pool), t = (a - b) / e; return [["t", t], ["p", tTail(t, v, tail)], ["df", v]]; }],
    f2: ["2-Sample F test", ["s₁", "n₁", "s₂", "n₂"], true, ([s1, n1, s2, n2], tail) => { okN(s1, s2, n1 - 1, n2 - 1); const f = (s1 / s2) ** 2; return [["F", f], ["p", tails(fUpper(f, n1 - 1, n2 - 1), tail)]]; }],
    zi: ["1-Sample Z interval", ["C-Level", "σ", "x̄", "n"], false, ([c, s, x, n]) => { okN(s, n); return between(x, (normalInverse(0.5 + level(c) / 2) * s) / Math.sqrt(n)); }],
    zi2: ["2-Sample Z interval", ["C-Level", "σ₁", "σ₂", "x̄₁", "n₁", "x̄₂", "n₂"], false, ([c, s1, s2, a, n1, b, n2]) => { okN(s1, s2, n1, n2); return between(a - b, normalInverse(0.5 + level(c) / 2) * Math.sqrt((s1 * s1) / n1 + (s2 * s2) / n2)); }],
    pi: ["1-Prop Z interval", ["C-Level", "x", "n"], false, ([c, x, n]) => { okN(n); const p = x / n; return [...between(p, normalInverse(0.5 + level(c) / 2) * Math.sqrt((p * (1 - p)) / n)), ["p̂", p]]; }],
    pi2: ["2-Prop Z interval", ["C-Level", "x₁", "n₁", "x₂", "n₂"], false, ([c, x1, n1, x2, n2]) => { okN(n1, n2); const p = x1 / n1, q = x2 / n2; return between(p - q, normalInverse(0.5 + level(c) / 2) * Math.sqrt((p * (1 - p)) / n1 + (q * (1 - q)) / n2)); }],
    ti: ["1-Sample t interval", ["C-Level", "x̄", "sx", "n"], false, ([c, x, s, n]) => { okN(s, n - 1); return between(x, (tAbove((1 - level(c)) / 2, n - 1) * s) / Math.sqrt(n)); }],
    ti2: ["2-Sample t interval", ["C-Level", "x̄₁", "s₁", "n₁", "x̄₂", "s₂", "n₂"], false, ([c, a, s1, n1, b, s2, n2], _, pool) => { okN(s1, s2, n1 - 1, n2 - 1); const [e, v] = pooled(s1, n1, s2, n2, pool); return [...between(a - b, tAbove((1 - level(c)) / 2, v) * e), ["df", v]]; }],
  };
  function chiGof(seen, wanted, df = seen.length - 1) {
    if (seen.length !== wanted.length || seen.length < 2) fail("Dimension ERROR");
    okN(...wanted);
    const x = seen.reduce((s, o, i) => s + (o - wanted[i]) ** 2 / wanted[i], 0);
    return [["χ²", x], ["p", chiUpper(x, df)], ["df", df]];
  }
  function chiTwoWay(rows) {
    if (rows.length < 2 || rows[0].length < 2 || rows.some((r) => r.length !== rows[0].length)) fail("Dimension ERROR");
    const across = rows.map((r) => r.reduce((a, b) => a + b)), down = rows[0].map((_, j) => rows.reduce((s, r) => s + r[j], 0)), all = across.reduce((a, b) => a + b);
    okN(...across, ...down);
    const x = rows.reduce((s, r, i) => s + r.reduce((q, o, j) => { const e = (across[i] * down[j]) / all; return q + (o - e) ** 2 / e; }, 0), 0), df = (rows.length - 1) * (down.length - 1);
    return [["χ²", x], ["p", chiUpper(x, df)], ["df", df]];
  }
  function anova(groups) {
    if (groups.length < 2 || groups.some((g) => !g.length)) fail("Dimension ERROR");
    const all = groups.flat(), mean = (l) => l.reduce((a, b) => a + b, 0) / l.length, m = mean(all);
    const ss = groups.reduce((s, g) => s + g.length * (mean(g) - m) ** 2, 0), err = groups.reduce((s, g) => { const k = mean(g); return s + g.reduce((q, x) => q + (x - k) ** 2, 0); }, 0);
    const a = groups.length - 1, b = all.length - groups.length;
    okN(b, err);
    const f = ss / a / (err / b);
    return [["F", f], ["p", fUpper(f, a, b)], ["df", a], ["SS", ss], ["MS", ss / a], ["Error df", b], ["Error SS", err], ["Error MS", err / b]];
  }

  // ----------------------------------------------------------- money
  // Money you pay out is negative, as on the Casio.

  // One of n, I (% a year), PV, PMT, FV from the others.
  function tvm(want, { n, I, PV, PMT, FV, PY = 12, CY = 12, begin = false }) {
    okN(PY, CY);
    const rate = (year) => (1 + year / 100 / CY) ** (CY / PY) - 1;
    const worth = (i, k, pv, pmt, fv) => (i === 0 ? pv + pmt * k + fv : pv + (pmt * (1 + (begin ? i : 0)) * (1 - (1 + i) ** -k)) / i + fv * (1 + i) ** -k);
    if (want === "I") {
      const f = (year) => worth(rate(year), n, PV, PMT, FV);
      let a = -99, best = null;
      for (let b = -98; b <= 2000; b += b < 100 ? 1 : 20) { const x = f(a), y = f(b); if (Number.isFinite(x) && Number.isFinite(y) && x * y <= 0) { const r = bisect(f, a, b); if (best === null || Math.abs(r) < Math.abs(best)) best = r; } a = b; }
      return best === null ? fail(MATH) : tidy(best, 11);
    }
    const i = rate(I), q = 1 + (begin ? i : 0), ann = i === 0 ? n : (1 - (1 + i) ** -n) / i;
    if (want === "PV") return -(PMT * q * ann + FV * (1 + i) ** -n);
    if (want === "PMT") return -(PV + FV * (1 + i) ** -n) / (q * ann);
    if (want === "FV") return -(PV + PMT * q * ann) * (1 + i) ** n;
    if (i === 0) return PMT ? -(PV + FV) / PMT : fail(MATH);
    const k = (PMT * q) / i, r = (k - FV) / (PV + k);
    return r > 0 ? Math.log(r) / Math.log(1 + i) : fail(MATH);
  }
  // A loan between payments a and b: what's interest, what's paid off, what's left.
  function amortize({ I, PV, PMT, PY = 12, CY = 12 }, a, b) {
    if (!(a >= 1 && b >= a && b <= 5000)) fail(ARG);
    const i = (1 + I / 100 / CY) ** (CY / PY) - 1;
    let left = PV, interest = 0, paid = 0, first = null;
    for (let k = 1; k <= b; k++) {
      const int = -left * i, prn = PMT - int;
      if (k === a) first = [int, prn];
      left += prn;
      if (k >= a) { interest += int; paid += prn; }
    }
    return [["Interest of payment " + a, first[0]], ["Principal of payment " + a, first[1]], ["Balance after " + b, left], ["Interest in all", interest], ["Principal in all", paid]];
  }
  const npv = (i, flows) => flows.reduce((s, c, k) => s + c / (1 + i / 100) ** k, 0);
  function cash(i, flows) {
    if (flows.length < 2) fail("Dimension ERROR");
    const f = (r) => npv(r, flows);
    let a = -99, irr = null;
    for (let b = -98; b <= 5000 && irr === null; b += b < 100 ? 1 : 25) { if (f(a) * f(b) <= 0) irr = tidy(bisect(f, a, b), 11); a = b; }
    let sum = 0, pbp = null;
    flows.forEach((c, k) => { const was = sum, now = c / (1 + i / 100) ** k; sum += now; if (pbp === null && k && was < 0 && sum >= 0) pbp = k - 1 + -was / now; });
    return [["NPV", npv(i, flows)], ["NFV", npv(i, flows) * (1 + i / 100) ** (flows.length - 1)], ["IRR %", irr], ["Payback (years)", pbp]];
  }
  const day = (text) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(text); return m ? Date.UTC(m[1], m[2] - 1, m[3]) / 864e5 : fail(ARG); };
  const days = (a, b) => day(b) - day(a);
  // What's written off in each year: straight line, fixed %, sum of the
  // years' digits, declining balance.
  function depreciate(way, { cost, salvage, years, rate }) {
    if (!Number.isInteger(years) || years < 1 || years > 200) fail(ARG);
    let left = cost - (way === "sl" || way === "syd" ? salvage : 0);
    const all = left;
    return Array.from({ length: years }, (_, k) => {
      let d = way === "sl" ? all / years : way === "syd" ? (all * (years - k)) / ((years * (years + 1)) / 2) : (left * rate) / 100 / (way === "db" ? years : 1);
      if (way === "fp" || way === "db") d = Math.max(0, Math.min(d, left - salvage));
      left -= d;
      return [k + 1, d, left + (way === "sl" || way === "syd" ? salvage : 0)];
    });
  }

  return { bisect, zeros, turns, CONICS, conic, betaI, tUpper, tPdf, tAbove, chiUpper, chiPdf, chiAbove: (p, v) => above((x) => chiUpper(x, v), p, 0), fUpper, fPdf, fAbove: (p, n, d) => above((x) => fUpper(x, n, d), p, 0), geoPdf, hyperPdf,
    TESTS, chiGof, chiTwoWay, anova, tvm, amortize, npv, cash, days, depreciate };
})();
if (typeof module !== "undefined") module.exports = calcMore;
