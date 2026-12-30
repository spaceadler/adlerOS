// Getting started: a checklist to do after the tour, as a note of your own in
// Luna ("Getting started.md"), where the ticks work and save. It's written once,
// from what adlerOS has at that moment: its apps and what to try in them
// (TOPICS), what's connected (LAYERED), the modes and the App Store. After that
// it's yours, and is never written over.
// Its links are adleros: ones, which open something of adlerOS's own:
// adleros:music, adleros:settings/wallpaper, adleros:mode/tv, adleros:store/import,
// adleros:connect, adleros:welcome.
// Uses api, toast, state, builtIns, TOPICS, TOPIC_LINK, LAYERED, welcomeLinks,
// layeredState, MODES, MODE_SAYS, setMode, openWelcome, goWelcome, welcomeConnect,
// openStore, startImport, siteDialog, openSettings, openLuna, adler, mdRefreshIndex.
"use strict";

const STARTED_NAME = "Getting started.md";

function openAdlerosLink(href) {
  const [what, detail] = href.slice("adleros:".length).split("/");
  const app = builtIns().find((b) => b.id === what);
  if (what === "settings" && detail) return openSettings(detail);
  if (app) return app.open();
  if (what === "mode" && MODES.some(([m]) => m === detail)) return setMode(detail);
  if (what === "store") {
    openStore();
    if (detail === "import") startImport();
    if (detail === "add-site") siteDialog();
    return;
  }
  if (what === "welcome") return openWelcome();
  if (what === "connect") return openWelcome().then(() => goWelcome(welcome.steps.indexOf(welcomeConnect)));
  toast("This adlerOS has nothing by that name.");
}

const startedLink = (name, to) => `[${name}](adleros:${to})`;
const startedTick = (text, done = false) => `- [${done ? "x" : " "}] ${text}`;

// What an app's line says when the app it sits on isn't there yet.
function startedWithout(id, links) {
  const l = LAYERED.find((x) => x.id === (TOPIC_LINK[id] || id)), s = l && layeredState(l, links[l.id]);
  if (!l || s.ok) return "";
  if (!l.apps.length) return ` It ${s.label[0].toLowerCase()}${s.label.slice(1)} first.`; // Mail
  return s.at === 3 ? ` ${l.over} isn't answering right now.` : ` It isn't connected to ${l.over} yet.`;
}

function startedText(links) {
  const own = builtIns(), said = new Set(["settings", "app-store"]);
  const line = (b, tryIt, about) => { said.add(b.id); return startedTick(`${startedLink(b.name, b.id)}: ${tryIt || about || b.about}.${startedWithout(b.id, links)}`); };
  const topics = TOPICS.map((t) => [t.title, t.apps.map(([id, about, tryIt]) => [own.find((b) => b.id === id), tryIt, about]).filter(([b]) => b).map((a) => line(...a))]);
  const others = own.filter((b) => !said.has(b.id)).map((b) => line(b)); // in no topic: the machine's, and any new one
  const layered = LAYERED.map((l) => [l, layeredState(l, links[l.id])]);
  // Installed, and under one of adlerOS's that isn't connected: likely no account in it yet.
  const fresh = [...new Set(layered.filter(([, s]) => !s.ok).flatMap(([l]) => l.apps))].map((id) => state.apps.find((a) => a.id === id || a.known === id)?.name).filter(Boolean);
  const more = state.available.filter((a) => !a.imported).length;
  const modes = MODES.filter(([m]) => !["home", "desktop"].includes(m)).map(([m, name]) => {
    const says = MODE_SAYS[m] || {};
    return startedTick(`${startedLink(name, `mode/${m}`)}: ${says.try || says.about || "Switch to it and look around"}.`);
  });
  return `# Getting started

Things to try, in no hurry. Tick what you've done, delete what you don't care for, and add your own. Click a name and it opens.

## First

${[
    startedTick(`On a computer, switch to ${startedLink("desktop mode", "mode/desktop")}. Drag a window to the edge of the screen and it snaps there.`),
    startedTick("Press Alt+Space and type the name of anything: an app, a file, a setting."),
    startedTick(`Read through ${startedLink("Settings", "settings")} and change something. ${startedLink("The wallpaper", "settings/wallpaper")} is a good first one.`),
  ].join("\n")}

## Your apps

${[
    startedTick(`Look around the ${startedLink("App Store", "app-store")}.${more ? ` It has ${more} more app${more === 1 ? "" : "s"} you can install.` : ""}`),
    startedTick(`${startedLink("Import", "store/import")} the apps you already run. They stay where they are.`),
    startedTick(`Make a fresh account in each app that's new to you.${fresh.length ? ` Start with ${new Intl.ListFormat("en").format(fresh)}.` : ""}`),
    startedTick(`${startedLink("Add your own website", "store/add-site")} as an app, or one you visit every day.`),
  ].join("\n")}

## Connect them

${startedLink("The tour", "connect")} has the steps for each one.

${layered.map(([l, s]) => startedTick(`${l.name} to ${l.over}`, s.ok)).join("\n")}

## Try each app

${[...topics, ...(others.length ? [["The machine", others]] : [])].map(([title, lines]) => `### ${title}\n\n${lines.join("\n")}`).join("\n\n")}

## Away from this screen

${[startedTick(`On your phone, open ${location.origin} and log in. Then add it to the home screen from the browser's share menu, and it opens like an app.`), ...modes].join("\n")}

That's all of it. ${startedLink("The tour", "welcome")} is there whenever you want it again.
`;
}

// The checklist, open in Luna: the one you have, wherever it is in your vault,
// or a new one at its top. No vault yet: a folder "Notes" in your storage is it.
async function openGettingStarted() {
  const send = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }).catch(() => ({ status: 0 }));
  const vaults = await api("/api/notes/vaults").catch(() => ({ status: 0 }));
  if (vaults.status === 401) return showLock();
  if (vaults.status !== 200) return toast(vaults.body?.error || "Can't reach your notes right now.");
  let vault = vaults.body.current;
  if (!vault) {
    let made = await send("/api/notes/vaults", { create: { in: "/user", name: "Notes" } });
    if (made.status === 409) made = await send("/api/notes/vaults", { add: "/user/Notes", use: true });
    if (made.status !== 200) return toast(made.body?.error || "Couldn't make a vault for it.");
    vault = made.body.vault;
  }
  const index = await api(`/api/notes/index?vault=${encodeURIComponent(vault)}`).catch(() => ({ status: 0 }));
  if (index.status !== 200) return toast(index.body?.error || "Can't open your vault.");
  const there = index.body.files.map((f) => f.path).filter((p) => p.split("/").pop() === STARTED_NAME).sort((a, b) => a.length - b.length)[0];
  let path = `${vault}/${there || STARTED_NAME}`;
  if (!there) {
    const saved = await send("/api/files/text", { path, text: startedText(await welcomeLinks(true)), create: true });
    if (saved.status !== 200 && !saved.body?.exists) return toast(saved.body?.error || "Couldn't write the checklist.");
    if (adler.vault === vault) await mdRefreshIndex();
  }
  return openLuna(path);
}
