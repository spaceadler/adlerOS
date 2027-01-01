// Wrapped's cards from the apps you make and keep things with: Code (commits,
// repositories, pull requests, issues, releases), Torrents, Sync, Recipes,
// Mood, Trips, Contacts (who you were with) and Phone, with their highlights and what each month has of them. And
// the lines Overview has of the same.
// Uses el, yr… (year.js, year-months.js, year-counted.js), bytes, tdLine,
// moMany, feSays, openCode, openTorrents, openSync, openRecipes, openMood,
// openTrips, openPhone, ctGoTo, openContacts.
"use strict";

// What everyone downloads.
const yrIsos = (n) => `${yrNumber(n)} Linux ISO${n === 1 ? "" : "'s"} installed! :)`;
const yrShort = (repo) => repo.split("/").pop();
// What you did in Code besides commits: [in a day's list, one, many].
const YR_DID = { repo: ["New repository", "new repository", "new repositories"], "pull-opened": ["Opened a pull request", "pull request opened", "pull requests opened"], "pull-merged": ["Merged", "pull request merged", "pull requests merged"],
  "pull-closed": ["Closed a pull request", "pull request closed", "pull requests closed"], "issue-opened": ["Opened an issue", "issue opened", "issues opened"], "issue-closed": ["Closed an issue", "issue closed", "issues closed"], release: ["Released", "release", "releases"] };
const yrDid = (did) => Object.entries(YR_DID).filter(([k]) => did[k]).map(([k, [, one, many]]) => yrMany(did[k], one, many));

const yrCodeCards = (c) => (!c ? [] : [
  c.total && (() => [yrSay("You committed"), yrBig(yrTimes(c.total)), yrSay(`On ${yrMany(c.days, "day")}, in ${yrMany(c.repos, "repository", "repositories")}${c.streak > 2 ? `, and ${c.streak} days in a row at best` : ""}. Mostly in the ${yrHours(c.hours)}.`),
    yrMonths(c.months, (v) => yrMany(v, "commit")), yrTop(c.top.map(([repo, n]) => [yrShort(repo), yrMany(n, "commit")])), c.languages.length ? yrSay(`Written in ${c.languages.map(([l]) => l).join(", ")}.`) : null,
    c.busiest[1] > 4 ? yrSay(`${yrDate(c.busiest[0])} was the day with the most, ${yrNumber(c.busiest[1])}.`) : null, c.late ? yrSay(`At ${c.late.time} on ${yrDate(c.late.day)} you were still at it.`) : null, yrButton("Open Code", () => openCode({ view: "lately" }))]),
  yrDid(c.did).length > 0 && (() => [yrSay(c.total ? "And besides the commits" : "In your repositories"), yrBig(yrDid(c.did)[0]), yrDid(c.did).length > 1 ? yrSay(`${yrDid(c.did).slice(1).join(", ")}.`) : null,
    el("div", { class: "yr-rows" }, ...c.new.slice(-5).map((repo) => yrRow({ title: yrShort(repo), sub: "Started this year", run: () => openCode({ repo }) })), ...c.releases.map(([repo, title, tag]) => yrRow({ title: `${yrShort(repo)} ${tag}`, sub: title === tag ? "Released" : title, run: () => openCode({ repo }) }))),
    c.first ? yrSay(`It began on ${yrDate(c.first.day)} with “${c.first.title}”.`) : null]),
].filter(Boolean));

const yrTorrentCards = (t) => (!t ? [] : [() => [yrSay("For the good of open source"), yrBig(yrIsos(t.total)), yrSay(`${bytes(t.size)} of them${t.up ? `, and you gave ${bytes(t.up)} back` : ""}. The biggest was ${bytes(t.biggest)}. That's a lot of drivers.`), yrMonths(t.months, (v) => yrMany(v, "ISO")),
  t.busiest[1] > 2 ? yrSay(`On ${yrDate(t.busiest[0])} you tried ${yrNumber(t.busiest[1])} distributions in a day.`) : null, yrButton("Open Torrents", () => openTorrents())]]);

const yrSyncCards = (s) => (!s ? [] : [() => [yrSay("Your devices kept each other up to date"), yrBig(yrMany(s.total, "file")), yrSay(`${s.deleted ? `${yrNumber(s.changed)} new or changed and ${yrNumber(s.deleted)} deleted` : "New or changed"}${s.since > `${yr.year}-01-15` ? `, counted since ${yrDate(s.since)}` : ""}.`),
  yrTop(s.folders.map(([name, n]) => [name, yrMany(n, "file")])), s.devices.length > 1 ? yrSay(`Most came from ${s.devices[0][0]}.`) : null, yrMonths(s.months, (v) => yrMany(v, "file")), yrSay(`The busiest day was ${yrDate(s.busiest[0])}, with ${yrNumber(s.busiest[1])}.`), yrButton("Open Sync", () => openSync())]]);

const yrRecipeCards = (r) => (!r ? [] : [() => [yrSay(r.made ? "You cooked" : "You planned"), yrBig(r.made ? yrMany(r.made, "recipe") : yrMany(r.planned, "meal")), r.made && r.planned ? yrSay(`And planned ${yrMany(r.planned, "meal")}.`) : null, r.often.length ? yrSay("Again and again") : null,
  r.often.length ? yrTop(r.often.map(([name, n]) => [name, yrTimes(n)])) : null, r.some.length ? yrSay("The last ones you made") : null, el("div", { class: "yr-rows" }, ...r.some.map(([name, slug, day]) => yrRow({ title: name, sub: yrDate(day), run: () => openRecipes({ slug }) }))), yrButton("Open Recipes", () => openRecipes())]]);

