// Time for your tasks: what's due is listed beside the calendar, and one
// dragged onto free hours gets a slot there for doing it. Its due date stays
// in Tasks: the calendar only has when you'll do it. Ticked off in either,
// it's done in both. "Plan it…" (Tasks, Overview, a click on one) offers the next
// free hours instead, for a phone or a keyboard.
// Uses $, el, svg, api, toast, cal and its functions (calendar.js), tkSend's
// address, openModal, closeModal, tdYmd, tdTime, lkZone.
"use strict";

const PL_FROM = 8, PL_TO = 22; // the hours of a day it offers
const PL_LENGTHS = [[30, "30 min"], [60, "1 hour"], [90, "1½ hours"], [120, "2 hours"], [180, "3 hours"], [240, "4 hours"]];
const pl = { plans: new Map(), todo: [], asked: 0, long: false };

async function plSend(task, start, end) {
  const { status, body } = await api("/api/calendar/event", { method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ action: "plan", task: task.id, start: start.toISOString(), end: end.toISOString(), calendar: (cal.status?.calendars || []).some((c) => c.id === cal.prefs.lastCalendar) ? cal.prefs.lastCalendar : undefined, tz: lkZone() }) }).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status !== 200) { toast(body?.error || "The calendar server didn't answer."); return false; }
  toast(`“${task.title}”: ${start.toLocaleDateString([], { weekday: "long" })}, ${tdTime(start)}.`);
  cal.cache.clear();
  if (isOpen("calendar")) { await calLoad(true); plTodo(); }
  return true;
}

// ------------------------------------------------------ in the calendar

// The slots among the events on screen: a circle, ticked when it's done.
async function plMark() {
  const draw = () => {
    for (const node of document.querySelectorAll("#calendar .cal-ev")) {
      const plan = pl.plans.get(node._ev?.uid);
      node.classList.toggle("cal-task", Boolean(plan));
      node.classList.toggle("done", Boolean(plan?.done));
    }
  };
  draw();
  const uids = [...new Set((cal.shown?.events || []).map((e) => e.uid))].filter((u) => u?.endsWith("@adleros")).slice(0, 300);
  if (!uids.length) return;
  const ask = ++pl.asked;
  const { status, body } = await api(`/api/calendar/plans?uids=${encodeURIComponent(uids.join(","))}`).catch(() => ({ status: 0 }));
  if (status !== 200 || ask !== pl.asked) return;
  for (const u of uids) pl.plans.delete(u);
  for (const [uid, plan] of Object.entries(body.plans)) pl.plans.set(uid, plan);
  draw();
}

async function plDone(id, done) {
  const { status, body } = await api("/api/tasks/change", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ action: "task-update", id, task: { done } }) }).catch(() => ({ status: 0 }));
  if (status !== 200) toast(body?.error || "Tasks didn't answer. Try again.");
  return status === 200;
}

// In a slot's details: done, or not.
function plCheck(ev) {
  const plan = pl.plans.get(ev.uid);
  if (!plan) return "";
  const check = el("button", { type: "button", class: "chip-button cal-task-done" }, plan.done ? "Not done yet" : "Done");
  check.addEventListener("click", async () => {
    check.disabled = true;
    if (await plDone(plan.task, !plan.done)) { plan.done = !plan.done; calPopClose(); plMark(); plTodo(); }
    check.disabled = false;
  });
  return check;
}

// Beside the calendar: what's due in the next week, to drag onto a day.
function plTodoBox() {
  const box = el("div", { class: "cal-todo", id: "cal-todo" });
  plTodoDraw(box);
  return box;
}

async function plTodo() {
  if (!cal.status?.ok || !$("cal-todo")) return;
  const { status, body } = await api(`/api/calendar/todo?${new URLSearchParams({ until: tdYmd(tdDays(8)), tz: lkZone() })}`).catch(() => ({ status: 0 }));
  pl.todo = status === 200 ? body.tasks : [];
  plTodoDraw($("cal-todo"));
}

