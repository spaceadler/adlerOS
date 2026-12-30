// Your Year's smaller things: everything you worked out in Calculator, on one
// page, voice memos, Live TV and what your home did (features/calculations.py,
// memos.py, channels.py and house_days.py), with their highlights and what
// each month has of them.
// Uses el, yr… (year.js, year-months.js), ytLong, tdTime, cuAgain, cuSays,
// cuOwnEquals, cuKindName, rdMemo, openIptv, openHass, openCalculator.
"use strict";

const yrClock = (at) => tdTime(new Date(at * 1000));
const yrTimes = (n) => (n === 1 ? "once" : n === 2 ? "twice" : `${yrNumber(n)} times`);

// ------------------------------------------------------------ Calculator

// What there is to say about your sums, each only when it's true.
function yrSumsSaid(c) {
  const [most] = c.top, [easy] = c.easy, out = [];
  if (easy) out.push(`One of them was ${easy[0]}. It's ${easy[1]}${easy[2] > 1 ? `, and it was the other ${easy[2] === 2 ? "time" : `${easy[2] - 1} times`} too` : ""}.`);
  if (most && most[0] !== easy?.[0]) out.push(`You worked out ${most[0]} ${yrTimes(most[2])}, to be sure.`);
  if (c.late) out.push(`On ${yrDate(c.late.day)} at ${yrClock(c.late.at)} you couldn't sleep without knowing ${c.late.text}${c.late.said ? `. It was ${c.late.said}` : ""}.`);
  if (c.biggest && Math.abs(c.biggest.value) > 999) out.push(`Your biggest number was ${c.biggest.said}, from ${c.biggest.text}. We hope it wasn't a bill.`);
  if (c.nothing > 1) out.push(`${yrNumber(c.nothing)} times all that work came to 0.`);
  if (c.longest.length > 24) out.push(`The longest one was ${c.longest.length} characters. You could have rounded.`);
  if (c.busiest[1] > 4) out.push(`${yrDate(c.busiest[0])} was a day for numbers, with ${c.busiest[1]} of them.`);
  return out;
}

// Everything on one page: the ones made most, each kind's, and then the
// whole list, as a till would print it.
const yrCalculatorCards = (c) => (!c ? [] : [() => {
  const line = ([text, said, n]) => el("li", {}, el("span", { dir: "auto" }, text), el("b", { dir: "auto" }, `${!said ? "drawn" : cuOwnEquals(text, said) ? `→ ${said.replace(/^= /, "")}` : `= ${said}`}${n > 1 ? ` ×${n}` : ""}`));
  const old = c.older.map(([text, said]) => line([text, said, 1]));
  if (!c.total) return [yrSay("In your calculator"), yrBig(yrMany(c.older.length, "calculation")), yrSay("They're from before adlerOS kept the day, so there's no telling when."), el("ol", { class: "yr-tape" }, ...old)];
  return [yrSay("You could have done it in your head, but you asked the calculator"), yrBig(yrMany(c.total, "time")), ...yrSumsSaid(c).map(yrSay),
    c.top.length ? yrSay("The ones you made most") : null, c.top.length ? yrTop(c.top.map(([text, said, n]) => [cuSays(text, said), yrTimes(n)])) : null,
    ...(c.kinds.length > 1 ? [yrSay("By the kind of calculator"), el("div", { class: "yr-rows" }, ...c.kinds.map((k) => yrRow({ title: cuKindName(k.view, k.kind), side: yrNumber(k.total), sub: k.top.map(([text, said]) => cuSays(text, said)).join(" · ") })))] : []),
    yrSay("And all of it"),
    el("ol", { class: "yr-tape", tabindex: "0", "aria-label": "Every calculation" }, ...c.all.map(line), ...(c.more ? [el("li", {}, `and ${yrNumber(c.more)} more`)] : []),
      el("li", { class: "sum" }, el("span", {}, "TOTAL"), el("b", {}, yrMany(c.total, "calculation"))), el("li", { class: "bye" }, "THANK YOU FOR CALCULATING"),
      ...(old.length ? [el("li", { class: "bye" }, "Older ones, from before days were kept"), ...old] : [])),
    yrButton("Open Calculator", () => openCalculator())];
}]);

// ------------------------------------------------ memos, Live TV, Home

