// An alarm that goes by the day's first event: "an hour before it, never before
// 05:30, and at the latest at its own time". adlerOS's server works the time out
// (features/time_alarm.py) and this keeps the answer, so it also rings with the
// server away. Whatever is missing, old or odd, the alarm rings at its own
// time, as any other does: everything here can only add an earlier one.
// Uses clock.js (clData, clSave, clParts, clRender, clock), el, api, winLoad,
// winSave, tdYmd, openHass, hcPage.
"use strict";

const TA_KEY = "adleros.clockFirst", TA_FRESH = 5 * 60000, TA_LATE = 5 * 60000; // what's asked again; how late it may still ring early
const TA_BEFORE = [15, 30, 45, 60, 75, 90, 105, 120, 150, 180, 240, 300, 360];
const ta = { at: 0, asking: false };

const taTwo = (n) => String(n).padStart(2, "0");
const taClock = (a) => `${taTwo(a.h)}:${taTwo(a.m)}`;
const taLong = (m) => [Math.floor(m / 60) && `${Math.floor(m / 60)} h`, m % 60 && `${m % 60} min`].filter(Boolean).join(" ") || "0 min";

// What the server said for the day of this moment, if it's about the alarm as
// it is now, and earlier than its own time.
function taPlan(a, latest) {
  if (!a.first) return null;
  const day = tdYmd(latest), all = winLoad(TA_KEY, {})?.plans, p = Array.isArray(all) ? all.find((x) => x.id === String(a.id) && x.day === day) : null;
  return p && Number.isFinite(p.at) && Math.abs(p.latest * 1000 - latest) < 60000 && p.at <= p.latest && taSame(a, p.first) ? p : null;
}
const taSame = (a, first) => Boolean(first) && ["before", "earliest", "others"].every((k) => (a.first[k] || "") === (first[k] || ""));
// It rang by the first event that day already, on this device or another.
const taRang = (a, day) => Boolean(a.first) && Number.isInteger(a.early) && tdYmd(new Date(a.early * 60000)) === tdYmd(day);

// For clNextFire: when it rings on the day of its own time. null: it has.
function taNext(a, latest, from) {
  if (taRang(a, latest)) return null;
  const p = taPlan(a, latest), at = p && new Date(p.at * 1000);
  return at && at > from && at < latest ? at : latest;
}

// For clCheck: whether it rings now by the first event. Saved, switched on or
// rung since then, it's too late for that, and its own time is next.
function taDue(a, now) {
  if (!a.first) return false;
  const latest = new Date(now);
  latest.setHours(a.h, a.m, 0, 0);
  if (a.days?.length && !a.days.includes(latest.getDay()) || taRang(a, latest)) return false;
  const p = taPlan(a, latest), at = p ? p.at * 1000 : 0;
  return Boolean(p) && at < latest && now >= at && now < Math.min(at + TA_LATE, +latest) && (a.lastRang || 0) * 60000 < at;
}
// It rings now: kept with the alarm, so no device rings it again at its own time.
function taMark(a, now) { if (a.first && !a.snoozeUntil && taDue(a, now)) a.early = Math.floor(now / 60000); }
const taWhy = (a) => (a.first && a.early === a.lastRang && taPlan(a, new Date(new Date(a.early * 60000).setHours(a.h, a.m, 0, 0)))?.why) || "";

// Asked again every few minutes while there's such an alarm, and after a change.
async function taAsk(now = false) {
  const mine = clData().alarms.filter((a) => a.on && a.first);
  if (!mine.length || ta.asking || !now && Date.now() - ta.at < TA_FRESH) return;
  ta.asking = true;
  const got = await api(`/api/time/alarms?${new URLSearchParams({ tz: clTz() })}`).catch(() => ({ status: 0 }));
  ta.asking = false;
  ta.at = Date.now();
  if (got.status !== 200 || !Array.isArray(got.body?.plans)) return; // what was known still holds
  winSave(TA_KEY, { at: ta.at, plans: got.body.plans });
  if (clock.built && isOpen("clock") && clock.tab === "alarms" && !document.querySelector(".cl-dialog")) clRender();
}
const taSoon = () => setTimeout(() => taAsk(true), 1500); // the alarms themselves are sent first
setInterval(taAsk, 60000);
setTimeout(taAsk, 6000);

// ---------------------------------------------------------- in the list