function plTodoDraw(box) {
  if (!box) return;
  const now = new Date(), list = [...pl.todo].sort((a, b) => Boolean(a.planned && new Date(a.planned) > now) - Boolean(b.planned && new Date(b.planned) > now));
  box.hidden = !list.length;
  const rows = list.slice(0, pl.long ? 60 : 6).map((t) => {
    const planned = t.planned && new Date(t.planned), ahead = planned && planned > now;
    const due = new Date(t.due), late = tdYmd(due) < tdYmd(now);
    const row = el("button", { type: "button", class: `cal-todo-task${ahead ? " planned" : ""}${late && !ahead ? " late" : ""}`, title: "Drag it onto free hours, or click to pick a time" }, el("span", { dir: "auto" }, t.title),
      el("small", {}, ahead ? `${planned.toLocaleDateString([], { weekday: "short" })} ${tdTime(planned)}` : `${late ? "Was due" : "Due"} ${due.toLocaleDateString([], { weekday: "short", day: "numeric" })}`));
    row.addEventListener("click", () => { if (Date.now() - (cal.dragged || 0) > 400) plDialog(t); });
    plDrag(row, t);
    return row;
  });
  const more = el("button", { type: "button", class: "cal-todo-more" }, pl.long ? "Fewer" : `${list.length - 6} more`);
  more.addEventListener("click", () => { pl.long = !pl.long; plTodoDraw(box); });
  box.replaceChildren(el("h3", { class: "cal-side-title" }, "To do"), ...rows, ...(list.length > 6 ? [more] : []));
}

// Held and moved over a day's hours: an hour of it there, to the quarter.
function plDrag(row, task) {
  row.addEventListener("pointerdown", (e) => {
    if (e.button !== 0 || e.pointerType === "touch" || !calCanEdit()) return;
    e.preventDefault();
    const x = e.clientX, y = e.clientY;
    let box = null, start = null, ghost = null;
    const move = (m) => {
      if (!ghost) {
        if (Math.hypot(m.clientX - x, m.clientY - y) < 6) return;
        ghost = el("div", { class: "cal-todo-ghost", "aria-hidden": "true" }, task.title);
        document.body.append(ghost);
      }
      ghost.style.transform = `translate(${m.clientX + 10}px, ${m.clientY + 8}px)`;
      box?.remove();
      box = start = null;
      const col = document.elementFromPoint(m.clientX, m.clientY)?.closest("#calendar .cal-tcol");
      if (!col) return;
      const r = col.getBoundingClientRect(), H = col.offsetHeight / 24, day = calFromYmd(col.dataset.day);
      const min = Math.max(0, Math.min(23 * 60, Math.floor((((m.clientY - r.top) / r.height) * 1440) / CAL_SNAP) * CAL_SNAP));
      start = new Date(day.getFullYear(), day.getMonth(), day.getDate(), 0, min);
      box = el("div", { class: "cal-new-box" }, `${calTime(start)} – ${calTime(new Date(+start + 3600000))}`);
      box.style.top = `${(min / 60) * H}px`;
      box.style.height = `${H}px`;
      col.append(box);
    };
    const end = (drop) => {
      for (const [k, f] of [["pointermove", move], ["pointerup", up], ["pointercancel", off], ["keydown", key]]) removeEventListener(k, f, true);
      box?.remove();
      ghost?.remove();
      if (ghost) cal.dragged = Date.now();
      if (drop && start) plSend(task, start, new Date(+start + 3600000));
    };
    const up = () => end(true), off = () => end(false), key = (k) => { if (k.key === "Escape") { k.preventDefault(); k.stopImmediatePropagation(); end(false); } };
    for (const [k, f] of [["pointermove", move], ["pointerup", up], ["pointercancel", off], ["keydown", key]]) addEventListener(k, f, true);
  });
}

// --------------------------------------------------------- free hours