const yrMemoCards = (m) => (!m ? [] : [() => [yrSay("You talked to yourself"), yrBig(yrTimes(m.total)), yrSay(`That's what Voice Memos is for.${m.busiest[1] > 2 ? ` On ${yrDate(m.busiest[0])} you had the most to say, ${m.busiest[1]} memos.` : ""}`), yrMonths(m.months, (v) => yrMany(v, "memo")),
  el("div", { class: "yr-rows" }, ...[["The first one", m.first], ...(m.late && m.late.path !== m.first.path ? [["In the middle of the night", m.late]] : []), ...(m.total > 1 && m.last.path !== m.late?.path ? [["The last one", m.last]] : [])]
    .map(([why, one]) => yrRow({ title: one.name, sub: `${why}, ${yrDate(one.day)} at ${yrClock(one.at)}`, run: () => rdMemo(one.path) })))]]);

const yrTvCards = (t) => (!t ? [] : [() => [yrSay("Live TV was on for"), yrBig(ytLong(t.seconds)), yrSay(`${t.different > 1 ? `You went through ${t.different} channels` : "All of it on one channel"}, mostly in the ${yrHours(t.hours)}.`),
  yrTop(t.channels.map((c) => [c.title, `${ytLong(c.seconds)}, ${yrTimes(c.times)}`])), yrSay(`${yrDate(t.busiest[0])} was the longest sitting, ${ytLong(t.busiest[1])}.`), yrButton("Open Live TV", () => openIptv())]]);

const yrHomeCards = (h) => (!h ? [] : [() => [yrSay("At home, things went on, off and open"), yrBig(yrTimes(h.times)), h.since > `${yr.year}-01-15` ? yrSay(`Counted since ${yrDate(h.since)}.`) : null,
  h.light ? yrSay(`${h.light.name} was the light that worked hardest: on for ${ytLong(h.light.seconds)}.`) : null, h.doors.length ? yrSay(`${h.doors[0].name} opened ${yrTimes(h.doors[0].times)}.`) : null,
  yrTop(h.top.map((d) => [d.name, yrTimes(d.times)])), yrMonths(h.months, (v) => yrMany(v, "time")), yrSay(`The busiest day was ${yrDate(h.busiest[0])}, with ${yrNumber(h.busiest[1])}.`), yrButton("Open Home", () => openHass())]]);

// ------------------------------------------------ highlights and months

function yrCountedHighlights() {
  const { calculator: c, memos: m, tv: t, home: h } = yr.got, out = [], month = (day) => () => yrTo(Number(day.slice(5, 7)));
  if (c?.late) out.push({ title: cuSays(c.late.text, c.late.said), sub: `Worked out at ${yrClock(c.late.at)}, on ${yrDate(c.late.day)}`, run: () => cuAgain(c.late) });
  if (c?.busiest?.[1] > 9) out.push({ title: yrDate(c.busiest[0]), sub: `${c.busiest[1]} calculations in one day`, run: month(c.busiest[0]) });
  if (m?.busiest[1] > 2) out.push({ title: yrDate(m.busiest[0]), sub: `You said ${m.busiest[1]} voice memos`, run: month(m.busiest[0]) });
  if (t?.busiest[1] > 7200) out.push({ title: yrDate(t.busiest[0]), sub: `The most Live TV in a day, ${ytLong(t.busiest[1])}`, run: month(t.busiest[0]) });
  if (h?.busiest[1] > 19) out.push({ title: yrDate(h.busiest[0]), sub: `The busiest day at home: lights, doors and the rest ${yrTimes(h.busiest[1])}`, run: month(h.busiest[0]) });
  return out;
}

function yrCountedRows(m) {
  const c = yrEra("calculator", m), said = yrEra("memos", m), tv = yrEra("tv", m), home = yrEra("home", m);
  return [c && yrRow({ title: yrMany(c.total, "calculation"), sub: `${c.top[2] > 1 ? "The most" : "Such as"}: ${cuSays(c.top[0], c.top[1])}` }), said && yrRow({ title: yrMany(said.total, "voice memo"), sub: said.some.join(", ") }),
    tv && yrRow({ title: tv.channel, sub: `Live TV, ${ytLong(tv.seconds)} in all` }), home && yrRow({ title: home.top, sub: `What your home did the most, of ${yrTimes(home.times)}` })].filter(Boolean);
}
