// Calculator's engine: reads a calculation as it's typed on one line, works
// it out and says how to write it. No page in here, so it can be tested alone.
// It follows the Casio fx-991EX: its order of operations (2÷3π is 2÷(3π),
// -2² is -4), its ranges, its errors. Numbers stay exact as long as they can
// (fractions, square roots, π), in whole numbers of any size, so 0.1+0.2 is
// 0.3 and sin 45° is √2/2; everything else is a double.
// calcEngine: read, run, fast, show, tree, plus the maths other modes use.
"use strict";

const calcEngine = (() => {
  class CalcError extends Error {}
  const fail = (what) => { throw new CalcError(what); };
  const MATH = "Math ERROR", SYNTAX = "Syntax ERROR", DIM = "Dimension ERROR", ARG = "Argument ERROR";

  // ----------------------------------------------------------- exact numbers
  // A sum of terms {p/q · √r · π^k}: whole numbers of any size, q > 0, r
  // without squares in it. null: not known exactly.

  const abs = (n) => (n < 0n ? -n : n);
  const gcd = (a, b) => { a = abs(a); b = abs(b); while (b) [a, b] = [b, a % b]; return a; };
  const BIG = 10n ** 40n;
  const xRat = (p, q = 1n) => { if (q < 0n) { p = -p; q = -q; } const g = gcd(p, q) || 1n; return p ? [{ p: p / g, q: q / g, r: 1n, k: 0 }] : []; };
  const xPi = [{ p: 1n, q: 1n, r: 1n, k: 1 }];
  function xTidy(terms) {
    const by = new Map();
    for (const t of terms) {
      const key = `${t.r}|${t.k}`;
      const o = by.get(key);
      const p = o ? o.p * t.q + t.p * o.q : t.p;
      const q = o ? o.q * t.q : t.q;
      const g = gcd(p, q) || 1n;
      by.set(key, { p: p / g, q: q / g, r: t.r, k: t.k });
    }
    const out = [...by.values()].filter((t) => t.p);
    if (out.length > 6 || out.some((t) => abs(t.p) > BIG || t.q > BIG || t.r > BIG)) return null;
    return out.sort((a, b) => b.k - a.k || (a.r < b.r ? -1 : 1));
  }
  const xAdd = (a, b) => a && b && xTidy([...a, ...b]);
  const xNeg = (a) => a && a.map((t) => ({ ...t, p: -t.p }));
  function xMul(a, b) {
    if (!a || !b) return null;
    const out = [];
    for (const s of a) for (const t of b) {
      const g = gcd(s.r, t.r); // √r √s = g √(rs/g²)
      out.push({ p: s.p * t.p * g, q: s.q * t.q, r: (s.r / g) * (t.r / g), k: s.k + t.k });
    }
    return xTidy(out);
  }
  function xInv(a) {
    if (!a || !a.length) return null;
    if (a.length === 1) { const t = a[0]; return xTidy([{ p: t.p < 0n ? -t.q : t.q, q: abs(t.p) * t.r, r: t.r, k: -t.k }]); }
    if (a.length === 2 && a.every((t) => !t.k)) { // 1/(u+v) = (u-v)/(u²-v²)
      const other = [a[0], { ...a[1], p: -a[1].p }];
      return xMul(other, xInv(xMul(a, other)));
    }
    return null;
  }
  const xIsRat = (a) => a && (!a.length || (a.length === 1 && a[0].r === 1n && !a[0].k));
  const xp = (a) => (a.length ? a[0].p : 0n);
  const xq = (a) => (a.length ? a[0].q : 1n);
  function iroot(n, k) { // the whole k-th root of n, or null
    let r = BigInt(Math.round(Number(n) ** (1 / k)));
    for (const c of [r - 1n, r, r + 1n]) if (c >= 0n && c ** BigInt(k) === n) return c;
    return null;
  }
  function xSqrt(a) {
    if (!xIsRat(a) || xp(a) < 0n) return null;
    if (!a.length) return [];
    let n = xp(a) * xq(a), out = 1n;
    if (n > 10n ** 24n) return null;
    const whole = iroot(n, 2);
    if (whole !== null) return xRat(whole, xq(a));
    for (let f = 2n; f * f <= n && f < 20000n; f++) while (n % (f * f) === 0n) { n /= f * f; out *= f; }
    if (n > 10n ** 8n) return null;
    return xTidy([{ p: out, q: xq(a), r: n, k: 0 }]);
  }
  const xVal = (a) => a.reduce((s, t) => s + (Number(t.p) / Number(t.q)) * Math.sqrt(Number(t.r)) * Math.PI ** t.k, 0);
  const xSame = (a, b) => a && b && a.length === b.length && a.every((t, i) => t.p === b[i].p && t.q === b[i].q && t.r === b[i].r && t.k === b[i].k);

  // ----------------------------------------------------------- real numbers
  // {v: the double, x: the exact one or null}

  function real(v) {
    if (Number.isNaN(v) || Math.abs(v) >= 1e100) fail(MATH);
    return { v: Math.abs(v) < 1e-99 ? 0 : v, x: null };
  }
  const exact = (x, v) => (x ? { v: real(xVal(x)).v, x } : real(v()));
  const int = (n) => ({ v: Number(n), x: xRat(BigInt(n)) });
  const ZERO = int(0), ONE = int(1), TWO = int(2);
  const rat = (p, q) => exact(xRat(BigInt(p), BigInt(q)));
  const add = (a, b) => exact(xAdd(a.x, b.x), () => a.v + b.v);
  const neg = (a) => ({ v: -a.v || 0, x: xNeg(a.x) });
  const sub = (a, b) => add(a, neg(b));
  const mul = (a, b) => exact(xMul(a.x, b.x), () => a.v * b.v);
  const div = (a, b) => { if (b.v === 0) fail(MATH); return exact(xMul(a.x, xInv(b.x)), () => a.v / b.v); };
  const isInt = (a) => (a.x ? xIsRat(a.x) && xq(a.x) === 1n : Number.isInteger(a.v));
  const whole = (a) => { if (!isInt(a)) fail(MATH); return a.v; };
  const sqrtR = (a) => { if (a.v < 0) fail(MATH); return exact(xSqrt(a.x), () => Math.sqrt(a.v)); };
  function parseNum(text) { // "1.25", "2.(3)" no: digits, a dot, ᴇ and a power
    const m = /^(\d*)\.?(\d*)(?:ᴇ([+\-−]?\d+))?$/.exec(text);
    if (!m || (!m[1] && !m[2] && !m[3])) fail(SYNTAX);
    const e = Number((m[3] || "0").replace("−", "-"));
    const digits = m[1] || m[2] ? m[1] + m[2] : "1"; // ᴇ3 alone is 1000
    if (Math.abs(e) > 99) fail(MATH);
    if (Math.abs(e) > 30) return real(Number(`${digits}e${e - m[2].length}`));
    const p = BigInt(digits), s = e - m[2].length;
    return exact(s >= 0 ? xRat(p * 10n ** BigInt(s)) : xRat(p, 10n ** BigInt(-s)), () => 0);
  }

  // ----------------------------------------------------------- angles

  // An angle in degrees, exactly, when it is one.
  function degrees(a, unit) {
    if (!a.x) return null;
    if (unit === "R") return a.x.length ? (a.x.length === 1 && a.x[0].k === 1 && a.x[0].r === 1n ? xRat(a.x[0].p * 180n, a.x[0].q) : null) : [];
    return xIsRat(a.x) ? (unit === "G" ? xRat(xp(a.x) * 9n, xq(a.x) * 10n) : a.x) : null;
  }
  const S = (p, q, r) => ({ p: BigInt(p), q: BigInt(q), r: BigInt(r), k: 0 });
  const SINES = { 0: [], 15: [S(-1, 4, 2), S(1, 4, 6)], 30: [S(1, 2, 1)], 45: [S(1, 2, 2)], 60: [S(1, 2, 3)], 75: [S(1, 4, 2), S(1, 4, 6)], 90: [S(1, 1, 1)] };
  function sineOf(deg) { // exact, for whole multiples of 15°
    if (!deg || !xIsRat(deg) || xq(deg) !== 1n || xp(deg) % 15n) return null;
    let d = Number(((xp(deg) % 360n) + 360n) % 360n), sign = 1;
    if (d >= 180) { d -= 180; sign = -1; }
    if (d > 90) d = 180 - d;
    return sign < 0 ? xNeg(SINES[d]) : SINES[d];
  }
  const TURN = { D: 360, R: 2 * Math.PI, G: 400 };
  const inRad = (v, unit) => (unit === "R" ? v : (v % TURN[unit]) * (2 * Math.PI / TURN[unit]));
  const fromRad = (v, unit) => (unit === "R" ? v : v * (TURN[unit] / (2 * Math.PI)));
  function trig(name, a, unit) {
    if (Math.abs(a.v) >= { D: 9e9, R: 157079632.7, G: 1e10 }[unit]) fail(MATH);
    const deg = degrees(a, unit);
    const s = sineOf(deg), c = deg && sineOf(xAdd(deg, xRat(90n)));
    if (name === "sin") return exact(s, () => Math.sin(inRad(a.v, unit)));
    if (name === "cos") return exact(c, () => Math.cos(inRad(a.v, unit)));
    if (c && !c.length) fail(MATH);
    return s && c ? div(exact(s), exact(c)) : real(Math.tan(inRad(a.v, unit)));
  }
  const degTo = (d, unit) => exact(unit === "R" ? xMul(xRat(BigInt(d), 180n), xPi) : unit === "G" ? xRat(BigInt(d) * 10n, 9n) : xRat(BigInt(d)));
  function arc(name, a, unit) {
    if (name !== "tan" && Math.abs(a.v) > 1) fail(MATH);
    for (let d = -90; a.x && d <= 180; d += 15) {
      if (name === "cos" ? d < 0 : d > 90) continue;
      if (name === "tan" && Math.abs(d) === 90) continue;
      if (xSame(trig(name, int(d), "D").x, a.x)) return degTo(d, unit);
    }
    return real(fromRad(Math[`a${name}`](a.v), unit));
  }

  // ----------------------------------------------------------- powers

  function rootR(a, n) { // the n-th root, n a whole number
    if (!n) fail(MATH);
    if (n < 0) return div(ONE, rootR(a, -n));
    if (a.v < 0) { if (n % 2 === 0) fail(MATH); return neg(rootR(neg(a), n)); }
    if (n === 2) return sqrtR(a);
    if (xIsRat(a.x) && n < 100) {
      const p = iroot(xp(a.x), n), q = iroot(xq(a.x), n);
      if (p !== null && q !== null) return exact(xRat(p, q));
    }
    return real(n === 3 ? Math.cbrt(a.v) : a.v ** (1 / n));
  }
  function powInt(a, n) {
    if (n < 0) return div(ONE, powInt(a, -n));
    if (a.x && n <= 400) {
      let out = xRat(1n), b = a.x;
      for (let k = n; k && out && b; k = Math.floor(k / 2)) { if (k % 2) out = xMul(out, b); if (k > 1) b = xMul(b, b); }
      if (out && (n < 2 || b)) return exact(out);
    }
    return real(a.v ** n);
  }
  function powR(a, b) {
    if (a.v === 0) { if (b.v <= 0) fail(MATH); return ZERO; }
    if (isInt(b)) return powInt(a, b.v);
    if (xIsRat(b.x) && xq(b.x) < 1000n) {
      const q = Number(xq(b.x)), p = Number(xp(b.x));
      if (a.v < 0 && q % 2 === 0) return null; // not a real one
      if (Math.abs(p) < 100 && q < 100) {
        const r = rootR(a, q);
        if (r.x) return powInt(r, p);
      }
      if (a.v < 0) return real((p % 2 ? -1 : 1) * Math.abs(a.v) ** b.v);
    }
    if (a.v < 0) return null;
    return real(a.v ** b.v);
  }

  // ----------------------------------------------------------- complex, matrices, vectors
  // A scalar is {re, im}, both real numbers, im null when there's none.
  // A matrix {m: rows of real numbers}, a vector {w: real numbers}.

  const sc = (re, im = null) => ({ re, im: im && im.v !== 0 ? im : null });
  const im0 = (a) => a.im || ZERO;
  const isSc = (a) => Boolean(a && a.re);
  const cAdd = (a, b) => (a.im || b.im ? sc(add(a.re, b.re), add(im0(a), im0(b))) : { re: add(a.re, b.re), im: null });
  const cNeg = (a) => sc(neg(a.re), a.im && neg(a.im));
  const cMul = (a, b) => (a.im || b.im ? sc(sub(mul(a.re, b.re), mul(im0(a), im0(b))), add(mul(a.re, im0(b)), mul(im0(a), b.re))) : { re: mul(a.re, b.re), im: null });
  const cAbs = (a) => (a.im ? sqrtR(add(mul(a.re, a.re), mul(a.im, a.im))) : a.re.v < 0 ? neg(a.re) : a.re);
  function cDiv(a, b) {
    if (!b.im) return a.im ? sc(div(a.re, b.re), div(a.im, b.re)) : { re: div(a.re, b.re), im: null };
    const d = add(mul(b.re, b.re), mul(b.im, b.im));
    const t = cMul(a, sc(b.re, neg(b.im)));
    return sc(div(t.re, d), div(im0(t), d));
  }
  function cArg(a, unit) {
    const y = im0(a);
    if (a.re.v === 0 && y.v === 0) fail(MATH);
    if (a.re.v === 0) return degTo(y.v > 0 ? 90 : -90, unit);
    const t = arc("tan", div(y, a.re), unit);
    return a.re.v > 0 ? t : y.v < 0 ? sub(t, degTo(180, unit)) : add(t, degTo(180, unit));
  }
  const polar = (r, t, unit) => sc(mul(r, trig("cos", t, unit)), mul(r, trig("sin", t, unit)));
  function cPow(a, b, env) {
    if (b.im) fail(MATH);
    if (!a.im) {
      const r = powR(a.re, b.re);
      if (r) return sc(r);
      if (!env.complex) fail(MATH);
    }
    if (isInt(b.re) && Math.abs(b.re.v) <= 400) {
      if (b.re.v < 0) return cDiv(sc(ONE), cPow(a, sc(neg(b.re)), env));
      let out = sc(ONE), x = a;
      for (let k = b.re.v; k; k = Math.floor(k / 2)) { if (k % 2) out = cMul(out, x); if (k > 1) x = cMul(x, x); }
      return out;
    }
    return polar(real(cAbs(a).v ** b.re.v), mul(cArg(a, "R"), b.re), "R");
  }

  const rows = (a) => a.m.length, cols = (a) => a.m[0].length;
  const each = (a, f) => ({ m: a.m.map((r, i) => r.map((c, j) => f(c, i, j))) });
  const realOf = (a) => { if (!isSc(a) || a.im) fail(MATH); return a.re; };
  function mMul(a, b) {
    if (cols(a) !== rows(b)) fail(DIM);
    return { m: a.m.map((r) => b.m[0].map((_, j) => r.reduce((s, c, k) => add(s, mul(c, b.m[k][j])), ZERO))) };
  }
  const identity = (n) => ({ m: Array.from({ length: n }, (_, i) => Array.from({ length: n }, (__, j) => (i === j ? ONE : ZERO))) });
  // Row by row to steps (ref) or all the way (rref); also what the determinant is.
  function reduce(a, full, width = cols(a)) {
    const m = a.m.map((r) => [...r]);
    let det = ONE, top = 0;
    const eps = 1e-13 * Math.max(...m.flat().map((c) => Math.abs(c.v)), 0);
    const nil = (c) => (c.x ? !c.x.length : Math.abs(c.v) <= eps);
    for (let j = 0; j < width && top < m.length; j++) {
      let best = -1;
      for (let i = top; i < m.length; i++) if (!nil(m[i][j]) && (best < 0 || Math.abs(m[i][j].v) > Math.abs(m[best][j].v))) best = i;
      if (best < 0) { det = ZERO; continue; }
      if (best !== top) { [m[best], m[top]] = [m[top], m[best]]; det = neg(det); }
      const lead = m[top][j];
      det = mul(det, lead);
      m[top] = m[top].map((c, k) => (k < j ? ZERO : k === j ? ONE : div(c, lead)));
      for (let i = full ? 0 : top + 1; i < m.length; i++) {
        if (i === top || nil(m[i][j])) continue;
        const f = m[i][j];
        m[i] = m[i].map((c, k) => (k === j ? ZERO : sub(c, mul(f, m[top][k]))));
      }
      top++;
    }
    return { m, det: top < Math.min(m.length, width) ? ZERO : det, rank: top };
  }
  const square = (a) => { if (rows(a) !== cols(a)) fail(DIM); return a; };
  const det = (a) => reduce(square(a), false).det;
  function mInv(a) {
    const n = rows(square(a));
    const r = reduce({ m: a.m.map((row, i) => [...row, ...identity(n).m[i]]) }, true, n);
    if (r.rank < n) fail(MATH);
    return { m: r.m.map((row) => row.slice(n)) };
  }
  function mPow(a, n) {
    square(a);
    if (n < 0) return mPow(mInv(a), -n);
    let out = identity(rows(a));
    for (let i = 0; i < n; i++) out = mMul(out, a);
    return out;
  }
  const same = (a, b) => { if (a.w.length !== b.w.length) fail(DIM); };
  const dot = (a, b) => { same(a, b); return a.w.reduce((s, c, i) => add(s, mul(c, b.w[i])), ZERO); };
  const norm = (a) => sqrtR(dot(a, a));
  function cross(a, b) {
    same(a, b);
    const [x, y] = [a, b].map((t) => (t.w.length === 2 ? [...t.w, ZERO] : t.w));
    return { w: [0, 1, 2].map((i) => { const j = (i + 1) % 3, k = (i + 2) % 3; return sub(mul(x[j], y[k]), mul(x[k], y[j])); }) };
  }

  // Any two of them together.
  function plus(a, b) {
    if (isSc(a) && isSc(b)) return cAdd(a, b);
    if (a.m && b.m) { if (rows(a) !== rows(b) || cols(a) !== cols(b)) fail(DIM); return each(a, (c, i, j) => add(c, b.m[i][j])); }
    if (a.w && b.w) { same(a, b); return { w: a.w.map((c, i) => add(c, b.w[i])) }; }
    return fail(MATH);
  }
  function times(a, b) {
    if (isSc(a) && isSc(b)) return cMul(a, b);
    if (a.m && b.m) return mMul(a, b);
    if (a.w && b.w) return cross(a, b);
    if (isSc(b)) [a, b] = [b, a];
    if (!isSc(a)) fail(MATH);
    const k = realOf(a);
    return b.m ? each(b, (c) => mul(k, c)) : { w: b.w.map((c) => mul(k, c)) };
  }
  const minus = (a) => times(sc(int(-1)), a);

  // ----------------------------------------------------------- reading

  const CONSTANTS = [ // CODATA 2018; those the SI defines are exact
    ["Universal", [["h", "Planck constant", 6.62607015e-34, "J s"], ["ħ", "reduced Planck constant", 1.054571817e-34, "J s"], ["c₀", "speed of light", 299792458, "m/s"],
      ["ε₀", "electric constant", 8.8541878128e-12, "F/m"], ["μ₀", "magnetic constant", 1.25663706212e-6, "N/A²"], ["Z₀", "impedance of vacuum", 376.730313668, "Ω"],
      ["G", "gravitational constant", 6.6743e-11, "m³/(kg s²)"], ["lₚ", "Planck length", 1.616255e-35, "m"], ["tₚ", "Planck time", 5.391247e-44, "s"]]],
    ["Electromagnetic", [["μN", "nuclear magneton", 5.0507837461e-27, "J/T"], ["μB", "Bohr magneton", 9.2740100783e-24, "J/T"], ["e", "elementary charge", 1.602176634e-19, "C"],
      ["Φ₀", "magnetic flux quantum", 2.067833848e-15, "Wb"], ["G₀", "conductance quantum", 7.748091729e-5, "S"], ["KJ", "Josephson constant", 483597.8484e9, "Hz/V"], ["RK", "von Klitzing constant", 25812.80745, "Ω"]]],
    ["Atomic and nuclear", [["mp", "proton mass", 1.67262192369e-27, "kg"], ["mn", "neutron mass", 1.67492749804e-27, "kg"], ["me", "electron mass", 9.1093837015e-31, "kg"], ["mμ", "muon mass", 1.883531627e-28, "kg"],
      ["a₀", "Bohr radius", 5.29177210903e-11, "m"], ["α", "fine-structure constant", 7.2973525693e-3, ""], ["re", "classical electron radius", 2.8179403262e-15, "m"], ["λC", "Compton wavelength", 2.42631023867e-12, "m"],
      ["γp", "proton gyromagnetic ratio", 2.6752218744e8, "1/(s T)"], ["λCp", "proton Compton wavelength", 1.32140985539e-15, "m"], ["λCn", "neutron Compton wavelength", 1.31959090581e-15, "m"],
      ["R∞", "Rydberg constant", 10973731.56816, "1/m"], ["μp", "proton magnetic moment", 1.41060679736e-26, "J/T"], ["μe", "electron magnetic moment", -9.2847647043e-24, "J/T"],
      ["μn", "neutron magnetic moment", -9.6623651e-27, "J/T"], ["μμ", "muon magnetic moment", -4.4904483e-26, "J/T"], ["mτ", "tau mass", 3.16754e-27, "kg"]]],
    ["Physico-chemical", [["u", "atomic mass constant", 1.6605390666e-27, "kg"], ["F", "Faraday constant", 96485.33212, "C/mol"], ["NA", "Avogadro constant", 6.02214076e23, "1/mol"], ["k", "Boltzmann constant", 1.380649e-23, "J/K"],
      ["Vm", "molar volume (273.15 K, 100 kPa)", 0.02271095464, "m³/mol"], ["R", "molar gas constant", 8.314462618, "J/(mol K)"], ["C₁", "first radiation constant", 3.741771852e-16, "W m²"],
      ["C₂", "second radiation constant", 0.01438776877, "m K"], ["σ", "Stefan-Boltzmann constant", 5.670374419e-8, "W/(m² K⁴)"]]],
    ["Adopted and other", [["g", "standard gravity", 9.80665, "m/s²"], ["atm", "standard atmosphere", 101325, "Pa"], ["RK₉₀", "conventional von Klitzing constant", 25812.807, "Ω"], ["KJ₉₀", "conventional Josephson constant", 483597.9e9, "Hz/V"],
      ["t", "Celsius temperature", 273.15, "K"]]],
  ];
  const constant = new Map(CONSTANTS.flatMap(([, list]) => list.map((c) => [`[${c[0]}]`, c])));
  const CONVERSIONS = [
    ["Length", [["in", "cm", 2.54], ["ft", "m", 0.3048], ["yd", "m", 0.9144], ["mile", "km", 1.609344], ["n mile", "m", 1852], ["pc", "km", 3.085677581e13]]],
    ["Area", [["acre", "m²", 4046.856422]]],
    ["Volume", [["gal(US)", "L", 3.785411784], ["gal(UK)", "L", 4.54609]]],
    ["Mass", [["oz", "g", 28.349523125], ["lb", "kg", 0.45359237]]],
    ["Velocity", [["km/h", "m/s", [5, 18]]]],
    ["Pressure", [["atm", "Pa", 101325], ["mmHg", "Pa", 133.322387415], ["kgf/cm²", "Pa", 98066.5], ["lbf/in²", "kPa", 6.894757293]]],
    ["Energy", [["kgf·m", "J", 9.80665], ["cal", "J", 4.1858]]],
    ["Power", [["hp", "kW", 0.7457]]],
    ["Temperature", [["°F", "°C", null]]],
  ];
  const conversion = new Map();
  for (const [, list] of CONVERSIONS) for (const [a, b, f] of list) {
    const k = Array.isArray(f) ? rat(...f) : f && parseNum(f > 1e12 ? f.toExponential().replace("e+", "ᴇ") : String(f));
    conversion.set(`${a}▸${b}`, (x) => (k ? mul(x, k) : mul(sub(x, int(32)), rat(5, 9))));
    conversion.set(`${b}▸${a}`, (x) => (k ? div(x, k) : add(mul(x, rat(9, 5)), int(32))));
  }
  const SYMBOLS = { f: -15, p: -12, n: -9, μ: -6, m: -3, k: 3, M: 6, G: 9, T: 12, P: 15, E: 18 };
  // Names with "(" and how many things go inside.
  const FUNCTIONS = { "sin⁻¹(": [1], "cos⁻¹(": [1], "tan⁻¹(": [1], "sinh⁻¹(": [1], "cosh⁻¹(": [1], "tanh⁻¹(": [1], "sinh(": [1], "cosh(": [1], "tanh(": [1], "sin(": [1], "cos(": [1], "tan(": [1],
    "log(": [1, 2], "ln(": [1], "√(": [1], "∛(": [1], "Abs(": [1], "∫(": [3, 4], "d/dx(": [2, 3], "Σ(": [3], "Π(": [3], "Pol(": [2], "Rec(": [2], "GCD(": [2], "LCM(": [2], "Int(": [1], "Intg(": [1], "Rnd(": [1], "RanInt#(": [2],
    "Arg(": [1], "Conjg(": [1], "ReP(": [1], "ImP(": [1], "Det(": [1], "Trn(": [1], "Identity(": [1], "Ref(": [1], "Rref(": [1], "Angle(": [2], "UnitV(": [1], "P(": [1], "Q(": [1], "R(": [1],
    "Sum(": [1, 99], "Mean(": [1, 99], "Min(": [1, 99], "Max(": [1, 99] };
  const LAZY = new Set(["∫(", "d/dx(", "Σ(", "Π("]); // these work with x themselves
  const STAT = ["x̄", "ȳ", "Σx²y", "Σx²", "Σy²", "Σxy", "Σx³", "Σx⁴", "Σx", "Σy", "σ²x", "σ²y", "s²x", "s²y", "σx", "σy", "sx", "sy", "minX", "maxX", "minY", "maxY", "Q₁", "Med", "Q₃", "Rega", "Regb", "Regc", "Regr", "StatN"];
  const POSTFIX = ["⁻¹", "²", "³", "!", "%", "ᵈ", "ʳ", "ᵍ", "x̂₁", "x̂₂", "x̂", "ŷ", "▸t", ...Object.keys(SYMBOLS).map((s) => `‹${s}›`)];
  const NAMES = [...Object.keys(FUNCTIONS), ...constant.keys(), ...conversion.keys(), ...STAT, ...POSTFIX, "▸a+bi", "▸r∠θ", "PreAns", "MatAns", "VctAns", "MatA", "MatB", "MatC", "MatD", "VctA", "VctB", "VctC", "VctD",
    "Ran#", "Ans", "nPr", "nCr", "÷R", "ˣ√(", "^(", "^", "⌟", "°", "×", "÷", "+", "−", "·", "∠", "(", ")", ",", "π", "=", "A", "B", "C", "D", "E", "F", "M", "x", "y", "z", "t", "θ", "e", "i"].sort((a, b) => b.length - a.length);
  // What a keyboard has instead.
  const TYPED = [["sqrt(", "√("], ["cbrt(", "∛("], ["asin(", "sin⁻¹("], ["acos(", "cos⁻¹("], ["atan(", "tan⁻¹("], ["abs(", "Abs("], ["pi", "π"], ["*", "×"], ["/", "÷"], ["-", "−"], ["X", "x"], ["Y", "y"], [";", ","], ["'", "°"]];

  // One line into its pieces: [{t: its name or "num", s: as written, at}]
  function pieces(text) {
    const out = [];
    let i = 0;
    while (i < text.length) {
      if (/\s/.test(text[i])) { i++; continue; }
      const num = /^(?:\d+\.?\d*|\.\d+)?(?:ᴇ[+\-−]?\d*)?/.exec(text.slice(i))[0];
      if (num) { out.push({ t: "num", s: num, at: i }); i += num.length; continue; }
      const name = NAMES.find((n) => text.startsWith(n, i));
      const typed = !name && TYPED.find(([a]) => text.startsWith(a, i));
      // "asin(" would be found as nothing first: the typed names are longer.
      if (!name && !typed) fail(SYNTAX);
      const s = typed ? typed[0] : name;
      out.push({ t: typed ? typed[1] : name, s, at: i });
      i += s.length;
    }
    return out;
  }

  // The pieces into a tree, by Casio's order: brackets and functions; what
  // comes after a value (², !, ^); fractions; a minus sign; conversions; a
  // left-out ×; nPr nCr ∠; ·; × ÷ ÷R; + −.
  function read(text) {
    const list = pieces(text);
    let at = 0;
    const is = (...names) => list[at] && names.includes(list[at].t);
    const take = () => list[at++];
    const need = (name) => { if (!is(name)) fail(SYNTAX); at++; };
    const close = () => { if (at < list.length) need(")"); }; // the last ones can be left out
    const STARTS = new Set(["(", "π", "e", "i", "Ans", "PreAns", "Ran#", "A", "B", "C", "D", "E", "F", "M", "x", "y", "z", "t", "θ", "MatA", "MatB", "MatC", "MatD", "MatAns", "VctA", "VctB", "VctC", "VctD", "VctAns", ...STAT, ...constant.keys(), ...Object.keys(FUNCTIONS)]);

    function sum() {
      let a = product();
      while (is("+", "−")) { const op = take().t; a = ["bin", op, a, product()]; }
      return a;
    }
    function product() {
      let a = dotted();
      while (is("×", "÷", "÷R")) { const op = take().t; a = ["bin", op, a, dotted()]; }
      return a;
    }
    function dotted() {
      let a = choose();
      while (is("·")) { take(); a = ["bin", "·", a, choose()]; }
      return a;
    }
    function choose() {
      let a = joined();
      while (is("nPr", "nCr", "∠")) { const op = take().t; a = ["bin", op, a, joined()]; }
      return a;
    }
    function joined() { // 2π, 3sin(…), 2(1+x)
      let a = converted();
      while (list[at] && STARTS.has(list[at].t)) a = ["bin", "", a, converted()];
      return a;
    }
    function signed() {
      if (is("−")) { take(); return ["neg", signed()]; }
      if (is("+")) { take(); return signed(); }
      return fraction();
    }
    function converted() {
      let a = signed();
      while (list[at] && (conversion.has(list[at].t) || ["x̂", "x̂₁", "x̂₂", "ŷ", "▸t"].includes(list[at].t))) a = ["post", take().t, a];
      return a;
    }
    function fraction() {
      const parts = [power()];
      while (is("⌟")) { take(); parts.push(is("−") ? (take(), ["neg", power()]) : power()); }
      if (parts.length > 3) fail(SYNTAX);
      return parts.length === 1 ? parts[0] : parts.length === 2 ? ["frac", ...parts] : ["mixed", ...parts];
    }
    function power() {
      let a = value();
      for (;;) {
        if (is("^(")) { take(); a = ["pow", a, sum()]; close(); }
        else if (is("^")) { take(); a = ["pow", a, is("−") ? (take(), ["neg", value()]) : value()]; }
        else if (is("ˣ√(")) { take(); a = ["root", a, sum()]; close(); }
        else if (is("°")) { // degrees ° minutes ° seconds °
          const dms = [a];
          take();
          while (list[at]?.t === "num" && dms.length < 3) { dms.push(value()); need("°"); }
          a = ["dms", ...dms];
        } else if (list[at] && POSTFIX.includes(list[at].t) && !["x̂", "x̂₁", "x̂₂", "ŷ", "▸t"].includes(list[at].t)) a = ["post", take().t, a];
        else return a;
      }
    }
    function value() {
      const p = take();
      if (!p) fail(SYNTAX);
      if (p.t === "num") return ["num", p.s];
      if (p.t === "(") { const a = sum(); close(); return ["group", a]; }
      if (FUNCTIONS[p.t]) {
        const args = [sum()];
        while (is(",")) { take(); args.push(sum()); }
        close();
        const [least, most = least] = FUNCTIONS[p.t];
        if (args.length < least || args.length > most) fail(SYNTAX);
        return ["fn", p.t, ...args];
      }
      if (STARTS.has(p.t)) return ["name", p.t];
      return fail(SYNTAX);
    }
    if (!list.length) fail(SYNTAX);
    let tree = sum();
    if (is("=")) { take(); tree = ["equals", tree, sum()]; }
    if (is("▸a+bi", "▸r∠θ")) tree = ["as", take().t, tree];
    if (at < list.length) fail(SYNTAX);
    return tree;
  }

  // ----------------------------------------------------------- working it out

  const factorial = (n) => { if (n < 0 || n > 69 || !Number.isInteger(n)) fail(MATH); let r = 1n; for (let i = 2n; i <= BigInt(n); i++) r *= i; return r > BIG ? real(Number(r)) : exact(xRat(r)); };
  function permute(n, r, order) {
    if (![n, r].every(Number.isInteger) || r < 0 || n < r || n >= 1e10) fail(MATH);
    if (!order && r > n - r) r = n - r;
    let p = 1n;
    for (let i = 0; i < r; i++) {
      p *= BigInt(n - i);
      if (!order) p /= BigInt(i + 1);
      if (p > 10n ** 100n) fail(MATH);
    }
    return p > BIG ? real(Number(p)) : exact(xRat(p));
  }
  const floorR = (a) => (xIsRat(a.x) ? exact(xRat(xp(a.x) >= 0n || xp(a.x) % xq(a.x) === 0n ? xp(a.x) / xq(a.x) : xp(a.x) / xq(a.x) - 1n)) : real(Math.floor(a.v)));

  // A calculation as a plain function of x (and others), doubles only: for
  // graphs, integrals, solving. NaN where it has no value.
  function fast(tree, env = {}) {
    const vars = { ...env.vars };
    const inner = { ...env, vars, fast: true };
    return (x, name = "x") => {
      vars[name] = sc({ v: x, x: null });
      try {
        const r = go(tree, inner);
        return isSc(r) && !r.im ? r.re.v : NaN;
      } catch (e) { if (e instanceof CalcError) return NaN; throw e; }
    };
  }

  const NODES = [0.991455371120812639206854697526329, 0.949107912342758524526189684047851, 0.864864423359769072789712788640926, 0.741531185599394439863864773280788, 0.586087235467691130294144691693013, 0.405845151377397166906606412076961, 0.207784955007898467600689403773245, 0];
  const WK = [0.022935322010529224963732008058970, 0.063092092629978553290700663189204, 0.104790010322250183839876322541518, 0.140653259715525918745189590510238, 0.169004726639267902826583426598550, 0.190350578064785409913256402421014, 0.204432940075298892414161999234649, 0.209482141084727828012999174891714];
  const WG = [0.129484966168869693270611432679082, 0.279705391489276667901467771423780, 0.381830050505118944950369775488975, 0.417959183673469387755102040816327];
  function gk(f, a, b) {
    const c = (a + b) / 2, h = (b - a) / 2;
    let k = 0, g = 0;
    NODES.forEach((n, i) => {
      const v = n ? f(c - h * n) + f(c + h * n) : f(c);
      k += WK[i] * v;
      if (i % 2) g += WG[(i - 1) / 2] * v;
    });
    return [k * h, Math.abs(k - g) * Math.abs(h)];
  }
  function integrate(f, a, b, tol = 1e-10) {
    if (a === b) return 0;
    let parts = [[a, b, ...gk(f, a, b)]];
    for (let i = 0; i < 400; i++) {
      const total = parts.reduce((s, p) => s + p[2], 0), err = parts.reduce((s, p) => s + p[3], 0);
      if (Number.isNaN(total)) break;
      if (err <= Math.max(tol * Math.abs(total), 1e-14)) return total;
      const w = parts.reduce((m, p, j) => (p[3] > parts[m][3] ? j : m), 0);
      const [l, r] = parts[w], mid = (l + r) / 2;
      if (mid === l || mid === r) break;
      parts.splice(w, 1, [l, mid, ...gk(f, l, mid)], [mid, r, ...gk(f, mid, r)]);
    }
    const total = parts.reduce((s, p) => s + p[2], 0), err = parts.reduce((s, p) => s + p[3], 0);
    if (Number.isFinite(total) && err <= Math.max(1e-6 * Math.abs(total), 1e-9)) return total;
    return fail(Number.isNaN(total) ? MATH : "Time Out");
  }
  function derive(f, a) { // central differences, refined (Ridders)
    let h = Math.max(Math.abs(a) * 0.02, 0.02), best = NaN, err = Infinity;
    let row = [(f(a + h) - f(a - h)) / (2 * h)];
    for (let i = 1; i < 12; i++) {
      h /= 1.6;
      const next = [(f(a + h) - f(a - h)) / (2 * h)];
      let k = 1;
      for (let j = 1; j <= i; j++) {
        k *= 2.56;
        next[j] = (next[j - 1] * k - row[j - 1]) / (k - 1);
        const e = Math.max(Math.abs(next[j] - next[j - 1]), Math.abs(next[j] - row[j - 1]));
        if (e <= err || Number.isNaN(best)) { err = e; best = next[j]; }
      }
      row = next;
    }
    // One side unlike the other (|x| at 0) has no derivative.
    const s = 1e-6 * Math.max(1, Math.abs(a)), l = (f(a) - f(a - s)) / s, r = (f(a + s) - f(a)) / s;
    if (!Number.isFinite(best) || Number.isNaN(f(a)) || Math.abs(l - r) > 1e-2 * Math.max(1, Math.abs(l), Math.abs(r))) fail(MATH);
    return tidy(best, 11);
  }
  const tidy = (v, digits = 13) => { const t = Number(v.toPrecision(digits)); return Math.abs(t) < 1e-13 ? 0 : t; };
  const asReal = (v, digits) => real(tidy(v, digits));

  function go(n, env) {
    const [kind] = n;
    const sub1 = (k) => go(n[k], env);
    const re = (k) => realOf(go(n[k], env));
    const unit = env.angle || "D";
    switch (kind) {
      case "num": { const r = n.known || (n.known = parseNum(n[1])); return { re: env.fast ? { v: r.v, x: null } : r, im: null }; }
      case "group": return sub1(1);
      case "neg": return minus(sub1(1));
      case "name": return named(n[1], env);
      case "frac": return cDiv(scalar(sub1(1)), scalar(sub1(2)));
      case "mixed": { const w = re(1), f = div(re(2), re(3)); return sc(w.v < 0 ? sub(w, f) : add(w, f)); }
      case "dms": {
        const s = n.slice(1).map((_, i) => re(i + 1));
        const total = [ONE, int(60), int(3600)].slice(0, s.length).reduce((t, d, i) => add(t, div(i ? cAbs(sc(s[i])) : cAbs(sc(s[0])), d)), ZERO);
        return sc(s[0].v < 0 ? neg(total) : total);
      }
      case "pow": {
        const a = sub1(1), b = re(2);
        if (a.m) return mPow(a, whole(b));
        // eˣ from Math.exp: closer than e to a power.
        if (n[1][0] === "name" && n[1][1] === "e" && !(b.x && !b.x.length)) return sc(real(Math.exp(b.v)));
        return cPow(scalar(a), sc(b), env);
      }
      case "root": return sc(rootOf(re(1), re(2)));
      case "post": return postfix(n[1], sub1(2), env);
      case "bin": return binary(n[1], n, env, sub1);
      case "equals": return fail(SYNTAX);
      case "as": return { ...sub1(2), as: n[1] };
      case "fn": return call(n[1], n.slice(2), env, unit);
      default: return fail(SYNTAX);
    }
  }
  const scalar = (a) => { if (!isSc(a)) fail(MATH); return a; };
  function rootOf(n, a) {
    if (isInt(n)) return rootR(a, n.v);
    const r = powR(a, div(ONE, n));
    return r || fail(MATH);
  }

  function named(name, env) {
    if (name === "π") return { re: env.fast ? { v: Math.PI, x: null } : { v: Math.PI, x: xPi }, im: null };
    if (name === "e") return { re: { v: Math.E, x: null }, im: null };
    if (name === "i") { if (!env.complex) fail(SYNTAX); return { re: ZERO, im: ONE }; }
    if (name === "Ran#") return sc(rat(Math.floor(Math.random() * 1000), 1000));
    if (name === "Ans") return env.ans || sc(ZERO);
    if (name === "PreAns") return env.preAns || sc(ZERO);
    if (constant.has(name)) return sc(real(constant.get(name)[2]));
    if (/^(Mat|Vct)/.test(name)) return env.stores?.[name] || fail(DIM);
    if (STAT.includes(name)) return sc(env.stat ? env.stat(name) : fail(SYNTAX));
    return env.vars?.[name] || sc(ZERO);
  }

  function postfix(op, a, env) {
    if (op === "²" || op === "³") { const k = op === "²" ? 2 : 3; if (a.m) return mPow(a, k); if (a.w) return fail(MATH); return cPow(a, sc(int(k)), env); }
    if (op === "⁻¹") return a.m ? mInv(a) : cDiv(sc(ONE), scalar(a));
    const x = realOf(a);
    if (op === "!") return sc(factorial(whole(x)));
    if (op === "%") return sc(div(x, int(100)));
    const unit = env.angle || "D";
    if (op === "ᵈ" || op === "ʳ" || op === "ᵍ") {
      const from = { ᵈ: "D", ʳ: "R", ᵍ: "G" }[op];
      if (from === unit) return a;
      const half = (u) => ({ D: int(180), G: int(200), R: { v: Math.PI, x: xPi } })[u];
      return sc(mul(x, div(half(unit), half(from))));
    }
    if (op[0] === "‹") { const p = SYMBOLS[op[1]]; return sc(mul(x, exact(p > 0 ? xRat(10n ** BigInt(p)) : xRat(1n, 10n ** BigInt(-p))))); }
    if (conversion.has(op)) return sc(conversion.get(op)(x));
    return sc(env.stat ? env.stat(op, x) : fail(SYNTAX));
  }

  function binary(op, n, env, side) {
    const a = side(2);
    // As on a phone's calculator: 200+10% is 220.
    if (env.percent && (op === "+" || op === "−") && n[3][0] === "post" && n[3][1] === "%") {
      const b = cMul(scalar(a), go(n[3], env));
      return plus(a, op === "+" ? b : cNeg(b));
    }
    const b = side(3);
    switch (op) {
      case "+": return plus(a, b);
      case "−": return plus(a, minus(b));
      case "×": case "": return times(a, b);
      case "÷": if (isSc(b) && !isSc(a)) return times(cDiv(sc(ONE), b), a); return cDiv(scalar(a), scalar(b));
      case "·": if (a.w && b.w) return sc(dot(a, b)); return times(a, b);
      case "∠": if (!env.complex) fail(SYNTAX); return polar(realOf(a), realOf(b), env.angle || "D");
      case "nPr": case "nCr": return sc(permute(whole(realOf(a)), whole(realOf(b)), op === "nPr"));
      case "÷R": {
        const [x, y] = [realOf(a), realOf(b)];
        if (y.v === 0) fail(MATH);
        if (!isInt(x) || !isInt(y) || x.v < 0 || y.v < 0) return sc(div(x, y));
        const q = floorR(div(x, y));
        return { ...sc(q), and: { name: "R", value: sub(x, mul(q, y)) } };
      }
      default: return fail(SYNTAX);
    }
  }

  function call(name, args, env, unit) {
    const f = name.slice(0, -1);
    if (LAZY.has(name)) {
      const rad = args[0];
      const run = fast(rad, env);
      const [p, q, r] = args.slice(1).map((t) => realOf(go(t, env)));
      if (f === "∫") return sc(asReal(integrate(run, p.v, q.v, r ? Math.max(r.v, 1e-14) : undefined), 12));
      if (f === "d/dx") return sc(asReal(derive(run, p.v), 11));
      const [a, b] = [whole(p), whole(q)];
      if (a > b || b - a > 1e6) fail(ARG);
      const vars = { ...env.vars };
      let total = f === "Σ" ? ZERO : ONE;
      for (let x = a; x <= b; x++) {
        vars.x = sc(int(x));
        const v = realOf(go(rad, { ...env, vars, fast: b - a > 2000 }));
        total = f === "Σ" ? add(total, v) : mul(total, v);
      }
      return sc(total);
    }
    const v = args.map((t) => go(t, env));
    const x = v[0];
    const r = (i = 0) => realOf(v[i]);
    switch (f) {
      case "sin": case "cos": case "tan": return sc(trig(f, r(), unit));
      case "sin⁻¹": case "cos⁻¹": case "tan⁻¹": return sc(arc(f.slice(0, 3), r(), unit));
      case "sinh": case "cosh": case "tanh": return sc(r().v === 0 ? (f === "cosh" ? ONE : ZERO) : real(Math[f](r().v)));
      case "sinh⁻¹": return sc(real(Math.asinh(r().v)));
      case "cosh⁻¹": return sc(real(Math.acosh(r().v)));
      case "tanh⁻¹": return sc(real(Math.atanh(r().v)));
      case "ln": if (r().v <= 0) fail(MATH); return sc(r().x && xSame(r().x, ONE.x) ? ZERO : real(Math.log(r().v)));
      case "log": return sc(logOf(v.length === 2 ? r(0) : int(10), v.length === 2 ? r(1) : r(0)));
      case "√": {
        const a = scalar(x);
        if (!a.im && a.re.v >= 0) return sc(sqrtR(a.re));
        if (!env.complex) fail(MATH);
        if (!a.im) return sc(ZERO, sqrtR(neg(a.re)));
        const m = cAbs(a), p = sqrtR(div(add(m, a.re), TWO)), q = sqrtR(div(sub(m, a.re), TWO));
        return sc(p, a.im.v < 0 ? neg(q) : q);
      }
      case "∛": return sc(rootR(r(), 3));
      case "Abs": return x.w ? sc(norm(x)) : x.m ? each(x, (c) => (c.v < 0 ? neg(c) : c)) : sc(cAbs(x));
      case "Pol": { const z = sc(r(0), r(1)); const m = cAbs(z), t = cArg(z, unit); return { ...sc(m), pair: [["r", m], ["θ", t]] }; }
      case "Rec": { const z = polar(r(0), r(1), unit); return { ...sc(z.re), pair: [["x", z.re], ["y", im0(z)]] }; }
      case "GCD": case "LCM": {
        const [a, b] = [r(0), r(1)].map((k) => BigInt(whole(k)));
        const g = gcd(a, b);
        return sc(f === "GCD" ? exact(xRat(g)) : g ? exact(xRat(abs(a * b) / g)) : ZERO);
      }
      case "Int": return sc(r().v < 0 ? neg(floorR(neg(r()))) : floorR(r()));
      case "Intg": return sc(floorR(r()));
      case "Rnd": return sc(parseNum(plainNumber(r().v, env.format).replace("−", "").replace(/×10\^\((.+)\)/, "ᴇ$1")).v === 0 ? ZERO : signed(r(), env));
      case "RanInt#": { const a = whole(r(0)), b = whole(r(1)); if (a >= b) fail(ARG); return sc(int(a + Math.floor(Math.random() * (b - a + 1)))); }
      case "Arg": return sc(cArg(scalar(x), unit));
      case "Conjg": return sc(x.re, x.im && neg(x.im));
      case "ReP": return sc(scalar(x).re);
      case "ImP": return sc(im0(scalar(x)));
      case "Det": if (!x.m) fail(MATH); return sc(det(x));
      case "Trn": if (!x.m) fail(MATH); return { m: x.m[0].map((_, j) => x.m.map((row) => row[j])) };
      case "Identity": { const k = whole(r()); if (k < 1 || k > 4) fail(ARG); return identity(k); }
      case "Ref": case "Rref": if (!x.m) fail(MATH); return { m: reduce(x, f === "Rref").m };
      case "Angle": { if (!x.w || !v[1].w) fail(MATH); return sc(arc("cos", div(dot(x, v[1]), mul(norm(x), norm(v[1]))), unit)); }
      case "UnitV": { if (!x.w) fail(MATH); const k = norm(x); return { w: x.w.map((c) => div(c, k)) }; }
      case "P": case "Q": case "R": { const p = normalCdf(r().v); return sc(asReal(f === "P" ? p : f === "R" ? normalCdf(-r().v) : Math.abs(p - 0.5), 12)); }
      case "Sum": return sc(v.map(realOf).reduce(add, ZERO));
      case "Mean": return sc(div(v.map(realOf).reduce(add, ZERO), int(v.length)));
      case "Min": return sc(v.map(realOf).reduce((a, b) => (b.v < a.v ? b : a)));
      case "Max": return sc(v.map(realOf).reduce((a, b) => (b.v > a.v ? b : a)));
      default: return fail(SYNTAX);
    }
  }
  function signed(a, env) {
    const n = parseNum(plainNumber(a.v, env.format).replace("−", "").replace(/×10\^\((.+)\)/, "ᴇ$1"));
    return a.v < 0 ? neg(n) : n;
  }
  function logOf(base, a) {
    if (a.v <= 0 || base.v <= 0 || base.v === 1) fail(MATH);
    const l = base.v === 10 ? Math.log10(a.v) : base.v === 2 ? Math.log2(a.v) : Math.log(a.v) / Math.log(base.v);
    // A power of the base has a whole (or a half, a third) logarithm.
    for (const q of [1, 2, 3, 4]) {
      const p = Math.round(l * q);
      if (Math.abs(l * q - p) < 1e-9 && xIsRat(a.x) && xIsRat(base.x) && xSame(powInt(base, p).x, powInt(a, q).x)) return rat(p, q);
    }
    return real(l);
  }

  // ----------------------------------------------------------- distributions

  const LG = [676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  function lgamma(x) {
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x--;
    const t = x + 7.5;
    return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(LG.reduce((s, c, i) => s + c / (x + i + 1), 0.99999999999980993));
  }
  function gammaP(a, x) { // the lower incomplete gamma function, over Γ(a): [lower, upper]
    if (x <= 0) return [0, 1];
    const front = Math.exp(-x + a * Math.log(x) - lgamma(a));
    if (x < a + 1) {
      let s = 1 / a, t = s;
      for (let n = a + 1; Math.abs(t) > Math.abs(s) * 1e-17; n++) { t *= x / n; s += t; }
      return [s * front, 1 - s * front];
    }
    let b = x + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (let i = 1; i < 10000; i++) {
      const an = -i * (i - a);
      b += 2;
      d = 1 / (an * d + b || 1e-300);
      c = b + an / c || 1e-300;
      h *= d * c;
      if (Math.abs(d * c - 1) < 1e-16) break;
    }
    return [1 - front * h, front * h];
  }
  const normalCdf = (z) => { const [lo, up] = gammaP(0.5, (z * z) / 2); return z < 0 ? up / 2 : 0.5 + lo / 2; };
  const normalPdf = (z) => Math.exp(-z * z / 2) / Math.sqrt(2 * Math.PI);
  function normalInverse(p) {
    if (!(p > 0 && p < 1)) fail(MATH);
    let lo = -40, hi = 40, z = 0;
    for (let i = 0; i < 200; i++) { // Newton, kept between two sides
      const d = (z < 0 ? normalCdf(z) - p : (1 - p) - normalCdf(-z));
      if (d > 0) hi = z; else lo = z;
      let next = z - d / normalPdf(z);
      if (!(next > lo && next < hi)) next = (lo + hi) / 2;
      if (Math.abs(next - z) < 1e-15 * Math.max(1, Math.abs(z))) return next;
      z = next;
    }
    return z;
  }
  const lchoose = (n, k) => lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1);
  const binomialPdf = (k, n, p) => {
    if (!Number.isInteger(n) || n < 0 || p < 0 || p > 1) fail(MATH);
    if (!Number.isInteger(k) || k < 0 || k > n) return 0;
    if (p === 0 || p === 1) return k === (p ? n : 0) ? 1 : 0;
    if (n <= 60) return permute(n, k, false).v * p ** k * (1 - p) ** (n - k);
    return Math.exp(lchoose(n, k) + k * Math.log(p) + (n - k) * Math.log1p(-p));
  };
  const poissonPdf = (k, m) => {
    if (!(m >= 0)) fail(MATH);
    if (!Number.isInteger(k) || k < 0) return 0;
    return m === 0 ? Number(k === 0) : Math.exp(k * Math.log(m) - m - lgamma(k + 1));
  };
  const cumulative = (pdf, k) => { let s = 0; for (let i = 0; i <= Math.floor(k); i++) s += pdf(i); return Math.min(s, 1); };

  // ----------------------------------------------------------- equations

  // As many unknowns as rows, exactly where the numbers are: a list of
  // answers, or "No Solution" / "Infinite Solution".
  function simultaneous(m) {
    const n = m.length;
    const r = reduce({ m }, true, n);
    const zero = (c) => (c.x ? !c.x.length : Math.abs(c.v) < 1e-11);
    if (r.rank < n) return r.m.some((row) => row.slice(0, n).every(zero) && !zero(row[n])) ? "No Solution" : "Infinite Solution";
    return r.m.map((row) => row[n]);
  }
  const horner = (co, z) => co.reduce((s, c) => cAdd(cMul(s, z), sc(c)), sc(ZERO));
  // One polynomial over another: [how often, what's left], exactly.
  function over(a, b) {
    a = [...a];
    const out = [];
    while (a.length >= b.length) {
      const k = div(a[0], b[0]);
      out.push(k);
      a = a.map((c, i) => (i < b.length ? sub(c, mul(k, b[i])) : c)).slice(1);
    }
    return [out, a];
  }
  // What a polynomial shares with its slope: the roots it has more than once,
  // which no search finds to more than a few digits.
  function shared(co) {
    const n = co.length - 1;
    let a = co, b = co.slice(0, -1).map((c, i) => mul(c, int(n - i)));
    while (b.length) {
      let r = over(a, b)[1];
      if (r.some((c) => !c.x)) return null;
      while (r.length && !r[0].x.length) r = r.slice(1);
      [a, b] = [b, r];
    }
    return a;
  }
  // Every root of a polynomial (highest power first), real ones first, exact
  // where they're fractions or from what's left as a quadratic.
  function roots(co) {
    co = [...co];
    while (co.length && co[0].v === 0) co.shift();
    if (co.length < 2) fail(MATH);
    const twice = co.length > 3 && co.every((c) => xIsRat(c.x)) && shared(co);
    if (twice && twice.length > 1) return [...roots(over(co, twice)[0]), ...roots(twice)].sort((x, y) => Boolean(x.im) - Boolean(y.im) || y.re.v - x.re.v);
    const out = [];
    while (co.length > 3) {
      const near = durand(co).filter((z) => Math.abs(z.im) < 1e-6 * Math.max(1, Math.abs(z.re)));
      let hit = null;
      if (co.every((c) => xIsRat(c.x))) {
        for (const z of near) for (let q = 1; q <= 1000 && !hit; q++) {
          const p = Math.round(z.re * q);
          if (Math.abs(p / q - z.re) < 1e-5 * Math.max(1, Math.abs(z.re))) { const c = rat(p, q), v = horner(co, sc(c)).re; if (v.x && !v.x.length) hit = c; }
        }
      }
      if (!hit) break;
      out.push(sc(hit));
      let carry = ZERO;
      co = co.slice(0, -1).map((c) => (carry = add(c, mul(carry, hit))));
    }
    if (co.length > 3) out.push(...durand(co).map((z) => polish(co, z)));
    else if (co.length === 3) {
      const [a, b, c] = co, d = sub(mul(b, b), mul(int(4), mul(a, c))), t = mul(TWO, a);
      if (d.v >= 0) { const s = sqrtR(d); out.push(sc(div(sub(s, b), t)), sc(div(sub(neg(s), b), t))); }
      else { const s = div(sqrtR(neg(d)), t), m = div(neg(b), t); out.push(sc(m, s), sc(m, neg(s))); }
    } else if (co.length === 2) out.push(sc(div(neg(co[1]), co[0])));
    return out.sort((x, y) => Boolean(x.im) - Boolean(y.im) || y.re.v - x.re.v);
  }
  function durand(co) {
    const c = co.map((k) => k.v / co[0].v), n = c.length - 1;
    const size = 1 + Math.max(...c.slice(1).map(Math.abs));
    let z = Array.from({ length: n }, (_, k) => { const t = 0.4 + (2 * Math.PI * k) / n, r = size ** 0.5; return { re: r * Math.cos(t), im: r * Math.sin(t) }; });
    for (let turn = 0; turn < 2000; turn++) {
      let moved = 0;
      z = z.map((p, i) => {
        let a = { re: 0, im: 0 }, b = { re: 1, im: 0 };
        for (const k of c) a = { re: a.re * p.re - a.im * p.im + k, im: a.re * p.im + a.im * p.re };
        z.forEach((q, j) => { if (j !== i) { const x = p.re - q.re, y = p.im - q.im; b = { re: b.re * x - b.im * y, im: b.re * y + b.im * x }; } });
        const d = b.re * b.re + b.im * b.im || 1e-300;
        const step = { re: (a.re * b.re + a.im * b.im) / d, im: (a.im * b.re - a.re * b.im) / d };
        moved = Math.max(moved, Math.hypot(step.re, step.im));
        return { re: p.re - step.re, im: p.im - step.im };
      });
      if (moved < 1e-15 * size) break;
    }
    return z;
  }
  function polish(co, z) {
    if (Math.abs(z.im) < 1e-7 * Math.max(1, Math.abs(z.re))) {
      let x = z.re;
      for (let i = 0; i < 20; i++) {
        let f = 0, d = 0;
        for (const c of co) { d = d * x + f; f = f * x + c.v; }
        if (!d || !Number.isFinite(f / d) || Math.abs(f / d) > 1e-3 * Math.max(1, Math.abs(x))) break;
        x -= f / d;
      }
      return sc(asReal(x, 12));
    }
    return sc(asReal(z.re, 12), asReal(z.im, 12));
  }
  // Where a polynomial is above (or below) zero: [{from, to, ends}] with null
  // for no end, or "All Real Numbers" / "No Solution".
  function inequality(co, op) {
    const f = (x) => co.reduce((s, c) => s * x + c.v, 0);
    const at = roots(co).filter((z) => !z.im).map((z) => z.re).sort((a, b) => a.v - b.v).filter((r, i, l) => !i || Math.abs(r.v - l[i - 1].v) > 1e-9 * Math.max(1, Math.abs(r.v)));
    const open = op === "<" || op === ">", want = (y) => (">≥".includes(op) ? y > 0 : y < 0);
    const marks = [null, ...at, null];
    const inside = marks.slice(1).map((b, i) => { const a = marks[i]; return want(f(a && b ? (a.v + b.v) / 2 : a ? a.v + 1 : b ? b.v - 1 : 0)); });
    const out = [];
    inside.forEach((yes, i) => {
      const last = out.at(-1);
      if (yes && !open && last && last.to === marks[i] && marks[i]) last.to = marks[i + 1]; // the point between belongs too
      else if (yes) out.push({ from: marks[i], to: marks[i + 1] });
      if (!open && !yes && !inside[i + 1] && marks[i + 1]) out.push({ from: marks[i + 1], to: marks[i + 1] }); // it only touches zero
    });
    if (out.length === 1 && !out[0].from && !out[0].to) return "All Real Numbers";
    return out.length ? out : "No Solution";
  }
  // SOLVE: from a guess, x where the two sides meet. {x, diff}
  function solve(tree, name, guess, env) {
    const f = fast(tree[0] === "equals" ? ["bin", "−", tree[1], tree[2]] : tree, env);
    const g = (x) => f(x, name);
    let x = guess, y = g(x);
    if (Number.isNaN(y)) { x = guess + 0.1; y = g(x); }
    for (let i = 0; i < 100 && y !== 0; i++) {
      const h = Math.max(Math.abs(x) * 1e-6, 1e-7);
      const d = (g(x + h) - g(x - h)) / (2 * h);
      let step = y / d;
      if (!Number.isFinite(step)) { x += 0.37 * (i + 1); y = g(x); continue; }
      let next = g(x - step);
      for (let k = 0; k < 30 && !(Math.abs(next) < Math.abs(y)); k++) { step /= 2; next = g(x - step); }
      if (!(Math.abs(next) < Math.abs(y))) break;
      x -= step; y = next;
      if (Math.abs(step) < 1e-15 * Math.max(1, Math.abs(x))) break;
    }
    if (!(Math.abs(y) < 1e-8 * Math.max(1, Math.abs(x)))) {
      // No luck from there: look for a change of sign further and further out.
      for (let w = 0.5; w < 1e6; w *= 1.5) for (const [a, b] of [[guess, guess + w], [guess - w, guess]]) {
        let l = a, r = b, fl = g(l), fr = g(r);
        if (!(fl * fr < 0)) continue;
        for (let i = 0; i < 200; i++) { const m = (l + r) / 2, fm = g(m); if (fm * fl > 0) { l = m; fl = fm; } else { r = m; fr = fm; } }
        if (Math.abs(g((l + r) / 2)) < 1e-6) { const t = tidy((l + r) / 2, 12); return { x: t, diff: g(t) || 0 }; }
      }
      fail("Can't Solve");
    }
    const t = tidy(x, 12);
    if (Math.abs(g(t)) <= Math.abs(y) + 1e-12) { x = t; y = g(t); }
    return { x, diff: y };
  }
  function factorize(n) {
    if (!Number.isInteger(n) || n < 1 || n >= 1e10) fail(MATH);
    const out = [];
    for (let f = 2; f * f <= n; f += f === 2 ? 1 : 2) { let k = 0; while (n % f === 0) { n /= f; k++; } if (k) out.push([f, k]); }
    if (n > 1 || !out.length) out.push([n, 1]);
    return out;
  }

  // ----------------------------------------------------------- statistics

  const REGRESSIONS = [["y=a+bx", (x) => x, (y) => y, (a) => a, (b) => b], ["y=a+bx+cx²"], ["y=a+b·ln(x)", Math.log, (y) => y, (a) => a, (b) => b], ["y=a·e^(bx)", (x) => x, Math.log, Math.exp, (b) => b],
    ["y=a·b^x", (x) => x, Math.log, Math.exp, Math.exp], ["y=a·x^b", Math.log, Math.log, Math.exp, (b) => b], ["y=a+b/x", (x) => 1 / x, (y) => y, (a) => a, (b) => b]];
  // list: [[x, y or null, how often]]. kind: which regression.
  function statistics(list, kind = 0) {
    const two = list.some((r) => r[1] !== null && r[1] !== undefined);
    const S = (f) => list.reduce((s, r) => s + f(r[0], r[1]) * r[2], 0);
    const n = S(() => 1);
    if (!(n > 0) || list.some((r) => r[2] < 0)) fail(MATH);
    const v = { StatN: n, "Σx": S((x) => x), "Σx²": S((x) => x * x) };
    const spread = (sum, sq, name) => {
      const mean = sum / n, about = name === "x" ? S((x) => (x - mean) ** 2) : S((_, y) => (y - mean) ** 2);
      v[name === "x" ? "x̄" : "ȳ"] = mean;
      v[`σ²${name}`] = about / n; v[`σ${name}`] = Math.sqrt(about / n);
      v[`s²${name}`] = n > 1 ? about / (n - 1) : NaN; v[`s${name}`] = Math.sqrt(v[`s²${name}`]);
    };
    spread(v["Σx"], v["Σx²"], "x");
    const seen = list.filter((r) => r[2] > 0).sort((a, b) => a[0] - b[0]);
    v.minX = seen[0][0]; v.maxX = seen.at(-1)[0];
    if (!two) {
      if (list.every((r) => Number.isInteger(r[2]))) {
        const nth = (k) => { let c = 0; for (const r of seen) { c += r[2]; if (c >= k) return r[0]; } return NaN; };
        const middle = (from, count) => (count < 1 ? seen[0][0] : (nth(from + Math.floor((count + 1) / 2)) + nth(from + Math.floor(count / 2) + 1)) / 2);
        const half = Math.floor(n / 2);
        v.Med = middle(0, n); v["Q₁"] = middle(0, half); v["Q₃"] = middle(n - half, half);
      }
      return { values: v, two, estimate: () => fail(SYNTAX) };
    }
    Object.assign(v, { "Σy": S((_, y) => y), "Σy²": S((_, y) => y * y), "Σxy": S((x, y) => x * y), "Σx³": S((x) => x ** 3), "Σx²y": S((x, y) => x * x * y), "Σx⁴": S((x) => x ** 4) });
    spread(v["Σy"], v["Σy²"], "y");
    v.minY = Math.min(...seen.map((r) => r[1])); v.maxY = Math.max(...seen.map((r) => r[1]));
    let estimate;
    if (kind === 1) {
      const s = simultaneous([[n, v["Σx"], v["Σx²"], v["Σy"]], [v["Σx"], v["Σx²"], v["Σx³"], v["Σxy"]], [v["Σx²"], v["Σx³"], v["Σx⁴"], v["Σx²y"]]].map((r) => r.map(real)));
      const [a, b, c] = Array.isArray(s) ? s.map((k) => tidy(k.v, 12)) : [NaN, NaN, NaN];
      Object.assign(v, { Rega: a, Regb: b, Regc: c });
      estimate = (op, y) => {
        if (op === "ŷ") return a + b * y + c * y * y;
        const d = b * b - 4 * c * (a - y);
        if (d < 0) fail(MATH);
        return (-b + (op === "x̂₂" ? -1 : 1) * Math.sqrt(d)) / (2 * c);
      };
    } else {
      const [, fx, fy, ga, gb] = REGRESSIONS[kind];
      const X = list.map((r) => fx(r[0])), Y = list.map((r) => fy(r[1])), W = list.map((r) => r[2]);
      const sum = (f) => W.reduce((s, w, i) => s + w * f(X[i], Y[i]), 0);
      const mx = sum((x) => x) / n, my = sum((_, y) => y) / n;
      const sxx = sum((x) => (x - mx) ** 2), syy = sum((_, y) => (y - my) ** 2), sxy = sum((x, y) => (x - mx) * (y - my));
      const b = sxy / sxx, a = my - b * mx;
      Object.assign(v, { Rega: ga(a), Regb: gb(b), Regr: syy ? sxy / Math.sqrt(sxx * syy) : NaN });
      const back = { 0: (t) => t, 2: Math.exp, 3: (t) => t, 4: (t) => t, 5: Math.exp, 6: (t) => 1 / t }[kind];
      const out = kind === 3 || kind === 4 || kind === 5 ? Math.exp : (t) => t;
      estimate = (op, y) => (op === "ŷ" ? out(a + b * fx(y)) : back((fy(y) - a) / b));
    }
    return { values: v, two, estimate };
  }
  // env.stat for a set of data: its values and estimates inside calculations.
  const statOf = (s) => (name, x) => {
    if (name === "▸t") return real((x.v - s.values["x̄"]) / s.values["σx"]);
    const v = x ? s.estimate(name, x.v) : s.values[name];
    if (v === undefined) fail(MATH);
    return Number.isInteger(v) && Math.abs(v) < 1e15 ? int(v) : asReal(v, 14);
  };

  // ----------------------------------------------------------- base-N (32 bits)

  const BASES = { BIN: 2, OCT: 8, DEC: 10, HEX: 16 };
  const wrap = (n) => { if (n > 0x7fffffffn || n < -0x80000000n) fail(MATH); return n; };
  function baseRun(text, base, env = {}) {
    const digits = { BIN: /^[01]+/, OCT: /^[0-7]+/, DEC: /^\d+/, HEX: /^[\dA-F]+/ };
    const prefix = { "ᵈ": "DEC", "ʰ": "HEX", "ᵇ": "BIN", "ᵒ": "OCT" };
    const list = [];
    let s = text;
    const number = (d, b) => { const v = [...d].reduce((n, c) => n * BigInt(BASES[b]) + BigInt(parseInt(c, 16)), 0n); if (b === "DEC" ? v > 0x7fffffffn + 1n : v > 0xffffffffn) fail(MATH); return b === "DEC" ? v : BigInt.asIntN(32, v); };
    while ((s = s.trimStart())) {
      const w = /^(xnor|xor|and|or|Not\(|Neg\(|Ans|[()+×÷*/−-])/.exec(s);
      if (w) { list.push({ "*": "×", "/": "÷", "-": "−" }[w[0]] || w[0]); s = s.slice(w[0].length); continue; }
      const b = prefix[s[0]] || base;
      if (prefix[s[0]]) s = s.slice(1);
      const d = digits[b].exec(s);
      if (!d) fail(SYNTAX);
      list.push(number(d[0], b));
      s = s.slice(d[0].length);
    }
    let at = 0;
    const level = (ops, next) => () => { let a = next(); while (ops[list[at]] && typeof list[at] === "string") { const op = ops[list[at++]]; a = wrap(op(a, next())); } return a; };
    const one = () => {
      const t = list[at++];
      if (typeof t === "bigint") return t;
      if (t === "−") return -one();
      if (t === "Ans") return wrap(env.ans ?? 0n);
      if (t === "(" || t === "Not(" || t === "Neg(") { const v = all(); if (at < list.length && list[at++] !== ")") fail(SYNTAX); return t === "(" ? v : wrap(t === "Not(" ? ~v : -v); }
      return fail(SYNTAX);
    };
    const mulLevel = level({ "×": (a, b) => a * b, "÷": (a, b) => { if (!b) fail(MATH); return a / b; } }, one);
    const addLevel = level({ "+": (a, b) => a + b, "−": (a, b) => a - b }, mulLevel);
    const andLevel = level({ and: (a, b) => a & b }, addLevel);
    const all = level({ or: (a, b) => a | b, xor: (a, b) => a ^ b, xnor: (a, b) => ~(a ^ b) }, andLevel);
    if (!list.length) fail(SYNTAX);
    const v = all();
    if (at < list.length) fail(SYNTAX);
    return wrap(v);
  }
  const baseText = (v, base) => (base === "DEC" ? String(v).replace("-", "−") : BigInt.asUintN(32, v).toString(BASES[base]).toUpperCase().padStart(base === "BIN" ? 32 : 0, "0"));

  // ----------------------------------------------------------- writing it

  // {m: digits, e: power of ten or null} in the format set: {k: "norm1",
  // "norm2", "fix" or "sci", n}
  function digitsOf(v, format = { k: "norm1" }) {
    const { k, n = 0 } = format;
    const a = Math.abs(v);
    if (k === "fix" && a < 1e10) return { m: v.toFixed(n), e: null };
    if (k === "sci" || a >= 1e10 || (a && a < (k === "norm2" ? 1e-9 : 1e-2))) {
      const [m, e] = v.toExponential(k === "sci" ? (n || 10) - 1 : 9).split("e");
      return { m: k === "sci" ? m : strip(m), e: Number(e) };
    }
    const m = strip(v.toPrecision(10).includes("e") ? v.toFixed(20) : v.toPrecision(10));
    return { m, e: null };
  }
  const strip = (m) => (m.includes(".") ? m.replace(/\.?0+$/, "") : m);
  const dash = (s) => s.replace("-", "−");
  const plainNumber = (v, format) => { const d = digitsOf(v, format); return dash(d.e === null ? d.m : `${d.m}×10^(${d.e})`); };
  // Engineering: a power that's a multiple of 3, shifted by the ENG keys.
  function engineering(v, shift = 0) {
    if (!v) return { m: "0", e: 0 };
    let e = Math.floor(Number(v.toExponential(9).split("e")[1]) / 3) * 3 - shift * 3;
    return { m: strip((v / 10 ** e).toPrecision(10).includes("e") ? String(Number((v / 10 ** e).toPrecision(10))) : (v / 10 ** e).toPrecision(10)), e };
  }

  // A tree for the page (MathML's own names): "text" or [tag, ...children].
  const mn = (s) => ["mn", s], mo = (s) => ["mo", s], mi = (s) => ["mi", s];
  const row = (...k) => (k.length === 1 ? k[0] : ["mrow", ...k]);
  function numberTree(v, format, o = {}) {
    const d = o.eng !== undefined && o.eng !== null ? engineering(v, o.eng) : digitsOf(v, format);
    const symbol = o.symbols && Object.entries(SYMBOLS).find(([, p]) => p === d.e);
    if (symbol) return row(mn(dash(d.m)), mi(symbol[0]));
    return d.e === null || (d.e === 0 && o.eng !== undefined) ? mn(dash(d.m)) : row(mn(dash(d.m)), mo("×"), ["msup", mn("10"), mn(dash(String(d.e)))]);
  }
  // Exact ones as Casio shows them: up to 10 digits, two roots at most, or a
  // multiple of π. Else null, and it's a decimal.
  function exactTree(x, mixed) {
    if (!x.length) return mn("0");
    const len = (n) => String(abs(n)).length;
    if (xIsRat(x)) {
      const { p, q } = x[0], sign = p < 0n ? [mo("−")] : [], n = abs(p);
      if (q === 1n) return len(p) <= 10 ? row(...sign, mn(String(n))) : null;
      if (len(p) + len(q) > 9) return null;
      if (mixed && n > q) return row(...sign, mn(String(n / q)), ["mfrac", mn(String(n % q)), mn(String(q))]);
      return row(...sign, ["mfrac", mn(String(n)), mn(String(q))]);
    }
    if (x.length > 2 || x.some((t) => t.r > 999n)) return null;
    if (x.some((t) => t.k) && (x.length > 1 || x[0].k !== 1 || x[0].r !== 1n)) return null;
    let q = 1n;
    for (const t of x) q = (q * t.q) / gcd(q, t.q);
    const terms = [...x].sort((a, b) => (a.r === 1n ? -1 : b.r === 1n ? 1 : a.r > b.r ? -1 : 1)).map((t) => ({ n: (t.p * q) / t.q, r: t.r, k: t.k }));
    if (terms[0].n < 0n && terms[1]?.n > 0n) terms.reverse();
    if (q > 999n || terms.some((t) => abs(t.n) > 999n)) return null;
    const one = (t) => { const c = abs(t.n), tail = [...(t.r > 1n ? [["msqrt", mn(String(t.r))]] : []), ...(t.k ? [mi("π")] : [])]; return [...(c > 1n || !tail.length ? [mn(String(c))] : []), ...tail]; };
    const alone = terms.length === 1 && terms[0].n < 0n;
    const top = terms.flatMap((t, i) => [...(i ? [mo(t.n < 0n ? "−" : "+")] : t.n < 0n && !alone ? [mo("−")] : []), ...one(t)]);
    return row(...(alone ? [mo("−")] : []), q === 1n ? row(...top) : ["mfrac", row(...top), mn(String(q))]);
  }
  // how: {decimal, mixed, eng, symbols, polar, dms}, with env's format and unit.
  function show(value, env = {}, how = {}) {
    const one = (a) => (how.dms ? dmsTree(a.v) : (!how.decimal && how.eng === undefined && a.x && !(env.format && /fix|sci/.test(env.format.k) && !xIsRat(a.x) && false) && exactTree(a.x, how.mixed)) || numberTree(a.v, env.format, how));
    if (value.pair) return row(...value.pair.flatMap(([n, v], i) => [...(i ? [mo(",")] : []), mi(n), mo("="), one(v)]));
    if (value.and) return row(one(value.re), mo(","), mi(value.and.name), mo("="), one(value.and.value));
    if (value.m) return row(mo("["), ["mtable", ...value.m.map((r) => ["mtr", ...r.map((c) => ["mtd", one(c)])])], mo("]"));
    if (value.w) return row(mo("("), ["mtable", ["mtr", ...value.w.map((c) => ["mtd", one(c)])]], mo(")"));
    if (value.im && (value.as ? value.as === "▸r∠θ" : how.polar)) return row(one(cAbs(value)), mo("∠"), one(cArg(value, env.angle || "D")));
    if (!value.im) return one(value.re);
    const i = value.im, minus1 = i.v < 0, size = minus1 ? neg(i) : i;
    return row(...(value.re.v ? [one(value.re), mo(minus1 ? "−" : "+")] : minus1 ? [mo("−")] : []), ...(size.v === 1 ? [] : [one(size)]), mi("i"));
  }
  function dmsTree(v) {
    const sign = v < 0 ? "−" : "";
    let s = Math.round(Math.abs(v) * 360000) / 100;
    const d = Math.floor(s / 3600);
    s -= d * 3600;
    const m = Math.floor(s / 60 + 1e-9);
    return mn(`${sign}${d}°${m}′${strip(Math.max(0, s - m * 60).toFixed(2))}″`);
  }
  // A tree as one line of text, to copy and to read out.
  function line(t) {
    if (typeof t === "string") return t;
    const [tag, ...k] = t, all = () => k.map(line).join("");
    const wrapIt = (s) => (/^[\w.πθ√₀-₉]*$/.test(s) ? s : `(${s})`);
    if (tag === "mfrac") return `${wrapIt(line(k[0]))}/${wrapIt(line(k[1]))}`;
    if (tag === "msqrt") return `√${wrapIt(all())}`;
    if (tag === "mroot") return `${line(k[1])}√(${line(k[0])})`;
    if (tag === "msup") return `${line(k[0])}^${wrapIt(line(k[1]))}`;
    if (tag === "msub") return `${line(k[0])}_${line(k[1])}`;
    if (tag === "mtable") return k.map(line).join("; ");
    if (tag === "mtr") return k.map(line).join(", ");
    return all();
  }

  // The calculation itself, as in a textbook.
  function tree(n) {
    const kids = n.slice(1);
    const bare = (k) => tree(k[0] === "group" ? k[1] : k); // the bar or the raised place says it already
    switch (n[0]) {
      case "num": { const [m, e] = n[1].split("ᴇ"); return e === undefined ? mn(m) : row(...(m ? [mn(m), mo("×")] : []), ["msup", mn("10"), mn(dash(e) || "□")]); }
      case "group": return row(mo("("), tree(n[1]), mo(")"));
      case "neg": return row(mo("−"), tree(n[1]));
      case "name": return n[1][0] === "[" ? mi(n[1].slice(1, -1)) : mi(n[1]);
      case "frac": return ["mfrac", bare(n[1]), bare(n[2])];
      case "mixed": return row(tree(n[1]), ["mfrac", bare(n[2]), bare(n[3])]);
      case "dms": return row(...kids.flatMap((k, i) => [tree(k), mo("°′″"[i])]));
      case "pow": return ["msup", tree(n[1]), bare(n[2])];
      case "root": return ["mroot", tree(n[2]), tree(n[1])];
      case "post": { const sup = { "²": "2", "³": "3", "⁻¹": "−1", ᵈ: "°", ʳ: "r", ᵍ: "g" }[n[1]]; return sup ? ["msup", tree(n[2]), mn(sup)] : row(tree(n[2]), mo(n[1].replace(/[‹›]/g, ""))); }
      case "bin": return n[1] === "nPr" || n[1] === "nCr" ? row(tree(n[2]), mi(n[1][1]), tree(n[3])) : row(tree(n[2]), ...(n[1] ? [mo(n[1])] : []), tree(n[3]));
      case "equals": return row(tree(n[1]), mo("="), tree(n[2]));
      case "as": return row(tree(n[2]), mo(n[1]));
      case "fn": {
        const a = n.slice(2), f = n[1].slice(0, -1), t = a.map(tree);
        if (f === "√") return ["msqrt", t[0]];
        if (f === "∛") return ["mroot", t[0], mn("3")];
        if (f === "Abs") return row(mo("|"), t[0], mo("|"));
        if (f === "log" && a.length === 2) return row(["msub", mi("log"), t[0]], mo("("), t[1], mo(")"));
        if (f === "∫") return row(["msubsup", mo("∫"), t[1], t[2]], t[0], mi("dx"));
        if (f === "d/dx") return row(["mfrac", mi("d"), mi("dx")], mo("("), t[0], mo(")"), ["msub", mo("|"), row(mi("x"), mo("="), t[1])]);
        if (f === "Σ" || f === "Π") return row(["munderover", mo(f === "Σ" ? "∑" : "∏"), row(mi("x"), mo("="), t[1]), t[2]], mo("("), t[0], mo(")"));
        const m = /^(\w+)⁻¹$/.exec(f);
        return row(m ? ["msup", mi(m[1]), mn("−1")] : mi(f), mo("("), ...t.flatMap((x, i) => (i ? [mo(","), x] : [x])), mo(")"));
      }
      default: return mn("?");
    }
  }

  return { CalcError, fail, read, pieces, run: (text, env = {}) => go(typeof text === "string" ? read(text) : text, env), fast, show, line, tree, numberTree, plainNumber,
    sc, real, int, rat, exact, asReal, tidy, add, sub, mul, div, neg, sqrtR, det, reduce, mInv, simultaneous, roots, inequality, solve, factorize, integrate, derive,
    statistics, statOf, REGRESSIONS, normalCdf, normalPdf, normalInverse, binomialPdf, poissonPdf, cumulative, gammaP, lgamma, permute,
    baseRun, baseText, CONSTANTS, CONVERSIONS, SYMBOLS, STAT };
})();
if (typeof module !== "undefined") module.exports = calcEngine;