// "Tomorrow at 06:10: “Ferry” begins at 07:10."
function taLine(a) {
  if (!a.first) return "";
  if (!a.on) return el("span", { class: "cl-sub" }, `By the day's first event, ${taLong(a.first.before)} before`);
  const at = clNextFire(a, new Date());
  if (!at) return "";
  const latest = new Date(at);
  latest.setHours(a.h, a.m, 0, 0);
  const p = taPlan(a, latest), { hm, period } = clParts(at);
  const day = tdYmd(at) === tdYmd(new Date()) ? "Today" : tdYmd(at) === tdYmd(new Date(Date.now() + 864e5)) ? "Tomorrow" : at.toLocaleDateString([], { weekday: "long" });
  return el("span", { class: "cl-sub ta-line", dir: "auto" }, `${day} at ${hm}${period ? ` ${period}` : ""}. ${p ? [p.why, p.missed].filter(Boolean).join(" ") : "When your calendar has been looked at, it says here whether it's earlier."}`);
}

// ---------------------------------------------------------- in the editor

// Gives {node, read(h, m)}: read gives the rule, null for none, or throws in words.
function taForm(a) {
  const f = a.first || { before: 60, earliest: "", others: "" };
  const on = el("input", { type: "checkbox", ...(a.first ? { checked: "" } : {}) });
  const time = (value, label) => el("input", { class: "field-input", type: "time", value, "aria-label": label });
  const before = el("select", { class: "field-input", "aria-label": "How long before" }, ...[...new Set([...TA_BEFORE, f.before])].sort((x, y) => x - y).map((m) => el("option", { value: String(m), ...(m === f.before ? { selected: "" } : {}) }, taLong(m))));
  before.value = String(f.before);
  const earliest = time(f.earliest, "Never before"), others = time(f.others || "", "For events of others, never before"), count = el("input", { type: "checkbox", ...(f.others ? { checked: "" } : {}) });
  const row = (name, ...control) => el("label", { class: "cl-form-row" }, el("span", {}, name), ...control);
  const limit = row("For those, never before", others), says = el("p", { class: "cl-sub ta-says" });
  const more = el("div", {}, row("Before the event", before), row("Never before", earliest), row("Events others are in count too", count), limit, says);
  const draw = () => {
    more.hidden = !on.checked;
    limit.hidden = !count.checked;
    says.textContent = "The time at the top is the latest. It rings then when there's no event, when the calendar doesn't answer, or when the first one is later. In the evening it's said when it will ring and why. Whole-day events don't count.";
  };
  for (const x of [on, count]) x.addEventListener("change", draw);
  draw();
  const lights = el("button", { type: "button", class: "chip-button" }, "Lights when it rings…");
  lights.addEventListener("click", async () => { closeModal(); await openHass(); if (ha.devices) hcPage(); });
  const read = (h, m) => {
    if (!on.checked) return null;
    const latest = taClock({ h, m });
    if (!earliest.value) throw new Error("Say how early it may ring at most.");
    if (earliest.value > latest) throw new Error("The earliest time is after the alarm's own.");
    if (count.checked && (!others.value || others.value < earliest.value || others.value > latest)) throw new Error(`For events of others, pick a time from ${earliest.value} to ${latest}.`);
    return { before: Number(before.value), earliest: earliest.value, others: count.checked ? others.value : "" };
  };
  return { node: el("div", { class: "cl-form ta-form" }, row("By the day's first event", on), more), lights, read };
}

// ---------------------------------------------------------- beside your sleep

// Asked for only when it's opened.
function taSleep() {
  const body = el("div", {}), fold = el("details", { class: "ta-fold" }, el("summary", {}, "Beside how you slept"), body);
  fold.addEventListener("toggle", async () => {
    if (!fold.open || body.childNodes.length) return;
    body.append(el("p", { class: "vd-dim" }, "Looking…"));
    const { status, body: got } = await api(`/api/time/alarm-sleep?${new URLSearchParams({ tz: clTz() })}`).catch(() => ({ status: 0 }));
    if (status !== 200) return body.replaceChildren(el("p", { class: "vd-dim" }, got?.error || "adlerOS's server didn't answer."));
    if (!got.days.length) return body.replaceChildren(el("p", { class: "vd-dim" }, "Nothing yet. From now on it's kept when an alarm rings, and Mood has how long you slept."));
    body.replaceChildren(el("p", { class: "vd-dim" }, got.says ? `${got.says} They go together, and that says nothing about why.` : `To compare, it takes ${got.side} days with an alarm and ${got.side} without. So far there are ${got.with} and ${got.without}.`),
      ...got.days.map((d) => el("div", { class: "ta-day" }, el("span", {}, new Date(`${d.day}T12:00`).toLocaleDateString([], { weekday: "short", day: "numeric", month: "short" })), el("span", {}, d.rang ? `Rang at ${d.rang}` : "No alarm"), el("span", {}, `${d.slept} h slept`))));
  });
  return fold;
}
