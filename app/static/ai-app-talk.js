// AI: an answer as it comes. The server sends one JSON object on each line
// (app/routes/ai.py), in pieces that end anywhere, even inside a letter.
// A chat here is what the server has of it, with what's coming added:
// {id, title, apps, messages, auto, run}. It goes on being read when you look
// at another chat or close the window.
// Uses api, showLock, toast; ai-app.js, ai-app-cards.js.
"use strict";

const AC_QUIET = 45000; // the server says something every ten seconds, so after this it's gone

// Every whole line of a stream as an object, in order.
async function acEach(stream, each) {
  const reader = stream.getReader(), letters = new TextDecoder();
  let rest = "", timer = null;
  const lost = () => new Promise((_, no) => { timer = setTimeout(() => no(new Error("lost")), AC_QUIET); });
  const line = (text) => { if (text.trim()) each(JSON.parse(text)); };
  try {
    for (;;) {
      const { done, value } = await Promise.race([reader.read(), lost()]);
      clearTimeout(timer);
      rest += done ? letters.decode() : letters.decode(value, { stream: true });
      const lines = rest.split("\n");
      rest = lines.pop();
      lines.forEach(line);
      if (done) return line(rest);
    }
  } finally {
    clearTimeout(timer);
    reader.cancel().catch(() => {});
  }
}

const acSay = (path, body, more = {}) => ({ method: "POST", credentials: "same-origin", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body), ...more });

// begun: what to show once the server took it. refused: what to do when it didn't.
async function acStream(c, path, body, begun, refused) {
  const stop = new AbortController(), run = c.run = { stop, speaks: null, end: null, by: null, last: null };
  c.problem = null;
  acPaint(c);
  let why = null;
  try {
    const response = await fetch(`/api/ai/${path}`, acSay(path, body, { signal: stop.signal }));
    if (!response.ok) {
      const said = await response.json().catch(() => null);
      if (response.status === 401) showLock();
      why = said?.error || "adlerOS's server didn't answer.";
    } else {
      begun?.();
      acPaint(c);
      await acEach(response.body, (e) => acHeard(c, e));
      if (!run.end) c.problem = { text: "The connection to adlerOS broke off.", again: true };
    }
  } catch {
    if (!run.end && !stop.signal.aborted) c.problem = { text: "The connection to adlerOS broke off.", again: true };
  }
  const whole = run.end && run.end !== "closed";
  c.run = null;
  for (const m of c.messages) for (const x of m.looked || []) if (x.ok === null) { x.ok = false; acLookState(x); }
  if (why) { refused?.(why); if (c.id) await acReload(c); } else if (!whole && c.id) await acReload(c);
  acPaint(c);
  acList();
}

// The message that's being said. After something was looked up, a new one.
function acSpeaking(c) {
  const run = c.run;
  if (!run.speaks || run.speaks.looked.length || run.speaks.changes.length) {
    run.speaks = { role: "assistant", at: Date.now() / 1000, text: "", thought: "", looked: [], changes: [], connection: run.by?.name || "", model: run.by?.model || "" };
    c.messages.push(run.speaks);
  }
  return run.speaks;
}
const acFind = (c, id) => { for (const m of c.messages) { const x = m.changes?.find((o) => o.id === id); if (x) return [m, x]; } return []; };

function acHeard(c, e) {
  const run = c.run;
  if (e.type === "chat") {
    if (!c.id) ac.open.set(e.id, c);
    Object.assign(c, { id: e.id, title: e.title, apps: e.apps });
    acList();
  } else if (e.type === "connection") run.by = e;
  else if (e.type === "text") { const m = acSpeaking(c); m.text += e.text; return acSoon(c, m); }
  else if (e.type === "thinking") { const m = acSpeaking(c); m.thought += e.text; return acSoon(c, m); }
  else if (e.type === "tool") {
    const m = run.speaks || acSpeaking(c);
    m.looked.push({ ...e, ok: null });
  } else if (e.type === "tool-done") {
    const x = c.messages.flatMap((m) => m.looked || []).findLast((o) => o.call === e.call);
    if (x) { x.ok = e.ok; x.error = e.error; acLookState(x); }
  } else if (e.type === "change") {
    // A new card in the place of one that's out of date is with the old one's message.
    const m = run.about || run.speaks || acSpeaking(c);
    m.changes.push(e);
  } else if (e.type === "settled") {
    const [m, x] = acFind(c, e.id);
    if (x) { Object.assign(x, { state: e.state, error: e.error, undo: e.undo }); run.about = e.state === "outdated" ? m : null; }
  } else if (e.type === "auto") acAuto(c, e);
  else if (e.type === "error") c.problem = { text: e.error, switch: e.switch, again: true };
  else if (e.type === "end") run.end = c.ended = e.why;
  else return;
  acPaint(c);
}

// Drawn a few times a second, and less often when drawing takes long.
function acSoon(c, m) {
  if (m.soon) return;
  m.soon = setTimeout(() => {
    m.soon = null;
    const from = performance.now();
    if (!m.node) acPaint(c);
    else { acDrawMessage(c, m); acToEnd(); }
    m.slow = performance.now() - from;
  }, Math.min(1500, Math.max(60, (m.slow || 0) * 6)));
}

// As the server has it. While it's answering (another device asked), again
// every two seconds.
async function acReload(c) {
  let got;
  try { got = await acGet(`chat?id=${encodeURIComponent(c.id)}`); } catch (e) { c.problem ||= { text: e.message }; return; }
  if (c.run) return;
  acFill(c, got);
  acPaint(c);
  if (c.busy && ac.chat === c && !c.later) c.later = setTimeout(() => { c.later = null; if (ac.chat === c && !c.run) acReload(c); }, 2000);
}
function acFill(c, got) {
  // A card keeps the moment it was first seen.
  const since = new Map(c.messages.flatMap((m) => m.changes || []).map((x) => [x.id, x.since]));
  Object.assign(c, { id: got.id, title: got.title, apps: got.apps, messages: got.messages, busy: got.busy, ended: got.messages.at(-1)?.why });
  for (const x of c.messages.flatMap((m) => m.changes || [])) x.since = since.get(x.id);
  acAuto(c, got.auto || { on: false });
}

// Whether there's something to go on with, and why it stopped.
const AC_WHY = { rounds: "It looked things up many times and stopped there.", time: "It took ten minutes, and that's the most it gets.", length: "The answer was too long and is cut off.", closed: "It was stopped.", error: "It didn't get to the end.", declined: "The model declined to answer that." };
function acStopped(c) {
  if (c.run || c.busy || acWaiting(c).length || !c.messages.length) return null;
  const last = c.messages.at(-1), why = last.why || c.ended;
  if (c.problem) return { ...c.problem, again: c.problem.again !== false };
  if (last.role === "user") return { text: "There's no answer to this yet.", again: true };
  if (why === "declined") return { text: AC_WHY.declined };
  if (AC_WHY[why]) return { text: AC_WHY[why], again: true };
  return last.looked?.length || last.changes?.length ? { text: "It stopped before it answered.", again: true } : null;
}
