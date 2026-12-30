// What Calculator worked out, told to adlerOS with its day and time, so a day
// and Your Year can show it (features/calculations.py). Told once: each has a
// name of its own, and waits here while the server's away. What this browser
// had from before days were kept is told once too, without one.
// Uses cu, cuSave, cuDraw, cuResult, cuFocus, cuBuild, openCalculator,
// CU_KEY, CU_MODES, CU_APPS, tdYmd, api, toast, winLoad, winSave,
// confirmDialog, $.
"use strict";

const CU_SENT = "adleros.calculatorSent"; // {had: what was here before is told, wait: [not told yet]}
const CU_WAIT = 1000, CU_SEND = 200;

const cuWaiting = () => { const kept = winLoad(CU_SENT, null); return { had: kept?.had === true, wait: Array.isArray(kept?.wait) ? kept.wait : [] }; };
const cuOwnId = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, "0")).join("");
const cuPost = async (path, body) => (await api(`/api/calculator/${path}`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }))).status;

// The part of the calculator in use, and the name of one.
const cuKind = () => (cu.view === "sci" ? cu.mode : cu.view === "graph" ? cu.data.gapp?.app || "graph" : "basic");
const cuKindName = (view, kind) => (view === "basic" ? "Basic" : kind === "calc" ? "Scientific" : (view === "graph" ? CU_APPS : CU_MODES).find(([id]) => id === kind)?.[1] || "Scientific");

// A calculation in one line. A form's or an equation's has its own = in it.
const cuOwnEquals = (text, said) => /[:=]/.test(text) || /=/.test(said);
const cuSays = (text, said) => (!said ? text : cuOwnEquals(text, said) ? `${text} → ${said.replace(/^= /, "")}` : `${text} = ${said}`);

// One more: what was typed, what came out, and the number it is, if it's one.
function cuKeep(text, said, value = null, kind = cuKind()) {
  if (!String(text).trim()) return;
  const now = new Date(), kept = cuWaiting();
  kept.wait.push({ id: cuOwnId(), at: Math.floor(now / 1000), day: tdYmd(now), hour: now.getHours(), view: cu.view, kind, text: String(text).slice(0, 300), said: String(said ?? "").slice(0, 300), value: Number.isFinite(value) ? value : null });
  winSave(CU_SENT, { ...kept, wait: kept.wait.slice(-CU_WAIT) });
  cuTell();
}

let cuTelling = false;
async function cuTell() {
  if (cuTelling) return;
  cuTelling = true;
  try {
    for (;;) {
      const some = cuWaiting().wait.slice(0, CU_SEND);
      if (!some.length) return;
      const status = await cuPost("keep", { items: some });
      if (status !== 200 && status !== 400) return; // away: with the next one
      const told = new Set(some.map((c) => c.id)), kept = cuWaiting();
      winSave(CU_SENT, { ...kept, wait: kept.wait.filter((c) => !told.has(c.id)) });
    }
  } finally { cuTelling = false; }
}

// At the start of the page: what's still waiting, and once, the old history.
function cuTellOld() {
  const kept = cuWaiting();
  if (!kept.had) {
    const old = winLoad(CU_KEY, null)?.history, number = (said) => { const n = Number(String(said).replaceAll("−", "-")); return String(said).trim() && Number.isFinite(n) ? n : null; };
    const items = (Array.isArray(old) ? old : []).filter((h) => h?.text && ["basic", "sci", "graph"].includes(h.view)).reverse()
      .map((h) => ({ id: cuOwnId(), view: h.view, kind: h.view === "sci" ? "calc" : h.view, text: String(h.text).slice(0, 300), said: String(h.said ?? "").slice(0, 300), value: number(h.said) }));
    winSave(CU_SENT, { had: true, wait: [...items, ...kept.wait] });
  }
  cuTell();
}

// Clears a calculator's history (or all): here, and what's kept with days.
async function cuForget(view, name) {
  if (!await confirmDialog({ title: `Clear ${name}?`, body: "It goes from this device, from your days and from Your Year. Other devices keep their own last 40.", button: "Clear", destructive: true })) return false;
  if (await cuPost("forget", view ? { view } : {}) !== 200) { toast("adlerOS can't be reached, so nothing was cleared."); return false; }
  const kept = cuWaiting();
  winSave(CU_SENT, { ...kept, wait: view ? kept.wait.filter((c) => c.view !== view) : [] });
  cu.history = view ? cu.history.filter((h) => h.view !== view) : [];
  cuSave();
  return true;
}

// A calculation from another day, back on the line it was made on.
function cuAgain(c) {
  cuBuild();
  const lined = c.view === "basic" || ["calc", "complex", "base", "matrix", "vector", "stat"].includes(c.kind);
  if (c.view === "sci") cu.mode = CU_MODES.some(([id]) => id === c.kind) ? c.kind : "calc";
  if (c.view === "graph" && CU_APPS.some(([id]) => id === c.kind)) cu.data.gapp = { app: "graph", pad: true, ...cu.data.gapp, app: c.kind };
  openCalculator(c.view);
  if (!lined || !$("cu-entry")) return;
  $("cu-entry").value = c.text;
  cu.done = false;
  cuResult();
  cuFocus();
}