const yrMoodCards = (m) => (!m ? [] : [() => [yrSay(m.usual == null ? "You kept track of how you were" : `On average, your ${m.main.toLowerCase()} was`), yrBig(m.usual == null ? yrTimes(m.total) : feSays({ type: "range", max: m.of }, m.usual)), yrSay(`${yrMany(m.total, "entry", "entries")} on ${yrMany(m.days, "day")}.${m.best ? ` ${yrMonth(m.best - 1)} was the best month.` : ""}`),
  yrTop(m.values.filter(([name]) => name !== m.main).slice(0, 5).map(([name, n, uom]) => [name, feSays({ type: uom === "timer" ? "timer" : "value", uom }, n)])), yrButton("Open Mood", () => openMood())]]);

const yrTripCards = (t) => (!t ? [] : [() => [yrSay("You went away"), yrBig(yrTimes(t.total)), yrSay(`${yrMany(t.days, "day")} in all.`), yrTop(t.longest.map(([title, n]) => [title, yrMany(n, "day")])), yrButton("Open Trips", () => openTrips())]]);

const yrPeopleCards = (p) => (!p ? [] : [() => [yrSay("You were around"), yrBig(yrMany(p.total, "person", "people")), yrSay(`On ${yrMany(p.days, "day")} that adlerOS knows of, from your photos, events and calls.`),
  el("div", { class: "yr-rows" }, ...p.people.map(([name, n, id], i) => yrRow({ title: name, sub: i ? "" : "The one you were with the most", side: yrMany(n, "day"), run: () => (id == null ? openGallery() : ctGoTo(id)) }))), yrButton("Open Contacts", () => openContacts())]]);

const yrCallCards = (c) => (!c ? [] : [() => [yrSay("You were on the phone"), yrBig(yrTimes(c.total)), c.them ? yrSay(`${yrNumber(c.them)} of those times they called you.`) : null, yrTop(c.people.map(([name, n]) => [name, yrTimes(n)])), yrMonths(c.months, (v) => yrMany(v, "call")),
  c.busiest[1] > 2 ? yrSay(`${yrDate(c.busiest[0])} was the day with the most, ${yrNumber(c.busiest[1])}.`) : null, yrButton("Open Phone", () => openPhone("recents"))]]);

// ------------------------------------------------ highlights and months

function yrMadeHighlights() {
  const { code: c, torrents: t, recipes: r, trips: w, people: p, calls: k } = yr.got, out = [], month = (day) => () => yrTo(Number(day.slice(5, 7)));
  if (c?.busiest?.[1] > 9) out.push({ title: yrDate(c.busiest[0]), sub: `${yrNumber(c.busiest[1])} commits in one day`, run: month(c.busiest[0]) });
  if (c?.streak > 6) out.push({ title: `${c.streak} days in a row`, sub: "Your longest run of commits", run: () => openCode({ view: "lately" }) });
  if (c?.late) out.push({ title: c.late.title, sub: `Committed at ${c.late.time}, on ${yrDate(c.late.day)}`, run: () => openCode({ repo: c.late.repo, sha: c.late.sha }) });
  if (t) out.push({ title: yrIsos(t.total), sub: `${bytes(t.size)} in all`, run: () => openTorrents() });
  if (r?.often[0]?.[1] > 2) out.push({ title: r.often[0][0], sub: `On the meal plan ${yrTimes(r.often[0][1])}`, run: () => openRecipes() });
  if (w?.longest[0]?.[1] > 2) out.push({ title: w.longest[0][0], sub: `Your longest trip, ${yrMany(w.longest[0][1], "day")}`, run: () => openTrips() });
  if (p?.people[0]?.[1] > 4) out.push({ title: p.people[0][0], sub: `You were with them on ${yrNumber(p.people[0][1])} days`, run: () => (p.people[0][2] == null ? openGallery() : ctGoTo(p.people[0][2])) });
  if (k?.busiest[1] > 4) out.push({ title: yrDate(k.busiest[0]), sub: `${yrNumber(k.busiest[1])} calls in one day`, run: month(k.busiest[0]) });
  return out;
}

function yrMadeRows(m) {
  const c = yrEra("code", m), t = yrEra("torrents", m), s = yrEra("synced", m), r = yrEra("recipes", m), f = yrEra("mood", m), p = yrEra("people", m), k = yrEra("calls", m);
  return [p && yrRow({ title: p.some.join(", "), sub: p.total > p.some.length ? `Who you were with, and ${p.total - p.some.length} more` : "Who you were with" }), k && yrRow({ title: yrMany(k.total, "call"), sub: k.some.join(", ") }), c && yrRow({ title: yrMany(c.total, "commit"), sub: c.repos > 1 ? `Mostly in ${yrShort(c.repo)}, of ${c.repos} repositories` : `In ${yrShort(c.repo)}` }), r && yrRow({ title: r.some.join(", "), sub: "Cooked or planned" }), t && yrRow({ title: yrIsos(t.total), sub: bytes(t.size) }),
    f?.usual != null && yrRow({ title: feSays({ type: "range", max: yr.got.mood.of }, f.usual), sub: `${yr.got.mood.main}, on average` }), s && yrRow({ title: yrMany(s.total, "file"), sub: "Synced between your devices" })].filter(Boolean);
}