// The gaps between events, from now, in the hours of a day: [{s, e}].
function plFree(events, days, now = new Date()) {
  const busy = events.filter((e) => !e.allDay && !e.transparent && e.status !== "CANCELLED").map((e) => [+new Date(e.start) - (e.travel || 0) * 60000, +new Date(e.end)]).sort((a, b) => a[0] - b[0]);
  const step = 15 * 60000, out = [];
  for (let n = 0; n < days; n++) {
    const at = (h) => +new Date(now.getFullYear(), now.getMonth(), now.getDate() + n, h);
    let from = Math.max(at(PL_FROM), n ? 0 : Math.ceil(+now / step) * step);
    const to = at(PL_TO);
    for (const [s, e] of [...busy, [to, to]]) {
      if (e <= from && s !== to) continue;
      if (Math.min(s, to) > from) out.push({ s: new Date(from), e: new Date(Math.min(s, to)) });
      from = Math.max(from, Math.ceil(e / step) * step);
      if (from >= to) break;
    }
  }
  return out;
}

async function plEvents(days) {
  const { status, body } = await api(`/api/calendar/events?${new URLSearchParams({ from: tdYmd(new Date()), to: tdYmd(tdDays(days - 1)), tz: lkZone() })}`).catch(() => ({ status: 0 }));
  if (status === 401) showLock();
  if (status === 409) throw new Error("Connect your calendar first: open Calendar, it says how.");
  if (status !== 200) throw new Error("The calendar server didn't answer.");
  return body.events;
}

async function plDialog(task) {
  const length = el("select", { class: "field-input", "aria-label": "How long" }, ...PL_LENGTHS.map(([m, name]) => el("option", { value: String(m) }, name)));
  length.value = "60";
  const list = el("div", { class: "pl-slots" }, el("p", { class: "lk-none" }, "Looking for free hours…"));
  const cancel = el("button", { type: "button", class: "button-secondary" }, "Cancel");
  cancel.addEventListener("click", closeModal);
  openModal(el("div", { class: "dialog material lk-dialog", role: "dialog", "aria-modal": "true", "aria-label": "Plan it" }, el("h2", { dir: "auto" }, `When will you do “${task.title}”?`),
    el("label", { class: "pl-length" }, "It takes", length), list, el("div", { class: "dialog-actions" }, cancel)));
  let events;
  try { events = await plEvents(7); } catch (e) { return list.replaceChildren(el("p", { class: "lk-none" }, e.message)); }
  const draw = () => {
    const ms = Number(length.value) * 60000, days = new Map();
    for (const gap of plFree(events, 7)) {
      const day = tdYmd(gap.s), there = days.get(day) || [];
      for (let s = +gap.s; s + ms <= +gap.e && there.length < 4; s += Math.max(ms, 3600000)) there.push(new Date(s));
      if (there.length) days.set(day, there);
    }
    const name = (day) => (day === tdYmd(new Date()) ? "Today" : day === tdYmd(tdDays(1)) ? "Tomorrow" : calFromYmd(day).toLocaleDateString([], { weekday: "long" }));
    list.replaceChildren(...(days.size ? [...days].map(([day, times]) => el("div", { class: "pl-day" }, el("h3", {}, name(day)), ...times.map((s) => {
      const b = el("button", { type: "button", class: "chip-button" }, tdTime(s));
      b.addEventListener("click", async () => { b.disabled = true; if (await plSend(task, s, new Date(+s + ms))) closeModal(); else b.disabled = false; });
      return b;
    }))) : [el("p", { class: "lk-none" }, `Nothing that long is free between ${PL_FROM}:00 and ${PL_TO}:00 this week.`)]));
  };
  length.addEventListener("change", draw);
  draw();
}

// For Overview: how much of the day is still free.
async function plToday() {
  const minutes = plFree(await plEvents(1), 1).reduce((n, g) => n + (g.e - g.s) / 60000, 0);
  return minutes >= 30 ? `${minutes >= 60 ? `${Math.round(minutes / 30) / 2} h` : `${Math.round(minutes)} min`} free until ${PL_TO}:00` : "";
}
